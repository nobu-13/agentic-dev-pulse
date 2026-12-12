#!/usr/bin/env python3
"""WP1 of the reproducible recovery: does the integration input rebuilt from a restored Input Bundle still equal the hash the committed
Integration output is bound to (`integration_input_sha256`)?

Offline: no network, no model. Inputs are the restored bundles (--bundle-dir, written by scripts/recovery_wp1_restore.py; they hold CHANGELOG
excerpts and stay outside git), the committed Agent A and B outputs and the committed dual-run manifests. For each version the integration input is
built with the generator that is on the import path (the current adp package, or an older one given by --generator-src) and its hash is compared
with the committed one. MATCH or MISMATCH only; nothing is searched and no check is bypassed. Only hashes and verdicts are written.

Usage: python3 scripts/recovery_wp1_integration_check.py --bundle-dir DIR [--generator-src DIR] [--out FILE]
"""
import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
GEN_SRC = None
for _i, _arg in enumerate(sys.argv):
    if _arg == "--generator-src" and _i + 1 < len(sys.argv):
        GEN_SRC = os.path.abspath(sys.argv[_i + 1])
sys.path.insert(0, GEN_SRC or os.path.join(ROOT, "src"))

from adp import dual as DU  # noqa: E402

MATRIX = os.path.join(ROOT, "docs", "evidence", "phase-1", "source-registry-activation", "wp1", "reuse-matrix.json")
OUT = os.path.join(ROOT, "docs", "evidence", "phase-1", "reproducible-recovery", "wp1", "integration-input-check.json")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle-dir", required=True)
    ap.add_argument("--generator-src", default=None)
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args(argv)
    rows = []
    for e in rj(MATRIX)["analyzed"]:
        uid, v = e["update_id"], e["version"]
        row = {"version": v, "update_id": uid}
        rows.append(row)
        bp = os.path.join(a.bundle_dir, uid + ".json")
        outs = {r: os.path.join(ROOT, e["agent_outputs"][r]["check"]["file"]) for r in ("A", "B", "INTEGRATION")}
        if not os.path.isfile(bp):
            row["result"] = "NOT_EXECUTED"
            row["detail"] = "no restored bundle (the rebuilt bundle hash did not equal the manifest)"
            continue
        integ = rj(outs["INTEGRATION"])
        row["committed_integration_input_sha256"] = integ.get("integration_input_sha256")
        with tempfile.TemporaryDirectory(prefix="adp-intcheck-") as work:
            os.makedirs(os.path.join(work, "analysis-input"))
            shutil.copy(bp, os.path.join(work, "analysis-input", uid + ".json"))
            shutil.copy(os.path.join(ROOT, e["manifest"]), os.path.join(work, "dual-run-manifest.json"))
            for role_dir, key in (("analysis-output-a", "A"), ("analysis-output-b", "B")):
                os.makedirs(os.path.join(work, role_dir))
                shutil.copy(outs[key], os.path.join(work, role_dir, uid + ".json"))
            man = DU.load_manifest(work)
            bundle = rj(bp)
            inp, errs = DU.build_integration_input(work, uid, bundle, man)
        row["agent_a_b_errors"] = [x[:140] for x in errs[:3]]
        if inp is None:
            row["result"] = "AGENT_OUTPUT_REFUSED"
            continue
        h = DU.integration_input_sha256(inp)
        row["rebuilt_integration_input_sha256"] = h
        row["result"] = "MATCH" if h == row["committed_integration_input_sha256"] else "MISMATCH"
    counts = {}
    for r in rows:
        counts[r["result"]] = counts.get(r["result"], 0) + 1
    res = {"schema_version": "adp-recovery-integration-input-check/v1",
           "generator": ("adp package at %s" % os.path.relpath(GEN_SRC, ROOT)) if GEN_SRC else "current adp.dual", "counts": counts, "versions": rows}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(counts))
    return 0


if __name__ == "__main__":
    sys.exit(main())
