# WP4 verification summary, round 2 (review fixes)

Status: REVIEW_FIXES_PENDING_REREVIEW. Reviewed commit 687eff6. Implementation commit: the commit that adds this file (see git log).

- Tests: 2178 passed, 2 skipped, 789 subtests (round 1: 2151 passed). 27 new tests in `tests/adp/test_adp_wp4_review_fixes.py`, 0 regressions. 26 of the 27 fail on the 687eff6 source.
- Strict evidence guard tests (`ADP_EVIDENCE_STRICT=1`): 190 passed.
- Fixed: caller-supplied record scope (Major), unbound division report (Major), malformed plan and report crashes, pin URL query strings, missing inventory verifier.
- Documented: approval provenance (declaration must come from a reviewed committed path), `run_gate_scoped` not yet wired into publish flow (WP7).
- Residual risks: no production caller until WP7; approval not authenticated (human decision 1); the division report has no run id and is bound to the plan by sources, statuses and package state.
- Details and decisions: `docs/design/phase-2/wp4/review-response.md`.
- Network: none. `gate.py`, Phase 0, Phase 1 evidence and data are unchanged. Existing ledger entries are unchanged.
