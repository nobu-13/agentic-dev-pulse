#!/usr/bin/env python3
"""Copy the minimum WP6 (Historical Backfill) verification records from the work tree into the evidence directory.

Reads files only (no model, no network). Per analyzed version it copies: the final record (publication candidate), the Integration
output (holds the final output and the comparison), Agent A and B outputs, gate result, ingest and dual-ingest summaries, the run
registrations (dual-run-manifest), the deliver dry run result, the work item, the prompts and the timings. It does NOT copy the input
bundle (it holds raw source text); the bundle's file sha256 and input_sha256 go into index.json instead. It never copies
the work tree's site-data (derived), the run plan, workspaces or temp files. Metadata-only candidates go to metadata-only/.

Usage: python3 scripts/backfill_wp6_collect.py [--work-root DIR] [--out DIR]
v2.12.0 was finished in WP4 and its evidence is already committed under wp4-rev1; the index points to it and nothing is copied.
"""
import argparse
import glob
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import agentic as AG  # noqa: E402

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
DEFAULT_WORK = "/projects/sandbox/adp-backfill-work"
COPY = (("run/updates/%(uid)s.json", "record.json"), ("integration-output/%(uid)s.json", "integration-output.json"),
        ("analysis-output-a/%(uid)s.json", "agent-a-output.json"), ("analysis-output-b/%(uid)s.json", "agent-b-output.json"),
        ("gate-result.json", "gate-result.json"), ("ingest-summary.json", "ingest-summary.json"),
        ("dual-ingest-summary.json", "dual-ingest-summary.json"), ("dual-run-manifest.json", "dual-run-manifest.json"),
        ("delivery-result.json", "delivery-result.json"), ("prepare-summary.json", "prepare-summary.json"))
V2120 = {"version": "v2.12.0", "uid": "aidlc-release-v2.12.0", "base": "wp4-rev1", "record": "wp4-rev1/record/aidlc-release-v2.12.0.json",
         "integration_output": "wp4-rev1/integration-output/aidlc-release-v2.12.0.json", "agent_a_output": "wp4-rev1/analysis-output-a/aidlc-release-v2.12.0.json",
         "agent_b_output": "wp4-rev1/analysis-output-b/aidlc-release-v2.12.0.json", "gate_result": "wp4-rev1/gate-result.json",
         "dual_run_manifest": "wp4-rev1/dual-run-manifest.json", "delivery_result": "wp4-rev1/delivery-dry-run.json"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def rj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def wj(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")


def collect_version(work_root, out, version, man_entry, batch):
    vdir = os.path.join(work_root, "wp6", version)
    work, uid = os.path.join(vdir, "work"), man_entry["uid"]
    dest = os.path.join(out, "versions", version)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    rec = {"version": version, "uid": uid, "batch": batch, "files": {}}
    for src, name in COPY:
        shutil.copyfile(os.path.join(work, src % {"uid": uid}), os.path.join(dest, name))
        rec["files"][name] = sha(os.path.join(dest, name))
    for extra, src in (("work-item.json", os.path.join(work_root, "backfill", "items", version, "work-item.json")),
                       ("timings.json", os.path.join(vdir, "timings.json")), ("result.json", os.path.join(vdir, "result.json"))):
        shutil.copyfile(src, os.path.join(dest, extra))
        rec["files"][extra] = sha(os.path.join(dest, extra))
    os.makedirs(os.path.join(dest, "prompts"))
    for p in sorted(glob.glob(os.path.join(vdir, "prompts", "*.md"))):
        shutil.copyfile(p, os.path.join(dest, "prompts", os.path.basename(p)))
        rec["files"]["prompts/" + os.path.basename(p)] = sha(os.path.join(dest, "prompts", os.path.basename(p)))
    bundle = os.path.join(work, "analysis-input", uid + ".json")
    rec["input_bundle"] = {"committed": False, "reason": "holds raw source text (changelog section); only hashes are kept",
                           "file_sha256": sha(bundle), "input_sha256": AG.input_sha256(rj(bundle))}
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work-root", default=DEFAULT_WORK)
    ap.add_argument("--out", default=os.path.join(EVID, "backfill"))
    a = ap.parse_args()
    entries = {}
    for mp in sorted(glob.glob(os.path.join(a.work_root, "wp6", "batch-*", "manifest.json")), key=lambda p: int(p.split("batch-")[1].split(os.sep)[0])):
        man = rj(mp)
        n = int(mp.split("batch-")[1].split(os.sep)[0])
        os.makedirs(os.path.join(a.out, "batches"), exist_ok=True)
        shutil.copyfile(mp, os.path.join(a.out, "batches", "batch-%d-manifest.json" % n))
        for v, e in man["versions"].items():
            entries[v] = (e, n)
    index = {"schema_version": "adp-backfill-wp6-index/v1", "versions": {}, "metadata_only": {}}
    for v in sorted(entries):
        e, n = entries[v]
        rec = collect_version(a.work_root, a.out, v, e, n)
        rec["instructions_sha256"] = (e.get("instructions") or {}).get("roles")
        rec["instruction_mix_accepted"] = (e.get("instructions") or {}).get("mix_accepted")
        rec["agent_revisions"] = [{"role": r["role"], "revision": r["revision"], "reason": r["reason"]} for r in e.get("agent_revisions") or []]
        rec["failure_history"] = e.get("failure_history") or []
        r = rj(os.path.join(a.out, "versions", v, "record.json"))
        rec["record_content_sha256"] = r["content_sha256"]
        rec["review_status"] = r["review_status"]
        index["versions"][v] = rec
    index["versions"]["v2.12.0"] = dict(V2120, note="finished in WP4 (with Integration revision 1); evidence already committed under wp4-rev1, not copied",
                                         instructions_sha256={"A": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                                              "B": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                                              "INTEGRATION": "43f0d17ef407d36040581f13724704f4f96fe6db41819436abdd5f716bb92788",
                                                              "INTEGRATION_REV1": "95de5d2281ba3647b650c26d8ca2d0fd2154ec7704039e426440fa0cbb562beb"},
                                         record_content_sha256=rj(os.path.join(EVID, V2120["record"]))["record"]["content_sha256"])
    # Metadata-only candidates (no AI)
    md_src = os.path.join(a.work_root, "wp6", "metadata")
    shutil.rmtree(os.path.join(a.out, "metadata-only"), ignore_errors=True)
    for p in sorted(glob.glob(os.path.join(md_src, "candidates", "*.json"))):
        dst = os.path.join(a.out, "metadata-only", "candidates", os.path.basename(p))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(p, dst)
        v = os.path.basename(p)[:-5]
        index["metadata_only"][v] = {"file_sha256": sha(dst), "content_sha256": rj(dst)["content_sha256"]}
    shutil.copyfile(os.path.join(md_src, "report.json"), os.path.join(a.out, "metadata-only", "report.json"))
    for name, src in (("AGENT-NOTES.md", "wp6/AGENT-NOTES.md"), ("orchestrator-stamps.txt", "wp6/orchestrator-stamps.txt"),
                      ("backfill-state-final.json", "backfill/backfill-state.json")):
        shutil.copyfile(os.path.join(a.work_root, src), os.path.join(a.out, name))
    index["backfill_state_sha256"] = sha(os.path.join(a.out, "backfill-state-final.json"))
    wj(os.path.join(a.out, "index.json"), index)
    print("collected %d analyzed versions (+v2.12.0 by reference), %d metadata-only" % (len(entries), len(index["metadata_only"])))


if __name__ == "__main__":
    main()
