# WP4 verification summary

Status: IMPLEMENTED_PENDING_REVIEW. Baseline commit 1900895. Synthetic data only, no network.

| Item | Result |
|---|---|
| Full suite before | 2089 passed, 2 skipped, 789 subtests |
| Full suite after | 2151 passed, 2 skipped, 789 subtests, 62 new tests, 0 regressions |
| Strict evidence guard | 177 passed |
| Declaration tests (completeness-design.md section 6) | T1 to T9 pass; the UI test (statement missing) belongs to WP7, the statement data and the publication contract are tested here |
| AI-DLC golden | 34 records identical; `run_gate_scoped` without a declaration equals `run_gate` |
| Quality Gate | `gate.py` not edited; blob sha and sha256 of `LOCKED_BLOCK` pinned in a test |
| Never COMPLETE with an uncovered division | tested for the real kiro package config and for all five divisions covered (`all_products_complete` stays false while Extensions, Models, Mobile, Agents are UNKNOWN) |
| Versionless plan reuse | works for NEW, UNCHANGED, CONTENT_UPDATE; slug keyed entries get a new id on title edit |

New: `src/adp/kiro_pinning.py`, `kiro_division.py`, `kiro_scope.py`; `schemas/kiro-input-manifest.schema.json`, `kiro-scope-declaration.schema.json`; three test files. Shared change: allow-list in `tests/adp/test_adp_extensibility.py` only.

Waiver scope: only `completeness.partial` and the "records present although COLLECTION_PARTIAL" finding of `completeness.failed`, and only through `run_gate_scoped` with a valid approved declaration, all plan sources OK and exhaustive, base package state COMPLETE and every record inside the approved division and window. `completeness.claimed`, schema, permission, evidence, quote, dedupe and review checks are not waived.

Residual risks: see the JSON file. Not executed: independent review, site build, Phase 1.1 conflict check, real source access.
