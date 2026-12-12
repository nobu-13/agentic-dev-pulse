# WP7 UI/UX hardening (FEAT-004)

## Implemented
- Version sort: Latest Updates has two new sort options, "Version, highest first" (`sort=version`) and "Version, lowest first" (`sort=version-asc`). They order by release tag only (`compareVersions`, `sortRows`), never by date, so date order and version order are not mixed. An item without a published date (Tag-only) keeps `date: null` and is ordered by its tag; no date is invented. Items without a parseable version come last. The default sort stays `newest` (date), and the featured-card rule is unchanged.
- Tap targets: the EN/JA switch and breadcrumb links now use `--tap` (2.75rem, 44px) instead of 2.25rem and 1.75rem.
- 404: GitHub Pages serves only the root `404.html`, so one bilingual page is kept (Japanese text marked `lang="ja"`). A separate `ja/404` page would be unreachable and would break the preview/official noindex checks.
- Discussions link: already shown only from the record's own `discussion.url` or an enabled giscus repo, so no guessed Discussions URL can 404 while giscus is disabled. A test now pins this.

## Checked, no change needed in this change set
Existing code and tests already cover: AWS impact label, source registry permission wording, Markdown and code rendering, TOC, cookie banner layout, evidence display. No new defects were reproduced for these, so nothing was changed. Not re-verified in a real browser in this run (browser spot check NOT_EXECUTED; jsdom is not a browser).

## Sitemap and robots.txt design (not implemented)
- Preview build (`ADP_PREVIEW_DEPLOY=1`): keeps the Disallow-all robots.txt and noindex on every page. No sitemap, ever.
- Official build: writes neither file today. A sitemap or permissive robots.txt would be added only by the human publication step, after the Publication Gate and approval check pass, and only listing pages from the approved data set. Unapproved or preview data must never appear in it.
- Not implemented now because it would add a public indexing surface without a human approval decision. `tests/ui-hardening.test.ts` pins the current boundary.
