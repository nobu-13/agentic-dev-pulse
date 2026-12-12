# Analytics privacy report (WP1, EN-001)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Date of Google documentation reads: 2026-12-12 (REPORTED, not observed against real Google). No real measurement ID, no GA account or admin change, and no data sent to Google.

Requirements from the human: the main goal is access counts and detailed tracking is not needed; avoid harming the visitor experience with cookie consent; no new paid services; readers are in Japan and overseas; "cookieless" must not be read as "no consent or legal compliance needed"; if removing the banner cannot be verified, keep consent and mark removal HUMAN_DECISION_REQUIRED.

## 1. EN-001 reproduction

EN-001 headline (audit report not on disk, only the headline is known): "GA4 page_location carries ?q=". Hypothesis RC-GA4-QUERY.

Method (script `site/tests/browser/analytics-privacy.playwright.mjs`, evidence in `docs/evidence/phase-1.1/content-quality-hardening/analytics/`):

- Official-build flags (`ADP_REQUIRE_PUBLISHED=1`, published REAL site data read from the repo) with the fake ID `G-TEST000000`, built into a directory outside the repo (`dist-before` is the code at the start of FEAT-002, `dist-after` the fix).
- Real browser: Chrome 151.0.7922.10 headless via Playwright 1.x (pre-installed Chromium in the sandbox; `npx playwright install chromium` was blocked by the proxy with a download failure). Consent pre-set to granted in localStorage.
- Every request to a host other than the local server is intercepted by `page.route`; nothing leaves the machine. `www.googletagmanager.com/gtag/js` is answered by a local stub, `www.google-analytics.com` by a 204 stub. Request headers (Referer) are captured with `request.allHeaders()`.
- Synthetic strings only: `synthetic-query-SECRET`, Japanese `合成検索語SECRET`, fragment `synthetic-fragment-SECRET`, referring page `about/?ref=synthetic-ref-SECRET#...`. Flow: about page with query and hash, in-page navigation to `/updates/?q=...&x=<ja>#frag`, header search form submit with Japanese text, tracked link click.

The stub gtag.js is not Google's tag. It replays the dataLayer commands (`config`, `event`) as `/g/collect?en=&dl=&dr=` requests, so what is observed is (a) the exact payload the site hands to the tag, (b) the Referer header the browser attaches to the tag script and to collect requests. Behavior of the real Google tag (automatic events, its own URL reads) is NOT_EXECUTED because Google hosts are unreachable and real traffic is out of scope.

Results (29 checks each, `before-default.log`, `after-default.log`):

| Check | Before (start of FEAT-002) | After |
|---|---|---|
| `dl` and `dr` in 6 captured events contain no `?` or `#`, no search string, no fragment, no unicode term | pass | pass |
| Referer on tag script and collect requests | `http://localhost:4420/` (origin only, from the Chrome default `strict-origin-when-cross-origin`) | header absent (policy `same-origin` on the page, `no-referrer` on the script) |
| Events sent | `page_view` x5, `adp_discussions_click` | same |
| Cookies set by site code | none | none |
| Negative control (`ADP_NEGATIVE_CONTROL=1`, unsafe-url injected) | not run | fails 7 checks, proving the harness detects a leaking Referer, `negative-control.log` |

Verdict on EN-001 as stated (query in `page_location` from the site's own payloads): NOT_REPRODUCED. The site already sends path-only `dl` and `dr`. The following gaps were found and fixed:

1. The Referer header was protected only by the browser default policy. No Referrer-Policy was declared. A browser or user setting with a looser default would send the full URL including `?q=` to Google (the Google documentation lists Referrer among the passive headers of every ping). Fixed: `<meta name="referrer" content="same-origin">` on every page (also in builds without analytics) and `referrerPolicy = "no-referrer"` on the injected tag script. An attempt to reproduce a loose default with `--disable-features=ReducedReferrerGranularity` had no effect on Chrome 151, so the legacy default is NOT_EXECUTED. The negative control shows the effect of a loose policy.
2. `page_referrer` kept the full path of an external referring page. Fixed: a referrer on another site is reduced to its origin; same-origin referrers keep origin plus path.

Not reproducible here, listed as residual risk: the real tag with Enhanced measurement enabled in the GA admin. Site search (`view_search_results`) is triggered by `q`, `s`, `search`, `query`, `keyword` in the page URL ([Google](https://support.google.com/analytics/answer/9216061)). Because `config` sets a path-only `page_location`, the URL the tag reports has no such parameter. This is the expected effect, not observed. Outbound clicks send `link_url` (full target URL) and cannot be disabled from code in gtag.js. Page changes by history events, scrolls, file downloads and video engagement are also admin settings. Therefore the turn-off checklist in `docs/ops/analytics.md` stays a required human step before `PUBLIC_GA_MEASUREMENT_ID` is set, and `page_view` cannot be turned off ("This event is collected automatically. You cannot turn off collection." in the same Google page, where `send_page_view:false` plus a manual event is used).

## 2. Options

| | A. GA4, restricted, consent required (implemented) | B. GA4 consent mode, no banner or ping before consent | C. Cookie-less privacy analytics (for example self-hosted Plausible, Umami, GoatCounter) | D. Disabled |
|---|---|---|---|---|
| Data flow | Browser to Google (tag from googletagmanager.com, collect to google-analytics.com) only after Accept | Tag loaded for all visitors, pings to Google before and without consent | Browser to the self-hosted collector or hosted vendor | None |
| IP address | Reaches Google as part of the request. GA4 does not log or store IP addresses ([Google](https://support.google.com/analytics/answer/2763052)) | Same. Pings may include user agent, screen resolution, IP ([Google](https://support.google.com/analytics/answer/9976101)) | Reaches the collector (own server or vendor). Most tools hash or discard it | No |
| Identifiers | `_ga`, `_ga_<id>` cookies, 2 years, only after Accept | No cookie when analytics_storage is denied, but pings are still sent and modeled | Usually none persisted, daily rotating hash | None |
| URL sent | Path only, no query or fragment (tested) | Same code | Configurable, usually path only | None |
| Referrer | Origin for other sites, origin plus path for this site; no Referer header | Referrer is listed as a passive header in pings | Usually origin or path | None |
| Retention | 2 or 14 months for event data in explorations, set by the maintainer in GA admin ([Google](https://support.google.com/analytics/answer/7667196)); aggregated reports are not affected | Same, plus modeled data | Self set | None |
| Third party | Google LLC, processing in other countries | Same, for every visitor | Vendor, or none if self-hosted on infrastructure the project must operate | None |
| Legal caveat | Consent is requested, which is the conservative reading for the EU and UK ePrivacy and for Japan's Act on the Protection of Personal Information, where a cookie or device identifier sent to a third party can be handled as personal-related information. This is not legal advice and not a compliance guarantee | Pings before consent make "no consent needed" unverified. Not recommended without legal review | Avoiding cookies and personal data lowers risk but does not by itself remove duties of notice, and ePrivacy can still apply to reading or writing device storage. "Cookieless" does not mean "no consent or no compliance work" | None |
| Cost | Free tier of GA4 | Free | Self-hosting needs a server and operations, which conflicts with a static GitHub Pages site and with "no new paid services"; hosted plans are paid | Free |
| Reversibility | Remove the variable and the tag is gone from the next build. Data already in Google stays until retention expiry | Same, plus a larger default data footprint | Moderate (migration) | Trivial |
| Visitor experience | Compact non-modal bar with equal Reject and Accept | No bar needed in the UI, but see legal caveat | No bar if no storage is used and counts are not personal data (needs legal confirmation) | None |
| Fit for the goal "access counts" | Good, with fewer events than default | Good, with modeled gaps | Good | None |

## 3. Decision

Implement option A and keep the consent banner. Reasons: it meets the stated goal (counts per language, package and article, source and Discussions clicks), costs nothing, can be turned off by deleting one repository variable, sends nothing before consent, and does not claim that cookieless or consent mode removes the need for consent.

Removing the consent banner: HUMAN_DECISION_REQUIRED. Verification of the legal basis for a no-banner setup (option B or C) was not possible here (no legal review, no real Google traffic observed). Option C is the realistic candidate for a later banner-free setup, but it needs infrastructure decisions (hosting, cost) and a legal confirmation by the maintainer. Until then the banner stays.

## 4. What changed

- `site/src/layouts/Base.astro`: `<meta name="referrer" content="same-origin">` on every page.
- `site/src/lib/analytics.ts`: `REFERRER_POLICY`, `LOADER_REFERRER_POLICY`, `sanitizeReferrer` (origin only for other sites).
- `site/src/scripts/analytics-client.ts`: tag script is created with `referrerPolicy = "no-referrer"`.
- `site/src/lib/i18n.ts`: Privacy Notice EN and JA state the referrer handling, the Referer policy and that search words do not reach Google through the address.
- `docs/ops/analytics.md`: updated to match.
- `site/tests/analytics.test.ts`: positive, negative, boundary and regression cases (query, hash, unicode terms, external referrer with query, credentials, port, empty and non-http values, Privacy Notice strings, referrer meta on all built pages, script referrerPolicy).
- `site/tests/browser/analytics-privacy.playwright.mjs`: the real-browser reproduction.

## 5. Not executed

- Real Google tag and GA4 property behavior (automatic events, DebugView, Realtime).
- Browsers other than Chrome 151 headless on Linux (Safari, Firefox, mobile).
- Legal review of the notice for Japan, the EU or the UK.

## Sources

- [Enhanced measurement events](https://support.google.com/analytics/answer/9216061)
- [Pageviews with gtag.js](https://developers.google.com/analytics/devguides/collection/ga4/views)
- [Consent mode overview](https://support.google.com/analytics/answer/9976101)
- [IP masking in GA](https://support.google.com/analytics/answer/2763052)
- [Data retention](https://support.google.com/analytics/answer/7667196)
- [GA4 cookies](https://support.google.com/analytics/answer/11397207)

## 6. Search term and enhanced measurement (review r7)

- Change: when the build has a GA ID (the consent bar carries `data-ga-id`), `UpdatesPage.astro` no longer writes the search term `q` to the address bar. Other filters still are. An incoming `?q=` is read into the form and removed by the first `replaceState` at page load. Without an ID, behavior is unchanged. Ordering against the tag request is measured, not assumed (see "Browser evidence (code review v2)" below).
- Limit: `page_location` is overridden in the config call, but automatic events (enhanced measurement site search, outbound clicks) may read `document.location`. This was NOT verified against real gtag (no real Google traffic was sent). The change removes the term from the URL, which is the input of the site search event. The `q` parameter is not removed from any URL the visitor arrived with before the script runs (browser history, server logs of the host, Referer of a link click away, which the `same-origin` policy limits).
- Human precondition (not done here, no GA admin change): before an ID is enabled, a GA admin checks the property's enhanced measurement settings (turn off site search and outbound clicks unless wanted) and confirms in DebugView that no `view_search_results` event appears for a search on `/updates/`.
- Side effect: reload, sharing and the EN/JA switch do not keep the search term in analytics builds. Back and Forward do keep it: the term is stored in the in-memory `history.state` of each entry (never in the address) and restored on `popstate`.
- Test: `site/tests/query.test.ts` (`omitSearchText`, and a source check of the page wiring) and the real-browser script `site/tests/browser/search-history.playwright.mjs`.

### Browser evidence (code review v2)

Run: Chrome 151.0.7922.10 headless, Playwright, build with the dummy ID `G-TEST000000` and the official flags, consent pre-set to granted, every external request intercepted (Google hosts answered by a local stub, not Google's tag), synthetic strings only. Evidence: `docs/evidence/phase-1.1/content-quality-hardening/analytics/search-history.json` and `.log` (16 passed, 0 failed). Negative control on the previous code (no history state): `search-history-negative-control.log` (3 failed: Back and Forward lose the search box and the results), so the checks can fail.

- Back after a sort change restores the search box and the filtered list; Forward keeps the box; the address never contains `q`.
- No captured request (tag script URL, `/g/collect` URL with `dl` and `dr`, Referer header) contains the synthetic search term or the synthetic incoming `q`. The request count is small (2: tag script and one collect), so this is a narrow sample.
- Ordering of the strip against the tag script request: in this run the `replaceState` that removed the incoming `?q=` ran 1.1 ms (performance.now) before the tag script request started (strip 32.2 ms, request 33.3 ms), and the page address at the time of the request had no `q`. The margin is small, it is one run on one machine with a local server, and the code contains no mechanism that forces this order. The earlier wording ("synchronously, before a consented tag script can finish loading") is therefore withdrawn as a guarantee. What is measured: strip first in this run. What is not shown: that it holds on slow or busy devices, or for a tag loader started by the Base script of a returning consented visitor under other timings. The tag script URL itself carries no page URL; the page URL reaches Google only through `page_location` (set without `q` by the site) and through automatic events (NOT_EXECUTED against real gtag).
