# Kiro UI design

Status: DESIGN_ONLY_NOT_APPROVED. WP1 changes no `site/` file. The site shell is data-driven and reused: it renders whatever packages and updates exist in `data/site-data`. The division filter with `unclassified`, the coverage banner and the fact/insight labels are EXTEND work per the reuse matrix.

## Required UI behavior (INFERENCE, verified later in WP7)

1. Package switcher includes Kiro only when at least one Kiro record is published. No empty Kiro page.
2. Division filter: crew, ide, cli, web, powers, unclassified. A division with no source shows "not covered", never an empty "none".
3. Coverage banner: states which divisions are covered and that the tracker is unofficial and incomplete. Uses `whole_product_coverage: false`.
4. Each update shows source link, source label, official-fact section and an AI-insight section labeled as unofficial interpretation.
5. Related records (same release in several sources) are linked, not duplicated in lists.
6. Japanese and English both rendered; no auto-translation of full source text.
7. AI-DLC pages, URLs and IDs unchanged; a regression test compares AI-DLC output before and after.

## Out of scope

Redesign, new analytics, comments changes.

## Checks

Existing vitest suite plus new fixture-based tests with synthetic Kiro data (WP7). The Astro build and vitest were NOT_EXECUTED in WP1.
