# WP7 final regression and acceptance

Branch feat/phase1-autonomous-mvp. Code commit for this work package: see `git log` entry "feat: delivery_files delivers only hash-verified recorded artifacts". Nothing was pushed, deployed or published.

## Python

- VERIFIED: `python3 -m pytest -q` = 1715 passed, 1 skipped, 789 subtests passed (previous 1709 passed, 1 skipped; +6 delivery tests).
- VERIFIED: subset run (generator, manifest, dual, quality, publish, metadata_only, tag_only, immutab, evidence) = 540 passed, 1 skipped. These cover Generator compatibility, Input Manifest, Dual-Agent, Quality Gate, Publication Gate, Metadata-only, Tag-only and Evidence immutability. The immutability tests ran with a clean git status under docs/evidence.
- VERIFIED: `scripts/final_publication_verify.py --check` (offline result unchanged, complete), `scripts/integrated_wp7_verify.py --check` (problems: none), `scripts/integrated_review_package.py --check` (stale files: none).
- VERIFIED: `git diff --check` clean.

## Delivery control (delivery_files)

- Change: `src/adp/run_state.py delivery_files()` now requires the recorded artifact set in state.json to equal ARTIFACTS, refuses a symlink or non-regular file, and compares the sha256 of the bytes it reads (the bytes that go into the PR) with the hash recorded in state.json, so a file changed after verification is refused (`STATE_INCONSISTENT`). `src/adp/delivery_run.py` is unchanged and only receives that file map.
- VERIFIED by tests in `tests/adp/test_adp_run_state.py`: a `.tmp-` file is not delivered and its content is absent; an unlisted file refuses (`STATE_MISSING_OR_CORRUPT`, `UNLISTED_FILE`); a hash mismatch refuses; a change after verification refuses; a symlinked artifact refuses; a state that is not INGESTED refuses (existing test `test_delivery_files_need_a_complete_state`); the dry-run PR file map in `run_delivery` carries no `.tmp-` path. All paths pass `delivery._check_files`.
- NOT_EXECUTED: real GitHub delivery (SimulatedRemote and dry run only).

## Site

- VERIFIED: `npm run build` ok (19 pages with default data), `npx astro check` 0 errors 0 warnings 0 hints, `npm test` 25 files, 368 tests passed (365 before, +3 analytics client tests).

## Analytics (11 checks)

Browser run: NOT_EXECUTED. Playwright 1.x installed in a temp dir, but `npx playwright install chromium` failed with "Download failure" (Chrome for Testing could not be downloaded in this sandbox); no system Chrome or Chromium exists. No `analytics.playwright.mjs` was added because it could not be run. No request to Google was possible or made. Coverage is Vitest only (`site/tests/analytics.test.ts`, 42 tests): built HTML of 5 environments plus client script behaviour with a faked DOM and localStorage. REAL network behaviour of gtag.js (what it sends, cookies it sets) is NOT_EXECUTED and stays INFERENCE.

| # | Check | Result | Evidence in analytics.test.ts |
|---|-------|--------|------|
| 1 | ID unset: no traffic | VERIFIED (build level) | "has nothing without an ID", "official build when no ID is set": no bundle, bar or Google reference in HTML |
| 2 | Preview: no traffic | VERIFIED (build level) | "has nothing in the synthetic preview deployment even with an ID" |
| 3 | Local: no traffic | VERIFIED (build level) | "off in dev, preview and non-publication builds", "non-publication data (local, CI, synthetic, candidates)". Also the 34-candidate local build below has 0 pages with analytics references and no adp-analytics.js |
| 4 | No Google tag before consent | VERIFIED (static HTML and client) | "static HTML has no Google URL...", "before any choice: shows the bar and sends or loads nothing" (no script appended, no dataLayer, no gtag) |
| 5 | Refusal: no traffic | VERIFIED (client level) | "reject stores a denied state, loads nothing and clears _ga cookies" |
| 6 | Measurement only after consent | VERIFIED (client level) | "accept ... loads gtag async once and sends one sanitized page_view", "a stored acceptance loads on the next page" |
| 7 | Withdrawal stops new measurement | VERIFIED (client level) | "withdrawal after accept stops new measurement and clears cookies" (ga-disable set, consent update denied, no further events, cookie deletion) |
| 8 | Per-language and per-article params | VERIFIED | "page_view carries language, type, package, update_id", "EN and JA of the same article aggregate under one update_id", "article pages carry the persistent update_id and package" |
| 9 | Search strings not sent | VERIFIED (code and unit) | new "never sends the query string, the hash or text typed in a search box": page URL `?q=alice#h` never appears in events, page_location is the clean path; the client has no input listener. INFERENCE: Enhanced Measurement site search of the Google tag could still read the URL itself, mitigation is GA admin setting, documented in docs/ops/analytics.md |
| 10 | No double page_view | VERIFIED (client level) | "re-accepting after withdrawal does not load a second tag or double count page_view", new "a stored acceptance sends exactly one page_view per load" |
| 11 | Site usable when Analytics fails | VERIFIED (unit only) | new "a failed or blocked gtag.js load, or a throwing DOM insert, does not break the page" (onerror swallowed, insert exception swallowed, bar and later choices keep working), "survives blocked storage"; the script is wrapped in a top-level try/catch. Full page usability with an aborted request is NOT_EXECUTED (needs a browser) |

## Viewport regression (360, 375, 390, 768, 1440 px)

NOT_EXECUTED for all five widths and all pages (overview, updates, article EN/JA, Tag-only, Metadata-only, search/filter/language switch, privacy, consent bar). Reason: no browser available (see above). The existing `site/tests/browser/viewports.playwright.mjs` and `pages_like_server.py` were not modified. Static equivalents: the Vitest suite (CSS token tests, i18n, search and filter markup) passed; layout and overflow are NOT_MEASURED. A human or CI with a browser should run the script (docs/ops/ui-browser-check.md).

## Local acceptance of the 34 candidates (separate from the publication path)

- Method: records from `docs/evidence/phase-1/integrated-content-improvement/candidates/*/record.json` (27 analyzed v2 records, 7 Metadata-only records) exported with `adp.sitedata.export_site_data(..., states=("REVIEW_REQUIRED",), preview=True)` and `adp.metadata_only.site_item/site_detail` into a temporary directory outside the repository, built with `ADP_OUT_DIR` and `ADP_SITE_DATA` pointing at it. No `data/site-data`, no `HUMAN_APPROVED`, ADP_REQUIRE_PUBLISHED unset, deleted afterwards. The repository tree was unchanged by this step (git status checked).
- VERIFIED: 34 items (analysis_state ANALYZED 27: 17 formal releases and 10 TAG_ONLY; NOT_ANALYZED METADATA_ONLY 7). Build: 83 pages. EN and JA detail pages exist for all 34 (35 directories each including the index).
- VERIFIED: every page shows the preview banner (not published, pending human review); JA pages show the Japanese text; Metadata-only JA page shows "未分析 / メタデータのみ"; the 20 Tag-only pages (10 EN, 10 JA) link a `github.com/.../commit/<40 hex>` reader source and contain no `releases/tag/` URL.
- VERIFIED: 0 of the built HTML pages reference googletagmanager, google-analytics, gtag or the consent bar, and there is no adp-analytics.js.
- VERIFIED: `publish_check.check_published` on that directory rejects it (NO_PUBLISHED_INDEX, the index says published false). Publication Gate also refuses all 34 in the committed WP2 evidence (`NO_HUMAN_REVIEW`).
- NOT_EXECUTED: visual inspection in a browser, JA/EN toggle by click, search and filter by interaction (no browser). Text-level checks above are on the built HTML only.

## Not done by design

No push, deploy, real Google Analytics, external LLM, AWS, HUMAN_APPROVED, Publication Gate change or past-evidence change.
