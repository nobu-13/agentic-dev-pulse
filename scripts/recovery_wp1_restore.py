#!/usr/bin/env python3
"""WP1 of the reproducible recovery: try to restore the Input Bundle of each analyzed version by a legitimate rebuild.

For every analyzed version (27) it
  1. reads CHANGELOG.md at the pinned `fixed_commit` through the registry-scoped Contents API (pinning.fetch_pinned_file, blob SHA verified),
  2. rebuilds the Input Bundle with the CURRENT generator (adp.agentic.build_analysis_input) from the live tag, release and CHANGELOG data,
     with the original clock (`prepared_at` as recorded in the committed record) and the input budget recorded in the earlier ingest-readiness evidence,
  3. compares the bundle hash with the manifest input_sha256 twice:
       LIVE        the rebuilt bundle as it comes out (release and tag list page hashes are those of today),
       COMMITTED   the same bundle after the runtime values that the committed record stores (raw_sha256 and http_status of the release and tag list
                   pages) are put back. Nothing is guessed: each value is read from committed evidence, never searched for,
  4. cross-checks the blob SHA against the earlier used-files audit (source-eligibility-final) and the section hash against the reuse matrix.
It records MATCH or MISMATCH only. There is no search over candidate inputs and no check is bypassed. Only hashes, SHAs, line ranges and JSON
paths are written, never CHANGELOG text. No model call, no write outside the output file.

Usage: python3 scripts/recovery_wp1_restore.py [--out FILE]
"""
import argparse
import copy
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
GEN_SRC = None
for _i, _arg in enumerate(sys.argv):
    if _arg == "--generator-src" and _i + 1 < len(sys.argv):
        GEN_SRC = os.path.abspath(sys.argv[_i + 1])
sys.path.insert(0, GEN_SRC or os.path.join(ROOT, "src"))

from adp import adapters as A  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import collection as C  # noqa: E402
from adp import inventory as INV  # noqa: E402
from adp import division as DV  # noqa: E402
from adp import pinning as PIN  # noqa: E402
from adp import pipeline as PL  # noqa: E402
from adp import plan as P  # noqa: E402
from adp.package import load_package  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import parse_iso, utc_now  # noqa: E402

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
USED = os.path.join(EVID, "source-eligibility-final", "used-files", "used-files-results.json")
READY = os.path.join(EVID, "source-eligibility-final", "ingest-readiness", "ingest-readiness.json")
OUT = os.path.join(EVID, "reproducible-recovery", "wp1", "restore-attempt.json")
PAGE_KEYS = ("raw_sha256", "http_status")
BF = os.path.join(EVID, "backfill-readiness")
CLOSURE = os.path.join(EVID, "backfill-closure")
MATRIX = os.path.join(EVID, "source-registry-activation", "wp1", "reuse-matrix.json")
REVISED = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def record_location(v):
    if v == "v2.12.0":
        return os.path.join(BF, "wp4-rev1", "record", "aidlc-release-v2.12.0.json")
    if v in REVISED:
        return os.path.join(CLOSURE, "tag-only-rev2", v, "record.json")
    return os.path.join(BF, "backfill", "versions", v, "record.json")


def load_record(path):
    d = rj(path)
    return d["record"] if "record" in d and "update_id" not in d else d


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


def generic(p):
    return re.sub(r"\[\d+\]", "[]", p)


def restore_committed_runtime(bundle, rec):
    """Put back the release and tag list page values that the committed record stores (not the CHANGELOG file entry)."""
    b = copy.deepcopy(bundle)
    by_id = {r["source_id"]: r for r in rec["source_references"]}
    changed = []
    for r in b["record_seed"]["source_references"]:
        old = by_id.get(r["source_id"])
        if old is None or r["source_id"] == "aidlc-git-files":
            continue
        for k in PAGE_KEYS:
            if k in old and r.get(k) != old[k]:
                changed.append("/record_seed/source_references[]/%s (%s)" % (k, r["source_id"]))
                r[k] = old[k]
    return b, changed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--generator-src", default=None, help="directory with an older adp package to use as the generator (default: the current one)")
    ap.add_argument("--bundle-dir", default=None, help="write each rebuilt bundle whose hash equals the manifest here (it holds CHANGELOG excerpts: keep it outside git)")
    ap.add_argument("--versions", default=None, help="comma separated versions to restore (default: all 27)")
    a = ap.parse_args(argv)
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    matrix = rj(MATRIX)
    used = {v["version"]: v for v in rj(USED)["versions"]}
    ready = {r["version"]: r for r in rj(READY)["rebuild"]}
    client = A.GhApiClient(include_headers=True)
    adapters = PL.github_adapters(reg, "aidlc", client, "initial", 10, set())
    store = C.PrivateStore()
    requests_note = "serial, paced by GhApiClient (1 s) and 1 s between CHANGELOG reads; stops on 403/429"
    rows, stopped = [], None
    try:
        col = C.collect_package(reg, "aidlc", adapters, now, store)
        DV.apply(cfg, col, reg)
        plan = P.build_plan(col, "recovery-wp1", now, published=None, open_prs=None, orphan_branches=None, max_updates=10 ** 6,
                            synthetic=False, prerelease_policy=cfg["prerelease_policy"])
        by_id = {m.update_id: m for m in col.candidates}
        decisions = {d["update_id"]: d for d in plan["candidates"]}
        cl = next((m.candidate for m in col.candidates if m.candidate.kind == "file" and m.candidate.title == cfg.get("changelog_file", "CHANGELOG.md")), None)
        only = set(a.versions.split(",")) if a.versions else None
        for e in matrix["analyzed"]:
            if only and e["version"] not in only:
                continue
            v, uid = e["version"], e["update_id"]
            row = {"version": v, "update_id": uid, "fixed_commit": e["fixed_commit"], "manifest_input_sha256": e["manifest_input_sha256"],
                   "manifest": e["manifest"]}
            rows.append(row)
            if stopped:
                row["status"] = "NOT_EXECUTED"
                row["detail"] = "stopped on HTTP %s" % stopped
                continue
            rec = load_record(record_location(v))
            now_v = parse_iso(rec["source_references"][0]["retrieved_at"])
            budget = (ready.get(v) or {}).get("max_input_chars_used")
            row["original_prepared_at_from_record"] = rec["source_references"][0]["retrieved_at"]
            row["max_input_chars_from_earlier_evidence"] = budget
            m = by_id.get(uid)
            if m is None or uid not in decisions:
                row["status"] = "NOT_RESTORABLE"
                row["detail"] = "the live tag and release listing no longer yields this update_id"
                continue
            time.sleep(1.0)
            pin = AG.resolve_pin(col, m.candidate, cl, adapters, reg, cfg)
            pin["prefixes"], pin["exact_paths"] = cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", [])
            pf = pin["file"]
            row["live_tag_commit"] = pin["commit_sha"]
            row["live_tag_commit_equals_fixed_commit"] = pin["commit_sha"] == e["fixed_commit"]
            if pf is None:
                row["status"] = "NOT_RESTORABLE"
                row["detail"] = "pin problem: %s" % (pin["problem"] or "none")[:80]
                continue
            cl_pinned = AG.pinned_changelog_candidate(cl, pf)
            facts = INV.section_facts(pf.text, v)
            used_blob = ((used.get(v) or {}).get("files") or [{}])[0].get("blob_sha")
            bundle = AG.build_analysis_input(m, decisions[uid], reg, col, now_v, cfg, gate_cfg, cl_pinned, False, budget, pin=pin, supplements=[])
            fixed, changed = restore_committed_runtime(bundle, rec)
            refs = {r["source_id"]: r for r in rec["source_references"]}
            git_ref = refs.get("aidlc-git-files", {})
            live_hash, committed_hash = AG.input_sha256(bundle), AG.input_sha256(fixed)
            stored_bundle = None
            for c in e["bundle"]["candidates"]:
                if c.get("matches_manifest_input_sha256"):
                    stored_bundle = rj(os.path.join(ROOT, c["path"]))
            diff_vs_stored = None
            if stored_bundle is not None:
                diff_vs_stored = sorted({generic(p) for p in diff_paths(fixed, stored_bundle)})
            row.update(
                status="REBUILT",
                changelog_blob_sha=pf.blob_sha, changelog_raw_sha256=pf.raw_sha256,
                blob_sha_equals_used_files_audit=(pf.blob_sha == used_blob) if used_blob else "UNKNOWN",
                used_files_audit_blob_sha=used_blob or "UNKNOWN",
                record_changelog_blob_sha=git_ref.get("blob_sha", "UNKNOWN"),
                blob_sha_equals_record=(pf.blob_sha == git_ref.get("blob_sha")) if git_ref.get("blob_sha") else "UNKNOWN",
                changelog_content_sha256_equals_record=cl_pinned.content_sha256 == git_ref.get("content_sha256"),
                changelog_raw_sha256_equals_record=pf.raw_sha256 == git_ref.get("raw_sha256"),
                release_or_tag_meta_content_sha256_equals_record=all(
                    r.get("content_sha256") == refs[r["source_id"]].get("content_sha256")
                    for r in bundle["record_seed"]["source_references"] if r["source_id"] in refs and r["source_id"] != "aidlc-git-files"),
                section_sha256=facts["section_sha256"] if facts else None,
                section_sha256_equals_reuse_matrix=(facts["section_sha256"] == e["work_item_changelog_section_sha256"]) if facts and e.get("work_item_changelog_section_sha256") else "UNKNOWN",
                section_range={"first_line": bundle["changelog_section"]["section_range"]["first_line"],
                               "last_line": bundle["changelog_section"]["section_range"]["last_line"]} if bundle["changelog_section"].get("section_range") else None,
                rebuilt_input_sha256_live=live_hash, live_equals_manifest=live_hash == e["manifest_input_sha256"],
                rebuilt_input_sha256_with_committed_runtime=committed_hash,
                committed_runtime_equals_manifest=committed_hash == e["manifest_input_sha256"],
                committed_runtime_values_restored=changed,
                diff_paths_vs_stored_bundle=diff_vs_stored,
                result="MATCH" if committed_hash == e["manifest_input_sha256"] else "MISMATCH")
            if a.bundle_dir and row["result"] == "MATCH":
                os.makedirs(a.bundle_dir, exist_ok=True)
                with open(os.path.join(a.bundle_dir, uid + ".json"), "w", encoding="utf-8") as f:
                    json.dump(fixed, f, indent=2, sort_keys=True, ensure_ascii=False)
                    f.write("\n")
    except (A.AdapterError, PIN.PinError) as ex:
        if getattr(ex, "http_status", None) in (403, 429):
            stopped = ex.http_status
        rows.append({"status": "STOPPED", "detail": str(ex)[:120]})
    finally:
        store.cleanup()
    counts = {}
    for r in rows:
        k = r.get("result") or r.get("status")
        counts[k] = counts.get(k, 0) + 1
    res = {"schema_version": "adp-recovery-restore-attempt/v1", "generator": ("adp package at %s" % os.path.relpath(GEN_SRC, ROOT) if GEN_SRC else "current adp.agentic.build_analysis_input"), "run_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
           "requests_note": requests_note, "stopped_on_http": stopped, "counts": counts, "versions": rows}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
