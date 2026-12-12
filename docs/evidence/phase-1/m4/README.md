# M4 mobile layout check

Status: NOT_EXECUTED (browser rendering). No screenshots are included.

What was tried:

- `npx playwright install chromium` failed with a download failure (no access to the browser CDN from the sandbox).
- No system chromium was found.
- The Playwright power browser could not reach a server listening in the sandbox (`ERR_CONNECTION_REFUSED` for `http://127.0.0.1`) and blocks `file:` URLs.

What was executed instead: `site/tests/css.test.ts` checks the viewport meta tag, min-width-only layout media queries, no fixed pixel widths, dark mode variables and no external CSS loads. This does not prove there is no horizontal overflow at 375px.

To run it later: build the site, serve `site/dist` (or `npm run preview`), open each page at 375px width and check `document.documentElement.scrollWidth <= 375`.
