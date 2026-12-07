#!/usr/bin/env python3
"""Deterministic quality gate (POC-04D). Standard library only, no LLM.

Checks a private run directory mechanically and writes validation.json.
It can recommend VALIDATION_FAILED or REVIEW_REQUIRED. It never emits
APPROVED or PUBLISHED, and it does not judge factual accuracy or translation
quality (see `coverage` in the output).

Exit codes: 0 PASSED, 1 FAILED, 2 usage error.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adp_common as C  # noqa: E402
import schema_lite  # noqa: E402

GATE_VERSION = "poc-04d-1"
DEFAULT_SCHEMA = os.path.join(C.HERE, "..", "..", "docs", "evidence", "phase-0", "poc-04d", "update-schema.json")
CLAIM_ARRAYS = ["changes", "technical_impact", "security_considerations", "compatibility_considerations",
                "known_limitations", "unknowns"]
SRC_REQUIRED = {"schema": str, "run_id": str, "update_id": str, "product": str, "source_type": str,
                "source_url": str, "title": str, "retrieved_at": str, "content_sha256": str, "text": str,
                "http": dict, "warnings": list, "release_status": str}
TOKEN_RES = [re.compile(r"#\d+"), re.compile(r"\b\d+\.\d+(?:\.\d+)*\b"), re.compile(r"`[^`]+`")]
MTIME_TOLERANCE = 5.0
# Collected values that analyses must carry over unchanged (None must stay None).
META_FIELDS = ["title", "version", "published_date", "updated_date", "release_status", "primary_category",
               "related_categories", "source_type", "retrieved_at", "source_metadata"]


def norm(s):
    return " ".join(s.split())


def tokens(text):
    return {m for rx in TOKEN_RES for m in rx.findall(text)}


class Gate:
    def __init__(self, run_dir, stage="analyzed", mode="dual", expected_manifest=None, require_anchor=False,
                 schema_path=None, registry=None):
        self.dir = os.path.abspath(run_dir)
        self.stage, self.mode = stage, mode
        self.expected_manifest, self.require_anchor = expected_manifest, require_anchor
        self.schema = C.read_json(schema_path or DEFAULT_SCHEMA)
        self.registry = registry or C.load_registry()
        self.validator = schema_lite.Validator(self.schema)
        self.checks, self.per_update = [], {}
        self.run = None
        self.run_created = None

    # -- recording
    def add(self, cid, ok, detail="", uid=None, warn=False):
        result = "PASSED" if ok else ("WARNING" if warn else "FAILED")
        self.checks.append({"id": cid, "update_id": uid, "result": result, "detail": detail})
        return ok

    def resolve(self, rel, uid=None, expected=None, record=True):
        """Map a relative artifact name to a path inside the run directory, or None.

        Checks run before any open/stat of file content: no absolute paths, no '..',
        no symlink anywhere in the path, and the real path stays under the run directory.
        Stdlib-only path checks; this is not OS-level isolation.
        """
        def bad(msg):
            if record:
                self.add("path.boundary", False, "%s: %r" % (msg, rel if isinstance(rel, str) else type(rel).__name__), uid)
            return None
        if not isinstance(rel, str) or not rel:
            return bad("artifact path missing or not a string")
        if "\x00" in rel or "\\" in rel:
            return bad("artifact path contains NUL or backslash")
        if os.path.isabs(rel):
            return bad("absolute artifact path rejected")
        parts = rel.split("/")
        if any(x in ("", ".", "..") for x in parts):
            return bad("path traversal rejected")
        if expected is not None and rel != expected:
            return bad("unexpected artifact path (expected %r)" % expected)
        cur = self.dir
        for x in parts:
            cur = os.path.join(cur, x)
            if os.path.islink(cur):
                return bad("symlink in artifact path rejected")
        base = os.path.realpath(self.dir)
        if os.path.commonpath([base, os.path.realpath(cur)]) != base:
            return bad("artifact path escapes the run directory")
        return cur

    def safe_hash(self, rel):
        path = self.resolve(rel, record=False)
        return C.sha256_file(path) if path and os.path.isfile(path) else None

    def check_tree(self):
        """Reject every symlink under the run directory without following it."""
        for root, dirs, files in os.walk(self.dir):
            for n in sorted(dirs + files):
                full = os.path.join(root, n)
                if os.path.islink(full):
                    self.add("path.symlink", False, "symlink in run directory not followed: %s" % os.path.relpath(full, self.dir))

    def load(self, name, cid, uid=None, required_type=dict):
        path = self.resolve(name, uid)
        if path is None:
            return None
        if not os.path.isfile(path):
            self.add(cid + ".exists", False, "missing file: %s" % name, uid)
            return None
        if os.path.getsize(path) == 0:
            self.add(cid + ".nonempty", False, "empty file: %s" % name, uid)
            return None
        try:
            obj = C.read_json(path)
        except (ValueError, UnicodeDecodeError) as e:
            self.add(cid + ".json", False, "invalid JSON in %s: %s" % (name, e), uid)
            return None
        if not isinstance(obj, required_type):
            self.add(cid + ".json", False, "%s is not a JSON %s" % (name, required_type.__name__), uid)
            return None
        self.add(cid + ".loaded", True, name, uid)
        return obj

    def fresh(self, name, uid=None):
        if self.run_created is None:
            return
        m = os.path.getmtime(os.path.join(self.dir, name))
        ok = m >= self.run_created - MTIME_TOLERANCE
        self.add("artifact.fresh", ok, "%s predates this run's manifest (possible reuse of an older run)" % name if not ok else name, uid)

    # -- collected stage
    def check_run(self):
        if not os.path.isdir(self.dir):
            self.add("run_dir.exists", False, "not a directory: %s" % self.dir)
            return False
        base = os.path.basename(self.dir.rstrip("/"))
        self.add("run_id.format", bool(C.RUN_ID_RE.match(base)), "directory name %r" % base)
        run = self.load("run.json", "manifest")
        if run is None:
            return False
        self.run = run
        ok = run.get("schema") == "adp-run/v1" and run.get("run_id") == base
        self.add("manifest.run_id_match", ok, "run.json run_id=%r dir=%r schema=%r" % (run.get("run_id"), base, run.get("schema")))
        try:
            self.run_created = C.datetime.strptime(run["created_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=C.timezone.utc).timestamp()
        except (KeyError, ValueError, TypeError):
            self.add("manifest.created_at", False, "created_at missing or malformed")
        self.add("manifest.status_complete", run.get("status") == "complete" and not run.get("failures"),
                 "status=%r failures=%r" % (run.get("status"), run.get("failures")))
        actual = C.sha256_file(os.path.join(self.dir, "run.json"))
        if self.expected_manifest:
            self.add("manifest.anchor", actual == self.expected_manifest, "expected %s actual %s" % (self.expected_manifest, actual))
        else:
            self.add("manifest.anchor", False,
                     "no externally recorded manifest hash supplied: NOT_ANCHORED (hashes only prove internal consistency)",
                     warn=not self.require_anchor)
        self.fresh("run.json")
        return True

    def check_sources(self):
        seen, srcs = set(), {}
        entries = self.run.get("sources")
        if not isinstance(entries, list) or not entries:
            self.add("manifest.sources", False, "run.json has no sources list")
            return srcs
        for e in entries:
            uid = e.get("update_id") if isinstance(e, dict) else None
            if not isinstance(uid, str) or not C.UPDATE_ID_RE.match(uid):
                self.add("update_id.format", False, "bad update_id in manifest: %r" % (uid,))
                continue
            if uid in seen:
                self.add("update_id.unique", False, "duplicate update_id in manifest", uid)
                continue
            seen.add(uid)
            name = e.get("source_file", "")
            if name != "source-%s.json" % uid:
                self.add("source.filename", False, "unexpected source file name %r" % name, uid)
                continue
            src = self.load(name, "source", uid)
            if src is None:
                continue
            bad = [k for k, t in SRC_REQUIRED.items() if not isinstance(src.get(k), t)]
            if not self.add("source.fields", not bad, "missing or mistyped: %s" % bad, uid) or not src["text"].strip():
                self.add("source.text_nonempty", bool(isinstance(src.get("text"), str) and src["text"].strip()), "source text empty", uid)
                continue
            self.add("source.update_id_match", src["update_id"] == uid and src["run_id"] == self.run.get("run_id"),
                     "source update_id/run_id differ from manifest", uid)
            self.add("source.file_sha256", C.sha256_file(os.path.join(self.dir, name)) == e.get("source_file_sha256"),
                     "source file hash differs from manifest", uid)
            actual_content = C.sha256_text(src["text"])
            self.add("source.content_sha256", actual_content == src["content_sha256"] == e.get("content_sha256"),
                     "recomputed %s, file says %s, manifest says %s" % (actual_content, src["content_sha256"], e.get("content_sha256")), uid)
            raw = self.resolve(e.get("raw_file"), uid, expected="raw/%s.raw" % uid)
            if raw is not None and self.add("source.raw_exists", os.path.isfile(raw) and os.path.getsize(raw) > 0, "raw response missing/empty", uid):
                self.add("source.raw_sha256", C.sha256_file(raw) == e.get("raw_sha256") == src["http"].get("raw_sha256"),
                         "raw response hash differs", uid)
            self.add("source.product", src["product"] in self.registry["products"], "unknown product %r" % src["product"], uid)
            self.fresh(name, uid)
            srcs[uid] = src
        return srcs

    # -- analyzed stage
    def check_record(self, name, rec, src, analysis_id, level_ok, stage_expected, uid):
        errs = self.validator.validate(rec)
        self.add("record.schema", not errs, "; ".join("%s %s" % e for e in errs[:6]) or name, uid)
        if errs:
            return False
        p = name
        self.add("record.run_id", rec.get("run_id") == self.run.get("run_id"), "%s run_id %r differs from this run" % (p, rec.get("run_id")), uid)
        self.add("record.update_id", rec["update_id"] == uid, "%s update_id %r != %r" % (p, rec["update_id"], uid), uid)
        self.add("record.analysis_id", rec.get("analysis_id") == analysis_id, "%s analysis_id %r != %r" % (p, rec.get("analysis_id"), analysis_id), uid)
        self.add("record.input_sha256", rec.get("input_sha256") == src["content_sha256"] == rec["content_sha256"],
                 "%s input hash does not match the collected source" % p, uid)
        self.add("record.source_identity", rec["product"] == src["product"] and rec["source_url"] == src["source_url"],
                 "%s product/source_url differ from collected source" % p, uid)
        for f in META_FIELDS:
            self.add("record.metadata.%s" % f, rec.get(f) == src.get(f),
                     "%s %s %r differs from the collected value %r (collected values are authoritative; null stays null)" % (p, f, rec.get(f), src.get(f)), uid)
        self.add("record.metadata.source_commit", rec["source_metadata"].get("source_commit") == src.get("source_commit"),
                 "%s source_commit %r differs from the collected value %r" % (p, rec["source_metadata"].get("source_commit"), src.get("source_commit")), uid)
        self.add("record.level", level_ok(rec["analysis_level"]), "%s analysis_level %r not allowed here" % (p, rec["analysis_level"]), uid)
        self.add("record.pipeline_stage", rec["pipeline_stage"] == stage_expected, "%s pipeline_stage %r != %r" % (p, rec["pipeline_stage"], stage_expected), uid)
        rs = rec["review_status"]
        self.add("record.no_ai_approval", rs not in ("APPROVED", "PUBLISHED") and "approval" not in rec and "publication" not in rec,
                 "%s claims %r / approval or publication record: AI output cannot approve or publish" % (p, rs), uid)
        self.add("record.review_status", rs == "REVIEW_REQUIRED",
                 "%s review_status %r not allowed in run artifacts (only REVIEW_REQUIRED)" % (p, rs), uid)
        d = rec["discussion"]
        self.add("record.discussion", d["key"] == uid and d["discussion_id"] is None and not d.get("url"),
                 "%s discussion key must equal update_id and discussion_id/url must be empty (AI cannot create Discussions)" % p, uid)
        cats = self.registry["products"].get(rec["product"], {}).get("categories", [])
        pc, rc = rec["primary_category"], rec["related_categories"]
        self.add("record.category", (pc is None or pc in cats) and all(c in cats for c in rc) and (pc is not None or not rc),
                 "%s categories %r/%r not valid for product %s (allowed %s)" % (p, pc, rc, rec["product"], cats), uid)
        self.check_claims(p, rec, src, uid)
        return True

    def check_claims(self, p, rec, src, uid):
        refs = {r["ref_id"]: r for r in rec["evidence_references"]}
        text = norm(src["text"])
        for r in refs.values():
            if r["update_id"] != uid:
                self.add("evidence.update_id", False, "%s ref %s points to another update" % (p, r["ref_id"]), uid)
            elif r.get("excerpt"):
                self.add("evidence.excerpt_in_source", norm(r["excerpt"]) in text, "%s ref %s excerpt not found in source text" % (p, r["ref_id"]), uid)
            else:
                f = r["locator"].split("metadata:", 1)[1] if r["locator"].startswith("metadata:") else None
                self.add("evidence.locator", f is not None and src.get(f) not in (None, "", []),
                         "%s ref %s needs an excerpt or a metadata:<field> locator naming a collected field" % (p, r["ref_id"]), uid)
        ids, pairs = set(), [(rec.get("summary_ja", ""), rec.get("summary_en", ""), "summary")]
        for arr in CLAIM_ARRAYS:
            for c in rec.get(arr, []):
                cid = "%s.%s" % (arr, c["claim_id"])
                self.add("claim.unique_id", c["claim_id"] not in ids, "%s duplicate claim_id %s" % (p, c["claim_id"]), uid)
                ids.add(c["claim_id"])
                t = c["type"]
                self.add("claim.published_type", t in ("FACT", "INFERENCE", "UNKNOWN"),
                         "%s %s is %s: UNSUPPORTED/CONTRADICTED claims must be in flagged_claims, not published" % (p, cid, t), uid)
                missing = [x for x in c.get("evidence_refs", []) if x not in refs]
                self.add("claim.refs_exist", not missing, "%s %s cites unknown refs %s" % (p, cid, missing), uid)
                if t == "FACT":
                    self.add("claim.fact_has_evidence", bool(c.get("evidence_refs")), "%s %s FACT without evidence_refs" % (p, cid), uid)
                if t == "INFERENCE":
                    self.add("claim.inference_basis", bool(c.get("basis", "").strip()), "%s %s INFERENCE without basis" % (p, cid), uid)
                pairs.append((c["text_ja"], c["text_en"], cid))
        for ja, en, cid in pairs:
            if cid == "summary" and not (ja and en):
                continue
            self.add("bilingual.parity", tokens(ja) == tokens(en),
                     "%s %s: version/PR/identifier tokens differ ja=%s en=%s" % (p, cid, sorted(tokens(ja)), sorted(tokens(en))), uid)
        keys = {c.get("dedupe_key") or c["claim_id"] for c in rec.get("flagged_claims", [])}
        if keys:
            self.add("flagged.count", False, "%s has %d distinct flagged claim(s) (deduplicated by dedupe_key)" % (p, len(keys)), uid, warn=True)

    def check_updates(self, srcs):
        known = set(srcs)
        for uid, src in srcs.items():
            a_name, b_name, g_name = ("analysis-a-%s.json" % uid, "analysis-b-%s.json" % uid, "aggregate-%s.json" % uid)
            a = self.load(a_name, "analysis_a", uid)
            if a is not None:
                self.fresh(a_name, uid)
                self.check_record(a_name, a, src, "analysis-a", lambda l: l in (2, 3) if self.mode == "single" else l == 3, "ANALYZED", uid)
            if self.mode == "dual":
                b = self.load(b_name, "analysis_b", uid)
                g = self.load(g_name, "aggregate", uid)
                if b is not None:
                    self.fresh(b_name, uid)
                    self.check_record(b_name, b, src, "analysis-b", lambda l: l == 3, "ANALYZED", uid)
                if a is not None and b is not None:
                    self.add("dual.distinct", self.safe_hash(a_name) != self.safe_hash(b_name),
                             "analysis A and B files are byte-identical", uid)
                if g is not None:
                    self.fresh(g_name, uid)
                    if self.check_record(g_name, g, src, "aggregate", lambda l: l == 4, "CROSS_CHECKED", uid):
                        cc = g["cross_check"]
                        both = a is not None and b is not None
                        self.add("dual.complete", cc["dual_analysis_complete"] is True and both,
                                 "aggregate claims dual_analysis_complete=%r but analysis A/B present=%r" % (cc["dual_analysis_complete"], both), uid)
                        for who, nm in (("a", a_name), ("b", b_name)):
                            actual = self.safe_hash(nm)
                            self.add("dual.aggregate_hash_%s" % who, cc["analysis_%s_sha256" % who] == actual,
                                     "aggregate cites analysis-%s hash %s, actual %s" % (who, cc["analysis_%s_sha256" % who], actual), uid)
            self.per_update[uid] = None
        # artifacts for updates that were never collected in this run
        for name in sorted(os.listdir(self.dir)):
            m = re.match(r"^(?:analysis-[ab]|aggregate)-(.+)\.json$", name)
            if m and m.group(1) not in known:
                self.add("artifact.orphan", False, "%s does not belong to any update collected in this run" % name)

    # -- report
    def finish(self):
        failed = [c for c in self.checks if c["result"] == "FAILED"]
        hashes = {}
        for root, _, files in os.walk(self.dir):
            for f in sorted(files):
                if f == "validation.json":
                    continue
                full = os.path.join(root, f)
                rel = os.path.relpath(full, self.dir)
                hashes[rel] = "SYMLINK_NOT_READ" if os.path.islink(full) else C.sha256_file(full)
        failed_uids = {c["update_id"] for c in failed if c["update_id"]}
        global_fail = any(c["update_id"] is None for c in failed)
        for uid in list(self.per_update):
            bad = global_fail or uid in failed_uids
            rec = {"recommended_review_status": "VALIDATION_FAILED" if bad else "REVIEW_REQUIRED",
                   "approval_authority": "none: only a human may approve; only a trusted deployment result may mark PUBLISHED"}
            if self.stage == "collected":
                rec["recommended_pipeline_stage"] = None if bad else "COLLECTED"
            self.per_update[uid] = rec
        return {
            "schema": "adp-validation/v1", "gate_version": GATE_VERSION,
            "run_id": (self.run or {}).get("run_id"), "stage": self.stage, "mode": self.mode,
            "generated_at": C.iso(C.utc_now()), "generated_by": "scripts/poc-04d/quality_gate.py (deterministic, no LLM)",
            "overall": "FAILED" if failed else "PASSED",
            "failed_checks": sorted({c["id"] for c in failed}),
            "counts": {"checks": len(self.checks), "failed": len(failed),
                       "warnings": sum(1 for c in self.checks if c["result"] == "WARNING")},
            "checks": self.checks, "per_update": self.per_update, "artifact_sha256": hashes,
            "coverage": {
                "schema_validation": "SUBSET_STDLIB (schema_lite; not full JSON Schema)",
                "schema_keywords_unsupported": sorted(self.validator.unsupported),
                "schema_keywords_ignored": sorted(self.validator.ignored),
                "semantic_checks": "NOT_PERFORMED: factual accuracy, translation quality, and soundness of inferences need LLM or human review",
                "bilingual_check": "token parity only (versions, #PR numbers, `identifiers`)",
                "model_verification": "NOT_PROVEN: model_claim is self-reported and is not checked",
                "hash_scope": "SHA-256 proves content equality within the recorded manifest; without an externally recorded manifest hash it does not resist tampering",
                "manifest_anchored": bool(self.expected_manifest),
            },
        }

    def run_all(self):
        if self.check_run():
            self.check_tree()
            srcs = self.check_sources()
            for u in srcs:
                self.per_update.setdefault(u, None)
            if self.stage == "analyzed":
                self.check_updates(srcs)
        return self.finish()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--stage", choices=["collected", "analyzed"], default="analyzed")
    ap.add_argument("--mode", choices=["single", "dual"], default="dual")
    ap.add_argument("--expected-manifest-sha256")
    ap.add_argument("--require-anchor", action="store_true")
    ap.add_argument("--schema")
    ap.add_argument("--out", help="default: <run-dir>/validation.json")
    args = ap.parse_args(argv)
    if args.expected_manifest_sha256 and not C.SHA256_RE.match(args.expected_manifest_sha256):
        print("usage error: bad --expected-manifest-sha256", file=sys.stderr)
        return 2
    try:
        report = Gate(args.run_dir, args.stage, args.mode, args.expected_manifest_sha256, args.require_anchor, args.schema).run_all()
    except (OSError, ValueError) as e:
        print("usage/env error: %s" % e, file=sys.stderr)
        return 2
    out = args.out or os.path.join(args.run_dir, "validation.json")
    try:
        C.write_json(out, report)
    except OSError as e:
        print("cannot write %s: %s" % (out, e), file=sys.stderr)
        return 2
    print("GATE %s checks=%d failed=%d warnings=%d out=%s" % (report["overall"], report["counts"]["checks"],
                                                              report["counts"]["failed"], report["counts"]["warnings"], out))
    for c in report["checks"]:
        if c["result"] == "FAILED":
            print("  FAILED %s%s: %s" % (c["id"], " [%s]" % c["update_id"] if c["update_id"] else "", c["detail"]))
    return 0 if report["overall"] == "PASSED" else 1


if __name__ == "__main__":
    sys.exit(main())
