# UI browser check (reproduction steps)

Status: NOT_EXECUTED in this environment. One bounded attempt, `npx playwright install chromium` (about 100 s limit), failed with `Failed to download Chrome for Testing ... Download failure`. The browser CDN is not reachable from the sandbox. No further environment work was done. The existing test file is `site/tests/browser/viewports.playwright.mjs` (widths 360, 375, 768, 1440; pages home, detail, ja home, ja detail; FACT/INFERENCE/UNKNOWN labels on the detail page). Vitest, `astro build` and `astro check` do run here and are recorded in the task report.

## Run on a local machine

1. `cd site && npm ci`
2. `npm i --no-save @playwright/test && npx playwright install chromium` (no change to `package.json`).
3. Build against local preview data: `ASTRO_TELEMETRY_DISABLED=1 npm run build` (default input is the evidence preview data; the detail path `updates/aidlc-release-v2.11.5/` must exist in it, otherwise change `PAGES` in the test).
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
