# WP6 browser acceptance

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Status: VERIFIED in a real headless browser (Chromium / Chrome for Testing 151.0.7922.10, headless shell, found preinstalled in the sandbox at `/inner_container/opt/playwright/`; `npx playwright install` itself still fails with a download error). Not a pseudo-DOM run. NOT_EXECUTED: real devices, Safari, Firefox, a headed browser, the live GitHub Pages site.

## Setup

- Site: `site/dist-test/prod-fake-id` (official build of the registered data, fake ID `G-FAKETEST01`), served under `/agentic-dev-pulse/` by `site/tests/browser/pages_like_server.py` on localhost.
- Network: every request not to localhost was aborted by `context.route`. The only external request attempted in the whole run was `https://www.googletagmanager.com/gtag/js?id=G-FAKETEST01`, after Accept, and it was aborted. Nothing reached Google.
- Script: `site/tests/browser/approved-acceptance.playwright.mjs` (new). Results: `browser-acceptance-results.json`.
- Existing script: `site/tests/browser/viewports.playwright.mjs` (unchanged) on a root-based build of the same data. Log: `browser-viewports-existing.txt`.

## New acceptance script: 605 checks, 605 PASS

Widths 360, 375, 390, 768, 1440 in EN and JA, on 8 pages: Dashboard, Latest Updates, AI-DLC Release Timeline (`packages/aidlc/`), formal release article (v2.12.0), Tag-only article (v2.1.4), Metadata-only (v0.1.0), long technical terms (v2.11.4), Privacy Notice. Per page and width (80 each): no horizontal overflow, no visible element outside the viewport, no overlapping text, no preview banner, correct `html lang`, no console errors, no Google request before consent.

Also passed: menu open and Escape close at 360 and 768; sidebar at 1440; language switch EN to JA and back keeps the page for 6 page types; Tag-only links the fixed commit, has no `releases/tag/` link and says no GitHub Release exists; Metadata-only says 分析なし; evidence links on github.com; "Human-approved" status; search narrows the list and shows the no-match notice; analysis filter narrows; pager moves to another page (1440 and 375); consent bar visible with two choices before any choice; Reject stores denied, sends nothing, and the bar stays hidden on reload; Accept requests gtag.js with the fake ID only; no request carries the search query `?q=`; no request names any other measurement ID; no uncaught error and search still works when gtag.js is blocked; withdrawal on the Privacy page stores denied and sets `ga-disable-G-FAKETEST01`.

How the layout checks work (limits, INFERENCE): overflow uses `scrollWidth`; "outside the viewport" and "overlap" use each element's box clipped by clipping ancestors, skip the visually hidden skip link, content of closed `<details>`, hidden and fixed elements (the consent bar), and compare per-line text boxes. A real overlap inside one text node, or one hidden by `z-index`, is not detected. Screenshots of every page and width were taken in the sandbox (`site/dist-test/shots/`, not committed); two were inspected visually (JA v2.11.4 at 360, EN Latest Updates at 1440): no clipping or overlap seen.

## Existing script `viewports.playwright.mjs`: 272 PASS, 2 FAIL

FAIL (non-blocking, design budget): "Featured card height final en @1440x900" and "@1440x1080": 303.5 px, budget 300 px (`FEATURED_MAX`, measured on earlier preview data). The Featured card now shows v2.12.0 with a longer EN title. JA (262.9 px) and 375 px pass. No overflow. The threshold was not changed.

## Commands for a human on a Mac (real devices and Safari are still NOT_EXECUTED)

```
cd agentic-dev-pulse
python3 scripts/approved_content_build_verify.py          # builds site/dist-test/prod-fake-id (fake ID)
cd site && npm i --no-save playwright && npx playwright install chromium
mkdir -p dist-test/pages-root && cp -r dist-test/prod-fake-id dist-test/pages-root/agentic-dev-pulse
python3 tests/browser/pages_like_server.py dist-test/pages-root 4410 &
ADP_BASE_URL=http://localhost:4410/agentic-dev-pulse/ ADP_SHOT_DIR=dist-test/shots node tests/browser/approved-acceptance.playwright.mjs
```

Then open `http://localhost:4410/agentic-dev-pulse/` in Safari and on an iPhone (same network, Mac IP instead of localhost) and check the pages above by eye. Real GA4 receipt is checked only after the deployment (Runbook step 13).
