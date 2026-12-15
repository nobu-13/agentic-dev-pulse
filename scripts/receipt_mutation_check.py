#!/usr/bin/env python3
"""Mutation check of the verification receipt enforcement (task C2). Works ONLY on an isolated copy of the repository.

The working tree is never modified: the repository is copied (without site/, .agents/ and caches) to a scratch directory, the baseline test
file must pass there, then each mutant disables one check by an exact one-time text replacement in the copy, the receipt tests run, and the
copy is restored. A mutant is KILLED when at least one test fails. A replacement that does not match exactly once is an error (the mutant
would not have changed anything). Exit 0 only when every mutant is killed.

  python scripts/receipt_mutation_check.py [--work DIR] [--keep] [--json REPORT]
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEST = "tests/adp/test_adp_verification_receipt.py"
VR = "src/adp/verification_receipt.py"
DUAL = "src/adp/dual.py"
DRUN = "src/adp/delivery_run.py"
AGENTIC = "src/adp/agentic.py"
CLI = "src/adp/cli.py"

MUTANTS = [
    ("M1 receipt-required check (dual-register-run)", [(DUAL, "        receipt = VR.require(out_dir)\n        if receipt is None:", "        receipt = None\n        if receipt is None:")]),
    ("M1b receipt-required check (require() accepts any bound directory)", [(VR, "    r, probs = check(out_dir, **kw)\n    if probs:\n        raise ReceiptError(", "    r, probs = check(out_dir, **kw)\n    if False:\n        raise ReceiptError(")]),
    ("M2 Decision binding (receipt vs binding marker)", [(VR, 'if r["decision_sha256"] != marker["decision_sha256"]:', "if False:")]),
    ("M2b Decision binding (decision file given to the check)", [(VR, "if decision is not None and (decision_sha256(decision) != r[\"decision_sha256\"]):", "if False:")]),
    ("M3 Run ID binding", [(VR, 'if r["run_id"] != marker["run_id"]:', "if False:")]),
    ("M4 target Version binding", [(VR, 'if f["version"] != x["version"]:', "if False:")]),
    ("M4b target Source Commit binding", [(VR, 'if f["source_commit"] != x["source_commit"] or f["source_id"] != x["source_id"]:', "if False:")]),
    ("M5 Prompt generation check", [(VR, 'if r["prompt_generation_id"] != entry["generation"] or r["generator_contract"] != generator_contract_fingerprint(entry):', "if False:")]),
    ("M6 cumulative cap check", [(VR, "if len(rows) > cap or len({x.get(\"update_id\") for x in rows if isinstance(x, dict)}) > cap:", "if False:")]),
    ("M6b cap equality (receipt vs marker)", [(VR, 'if r["session_cap"] != cap or r["package"] != marker["package"]:', "if False:")]),
    ("M7 downstream refusal: dual-ingest", [(DUAL, "        VR.ingest_check(out_dir, man)\n", "        pass\n")]),
    ("M7b downstream refusal: dual-integration-prepare", [(DUAL, "    try:\n        VR.require(out_dir)\n    except VR.ReceiptError as e:\n        raise DualError(\"verification receipt required: %s\" % e)\n    results = []", "    results = []")]),
    ("M7c downstream refusal: deliver", [(DRUN, "        errs += VR.delivery_problems(out_dir, uid)\n", "        pass\n")]),
    ("M7d downstream refusal: analyze-ingest of a bound directory", [(AGENTIC, "    if VR.is_bound(out_dir):", "    if False:")]),
    ("M8 single use of a receipt (reuse)", [(VR, "    if (receipt[\"receipt_sha256\"], key) in consumed(out_dir):", "    if False:")]),
    ("M9 receipt hash (tamper) check", [(VR, 'if not _hash_ok(r, "receipt_sha256"):', "if False:")]),
    ("M10 post-run binding of outputs", [(VR, "        if last.get(\"receipt_sha256\") != receipt[\"receipt_sha256\"] or last.get(\"run_id\") != receipt[\"run_id\"]:", "        if False:")]),
    ("M11 no output hash in the pre-generation receipt", [(VR, "    if _contains_output_key(r):", "    if False:")]),
    ("M13 marker deletion keeps the directory bound (manifest names the binding)", [(VR, "    return os.path.isfile(os.path.join(out_dir, MARKER_FILE)) or manifest_binding_sha256(out_dir) is not None", "    return os.path.isfile(os.path.join(out_dir, MARKER_FILE))")]),
    ("M13b marker must be the one dual-prepare recorded", [(VR, "if named is not None and named != marker[\"binding_sha256\"]:", "if False:")]),
    ("M14 binding cap ceiling", [(VR, "    if not isinstance(cap, int) or isinstance(cap, bool) or not 1 <= cap <= SYSTEM_MAX_SESSION_CAP:", "    if False:")]),
    ("M12 failed verification revokes the receipt", [(CLI, "    for d in out_dirs:\n        VR.revoke(d)\n    try:\n        plan = read_json(a.plan)", "    try:\n        plan = read_json(a.plan)")]),
]


def copy_repo(dst):
    skip = shutil.ignore_patterns("site", ".agents", "__pycache__", "*.pyc", "node_modules", ".pytest_cache")
    shutil.copytree(ROOT, dst, ignore=skip, symlinks=True)


def run_tests(work):
    env = dict(os.environ, PYTHONPATH=os.path.join(work, "src"), PYTHONDONTWRITEBYTECODE="1")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "-rf", TEST], cwd=work, env=env,
                       capture_output=True, text=True, timeout=900)
    failed = [ln.split(" ", 1)[1].split(" - ")[0] for ln in r.stdout.splitlines() if ln.startswith("FAILED ")]
    return r.returncode, failed, (r.stdout.strip().splitlines() or [""])[-1]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None, help="scratch directory for the isolated copy (must not exist)")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--json", default=None, help="write the result as JSON to this file")
    a = ap.parse_args(argv)
    work = a.work or tempfile.mkdtemp(prefix="receipt-mutation-", dir=os.path.dirname(ROOT))
    if a.work:
        if os.path.exists(work):
            print("--work must not exist", file=sys.stderr)
            return 2
        copy_repo(work)
    else:
        shutil.rmtree(work)
        copy_repo(work)
    if os.path.realpath(work) == os.path.realpath(ROOT) or os.path.realpath(work).startswith(os.path.realpath(ROOT) + os.sep):
        print("refusing to mutate inside the working tree", file=sys.stderr)
        return 2
    results, rc = [], 0
    try:
        code, failed, tail = run_tests(work)
        if code != 0:
            print("baseline in the isolated copy fails: %s" % tail, file=sys.stderr)
            return 2
        print("baseline: %s" % tail)
        for name, edits in MUTANTS:
            saved = {}
            try:
                for rel, old, new in edits:
                    p = os.path.join(work, rel)
                    text = saved.setdefault(rel, open(p, encoding="utf-8").read()) if rel not in saved else open(p, encoding="utf-8").read()
                    if text.count(old) != 1:
                        raise SystemExit("mutant %r: the text to replace matches %d times in %s" % (name, text.count(old), rel))
                    open(p, "w", encoding="utf-8").write(text.replace(old, new))
                code, failed, tail = run_tests(work)
            finally:
                for rel, text in saved.items():
                    open(os.path.join(work, rel), "w", encoding="utf-8").write(text)
            killed = code != 0
            results.append({"mutant": name, "killed": killed, "failing_tests": failed})
            print("%s %s (%d failing: %s)" % ("KILLED  " if killed else "SURVIVED", name, len(failed), ", ".join(f.split("::")[-1] for f in failed[:3])))
            rc |= 0 if killed else 1
        code, _, tail = run_tests(work)
        print("restored copy: %s" % tail)
        rc |= 0 if code == 0 else 1
    finally:
        if not a.keep:
            shutil.rmtree(work, ignore_errors=True)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"mutants": results, "all_killed": all(r["killed"] for r in results)}, f, indent=2)
    print("%d mutants, %d killed" % (len(results), sum(r["killed"] for r in results)))
    return rc


if __name__ == "__main__":
    sys.exit(main())
