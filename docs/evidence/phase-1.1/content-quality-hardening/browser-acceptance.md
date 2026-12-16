# Browser acceptance (WP10)

Real browser: headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`, pre-installed) driven by Playwright. No jsdom or Vitest result is counted here. `npx playwright install chromium` was blocked in this sandbox (see `analytics-privacy-report.md`), so the installed Chrome was used. Safari, Firefox and real mobile devices are NOT_EXECUTED; "mobile" means Chrome with a narrow viewport (height 800), not a touch device.

Script: `site/tests/browser/phase11-acceptance.playwright.mjs` (serves a built `dist` itself, no network). Results: `ui/phase11-acceptance/*.json` (one entry per page, language and width), screenshots `ui/phase11-acceptance/banner-*.png`.

Scope per run: widths 360, 375, 390, 430, 768, 1024, 1440; EN and JA; 34 article pages; overview, updates, packages (aidlc, kiro), about, privacy, corrections; the 404 page (EN only, the site has one 404.html). 42 pages per language and width, 581 page loads per build.

## Builds run

| Run | Build | Result file |
|---|---|---|
| A. Production-equivalent | official approved data, `ADP_REQUIRE_PUBLISHED=1`, analytics off (no ID) | `official-build.json` |
| B. Candidate review (isolated, never published) | 34 WP9 candidates via `scripts/phase1_1_review_build.py` | `candidate-review-build.json` |
| C. Production-equivalent, analytics on with dummy ID `G-TEST123456` | official data, scratch output, not deployable | `official-data-banner-enabled-dummy-id.json` |

Run C exists only because run A and B render no consent banner (analytics is off without an ID), so banner overlap can only be observed there.

## Results (identical counts in A, B and C unless noted)

| Check | A official | B candidate | C banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong (200 expected, 404 for the 404 page) | 0 | 0 | 0 |
| Horizontal overflow (scrollWidth over innerWidth by more than 1 px) | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` differs from page language | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner fixed without body padding reserved | n/a | n/a | 0 |
| Banner tallest, share of viewport height | n/a | n/a | 24 % (170 px of 800 at 360 px wide, 93 px at 1440) |
| Banner covers a control inside the first viewport | n/a | n/a | 459 pages (see note) |
| Tap targets under 44 px (pages / hits) | 224 / 230 | 224 / 230 | 224 / 230 |
| JA pages with unmarked English prose lines | 7 | 7 | 7 |

Console note: Chrome logs "Failed to load resource: 404" for `/favicon.ico` (the site ships no favicon, on the 404 page and on the first page of each context). The script ignores that one message class; it is the only console message it filtered. A favicon is not part of this feature.

### Banner

The consent banner `#adp-consent` is `position: fixed` at the bottom. The body has `padding-bottom` of 224 px (360 px wide) or 144 px (1440 px wide), larger than the banner, so page content can be scrolled clear of it. In the first viewport the banner does cover controls that sit at the bottom edge (459 of 581 loads); that is how a fixed bottom bar behaves before the visitor chooses. This is recorded, not accepted as a pass. Removing the banner is a human decision (`remaining-risks.md`).

### Tap targets (hits are real, not fixed here)

Excluded by design in the script: the off-screen skip link (shown on focus) and the `visually-hidden` search submit button. Remaining hits:

| Element | Size | Where |
|---|---|---|
| `Home` / `ホーム` link in the header navigation | 36 or 39 px wide, 44 px high | every page at 768, 1024 and 1440 px (72 loads per width) |
| Featured title link `AI-DLC v2.12.0: Main technical changes` (JA title likewise) | 353 to 460 x 29 px | overview and aidlc package pages at 768 to 1440 px (and JA at 430) |

At 360, 375 and 390 px the two groups do not appear in the data. 44 px height is met at all widths for the header link; the width of the short `Home` label is below 44 px on desktop widths, where a pointer is the usual input. WCAG 2.5.8 (24 px) is met. The project's own 44 px rule (WP7) is not met for these elements. Not changed in this feature (scope is verification).

### Language residue

The 7 hits are one string, `Approve and save as scope`, on `ja/updates/aidlc-release-v2.11.0/`, at all 7 widths. It is a quoted UI label from the source and was already known (state.json, WP5). The check treats a text node as residue if it has no Japanese characters, at least 4 English words, is not inside `pre`, `code` or an element marked `lang="en"`, and contains whitespace. English words spread inside Japanese text, short labels and URLs are not caught by this check, so 0 other hits means "none of this shape", not "no English anywhere".

### Not checked by this script

Focus order, screen reader output, colour contrast, print layout, touch gestures, keyboard operation of the banner, zoom to 200 percent, and visual review of the JA machine drafts. Screenshots of the banner were saved but not examined by a human reader.

## Differences between A and B

None in any measured value. The candidate JA `basis_i18n` text changes content, not layout, so these checks cannot show whether the candidate text is better. That needs the independent reviewers.

## Round 1 status

NOT_EXECUTED in a real browser after the round 1 changes. The round 1 renderer changes (approval wording, count labels, sidebar rows, metadata-only labels, glossary hint, package labels) add text and one sidebar row to article pages. They were checked by rendered HTML tests (`site/tests/round1-review.test.ts`, a real `astro build`), not by Chrome. The measurements above (overflow, tap targets, console errors) describe the state before round 1. The extra sidebar row and longer legend text could change layout at 360 px. This is risk R26.

## Round 2 (after independent review round 2)

Rerun in headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`) with Playwright from `/projects/sandbox/_pw` (linked into `site/node_modules`), same script, 7 widths (360, 375, 390, 430, 768, 1024, 1440), EN and JA, 42 pages per language and width, 581 page loads per build. Results: `ui/phase11-acceptance/candidate-review-build-r2.json` (candidate review build), `official-build-r2.json` (official data, `ADP_REQUIRE_PUBLISHED=1`, public site URL), `official-data-banner-enabled-dummy-id-r2.json` (banner on, dummy ID `G-TEST123456`, scratch output).

| Check | Candidate | Official | Banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong | 0 | 0 | 0 |
| Horizontal overflow | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` mismatch | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner covers a control in the first viewport | n/a | n/a | 457 pages (unchanged, human decision) |
| Banner without reserved padding | n/a | n/a | 0 |
| Tap targets under 44 px (pages / hits) | 0 / 0 | 0 / 0 | 0 / 0 |
| JA pages with unmarked English prose | 7 | 7 | 7 |

Tap targets: the earlier 224 pages / 230 hits (breadcrumb `Home` link 36 px wide, featured title link 29 px high) are gone after two CSS changes in `site/src/styles/global.css` (`.breadcrumb a` gets `min-width: var(--tap)`, `.featured-title a` is padded to 44 px with negative margin so the layout does not move). The layout checks stayed at 0 overflow.

JA residue: still the one quoted UI label `Approve and save as scope` on `ja/updates/aidlc-release-v2.11.0/` (7 widths). It is a quote from the source. Not changed.

Not checked, as before: focus order, screen reader output, print, zoom to 200 percent, touch gestures, and a human reading of the screenshots. This round did not save new screenshots. Safari, Firefox and real mobile devices are NOT_EXECUTED.

## Round 3 (after independent review round 3)

Rerun in headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`) with Playwright from `/projects/sandbox/_pw` (linked into `site/node_modules`), same script, 7 widths (360, 375, 390, 430, 768, 1024, 1440), EN and JA, 42 pages per language and width. Results: `ui/phase11-acceptance/candidate-review-build-r3.json`, `official-build-r3.json`, `official-data-banner-enabled-dummy-id-r3.json`.

| Check | Candidate | Official | Banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong | 0 | 0 | 0 |
| Horizontal overflow | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` mismatch | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner covers a control in the first viewport | n/a | n/a | 429 pages (457 in round 2; unchanged by design, human decision) |
| Banner without reserved padding | n/a | n/a | 0 |
| Tap targets under 44 px (pages / hits) | 0 / 0 | 0 / 0 | 0 / 0 |
| JA pages with unmarked English prose | 7 | 7 | 7 |

The round 3 renderer changes (related updates, collection rows, metadata-only analysis line, badge spacing, status labels, Discussions note) add or replace short text. They cause no overflow and no small tap target at any width. JA residue is still the one quoted UI label `Approve and save as scope` on `ja/updates/aidlc-release-v2.11.0/`.

Not checked, as before: focus order, screen reader output, print, zoom to 200 percent, touch gestures, a human reading of screenshots. No new screenshots. Safari, Firefox and real mobile devices are NOT_EXECUTED.

## Round 4 (after independent review round 4)

Rerun in headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`) with Playwright from `/projects/sandbox/_pw` (linked into `site/node_modules`), same script, 7 widths (360, 375, 390, 430, 768, 1024, 1440), EN and JA, 42 pages per language and width. Results: `ui/phase11-acceptance/candidate-review-build-r4.json`, `official-build-r4.json`, `official-data-banner-enabled-dummy-id-r4.json`.

| Check | Candidate | Official | Banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong | 0 | 0 | 0 |
| Horizontal overflow | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` mismatch | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner covers a control in the first viewport | n/a | n/a | 456 pages (429 in round 3; the banner design is unchanged and its handling is a human decision. The change in the count was not investigated) |
| Banner without reserved padding | n/a | n/a | 0 |
| Tap targets under 44 px (pages / hits) | 0 / 0 | 0 / 0 | 0 / 0 |
| JA pages with unmarked English prose | 7 | 7 | 7 |

The round 4 renderer changes (Source coverage line, "Terms used in this article" box, long items split into a list, metadata-only text, home card label, Kiro page wording) cause no overflow and no small tap target at any width. The terms box is a closed `details` element by default. JA residue is still the one quoted UI label `Approve and save as scope` on `ja/updates/aidlc-release-v2.11.0/`.

Not checked, as before: focus order, screen reader output, print, zoom to 200 percent, touch gestures, a human reading of screenshots. No new screenshots. Safari, Firefox and real mobile devices are NOT_EXECUTED.

## Round 5 (after independent review round 5)

Rerun in headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`) with Playwright from `/projects/sandbox/_pw` (linked into `site/node_modules`), same script, 7 widths (360, 375, 390, 430, 768, 1024, 1440), EN and JA, 42 pages per language and width. Results: `ui/phase11-acceptance/candidate-review-build-r5.json`, `official-build-r5.json`, `official-data-banner-enabled-dummy-id-r5.json`.

| Check | Candidate | Official | Banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong | 0 | 0 | 0 |
| Horizontal overflow | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` mismatch | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner covers a control in the first viewport | n/a | n/a | 456 pages (same as round 4; the banner design is unchanged and its handling is a human decision) |
| Banner without reserved padding | n/a | n/a | 0 |
| Tap targets under 44 px (pages / hits) | 0 / 0 | 0 / 0 | 0 / 0 |
| JA pages with unmarked English prose | 7 | 7 | 7 |

The round 5 renderer changes (claim sentences shown as a list, "Details" links with section names, the later-section sentence on v0.1.5, related update titles, the terms box note) cause no overflow and no small tap target at any width. JA residue is still the one quoted UI label `Approve and save as scope` on `ja/updates/aidlc-release-v2.11.0/`.

Not checked, as before: focus order, screen reader output, print, zoom to 200 percent, touch gestures, a human reading of screenshots. No new screenshots. Safari, Firefox and real mobile devices are NOT_EXECUTED.

## Round 6 (after independent review round 6)

Rerun in headless Chrome 151.0.7922.10 (`/usr/local/bin/chrome`) with Playwright from `/projects/sandbox/_pw` (linked into `site/node_modules`), same script, 7 widths (360, 375, 390, 430, 768, 1024, 1440), EN and JA, 42 pages per language and width. Chrome needs a writable `HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` (without them the crashpad handler fails and Chrome does not start). Results: `ui/phase11-acceptance/candidate-review-build-r6.json`, `official-build-r6.json`, `official-data-banner-enabled-dummy-id-r6.json`.

| Check | Candidate | Official | Banner on |
|---|---|---|---|
| Page loads | 581 | 581 | 581 |
| HTTP status wrong | 0 | 0 | 0 |
| Horizontal overflow | 0 | 0 | 0 |
| Console errors and page errors | 0 | 0 | 0 |
| `<html lang>` mismatch | 0 | 0 | 0 |
| Consent banner present | 0 pages | 0 pages | 581 pages |
| Banner covers a control in the first viewport | n/a | n/a | 453 pages (456 in rounds 4 and 5; the banner design is unchanged and its handling is a human decision) |
| Banner without reserved padding | n/a | n/a | 0 |
| Tap targets under 44 px (pages / hits) | 0 / 0 | 0 / 0 | 0 / 0 |
| JA pages with unmarked English prose | 7 | 7 | 7 |

A first run of the candidate build, made before the glossary layout was corrected, reported 104 pages and 656 hits for the "Official source" / 公式の出典 link (12 px wide, 312 px high). The cause was the new "called ... in this site's articles" note placed in the term cell of the two-column list: the grid sized the term column to the note and squeezed the definition column. The note now sits under the definition, and the rerun above is the state of the committed code. This is the only layout defect that the round 6 renderer changes produced.

The round 6 renderer changes (key points chosen on the English text and ranked by action, glossary headings with official names and `[...]` marks, the draft-aware source line, the AWS tag legend on the article, About wording) cause no overflow and no small tap target at any width. JA residue is still the one quoted UI label `Approve and save as scope` on `ja/updates/aidlc-release-v2.11.0/`.

Not checked, as before: focus order, screen reader output, print, zoom to 200 percent, touch gestures, a human reading of screenshots. No new screenshots. Safari, Firefox and real mobile devices are NOT_EXECUTED.

## Round 7 v2 (search state on history navigation)

Script `site/tests/browser/search-history.playwright.mjs`, Chrome 151.0.7922.10 headless, official flags with the dummy ID `G-TEST000000`, consent granted, all external traffic intercepted, Google hosts stubbed, synthetic terms only. Result: 16 passed, 0 failed (`analytics/search-history.log`, `.json`). Negative control on the previous code: 13 passed, 3 failed (`analytics/search-history-negative-control.log`).

- Incoming `?q=` fills the box and is removed from the address; typing writes no `q`; a sort change pushes an entry; Back restores the box and the filtered list (34 updates unfiltered, 0 with the synthetic term); Forward keeps the box; the address never has `q`.
- No captured URL, `dl`, `dr` or Referer contains a synthetic term (2 external requests, a narrow sample).
- Order: strip at 32.2 ms, tag script request at 33.3 ms in this run (1.1 ms margin, one run). Measurement only.
- Not checked: real Google tag, Safari, Firefox, reload and bfcache behavior.
