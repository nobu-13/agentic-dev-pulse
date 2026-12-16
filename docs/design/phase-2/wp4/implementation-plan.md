# WP4 implementation plan

Files fixed before coding:

1. `src/adp/kiro_pinning.py` (new): non-Git source pin (content hash, fetched_at, ETag, Last-Modified), conditional request headers, pin comparison, Kiro input manifest build and verify.
2. `src/adp/kiro_division.py` (new): taxonomy v2 items (IDE, CLI, Web, Crew, Extensions, Models, Powers, Mobile, Agents), three classification axes, reviewed label mapping file, deterministic observation order, source inventory.
3. `src/adp/kiro_scope.py` (new): scope declaration, digest and approval check, PARTIAL_SCOPE_DECLARED evaluation, coverage report, publication contract, public statement data, scoped gate wrapper.
4. `schemas/kiro-input-manifest.schema.json`, `schemas/kiro-scope-declaration.schema.json` (new, additive).
5. `tests/adp/test_adp_wp4_pinning.py`, `tests/adp/test_adp_wp4_division.py`, `tests/adp/test_adp_wp4_scope.py` (new), `tests/adp/test_adp_extensibility.py` (allow-list gains 3 reviewed names).
6. `docs/design/phase-2/wp4/{design,implementation-plan}.md`, `docs/evidence/phase-2/wp4/verification-summary.{json,md}`, ledger append, `docs/design/phase-2/overnight/wp-progress.json`.

Shared modules touched: none under `src/adp` (gate.py, plan.py, division.py, pinning.py, input_manifest.py are only imported). Test allow-list only.

Order: pinning, division, scope, schemas, tests, docs, evidence, ledger, commit.
