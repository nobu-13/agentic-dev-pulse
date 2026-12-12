# UI/UX final polish report (WP1 to WP9)

Labels: VERIFIED (observed in this run), REPORTED (stated by an earlier delivery or the task description), INFERENCE, UNKNOWN, NOT_EXECUTED.

Scope note: the approved mockup images and the human Safari screenshots were not available to any implementing agent. Every comparison with them is NOT_EXECUTED. The visual review is against the orchestrator's textual mockup description and the agent's own before/after screenshots (`screenshots/final-polish/`). The reviewer is the implementing agent, not an independent reviewer (no separate review agent was run: NOT_EXECUTED).

## 1. Results per work package

| WP | Result | Label |
| --- | --- | --- |
| WP1 design system | palette unchanged; icon card headings, accent gradient on Featured and Quick Summary, `--on-primary` for AA contrast on primary fills, hierarchy and card spacing unified (`design-system.md`) | VERIFIED (screenshots, contrast test) |
| WP2 shell and global search | one title per page (breadcrumb in the top bar, h1 in main), global search in the top bar, GitHub link in the sidebar, display names from one metadata file | VERIFIED (browser checks) |
| WP3 Overview | stat cards with icons, short Featured card (lead sentence and up to three points taken from existing analysis, no generated text), Latest updates directly below, compact side cards | VERIFIED |
| WP4 Article | Quick Summary first, collapsible numbered Technical Analysis, Methodology moved down, AI/review/unverified facts kept in the header, sticky right column | VERIFIED |
| WP5 Package Detail | generic structure, optional Product Lineup (dynamic grid) and timeline, compact Information Sources with expandable details, "Source coverage" wording | VERIFIED |
| WP6 Latest Updates | styled native selects, URL state (q, package, product, category, type, state, period, sort, page), compact cards, glance, By package donut, filter summary | VERIFIED |
| WP7 EN/JA | one language per page, strings centralised in `lib/i18n*.ts` | VERIFIED for checked pages |
| WP8 defects and responsive | five known defects fixed in FEAT-005 (mixed-precision dates, https-only discussion link, ANALYZED tie-break tests, `build.test.ts` ternary, derived package tests); widths 360 to 1440 pass | VERIFIED (tests, browser) |
| WP9 review and regression | this report; fixes listed in item 3 | VERIFIED |

## 2. Human acceptance findings (Safari review) and handling

The five findings of the human review, per screen. Scores before: Overview 83, Article 81, Package AI-DLC 80, Package Kiro 78, Latest Updates 85.

| Screen | Low density | Long text pushes content down | Internal info too prominent | Weak hierarchy | Below mockup polish |
| --- | --- | --- | --- | --- | --- |
| Overview | Featured shortened to 282 px (EN); Latest updates and first row above y=900 at 1440x900 (VERIFIED) | lead sentence plus up to three points, full text on the article (VERIFIED) | sources card compact, no source ids (VERIFIED) | stat cards with icons, card headings with icons (VERIFIED) | gradient Featured card with illustration; mockup comparison NOT_EXECUTED |
| Latest Updates | one filter card, ~84 px cards, side column with three cards (VERIFIED) | summary clipped to one line with the full text on the article (VERIFIED) | no source ids or class lists on cards (VERIFIED) | count, sort and filter summary separated (VERIFIED) | styled selects with icons; mockup comparison NOT_EXECUTED |
| Article Detail | Quick Summary and Technical Analysis heading above y=900 at 1440 (EN 765) (VERIFIED) | methodology moved below Evidence, long summary folded (VERIFIED) | metadata in a collapsed block, transparency facts stay in the header (VERIFIED) | numbered groups, FACT/INFERENCE/UNKNOWN as text badges (VERIFIED) | mockup comparison NOT_EXECUTED |
| Package AI-DLC | latest update, glance and sources visible in one screen at 1440x900 (VERIFIED by screenshot) | sources are one-line rows (VERIFIED) | ids, paths and permission text inside expandable rows (VERIFIED) | header with icon tile and status (VERIFIED) | no lineup for AI-DLC, as required (VERIFIED) |
| Package Kiro | lineup in one row of five at 1440 (VERIFIED) | same as AI-DLC | same as AI-DLC | status chips per tile (VERIFIED) | mockup comparison NOT_EXECUTED |

## 3. Before and after per screen

Screenshots: `screenshots/final-polish/before` (commit 5bb88bf) and `after` (the test-target commit). Same file names in both folders, JPEG, top 2400 px of the page. Measured after values at 1440x900 (VERIFIED): Overview Featured 282 px EN / 306 px JA; Latest updates heading bottom 673 / 697; first row bottom 761 / 772. Before numbers were not measured numerically (UNKNOWN); the before screenshots show the tall Featured card.

Defects found in this review and fixed (each re-checked afterwards in the browser run):

1. Sidebar package row wrapped "AI-DLC" onto two lines.
2. Text on solid primary was 4.26:1, now 4.64:1 with `--on-primary`.
3. "Why this update?" was pushed out of its paragraph by invalid HTML (details inside p) and added 44 px to Featured (326 to 282 px).
4. On phones the Analysis status card preceded the Quick Summary (Quick Summary y=970, now 676 EN / 602 JA).
5. Latest Updates on phones: side column touched the list.
6. The browser script's focus check missed the `::after` ring.

## 4. Remaining differences from the approved mockups

NOT_EXECUTED for the images. Against the textual description: the Featured artwork is a simple isometric shape; the phone top bar has two rows (logo row, then search icon with EN/JA); on phones the Kiro lineup is two columns with a full-width fifth tile; JA Featured (306 px) is taller than EN (282 px); inline text links are under 44 px tall; the By package donut is a single ring with the sample data. Details in `design-conformance.md`.

## 5. Representative screenshots

20 files per side in `screenshots/final-polish/before` and `after`: six screens (home, updates, article, pkg-aidlc, pkg-kiro, pkg-zeta) at 1440x900 and 375x812 in EN; home, updates, article, pkg-kiro at 1440x1080 in EN; home and article at 1440x900 and 375x812 in JA. The script can write all sizes (`ADP_SHOT_DIR`); the rest were not committed.

## 6. Information density

VERIFIED at 1440x900 (final data): Latest updates heading is visible (bottom 673 EN, 697 JA) and the first row ends at 761 / 772. Article: Technical Analysis heading top 765. Phone article: Quick Summary top 676 (EN) / 602 (JA) of 812. Featured card 282 / 306 px against the described 260 to 300 px.

## 7. Global search

VERIFIED (EN and JA): typing a term in the top bar and pressing Enter opens Latest Updates with `?q=`; the page search box shows it; matching updates are listed; an unmatched term shows the empty notice; the language switch keeps the query; works from Overview, a package page and an article. On phones the search icon opens the field and Enter navigates. Back and forward restore sort and package; Clear filters resets the URL; deep links are restored and a page past the end is clamped (many build). Search covers title, package, version, summary and available analysis text (REPORTED from FEAT-002/004 and tests).

## 8. Package extensibility

VERIFIED: `many` (kiro and aidlc, 12 records), `zeta` (package without a definition) and `tmpl` build and pass overflow, console and content checks; zeta shows a readable name, updates, no lineup. Kiro lineup is one row of five at 1440; the grid is computed from the division count (`lineupColumns`), not fixed to five. AI-DLC shows no lineup. Display names come from `site/src/config/display-names.ts`; unknown ids fall back to a readable form.

## 9. EN and JA

VERIFIED: all browser checks run in both languages; Overview and package pages show one language (screenshots viewed: JA Kiro package, JA sidebar). Article text is shown as supplied by the data. Packages without translated descriptions show the original text (INFERENCE: acceptable by the task rule against invented translation). Japanese typography beyond the viewed screens was not individually reviewed (UNKNOWN).

## 10. Responsive

VERIFIED: no horizontal overflow and no console errors at 360, 375, 768, 1024, 1440 (EN and JA) on every page of four builds, plus 1440x900, 1440x1080, 375x812. Menu opens and closes (button and Escape), search icon works, filters collapse behind a button on phones, tap targets of menu, search and filter buttons are at least 44 px. Human phone check: NOT_EXECUTED. Safari: NOT_EXECUTED.

## 11. Accessibility

- Contrast (VERIFIED, `contrast-ratios.txt`): text on canvas 17.43, text-secondary 7.41, accent 7.29, success 9.87, warning 11.37, error 6.86, info 7.47; the lowest text pair is error on surface 5.71; `--on-primary` on primary 4.64. All at least 4.5:1. Tinted pill backgrounds, hover and disabled states: NOT_EXECUTED.
- Keyboard (VERIFIED): the skip link is the first stop; focused controls show a ring (including card links); accordion opens with Enter and closes with Space; source rows open by keyboard; the period select changes with the arrow key and updates the URL.
- State not by colour only (VERIFIED): FACT / INFERENCE / UNKNOWN badges carry text; status pills carry text.
- Screen reader, zoom, forced colours, Safari keyboard behaviour: NOT_EXECUTED.

## 12. Regression

All at the test-target commit: `python3 -m pytest -q` 864 passed (VERIFIED); `npm test` 274 passed in 19 files (VERIFIED); `astro check` 0 errors, 0 warnings (VERIFIED); `npm run build` 18 pages (VERIFIED); browser 535 passed, 0 failed (`browser-run-final-polish.txt`, rerun after the review fixes: 535 passed, VERIFIED). Preview boundary: `ADP_REQUIRE_PUBLISHED=1 npm run build` exits 1 (VERIFIED); with the final-refinement preview data it refuses with "index.preview_not_published is not false". Publication Gate code untouched (item 13). No existing test expectation was weakened; earlier features changed expectations only where the design changed (recorded in the FEAT-002 and FEAT-003 notes: breadcrumb text, sidebar links, section order).

### Review fixes (second review)

- Date rule: no missing month or day is guessed, not even for ordering. Dates are compared only on the components both have, so `2026-05` and `2026-05-20` overlap. Overlapping dates tie on the date; the more precise one is listed first (in both sort directions), then update_id. A less precise date sorts after every more precise date it contains, so this is a total order and input order does not matter. Featured Update: items clearly older than another dated item are out; among the rest an ANALYZED item wins, then the more precise date, then update_id. Tests in `dates.test.ts` were updated for the new rule (VERIFIED).
- Code spans (backticks) in Quick Summary, Featured lead and key points render as `<code>` (`Inline.astro`, `inlineParts`). Backticks inside claim items are unchanged and still show as text (not in the extract scope, UNVERIFIED as a design choice). JA Featured stays under 320 px (306 px measured).
- "1 item" singular form added (EN; JA unchanged).
- The sidebar assertions in `build.test.ts` and `shell.test.ts` (Privacy, Corrections, GitHub) were deliberately reversed because the design moved those links into the sidebar.
- Kiro and AIDLC package assertions are pinned again (`package.test.ts`); the type filter options are asserted with a two-type fixture built in `updates.test.ts`. The conditional `f-state` check in `agentic.test.ts` stays; `expectedFilterIds` covers it.
- Not changed: the phone article shows "Specific changes" collapsed by design (script collapses groups without UNKNOWN items on phones; tests check the server-rendered HTML). The collapsed "On this page" card on phones is a closed details element. "AIDLC v2.11.5" in the title is the source release title, not site text, and is left as data.

## 13. Forbidden-area diff

`git diff --name-only 5bb88bf` was checked for any path outside `site/`, `docs/design/phase-1/ui-redesign/`, `docs/ops/ui-browser-check.md`: none (VERIFIED at the final HEAD). No change to collection, analysis, gates, schemas, registry, packages, Phase 0 evidence or scheduled tasks.

## 14. Unverified items and limits

NOT_EXECUTED: comparison with approved mockup images and Safari screenshots; Safari, Firefox, real phone; independent reviewer agent; screen reader. Limits: inline text links below 44 px; JA Featured taller than EN; two-row phone top bar; before-state numbers not measured; before screenshots are of the whole page top 2400 px only. No GitHub Pages, giscus or Discussions, no HUMAN_APPROVED.

## 15. Final test-target SHA

`700cd6c1b21c844e8f564849ad2afcac5590fa20`. It contains all code, tests and the browser script. Later commits only add documentation, logs and screenshots (the earlier test-target `ce4561d` was superseded by review fixes).

## 16. Final HEAD SHA

The commit that adds this report. A file cannot contain its own commit SHA, so it is stated in the hand-off message of the run and by `git rev-parse HEAD`. Not pushed by the sub-agent; the caller pushes.

## 17. PR

https://github.com/nobu-13/agentic-dev-pulse/pull/16 (Draft; not modified by this work).

## 18. Self-score (does not replace human acceptance)

| Item | Max | Self-score | Basis |
| --- | ---: | ---: | --- |
| Conformance to approved mockups | 30 | 24 | structure and density follow the textual description; images not compared (NOT_EXECUTED), artwork and phone top bar differ |
| Information design and visibility | 20 | 17 | Featured 282 px, content above the fold, hierarchy and AA contrast verified |
| Package generality and extensibility | 20 | 18 | dynamic lineup, zeta and many builds pass; Kiro-specific metadata is data-driven |
| Responsive and operability | 15 | 12 | 535 checks; phone hardware NOT_EXECUTED, inline links under 44 px |
| Existing features and publication control | 15 | 15 | all tests pass, boundary exits 1, no forbidden path |
| Total | 100 | 86 | below the 95 target; the human review decides |

INFERENCE: the self-score is probably optimistic in the first row because no mockup image was seen. Human phone check and Safari review are NOT_EXECUTED.

## 19. Human final acceptance steps

1. `git fetch origin && git checkout feat/phase1-autonomous-mvp`, check `git rev-parse HEAD` against the PR body.
2. `cd site && npm ci && ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build && npm run preview`.
3. In Safari on macOS open `/`, `/updates/`, `/updates/aidlc-release-v2.11.5/`, `/packages/aidlc/`, `/packages/kiro/` and the `/ja/` versions at 1440x900. Compare with the approved mockups and the five findings in item 2.
4. Check the global search, the filter URL with back and forward, the accordion by keyboard (Tab, Enter) and the language switch.
5. On a real phone (or Safari responsive mode at 375 wide) check the menu, search icon, filter button, Quick Summary and the Kiro lineup.
6. Check `ADP_REQUIRE_PUBLISHED=1 npm run build` exits 1 (see `docs/ops/ui-browser-check.md`).
7. Write the scores and the decision in the PR. Nothing here approves, merges or publishes.
