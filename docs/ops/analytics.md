# Google Analytics 4 (GA4) integration

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW (hardened in Phase 1.1 WP1). No real measurement ID exists in the repository and no data has been sent to Google by this work (NOT_EXECUTED against real Google Analytics). Every statement about Google behavior below was read from Google's documentation on the date of writing and is REPORTED, not observed.

## What it does

- Measures reach and use of the community: page views by language, package and article, clicks to official sources, and clicks to GitHub Discussions.
- Also records the standard data that Google Analytics 4 collects automatically (users, sessions, engagement time, approximate location, device and browser, traffic source, `first_visit`, `session_start`, `user_engagement`). The owner accepted this in Round 2; the Privacy Notice says so. No ads features, no Google signals. The site does not intentionally send search terms or personal data. Round 5 acceptance: URL query parameters may reach Google through the standard collection, and `q` values are redacted by the property (shown as `(redacted)`).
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
- Storage: `localStorage` key `adp-analytics-consent`, value `{"v":4,"state":"granted"|"denied"}`. The project sets no cookie. An unknown version or malformed value means "not decided".
- Accept: the Google tag is added as an async script. A load error is swallowed. Reject or withdraw: `window['ga-disable-<ID>']=true`, a no-op site `gtag`, removal of events still queued in the `dataLayer` array, and deletion of `_ga` and `_ga_<container>` on the host and each parent domain. Cookies the browser refuses to delete stay. Data already sent to Google is not deleted by withdrawal, and the Privacy Notice says so.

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

- Standard automatic GA4 collection is also accepted by the owner (Round 2): `page_view`, users, sessions, engagement time, approximate location (country or region, from the IP address), device and browser, traffic source, and standard events such as `first_visit`, `session_start` and `user_engagement` (Google's list, https://support.google.com/analytics/answer/9234069, read 2026-12-22). The custom `adp_*` events above remain. Still not allowed: Google signals, ad personalization, advertising, remarketing, Ads or other product links, `user_id`. The site does not intentionally send search terms or other personal data; the property redacts `q` and `utm_*` values. Google states Analytics does not log or store IP addresses and uses them for security and location (https://support.google.com/analytics/answer/6004245, read 2026-12-22); cookie facts (`_ga` and `_ga_<container-id>`, 2 years default) from https://support.google.com/analytics/answer/11397207 (read 2026-12-22). Pages answer/2763052 and answer/9216061 were not re-fetched in Round 2; claims taken from them keep their earlier UNVERIFIED marks.
- Views per language: `page_view` by `adp_lang`. Views per package: by `adp_package`. Views per article: by `adp_update_id`, which is the persistent `update_id`, identical in `/updates/<id>/` and `/ja/updates/<id>/`, so EN and JA aggregate as one article. A separate `adp_article_view` event is not added because `page_view` with `adp_page_type=article` already carries it.
- Not intentionally sent: search box text, the query string and hash in the site's own `page_location`, user names, email, credentials, Discussion bodies. Query parameters in a landing URL may still reach Google through standard collection; `q` is redacted by the property. The giscus frame is not read (it is not even enabled).
- Markup contract: `data-adp-link-kind` and optional `data-adp-update-id` on links; page context in `data-*` on `#adp-consent` (set by `Base.astro`).

## Human setup (not done by the agent)

1. In Google Analytics create a property and a Web data stream for the production site URL. Copy the measurement ID (`G-...`).
2. In the GitHub repository: Settings > Secrets and variables > Actions > Variables, add repository variable `PUBLIC_GA_MEASUREMENT_ID` only after the owner approves the suspension lift (see below). The Measurement ID is a public value, not a secret, but it is set only as that Repository Variable and is never committed: no real `G-` ID appears in source. Unset or empty keeps analytics off.
3. In GA Admin, data stream settings:
   - Enhanced measurement: **Site search off is recommended** (Round 5: redaction of `q` is acceptable, so this is no longer mandatory; if you leave it on, `view_search_results` may send `ep.search_term` as `(redacted)`). The site search is `?q=` and Google's `view_search_results` fires when the URL has `q`. In analytics builds the site removes `q` from the address by the first `apply()` in `UpdatesPage.astro` at page load, and the page_location sent by the site never has a query, but whether the Google tag reads `location.href` for its own search event before that is UNVERIFIED, so switching Site search off is recommended. Outbound clicks, File downloads, Scrolls, Video engagement, Form interactions and the history-change setting are OPTIONAL (recommended off, see step 3 below for reasons). The owner accepted standard GA4 automatic collection (see Events and parameters), so they are no longer preconditions. REPORTED: the Google tag can send these automatic events on its own, independent of `send_page_view`; they can only be switched off in the admin screen (or per-tag automatic event detection settings). Turning off Site search (or accepting the redacted term) is a recorded decision before step 7 in `publication-runbook.md` (set `PUBLIC_GA_MEASUREMENT_ID` only after it), and DebugView is used to verify it (step 13).
   - Google tag settings: check "Automatic event detection" is off for Site search (and for the optional events you turned off).
4. Property settings: Google signals data collection off (the tag also sets `allow_google_signals:false`); no Google Ads or Search Console links; Data retention: event data 2 months or 14 months, choose the shorter that serves reporting; consider turning "Reset user data on new activity" off. Data sharing settings: turn off all optional sharing.
5. Optional: define internal traffic filter for maintainers' IPs, and unwanted referrals. Register `adp_lang`, `adp_package`, `adp_update_id`, `adp_page_type`, `adp_link_host` as event-scoped custom dimensions to use them in reports.
6. Accept Google's Data Processing Terms in the account, and review the Privacy Notice (`site/src/lib/i18n.ts`, `privacy`) with whoever is responsible before the first official deploy.

## Phase 2.1 (WP13): fix A and owner GA4 admin steps

Code changes (analytics suspension stays `suspended: true`; `CONSENT_VERSION` is now 4 (2 in Phase 2.1, 3 in Round 2 because the notice covers standard automatic data, 4 in Round 5 because the notice now says query parameters may be sent, `q` is redacted and one queued hit may follow withdrawal in WebKit), so every earlier choice is asked again):

- Load order after consent: `consent default`, `js`, `set` (sanitized `page_location`, `page_referrer`), `config` with `send_page_view:false`, `allow_google_signals:false`, `allow_ad_personalization_signals:false`, then the script element, then exactly one manual `page_view`.
- Withdrawal sets `window['ga-disable-<ID>']`, makes the site's `gtag` a no-op, removes events still waiting in the `dataLayer` array and deletes `_ga*` cookies. Accepting again re-enables sending. Round 2: withdrawal no longer pushes `gtag('consent','update',{analytics_storage:'denied'})`, because Google documents that the loaded tag acts on a consent update (cookieless pings), and a WebKit Mac run saw one `page_view` after withdrawal. The effect of this change is UNVERIFIED until the owner's Mac re-run (see `docs/design/phase-2.1/ga4-real-tag-verification.md`, Round 2).
- The address is never rewritten for measurement (no `history.replaceState` in the analytics client).
- Test-only override: `ADP_ANALYTICS_TEST_UNSUSPEND=1` (with vitest, or for builds with `ADP_ANALYTICS_TEST_BUILD=1` and `ADP_OUT_DIR`) lets the enabled-state tests and the browser harness build with analytics on. No workflow sets it, a test checks that, and the JSON file is unchanged.

Owner steps in GA4 Admin before re-enabling (a human does these; the agent has no access to GA). The real Google tag was NOT observed (see `docs/design/phase-2.1/ga4-real-tag-verification.md`), so these settings are the protection against tag-side search events (`view_search_results`) and the other optional automatic events. Standard automatic GA4 collection is accepted (Round 2), so the other settings no longer need to suppress it.

How this guide was written: each Google page below was fetched and read on 2026-12-22 (date of the sandbox clock). Only statements found on those pages are given as fact. The GA4 screen layout changes often, so menu names are quoted from the page text and may differ on your screen. Items marked UNVERIFIED are ones where the page could not be fetched (HTTP 404) or the wording was not confirmed. Check them on screen before relying on them. Items marked (optional) are not required for re-enabling.

Sources read:

- Set up Analytics for a website: https://support.google.com/analytics/answer/9304153
- Find your Google tag ID (Measurement ID): https://support.google.com/analytics/answer/9539598
- Enhanced measurement events: https://support.google.com/analytics/answer/9216061
- Activate Google signals: https://support.google.com/analytics/answer/9445345
- gtag.js configuration parameters: https://developers.google.com/analytics/devguides/collection/ga4/reference/config
- Data retention: https://support.google.com/analytics/answer/7667196
- Data sharing settings: https://support.google.com/analytics/answer/1011397
- Data Processing Terms: https://support.google.com/analytics/answer/3379636
- Data redaction (email and URL query parameters): https://support.google.com/analytics/answer/13544947
- Filter out internal traffic: https://support.google.com/analytics/answer/10104470
- Create event-scoped custom dimensions: https://support.google.com/analytics/answer/14239696
- Cross-domain measurement (read to decide the unwanted referrals item): https://support.google.com/analytics/answer/10071811
- Not fetchable on 2026-12-22 (HTTP 404): https://support.google.com/analytics/answer/9626792 and https://support.google.com/analytics/answer/9626769. No page on advertising features, Google Ads links or Search Console links was read.

Steps:

1. Create the property and the web data stream. In Admin click Create, then Property (or Account, then Property, for a new account). Enter a property name, reporting time zone and currency, then industry category, business size and how you intend to use Analytics, and click Create. Then in Admin, under Data collection and modification, click Data streams, Add stream, Web. Enter the site URL (`nobu-13.github.io`, the official site) and a stream name. The page recommends leaving enhanced measurement on at creation, and says individual options can be turned off afterwards. Only Site search must be off (step 3), so turn it off right after creating the stream. Click Create stream. Source: 9304153.
2. Copy the Measurement ID. Admin, under Data collection and modification (the Find-your-tag page says Property Settings: UNVERIFIED which label your screen shows), click Data streams, click the stream name, and under Stream details copy the Measurement ID (starts with `G-`). It is a public value, not a secret. Use it as the repository variable `PUBLIC_GA_MEASUREMENT_ID` only after the lift decision below. Do not paste the Google tag snippet into any page: the site loads the tag itself. Source: 9539598.
3. Enhanced measurement. In the stream details, under Enhanced measurement, use the gear icon to edit individual options. Recommended: turn **Site search** off (or record that the redacted term is accepted). Google's `view_search_results` fires by default when the URL has `q`, `s`, `search`, `query` or `keyword`, and this site's search page and the header search form (`method="get"`, field `q`) use `?q=`. In analytics builds the page removes `q` from the address at load (`UpdatesPage.astro`, `noSearchInUrl` and `serializeQuery` with `omitSearchText`), and the site's own `page_location` never carries a query, but a landing on `/updates/?q=...` still has `q` in the address when the page starts, so the tag could read it: UNVERIFIED, hence Site search off is recommended and step 11 (redaction of `q` and `utm_*`) is required. Optional (recommended off, not required because standard automatic collection is accepted): Outbound clicks (duplicates the site's own `adp_external_source_click`; its `link_url` could carry a full target URL including a query, UNVERIFIED), File downloads, Scrolls, Video engagement (the site has no video), Form interactions (the site has GET search forms; `form_destination` and `form_submit_text` could carry URL or typed-text data, UNVERIFIED, so off is recommended) and the history-change setting under Page views. The Page views option cannot be turned off (the page says the event "is collected automatically. You cannot turn off collection."). Its advanced setting controls whether history events (`pushState`, `popState`, `replaceState`) also send a page view; turning it off is recommended. The site sets `send_page_view:false` and sends one manual `page_view`. What the Google tag does with the always-on Page views option when `send_page_view` is false was NOT confirmed by any page read here: UNVERIFIED. The real-tag check (Mac runbook) and DebugView must show exactly one `page_view`. Source: 9216061; automatic event list: 9234069 (read 2026-12-22).
4. Google tag automatic event detection. The enhanced measurement page says that if you use the Google tag you must also check that each event is enabled for automatic event detection in your Google tag settings, and that by default all event types are enabled. Where this switch is in the GA4 screens is not on the page read: UNVERIFIED. Look in the stream details under Google tag, Configure tag settings, and keep Site search off (and the optional events you turned off in step 3). Source: 9216061.
5. Google signals off. Admin, under Data collection and modification, click Data collection, and turn the switch "Enable Google signals data collection" off. The page also describes per-region switches; with the main switch off they are not needed. The site's tag also sets `allow_google_signals:false`, but the config reference marks setting it per stream in `config` as deprecated, so the Admin switch is the control to rely on. Source: 9445345 and the config reference.
6. Advertising features off. The config reference says `allow_ad_personalization_signals` set to `false` disables advertising personalization features (the site sets it, with the same deprecation note as step 5). The Google signals page says the property-level ads personalization setting applies "regardless of whether Google signals is enabled" and links to "Advanced settings to allow for ads personalization". That page was not fetched: UNVERIFIED. Which Admin screen holds "data collection for advertising features" and how it is labelled was NOT confirmed: UNVERIFIED. Check the Data collection screen from step 5 and the property settings, and turn every advertising or ads personalization option off. Source: config reference and 9445345.
7. No product links. Do not link Google Ads, Search Console, BigQuery or any other Google product to the property. The Admin location of the Product links list was not confirmed by any page read: UNVERIFIED. Data collected under Google signals is not shared with other Google products "unless you enable Data Sharing settings or opt to link with Google products" (9445345).
8. Data retention. Admin, Data Settings, Data Retention. For a standard property, "Event data retention" can be 2 months or 14 months (26 months and longer are for 360 only). Choose 2 months. Turn "Reset user data on new activity" off. Click Save. The change takes effect after 24 hours and can be reverted in that time. The page says retention affects explorations and funnel reports, not standard aggregated reports. Source: 7667196.
9. Data sharing settings. Admin, under Account, click Account details. Review the four settings: Google products & services, Modeling contributions & business insights, Technical support, Recommendations for your business. The page states that if all are off, data is only used to provide and maintain the Analytics service. Turn off every setting you do not need. Technical support off means Google support "might not be able to help resolve technical issues". Click Save. Source: 1011397.
10. Data processing terms. The page says the Google Ads Data Processing Terms replace the earlier Data Processing Amendment. For an existing account: Admin, under Account settings click Account details, under Data Processing Amendment click Review Amendment, then Done, and Done again. The page says amendments for new accounts are accepted automatically, while the "Create a property" page says to accept the Terms of Service and the Data Processing Amendment at creation. If you accept, you must give a legal entity, a notification email address, and (where applicable) a data protection officer and EEA representative. Whether the terms apply to the owner is a legal question for the owner: UNVERIFIED. Sources: 3379636 and 9304153.
11. URL query parameter redaction (required in Round 5: this is what makes a `q` value reach Google only as `(redacted)`). Admin, under Data collection and modification, click Data streams, click the web stream, and in the Events section click Redact data. Turn on URL query parameters and enter `q`, `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content`, pressing Enter after each. The page calls this data redaction, not exclusion. It acts client side before sending, on the parameters `page_location`, `page_referrer`, `page_path`, `link_url`, `video_url` and `form_destination`. The value is replaced with `(redacted)` and the key stays, so a leak would still show `?q=(redacted)` in reports. Use "Test data redaction" with a sample URL to preview. It does NOT evaluate HTTP header values such as Referer. The browser-side check (Mac runbook) is still the evidence that no synthetic value marker is sent. Email redaction is on by default for new properties and can stay on. (This replaces the earlier note that placed this setting under "Configure tag settings > Show all"; that path was not found on the current page.) Source: 13544947.
12. (optional) Internal traffic filter. In the stream details click Configure tag settings, Show more, Define internal traffic, Create, give a rule name, a `traffic_type` value (default `internal`) and an IP address match. Then Admin, under Data collection and modification, click Data filters, Create Filter, Internal Traffic, choose Exclude and a state. The page warns that an Active filter changes data permanently; start with Testing. A filter can take 24 to 36 hours to apply. Source: 10104470.
13. (optional) Custom dimensions for the `adp_*` parameters. Admin, under Data display, click Custom definitions, the Custom dimensions tab, Create custom dimensions. Enter a name (no hyphens), Scope Event, and the event parameter (`adp_lang`, `adp_package`, `adp_update_id`, `adp_page_type`, `adp_link_host`). Reports show the dimension 24 to 48 hours after data and creation. Source: 14239696.
14. (optional) Unwanted referrals. The earlier guide said to add the site's own domain under "List unwanted referrals". The only page read on a related setting (cross-domain, "Configure your domains", 10071811) is about self-referrals between subdomains. The site is a single host, so no entry is expected to be needed. The "List unwanted referrals" screen itself was not read: UNVERIFIED.

Suspension-lift decision (the owner decides; an agent or the JSON file alone cannot). The file `site/src/config/analytics-suspension.json` lists five `reenable_requires` items. For each, the evidence to inspect before approving:

| # | Requirement (from the JSON) | Evidence to inspect |
| --- | --- | --- |
| 1 | A code fix for every defect listed in the evidence document | `docs/ops/phase-1.1-tdc/ga4-privacy-containment.md` lists the defects: the automatic page_view with query string and utm, the same hit to two destinations (cause undetermined there), and a pending page_view sent after withdrawal. Check each against `site/src/lib/analytics.ts`, `site/src/scripts/analytics-client.ts` and the tests in `site/tests/analytics.test.ts` (run `ADP_ANALYTICS_TEST_UNSUSPEND=1 npx vitest run tests/analytics.test.ts`), and against the "Phase 2.1 (WP13)" code notes above. A code fix is not proof the real tag behaves; that is item 2. |
| 2 | A real-tag check (Chromium and WebKit, synthetic data, collect requests aborted). Round 5 acceptance: synthetic value markers (search term, utm value, referrer value, fragment) are never sent; `q=(redacted)` and the mere presence of a query are allowed; blocking before consent, after reject and after withdrawal completes holds, except the accepted WebKit residual below | The log and JSON from `docs/design/phase-2.1/mac-real-tag-verification.md`, run on a Mac with the real `gtag.js` loaded. It must meet every PASS criterion there for both engines, with none NOT_EXECUTED. The one WebKit late `page_view` on pagehide after withdrawal is an accepted residual: the harness prints it as `ACCEPTED_RESIDUAL [webkit/real]` (counted apart from PASS, exit code unaffected), and only exactly one such `page_view` from the withdraw click or the next navigation qualifies. The sandbox result in `ga4-real-tag-verification.md` is NOT this evidence (real tag and WebKit not run). Also check DebugView or Realtime after the first real deploy ("How to verify" below). |
| 3 | An updated Privacy Notice in English and Japanese that matches the checked behaviour | `privacy` strings in `site/src/lib/i18n.ts` (EN and JA) read against the Mac check results and the GA4 settings in steps 3 to 11 above (retention period, signals off, no product links, data sharing). Anything the Mac check did not observe must not be stated as fact. Review by the person responsible for the notice. |
| 4 | A `CONSENT_VERSION` increase in `site/src/lib/analytics.ts` so that every earlier choice is asked again | `CONSENT_VERSION` is currently 4 (raised to 3 in Round 2 and to 4 in Round 5 because the notice now says query parameters may be sent, `q` is redacted and one queued hit may follow withdrawal in WebKit). Check in the diff and in git history that the value is higher than any value a visitor could hold now. If any behaviour change since then affects what visitors consented to, raise it again. |
| 5 | A recorded human decision | A dated record by the owner (a commit message, an issue, or a line in the evidence document) that lists items 1 to 4 and the GA4 steps above as done, with a link to the Mac log. |

Owner steps in order: (1) GA admin settings above (redact `q` and `utm_*`, Site search off or accepted, Google signals off, ads features off, data retention, data sharing, DPA); (2) record the decision (item 5); (3) only after explicit approval, flip `suspended` to `false` in `site/src/config/analytics-suspension.json` in a follow-up reviewed commit; (4) set the Repository Variable `PUBLIC_GA_MEASUREMENT_ID` (never commit the ID); (5) merge; (6) run `deploy-pages`; (7) post-deploy DebugView or Realtime check ("How to verify" below). Nothing in this guide changes the JSON.

Accepted residual: after withdrawal, WebKit may send one already-queued `page_view` on pagehide. It is accepted by the owner and reported by the harness as `ACCEPTED_RESIDUAL`, never as PASS.

Re-enable procedure (all required, in order):

1. Owner completes the admin steps above.
2. Run the real-tag check on a Mac, following `docs/design/phase-2.1/mac-real-tag-verification.md` (Chromium and WebKit, `ADP_TAG=real`, collect requests aborted, synthetic data, dummy ID), and keep the log. All checks must be PASS, with none NOT_EXECUTED.
3. A human records the decision (see the decision table) and sets `suspended` to `false` in `site/src/config/analytics-suspension.json`.
4. Set `PUBLIC_GA_MEASUREMENT_ID`, deploy, and run "How to verify" below.

## How to verify (after the first official build, by a human)

1. Open the deployed site in a fresh browser profile. In the network tab confirm there is no request to `google*` hosts before you click Accept.
2. Click Accept. Confirm `gtag/js?id=G-...` loads, cookies `_ga` and `_ga_<id>` appear, and one `page_view` request goes out with a path-only `dl` value.
3. In GA4 Admin > DebugView (add `debug_mode` through the Google Analytics Debugger extension) or Reports > Realtime, confirm `page_view` with the `adp_*` parameters, then click an official-source link and a Discussions link and confirm the two custom events.
4. Withdraw on the Privacy page. Confirm the `_ga*` cookies disappear and later navigation sends no new requests.
5. Search for something (`/updates/?q=test`) and confirm the typed term appears in no `dl`, `dr` or `ep.*` value (a `q` key with the value `(redacted)` is acceptable), and that the requests to Google carry no Referer header.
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
