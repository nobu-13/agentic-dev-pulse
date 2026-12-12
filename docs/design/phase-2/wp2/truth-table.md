# WP2 permission truth table

Status: IMPLEMENTED_PENDING_REVIEW, not approved. Source of truth is `src/adp/permission_gate.py`; the table below is rendered by
`render_truth_table()` in `tests/adp/test_adp_permission_gate.py` and `test_truth_table_doc_matches_generated_table` fails if this file drifts.

## How to read it

Each row is one registry state for the stage being evaluated, combined with one shape of the per-stage `permission_evidence` record.
The source is enabled, ELIGIBLE and not overdue for re-evaluation in every row (source level denials are listed after the table).
Every row is evaluated for each of the four stages (ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE) by `test_truth_table_registry_state_x_evidence_x_stage`,
and the outcome is identical for all four. `robots_status` DISALLOWED adds one ACQUIRE-only denial (`ROBOTS_DISALLOWED`).

Evidence record shapes (all dates relative to a test clock of 2026-12-09):
`good` has basis WRITTEN_PERMISSION, scope containing the stage, confirmed 2026-12-01, expires 2027-12-01, not revoked.
Other names describe the single deviation from `good`: `none` is no record for this stage, `revoked` sets revoked and revoked_at,
`revoked_date_only` sets only revoked_at, `out_of_scope` and `empty_scope` drop the stage from scope, `expired` expires 2026-12-08,
`expires_today` expires 2026-12-09 (still valid, expiry is inclusive), `no_expiry` has null expires_at, `future_confirmed`, `no_confirmed`,
`bad_date` and `expires_before_confirmed` are date faults, `basis_*` replace the basis, `malformed` is not an object, `missing_revoked` lacks the revoked flag.

## Table

| # | Registry state | Conditions | Evidence record | Code | Result state | Allowed |
|---|---|---|---|---|---|---|
| 1 | GRANTED | - | good | PERMITTED | PERMITTED | yes |
| 2 | GRANTED | - | none | EVIDENCE_MISSING | UNCONFIRMED | no |
| 3 | GRANTED | - | revoked | EVIDENCE_REVOKED | PROHIBITED | no |
| 4 | GRANTED | - | revoked_date_only | EVIDENCE_REVOKED | PROHIBITED | no |
| 5 | GRANTED | - | out_of_scope | EVIDENCE_OUT_OF_SCOPE | PROHIBITED | no |
| 6 | GRANTED | - | empty_scope | EVIDENCE_OUT_OF_SCOPE | PROHIBITED | no |
| 7 | GRANTED | - | expired | EVIDENCE_EXPIRED | PROHIBITED | no |
| 8 | GRANTED | - | expires_today | PERMITTED | PERMITTED | yes |
| 9 | GRANTED | - | no_expiry | EVIDENCE_EXPIRY_MISSING | UNCONFIRMED | no |
| 10 | GRANTED | - | future_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 11 | GRANTED | - | no_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 12 | GRANTED | - | bad_date | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 13 | GRANTED | - | expires_before_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 14 | GRANTED | - | basis_empty | BASIS_MISSING | UNCONFIRMED | no |
| 15 | GRANTED | - | basis_none | BASIS_MISSING | UNCONFIRMED | no |
| 16 | GRANTED | - | basis_human | BASIS_HUMAN_DECISION_ONLY | UNCONFIRMED | no |
| 17 | GRANTED | - | basis_no_restriction | BASIS_INSUFFICIENT | UNCONFIRMED | no |
| 18 | GRANTED | - | basis_human_plus_none | BASIS_HUMAN_DECISION_ONLY | UNCONFIRMED | no |
| 19 | GRANTED | - | basis_robots | FORBIDDEN_BASIS | PROHIBITED | no |
| 20 | GRANTED | - | basis_human_plus_license | PERMITTED | PERMITTED | yes |
| 21 | GRANTED | - | basis_license | PERMITTED | PERMITTED | yes |
| 22 | GRANTED | - | basis_service_terms | PERMITTED | PERMITTED | yes |
| 23 | GRANTED | - | malformed | EVIDENCE_MALFORMED | UNCONFIRMED | no |
| 24 | GRANTED | - | missing_revoked | EVIDENCE_MALFORMED | UNCONFIRMED | no |
| 25 | NOT_GRANTED | - | good | STATE_NOT_GRANTED | PROHIBITED | no |
| 26 | NOT_GRANTED | - | none | STATE_NOT_GRANTED | PROHIBITED | no |
| 27 | NOT_GRANTED | - | revoked | STATE_NOT_GRANTED | PROHIBITED | no |
| 28 | NOT_GRANTED | - | revoked_date_only | STATE_NOT_GRANTED | PROHIBITED | no |
| 29 | NOT_GRANTED | - | out_of_scope | STATE_NOT_GRANTED | PROHIBITED | no |
| 30 | NOT_GRANTED | - | empty_scope | STATE_NOT_GRANTED | PROHIBITED | no |
| 31 | NOT_GRANTED | - | expired | STATE_NOT_GRANTED | PROHIBITED | no |
| 32 | NOT_GRANTED | - | expires_today | STATE_NOT_GRANTED | PROHIBITED | no |
| 33 | NOT_GRANTED | - | no_expiry | STATE_NOT_GRANTED | PROHIBITED | no |
| 34 | NOT_GRANTED | - | future_confirmed | STATE_NOT_GRANTED | PROHIBITED | no |
| 35 | NOT_GRANTED | - | no_confirmed | STATE_NOT_GRANTED | PROHIBITED | no |
| 36 | NOT_GRANTED | - | bad_date | STATE_NOT_GRANTED | PROHIBITED | no |
| 37 | NOT_GRANTED | - | expires_before_confirmed | STATE_NOT_GRANTED | PROHIBITED | no |
| 38 | NOT_GRANTED | - | basis_empty | STATE_NOT_GRANTED | PROHIBITED | no |
| 39 | NOT_GRANTED | - | basis_none | STATE_NOT_GRANTED | PROHIBITED | no |
| 40 | NOT_GRANTED | - | basis_human | STATE_NOT_GRANTED | PROHIBITED | no |
| 41 | NOT_GRANTED | - | basis_no_restriction | STATE_NOT_GRANTED | PROHIBITED | no |
| 42 | NOT_GRANTED | - | basis_human_plus_none | STATE_NOT_GRANTED | PROHIBITED | no |
| 43 | NOT_GRANTED | - | basis_robots | STATE_NOT_GRANTED | PROHIBITED | no |
| 44 | NOT_GRANTED | - | basis_human_plus_license | STATE_NOT_GRANTED | PROHIBITED | no |
| 45 | NOT_GRANTED | - | basis_license | STATE_NOT_GRANTED | PROHIBITED | no |
| 46 | NOT_GRANTED | - | basis_service_terms | STATE_NOT_GRANTED | PROHIBITED | no |
| 47 | NOT_GRANTED | - | malformed | STATE_NOT_GRANTED | PROHIBITED | no |
| 48 | NOT_GRANTED | - | missing_revoked | STATE_NOT_GRANTED | PROHIBITED | no |
| 49 | CONDITIONAL | satisfied | good | PERMITTED | PERMITTED | yes |
| 50 | CONDITIONAL | satisfied | none | EVIDENCE_MISSING | UNCONFIRMED | no |
| 51 | CONDITIONAL | satisfied | revoked | EVIDENCE_REVOKED | PROHIBITED | no |
| 52 | CONDITIONAL | satisfied | revoked_date_only | EVIDENCE_REVOKED | PROHIBITED | no |
| 53 | CONDITIONAL | satisfied | out_of_scope | EVIDENCE_OUT_OF_SCOPE | PROHIBITED | no |
| 54 | CONDITIONAL | satisfied | empty_scope | EVIDENCE_OUT_OF_SCOPE | PROHIBITED | no |
| 55 | CONDITIONAL | satisfied | expired | EVIDENCE_EXPIRED | PROHIBITED | no |
| 56 | CONDITIONAL | satisfied | expires_today | PERMITTED | PERMITTED | yes |
| 57 | CONDITIONAL | satisfied | no_expiry | EVIDENCE_EXPIRY_MISSING | UNCONFIRMED | no |
| 58 | CONDITIONAL | satisfied | future_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 59 | CONDITIONAL | satisfied | no_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 60 | CONDITIONAL | satisfied | bad_date | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 61 | CONDITIONAL | satisfied | expires_before_confirmed | EVIDENCE_DATE_INVALID | UNCONFIRMED | no |
| 62 | CONDITIONAL | satisfied | basis_empty | BASIS_MISSING | UNCONFIRMED | no |
| 63 | CONDITIONAL | satisfied | basis_none | BASIS_MISSING | UNCONFIRMED | no |
| 64 | CONDITIONAL | satisfied | basis_human | BASIS_HUMAN_DECISION_ONLY | UNCONFIRMED | no |
| 65 | CONDITIONAL | satisfied | basis_no_restriction | BASIS_INSUFFICIENT | UNCONFIRMED | no |
| 66 | CONDITIONAL | satisfied | basis_human_plus_none | BASIS_HUMAN_DECISION_ONLY | UNCONFIRMED | no |
| 67 | CONDITIONAL | satisfied | basis_robots | FORBIDDEN_BASIS | PROHIBITED | no |
| 68 | CONDITIONAL | satisfied | basis_human_plus_license | PERMITTED | PERMITTED | yes |
| 69 | CONDITIONAL | satisfied | basis_license | PERMITTED | PERMITTED | yes |
| 70 | CONDITIONAL | satisfied | basis_service_terms | PERMITTED | PERMITTED | yes |
| 71 | CONDITIONAL | satisfied | malformed | EVIDENCE_MALFORMED | UNCONFIRMED | no |
| 72 | CONDITIONAL | satisfied | missing_revoked | EVIDENCE_MALFORMED | UNCONFIRMED | no |
| 73 | UNCONFIRMED | - | good | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 74 | UNCONFIRMED | - | none | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 75 | UNCONFIRMED | - | revoked | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 76 | UNCONFIRMED | - | revoked_date_only | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 77 | UNCONFIRMED | - | out_of_scope | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 78 | UNCONFIRMED | - | empty_scope | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 79 | UNCONFIRMED | - | expired | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 80 | UNCONFIRMED | - | expires_today | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 81 | UNCONFIRMED | - | no_expiry | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 82 | UNCONFIRMED | - | future_confirmed | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 83 | UNCONFIRMED | - | no_confirmed | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 84 | UNCONFIRMED | - | bad_date | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 85 | UNCONFIRMED | - | expires_before_confirmed | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 86 | UNCONFIRMED | - | basis_empty | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 87 | UNCONFIRMED | - | basis_none | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 88 | UNCONFIRMED | - | basis_human | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 89 | UNCONFIRMED | - | basis_no_restriction | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 90 | UNCONFIRMED | - | basis_human_plus_none | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 91 | UNCONFIRMED | - | basis_robots | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 92 | UNCONFIRMED | - | basis_human_plus_license | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 93 | UNCONFIRMED | - | basis_license | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 94 | UNCONFIRMED | - | basis_service_terms | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 95 | UNCONFIRMED | - | malformed | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 96 | UNCONFIRMED | - | missing_revoked | STATE_UNCONFIRMED | UNCONFIRMED | no |
| 97 | NOT_APPLICABLE | - | good | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 98 | NOT_APPLICABLE | - | none | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 99 | NOT_APPLICABLE | - | revoked | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 100 | NOT_APPLICABLE | - | revoked_date_only | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 101 | NOT_APPLICABLE | - | out_of_scope | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 102 | NOT_APPLICABLE | - | empty_scope | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 103 | NOT_APPLICABLE | - | expired | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 104 | NOT_APPLICABLE | - | expires_today | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 105 | NOT_APPLICABLE | - | no_expiry | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 106 | NOT_APPLICABLE | - | future_confirmed | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 107 | NOT_APPLICABLE | - | no_confirmed | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 108 | NOT_APPLICABLE | - | bad_date | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 109 | NOT_APPLICABLE | - | expires_before_confirmed | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 110 | NOT_APPLICABLE | - | basis_empty | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 111 | NOT_APPLICABLE | - | basis_none | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 112 | NOT_APPLICABLE | - | basis_human | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 113 | NOT_APPLICABLE | - | basis_no_restriction | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 114 | NOT_APPLICABLE | - | basis_human_plus_none | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 115 | NOT_APPLICABLE | - | basis_robots | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 116 | NOT_APPLICABLE | - | basis_human_plus_license | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 117 | NOT_APPLICABLE | - | basis_license | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 118 | NOT_APPLICABLE | - | basis_service_terms | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 119 | NOT_APPLICABLE | - | malformed | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 120 | NOT_APPLICABLE | - | missing_revoked | STATE_NOT_APPLICABLE | NOT_APPLICABLE | no |
| 121 | CONDITIONAL | none | (any) | CONDITIONS_UNSATISFIED | UNCONFIRMED | no |
| 122 | CONDITIONAL | empty | (any) | CONDITIONS_UNSATISFIED | UNCONFIRMED | no |
| 123 | CONDITIONAL | unsatisfied | (any) | CONDITIONS_UNSATISFIED | UNCONFIRMED | no |

Rows for registry states other than GRANTED and CONDITIONAL never reach the evidence record, so the evidence column does not matter there.
A CONDITIONAL registry state with unsatisfied, empty or absent `conditions` is UNCONFIRMED whatever the evidence says (last three rows).

## Source level denials (checked first, every stage)

`SOURCE_DISABLED` (enabled is not true), `SOURCE_NOT_ELIGIBLE` (eligibility_status is not ELIGIBLE), `REEVAL_OVERDUE`
(reeval_due missing, malformed or before today). An unknown stage gives `UNKNOWN_STAGE`, an unknown source `SOURCE_UNREGISTERED`,
an invalid registry document `REGISTRY_INVALID` (entry function `permit` only).

## Cross-cutting rules, each covered by a test

- NOT_APPLICABLE never allows: `STATE_NOT_APPLICABLE` even with a perfect evidence record.
- No implicit inheritance: evidence is read from the evaluated stage's key only; all 16 combinations of granted stages are independent.
- `robots_status` ALLOWED and `endpoint_verified` true never permit: with no permitting basis the code is `BASIS_ROBOTS_OR_ENDPOINT_ONLY`.
- HUMAN_DECISION (human risk acceptance) alone never permits: `BASIS_HUMAN_DECISION_ONLY`. It does not block when a LICENSE, SERVICE_TERMS or WRITTEN_PERMISSION basis is also recorded.
- `final_eligibility.approval` is a policy approval and is ignored by the gate.

## Stable codes (pinned by `test_machine_readable_codes_are_pinned`, order included)

- `PERMITTED` (PERMITTED)
- `UNKNOWN_STAGE` (UNCONFIRMED)
- `REGISTRY_INVALID` (UNCONFIRMED)
- `SOURCE_UNREGISTERED` (UNCONFIRMED)
- `SOURCE_DISABLED` (PROHIBITED)
- `SOURCE_NOT_ELIGIBLE` (PROHIBITED)
- `REEVAL_OVERDUE` (UNCONFIRMED)
- `STATE_NOT_APPLICABLE` (NOT_APPLICABLE)
- `STATE_NOT_GRANTED` (PROHIBITED)
- `STATE_UNCONFIRMED` (UNCONFIRMED)
- `CONDITIONS_UNSATISFIED` (UNCONFIRMED)
- `ROBOTS_DISALLOWED` (PROHIBITED)
- `FORBIDDEN_BASIS` (PROHIBITED)
- `EVIDENCE_MISSING` (UNCONFIRMED)
- `EVIDENCE_MALFORMED` (UNCONFIRMED)
- `EVIDENCE_REVOKED` (PROHIBITED)
- `EVIDENCE_OUT_OF_SCOPE` (PROHIBITED)
- `BASIS_MISSING` (UNCONFIRMED)
- `BASIS_ROBOTS_OR_ENDPOINT_ONLY` (UNCONFIRMED)
- `BASIS_HUMAN_DECISION_ONLY` (UNCONFIRMED)
- `BASIS_INSUFFICIENT` (UNCONFIRMED)
- `EVIDENCE_DATE_INVALID` (UNCONFIRMED)
- `EVIDENCE_EXPIRY_MISSING` (UNCONFIRMED)
- `EVIDENCE_EXPIRED` (PROHIBITED)

Result state PERMITTED appears only with code `PERMITTED`.
