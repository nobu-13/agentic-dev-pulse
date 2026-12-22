# GA4 verification (Phase 2.1, WP13)

Date: 2026-12-20 (sandbox). Synthetic data only. Every Google collect request is aborted by the harness and never leaves the machine.
Harness: `site/tests/browser/analytics-privacy.playwright.mjs` (builds: see its header). Builds used the test-only override `ADP_ANALYTICS_TEST_UNSUSPEND=1`; `analytics-suspension.json` still says `suspended: true`.

## What could and could not run

| Item | Status | Reason |
| --- | --- | --- |
| Real Google tag (`gtag.js`) | NOT_EXECUTED | `https://www.googletagmanager.com/gtag/js` returns `403 Forbidden` from the sandbox proxy (squid), see `logs/gtm-reachability.txt` and `logs/ga4-real-attempt.log`. |
| WebKit (all checks) | NOT_EXECUTED | `playwright install webkit` failed to download (proxy); no WebKit binary exists. See `logs/ga4-stub.log`. |
| Chromium with a local stub tag | executed | Chrome for Testing 151 from `/usr/local/bin/chrome`. The stub replays the dataLayer commands as `/g/collect` requests. It is NOT Google's tag. |

Consequence: the defect found in Phase 1.1 (the real tag adding its own page_view with query and utm) is not shown fixed. The code now queues `set` and `config` (send_page_view false, sanitized location and referrer) before the script exists and sends one manual page_view, but only a run with the real tag can confirm that. The suspension must stay.

## Results (Chromium, stub tag)

| Check | Chromium (stub) | WebKit (stub) | Chromium/WebKit (real tag) |
| --- | --- | --- | --- |
| 0 Google requests before consent (query, utm, fragment, external referrer with query) | PASS | NOT_EXECUTED | PASS in Chromium (0 requests before consent needs no tag); WebKit NOT_EXECUTED |
| 0 Google requests after Reject, reload, navigation | PASS | NOT_EXECUTED | PASS in Chromium; WebKit NOT_EXECUTED |
| One page_view per destination, no duplicate | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| No query, utm, fragment, referrer query in `dl`/`dr` | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| No Referer beyond origin on Google requests | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 collect requests after withdrawal (Privacy page settings, pages, tracked link) | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 collect requests when withdrawn right after accepting | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 requests, build without ID / preview-deploy build with ID (stored consent granted) | PASS | NOT_EXECUTED | PASS in Chromium |
| Search unaffected (term applied, results render, term not in address or collects) | PASS | NOT_EXECUTED | NOT_EXECUTED |
| Consent bar: equal Accept/Reject, non-modal, links usable | PASS | NOT_EXECUTED | PASS in Chromium |
| `search-history.playwright.mjs` (existing, 16 checks) | PASS | NOT_EXECUTED | n/a |

"Dev" mode (`astro dev`) is covered by the unit-tested `decideAnalytics` (`dev` input) and by the no-ID and preview builds above; `astro dev` itself was not launched in a browser (NOT_EXECUTED).

Raw logs: `logs/ga4-stub.log`, `logs/ga4-stub.json`, `logs/ga4-real-attempt.log`, `logs/ga4-real.json`, `logs/ga4-search-history.json`.

## Consent UI

Existing non-modal bar reused (no dialog, nothing inert, `position: fixed`). Accept and Reject share class, size, font and colors. After a choice the bar closes; settings stay on the Privacy page (`data-adp-consent-settings`), which the footer links to. No new footer control was added. Screenshots (Chromium): `screenshots/consent-bar-{en,ja}-{desktop,mobile}-chromium.png`.

## Vitest

`npx vitest run` passes with analytics suspended. `ADP_ANALYTICS_TEST_UNSUSPEND=1 npx vitest run tests/analytics.test.ts tests/approved-contract.test.ts` also passes and runs the enabled-state tests that are skipped by default.
