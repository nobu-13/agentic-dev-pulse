# WP3 implementation plan

Files fixed before coding:

1. `src/adp/kiro_feed.py`, `src/adp/kiro_html.py`, `src/adp/kiro_dedupe.py` (new).
2. `tests/adp/test_adp_wp3_adapters.py`, `tests/adp/test_adp_wp3_dedupe.py` (new).
3. `tests/adp/fixtures/kiro_synthetic/`: `dedupe_cases.json`, `rss_sample.xml`, `atom_sample.xml`, `page_sample.html` (new, invented text).
4. `docs/design/phase-2/wp3/{design,implementation-plan}.md`, `docs/design/phase-2/wp2/review-notes.md` (additive).
5. `docs/evidence/phase-2/wp3/verification-summary.{json,md}` plus ledger append.
6. `docs/design/phase-2/overnight/wp-progress.json` (WP3 status).

Shared modules touched: none.

Order: gate door and parsers, HTML adapter, dedupe, fixtures, tests, coverage measurement, docs, evidence, ledger, commit.
