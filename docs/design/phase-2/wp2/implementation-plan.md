# WP2 implementation plan

File list (fixed before coding):

| File | Change |
|---|---|
| `src/adp/permission_gate.py` | new |
| `schemas/sources.schema.json` | additive: `evidence_record`, `permission_evidence`, optional `permission_evidence` and `endpoint_verified` on source |
| `src/adp/registry.py` | additive validation block for `permission_evidence` |
| `tests/adp/test_adp_permission_gate.py` | new, exhaustive truth table and registry failure tests |
| `docs/design/phase-2/wp2/{design,implementation-plan,truth-table}.md` | new |
| `docs/evidence/phase-2/wp2/verification-summary.{json,md}` | new, registered in `docs/evidence/phase-2/ledger.json` (append) |
| `docs/design/phase-2/overnight/wp-progress.json` | WP2 status |

Steps: schema, registry validation, gate module, tests, truth-table doc rendered from the tests, full pytest, strict evidence guard, evidence, ledger, commit.
