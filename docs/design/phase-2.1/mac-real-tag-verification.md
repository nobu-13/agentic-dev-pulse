# Phase 2.1: real Google tag check on a Mac (Chromium and WebKit)

Purpose: run the existing harness `site/tests/browser/analytics-privacy.playwright.mjs` in `ADP_TAG=real` mode on a machine that can reach `www.googletagmanager.com`. The real `gtag.js` is loaded. Every other request that leaves the page is aborted by Playwright before it is sent. No data reaches Google. A real Measurement ID is NOT needed: the build uses the dummy ID `G-XXXXXXXXXX`.

Prepared in the Linux sandbox, where this could not run (googletagmanager.com returned 403, WebKit was unavailable). Nothing below has been run on a Mac yet. Treat the first run as the test of this runbook.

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

Run from `agentic-dev-pulse/site`. The commands work in bash and in the macOS default zsh. Use one terminal window for steps 2 to 5 (they rely on exported variables). `ADP_ANALYTICS_TEST_UNSUSPEND`, `ADP_ANALYTICS_TEST_BUILD` and `ADP_OUT_DIR` are the test-only override: the JSON file `src/config/analytics-suspension.json` stays `suspended: true`. The three builds are: analytics on, analytics off (no ID), and a preview deployment (ID present, `ADP_PREVIEW_DEPLOY=1`, must stay off).

```bash
export ASTRO_TELEMETRY_DISABLED=1
export W=/tmp/adp-real
rm -rf "$W"; mkdir -p "$W/main" "$W/noid" "$W/prev"
export ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://nobu-13.github.io ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data
export ADP_ANALYTICS_TEST_UNSUSPEND=1 ADP_ANALYTICS_TEST_BUILD=1

# A: analytics on (dummy ID)
PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_OUT_DIR=$W/main/dist npm run build
# B: no measurement ID
ADP_OUT_DIR=$W/noid/dist npm run build
# C: preview deployment with the ID
PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_PREVIEW_DEPLOY=1 ADP_OUT_DIR=$W/prev/dist npm run build

# the site is served under /agentic-dev-pulse/, like GitHub Pages
for v in main noid prev; do mkdir -p $W/$v/root && ln -s $W/$v/dist $W/$v/root/agentic-dev-pulse; done
```

Check the builds before going on: build A must contain `adp-analytics.js`, B and C must not.

```bash
ls $W/main/dist/adp-analytics.js
ls $W/noid/dist/adp-analytics.js $W/prev/dist/adp-analytics.js   # both must say "No such file"
```

## 3. Serve

```bash
python3 tests/browser/pages_like_server.py $W/main/root 4420 &
python3 tests/browser/pages_like_server.py $W/noid/root 4421 &
python3 tests/browser/pages_like_server.py $W/prev/root 4422 &
sleep 1
curl -sI http://localhost:4420/agentic-dev-pulse/ | head -1   # HTTP/1.0 200 OK
```

## 4. Run the harness in real-tag mode

Still in `site`, same shell.

```bash
ADP_TAG=real ADP_ENGINES=chromium,webkit \
ADP_BASE_URL=http://localhost:4420/agentic-dev-pulse/ \
ADP_BASE_URL_NOID=http://localhost:4421/agentic-dev-pulse/ \
ADP_BASE_URL_PREVIEW=http://localhost:4422/agentic-dev-pulse/ \
ADP_RESULTS=$W/ga4-real.json \
node tests/browser/analytics-privacy.playwright.mjs > $W/ga4-real.log 2>&1
echo "exit code: $?"
cat $W/ga4-real.log
```

Notes:

- Leave `ADP_CHROMIUM` and `ADP_WEBKIT` unset so Playwright uses the browsers installed in step 1. `HOME` is writable on a Mac, so no override is needed.
- Do not set `ADP_NEGATIVE_CONTROL` or `ADP_CHROMIUM_ARGS`.
- The run takes a few minutes (several fixed waits of 3 to 5 seconds per scenario and engine).

## 5. Optional: astro dev check (analytics must be off)

`astro dev` must never load Google. Dev mode disables analytics in `decideAnalytics` ("development mode"), even with an ID, and even with the test override that unsuspends the build (the variables exported in step 2 provide that override). Run it in the same terminal after the harness has finished. The dev server keeps the terminal busy; stop it with Ctrl-C.

```bash
PUBLIC_GA_MEASUREMENT_ID=G-XXXXXXXXXX ADP_OUT_DIR=$W/dev-dist npm run dev -- --port 4330
```

Open `http://localhost:4330/agentic-dev-pulse/` in Chrome with DevTools, Network tab, filter `google`. Reload with a cleared `localStorage`. PASS: zero requests to any Google host, no consent bar (`#adp-consent` absent), the page works. Stop the dev server with Ctrl-C.

## 6. Read the result

Each line starts with a status.

| Status | Meaning |
| --- | --- |
| `PASS [engine/real] ...` | observed on that engine with a real `gtag.js` (status 200) loaded in this run |
| `FAIL ...` | a check failed. The exit code is 1. This is a finding to send back, not noise. |
| `NOT_EXECUTED ...` | the check did not run or proves nothing: the engine is missing, the base URL was not given, or `NO_TAG_LOADED` (the real loader was not fetched, so no line is evidence about the real tag) |
| lines without `[engine/tag]` | always run on the local stub tag, never evidence about the real tag. In real mode they print `NOT_EXECUTED [stub/NO_TAG_LOADED]`. |

Summary commands (Node is installed already, no `jq` needed):

```bash
grep -E "^(FAIL|NOT_EXECUTED)" $W/ga4-real.log | grep -v "\[stub/NO_TAG_LOADED\]"   # should print nothing
grep "real gtag.js loaded" $W/ga4-real.log                                           # must say = true
node -e 'const r=require(process.env.W+"/ga4-real.json");const c={};for(const f of r.flow){const k=f.engine+" "+f.status;c[k]=(c[k]||0)+1}console.table(c);console.log("failed:",r.results.filter(x=>!x.ok).length)'
```

(`W` is exported in step 2. In a new terminal run `export W=/tmp/adp-real` first.)

## 7. PASS criteria

All of these, for both `chromium` and `webkit`:

1. The log line `real tag mode: real gtag.js loaded (status 200) in this run = true` appears, and no line contains `NO_TAG_LOADED` except the `[stub/NO_TAG_LOADED]` lines at the top.
2. `0 Google requests before consent` PASS (rich URL with query, utm, fragment, external referrer with query).
3. `0 Google requests after reject, reload and navigation` PASS.
4. `one page_view per destination, no duplicate` PASS (exactly one `page_view` after Accept).
5. `no query, utm, fragment or referrer query in any collect request` PASS (0 hits in `dl` and `dr`; `ga4-real.json` shows each collect with `dl` and `dr`).
6. `0 collect requests after withdrawal` and `0 collect requests when withdrawn immediately after accepting` PASS (counts include `googletagmanager.com/td` and `/a` beacons).
7. Both `0 Google requests and no consent bar, build without measurement ID` and `0 Google requests and no consent bar, preview deployment build with ID` PASS.
8. `search still works with analytics accepted` and `search term never reaches a collect request` PASS.
9. `Google requests carry no Referer beyond the origin` PASS.
10. Final line `N passed, 0 failed` (not the `NO_TAG_LOADED` variant) and exit code 0.
11. Step 5 (astro dev) shows zero Google requests and no consent bar.

If every item holds, the "real-tag check" item of `reenable_requires` can be recorded as met for that machine and date. One engine PASS with the other NOT_EXECUTED is not enough. If a check FAILs, keep `suspended: true` and send `ga4-real.log` and `ga4-real.json` back.

## 8. Clean up

```bash
pkill -f pages_like_server.py
rm -rf /tmp/adp-real
cd .. && git status --short   # only untracked/ignored output expected, no tracked changes
```

Sharing the log is safe: only synthetic strings are used and no request body leaves the machine.
