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
- Observation (fixed in WP11 Task B, see the last section): the Kiro package description read "Currently tracked through the Kiro Crew repository", which is out of date now that the lineup lists IDE, CLI, Web, Models and Blog. The text comes from `packages/kiro/package.json` and is a production display string, so the owner should decide.
- Observation (fixed in WP11 Task B): the per-category filter was absent for real records.

## WP11 Task B: category filter and Kiro description (2026-12-20)

Same method as above, with 275 Kiro records plus the 34 AI-DLC items of `data/site-data` (309 items), rebuilt after the change (633 pages). Nothing was pushed.

| Item | Result |
|---|---|
| Category filter | PASS. The existing Category select of the list (`/updates/`, `/ja/updates/`) now offers IDE, CLI, Web, Crew, Models, General, Extensions, Mobile, Blog. Real records have no `primary_category`, so the category comes from the update id (rules in `site/src/config/display-names.ts`). Crew includes the 25 tag records. Powers is not offered because it has no source. |
| Counts per category | IDE 55, CLI 72, Web 27, Crew 26, Models 42, General 29, Extensions 6, Mobile 3, Blog 15 (total 275). Same on en and ja. |
| ja/en labels | en: IDE, CLI, Web, Crew, Models, General, Extensions, Mobile, Blog. ja: IDE, CLI, Web, Crew, モデル, 一般, 拡張機能, モバイル, ブログ. |
| Search and combination | PASS. Category CLI + search "agent" gives 53 (en), CLI + a Japanese term gives 49 (ja), a nonsense term gives 0 with the no-match message, package AI-DLC + CLI gives 0, Clear restores 309. `?category=crew` in the address opens the filtered list (26). The category is kept in the address like the other filters. |
| 390 px | PASS. `scrollWidth` equals `clientWidth` (390) on the en and ja lists with the filter panel open, with a category selected, and on the Kiro package pages. Console errors were only the web font 404s of the harness (no external hosts were requested). Screenshots in `/projects/sandbox/wp11-ui-screenshots/`. |
| Kiro description | The package page text now names the changelog and blog categories and the Crew repository, and says coverage is partial and Powers has no source (en and ja). |
| AI-DLC pages | PASS. All 70 AI-DLC page files of the build are byte-identical to the build before the change (same data), so even the shared sidebar is unchanged. |
| `cd site && npx vitest run` | PASS (49 files, 840 tests, 8 skipped, after moving the id rules into the allowlisted `display-names.ts`). `astro check` 0 errors. |

The Kiro-specific Japanese font issue is left to the owner's device check.
