#!/usr/bin/env python3
"""Write `reuse-provenance.json` next to the record of every REUSE_AB_NEW_INTEGRATION version of the reproducible recovery.

For a reused version the record and the dual-run-manifest of the recovery list Agent A and Agent B like runs of that dual run. They are not: the
outputs (and the run ids and session labels) come from the earlier run, and only the Integration was run in this recovery. This script adds an
explicit, machine-readable provenance file per reused version. It reads committed evidence only (no model, no network, no clock), changes no
existing file and is deterministic. `--check` fails when a file is missing or differs from a fresh build.
"""
import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REC = os.path.join(ROOT, "docs", "evidence", "phase-1", "reproducible-recovery")
INDEX = "docs/evidence/phase-1/reproducible-recovery/batches/ab-outputs-index.json"
SCHEMA = "adp-reuse-provenance/v1"
FILE_NAME = "reuse-provenance.json"
ROUTE = "REUSE_AB_NEW_INTEGRATION"
STATEMENT = ("Agent A and Agent B were NOT run in this recovery. Their outputs were reused unchanged from the earlier dual run named in "
             "original_dual_run, and the new dual run only registers them (dual-run-manifest.json and record.json show the original run ids and "
             "session labels, with a registered_at that is the time of the reuse registration, not the time of the analysis). The process "
             "attestation (ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED) in dual-run-manifest.json covers the new Integration run only; for Agent A "
             "and Agent B it is the attestation of the earlier run. Only the Integration output is new.")


def rj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def original_manifest(ab_path):
    """The dual-run-manifest of the earlier run that holds the reused outputs (same directory as the output, or its parent)."""
    d = os.path.dirname(os.path.join(ROOT, ab_path))
    for cand in (os.path.join(d, "dual-run-manifest.json"), os.path.join(os.path.dirname(d), "dual-run-manifest.json")):
        if os.path.isfile(cand):
            return cand
    raise SystemExit("no original dual-run-manifest for %s" % ab_path)


def build():
    overall = rj(os.path.join(REC, "batches", "overall-state.json"))
    index = rj(os.path.join(REC, "batches", "ab-outputs-index.json"))
    out = {}
    for s in overall["versions"]:
        if s["route"] != ROUTE:
            continue
        v, uid = s["version"], s["update_id"]
        ev = os.path.join(ROOT, s["evidence_dir"])
        entry = index["batches"][s["batch"]][v]
        om_path = original_manifest(entry["A"]["path"])
        om = rj(om_path)
        nm = rj(os.path.join(ev, "dual-run-manifest.json"))
        runs = {}
        for role in ("A", "B"):
            o, n = om["runs"][role], nm["runs"][role]
            runs[role] = {"original_run_id": o["run_id"], "original_session_ref": o["session_ref"], "original_registered_at": o["registered_at"],
                          "output_path": entry[role]["path"], "output_file_sha256": entry[role]["file_sha256"],
                          "output_canonical_sha256": entry[role]["canonical_sha256"],
                          "registered_in_recovery_run_id": n["run_id"], "registered_in_recovery_session_ref": n["session_ref"],
                          "registered_in_recovery_at": n["registered_at"],
                          "output_hash_equal_in_both_runs": o["outputs"][uid]["output_sha256"] == n["outputs"][uid]["output_sha256"] == entry[role]["canonical_sha256"]}
        out[v] = {"schema_version": SCHEMA, "update_id": uid, "version": v, "route": ROUTE, "batch": s["batch"], "statement": STATEMENT,
                  "ab_outputs_index": INDEX, "original_dual_run": {"dual_run_id": om["dual_run_id"], "manifest_path": os.path.relpath(om_path, ROOT).replace(os.sep, "/"),
                                                                     "manifest_file_sha256": sha_file(om_path),
                                                                     "input_bundle_sha256": om["updates"][uid]["input_sha256"]},
                  "reused": runs,
                  "recovery_dual_run": {"dual_run_id": nm["dual_run_id"], "manifest_path": s["evidence_dir"] + "/dual-run-manifest.json",
                                        "input_bundle_sha256": nm["updates"][uid]["input_sha256"],
                                        "new_integration_session_ref": nm["runs"]["INTEGRATION"]["session_ref"],
                                        "new_integration_output_sha256": nm["runs"]["INTEGRATION"]["outputs"][uid]["output_sha256"]},
                  "original_integration_reused": False, "model_name": "UNKNOWN",
                  "independence": "process-level only, ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED; model UNKNOWN; not isolation"}
    return out, overall


def path_of(overall, v):
    return os.path.join(ROOT, next(s["evidence_dir"] for s in overall["versions"] if s["version"] == v), FILE_NAME)


def render(d):
    return json.dumps(d, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files, overall = build()
    bad = []
    for v, d in files.items():
        p = path_of(overall, v)
        if a.check:
            if not os.path.isfile(p) or open(p, encoding="utf-8").read() != render(d):
                bad.append(v)
        else:
            if os.path.exists(p) and open(p, encoding="utf-8").read() != render(d):
                raise SystemExit("refusing to replace a different %s" % p)
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(render(d))
    print("%d reuse-provenance files; stale: %s" % (len(files), bad or "none"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
