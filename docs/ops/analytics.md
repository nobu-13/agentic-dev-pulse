# Google Analytics 4 (GA4) integration

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW (hardened in Phase 1.1 WP1). No real measurement ID exists in the repository and no data has been sent to Google by this work (NOT_EXECUTED against real Google Analytics). Every statement about Google behavior below was read from Google's documentation on the date of writing and is REPORTED, not observed.

## What it does

- Measures reach and use of the community: page views by language, package and article, clicks to official sources, and clicks to GitHub Discussions.
- Is off unless ALL of these hold (`site/src/lib/analytics.ts`, `decideAnalytics`): a valid `G-` measurement ID in `PUBLIC_GA_MEASUREMENT_ID`; not `astro dev`; not the Pages preview (`ADP_PREVIEW_DEPLOY`); `ADP_REQUIRE_PUBLISHED=1`; and the site data index is `published: true`, `preview_not_published: false`, `data_origin: REAL` with every item `PUBLISHED` and `REAL`. Otherwise the build contains no script, no banner, no settings control and no analytics file.
- Never relaxes the Publication Gate. It only adds a further condition.
- Is off for local development, synthetic Preview, CI verification builds (`build.yml`), browser tests and unapproved candidates. Only `deploy-pages.yml` passes the variable, and only to the `npm run build` step.

## Environment separation matrix

| Environment | ID set | Result |
|---|---|---|
| `astro dev` | any | off (dev mode) |
| `build.yml` CI build (preview data, no `ADP_REQUIRE_PUBLISHED`) | not passed | off |
| `deploy-preview-pages.yml` (`ADP_PREVIEW_DEPLOY=1`, synthetic) | not passed | off |
| Any build with `ADP_REQUIRE_PUBLISHED` unset | any | off |
| Official build, data not positively published/REAL | any | off (and the existing gate refuses the build) |
| Official build, ID unset or invalid | no | off |
| Official build (`deploy-pages.yml`), published REAL data, valid ID | yes | on, consent still required |

## Consent design

- Static HTML contains no Google URL, no `gtag` code and no `dataLayer`. It contains a hidden consent bar and `<script defer src="<base>/adp-analytics.js">` (own origin, written at build time from `site/src/scripts/analytics-client.ts` by the `adp-analytics-asset` integration in `site/astro.config.mjs`).
- Initial state: nothing is loaded and nothing is sent. No Google request happens before consent, including Consent Mode pings. Consent Mode defaults are set only after the visitor accepts (`ad_storage`, `ad_user_data`, `ad_personalization` denied; `analytics_storage` granted), so this is not "advanced" cookieless measurement before consent.
- All visitors are asked, no region detection. The bar is compact, non-modal and has equal Reject and Accept buttons. The Privacy page (EN and JA) has the same two buttons and the current state.
- Storage: `localStorage` key `adp-analytics-consent`, value `{"v":1,"state":"granted"|"denied"}`. The project sets no cookie. An unknown version or malformed value means "not decided".
- Accept: the Google tag is added as an async script. A load error is swallowed. Reject or withdraw: `window['ga-disable-<ID>']=true`, `gtag('consent','update',{analytics_storage:'denied'})` if the tag was loaded, and deletion of `_ga` and `_ga_<container>` on the host and each parent domain. Cookies the browser refuses to delete stay. Data already sent to Google is not deleted by withdrawal, and the Privacy Notice says so.

## Tag configuration (in code)

`gtag('config', ID, { send_page_view: false, allow_google_signals: false, allow_ad_personalization_signals: false, page_location, page_referrer })`. `page_location` is origin plus path only (query string, hash and credentials removed). `page_referrer` is origin plus path for a page of this site and the origin only for a page of another site (`sanitizeReferrer`). One manual `page_view` is sent per page load (guarded, also after re-accepting on the same page). No `user_id`, no `url_passthrough`.

## Referer header and referrer policy

Every page (also builds without analytics) has `<meta name="referrer" content="same-origin">` (`REFERRER_POLICY` in `lib/analytics.ts`, `Base.astro`), so the browser sends no Referer header on cross-origin requests, including the Google tag script and its collect requests. The tag script element is also created with `referrerPolicy = "no-referrer"`. Reproduced in a real browser (Chrome 151 headless, Google hosts stubbed, synthetic data) by `site/tests/browser/analytics-privacy.playwright.mjs`; results in `docs/evidence/phase-1.1/content-quality-hardening/analytics/`. Design and option comparison (A restricted GA4 with consent, B consent mode, C cookie-less analytics, D off): `docs/design/phase-1.1/content-quality-hardening/analytics-privacy-report.md`.

The consent banner stays. Removing it is HUMAN_DECISION_REQUIRED (not verified; "cookieless" does not mean "no consent or compliance work").

## Events and parameters

Custom parameters use an `adp_` prefix to avoid GA reserved names (for example `language`). Only these parameter names can be sent (`ALLOWED_PARAMS`, enforced by the builders and tested).

| Event | When | Parameters |
|---|---|---|
| `page_view` | once per page load after consent | `page_location`, `page_referrer` (origin only for other sites, path kept for this site), `page_title`, `adp_lang` (en/ja), `adp_page_type` (overview, updates, article, package, about, privacy, corrections, other), `adp_package` (article and package pages), `adp_update_id` (article pages) |
| `adp_external_source_click` | click on a link marked `data-adp-link-kind="source"` (official source button and evidence links) | `adp_lang`, `adp_page_type`, `adp_package`, `adp_update_id` (link or page), `adp_link_host` (host only) |
| `adp_discussions_click` | click on a link marked `data-adp-link-kind="discussions"` (sidebar Community link, overview row, article Discussions button) | same as above |

- Views per language: `page_view` by `adp_lang`. Views per package: by `adp_package`. Views per article: by `adp_update_id`, which is the persistent `update_id`, identical in `/updates/<id>/` and `/ja/updates/<id>/`, so EN and JA aggregate as one article. A separate `adp_article_view` event is not added because `page_view` with `adp_page_type=article` already carries it.
- Never sent: search box text, query strings, hash, user names, email, credentials, Discussion bodies. The giscus frame is not read (it is not even enabled).
- Markup contract: `data-adp-link-kind` and optional `data-adp-update-id` on links; page context in `data-*` on `#adp-consent` (set by `Base.astro`).

## Human setup (not done by the agent)

1. In Google Analytics create a property and a Web data stream for the production site URL. Copy the measurement ID (`G-...`).
2. In the GitHub repository: Settings > Secrets and variables > Actions > Variables, add repository variable `PUBLIC_GA_MEASUREMENT_ID` (public value, not a secret). Unset or empty keeps analytics off.
3. In GA Admin, data stream settings:
   - Enhanced measurement: turn off Page changes based on browser history events, Outbound clicks, Site search, File downloads, Scrolls and Video engagement as far as you do not need them. Outbound clicks would duplicate `adp_external_source_click`, and the site search is `?q=`, which Site search would read from the URL query. REPORTED: the Google tag can send these automatic events on its own, independent of `send_page_view`; they can only be switched off in the admin screen (or per-tag automatic event detection settings). Turning off Outbound clicks and Site search is a checked precondition of step 7 in `publication-runbook.md` (set `PUBLIC_GA_MEASUREMENT_ID` only after it), and DebugView is used to verify it (step 13).
   - Google tag settings: check "Automatic event detection" is off for those events.
4. Property settings: Google signals data collection off (the tag also sets `allow_google_signals:false`); no Google Ads or Search Console links; Data retention: event data 2 months or 14 months, choose the shorter that serves reporting; consider turning "Reset user data on new activity" off. Data sharing settings: turn off all optional sharing.
5. Optional: define internal traffic filter for maintainers' IPs, and unwanted referrals. Register `adp_lang`, `adp_package`, `adp_update_id`, `adp_page_type`, `adp_link_host` as event-scoped custom dimensions to use them in reports.
6. Accept Google's Data Processing Terms in the account, and review the Privacy Notice (`site/src/lib/i18n.ts`, `privacy`) with whoever is responsible before the first official deploy.

## Phase 2.1 (WP13): fix A and owner GA4 admin steps

Code changes (analytics suspension stays `suspended: true`; `CONSENT_VERSION` is now 2, so every earlier choice is asked again):

- Load order after consent: `consent default`, `js`, `set` (sanitized `page_location`, `page_referrer`), `config` with `send_page_view:false`, `allow_google_signals:false`, `allow_ad_personalization_signals:false`, then the script element, then exactly one manual `page_view`.
- Withdrawal sets `window['ga-disable-<ID>']`, makes the site's `gtag` a no-op, removes events still waiting in the `dataLayer` array and deletes `_ga*` cookies. Accepting again re-enables sending.
- The address is never rewritten for measurement (no `history.replaceState` in the analytics client).
- Test-only override: `ADP_ANALYTICS_TEST_UNSUSPEND=1` (with vitest, or for builds with `ADP_ANALYTICS_TEST_BUILD=1` and `ADP_OUT_DIR`) lets the enabled-state tests and the browser harness build with analytics on. No workflow sets it, a test checks that, and the JSON file is unchanged.

Owner steps in GA4 Admin before re-enabling (a human does these; the agent has no access). The real Google tag was NOT observed (see `docs/design/phase-2.1/ga4-real-tag-verification.md`), so these settings are the only protection against tag-side automatic events:

1. Data stream > Enhanced measurement: turn off "Page changes based on browser history events", "Site search" (the site uses `?q=`), "Outbound clicks", "File downloads", "Scrolls" and "Video engagement". Check that no page_view is configured by a Google tag "Configure" setting that overrides `send_page_view:false`.
2. Data collection: Google signals off. Data retention: event data 2 months. Turn off "Reset user data on new activity".
3. Internal traffic: define maintainers' IPs and activate the internal traffic data filter.
4. Tag settings > Configure your domains / List unwanted referrals: add the site's own domain so self-referrals are not counted.
5. Redact URL query parameters in Data stream > Configure tag settings > Show all > "Redact data" > URL query parameters: list `q`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content` (defence in depth only; the site never sends them).
6. Set no other Google product link (Ads, Search Console, BigQuery) and turn optional data sharing off.

Re-enable procedure (all required, in order):

1. Owner completes the admin steps above.
2. Run the real-tag check from a network that can reach `googletagmanager.com` (Chromium and WebKit, `ADP_TAG=real`, collect requests aborted, synthetic data) and keep the log. All checks must be PASS, with none NOT_EXECUTED.
3. A human records the decision and sets `suspended` to `false` in `site/src/config/analytics-suspension.json`.
4. Set `PUBLIC_GA_MEASUREMENT_ID`, deploy, and run "How to verify" below.

## How to verify (after the first official build, by a human)

1. Open the deployed site in a fresh browser profile. In the network tab confirm there is no request to `google*` hosts before you click Accept.
2. Click Accept. Confirm `gtag/js?id=G-...` loads, cookies `_ga` and `_ga_<id>` appear, and one `page_view` request goes out with a path-only `dl` value.
3. In GA4 Admin > DebugView (add `debug_mode` through the Google Analytics Debugger extension) or Reports > Realtime, confirm `page_view` with the `adp_*` parameters, then click an official-source link and a Discussions link and confirm the two custom events.
4. Withdraw on the Privacy page. Confirm the `_ga*` cookies disappear and later navigation sends no new requests.
5. Search for something (`/updates/?q=test`) and confirm no `q` appears in any `dl` or `dr` value, and that the requests to Google carry no Referer header.
6. Real-browser rehearsal with a stubbed tag (no Google traffic): see `site/tests/browser/analytics-privacy.playwright.mjs` for the build, serve and run commands.

NOT_EXECUTED here: all of the steps above, and any use of a real measurement ID.

## Google documentation consulted

- https://developers.google.com/tag-platform/security/guides/consent (Consent Mode, gtag default and update)
- https://developers.google.com/analytics/devguides/collection/ga4/views (send_page_view, manual page_view, enhanced measurement history events)
- https://developers.google.com/analytics/devguides/collection/ga4/reference/config (allow_google_signals, allow_ad_personalization_signals)
- https://developers.google.com/analytics/devguides/collection/ga4/cookies-user-id and https://developers.google.com/tag-platform/security/guides/customize-cookies.md.txt
- https://support.google.com/analytics/answer/11397207 (GA4 cookies `_ga`, `_ga_<container-id>`, 2 years)
- https://support.google.com/analytics/answer/9216061 (enhanced measurement events, outbound clicks, site search)
- https://support.google.com/analytics/answer/7667196 (data retention: 2 or 14 months)
- https://support.google.com/analytics/answer/6004245 (safeguarding data, PII prohibition, processor role)
- https://policies.google.com/technologies/partner-sites and https://policies.google.com/privacy
- https://tools.google.com/dlpage/gaoptout (opt-out add-on)
