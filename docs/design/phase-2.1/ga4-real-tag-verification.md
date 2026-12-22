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

## Round 2: WebKit post-withdrawal page_view (HEAD 33367c68)

Mac result (owner run, real `gtag.js`, dummy ID, collect requests aborted): real-tag PASS 13, no-tag-expected PASS 18, NOT_EXECUTED 0, FAIL 1, exit code 1. The full Mac log is not on disk; the numbers above and the lines below come from the owner's report. The one FAIL: 5 collect requests initiated before the withdrawal click and 1 after it (seq #6, action `after-withdraw-navigate-updates`, `collect:page_view@www.google-analytics.com`, frame page `/agentic-dev-pulse/privacy/`, that is the old page, sent as it was left). The same engine failed in aeb4e495 with before=5 after=6. Chromium passes. Withdrawing immediately after accepting passes in both engines.

Root cause: UNCONFIRMED (hypothesis only). The old `withdraw()` set `ga-disable-<ID>`, then pushed `gtag('consent','update',{analytics_storage:'denied'})`, then turned the site `gtag` into a no-op and purged queued events. Google documentation read on 2026-12-22 (sandbox date):

- Consent guide, https://developers.google.com/tag-platform/security/guides/consent: "The Google tag takes actions, such as writing cookies or sending events, in response to the [consent update] command" and "gtag commands are queued after all other pending messages".
- Consent mode concept, https://developers.google.com/tag-platform/security/concepts/consent-mode: with `analytics_storage` denied the tag sends cookieless measurements/pings to `www.google-analytics.com`; no data at all is sent only in basic mode when the tag is not fired.
- Privacy guide, https://developers.google.com/tag-platform/security/guides/privacy: `window['ga-disable-<ID>']=true` makes the tag check the flag before setting a cookie or sending data.

Hypothesis: the denied update makes the still loaded tag switch to cookieless-ping behaviour and send a hit when the page is left, which contradicts the basic-consent-mode design (nothing after withdrawal). WebKit timing at page leave could explain why Chromium does not show it. This was not observed directly (no browser in the sandbox).

Fix (UNVERIFIED until the owner's Mac re-run): `withdraw()` in `site/src/scripts/analytics-client.ts` no longer pushes the consent update. It keeps `ga-disable-<ID>=true`, the no-op `gtag`, the purge of queued events and cookie deletion. A unit test asserts that no consent update is queued on withdrawal. The unit test cannot show real-tag behaviour. Re-run steps: `mac-real-tag-verification.md`, "Re-run after Round 2 fix".

If the re-run still fails, alternatives (not implemented): (1) reload the page on withdrawal so no tag instance survives; (2) add a Privacy Notice sentence that one already queued hit may still be sent after withdrawal, only with the owner's explicit acceptance.

## Round 3 and 4: stub-tag failures and reload on withdrawal (HEAD 6b8f2fe2 and after)

### Round 3 log analysis

The Mac run (ADP_TAG=real, chromium and webkit) printed `FAIL loader request observed count=0` and `FAIL collect requests observed count=0`, and four stub-only checks as NOT_EXECUTED with empty results. Chromium real-tag checks all passed, so the product is not broken for visitors who accept through the bar.

Cause (confirmed by reading the code, harness input problem, not a product regression): Round 2's fix commit raised `CONSENT_VERSION` from 2 to 3 (`site/src/lib/analytics.ts`, `parseConsent` treats any other version as "not decided"). The stub scenario of `site/tests/browser/analytics-privacy.playwright.mjs` pre-seeded the stored consent with a hardcoded `{"v":2,"state":"granted"}` (init script near the `adp-analytics-consent` key). The client ignored it, showed the consent bar and loaded no tag, so there was no loader request, no collect request, and nothing for the stub-only checks to inspect. The same hardcoded value was in the `session()` helper of that file (stored states), `search-history.playwright.mjs` and `approved-acceptance.playwright.mjs`. Round 2 did not show it because the stub-tag checks of that run were taken before the constant changed in the build under test.

Fix: the fixtures now use `CONSENT_VERSION` read from `site/src/lib/analytics.ts` by the new `site/tests/browser/consent-version.mjs`. No check was loosened. This was not run in a browser in the sandbox (no browser, googletagmanager.com is 403). The stub checks should turn PASS on the Mac if this analysis is right.

### WebKit late hit (Round 2 and 3, same shape)

Attribution log: `#5 privacy-load collect:-` (no event name, page /updates/, initiated while loading the Privacy page) and `#6 after-withdraw-navigate-updates collect:page_view@www.google-analytics.com page=/agentic-dev-pulse/privacy/`. The page_view in #6 belongs to the Privacy page context and left when that page was unloaded for the post-withdrawal navigation. Hypothesis (unproven): the real tag in WebKit defers a hit until pagehide, so a hit queued before the withdrawal is flushed at unload, and `ga-disable-<ID>` does not cancel it. Chromium does not show it.

### Fix candidate: reload on withdrawal (UNVERIFIED)

`choose()` in `site/src/scripts/analytics-client.ts`: on a denied choice, if the tag was injected on this page load, the page is reloaded once with `location.reload()` after the denied state is stored and after `withdraw()` ran (`ga-disable-<ID>=true`, no-op gtag, queue purge and cookie deletion are kept). The reloaded page reads the stored `denied` and loads no tag. The reload is never started from init, never when the tag was not loaded (first-time Reject), and only once per page load. Same URL, language and path, no `history.replaceState`.

Honest limit: a reload also unloads the page, so a hit that the tag flushes at pagehide can still be sent during the reload. The Mac run decides.

Harness: the withdraw click now waits for the reload with `page.waitForEvent("load")` (no fixed timeout). The sequence number marking "withdrawal took effect" is taken when the click returns, so the reload's own requests (including a pagehide flush) are attributed to `withdraw-click` and count as "after withdrawal". The assertion `0 collect requests after withdrawal` is unchanged.

Unit tests (`site/tests/analytics.test.ts`): denied is stored before `location.reload` is called, reload is called exactly once, no reload on first-time reject, no reload from init with stored denied or granted, and stored denied loads no tag.

### Decision rule

If the WebKit `0 collect requests after withdrawal` check still FAILs on the Mac after this round, development stops. The owner decides whether to publish the Community site with GA4 suspended (`suspended: true` in `site/src/config/analytics-suspension.json` stays). Remaining constraint in that case: WebKit's real tag may send one already-queued hit at unload, which the site code cannot cancel. Documented alternative, only with the owner's explicit acceptance: a Privacy Notice sentence that one already-queued hit may still be sent after withdrawal.

## Round 5: acceptance change and search-term check

Status: NOT_EXECUTED in the sandbox (no browser, `googletagmanager.com` returns 403). No real-tag PASS is claimed here. The Mac run is the evidence.

### Predicate

The leak checks (`no query, utm, fragment or referrer query in any collect request` and `search term never reaches a collect request`) now fail only on a synthetic VALUE marker (`SECRET`, `synthetic-q`, `synthetic-utm`, `synthetic-ref`, `synthetic-fragment`, the Japanese marker raw and URL-encoded). The marker is searched in every collect parameter name and decoded value, the URL path and host, the Referer header and each line of the POST body. The bare substrings `q=` and `utm_`, a `q=(redacted)` value and a `?` or `#` alone are informational (printed as key-only notes) and never fail. Owner acceptance: query presence and `(redacted)` are allowed, marker values are not.

### Why a Chromium real-tag run could fail these checks

1. A real value in a collect parameter, for example Enhanced measurement `view_search_results` sending `ep.search_term`, or the tag reading `location` at load of a `/updates/?q=` landing before `UpdatesPage.astro` strips the query.
2. Before Round 5 the bare `q=` or `utm_` substring (or a `(redacted)` value, or a longer key such as `seq=`) matched the old list.
3. The search-term check is cumulative: it evaluates every collect since the accept step, so a hit from the accept step failed the search step.
4. `dr` or the Referer header carrying the synthetic referrer.

### Diagnostics

On FAIL the detail line starts with `REAL_VALUE_SENT:` (marker found) or `KEY_ONLY:` (none), then lists for each hit `collect[index]`, the harness action, host, event name, the parameter name (`dl`, `dr`, `ep.search_term`, `en`, `referer`, `body[i]:param`, `url-path`), the marker and a snippet of about 12 characters each side. Hits from the accept step are tagged `carried over from an earlier step`. Key-only notes are appended.

### ACCEPTED_RESIDUAL

The withdrawal check keeps the strict reading (0 collects initiated after withdrawal). The harness prints `ACCEPTED_RESIDUAL [webkit/real]` instead of FAIL only when all hold: engine webkit, real tag with the loader fetched, exactly one entry after withdrawal, that entry is a `collect` with `en=page_view`, and its action is `withdraw-click` or `after-withdraw-navigate-updates`. It is counted separately (`ACCEPTED_RESIDUAL=N` in the count lines), is not a PASS and does not change the exit code. Any other engine, two or more entries, another event, a later action or a beacon stays FAIL.

## Round 5 result and owner approval

Date: 2026-12-22. Source of these numbers: the owner's Mac run report. The log file itself is not in the repository.

Verified HEAD: `f76248d7` (Draft PR #33).

| Item | Result |
|---|---|
| real-tag checks | PASS 14 |
| no-tag-expected checks | PASS 18 |
| FAIL | 0 |
| NOT_EXECUTED | 0 |
| ACCEPTED_RESIDUAL | 0 |
| Exit code | 0 |
| Build | 633 pages, success |
| Browsers | Chromium and WebKit both loaded the real tag |
| Synthetic search term | no send detected |
| `q` Data redaction | confirmed |
| Collect requests after withdrawal completes | 0 |

The one WebKit request seen during the withdrawal operation itself is accepted by the owner as residual risk.

### Owner approval

The owner approved GA4 production enablement based on the Round 5 result with the real measurement ID (Draft PR #33, verified HEAD `f76248d7`). No further Mac real-tag verification is required. `suspended` in `site/src/config/analytics-suspension.json` is now `false`. Not done by the agent and left to a human: GA Admin settings if not yet done, registering Repository Variable `PUBLIC_GA_MEASUREMENT_ID`, leaving Draft, merge, running `deploy-pages`, and the post-deploy check. The Measurement ID is not stored in any source file.
