# WP6 implementation plan

Files fixed before coding:

- `src/adp/kiro_run_state.py` (Kiro run state, lock, atomic checkpoint, idempotency keys)
- `src/adp/kiro_backfill.py` (budget, batch, request limit, retry policy, 403/429 stop, simulated transport, no-update skip)
- `tests/adp/test_adp_wp6_backfill.py`, `tests/adp/test_adp_wp6_audit.py`
- `docs/design/phase-2/wp6/{design,implementation-plan,script-audit}.md`
- `docs/ops/kiro-operations-runbook.md` (new)
- `docs/evidence/phase-2/wp6/verification-summary.{json,md}` and a ledger append
- `docs/design/phase-2/overnight/wp-progress.json` (WP5 and WP6 status)

Shared edits: `tests/adp/test_adp_extensibility.py` (allow-list entries for the two new modules). No other shared module is touched.
Not touched: `src/adp/run_state.py`, `backfill.py`, `scheduled.py`, `docs/ops/scheduled-tasks/*`, `docs/ops/scheduled-run-state.md`, everything under `scripts/`, `data/`, Phase 0 and Phase 1 evidence.

Steps: 1 run state and lock, 2 backfill engine, 3 tests (interrupt and resume, over-budget, 403 and 429, timeout, retry, duplicate run, no AI-DLC state files, gate per request, real sources refused, no socket, kiro.json unregistered), 4 script and runbook audit, 5 runbook, 6 evidence and ledger.
