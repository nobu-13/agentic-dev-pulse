# WP7 implementation plan

New files:
- `schemas/kiro-view.schema.json`
- `src/adp/kiro_view.py`
- `tests/adp/test_adp_wp7_view.py`
- `site/src/lib/product-view.ts`, `site/src/lib/product-view-i18n.ts`
- `site/src/components/ProductViewPage.astro`
- `site/src/pages/kiro/[...view].astro`, `site/src/pages/ja/kiro/[...view].astro`
- `site/tests/kiro-page.test.ts`
- `site/tests/fixtures/kiro-synthetic/view.json` (generated: `cd tests/adp && PYTHONPATH=../../src python3 test_adp_wp7_view.py`)
- `docs/design/phase-2/wp7/*`, `docs/evidence/phase-2/wp7/*`

Shared files changed (additive): `site/src/config/display-names.ts` (two constants), `tests/adp/test_adp_extensibility.py` (allow-list entry), `docs/evidence/phase-2/ledger.json` (append), `docs/design/phase-2/overnight/wp-progress.json`.

Verification: `cd site && npm ci && npm run build && npx astro check && npm test`; `python3 -m pytest -q`; strict evidence guard.
