# WP10 local preview check

Date: 2026-12-20. Branch `feat/phase2-kiro-information-pipeline`. Nothing was pushed, and main, production data and AI-DLC data were not changed. No source text is quoted here.

## Method

- The Kiro page route (`/kiro/`) accepts only a synthetic view, so real records are not shown there. The real records appear through the normal update and package pages.
- A local site-data directory was assembled outside the repository: the site's default data (the one used for the AI-DLC baseline) plus the 274 DONE Kiro records of `evidence/runs/kiro/*/*/record.json`, exported with `adp.sitedata.export_site_data` (states REVIEW_REQUIRED and APPROVED, not marked preview).
- Build: `ADP_SITE_DATA=<that directory> ADP_OUT_DIR=<outside the repo> ASTRO_TELEMETRY_DISABLED=1 XDG_CONFIG_HOME=/tmp/xdg npm run build`. Result: 631 pages (567 with the production AI-DLC data as base). A control build without Kiro data produced 19 pages and its six AI-DLC page hashes equal the baseline file.
- Automated checks ran over all 274 records, in both `en` and `ja` pages (548 pages). Filter checks ran the site's own `filters.ts` on the data attributes of the built list pages (`/updates/` and `/ja/updates/`).

## Results

| Item | Result | Evidence |
|---|---|---|
| ja/en article display, all 274 records | PASS | Every record has an en and a ja page. `<html lang>` is correct, the localized title of the record is on the page, and ja pages contain Japanese text. 12 hits of the pattern `${` come from literal placeholder names in CLI entries and are content, not defects. |
| One sample per category and all categories | PASS | Pages exist and render for all categories: Blog 14, CLI 72, IDE 55, Models 42, General 29, Web 27, Extensions 6, Mobile 3, Crew changelog 1, Crew tags 25 (total 274). |
| Category classification | PASS with note | The package page lists the divisions IDE, CLI, Web, Crew, Models, Blog and Powers. General, Extensions and Mobile entries belong to the Models division by design (`category_divisions`). Powers shows "Uncollected, no sources are mapped yet". Note: real records have no `primary_category`, so the list has no per-category filter. The category is visible only in the title (for example "Kiro CLI ...") and the update type. |
| Search and filter | PASS | On both en and ja lists (276 items = 274 Kiro + 2 AI-DLC): package Kiro 274, AI-DLC 2; type blog 14, changelog 235, git tag 25; analysis state ANALYZED 274. Search "3.13.0" finds the one CLI entry, a nonsense term finds none, "Kiro CLI" 143 (en) and 133 (ja), a Japanese term finds 113 on the ja list and 0 on the en list. |
| Source links | PASS | All 249 kiro.dev records link to their own official URL (kiro.dev changelog or blog page, plus the .md source). All 25 tag records link to the pinned commit in `kirodotdev/KiroCrew`. No other external hosts appear in the page body. Same in ja. |
| Version and date display | PASS | Tag-only records show "Not recorded (tag only, no release date)" and the version, with no release date. 21 of 25 say that the CHANGELOG heading date is not a release date or publication date. The other 4 show no date claim at all. A "GA" hit on 4 tag pages is the title of a related update (a feature name), not a claim about the page. Changelog and blog records show their entry date. |
| AI-DLC pages unaffected | PASS | Baseline `aidlc-before.txt` (6 pages): the control build equals it byte for byte. With Kiro data added, the six pages differ only by the Kiro entry in the shared sidebar navigation (status pill "Not published yet" becomes "Pending review"); a tag-level diff showed exactly 2 changed lines per page. The AI-DLC page bodies are identical. Other shared pages (home, updates list, about, privacy, 404) change for the same reason or because they list Kiro items. |
| Smartphone layout (390 px) | PASS | Real browser via the Playwright power, pages served from a fake origin by request routing (the browser cannot read local files or ports). en and ja package page `/packages/kiro/` and article `/updates/kiro-changelog-cli-3-13/`: `scrollWidth` equals `clientWidth` (390), no element overflows. Screenshots below. Existing vitest responsive and CSS tests also pass. |
| `cd site && npm test` | PASS | 48 files passed, 834 tests passed, 8 skipped. |

## Screenshots

`/projects/sandbox/wp10-preview/` (not in the repository): `en-kiro-list-390.png`, `ja-kiro-list-390.png`, `en-kiro-article-390.png`, `ja-kiro-article-390.png` (390x844, first viewport). Japanese text shows as boxes in the ja screenshots because the sandbox browser has no CJK font and the harness does not serve the web fonts (they return 404 there). The page layout is valid. The real site ships the Noto Sans JP font files.

## Defects

- No concrete display defect needing a code fix was found, so no site code was changed.
- Observation, not fixed: the Kiro package description reads "Currently tracked through the Kiro Crew repository", which is out of date now that the lineup lists IDE, CLI, Web, Models and Blog. The text comes from `packages/kiro/package.json` and is a production display string, so the owner should decide.
- Observation: the per-category filter is absent for real records (see above). Adding one would be a UI change, outside this check.
