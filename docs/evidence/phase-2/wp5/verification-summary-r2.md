# WP5 verification summary, round 2 (review fixes)

Status: REVIEW_FIXES_PENDING_REREVIEW. Reviewed commit f262ee7. Implementation commit: the commit that adds this file (see git log).

- Tests: 2283 passed, 2 skipped, 789 subtests (round 1: 2239 passed). 44 new tests in `tests/adp/test_adp_wp5_review_r1.py`, 0 regressions. 38 of the 44 fail on the f262ee7 source.
- Strict evidence guard tests (`ADP_EVIDENCE_STRICT=1`): 177 passed.
- Fixed: availability markers matching negated or future wording (Major), GA marker case and noun form, unchecked `basis`, unused injection flags, `integration_prompt` without A/B outputs and the untrusted-data rule, `check_rendered_pair` raising on malformed views, overstated JA/EN docstring and product-name comment, source in both a division and package-wide sources.
- Documented, not fixed: injection detection stays a fixed phrase list (flagging, not resistance); the transport of source text to a real model is a WP6/7 decision.
- Not executed: independent re-review, any model call, real source access.
- Details: `docs/design/phase-2/wp5/review-response.md`.
- Network: none. `agentic.py`, `analysis.py`, `dual.py`, Phase 0 and Phase 1 evidence and `data/` are unchanged. Existing ledger entries are unchanged.
