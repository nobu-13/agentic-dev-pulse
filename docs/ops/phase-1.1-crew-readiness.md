# Phase 1.1 Crew Readiness Closure

## WP0 Baseline

- HEAD: a3b357b on feat/phase1.1-content-quality-hardening (PR #19). CI runs 49114967892 and 49114970183 succeeded (verified by the orchestrator).
- `ADP_FAIL_ON_SKIP=1 python3 -m pytest -q`: 2241 passed, 1 skipped, 789 subtests passed.
  - The skip is `tests/adp/test_adp_backfill_wp6_evidence.py:76` (private input bundles are not in the public repository). It is not counted as a pass. The test needs the private audit inputs to run.
- `cd site && npm test`: 38 files, 567 tests passed.
- `npx astro check`: 0 errors, 0 warnings, 0 hints (run with `ASTRO_TELEMETRY_DISABLED=1`; telemetry store writes fail in the sandbox otherwise).
- `npm run build`: complete, 19 pages built (the planner context quoted 83; this build reports 19).
- No code changes in WP0.
