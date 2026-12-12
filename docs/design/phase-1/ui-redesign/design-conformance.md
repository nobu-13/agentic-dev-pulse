# Design conformance: dark dashboard redesign

Labels: VERIFIED (observed in this run), REPORTED (stated by another source), INFERENCE, UNKNOWN, NOT_EXECUTED.

Reference: the approved mockup description in the task context (dark #101014 canvas, 240px #19191F sidebar, #9146FF active nav, cards #222229 with #303039 borders and 12px radius). The mockup image itself was not available to the agent; conformance is against the description (UNKNOWN for anything the description does not state).

Evidence: headless Chromium 151.0.7922.10 (Linux), 335 checks passed (`browser-run.txt`), screenshots at 360, 375, 768, 1024, 1440 px in `screenshots/` (en and ja; Overview, Latest Updates, Article Detail analyzed and TEMPLATE, Package Detail aidlc, kiro and synthetic zeta, menu open at 360/375/768, filter panel open at 375). Screenshots were read by eye by the agent (the agent is not a human reviewer).

## Global tokens and shell

| Item | Result | Label |
| --- | --- | --- |
| Canvas #101014, sidebar #19191F | computed colors rgb(16,16,20) and rgb(25,25,31) at 1440 | VERIFIED |
| Sidebar width 240px | measured 240 at 1440 | VERIFIED |
| Active nav purple, cards, borders, 12px radius | seen in screenshots; token values enforced by `css.test.ts` | VERIFIED |
| Mobile menu (below 64rem) | opens, closes with X and Escape at 360, 375, 768 | VERIFIED |
| Keyboard focus ring, skip link first | checked at 375 and 1440 | VERIFIED |
| Safari, Firefox, real devices | not run | NOT_EXECUTED |

## Screens

- **Overview**: summary tiles, featured update, package status, community, information source status, product lineup. No overflow at five widths in en and ja. No defect found by visual inspection (VERIFIED for what was viewed: 1440 en, 375 and 360 crops; other widths not individually inspected, UNKNOWN beyond the overflow and console checks).
- **Latest Updates**: search, filter panel, list, pager. Filters narrow the list and clear (VERIFIED on `many` fixture at 1440 and 375). Long text in `many` did not overflow at 360 (VERIFIED).
- **Article Detail**: analyzed record (aidlc-release-v2.11.5) and a TEMPLATE record render with no overflow and no console error at all widths, en and ja (VERIFIED). Content order was viewed at 375 (top only).
- **Package Detail**: aidlc, kiro and the synthetic `zeta` package (no definition file) render with no empty card and no overflow (VERIFIED). Zeta view at 360 inspected.
- **Mobile (360, 375, 768)**: top bar with menu button and language segment, sidebar as a panel (VERIFIED).

## Deviations from the reference

| # | Deviation | Reason | Impact |
| --- | --- | --- | --- |
| 1 | Star and share buttons, Analysis page, tabs, donut charts, Breaking counts omitted | No data in the contract for stars, shares, cross-update analysis or breaking totals | Visual only. Text lists replace charts. Needs a data contract change (human decision) if wanted |
| 2 | Update type filter uses `source_type` only | No other type field exists | One option in the sample data, so the filter is a no-op there |
| 3 | Product lineup has no highlighted tile | Items carry no division mapping | Tiles are neutral |
| 4 | Operations checklist omitted | No real data | None |
| 5 | Pagination numbers and Prev/Next appear only above 10 items | Avoids dead controls | Sample data shows no pager |
| 6 | Package Detail is one page with anchors, not tabs | Works without JS and keeps content linkable | Different from tab mockup |
| 7 | Product description and repository note shown as in data, English only | Data is English only, no translation invented | Japanese pages show English text there |
| 8 | Evidence card lists locators only, quotes stay inline per claim | Quotes belong to claims | Less compact |
| 9 | Source status: ENABLED shows "Enabled" with help text that collection is not implied; UNCONFIRMED shows "Not available"; non-https endpoints shown as plain code | Avoid implying collection or permission | Wording differs from a green/red status |
| 10 | Article table of contents rendered twice (desktop nav, mobile details), toggled by CSS | No JS needed | Duplicate links in the HTML |
| 11 | Technical Analysis groups open in HTML; JS collapses groups without UNKNOWN claims under 768px | Keep content without JS | Mobile starts shorter only with JS |
| 12 | Overview "Analysis ready" shows real 0 when items exist but none analyzed; "Not available" only without data | Honest numbers | None |
| 13 | No classification bar when data has no classified claims | No data | None |
| 14 | No search field in the global top bar | Search lives on Latest Updates | One more click |
| 15 | No Analysis, GitHub, Privacy, Corrections nav items (Privacy and Corrections are in the footer) | No Analysis page; avoid duplicate links | Nav is shorter than the mockup |
| 16 | No command-K hint | No command palette exists | None |
| 17 | Own pulse logo, no Kiro logo | Unofficial project, no official marks | Brand differs from mockup |

## Visual defects found and fixed

None found in the inspected screenshots, so no `site/src` change was made in FEAT-004 (VERIFIED for the views listed above; UNKNOWN for views not individually inspected). Observation, not a defect: the first card in lists has a purple outline (leading item highlight) including on the synthetic package page.

## Final polish update (UI/UX final polish, WP1 to WP9)

Reference: the orchestrator's textual description of the approved mockups and the human Safari review findings. The approved mockup images and the Safari screenshots were NOT available to the implementing agent: any comparison with them is NOT_EXECUTED. Visual review below is against the textual description and the agent's own before/after screenshots (`screenshots/final-polish/{before,after}`, JPEG, top 2400 px).

Evidence: 535 browser checks passed, 0 failed (`browser-run-final-polish.txt`), at 360, 375, 768, 1024, 1440 and at 1440x900, 1440x1080, 375x812, EN and JA, on four builds (final, tmpl, many, zeta). Text contrast ratios in `contrast-ratios.txt`.

The "Deviations" table above is the state before the polish. Items changed by the polish: 1 (a donut chart for By package now exists on Latest Updates; no star, share, tabs or Analysis page), 14 (global search restored in the top bar), 15 (GitHub, Privacy and Corrections are in the sidebar; no Analysis item), 11 (on phones the Technical Analysis groups without UNKNOWN or security items are collapsed; the first group is open on desktop), 7 (the Overview shows one language per page).

| Screen | Mockup description point | Result | Label |
| --- | --- | --- | --- |
| Overview | four stat cards, Featured 260 to 300 px, Latest updates directly below | Featured 282 px EN, 306 px JA at 1440; Latest updates heading bottom at 673 (EN) and 697 (JA), first row bottom at 761 and 772, inside 900 | VERIFIED |
| Overview | right column Package status and Community | present, compact; Information source status also present | VERIFIED |
| Latest Updates | one filter card, labelled selects, count and sort, right column glance, donut, filter summary | present; filters without real choices are hidden (sample data has one package, so only Period shows) | VERIFIED |
| Article | breadcrumb in top bar, Quick Summary, numbered collapsible groups, sticky right column | present; Quick Summary top 676 (EN) and 602 (JA) on 375x812 | VERIFIED |
| Package Kiro | Product lineup 5 tiles in one row, compact sources | one row at 1440 (tops equal); sources collapsed rows | VERIFIED |
| Package AI-DLC | no lineup | none rendered | VERIFIED |
| Mobile 375 | hamburger, logo, search icon, collapsed filters | search icon and EN/JA wrap to a second row under the logo row; filters collapsed behind a button | VERIFIED (wrap is a difference from the description) |

Remaining differences (honest list): Featured card has a small isometric illustration, not the mockup artwork (UNKNOWN how close). Mobile top bar uses two rows. On a phone the Kiro lineup is two columns with a full-width fifth tile. Inline text links are under 44 px tall (documented limitation, buttons, summaries, rows are at least 44 px). JA Featured is 306 px against EN 282 px because the Japanese sentences are longer. Package status donut on Latest Updates is one full ring with the sample data (one package).

## Visual defects found and fixed in the final polish review

1. Sidebar package row wrapped "AI-DLC" to "AI-" and "DLC": nav row now keeps the name on one line (smaller pill, tighter gaps).
2. White-ish text (#F5F5F7) on the solid primary fill measured 4.26:1 (below AA): `--on-primary` (#FFFFFF, 4.64:1) now colors text on buttons, current nav items, the language segment and the skip link.
3. On Overview the "Why this update?" disclosure was moved out of its paragraph by the HTML parser and sat on its own row, adding 44 px to the Featured card: markup is now a div; Featured went from 326 to 282 px (EN).
4. On phones the Analysis status card came before the Quick Summary (Quick Summary at y=970): the status card now follows the main column; the transparency facts (AI generated, review state, facts unverified, unknown count) stay in the article header.
5. Latest Updates on phones: no space between the list and the "Updates at a glance" card: fixed.
6. The browser script's focus check ignored the ring drawn on `::after` of stretched card links: the check now looks at it.
