# WP4 review response (round 1)

Review: `2026-wp4-review-v1` (verdict NEEDS_CHANGES) on commit 687eff6. Regression tests are in `tests/adp/test_adp_wp4_review_fixes.py` (27 tests). They fail on 687eff6 (the new signature and `verify_inventory` do not exist there) and pass now. The existing `test_adp_wp4_scope.py` tests were updated for the removed `record_scope` argument.

| # | Severity | Decision | Change |
|---|----------|----------|--------|
| 1 | Major | Fixed | `run_gate_scoped` has no `record_scope` parameter. `records_in_scope(run_dir, plan, decl, report)` reads every `updates/*.json`, requires a plan candidate with the same id, requires each source in `source_references` and in the candidate `source_ids` to be approved and owned by its approved division (from the report), and checks `published_date.value` against the window of each of those sources. Candidates with an unapproved source, unreadable records, missing sources and non-day dates are all not waivable. |
| 2 | Major | Fixed | `report_matches_plan` requires the report's sources (divisions and package-wide) and their statuses to equal the plan's required sources, the report `package_state` to equal the plan's, and the report base state to be COMPLETE. Otherwise `REPORT_NOT_FOR_THIS_RUN`. The report has no run id, so binding is by content of the run; adding a run id to the report would change `division.py` and was not done. Malformed reports are rejected (`REPORT_SHAPE`). |
| 3 | Minor | Fixed | `_plan_shape_ok` guards the plan. A list, missing `source_completeness`, bad `candidates` or non-dict required entries give reason `PLAN_UNREADABLE`, and the caller gets the gate's BLOCK result. |
| 4 | Minor | Documented | Approval is still self-computed; authenticating the approver is human decision 1 (approval workflow) and is deferred. The module docstring, `design.md` section 5a and the publication contract (`requires`) now state that a declaration must come from a reviewed committed path. |
| 5 | Minor | Documented, not fixed | `run_gate_scoped` stays without a production caller. Wiring belongs to WP7. Existing consumers treat anything but PASSED as failed, so a WAIVED result cannot publish by accident. Recorded in `design.md` and the r2 evidence residual risks. |
| 6 | Minor | Fixed | `_check_url` rejects any query string (also an empty `?`), in `pin_response` and `verify_pin`. No planned Kiro source needs a query. |
| 7 | Minor | Fixed | `kiro_division.verify_inventory` checks schema, field types, record shape, ids (unique and sorted), division values, classification axes, content hash format, counts, pin order and `inventory_sha256`. |

Not changed: `gate.py` and `LOCKED_BLOCK`, `division.py`, Phase 0 and Phase 1 evidence, `data/`. WP4 evidence files already in the ledger are unchanged; `verification-summary-r2.{json,md}` are new and appended to the ledger.
