# GA4 verification (Phase 2.1, WP13)

Date: 2026-12-20 (sandbox). Synthetic data only. Every Google collect request is aborted by the harness and never leaves the machine.
Harness: `site/tests/browser/analytics-privacy.playwright.mjs` (builds: see its header). Builds used the test-only override (`ADP_ANALYTICS_TEST_UNSUSPEND=1` and `ADP_ANALYTICS_TEST_BUILD=1` with `ADP_OUT_DIR`; `ADP_OUT_DIR` alone, which the preview workflow sets, does not lift the suspension); `analytics-suspension.json` still says `suspended: true`.

## What could and could not run

| Item | Status | Reason |
| --- | --- | --- |
| Real Google tag (`gtag.js`) | NOT_EXECUTED | `https://www.googletagmanager.com/gtag/js` returns `403 Forbidden` from the sandbox proxy (squid), see `logs/gtm-reachability.txt` and `logs/ga4-real-attempt.log`. |
| WebKit (all checks) | NOT_EXECUTED | `playwright install webkit` failed to download (proxy); no WebKit binary exists. See `logs/ga4-stub.log`. |
| Chromium with a local stub tag | executed | Chrome for Testing 151 from `/usr/local/bin/chrome`. The stub replays the dataLayer commands as `/g/collect` requests. It is NOT Google's tag. |

Consequence: the defect found in Phase 1.1 (the real tag adding its own page_view with query and utm) is not shown fixed. The code now queues `set` and `config` (send_page_view false, sanitized location and referrer) before the script exists and sends one manual page_view, but only a run with the real tag can confirm that. The suspension must stay.

## Results (Chromium, stub tag)

| Check | Chromium (stub) | WebKit (stub) | Real Google tag (Chromium / WebKit) |
| --- | --- | --- | --- |
| 0 Google requests before consent (query, utm, fragment, external referrer with query) | PASS | NOT_EXECUTED | NOT_EXECUTED with the real tag. The Chromium result in the stub column holds without any tag (nothing is loaded before consent), but the real tag was never loaded. |
| 0 Google requests after Reject, reload, navigation | PASS | NOT_EXECUTED | NOT_EXECUTED (no tag is loaded after Reject, so the stub result does not need one; real tag not observed) |
| One page_view per destination, no duplicate | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| No query, utm, fragment, referrer query in `dl`/`dr` | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| No Referer beyond origin on Google requests | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 collect requests after withdrawal (Privacy page settings, pages, tracked link) | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 collect requests when withdrawn right after accepting | PASS (stub only) | NOT_EXECUTED | NOT_EXECUTED |
| 0 requests, build without ID / preview-deploy build with ID (stored consent granted) | PASS | NOT_EXECUTED | n/a (no tag involved; stub-column result applies) |
| Search unaffected (term applied, results render, term not in address or collects) | PASS | NOT_EXECUTED | NOT_EXECUTED |
| Consent bar: equal Accept/Reject, non-modal, links usable | PASS | NOT_EXECUTED | n/a (no tag involved) |
| `search-history.playwright.mjs` (existing, 16 checks) | PASS | NOT_EXECUTED | n/a |

"Dev" mode (`astro dev`) is covered by the unit-tested `decideAnalytics` (`dev` input) and by the no-ID and preview builds above; `astro dev` itself was not launched in a browser (NOT_EXECUTED).

The real-tag column is NOT_EXECUTED for every row. The `[chromium/real]` lines in `logs/ga4-real-attempt.log` that read PASS (before consent, after Reject, bar behavior, no-ID and preview builds) exercise code paths where no Google tag is loaded; they say nothing about the real tag. The withdraw-immediately-after-accepting check is NOT_EXECUTED in real mode because the loader failed (a zero count would be vacuous).
Lines without an `[engine/tag]` prefix at the top of each log always use the stub tag, whatever `ADP_TAG` is; the log header says so.

`page_location` is never passed to the tag as an empty string: if sanitizing yields nothing, the client sends the bare origin (`<origin>/`). `page_referrer` can still be `""` when the referrer is empty or rejected; whether the real tag then falls back to `document.referrer` is unobserved (NOT_EXECUTED). The owner-side GA4 redaction of `q` and `utm_*` (docs/ops/analytics.md) remains the backstop.

Raw logs (regenerated after the last code change; `docs/design/phase-2.1/logs/` is gitignored, so they are force-added to git): `logs/ga4-stub.log`, `logs/ga4-stub.json`, `logs/ga4-real-attempt.log`, `logs/ga4-real.json`, `logs/ga4-search-history.json`.

## Consent UI

Existing non-modal bar reused (no dialog, nothing inert, `position: fixed`). Accept and Reject share class, size, font and colors. After a choice the bar closes; settings stay on the Privacy page (`data-adp-consent-settings`), which the footer links to. No new footer control was added. Screenshots (Chromium): `screenshots/consent-bar-{en,ja}-{desktop,mobile}-chromium.png`.

## Vitest

`npx vitest run` passes with analytics suspended. `ADP_ANALYTICS_TEST_UNSUSPEND=1 npx vitest run tests/analytics.test.ts tests/approved-contract.test.ts` also passes and runs the enabled-state tests that are skipped by default.
