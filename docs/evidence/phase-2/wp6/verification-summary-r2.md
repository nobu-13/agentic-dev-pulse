# WP6 verification summary, round 2 (review round 1)

Status: IMPLEMENTED_PENDING_REVIEW (not approved). Baseline commit e8613dc. Synthetic data only, no network.

- Major 1 fixed: unanalyzed entry keys are persisted in `pending_analysis` in the Kiro state and leave it only after `analyze` returned. Tests cover over-cap keys, 403 and 429 stops, FAILED, budget stop, simulated and real interruption, a raising `analyze`, no `analyze` callable, and a state written before the field existed.
- Major 2 fixed: `docs/design/phase-2/wp6/script-audit-r2.md` is computed and checked by an AST write scan test. `approved_content_build_verify` is class A, `backfill_batch` is B (switched off by `--no-commit-copy`), `approved_content_delta` is A, `recovery_batch` is B2. Moving a script to a wrong class makes the test fail.
- Count rule: 43 scripts, 42 with a write construct, 31 direct plus 2 indirect frozen-destination scripts, 10 without. The "28" has no recorded rule and is not used.
- Minor fixed: Ctrl-C propagates after the state is saved; `acknowledge_block` enforces the same-day rule and `Retry-After` for 403 and 429; `FOREIGN_STATE_NAMES` is used; the design doc order matches the code.
- Tests: 2369 passed, 2 skipped, 789 subtests passed (before: 2344 passed). 25 new tests in `tests/adp/test_adp_wp6_review_r1.py`.
- Strict evidence guard (`ADP_EVIDENCE_STRICT=1`): 177 passed.
- `scripts/`, `data/`, Phase 0 and Phase 1 evidence, existing ledger entries and existing Phase 2 evidence are unchanged.

Not fixed: the approver is still a free text name (WP8); the `simulated` marker is a convention; `scripts/` stays unchanged because of the Phase 1.1 conflict risk.
