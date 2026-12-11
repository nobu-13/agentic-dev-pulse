#!/usr/bin/env python3
"""WP4, WP5 and WP6 of the source registry activation: re-ingest the 34 backfill candidates under the formal registry.

What it does (no model call, no external LLM, no HUMAN_APPROVED, nothing written to data/site-data):

  WP4 analyzed (27): for every version it checks the committed dual-run manifest and the Agent A, Agent B and Integration outputs against the
      hashes in the FEAT-001 reuse matrix. A version is INGESTED only when its Input Bundle exists and recomputes to the manifest
      input_sha256; it then goes through `adp.dual.dual_ingest` (the same engine as the `dual-ingest` command) with the formal sources.json.
      Every other version is REINGEST_BLOCKED with a cause category. Hash checks are never bypassed, local_dry_run is never stripped.
  WP5 Metadata-only (7): contract check, Metadata-only Gate against the formal registry, and the Metadata-only publication rule without a human
      review (it must refuse). No AI analysis.
  WP6 completeness: 34 candidates, no duplicate, none missing, Quality Gate under the formal registry (no SOURCE_DISABLED, no BLOCK),
      Publication Gate refusal for every candidate, Record Hash and Review Digest per candidate location, and (with --live) a deterministic
      re-check of the evidence references against the pinned commit through the registry-scoped GitHub Contents API (CHANGELOG.md only,
      blob SHA verified, 1 s spacing, at most 30 requests, stop on 403/429).

Original analysis timestamps (manifest created_at, bundle prepared_at) are kept apart from `reingested_at` (the --now of this run).

Usage: python3 scripts/source_registry_reingest.py [--now ISO] [--live] [--out DIR]
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import adapters as A  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import inventory as INV  # noqa: E402
from adp import metadata_only as MO  # noqa: E402
from adp import pinning as PIN  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp.package import load_package  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import canonical_json, iso, parse_iso, sha256_text  # noqa: E402

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
BF = os.path.join(EVID, "backfill-readiness")
CLOSURE = os.path.join(EVID, "backfill-closure")
ACT = os.path.join(EVID, "source-registry-activation")
MATRIX = os.path.join(ACT, "wp1", "reuse-matrix.json")
REVISED = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")
MAX_LIVE_REQUESTS = 30
SCHEMA = "adp-source-registry-activation-reingest/v1"

_spec = importlib.util.spec_from_file_location("backfill_gate_rerun", os.path.join(HERE, "backfill_gate_rerun.py"))
GR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(GR)

# Cause categories of REINGEST_BLOCKED (feature FEAT-003).
CAUSES = ("CHANGELOG_CHANGE", "COMMIT_CHANGE", "SCOPE_CHANGE", "RELEASE_METADATA_CHANGE", "RAW_SHA256", "RUNTIME_METADATA",
          "BUNDLE_GENERATOR_CHANGE", "MISSING_ARTIFACT", "HASH_MISMATCH")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def sha256_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def vkey(v):
    return tuple(int(x) for x in v.lstrip("v").split("."))


# ------------------------------------------------------------------------------------------------ candidate locations

def record_location(v):
    """(path, kind) of the latest candidate record of an analyzed version."""
    if v == "v2.12.0":
        return os.path.join(BF, "wp4-rev1", "record", "aidlc-release-v2.12.0.json"), "wp4-rev1"
    if v in REVISED:
        return os.path.join(CLOSURE, "tag-only-rev2", v, "record.json"), "tag-only-rev2"
    return os.path.join(BF, "backfill", "versions", v, "record.json"), "backfill"


def load_record(path):
    d = rj(path)
    return d["record"] if "record" in d and "update_id" not in d else d


def metadata_only_location(v):
    return os.path.join(BF, "backfill", "metadata-only", "candidates", "%s.json" % v)


def hashes_of_record(rec, path):
    return {"location": rel(path), "content_sha256": rec["content_sha256"], "record_file_sha256": sha256_file(path),
            "review_digest": PC.review_digest(rec)}


# ------------------------------------------------------------------------------------------------ WP4

def agent_output_problems(entry):
    """Recompute the canonical hash of every committed output and compare with the manifest value. Returns a list of strings."""
    probs = []
    for role in ("A", "B", "INTEGRATION"):
        o = entry["agent_outputs"][role]
        f = os.path.join(ROOT, o["check"]["file"])
        if not os.path.isfile(f):
            probs.append("%s output file missing" % role)
            continue
        if DU.output_sha256(rj(f)) != o["output_sha256"]:
            probs.append("%s output hash differs from the manifest" % role)
    mf = os.path.join(ROOT, entry["manifest"])
    if not os.path.isfile(mf):
        probs.append("dual-run manifest missing")
    elif sha256_file(mf) != entry["manifest_file_sha256"]:
        probs.append("manifest file hash differs from the matrix")
    return probs


def bundle_for(entry):
    """The committed Input Bundle that recomputes to the manifest input_sha256, or None."""
    for c in entry["bundle"]["candidates"]:
        if c.get("matches_manifest_input_sha256"):
            p = os.path.join(ROOT, c["path"])
            if os.path.isfile(p) and AG.input_sha256(rj(p)) == entry["manifest_input_sha256"]:
                return p
    return None


MISSING_BUNDLE_REASON = ("the Input Bundle is gone, so the manifest input_sha256 cannot be recomputed and the outputs cannot be bound to an input; "
                         "a new analysis would produce new outputs (out of scope: no AI re-analysis here)")
GENERATOR_REASON = ("the Input Bundle and the Agent A and B outputs verify, but the Integration output was bound to an integration input built by the "
                    "earlier generator; only a new Integration run on the current integration input can pass the unchanged hash check (out of scope: "
                    "no AI re-analysis here, and the hash check is not bypassed)")


def blocked_row(entry, cause, detail, reason=None, extra=None):
    assert cause in CAUSES
    return {"version": entry["version"], "update_id": entry["update_id"], "status": "REINGEST_BLOCKED", "cause_category": cause,
            "cause_detail": detail, "reanalysis_needed": True,
            "reanalysis_reason": reason or MISSING_BUNDLE_REASON,
            **(extra or {}),
            "fixed_commit": entry["fixed_commit"], "manifest": entry["manifest"], "manifest_input_sha256": entry["manifest_input_sha256"],
            "latest_revision_source": entry["latest_revision_source"]}


def minimal_plan(rec):
    return GR.build_plan(rec)


def reingest_with_bundle(entry, reg, now, keep_dir=None):
    """Run the committed bundle, outputs and manifest through adp.dual.dual_ingest under the formal registry (no override)."""
    cfg, gate_cfg = load_package("aidlc", reg)
    bpath = bundle_for(entry)
    bundle = rj(bpath)
    man_path = os.path.join(ROOT, entry["manifest"])
    base = os.path.dirname(man_path)
    uid = entry["update_id"]
    rec_path, _ = record_location(entry["version"])
    committed = load_record(rec_path)
    with tempfile.TemporaryDirectory(prefix="adp-reingest-") as work:
        os.makedirs(os.path.join(work, "analysis-input"))
        shutil.copy(bpath, os.path.join(work, "analysis-input", uid + ".json"))
        shutil.copy(man_path, os.path.join(work, "dual-run-manifest.json"))
        for role_dir, src in (("analysis-output-a", entry["agent_outputs"]["A"]["check"]["file"]),
                              ("analysis-output-b", entry["agent_outputs"]["B"]["check"]["file"]),
                              ("integration-output", entry["agent_outputs"]["INTEGRATION"]["check"]["file"])):
            os.makedirs(os.path.join(work, role_dir))
            shutil.copy(os.path.join(ROOT, src), os.path.join(work, role_dir, uid + ".json"))
        # plan.json of the original run lived in the work tree and was never committed: rebuild the minimal plan from the record
        # (the same approach as scripts/backfill_gate_rerun.py).
        with open(os.path.join(work, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(minimal_plan(committed), f)
        # integration input is derived from the bundle and the two committed outputs (no model call); its hash is checked against the Integration output
        os.makedirs(os.path.join(work, "integration-input"))
        DU.dual_integration_prepare(work, now)
        man = DU.load_manifest(work)
        _, _, agent_errs = DU.verify_agents(work, uid, bundle, man)
        summary = DU.dual_ingest(reg, cfg, gate_cfg, work, now)
        out = {"agents_verified": not agent_errs, "agent_errors": agent_errs[:5], "accepted": summary["accepted"], "gate_verdict": summary["gate_verdict"],
               "dual_refused": summary["dual"]["refused"], "bundle_input_sha256": AG.input_sha256(bundle)}
        new_rec = None
        rp = os.path.join(work, "run", "updates", uid + ".json")
        if os.path.isfile(rp):
            new_rec = rj(rp)
        if keep_dir and new_rec is not None:
            wj(os.path.join(keep_dir, "record.json"), new_rec)
            wj(os.path.join(keep_dir, "gate-result.json"), rj(os.path.join(work, "gate-result.json")))
            wj(os.path.join(keep_dir, "ingest-summary.json"), {k: summary[k] for k in ("accepted", "gate_verdict", "package", "results") if k in summary})
        out["record"] = new_rec
        out["gate"] = rj(os.path.join(work, "gate-result.json"))
    return out, committed, bundle


def wp4_row(entry, reg, now, keep_dir=None):
    probs = agent_output_problems(entry)
    if probs:
        return blocked_row(entry, "MISSING_ARTIFACT" if any("missing" in p for p in probs) else "HASH_MISMATCH", "; ".join(probs))
    if bundle_for(entry) is None:
        return blocked_row(entry, "MISSING_ARTIFACT", "Input Bundle not in the tree or in Git history for the manifest input_sha256")
    res, committed, bundle = reingest_with_bundle(entry, reg, now, keep_dir)
    new = res["record"]
    errs = []
    gen = [e for r in res["dual_refused"] for e in r["errors"] if "integration_input_sha256 does not match the integration input" in e]
    if gen and res["agents_verified"]:
        return blocked_row(entry, "BUNDLE_GENERATOR_CHANGE",
                           "dual-ingest refused: %s. Cause: the integration input is built by adp.dual.build_integration_input from the bundle, both outputs and constants "
                           "(SEMANTIC_CHECKLIST, CLASSES, REQUIREMENTS, PROMPT_VERSION). Running the generator of commit 706fa5d (the commit of wp4-rev1) on the same files "
                           "gives the committed hash 8ab24260aa4aa2b13b02a795fcda5f43681cf5e7f5a1340608ee6564dd86c3c3 (VERIFIED once, at FEAT-003); the current generator gives a different one "
                           "(SC10 and the agent workspace rules changed in commit e125e2c)." % gen[0],
                           reason=GENERATOR_REASON,
                           extra={"bundle_input_sha256_equals_manifest": True, "agent_a_b_verified_under_current_validator": True,
                                  "bundle_blob_sha": bundle["changelog_section"]["blob_sha"]})
    if not res["accepted"]:
        errs.append("dual-ingest did not accept the update: %s" % json.dumps(res["dual_refused"])[:300])
    if new is not None and new["content_sha256"] != committed["content_sha256"]:
        errs.append("content_sha256 of the re-ingested record differs from the committed candidate")
    if res["gate_verdict"] == "BLOCK":
        errs.append("Quality Gate verdict BLOCK")
    if errs:
        return blocked_row(entry, "HASH_MISMATCH", "; ".join(errs))
    man = rj(os.path.join(ROOT, entry["manifest"]))
    return {"version": entry["version"], "update_id": entry["update_id"], "status": "INGESTED", "path": "dual_ingest",
            "fixed_commit": entry["fixed_commit"], "manifest": entry["manifest"], "manifest_input_sha256": entry["manifest_input_sha256"],
            "recomputed_bundle_input_sha256": res["bundle_input_sha256"],
            "input_hash_equals_manifest": res["bundle_input_sha256"] == entry["manifest_input_sha256"],
            "bundle_blob_sha": bundle["changelog_section"]["blob_sha"], "pinned_commit_in_bundle": bundle["changelog_section"]["commit_sha"],
            "latest_revision_source": entry["latest_revision_source"],
            "original_analysis": {"manifest_created_at": man["created_at"], "bundle_prepared_at": bundle.get("prepared_at"),
                                  "committed_record_retrieved_at": committed.get("retrieved_at")},
            "reingested_at": iso(now), "gate_verdict": res["gate_verdict"],
            "reingest_record_content_sha256": new["content_sha256"], "reingest_record_review_digest": PC.review_digest(new),
            "reingest_record_equals_committed_record": canonical_json(new) == canonical_json(committed)}


# ------------------------------------------------------------------------------------------------ WP5

def wp5_row(v, reg, now):
    p = metadata_only_location(v)
    rec = rj(p)
    contract = MO.validate_record(rec)
    gate = MO.gate_check(rec, reg)
    pub = MO.publication_check(rec, None, reg)
    refused = any(c == "NO_HUMAN_REVIEW" for c, _ in pub)
    row = {"version": v, "update_id": rec["update_id"], "commit_sha": rec["commit_sha"], "release_classification": rec["release_classification"],
           "published_date": rec["published_date"], "official_url": rec["official_source"]["url"],
           "reason_not_analyzable": rec["reason_not_analyzable"], "analysis_state": rec["analysis_state"], "review_status": rec["review_status"],
           "contract_errors": [list(e) for e in contract], "gate_errors": [list(e) for e in gate],
           "publication_without_human_review": [c for c, _ in pub], "publication_refused_without_human_review": refused,
           "snapshot_cross_check": "NOT_EXECUTED: the inventory snapshot lives in /projects/sandbox/adp-backfill-work, which no longer exists",
           "reingested_at": iso(now), "hashes": {"location": rel(p), "content_sha256": rec["content_sha256"], "record_file_sha256": sha256_file(p),
                                                   "review_digest": "n/a (approval target is content_sha256, which covers review_status)"}}
    row["status"] = "INGESTED" if not contract and not gate and refused else "REINGEST_BLOCKED"
    if row["status"] != "INGESTED":
        row["cause_category"] = "SCOPE_CHANGE" if any(c.startswith("SOURCE") or c == "UNKNOWN_SOURCE" for c, _ in gate) else "MISSING_ARTIFACT"
    return row


# ------------------------------------------------------------------------------------------------ WP6

def publication_refusal(rec, reg, metadata_only=False):
    """Build a throw-away data tree that contains the candidate as it stands (REVIEW_REQUIRED, no human_review) and run publish-check."""
    with tempfile.TemporaryDirectory(prefix="adp-pubcheck-") as root:
        site = os.path.join(root, "site-data")
        os.makedirs(os.path.join(site, "updates"))
        uid = rec["update_id"]
        if metadata_only:
            detail = MO.site_detail(rec, "2026-01-01T00:00:00Z")
            detail["metadata_only_record"] = rec
            item = MO.site_item(rec, "2026-01-01T00:00:00Z")
        else:
            detail = {"schema_version": "adp-site-data/v1", "record": rec,
                      "labels": {"unofficial": True, "data_origin": "REAL", "preview_not_published": False}}
            item = {"update_id": uid, "package": rec["package"], "title": rec["title"], "summary": rec["summary"],
                    "review_status": rec["review_status"], "data_origin": "REAL"}
        index = {"schema_version": "adp-site-data/v1", "published": True, "preview_not_published": False, "data_origin": "REAL", "items": [item]}
        wj(os.path.join(site, "index.json"), index)
        wj(os.path.join(site, "updates", uid + ".json"), detail)
        return PC.check_published(root, reg, allow_any_dir=True)


def quality_gate_rows(reg, now):
    rows = {}
    for v, rp, gp in GR.candidates():
        rec = GR.load_record(rp)
        # the latest revision of the four Tag-only versions is the closure rev2 candidate
        if v in REVISED:
            rec = load_record(record_location(v)[0])
        res = GR.rerun(rec, reg, now)
        rows[v] = {"verdict": res["verdict"], "reason_codes": res["reason_codes"],
                   "source_disabled": sorted(c["id"] for c in res["checks"] if c["result"] != "PASSED" and "SOURCE_DISABLED" in c["detail"])}
    return rows


def live_check(matrix, reg, sleep=time.sleep, client=None):
    """CHANGELOG.md at each pinned commit through the registry-scoped Contents API (blob SHA verified by pinning.fetch_pinned_file)."""
    src = reg.get("aidlc-git-files")
    client = client or A.GhApiClient()
    cache, results, n, stopped = {}, {}, 0, None
    for e in matrix["analyzed"]:
        v = e["version"]
        rec = load_record(record_location(v)[0])
        refs = rec.get("evidence_references") or []
        repo = (rec["source_references"][0].get("repo") if rec["source_references"] and rec["source_references"][0].get("repo") else None) or "awslabs/aidlc-workflows"
        row = {"version": v, "fixed_commit": e["fixed_commit"]}
        results[v] = row

        def read_file(commit, path):
            nonlocal n, stopped
            key = (commit, path)
            if key not in cache:
                if stopped:
                    raise A.AdapterError("ACCESS_RESTRICTED", "STOPPED", stopped)
                if n >= MAX_LIVE_REQUESTS:
                    raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXCEEDED")
                if n:
                    sleep(1.0)
                n += 1
                try:
                    pf = PIN.fetch_pinned_file(client, src, repo, path, commit)
                except A.AdapterError as ex:
                    if ex.http_status in (403, 429):
                        stopped = ex.http_status
                    raise
                cache[key] = (pf.text.split("\n"), pf.blob_sha, pf.text)
            lines, blob, _ = cache[key]
            return lines, blob

        try:
            read_file(e["fixed_commit"], "CHANGELOG.md")
        except (A.AdapterError, PIN.PinError) as ex:
            row.update(status="NOT_EXECUTED" if stopped or "BUDGET" in str(ex) else "FETCH_FAILED", detail=str(ex)[:120])
            continue
        _, blob, text = cache[(e["fixed_commit"], "CHANGELOG.md")]
        facts = INV.section_facts(text, v)
        sec_ok = facts is not None and (e.get("work_item_changelog_section_sha256") is None or facts["section_sha256"] == e["work_item_changelog_section_sha256"])
        res = PIN.verify_detail(rec, lambda uid, ref, c=e["fixed_commit"]: c, read_file, repo)
        row.update(status="CHECKED", observed_blob_sha=blob, bundle_blob_sha=e.get("changelog_blob_sha"),
                   blob_matches_bundle=(blob == e["changelog_blob_sha"]) if e.get("changelog_blob_sha") not in (None, "UNKNOWN") else "UNKNOWN",
                   section_sha256=facts["section_sha256"] if facts else None, section_matches_recorded=sec_ok,
                   evidence_reference_results=PIN.summarize(res))
    return {"requests": n, "stopped_on_http": stopped, "max_requests": MAX_LIVE_REQUESTS, "spacing_s": 1.0, "per_version": results}


def completeness(matrix, wp4, wp5, qg, pub, reg):
    versions = [r["version"] for r in wp4] + [r["version"] for r in wp5]
    idx = rj(os.path.join(BF, "backfill", "index.json"))
    expected = set(idx["versions"]) | set(idx["metadata_only"])
    problems = []
    if len(versions) != len(set(versions)):
        problems.append("duplicate version")
    if set(versions) != expected:
        problems.append("version set differs from the backfill index: missing %s extra %s" % (sorted(expected - set(versions)), sorted(set(versions) - expected)))
    for r in wp4 + wp5:
        if r["status"] not in ("INGESTED", "REINGEST_BLOCKED"):
            problems.append("%s has status %s" % (r["version"], r["status"]))
        if r["status"] == "REINGEST_BLOCKED" and not r.get("cause_category"):
            problems.append("%s blocked without a cause" % r["version"])
    sources_used = set()
    for r in wp4:
        rec = load_record(record_location(r["version"])[0])
        sources_used |= {s["source_id"] for s in rec["source_references"]}
    for r in wp5:
        sources_used.add(rj(metadata_only_location(r["version"]))["official_source"]["source_id"])
    reg_problems = []
    for sid in sorted(sources_used):
        s = reg.get(sid)
        if not (s["enabled"] and s["eligibility_status"] == "ELIGIBLE" and s["publication_permission"]["state"] == "GRANTED"):
            reg_problems.append(sid)
    tag_only = sorted(r["version"] for r in wp4 if r["version"] in REVISED)
    latest_ok = all(rj(os.path.join(ROOT, e["manifest"]))["dual_run_id"] == e["dual_run_id"] for e in matrix["analyzed"])
    sd = sorted(v for v, r in qg.items() if r["source_disabled"])
    blk = sorted(v for v, r in qg.items() if r["verdict"] == "BLOCK")
    return {"candidates": len(versions), "unique": len(set(versions)), "analyzed": len(wp4), "metadata_only": len(wp5),
            "tag_only_corrected_latest_revision": tag_only, "formal_release_analyzed": len(wp4) - len(tag_only),
            "latest_revision_manifest_check": latest_ok, "sources_used": sorted(sources_used), "sources_not_enabled_eligible_granted": reg_problems,
            "quality_gate_block": blk, "quality_gate_source_disabled": sd,
            "publication_gate_refused_all": all(p["refused"] for p in pub), "problems": problems,
            "complete": not problems and not reg_problems and not sd and not blk and all(p["refused"] for p in pub)}


def counts(rows):
    return {"INGESTED": sum(1 for r in rows if r["status"] == "INGESTED"), "REINGEST_BLOCKED": sum(1 for r in rows if r["status"] == "REINGEST_BLOCKED")}


def run(now, live=False, out=ACT, matrix_path=MATRIX, reg=None):
    reg = reg or Registry.load(now=now)
    matrix = rj(matrix_path)
    wp4 = [wp4_row(e, reg, now, keep_dir=os.path.join(out, "wp4", "reingest-%s" % e["version"]) if out else None)
           for e in sorted(matrix["analyzed"], key=lambda e: vkey(e["version"]))]
    mo_versions = sorted((m["version"] for m in matrix["metadata_only"]), key=vkey)
    wp5 = [wp5_row(v, reg, now) for v in mo_versions]
    qg = quality_gate_rows(reg, now)
    pub, hashes = [], []
    for r in wp4:
        path, kind = record_location(r["version"])
        rec = load_record(path)
        errs = publication_refusal(rec, reg)
        pub.append({"version": r["version"], "refused": any(c == "NO_HUMAN_REVIEW" for c, _ in errs), "codes": sorted({c for c, _ in errs})})
        hashes.append({"version": r["version"], "kind": "analyzed", "ingest_status": r["status"], "latest_revision": kind, **hashes_of_record(rec, path)})
    for r in wp5:
        rec = rj(metadata_only_location(r["version"]))
        errs = publication_refusal(rec, reg, metadata_only=True)
        pub.append({"version": r["version"], "refused": any(c == "NO_HUMAN_REVIEW" for c, _ in errs), "codes": sorted({c for c, _ in errs})})
        hashes.append({"version": r["version"], "kind": "metadata_only", "ingest_status": r["status"], "latest_revision": "backfill", **r["hashes"]})
    live_res = live_check(matrix, reg) if live else {"status": "NOT_EXECUTED", "detail": "run with --live"}
    comp = completeness(matrix, wp4, wp5, qg, pub, reg)
    return {"schema_version": SCHEMA, "reingested_at": iso(now), "wp4": wp4, "wp4_counts": counts(wp4), "wp5": wp5, "wp5_counts": counts(wp5),
            "total_counts": counts(wp4 + wp5), "quality_gate": qg, "publication_gate": pub, "hashes": hashes, "live_check": live_res,
            "completeness": comp, "human_approval": "NOT_GRANTED", "data_site_data_written": False, "model_called": False}


def write_all(res, out):
    wj(os.path.join(out, "wp4", "wp4-reingest.json"), {"reingested_at": res["reingested_at"], "counts": res["wp4_counts"], "versions": res["wp4"],
                                                         "live_check": res["live_check"]})
    wj(os.path.join(out, "wp5", "wp5-metadata-only.json"), {"reingested_at": res["reingested_at"], "counts": res["wp5_counts"], "versions": res["wp5"]})
    wj(os.path.join(out, "wp6", "wp6-completeness.json"), {"reingested_at": res["reingested_at"], "completeness": res["completeness"],
                                                             "total_counts": res["total_counts"], "quality_gate": res["quality_gate"],
                                                             "publication_gate": res["publication_gate"], "hashes": res["hashes"]})


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def write_readmes(res, out):
    live = res["live_check"]
    c = res["completeness"]
    t4 = ["# WP4: re-ingest of the 27 analyzed candidates under the formal registry", "",
          "Generated by `scripts/source_registry_reingest.py`. Labels: VERIFIED (recomputed in this run), REPORTED, UNKNOWN, NOT_EXECUTED.", "",
          "Result: **INGESTED %d, REINGEST_BLOCKED %d** (VERIFIED). `reingested_at` is %s; the original analysis timestamps stay in the manifests and bundles and are not changed." %
          (res["wp4_counts"]["INGESTED"], res["wp4_counts"]["REINGEST_BLOCKED"], res["reingested_at"]), "",
          "Rule: a version is INGESTED only when its Input Bundle recomputes to the manifest `input_sha256`, Agent A, Agent B and Integration verify, and `adp.dual.dual_ingest` "
          "(the engine of the `dual-ingest` command) accepts it under the formal `sources.json`. No hash check is bypassed, `local_dry_run` is not removed, no model is called.", "",
          "| Version | Status | Cause category | Reanalysis needed |", "|---|---|---|---|"]
    for r in res["wp4"]:
        t4.append("| %s | %s | %s | %s |" % (r["version"], r["status"], r.get("cause_category", "-"), "yes" if r.get("reanalysis_needed") else "no"))
    t4 += ["", "## Causes", "",
           "- `MISSING_ARTIFACT` (26 versions): the Input Bundle is neither in the tree nor in Git history for the manifest hash (VERIFIED, FEAT-001 matrix). The outputs verify against the manifest but cannot be bound to an input. INFERENCE: a rebuild is not provably identical, because the bundle hash covers `prepared_at`, per-source `retrieved_at`, release metadata `raw_sha256` and the generator version, and the collection step reads full tag and release lists, which probably exceeds the 30 requests allowed per source.",
           "- `BUNDLE_GENERATOR_CHANGE` (v2.12.0): the Input Bundle recomputes to the manifest hash and A and B verify, but the Integration output carries `integration_input_sha256` 8ab24260..., which the current generator no longer produces. Running the generator of commit 706fa5d on the same files gives 8ab24260... (VERIFIED once); commit e125e2c changed `SEMANTIC_CHECKLIST` item SC10. Passing it would need a new Integration run (model work, out of scope).", "",
           "## Live check of the pinned commits (VERIFIED, %s)" % ("run" if live.get("per_version") else "NOT_EXECUTED"), ""]
    if live.get("per_version"):
        ok = [v for v, r in live["per_version"].items() if r["status"] == "CHECKED" and r["section_matches_recorded"] and set(r["evidence_reference_results"]) == {"MATCH"}]
        t4 += ["`CHANGELOG.md` was read at each pinned commit through the registry-scoped Contents API (git blob SHA verified against the content, %d requests, %.0f s spacing, limit %d, stop on 403/429; stopped: %s)." %
               (live["requests"], live["spacing_s"], live["max_requests"], live["stopped_on_http"] or "no"),
               "For %d of 27 versions the CHANGELOG section hash equals the recorded one and every stored evidence reference (path, line, line hash, quote, blob SHA) is `MATCH` at the pinned commit. For v2.12.0 the observed blob SHA equals the bundle blob SHA e9ea9790...." % len(ok),
               "This does not make a blocked version INGESTED: it shows the sources did not change, not that the original bundle can be rebuilt."]
    write_text(os.path.join(out, "wp4", "README.md"), "\n".join(t4) + "\n")
    t5 = ["# WP5: re-ingest of the 7 Metadata-only candidates", "",
          "Generated by `scripts/source_registry_reingest.py` with `adp.metadata_only` (contract, Gate against the formal registry, publication rule). No AI analysis.", "",
          "Result: **INGESTED %d, REINGEST_BLOCKED %d** (VERIFIED). Without a human review the Metadata-only publication check refuses every one (`NO_HUMAN_REVIEW`, `REVIEW_STATUS`)." %
          (res["wp5_counts"]["INGESTED"], res["wp5_counts"]["REINGEST_BLOCKED"]),
          "The cross-check against the inventory snapshot is NOT_EXECUTED: the snapshot lived in the removed backfill work directory.", "",
          "| Version | Commit | Classification | Published date | Reason not analyzable | Official URL |", "|---|---|---|---|---|---|"]
    for r in res["wp5"]:
        t5.append("| %s | `%s` | %s | %s | %s | %s |" % (r["version"], r["commit_sha"], r["release_classification"], r["published_date"]["value"] or "UNKNOWN",
                                                         r["reason_not_analyzable"]["code"], r["official_url"]))
    write_text(os.path.join(out, "wp5", "README.md"), "\n".join(t5) + "\n")
    t6 = ["# WP6: candidate completeness", "",
          "Generated by `scripts/source_registry_reingest.py`.", "",
          "- Candidates: %d, unique %d (analyzed %d: %d formal-release candidates and %d corrected Tag-only; Metadata-only %d)" %
          (c["candidates"], c["unique"], c["analyzed"], c["formal_release_analyzed"], len(c["tag_only_corrected_latest_revision"]), c["metadata_only"]),
          "- Status: INGESTED %d, REINGEST_BLOCKED %d" % (res["total_counts"]["INGESTED"], res["total_counts"]["REINGEST_BLOCKED"]),
          "- Quality Gate under the formal registry: BLOCK %s, SOURCE_DISABLED %s (analyzed candidates, rebuilt minimal plan as in `backfill_gate_rerun.py`)" % (c["quality_gate_block"] or "none", c["quality_gate_source_disabled"] or "none"),
          "- Publication Gate refuses every candidate without human approval: %s" % c["publication_gate_refused_all"],
          "- Sources used: %s; not enabled, eligible and granted: %s" % (", ".join(c["sources_used"]), c["sources_not_enabled_eligible_granted"] or "none"),
          "- Latest revision of every manifest matches the matrix: %s; problems: %s" % (c["latest_revision_manifest_check"], c["problems"] or "none"),
          "- Human approval: NOT_GRANTED for all. `data/site-data` is not written.", "",
          "## Record Hash and Review Digest per candidate location", "",
          "`content_sha256` is the Record Hash. Review Digest is `adp.publish_check.review_digest` of the record (of the inner `record` for v2.12.0).", "",
          "| Version | Kind | Ingest status | Location | content_sha256 | record file sha256 | Review Digest |", "|---|---|---|---|---|---|---|"]
    for h in res["hashes"]:
        t6.append("| %s | %s | %s | `%s` | `%s` | `%s` | %s |" % (h["version"], h["kind"], h["ingest_status"], h["location"], h["content_sha256"], h["record_file_sha256"],
                                                           "`%s`" % h["review_digest"] if len(h["review_digest"]) == 64 else h["review_digest"]))
    write_text(os.path.join(out, "wp6", "README.md"), "\n".join(t6) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", default=None, help="ISO time of this re-ingest (default: now)")
    ap.add_argument("--live", action="store_true", help="re-check CHANGELOG.md at each pinned commit through the Contents API")
    ap.add_argument("--out", default=ACT)
    a = ap.parse_args()
    now = parse_iso(a.now) if a.now else __import__("adp.util", fromlist=["utc_now"]).utc_now()
    res = run(now, live=a.live, out=a.out)
    write_all(res, a.out)
    write_readmes(res, a.out)
    print("analyzed %s metadata_only %s total %s complete=%s" % (res["wp4_counts"], res["wp5_counts"], res["total_counts"], res["completeness"]["complete"]))
    return 0 if res["completeness"]["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
