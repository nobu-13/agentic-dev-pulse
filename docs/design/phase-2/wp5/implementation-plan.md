# WP5 implementation plan

Files fixed before coding: `src/adp/kiro_analysis.py`, `schemas/kiro-analysis.schema.json`, `tests/adp/test_adp_wp5_analysis.py`, `tests/adp/test_adp_wp5_carryover.py`, `docs/design/phase-2/wp5/{design,implementation-plan,hardcoding-audit}.md`, `docs/evidence/phase-2/wp5/verification-summary.{json,md}`, ledger append, `docs/design/phase-2/overnight/wp-progress.json`.
Shared edits: `tests/adp/test_adp_extensibility.py` (allow-list entry), `src/adp/kiro_scope.py` (one guard in `report_matches_plan`).

Steps: 1 tables and validator, 2 stub agents and integration, 3 language views, 4 audit, 5 schema, 6 tests (axes, unanchored fact, specifics, availability, quote limit, injection, consistency, golden, audit), 7 carry-over fix and test, 8 evidence and ledger.
