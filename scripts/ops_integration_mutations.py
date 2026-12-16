#!/usr/bin/env python3
"""OPS integration mutation run. Never touches the working tree.

It clones the current HEAD into a temporary directory, disables one safety check at a time in the clone, runs the tests that are meant to
catch it and records which tests fail. A mutation is KILLED when at least one test that passes on the unmutated clone fails on the mutant.
The result is a Markdown table on stdout (or --out). Nothing is written inside the repository.

Usage: python3 scripts/ops_integration_mutations.py [--out FILE] [--only M01,M02]
"""
import argparse
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = "tests/adp/"
OPS = [T + "test_adp_ops044_target_integrity.py", T + "test_adp_session_cap.py", T + "test_adp_ops041_residual.py", T + "test_adp_ops_integration_negatives.py"]

# (id, negative test numbers, file, old text, new text, test files)
MUTATIONS = [
    ("M01", "1", "src/adp/cli.py", 'if a.scheduled_definition and not a.run_decision:', 'if False:', OPS),
    ("M02", "2", "src/adp/run_state.py", 'if decision.get("outcome") != "AI_ANALYSIS_NEEDED":', 'if False:', OPS + [T + "test_adp_run_state.py"]),
    ("M03", "3", "src/adp/agentic.py", 'if uid not in expected_hashes or uid not in now_todo:', 'if False:', OPS),
    ("M04", "4", "src/adp/agentic.py", 'if now_todo[uid] != expected_hashes[uid]:', 'if False:', OPS),
    ("M05", "5", "src/adp/cli.py", 'if decision["plan_sha256"] != RUNS.plan_sha256(plan):', 'if False:', OPS),
    ("M06", "6", "src/adp/cli.py", 'elif (b.get("candidate") or {}).get("content_sha256") != expected_sha:', 'elif False:', OPS),
    ("M07", "7, 8", "src/adp/cli.py", 'return 1 if problems else 0', 'return 0', OPS),
    ("M08", "9", "src/adp/run_state.py", 'if len(aor) > cap or not aor:', 'if not aor:', OPS),
    ("M09", "10", "src/adp/run_state.py", 'if len(aor) > cap or not aor:', 'if len([i for i in ai if i["action"] == "ANALYZE"]) > cap or not aor:', OPS + [T + "test_adp_run_state.py"]),
    ("M09b", "10 (second layer, defence in depth)", "src/adp/cli.py", 'if len(set(analyze) | set(resume)) > cap:', 'if False:', OPS),
    ("M10", "11", "src/adp/limits.py", '    if cap is None:  # effective_session_cap', '    if False:  # effective_session_cap', OPS),
    ("M11", "11", "src/adp/generator_contracts.py", 'if got != want:', 'if False:', [T + "test_adp_scheduled_definition_generations.py", T + "test_adp_prompt_contract_applicability.py"]),
    ("M12", "12, 18", "src/adp/generator_contracts.py", '    if stamp == want:\n        return None', '    return None', [T + "test_adp_scheduled_definition_generations.py", T + "test_adp_ops_integration_negatives.py"]),
    ("M13", "13", "src/adp/delivery.py", 'art = b["artifacts"].get(update_id)', 'art = next(iter(b["artifacts"].values()), None)', [T + "test_adp_delivery.py"]),
    ("M13b", "13 (content hash only, second layer)", "src/adp/delivery.py", 'if not isinstance(art, dict) or art.get("content_sha256") != content_sha256:', 'if not isinstance(art, dict):', [T + "test_adp_delivery.py"]),
    ("M14", "14", "src/adp/delivery.py", 'if not isinstance(rec, dict) or record_artifact_sha256(rec) != art.get("record_sha256"):', 'if not isinstance(rec, dict):', [T + "test_adp_delivery.py"]),
    ("M15", "15", "src/adp/publish_check.py", 'ALL:        if key in seen:\n            bad("DUPLICATE_VERSION"', '        if False:\n            bad("DUPLICATE_VERSION"', [T + "test_adp_metadata_only_publication.py", T + "test_adp_ops_integration_negatives.py"]),
    ("M15b", "15 (analyzed path)", "src/adp/publish_check.py", 'ALL:    if key in seen:\n        bad("DUPLICATE_VERSION"', '    if False:\n        bad("DUPLICATE_VERSION"', [T + "test_adp_metadata_only_publication.py", T + "test_adp_ops_integration_negatives.py", T + "test_adp_publish_check.py"]),
    ("M16", "16, 17", "src/adp/legacy_verification.py", 'if all(e[k] == binding.get(k) for k in BINDING_FIELDS):', 'if e["update_id"] == binding.get("update_id"):', [T + "test_adp_legacy_verification.py", T + "test_adp_ops_integration_negatives.py"]),
    ("M17", "19", "src/adp/scheduled.py", 'if slug is None or not tracker or slug.lower() != str(tracker).lower():', 'if False:', OPS + [T + "test_adp_scheduled_task.py"]),
    ("M17b", "19", "src/adp/scheduled.py", 'if repo.lower() != tracker.lower():', 'if False:', OPS + [T + "test_adp_scheduled_task.py"]),
    ("M17c", "19", "src/adp/scheduled.py", 'if claimed_origin is not None and claimed_origin.strip() != real:', 'if False:', OPS + [T + "test_adp_scheduled_task.py"]),
    ("M18", "20", "src/adp/publish_check.py", 'ALL:not in PUBLISHABLE_STATES:', 'not in PUBLISHABLE_STATES and False:', [T + "test_adp_metadata_only_publication.py", T + "test_adp_final_closure_candidate_gate.py"]),
    ("M19", "HD-V2", "src/adp/quality_contract_v2.py", '    if hits:\n        return {"contract": CONTRACT', '    if False:\n        return {"contract": CONTRACT', [T + "test_quality_contract_v2.py"]),
    ("M20", "HD-V2", "src/adp/quality_contract_v2.py", '        if _count(name, v):', '        if False:', [T + "test_quality_contract_v2.py"]),
]


def run(cmd, cwd, env=None, timeout=900):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env=env, timeout=timeout)


def failing(clone, files):
    env = dict(os.environ, PYTHONPATH=os.path.join(clone, "src"), PYTHONDONTWRITEBYTECODE="1")
    r = run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rf", "--no-header"] + files, clone, env)
    out = set()
    for line in r.stdout.splitlines():
        if line.startswith("FAILED "):
            out.add(line[7:].split(" - ")[0].strip())
    return out, r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    only = {x for x in a.only.split(",") if x}
    rows, bad = [], 0
    with tempfile.TemporaryDirectory(prefix="adp-mut-") as tmp:
        clone = os.path.join(tmp, "clone")
        r = run(["git", "clone", "-q", "--local", "--no-hardlinks", ROOT, clone], tmp)
        if r.returncode:
            sys.exit("clone failed: " + r.stderr[:300])
        for ref in ("pr-18", "pr-19"):  # refs some tests read; absent refs only show up as baseline failures
            run(["git", "fetch", "-q", ROOT, "refs/heads/%s:refs/heads/%s" % (ref, ref)], clone)
        for mid, neg, rel, old, new, files in MUTATIONS:
            if only and mid not in only:
                continue
            path = os.path.join(clone, rel)
            with open(path, encoding="utf-8") as f:
                src = f.read()
            replace_all = old.startswith("ALL:")
            old = old[4:] if replace_all else old
            if (src.count(old) < 1) if replace_all else (src.count(old) != 1):
                rows.append((mid, neg, rel, "NOT_APPLIED (pattern found %d times)" % src.count(old), ""))
                bad += 1
                continue
            base, _ = failing(clone, files)
            with open(path, "w", encoding="utf-8") as f:
                f.write(src.replace(old, new))
            mutant, rc = failing(clone, files)
            with open(path, "w", encoding="utf-8") as f:
                f.write(src)
            killed = sorted(mutant - base)
            if not killed:
                bad += 1
            rows.append((mid, neg, rel, "KILLED" if killed else "SURVIVED", "; ".join(k.split("::", 1)[-1] for k in killed[:4]) + (" (+%d)" % (len(killed) - 4) if len(killed) > 4 else "")))
    lines = ["| Mutation | Negative test | File | Result | Failing tests (first 4) |", "|---|---|---|---|---|"]
    lines += ["| %s | %s | %s | %s | %s |" % r for r in rows]
    text = "\n".join(lines) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
