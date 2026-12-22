# Phase 2.1: real Google tag check on a Mac (Chromium and WebKit)

Purpose: run the existing harness `site/tests/browser/analytics-privacy.playwright.mjs` in `ADP_TAG=real` mode on a machine that can reach `www.googletagmanager.com`. The real `gtag.js` is loaded. Every other request that leaves the page is aborted by Playwright before it is sent. No data reaches Google. A real Measurement ID is NOT needed: the build uses the dummy ID `G-XXXXXXXXXX`.

Prepared in the Linux sandbox, where this could not run (googletagmanager.com returned 403, WebKit was unavailable). The first Mac run (HEAD aeb4e495) found the preview build problem fixed in step 2, the WebKit withdrawal attribution logging described in step 6, and the NOT_EXECUTED labelling now limited to scenarios that need the real tag.

## What is aborted (read from the script)

In real mode the context route handler (`session()` in the script) does this for every request that is not `localhost`, `127.0.0.1`, `data:` or `blob:`:

| Request | Handling |
| --- | --- |
| `https://www.googletagmanager.com/gtag/js` (the loader) | fetched from the network, status recorded, fulfilled to the page. This is the only request that leaves the machine. |
| `/g/collect` on `*.google-analytics.com` (including `region1.` style hosts), `www.google.com/g/collect`, `analytics.google.com`, `*.doubleclick.net` | aborted, recorded as a collect request |
| `www.googletagmanager.com/td` and `/a` beacons | aborted, recorded as a beacon (counted by the "0 requests" checks) |
| any other Google host (`googleadservices.com` and others in the host list) and every other host | aborted |

The loader request itself carries only the dummy ID in its query string. It is a GET for a script and sends no page data in the URL.

## 1. Get the branch and install

```bash
git clone https://github.com/nobu-13/agentic-dev-pulse.git
cd agentic-dev-pulse
git fetch origin feat/phase-2.1-ga4-harness-nav
git checkout feat/phase-2.1-ga4-harness-nav
cd site
npm ci
```

Install Playwright without changing `package.json` or the lock file. The version below is the one used in the sandbox (`playwright@1.66.1`).

```bash
npm i --no-save playwright@1.66.1
npx playwright install chromium webkit
git status --short   # must show no change to package.json or package-lock.json
```

If `git status` shows a change to either file, run `git checkout -- package.json package-lock.json` and use `npm i --no-save` again.

## 2. Build three variants with the dummy ID

Run from `agentic-dev-pulse/site`, in macOS zsh (bash works too). Use one terminal window for steps 2 to 5. Only two harmless variables are exported (`W`, telemetry). Every build gets its own variables on the command line, so nothing leaks from one build into another. This matters: the preview build (C) must run WITHOUT `ADP_REQUIRE_PUBLISHED` (it conflicts with `ADP_PREVIEW_DEPLOY=1`) and with the synthetic data `preview-data/synthetic-v1`, not the production data. A global `export ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data` made the preview build fail on the first Mac run.

`ADP_ANALYTICS_TEST_UNSUSPEND`, `ADP_ANALYTICS_TEST_BUILD` and `ADP_OUT_DIR` are the test-only override: the JSON file `src/config/analytics-suspension.json` stays `suspended: true`. The three builds are: A analytics on, B analytics off (no ID), C preview deployment (ID present, `ADP_PREVIEW_DEPLOY=1`, must stay off).

Stop at the first failing command. Each build is followed by an exit code check and an `index.html` check. If a check prints `FAILED`, do not continue: send the output back.

```bash
export ASTRO_TELEMETRY_DISABLED=1
export W=/tmp/adp-real
# harness variables from earlier runs must not be set
unset ADP_CHROMIUM ADP_WEBKIT ADP_NEGATIVE_CONTROL ADP_CHROMIUM_ARGS ADP_TAG ADP_ENGINES ADP_BASE_URL ADP_BASE_URL_NOID ADP_BASE_URL_PREVIEW ADP_RESULTS ADP_SHOTS
rm -rf "$W"; mkdir -p "$W/main" "$W/noid" "$W/prev"

# A: analytics on (dummy ID), production-like data
env ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
  ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1 \
  PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_OUT_DIR="$W/main/dist" npm run build
rc=$?; echo "build A exit code: $rc"; [ "$rc" -eq 0 ] && test -f "$W/main/dist/index.html" && echo "build A OK" || echo "build A FAILED"

# B: no measurement ID
env ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
  ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1 \
  ADP_OUT_DIR="$W/noid/dist" npm run build
rc=$?; echo "build B exit code: $rc"; [ "$rc" -eq 0 ] && test -f "$W/noid/dist/index.html" && echo "build B OK" || echo "build B FAILED"

# C: preview deployment with the ID. No ADP_REQUIRE_PUBLISHED (unset with -u), synthetic data.
env -u ADP_REQUIRE_PUBLISHED \
  ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io \
  ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1 \
  ADP_SITE_DATA=preview-data/synthetic-v1 \
  PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX \
  ADP_PREVIEW_DEPLOY=1 \
  ADP_OUT_DIR="$W/prev/dist" \
  npm run build
rc=$?; echo "build C exit code: $rc"; [ "$rc" -eq 0 ] && test -f "$W/prev/dist/index.html" && echo "build C OK" || echo "build C FAILED"
```

The three `build X OK` lines must all appear. Build C is the command that succeeded on the Mac, plus `ADP_BASE`, `ADP_SITE_URL` and the test override variables so that it is served under `/agentic-dev-pulse/` like A and B. If C is rejected, send the message back.

Link the output under the Pages-like path and check what the builds contain: build A must contain `adp-analytics.js`, B and C must not.

```bash
for v in main noid prev; do mkdir -p "$W/$v/root" && ln -s "$W/$v/dist" "$W/$v/root/agentic-dev-pulse"; done
test -f "$W/main/dist/adp-analytics.js" && echo "A has adp-analytics.js: OK" || echo "A has adp-analytics.js: FAILED"
test ! -e "$W/noid/dist/adp-analytics.js" && test ! -e "$W/prev/dist/adp-analytics.js" && echo "B and C have no adp-analytics.js: OK" || echo "B and C have no adp-analytics.js: FAILED"
```

## 3. Serve and check HTTP 200

```bash
python3 tests/browser/pages_like_server.py "$W/main/root" 4420 &
python3 tests/browser/pages_like_server.py "$W/noid/root" 4421 &
python3 tests/browser/pages_like_server.py "$W/prev/root" 4422 &
sleep 2
for port in 4420 4421 4422; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$port/agentic-dev-pulse/")
  echo "port $port: HTTP $code"
done
```

All three must print `HTTP 200`. If any other code appears, stop (do not run the browser script); `pkill -f pages_like_server.py` and look at the server output.

## 4. Run the harness in real-tag mode

Still in `site`, same shell.

```bash
env ADP_TAG=real ADP_ENGINES=chromium,webkit \
ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ \
ADP_BASE_URL_NOID=http://localhost:4421/agentic-dev-pulse/ \
ADP_BASE_URL_PREVIEW=http://localhost:4422/agentic-dev-pulse/ \
ADP_RESULTS=$W/ga4-real.json \
node tests/browser/analytics-privacy.playwright.mjs > $W/ga4-real.log 2>&1
echo "exit code: $?"
cat $W/ga4-real.log
```

Notes:

- `ADP_CHROMIUM`, `ADP_WEBKIT`, `ADP_NEGATIVE_CONTROL` and `ADP_CHROMIUM_ARGS` must be unset (step 2 unsets them) so Playwright uses the browsers installed in step 1. `HOME` is writable on a Mac, so no override is needed.
- The exit code is 0 only when nothing failed and every real-tag check was executed. It is 1 when a check failed. It is 2 when nothing failed but some check was NOT_EXECUTED or no real-tag check passed.
- The run takes a few minutes (several fixed waits of 3 to 5 seconds per scenario and engine).

## 5. Optional: astro dev check (analytics must be off)

`astro dev` must never load Google. Dev mode disables analytics in `decideAnalytics` ("development mode"), even with an ID, and even with the test override that unsuspends the build (the `ADP_ANALYTICS_TEST_*` variables in the command below provide that override). Run it in the same terminal after the harness has finished. The dev server keeps the terminal busy; stop it with Ctrl-C. The shared variables are not exported any more, so they are given on the command line.

```bash
env ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1 ADP_BASE=/agentic-dev-pulse/ ADP_SITE_DATA=../data/site-data PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_OUT_DIR="$W/dev-dist" npm run dev -- --port 4330
```

Open `http://localhost:4330/agentic-dev-pulse/` in Chrome with DevTools, Network tab, filter `google`. Reload with a cleared `localStorage`. PASS: zero requests to any Google host, no consent bar (`#adp-consent` absent), the page works. Stop the dev server with Ctrl-C.

## 6. Read the result

Each line starts with a status.

| Status | Meaning |
| --- | --- |
| `PASS [engine/real] ...` on a scenario that needs the real tag (collect content, referrer, duplicates, search, withdrawal) | observed with a real `gtag.js` (status 200) received in that scenario's session. Counted as real-tag PASS. |
| `PASS [engine/real] ...` on a scenario whose expected outcome is that no tag loads (0 Google requests before consent, after reject, consent bar, button styles, non-modal, links, builds without a tag) | an ordinary observation on the real build. The absence of the loader is the expectation. Counted as no-tag-expected PASS, not as real-tag PASS. |
| `FAIL ...` | a check failed. The exit code is 1. This is a finding to send back, not noise. |
| `NOT_EXECUTED ...` | the check did not run or proves nothing: the engine is missing, the base URL was not given, or `NO_TAG_LOADED` (the real loader did not return 200 in that scenario's session) |
| lines without `[engine/tag]` | always run on the local stub tag, never evidence about the real tag. In real mode they print `NOT_EXECUTED [stub/NO_TAG_LOADED]` and are counted as stub-only. |

Read the per-line labels, then the count line at the end of the log:

`real tag counts: real-tag PASS=<n>, no-tag-expected PASS=<n>, stub-only (not real tag)=<n>, NOT_EXECUTED=<n>, FAIL=<n>`

The withdrawal line lists every collect request with a sequence number, the harness action that was running, the page, and whether it was initiated before or after the withdrawal click completed. The check fails only when a request was initiated after the withdrawal completed.

Summary commands (Node is installed already, no `jq` needed):

```bash
grep -E "^(FAIL|NOT_EXECUTED)" "$W/ga4-real.log" | grep -v "\[stub/NO_TAG_LOADED\]"   # should print nothing
grep "^real tag counts" "$W/ga4-real.log"
grep "real gtag.js loaded" $W/ga4-real.log                                           # must say = true
node -e 'const r=require(process.env.W+"/ga4-real.json");const c={};for(const f of r.flow){const k=f.engine+" "+f.status;c[k]=(c[k]||0)+1}console.table(c);console.log("failed:",r.results.filter(x=>!x.ok).length)'
```

(`W` is exported in step 2. In a new terminal run `export W=/tmp/adp-real` first.)

## 7. PASS criteria

All of these, for both `chromium` and `webkit`:

1. The log line `real tag mode: real gtag.js loaded (status 200) in this run = true` appears, and no line contains `NO_TAG_LOADED` except the `[stub/NO_TAG_LOADED]` lines at the top (stub-only, not counted as real-tag PASS).
2. `0 Google requests before consent` PASS (rich URL with query, utm, fragment, external referrer with query).
3. `0 Google requests after reject, reload and navigation` PASS.
4. `one page_view per destination, no duplicate` PASS (exactly one `page_view` after Accept).
5. `no query, utm, fragment or referrer query in any collect request` PASS (Round 5: no synthetic value marker in any param, URL path, Referer or POST body; a bare `q=` key, `utm_` key or `q=(redacted)` is informational and does not fail; `ga4-real.json` shows each collect with `dl` and `dr`).
6. `0 collect requests after withdrawal` PASS, or for webkit only `ACCEPTED_RESIDUAL [webkit/real]` (Round 5: exactly one `page_view` collect initiated by `withdraw-click` or `after-withdraw-navigate-updates`; counted apart from PASS, does not raise FAIL; any other shape stays FAIL), and `0 collect requests when withdrawn immediately after accepting` PASS (counts include `googletagmanager.com/td` and `/a` beacons).
7. Both `0 Google requests and no consent bar, build without measurement ID` and `0 Google requests and no consent bar, preview deployment build with ID` PASS.
8. `search still works with analytics accepted` and `search term never reaches a collect request` PASS.
9. `Google requests carry no Referer beyond the origin` PASS.
10. The count line shows `NOT_EXECUTED=0` and `FAIL=0` (`ACCEPTED_RESIDUAL=1` is allowed for webkit only) (real-tag PASS greater than 0), the log ends with `no failures; every real-tag check was executed`, and the exit code is 0.
11. Step 5 (astro dev) shows zero Google requests and no consent bar.

If every item holds, the "real-tag check" item of `reenable_requires` can be recorded as met for that machine and date. One engine PASS with the other NOT_EXECUTED is not enough. If a check FAILs, keep `suspended: true` and send `ga4-real.log` and `ga4-real.json` back.

## Re-run after Round 2 fix (reuse existing install, servers)

Use this instead of steps 1 to 3 when `$W` (`/tmp/adp-real`), the npm install, Playwright and the three servers from the first run still exist. Round 2 changed the client bundle (`withdraw()` no longer pushes a denied consent update) and the Privacy Notice text and `CONSENT_VERSION`. Only build A (analytics on, `$W/main/dist`) contains `adp-analytics.js`, so only A must be rebuilt. B has no analytics and C is a preview build without `adp-analytics.js`, so neither needs a rebuild. Do not wipe `$W`: `$W/main/root/agentic-dev-pulse` is a symlink to `$W/main/dist`, and the server on port 4420 keeps serving it.

```bash
cd agentic-dev-pulse
git fetch origin feat/phase-2.1-ga4-harness-nav
git checkout feat/phase-2.1-ga4-harness-nav
git pull --ff-only origin feat/phase-2.1-ga4-harness-nav
git log --oneline -3
cd site
export ASTRO_TELEMETRY_DISABLED=1
export W=/tmp/adp-real
unset ADP_CHROMIUM ADP_WEBKIT ADP_NEGATIVE_CONTROL ADP_CHROMIUM_ARGS ADP_TAG ADP_ENGINES ADP_BASE_URL ADP_BASE_URL_NOID ADP_BASE_URL_PREVIEW ADP_RESULTS ADP_SHOTS

# rebuild A only (same command as step 2)
env ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data \
  ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1 \
  PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_OUT_DIR="$W/main/dist" npm run build
rc=$?; echo "build A exit code: $rc"; [ "$rc" -eq 0 ] && test -f "$W/main/dist/index.html" && echo "build A OK" || echo "build A FAILED"
test -f "$W/main/dist/adp-analytics.js" && echo "A has adp-analytics.js: OK" || echo "A has adp-analytics.js: FAILED"
# optional hint only (the bundle is minified): not a pass gate
grep -c 'analytics_storage:"denied"' "$W/main/dist/adp-analytics.js"

for port in 4420 4421 4422; do
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:$port/agentic-dev-pulse/")
  echo "port $port: HTTP $code"
done
```

The `grep -c` line is a hint only because the bundle is minified. It is not a pass gate: the result is decided only by the harness log (the webkit `0 collect requests after withdrawal` line, no hits and no `_ga` cookie rewrites after withdrawal). All three ports must print `HTTP 200`. If any port is not 200, or the servers were stopped (`pkill -f pages_like_server.py` first), recreate the symlinks if `$W` was removed (step 2) and start the servers again with the step 3 commands. Then run the step 4 harness command with a new result path and send back the log:

```bash
env ADP_TAG=real ADP_ENGINES=chromium,webkit \
ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ \
ADP_BASE_URL_NOID=http://localhost:4421/agentic-dev-pulse/ \
ADP_BASE_URL_PREVIEW=http://localhost:4422/agentic-dev-pulse/ \
ADP_RESULTS=$W/ga4-real-r2.json \
node tests/browser/analytics-privacy.playwright.mjs > $W/ga4-real-r2.log 2>&1
echo "exit code: $?"
cat $W/ga4-real-r2.log
```

Send back `$W/ga4-real-r2.log` (and `$W/ga4-real-r2.json`). The PASS criteria in step 7 are unchanged. The result of this fix is UNVERIFIED until this log shows `0 collect requests after withdrawal` PASS for webkit.

## Re-run after Round 4 (reuse existing install, servers)

Round 4 changed the client bundle (reload on withdrawal) and the harness fixtures (stored consent now uses the product `CONSENT_VERSION`). Only main build A (`$W/main/dist`) must be rebuilt. Builds B and C and the three servers are reused. Use the "Re-run after Round 2 fix" commands up to and including the rebuild of A, the `adp-analytics.js` hint and the three HTTP checks (all three ports must print `HTTP 200`), then run:

```bash
unset ADP_CHROMIUM ADP_WEBKIT ADP_NEGATIVE_CONTROL ADP_CHROMIUM_ARGS
env ADP_TAG=real ADP_ENGINES=chromium,webkit \
ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ \
ADP_BASE_URL_NOID=http://localhost:4421/agentic-dev-pulse/ \
ADP_BASE_URL_PREVIEW=http://localhost:4422/agentic-dev-pulse/ \
ADP_RESULTS=$W/ga4-real-r4.json \
node tests/browser/analytics-privacy.playwright.mjs > $W/ga4-real-r4.log 2>&1
echo "exit code: $?"
cat $W/ga4-real-r4.log
```

Send back `$W/ga4-real-r4.log` and `$W/ga4-real-r4.json`. The four stub checks that printed NOT_EXECUTED with `leaking requests=0` in Round 3, and the two loader/collect checks, should be PASS after the fixture fix. If the webkit `0 collect requests after withdrawal` check still FAILs, stop development: the owner decides on publishing the Community site with GA4 suspended (see `ga4-real-tag-verification.md`, Round 3 and 4). The result of the reload is UNVERIFIED until this log exists.

## Re-run after Round 5 (acceptance change)

Round 5 changed the harness predicate and the product (`CONSENT_VERSION` 4, Privacy Notice text). Rebuild main build A as in the Round 4 recipe, reuse B, C and the servers, then run:

```bash
unset ADP_CHROMIUM ADP_WEBKIT ADP_NEGATIVE_CONTROL ADP_CHROMIUM_ARGS
env ADP_TAG=real ADP_ENGINES=chromium,webkit \
ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ \
ADP_BASE_URL_NOID=http://localhost:4421/agentic-dev-pulse/ \
ADP_BASE_URL_PREVIEW=http://localhost:4422/agentic-dev-pulse/ \
ADP_RESULTS=$W/ga4-real-r5.json \
node tests/browser/analytics-privacy.playwright.mjs > $W/ga4-real-r5.log 2>&1
echo "exit code: $?"
cat $W/ga4-real-r5.log
```

Send back `$W/ga4-real-r5.log` and `$W/ga4-real-r5.json`. The PASS criteria in step 7 apply with the Round 5 wording. This run was NOT executed in the sandbox (no browser, `googletagmanager.com` blocked).

## 8. Clean up

```bash
pkill -f pages_like_server.py
rm -rf /tmp/adp-real
unset W
cd .. && git status --short   # only untracked/ignored output expected, no tracked changes
```

Sharing the log is safe: only synthetic strings are used and no request body leaves the machine.
