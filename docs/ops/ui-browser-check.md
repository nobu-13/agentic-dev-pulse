# UI browser check (reproduction steps)

Status: NOT_EXECUTED in this environment. One bounded attempt, `npx playwright install chromium` (about 100 s limit), failed with `Failed to download Chrome for Testing ... Download failure`. The browser CDN is not reachable from the sandbox. No further environment work was done. The existing test file is `site/tests/browser/viewports.playwright.mjs` (widths 360, 375, 768, 1440; pages home, detail, ja home, ja detail; FACT/INFERENCE/UNKNOWN labels on the detail page). Vitest, `astro build` and `astro check` do run here and are recorded in the task report.

## Run on a local machine

1. `cd site && npm ci`
2. `npm i --no-save @playwright/test && npx playwright install chromium` (no change to `package.json`).
3. Build against local preview data: `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run build` (the final content refinement preview; the content quality preview `docs/evidence/phase-1/content-quality/aidlc-final/site-data` is kept as history; without `ADP_SITE_DATA` the default input is an older evidence preview; the detail path `updates/aidlc-release-v2.11.5/` must exist in it, otherwise change `PAGES` in the test).
4. `npm run preview` in one terminal (serves `http://localhost:4321/`).
5. In another terminal: `ADP_BASE_URL=http://localhost:4321/ npx playwright test tests/browser/viewports.playwright.mjs`.

## Manual checklist for items the file does not cover

Check at 360, 375, 768 and 1440 px: no horizontal scroll. The test file covers overflow and the three label kinds only. A human checks these by eye:

- Filters on the home page (package, analysis state) narrow the list and can be cleared.
- The ja/en switch keeps the current page (home and detail) and translates labels.
- Article detail shows the FACT / INFERENCE / UNKNOWN sections and the AI label (model UNKNOWN, facts not human verified).
- Analysis result states (analyzed, not analyzed, template) show distinct badges.
- Related items link to existing pages.

Record the outcome as VERIFIED with date, browser version and commit SHA, or leave NOT_EXECUTED.

## Acceptance check on your own machine (pre-acceptance, minimal)

Use the latest analysis preview data, the final content refinement (two consolidated AI-DLC records under prompt v3 with a Quick summary, `local_dry_run` true, not published): `docs/evidence/phase-1/final-refinement/aidlc-final/site-data`. History: the content quality run 3 preview `docs/evidence/phase-1/content-quality/aidlc-final/site-data` and the operational-readiness preview `docs/evidence/phase-1/operational-readiness/aidlc-final/site-data` stay in git; the pre-acceptance preview and the default `m3` data are older. No Chromium download is needed for the manual steps: any desktop browser with a responsive-design mode works. The Playwright file above is optional.

1. Start the site (`cd site && npm ci`):
   `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run dev` (opens `http://localhost:4321/`). Or `npm run build` then `npm run preview` for the built output. Do not expose the dev server to a network.
2. Widths: open the home page and a detail page (`/updates/aidlc-release-v2.11.5/`) at 360, 375, 768 and 1440 px. Pass: no horizontal scroll, text readable, header and filters usable.
3. Filters: on the home page filter by package and by analysis state; the list narrows and the filter can be cleared. (Two records only, both analyzed.)
4. ja/en: switch language on the home page and on a detail page. The page stays the same and the labels and claims change language. Pick 3 claims and compare ja and en meaning (the full list is in `docs/evidence/phase-1/final-refinement/aidlc-final/review-table.md`).
4b. Quick summary: at the top of each detail page (`Quick summary` in English, `クイックサマリー` in Japanese) read the 8 points. Each says whether action is needed (REQUIRED, RECOMMENDED, NONE), carries a FACT, INFERENCE or UNKNOWN label no stronger than the items it points at, and links to those items. Open two of the links and check that the item says the same as the point; in v2.11.4 check that the `guard_policy: off` item is marked as existing behavior (not new in 2.11.4).
5. Article detail: title, version, release status, link to the upstream release, the preview banner ("not published"), the AI label (model UNKNOWN, facts not human verified).
6. Technical analysis: each claim shows FACT, INFERENCE or UNKNOWN as text, not only by colour. Evidence quotes are short. AWS developer impact items show their class (CONTEXTUAL_IMPACT) with assumed context, conditions and unverified items. Coverage shows lines read (v2.11.5: 4 to 102, v2.11.4: 4 to 146 of its own commit's `CHANGELOG.md`; the lines the analysis sets aside as MINOR are listed with a reason) and no unread range; evidence shows quotes and reference links with commit-pinned permalinks.
7. Related items: links on the detail page open an existing page (this data has two records, so check that the link to the other version works).
8. Publication boundary: the site shows the "preview, not published" banner. From the repository root run `PYTHONPATH=src python3 -m adp.cli publish-check`. Expected: `REJECTED NO_PUBLISHED_INDEX` and exit 1 (nothing is published, `data/site-data` does not exist). Also confirm `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build` refuses to build (the message names the preview marker and the missing `human_review` marker).

Record the result per step with date, browser and version, and the commit SHA. Leave a step NOT_EXECUTED if you did not run it. This file does not record any approval.

## Preview procedure with the final refinement data: result of the agent's run (final content refinement run B, 2026-12-09)

Commands (from `site/`, `HOME=/tmp ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/final-refinement/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build` | 12 pages built; both detail pages (English and Japanese) of v2.11.4 contain the Quick summary heading | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<that preview> npm run build` | refused, exit 1: "index.preview_not_published is not false", "aidlc-release-v2.11.4: no human_review marker" | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli publish-check` (repository root) | `REJECTED NO_PUBLISHED_INDEX` (nothing is published) | VERIFIED |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium is not available in this sandbox and the download was not retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above.

## History: preview procedure with the content quality data (content quality run 3, 2026-12-09)

The note below is kept as written. It refers to the content quality preview data (`docs/evidence/phase-1/content-quality/aidlc-final/site-data`), which the final refinement data above supersedes for review.

Commands (from `site/`, `HOME=/tmp ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/content-quality/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=../docs/evidence/phase-1/content-quality/aidlc-final/site-data npm run build` | 12 pages built | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<that preview> npm run build` | refused, exit 1: "index.preview_not_published is not false", "aidlc-release-v2.11.4: no human_review marker" | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli publish-check` (repository root) | `REJECTED NO_PUBLISHED_INDEX` (nothing is published) | VERIFIED |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium is not available in this sandbox and the download was not retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above.

## History: the earlier preview procedure (operational-readiness data, 2026-12-09)

The note below is kept as written. It refers to the earlier preview data (`docs/evidence/phase-1/operational-readiness/aidlc-final/site-data`), which the content quality data above supersedes for review.

### Preview procedure with the latest AI-DLC analysis: result of the agent's run (2026-12-09)

Commands (from `site/`, `ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/operational-readiness/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=<preview> npm run build` | 12 pages built (home, about, privacy, corrections, two detail pages, each in en and ja) | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<preview> npm run build` | refused: detail is marked preview, detail has no human_review marker | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 npm run build` (reads `../data/site-data`, which does not exist yet) | refused | VERIFIED |
| Built HTML check (grep of `dist/`): ja home and detail exist, home lists both releases, filter controls present, detail shows FACT, INFERENCE and UNKNOWN as text, link to `github.com/awslabs/aidlc-workflows`, link to the other release, preview banner, `viewport` meta, giscus block present but `data-giscus="disabled"` with no giscus script | all present | VERIFIED (static markup only) |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium unavailable, no download was retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above. giscus, Discussions and Pages stay disabled (`site/src/config/community.ts`).
