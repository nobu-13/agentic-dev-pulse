#!/usr/bin/env python3
"""WP5 (source-eligibility-final): ingest readiness of the 34 candidates under a FORMAL registry. Verification only.

Nothing is enabled, delivered or published. sources.json and past evidence are never written. Every ingest runs in a temporary copy of the
original run directory (work tree, outside git), with a registry that exists only in memory.

OFFLINE part (no network, no model):
  A. stored bundle hash == the hash in the record == the hash in the dual manifest (the Agent A/B/Integration outputs are bound to it)
  B. dual-ingest of the stored bundle and the stored A/B/Integration outputs under three registries:
       current   sources.json as committed (all aidlc sources disabled)
       proposed  sources.proposed.json as written (nothing approved)
       approved  the proposal plus a SYNTHETIC human approval applied in memory (verification only, name "synthetic-human")
     compared with the committed record and the committed Quality Gate result
  C. record file sha256, content_sha256 and review digest against the table of closure-report.md section 7
  D. Metadata-only records (7): rebuilt from the Inventory snapshot, mechanical gate under the three registries
REBUILD part (--rebuild, read-only GitHub REST, serial, paced): the Input Bundle of each analyzed version is rebuilt from the pinned
commit with the stored `prepared_at` as the clock; the live blob SHA of CHANGELOG.md is compared and every difference of the bundle hash is
classified as runtime metadata, API page dependent data, or content.
"""
import argparse
import copy
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from adp import adapters as A  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import metadata_only as MO  # noqa: E402
from adp import pipeline as PL  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp.package import load_package  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import canonical_json, parse_iso, read_json, sha256_text  # noqa: E402

EV = os.path.join(ROOT, "docs", "evidence", "phase-1")
BF = os.path.join(EV, "backfill-readiness")
FINAL = os.path.join(EV, "source-eligibility-final")
THREE = ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags")
REVISED = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")
SYNTH = "synthetic-human"
NEW_CLOCK = "2026-12-12T00:00:00Z"  # a later ingest day: shows which record fields move with the clock
RUNTIME_KEYS = {"prepared_at", "retrieved_at"}
API_PAGE_KEYS = {"raw_sha256", "http_status"}  # of the release/tag list pages (they change when any other release or tag changes)


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def work_dir(work, v):
    if v in REVISED:
        return os.path.join(work, "wp2-closure", v, "work")
    if v == "v2.12.0":
        return os.path.join(work, "wp4", "work-rev1")
    return os.path.join(work, "wp6", v, "work")


def record_path(v):
    if v in REVISED:
        return os.path.join(EV, "backfill-closure", "tag-only-rev2", v, "record.json")
    if v == "v2.12.0":
        return os.path.join(BF, "wp4-rev1", "record", "aidlc-release-v2.12.0.json")
    return os.path.join(BF, "backfill", "versions", v, "record.json")


def gate_path(v):
    if v in REVISED:
        return os.path.join(EV, "backfill-closure", "tag-only-rev2", v, "gate-result.json")
    if v == "v2.12.0":
        return os.path.join(BF, "wp4-rev1", "gate-result.json")
    return os.path.join(BF, "backfill", "versions", v, "gate-result.json")


def inner(d):
    return d["record"] if "record" in d and "update_id" not in d else d


def approve_in_memory(doc, who=SYNTH):
    """What a human decision would change, applied to a COPY in memory for verification. Never written. `who` is not a person."""
    d = copy.deepcopy(doc)
    for s in d["sources"]:
        if s["source_id"] in THREE:
            s.update(enabled=True, enabled_by=who, enabled_at="2026-12-11", verified_by=who, verified_at="2026-12-11", eligibility_status="ELIGIBLE")
            for p in ("processing_permission", "publication_permission"):
                if s[p]["state"] != "GRANTED":
                    s[p] = dict(s[p], state="GRANTED", basis=s[p]["basis"] + ["HUMAN_DECISION"])
            for c in s["conditions"]:
                c["satisfied"] = True
            if "final_eligibility" in s:  # synthetic stand-in for the human review record the registry requires once a source is enabled
                s["final_eligibility"] = dict(s["final_eligibility"], proposal_status="HUMAN_REVIEWED", approval={
                    "date": "2026-12-11", "approver_role": "synthetic", "channel": "CHAT_APPROVAL", "github_verified": False,
                    "scope": "SOURCE_USE_POLICY_ONLY", "items": ["synthetic"]})
    return d


def registries(now):
    cur = read_json(os.path.join(ROOT, "sources.json"))
    prop = read_json(os.path.join(FINAL, "sources.proposed.json"))
    return {"current": Registry(cur, now), "proposed": Registry(prop, now), "approved": Registry(approve_in_memory(prop), now)}


def diff_paths(a, b, p=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(p + "/" + k)
            else:
                out += diff_paths(a[k], b[k], p + "/" + k)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_paths(x, y, "%s[%d]" % (p, i))
    elif a != b:
        out.append(p)
    return out


TOOL_TAG_ONLY_PATHS = ("/candidate/github_release_exists", "/evidence_candidates[]/excerpt")  # closure WP2: status_line / github_release_exists fix


def classify_path(path, tag_only=False):
    leaf = path.rsplit("/", 1)[-1]
    generic = re.sub(r"\[\d+\]", "[]", path)
    if leaf in RUNTIME_KEYS:
        return "RUNTIME_METADATA"
    if leaf in API_PAGE_KEYS:
        return "API_PAGE_DEPENDENT"
    if tag_only and generic in TOOL_TAG_ONLY_PATHS:
        return "TOOL_VERSION_CHANGE"
    return "CONTENT"


def stored_budget(stored):
    """max_input_chars the stored bundle was built with, read from its own constraint text; None when it is the default."""
    for c in stored["changelog_section"].get("constraints", []):
        m = re.match(r"Input budget: (\d+) chars per chunk, (\d+) chars and (\d+) chunks per bundle", c)
        if m:
            total, chunks = int(m.group(2)), int(m.group(3))
            return total if (total != AG.MAX_INPUT_CHARS or chunks != AG.MAX_CHUNKS) else None
    return None


def closure_table():
    """version -> (content_sha256, record file sha256, review digest or None) from closure-report.md section 7."""
    txt = open(os.path.join(ROOT, "docs", "design", "phase-1", "backfill-readiness", "closure-report.md"), encoding="utf-8").read()
    rows = {}
    for m in re.finditer(r"^\| (v\d+\.\d+\.\d+) \| [^|]+ \| [^|]+ \| `([0-9a-f]{64})` \| `([0-9a-f]{64})` \| (`([0-9a-f]{64})`|n/a[^|]*) \|$", txt, re.M):
        rows[m.group(1)] = (m.group(2), m.group(3), m.group(5))
    return rows


def offline_one(v, work, regs, now_of, table):
    wd = work_dir(work, v)
    rp, gp = record_path(v), gate_path(v)
    committed_raw = read_json(rp)
    committed = inner(committed_raw)
    uid = committed["update_id"]
    bundle = read_json(os.path.join(wd, "analysis-input", uid + ".json"))
    man = read_json(os.path.join(wd, "dual-run-manifest.json"))
    r = {"version": v, "update_id": uid, "kind": "TAG_ONLY" if bundle["candidate"]["kind"] == "tag" else "FORMAL_RELEASE"}
    h = AG.input_sha256(bundle)
    r["A_bundle_hash"] = {"stored_bundle_sha256": h, "equals_record": committed["source_metadata"]["analysis"]["input_sha256"] == h,
                          "equals_dual_manifest": man["updates"][uid]["input_sha256"] == h,
                          "release_notes_body_used": bundle["release_notes_body_used"], "supplements": len(bundle["supplements"]),
                          "pin_status": bundle["provenance"]["pin_status"]}
    now = parse_iso(committed["retrieved_at"])
    old_gate = read_json(gp)
    r["B_ingest"] = {}
    for name, regkey, clock in (("current", "current", now), ("proposed", "proposed", now), ("approved", "approved", now),
                                ("approved_new_clock", "approved", parse_iso(NEW_CLOCK))):
        reg = regs[regkey]
        cfg, gate_cfg = load_package("aidlc", reg)
        with tempfile.TemporaryDirectory(prefix="adp-ready-") as t:
            shutil.copytree(wd, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns("run", "site-data", "dual-final"))
            try:
                s = DU.dual_ingest(reg, cfg, gate_cfg, t, clock, remote=None, published={}, overrides=None)
            except Exception as e:  # noqa: BLE001  (a refusal is a result, not a crash)
                r["B_ingest"][name] = {"error": "%s: %s" % (type(e).__name__, str(e)[:160])}
                continue
            row = {"accepted": uid in s["accepted"], "gate_verdict": s["gate_verdict"], "gate_reason_codes": sorted(s["gate_reason_codes"]),
                   "local_dry_run": s["local_dry_run"], "dual_refused": len(s["dual"]["refused"])}
            rec_new = os.path.join(t, "run", "updates", uid + ".json")
            if os.path.isfile(rec_new):
                new = read_json(rec_new)
                row["record_equals_committed"] = canonical_json(new) == canonical_json(committed)
                row["record_diff_paths"] = diff_paths(new, committed)[:10]
                row["review_digest_equals_committed"] = PC.review_digest(new) == PC.review_digest(committed)
                row["content_sha256_equals_committed"] = new["content_sha256"] == committed["content_sha256"]
            site = os.path.join(t, "site-data", "index.json")
            if os.path.isfile(site):
                row["site_local_dry_run_flag"] = bool(read_json(site).get("local_dry_run"))
            r["B_ingest"][name] = row
    ap = r["B_ingest"]["approved"]
    ap["committed_gate_verdict"] = old_gate["verdict"]
    ap["gate_matches_committed"] = ap.get("gate_verdict") == old_gate["verdict"] and ap.get("gate_reason_codes") == sorted(old_gate.get("reason_codes", []))
    t = table.get(v)
    sha = sha_file(rp)
    r["C_hashes"] = {"content_sha256": committed["content_sha256"], "record_file_sha256": sha, "review_digest": PC.review_digest(committed),
                     "matches_closure_table": bool(t) and t[0] == committed["content_sha256"] and t[1] == sha and (t[2] is None or t[2] == PC.review_digest(committed))}
    r["C_hashes"]["revision"] = "tag-only-rev2" if v in REVISED else ("wp4-rev1" if v == "v2.12.0" else "first candidate")
    return r


def metadata_only_part(inv, regs):
    out = []
    repo = inv["repo"]
    for v in inv["versions"]:
        if v["classification"] != "FORMAL_RELEASE" or v["changelog"]["state"] == "SECTION_FOUND":
            continue
        rec = MO.build_record(v, "aidlc", "aidlc-release-meta", repo)
        row = {"version": v["version"], "content_sha256": rec["content_sha256"], "contract_errors": MO.validate_record(rec), "gate": {}}
        for name, reg in regs.items():
            row["gate"][name] = sorted(c for c, _ in MO.gate_check(rec, reg))
        out.append(row)
    return out


def rebuild_one(v, work, regs, client):
    """Rebuild the Input Bundle from the pinned commit with the stored clock. Network: read-only GET through the registry guard."""
    wd = work_dir(work, v)
    stored_dir = os.path.join(wd, "analysis-input")
    uid = os.listdir(stored_dir)[0][:-5]
    stored = read_json(os.path.join(stored_dir, uid + ".json"))
    now = parse_iso(stored["prepared_at"])
    budget = stored_budget(stored)
    reg = regs["approved"]
    cfg, gate_cfg = load_package("aidlc", reg)
    adapters = PL.github_adapters(reg, "aidlc", client, "initial", 10, set())
    with tempfile.TemporaryDirectory(prefix="adp-rebuild-") as t:
        AG.prepare(reg, cfg, gate_cfg, adapters, now, t, select=[uid], max_input_chars=budget)
        new = read_json(os.path.join(t, "analysis-input", uid + ".json"))
    paths = diff_paths(new, stored)
    cats = {}
    for p in paths:
        cats.setdefault(classify_path(p, stored["candidate"]["kind"] == "tag"), []).append(p)
    sec_new, sec_old = new["changelog_section"], stored["changelog_section"]
    return {"version": v, "stored_bundle_sha256": AG.input_sha256(stored), "rebuilt_bundle_sha256": AG.input_sha256(new),
            "identical": not paths, "max_input_chars_used": budget, "blob_sha_equal": sec_new.get("blob_sha") == sec_old.get("blob_sha"),
            "commit_sha_equal": sec_new.get("commit_sha") == sec_old.get("commit_sha"),
            "changelog_chunks_equal": canonical_json(sec_new["chunks"]) == canonical_json(sec_old["chunks"]),
            "differences": {k: {"count": len(p), "paths": sorted({re.sub(r"\[\d+\]", "[]", x) for x in p})[:8]} for k, p in cats.items()},
            "content_difference_count": len(cats.get("CONTENT", [])), "only_api_page_or_runtime_differs": set(cats) <= {"API_PAGE_DEPENDENT", "RUNTIME_METADATA"}, "requests_note": "serial, paced by GhApiClient min_interval"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--rebuild", action="store_true", help="also rebuild bundles from the pinned commits (read-only network)")
    ap.add_argument("--versions", nargs="*")
    a = ap.parse_args(argv)
    inv = read_json(os.path.join(a.work, "inventory", "aidlc-inventory-snapshot.json"))
    assert sha_file(os.path.join(a.work, "inventory", "aidlc-inventory-snapshot.json")).startswith("4bb07d97")
    analyzed = [v["version"] for v in inv["versions"] if v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE") and v["changelog"]["state"] == "SECTION_FOUND"]
    if a.versions:
        analyzed = [v for v in analyzed if v in a.versions]
    now0 = parse_iso("2026-12-11T00:00:00Z")
    regs = registries(now0)
    table = closure_table()
    res = {"schema_version": "adp-ingest-readiness/v1", "registries": {"current": "sources.json (committed)", "proposed": "sources.proposed.json (unapproved)",
                                                                       "approved": "proposal + synthetic human approval in memory, verification only"},
           "synthetic_human_name": SYNTH, "versions": [offline_one(v, a.work, regs, None, table) for v in analyzed]}
    res["metadata_only"] = metadata_only_part(inv, {k: regs[k] for k in ("current", "proposed", "approved")})
    if a.rebuild:
        client = A.GhApiClient(include_headers=True)
        res["rebuild"] = [rebuild_one(v, a.work, regs, client) for v in analyzed]
    vs = res["versions"]
    res["summary"] = {
        "analyzed": len(vs), "metadata_only": len(res["metadata_only"]),
        "stored_bundle_hash_consistent": sum(1 for r in vs if r["A_bundle_hash"]["equals_record"] and r["A_bundle_hash"]["equals_dual_manifest"]),
        "closure_table_match": sum(1 for r in vs if r["C_hashes"]["matches_closure_table"]),
        "current_registry_accepted_with_gate": {k: sum(1 for r in vs if r["B_ingest"]["current"].get("gate_verdict") == k) for k in ("PASS", "REVIEW", "BLOCK")},
        "proposed_registry_gate": {k: sum(1 for r in vs if r["B_ingest"]["proposed"].get("gate_verdict") == k) for k in ("PASS", "REVIEW", "BLOCK")},
        "approved_registry_gate": {k: sum(1 for r in vs if r["B_ingest"]["approved"].get("gate_verdict") == k) for k in ("PASS", "REVIEW", "BLOCK")},
        "approved_gate_matches_committed": sum(1 for r in vs if r["B_ingest"]["approved"].get("gate_matches_committed")),
        "approved_record_byte_equal_committed": sum(1 for r in vs if r["B_ingest"]["approved"].get("record_equals_committed")),
        "new_clock_only_clock_fields_differ": sum(1 for r in vs if set(r["B_ingest"]["approved_new_clock"].get("record_diff_paths", ["x"])) <= {"/retrieved_at"}),
        "new_clock_content_sha256_unchanged": sum(1 for r in vs if r["B_ingest"]["approved_new_clock"].get("content_sha256_equals_committed")),
        "new_clock_review_digest_changed": sum(1 for r in vs if r["B_ingest"]["approved_new_clock"].get("review_digest_equals_committed") is False),
        "approved_local_dry_run_true": sum(1 for r in vs if r["B_ingest"]["approved"].get("local_dry_run")),
    }
    if a.rebuild:
        rb = res["rebuild"]
        res["summary"]["rebuild"] = {"rebuilt": len(rb), "hash_identical": sum(1 for r in rb if r["identical"]), "blob_sha_equal": sum(1 for r in rb if r["blob_sha_equal"]),
                                     "changelog_chunks_equal": sum(1 for r in rb if r["changelog_chunks_equal"]),
                                     "only_api_page_or_runtime_differs": sum(1 for r in rb if r["only_api_page_or_runtime_differs"]),
                                     "tool_version_change": [r["version"] for r in rb if "TOOL_VERSION_CHANGE" in r["differences"]],
                                     "versions_with_content_difference": [r["version"] for r in rb if r["content_difference_count"]]}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "ingest-readiness.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    print(json.dumps(res["summary"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
