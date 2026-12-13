# GA4 page count verification plan (Kiro Crew handoff draft)

Status: DRAFT, NOT_EXECUTED. Covers WP9 L-002 (page_view duplication), L-003 (enhanced measurement) and L-005 (events queued before consent withdrawal). Nothing here was observed against a real Google Analytics property. The repository holds no real measurement ID.

## Constraints

- Keep the consent method as it is (own-origin script, nothing loaded before acceptance, localStorage choice, no cookie set by the project).
- Do not change GA admin settings from this repository. Any admin change is a decision for the property owner after the results below.
- Accuracy of page counts has priority over event richness.

## What the code does today (read from `site/src/scripts/analytics-client.ts`, covered by `site/tests/analytics.test.ts`)

| Topic | Behavior in code | Evidence |
|---|---|---|
| Automatic page_view | `config` is called with `send_page_view: false`, so the tag sends no automatic page_view | test "accept stores the choice ..." |
| Manual page_view | Exactly one per page load, guarded by `pageViewSent`, also after withdraw and re-accept on the same page | test "re-accepting after withdrawal ..." |
| Before consent | No `dataLayer`, no `gtag`, no script element | test "before any choice ..." |
| Withdrawal | `ga-disable-<ID>=true`, `consent update` denied, `_ga*` cookies deleted | test "withdrawal after accept ..." |
| Queue | Commands are pushed to `dataLayer` only after acceptance. If the visitor withdraws before gtag.js finished loading, `ga-disable-<ID>` is already true when the queue is processed, so queued events are dropped | reasoning, to be verified with the real tag (V4) |

## Open risks to verify with the real tag

1. Enhanced measurement "Page changes based on browser history events" may send an additional page_view when the URL fragment changes (table of contents links, `#glossary`), which would double count a page. The manual page_view already sets `send_page_view: false`, but this admin option is independent of that flag.
2. Other enhanced measurement events (scroll, outbound click, site search, file download) overlap with the custom link events (`adp_*`). They do not change page counts but can inflate event totals.
3. A visitor who accepts and withdraws within the load time of gtag.js: expected result is zero events sent. A visitor who then re-accepts before the load finishes: expected result is exactly one page_view. The code cannot prove either without the real tag.
4. A page_view that was dropped because of a quick withdraw is not re-sent after re-accept on the same page (the guard stays set). This under-counts in that rare case and is the safer direction.

## Verification steps (needs a real test property and an owner-approved measurement ID; use a separate test stream, never the production stream)

- V1. Load an article, accept. In GA4 DebugView and in the browser network log, expect exactly one `page_view` request (`en=page_view`) with `page_location` as origin plus path.
- V2. Click a table of contents link to `#technical` and `#glossary`, then use browser back and forward. Expect no additional `page_view`. If one appears, record the `en` and `dl` values and report it as a property-owner decision (turn off "Page changes based on browser history events"). Do not change it from this repository.
- V3. Navigate between 3 pages by normal links. Expect one `page_view` per page, 3 in total.
- V4. Accept and withdraw immediately (throttle the network to Slow 3G first). Expect no collect request after the withdraw. Then re-accept before the script loads and expect one `page_view`.
- V5. Reject on first visit. Expect no request to `googletagmanager.com` or `google-analytics.com`.
- V6. Compare the enhanced measurement settings of the test stream against the list in risk 2 and record which are on. Record only, do not edit.
- V7. After 24 to 48 hours, compare the count of `page_view` in the reports with the number of page loads made in V1 to V4 (known from the manual test log).

## Output expected from Crew

A table of V1 to V7 with PASS, FAIL or NOT_RUN, the raw network log excerpt for any FAIL, and a recommendation list for the property owner. Items that need an admin change stay as recommendations.
