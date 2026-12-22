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

The real-tag column is NOT_EXECUTED for every row. The real Google tag was NOT run and WebKit was NOT run. In `logs/ga4-real-attempt.log` and `logs/ga4-real.json` no line reads PASS: the lines that used to read `PASS [chromium/real]` (before consent, after Reject, bar behavior, no-ID and preview builds) are now `NOT_EXECUTED [chromium/real] ... NO_TAG_LOADED`, because they exercise code paths where no Google tag is loaded and say nothing about the real tag. The unprefixed lines (stub tag) are `NOT_EXECUTED [stub/NO_TAG_LOADED]`. The harness now prints these labels itself: under `ADP_TAG=real` it prints PASS only after a real gtag.js response with status 200 was received in the same run, and otherwise (see the follow-up section below for the current rules) reports 0 real-tag checks passed. The two logs were relabelled to the new format by a text transform of the earlier output, not regenerated, because a regeneration would contact googletagmanager.com again. The withdraw-immediately-after-accepting check is NOT_EXECUTED in real mode because the loader failed (a zero count would be vacuous).
Lines without an `[engine/tag]` prefix at the top of each log always use the stub tag, whatever `ADP_TAG` is; the log header says so.

`page_location` is never passed to the tag as an empty string: if sanitizing yields nothing, the client sends the bare origin (`<origin>/`). `page_referrer` can still be `""` when the referrer is empty or rejected; whether the real tag then falls back to `document.referrer` is unobserved (NOT_EXECUTED). The owner-side GA4 redaction of `q` and `utm_*` (docs/ops/analytics.md) remains the backstop.

Raw logs (regenerated after the last code change; `docs/design/phase-2.1/logs/` is gitignored, so they are force-added to git): `logs/ga4-stub.log`, `logs/ga4-stub.json`, `logs/ga4-real-attempt.log`, `logs/ga4-real.json`, `logs/ga4-search-history.json`.

## Consent UI

Existing non-modal bar reused (no dialog, nothing inert, `position: fixed`). Accept and Reject share class, size, font and colors. After a choice the bar closes; settings stay on the Privacy page (`data-adp-consent-settings`), which the footer links to. No new footer control was added. Screenshots (Chromium): `screenshots/consent-bar-{en,ja}-{desktop,mobile}-chromium.png`.

## Vitest

`npx vitest run` passes with analytics suspended. `ADP_ANALYTICS_TEST_UNSUSPEND=1 npx vitest run tests/analytics.test.ts tests/approved-contract.test.ts` also passes and runs the enabled-state tests that are skipped by default.

## Production-build check of the test-only override (finalization)

Question: can the test-only unsuspend override (`ADP_ANALYTICS_TEST_UNSUSPEND`, `ADP_ANALYTICS_TEST_BUILD`, `ADP_OUT_DIR`) turn analytics on in a real build? Method: `logs/prod-build-override-check.sh` runs actual `npm run build` in `site/` with the env of `.github/workflows/deploy-pages.yml` (`ADP_BASE=/agentic-dev-pulse/`, `ADP_SITE_URL=https://nobu-13.github.io`, `ADP_REQUIRE_PUBLISHED=1`, `ADP_SITE_DATA=../data/site-data`, `PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX`) and then greps the output directory. Output: `logs/prod-build-override-check.log`.

| Case | adp-analytics.js | html with data-ga-id | googletagmanager | G-XXXXXXXXXX |
| --- | --- | --- | --- | --- |
| deploy-like env only | 0 | 0 | 0 | 0 |
| + UNSUSPEND only | 0 | 0 | 0 | 0 |
| + BUILD only | 0 | 0 | 0 | 0 |
| + OUT_DIR only | 0 | 0 | 0 | 0 |
| + UNSUSPEND + BUILD | 0 | 0 | 0 | 0 |
| + UNSUSPEND + OUT_DIR | 0 | 0 | 0 | 0 |
| + BUILD + OUT_DIR | 0 | 0 | 0 | 0 |
| positive control: all three (temp dir) | 1 | 633 | 1 | 633 |

Every build succeeded (633 pages). No single variable and no pair enables analytics; only all three together do, which is the documented test build and no workflow sets it. The positive control shows the greps would detect analytics output. No code change was needed. Limit: this ran against the repository's current `data/site-data`; it shows the override is off, not that a future published index would enable analytics (the suspension, `suspended: true`, is what keeps it off, and it was not changed).

## Privacy Notice wording review (finalization)

EN and JA strings in `site/src/lib/i18n.ts` were reviewed sentence by sentence. Statements about the current suspended and off states, hosting, cookies defaults sourced from Google, and the Phase 1.1 finding were kept (observed or documented). Statements that describe what the real Google tag sends were softened because the real tag and WebKit were not run: "carry these items and no others" became "are designed to carry"; "do not reach Google" became "should not reach Google"; "Google does not receive [a Referer]" became "should not receive"; "turned off" / "turns off" for Google signals and the automatic page view became "asks the Google tag to turn off"; and a sentence was added saying these behaviours were tested only with a local stand-in tag in Chrome, and that the real Google tag and Safari (WebKit) were not tested. EN and JA match. The enabled-state tests in `tests/analytics.test.ts` assert the new strings (they run with `ADP_ANALYTICS_TEST_UNSUSPEND=1`).

## First Mac run (HEAD aeb4e495) and follow-up

Owner run on a Mac, `ADP_TAG=real`, Chromium and WebKit: exit code 1, 26 passed, 1 failed. The real `gtag.js` loaded (status 200) in both engines. One page_view per destination, no query, search term or referrer query in any collect request, no Referer beyond the origin, no-ID and preview builds off: PASS. The single failure was `FAIL [webkit/real] 0 collect requests after withdrawal :: before=5 after=6 beacons=0`. Chromium listed 7 scenarios as NOT_EXECUTED (NO_TAG_LOADED) although 0 Google requests was their expected result.

Cause of the NOT_EXECUTED lines: the PASS to NOT_EXECUTED downgrade depended on a run-global flag that is set when the first real loader response arrives, which happens in a later scenario than those seven checks. Fixed: scenarios whose expected outcome is "no tag loads" are now ordinary PASS or FAIL. Scenarios that need the real tag are NOT_EXECUTED only when that scenario's own session did not receive a loader response with status 200. The closing report prints separate counts (real-tag PASS, no-tag-expected PASS, stub-only, NOT_EXECUTED, FAIL). Exit code: 1 on FAIL, 2 when nothing failed but something was NOT_EXECUTED or no real-tag check passed, else 0.

Cause of the WebKit FAIL: not proven. The old check compared two counters (`before` taken after waiting 3 s on the Privacy page, `after` at the end). The counters were filled by the route handler, which records a request only after `await req.allHeaders()`, so the count does not tell when the browser initiated a request. `before=5` is odd while every page_view goes to two destinations (`www.google-analytics.com` and `www.google.com`), which fits one page_view whose second destination request was still outstanding. In that case the 6th request would be a legitimate part of a page_view initiated before the withdrawal. The client code (`site/src/scripts/analytics-client.ts`) sets `ga-disable-<ID>`, turns its `gtag` into a no-op and removes queued events synchronously in the click handler, and a navigation after withdrawal loads no tag, so no defect was found by reading. This was not confirmed because the sandbox has no browser and cannot reach googletagmanager.com. The harness now logs every collect and beacon at initiation (context `request` event) with a sequence number, the running action, the frame path and host, and the assertion is "no collect or beacon request initiated after the withdrawal click completed". Re-run on the Mac to get the attribution (runbook step 4 and 6). If a request is listed after the withdrawal, it is a client defect and the log names the action and page.
