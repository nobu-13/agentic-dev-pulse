#!/usr/bin/env python3
"""Closure WP2: Tag-only wording revision for v2.1.4, v2.1.6, v2.1.7 and v2.3.0 (new candidate revisions, new directories).

What this is. A deterministic wording fix of the four Integration outputs under the existing dual-agent tooling. It is NOT a new
analysis: Agent A, Agent B, the input bundle and every claim other than the named ones stay as they were. The orchestrator
applies fixed wording from the table below. No separate Integration agent was started for it, so the independence of the revised
Integration output is NOT_GUARANTEED, and it is recorded as an orchestrator revision (session label `orchestrator-closure-wp2-<v>`).

Steps per version (all existing commands; nothing is pushed, approved or published):
  1. copy the work dir without ingest products, build an Integration workspace with `dual-workspace` and put the previous
     Integration output into it (as `backfill_batch.prepare_revision` does)
  2. write REVISION_REQUEST.md (structured facts: release classification, github_release_exists, the claims to change)
  3. apply the fixed wording to the Integration output (only the claims in WORDING and, for v2.1.6, one summary sentence)
  4. `agent-check`, `dual-collect`, `dual-register-run --revision`, `dual-ingest --local-enable` (Quality Gate), `deliver` dry run
  5. collect the new candidate and a field-level diff into docs/evidence/phase-1/backfill-closure/tag-only-rev2/<version>/

Usage: python3 scripts/closure_tagonly_revision.py [--work-root DIR] [--out DIR] [--version V ...]
Past evidence under docs/evidence/phase-1/backfill-readiness/ is read-only for this script.
"""
import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import dual as DU  # noqa: E402
from adp.util import read_json, write_json  # noqa: E402

WORK = "/projects/sandbox/adp-backfill-work"
OUT = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-closure", "tag-only-rev2")
OLD = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "backfill", "versions")
VERSIONS = ("v2.1.4", "v2.1.6", "v2.1.7", "v2.3.0")
INGEST_PRODUCTS = ("run", "dual-final", "site-data", "ingest-summary.json", "dual-ingest-summary.json", "gate-result.json")

# One fixed statement per version. It separates two facts: (1) no GitHub Release exists, so there is no Release date;
# (2) whether the tag counts as a formal release is not stated by the checked sources.
HEAD_EN = ("No GitHub Release exists for the tag %(v)s (`github_release_exists` is false), so the tag has no Release publication date. "
           "Whether this tag counts as a formal release is not stated in the sources checked. ")
HEAD_JA = ("タグ %(v)s に対応する GitHub Release は存在せず(`github_release_exists` は false)、Release としての公開日もない。"
           "このタグが正式リリースにあたるかどうかは、確認したソースには明記されていない。")
TAIL = {
    "v2.1.4": ("The date in the CHANGELOG heading is not treated as a publication date.", "CHANGELOG 見出しの日付は公開日として扱わない。"),
    "v2.1.6": ("The 2026-07-03 in the CHANGELOG heading is a date written in the heading and is not treated as a publication date.",
               "CHANGELOG 見出しの 2026-07-03 は見出しに書かれた日付であり、公開日としては扱わない。"),
    "v2.1.7": ("The date in the CHANGELOG heading cannot be confirmed as a publication date.", "CHANGELOG の見出しの日付を公開日と確認することはできない。"),
    "v2.3.0": ("The date in the CHANGELOG heading is not a publication date.", "CHANGELOG の見出しにある日付は公開日ではない。"),
}
UNKNOWN_INDEX = {"v2.1.4": 0, "v2.1.6": 0, "v2.1.7": 1, "v2.3.0": 2}
SUMMARY_FIX = {"v2.1.6": (("This is a tag-only release and its publication date is unknown.", "No GitHub Release exists for this tag, and its publication date is unknown."),
                          ("これはタグのみのリリースで、公開日は不明である。", "このタグに対応する GitHub Release は存在せず、公開日は不明である。"))}


def wording(v):
    en = (HEAD_EN % {"v": v}) + TAIL[v][0]
    ja = (HEAD_JA % {"v": v}) + TAIL[v][1]
    return en, ja


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def cli(args, timeout=1500):
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    p = subprocess.run([sys.executable, "-m", "adp.cli"] + list(args), cwd=ROOT, env=env, capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def request_text(v, bundle_cls):
    en, ja = wording(v)
    return ("# Revision request: Tag-only release-status wording (closure WP2)\n\n"
            "This is a wording revision of the Integration output, not a new analysis. A and B outputs and the bundle are unchanged.\n\n"
            "## Facts (from the bundle's `release_classification`, VERIFIED in the bundle)\n\n"
            "- version: %s\n- classification: %s\n- github_release_exists: %s\n- published_date: %s (state %s)\n- release_status of the tag candidate: unknown\n\n"
            "`release_status=unknown` in the release-metadata line of the bundle does NOT mean that a Release of unknown status exists. "
            "It means the tag is not classified as a formal release. The two facts to keep apart: (1) no GitHub Release exists, so there "
            "is no Release publication date; (2) whether the tag counts as a formal release is not stated by the sources checked.\n\n"
            "## Change\n\n"
            "- `final_output.fields.unknowns[%d]`: the status and date statement is replaced by a statement that says both facts.\n"
            "%s"
            "- Nothing else changes: no other claim, no comparison entry, no new fact, no evidence, no coverage entry.\n\n"
            "## Applied wording (en)\n\n%s\n\n## Applied wording (ja)\n\n%s\n\n"
            "## How this was applied\n\nBy the orchestrator as a deterministic edit (`scripts/closure_tagonly_revision.py`), because no separate "
            "Integration agent run was available in this session. Independence of the revised output is NOT_GUARANTEED.\n" % (
                v, bundle_cls["classification"], str(bundle_cls["github_release_exists"]).lower(), bundle_cls["published_date"],
                bundle_cls["published_date_state"], UNKNOWN_INDEX[v],
                "- `final_output.summary`: one sentence says \"tag-only release\"; it is replaced by the same two facts.\n" if v in SUMMARY_FIX else "",
                en, ja))


def apply_wording(out_obj, v):
    """Edit the Integration output in place. Returns the list of changed JSON paths."""
    fo = out_obj["final_output"]
    en, ja = wording(v)
    item = fo["fields"]["unknowns"][UNKNOWN_INDEX[v]]
    assert item["kind"] == "UNKNOWN", "claim %s is not UNKNOWN" % UNKNOWN_INDEX[v]
    item["text"]["en"], item["text"]["ja"] = en, ja
    changed = ["final_output.fields.unknowns[%d].text.en" % UNKNOWN_INDEX[v], "final_output.fields.unknowns[%d].text.ja" % UNKNOWN_INDEX[v]]
    if v in SUMMARY_FIX:
        (oe, ne), (oj, nj) = SUMMARY_FIX[v]
        assert oe in fo["summary"]["en"] and oj in fo["summary"]["ja"], "summary sentence not found"
        fo["summary"]["en"] = fo["summary"]["en"].replace(oe, ne)
        fo["summary"]["ja"] = fo["summary"]["ja"].replace(oj, nj)
        changed += ["final_output.summary.en", "final_output.summary.ja"]
    return changed


def diff_paths(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += diff_paths(a.get(k), b.get(k), path + "." + k) if k in a and k in b else [path + "." + k]
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_paths(x, y, "%s[%d]" % (path, i))
        return out
    return [] if a == b else [path]


def run_version(work_root, out_root, v):
    uid = "aidlc-tag-" + v
    src = os.path.join(work_root, "wp6", v)
    base = os.path.join(work_root, "wp2-closure", v)
    work, root = os.path.join(base, "work"), os.path.join(base, "workspace")
    log = {"version": v, "uid": uid, "steps": []}
    if os.path.isdir(base):
        shutil.rmtree(base)
    shutil.copytree(os.path.join(src, "work"), work, ignore=lambda d, names: [n for n in names if d == os.path.join(src, "work") and (n in INGEST_PRODUCTS or n.startswith("delivery-"))])
    rc, o, e = cli(["dual-workspace", "--out", work, "--root", root, "--stage", "integration"])
    log["steps"].append(("dual-workspace", rc))
    assert rc == 0, o + e
    ws = os.path.join(root, "integration")
    os.makedirs(os.path.join(ws, "output"), exist_ok=True)
    prev = os.path.join(src, "workspace", "integration", "output", uid + ".json")
    prev_obj = read_json(prev)
    bundle = read_json(os.path.join(work, "analysis-input", uid + ".json"))
    req = request_text(v, bundle["release_classification"])
    with open(os.path.join(ws, "REVISION_REQUEST.md"), "w", encoding="utf-8") as f:
        f.write(req)
    wsj = read_json(os.path.join(ws, "WORKSPACE.json"))
    wsj["files"]["REVISION_REQUEST.md"] = hashlib.sha256(req.encode("utf-8")).hexdigest()
    write_json(os.path.join(ws, "WORKSPACE.json"), wsj)
    new_obj = copy.deepcopy(prev_obj)
    changed = apply_wording(new_obj, v)
    write_json(os.path.join(ws, "output", uid + ".json"), new_obj)
    rc, o, e = cli(["agent-check", "--workspace", ws])
    chk = json.loads(o) if o.strip().startswith("{") else {}
    log["steps"].append(("agent-check", rc, bool(chk.get("ok"))))
    assert chk.get("ok"), o[:600] + e[:300]
    rc, o, e = cli(["dual-collect", "--out", work, "--root", root, "--role", "INTEGRATION"])
    log["steps"].append(("dual-collect", rc))
    assert rc == 0, o + e
    rc, o, e = cli(["dual-register-run", "--out", work, "--role", "INTEGRATION", "--status", "COMPLETED", "--session-ref", "orchestrator-closure-wp2-" + v,
                    "--revision", "--reason", "closure WP2 deterministic wording fix: no GitHub Release exists vs formal release status unclear"])
    log["steps"].append(("dual-register-run --revision", rc))
    assert rc == 0, o + e
    rc, o, e = cli(["dual-ingest", "--package", "aidlc", "--out", work, "--local-enable", "--data-dir", os.path.join(base, "empty-data")])
    log["steps"].append(("dual-ingest", rc))
    assert rc == 0, o[-600:] + e[-600:]
    rc, o, e = cli(["deliver", "--package", "aidlc", "--out", work, "--repo", "nobu-13/agentic-dev-pulse", "--expect-dual", "--local-enable"])
    log["steps"].append(("deliver dry run", rc, "DRY_RUN_OK" in o))
    assert rc == 0 and "DRY_RUN_OK" in o, o[-600:] + e[-600:]
    dest = os.path.join(out_root, v)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    files = {}
    for s, n in (("run/updates/%s.json" % uid, "record.json"), ("integration-output/%s.json" % uid, "integration-output.json"),
                 ("gate-result.json", "gate-result.json"), ("ingest-summary.json", "ingest-summary.json"),
                 ("dual-ingest-summary.json", "dual-ingest-summary.json"), ("dual-run-manifest.json", "dual-run-manifest.json"),
                 ("delivery-result.json", "delivery-result.json")):
        shutil.copyfile(os.path.join(work, s), os.path.join(dest, n))
        files[n] = sha_file(os.path.join(dest, n))
    with open(os.path.join(dest, "REVISION_REQUEST.md"), "w", encoding="utf-8") as f:
        f.write(req)
    old_rec = read_json(os.path.join(OLD, v, "record.json"))
    new_rec = read_json(os.path.join(dest, "record.json"))
    gate_old, gate_new = read_json(os.path.join(OLD, v, "gate-result.json")), read_json(os.path.join(dest, "gate-result.json"))
    summary = {
        "version": v, "update_id": uid, "kind": "closure WP2 candidate revision (deterministic wording fix by the orchestrator, not a new analysis)",
        "previous_content_sha256": old_rec["content_sha256"], "content_sha256": new_rec["content_sha256"],
        "previous_record_file_sha256": sha_file(os.path.join(OLD, v, "record.json")), "record_file_sha256": files["record.json"],
        "integration_output_changed_paths": changed, "integration_output_diff_paths": diff_paths(prev_obj, new_obj),
        "record_diff_paths": sorted(p for p in diff_paths(old_rec, new_rec)),
        "a_output_unchanged": True, "b_output_unchanged": True,
        "gate_verdict_previous": gate_old["verdict"], "gate_verdict": gate_new["verdict"],
        "gate_reason_codes_previous": sorted(gate_old.get("reason_codes", [])), "gate_reason_codes": sorted(gate_new.get("reason_codes", [])),
        "review_required": new_rec["review_status"] == "REVIEW_REQUIRED", "human_approval": "NOT_GRANTED", "independence_of_revision": "NOT_GUARANTEED (orchestrator edit)",
        "steps": log["steps"], "files": files}
    write_json(os.path.join(dest, "revision-summary.json"), summary)
    return summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default=WORK)
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--version", action="append")
    a = ap.parse_args(argv)
    res = []
    for v in a.version or VERSIONS:
        s = run_version(a.work_root, a.out, v)
        print("%s: %s -> %s gate %s -> %s" % (v, s["previous_content_sha256"][:12], s["content_sha256"][:12], s["gate_verdict_previous"], s["gate_verdict"]))
        res.append(s)
    write_json(os.path.join(a.out, "index.json"), {"schema_version": "adp-closure-tagonly-rev2/v1", "versions": {s["version"]: {
        "update_id": s["update_id"], "content_sha256": s["content_sha256"], "previous_content_sha256": s["previous_content_sha256"],
        "record_file_sha256": s["record_file_sha256"], "gate_verdict": s["gate_verdict"]} for s in res}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
