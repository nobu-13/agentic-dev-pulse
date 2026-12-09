# UI browser check (reproduction steps)

Status: EXECUTED for the final polish (535 checks passed, 0 failed; log `docs/design/phase-1/ui-redesign/browser-run-final-polish.txt`; chrome-headless-shell 151.0.7922.10, Linux). The paragraph below describes the earlier redesign run and is kept as history. Safari, Firefox, real phones: NOT_EXECUTED.

Earlier status: EXECUTED for the dashboard redesign (FEAT-004). A headless Chromium (chrome-headless-shell 151.0.7922.10, Linux sandbox) ran `site/tests/browser/viewports.playwright.mjs`: 335 checks passed, 0 failed (log: `docs/design/phase-1/ui-redesign/browser-run.txt`, screenshots: `docs/design/phase-1/ui-redesign/screenshots/`, JPEG, top 2400 px of each page). The older sections below this one are history from before a browser was available and keep their NOT_EXECUTED labels. Desktop Safari, Firefox, real devices and macOS were NOT_EXECUTED.

## What the script checks (node, `playwright` library, no `package.json` change)

- Widths 360, 375, 768, 1024, 1440 in English and Japanese: no horizontal overflow and no console error on Overview, Latest Updates, Article Detail (analyzed record, and a TEMPLATE record), and Package Detail for every package in the registry (aidlc, kiro) and for a package without a definition (`zeta`, built from `tests/fixtures/many` with kiro renamed).
- The `many` fixture (long text, 12 records) at 360 px: no element wider than the viewport.
- Mobile menu: toggle visible at 360, 375 and 768, opens, shows nav items, Escape closes. Hidden at 1440. At 1440 the sidebar is 240 px wide and canvas and sidebar colors are #101014 and #19191F.
- Keyboard: first Tab stop is the skip link; the next focused controls show an outline or ring (375 and 1440).
- Language switch (EN to JA to EN) keeps the page for Overview, Latest Updates, Article Detail and Package Detail.
- Latest Updates filters: search with no match empties the list and shows the notice, the analysis state filter narrows the list, clearing restores it, the filter panel opens at 375.

## Final polish checks (added)

The script also runs these on the `final` build at 1440x900, 1440x1080 and 375x812 in EN and JA: no heading in the top bar and one h1 in main; Featured height (at most 300 px EN, 320 px JA at 1440); Latest updates heading and first row above y=900 at 1440x900; four stat cards; Quick Summary before Technical Analysis, Technical Analysis heading above y=900 at 1440, Quick Summary within the first phone screen; article section order; accordion opens with Enter and closes with Space; first group open on desktop, collapsed except UNKNOWN or security groups on phones; FACT / INFERENCE / UNKNOWN labels carry text; Kiro lineup is one row of five at 1440 and wraps on phones; AI-DLC has no lineup; source rows collapsed and open by keyboard; 44 px tap targets for menu, search and filter buttons; phone search opens from the icon and lands on `/updates/?q=`; global search from Overview, package and article pages; query kept by the language switch. On the `many` build: package filter, sort, Clear filters, back and forward restore, deep link with `page=99` clamped, period select by keyboard, By package total equals the result count. On the `zeta` build (package without definition): readable name, no lineup, updates listed, no overflow or console error.

Text contrast is a Vitest test: `cd site && npx vitest run tests/contrast.test.ts` (ratios in `docs/design/phase-1/ui-redesign/contrast-ratios.txt`).

In the sandbox (no `playwright install`, no network) use `export ADP_CHROMIUM=<path to chrome-headless-shell>`. Build with `ADP_OUT_DIR` pointing to a persistent folder (not a tmpfs). Add `ADP_SHOT_DIR=<dir>` to write screenshots (the script writes about 190 JPEGs; commit only a representative set).

## Run it

```
cd site && npm ci
npm i --no-save playwright && npx playwright install chromium     # package.json stays unchanged
export ASTRO_TELEMETRY_DISABLED=1
ADP_OUT_DIR=/tmp/adp/final ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build
ADP_OUT_DIR=/tmp/adp/tmpl  npm run build                       # default data (TEMPLATE records)
ADP_OUT_DIR=/tmp/adp/many  ADP_SITE_DATA=tests/fixtures/many npm run build
# for zeta: copy tests/fixtures/many to a temp dir, rename package kiro to zeta in index.json and in updates/*.json (record.package), build with that dir
```

Serve each output directory (for example `python3 -m http.server 4401` inside `/tmp/adp/final`; 4402 tmpl, 4403 many, 4404 zeta) and run:

```
ADP_SITES='final=http://localhost:4401/,tmpl=http://localhost:4402/,many=http://localhost:4403/,zeta=http://localhost:4404/' \
ADP_SHOT_DIR=../docs/design/phase-1/ui-redesign/screenshots node tests/browser/viewports.playwright.mjs
```

Optional variables: `ADP_CHROMIUM` (browser executable), `ADP_WIDTHS`, `ADP_NO_SHOTS=1`. A single site works too (`ADP_SITES=final=http://localhost:4321/` with `npm run preview`). Exit code 1 means a check failed.

## Human acceptance steps for the new UI

Use the macOS commands in the section "Acceptance check on your own machine" below (steps 1 to 4). The page list is now: `/`, `/updates/`, `/updates/aidlc-release-v2.11.5/`, `/updates/aidlc-release-v2.11.4/`, `/packages/aidlc/`, `/packages/kiro/`, each also under `/ja/`, plus `/about/`, `/privacy/`, `/corrections/`. At 360, 375, 768, 1024 and 1440 px check by eye:

- [ ] Overview: four summary tiles, featured update, package status, community and information source status; no horizontal scroll.
- [ ] Latest Updates: search and filters narrow the list, Filters button on narrow screens, Clear filters, count text, pager only when more than 10 items.
- [ ] Article Detail: analysis labels, FACT / INFERENCE / UNKNOWN as text, evidence locators, table of contents (side navigation on desktop, details block on mobile), giscus disabled text.
- [ ] Package Detail: status pill, latest updates, release timeline, lineup, completeness and sources when data exists.
- [ ] Mobile menu opens, closes with the X button and Escape, links work. Tab key shows a visible focus ring everywhere.
- [ ] EN/JA switch keeps the page.

Record the outcome with date, browser, version and commit SHA, or leave NOT_EXECUTED. Nothing here publishes, approves or enables anything.

## History: run on a local machine (old test file)

Superseded by "Run it" above; the test file is no longer a @playwright/test spec.

1. `cd site && npm ci`
2. `npm i --no-save @playwright/test && npx playwright install chromium` (no change to `package.json`).
3. Build against local preview data: `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run build` (the final content refinement preview; the content quality preview `docs/evidence/phase-1/content-quality/aidlc-final/site-data` is kept as history; without `ADP_SITE_DATA` the default input is an older evidence preview; the detail path `updates/aidlc-release-v2.11.5/` must exist in it, otherwise change `PAGES` in the test).
4. `npm run preview` in one terminal (serves `http://localhost:4321/`).
5. In another terminal: `ADP_BASE_URL=http://localhost:4321/ npx playwright test tests/browser/viewports.playwright.mjs`.

## Manual checklist for items the file does not cover

Check at 360, 375, 768 and 1440 px: no horizontal scroll. The test file covers overflow and the three label kinds only. A human checks these by eye:

- Filters on the home page (package, analysis state) narrow the list and can be cleared.
- The ja/en switch keeps the current page (home and detail) and translates labels.
- Article detail shows the FACT / INFERENCE / UNKNOWN sections and the AI label (model UNKNOWN, facts not human verified).
- Analysis result states (analyzed, not analyzed, template) show distinct badges.
- Related items link to existing pages.

Record the outcome as VERIFIED with date, browser version and commit SHA, or leave NOT_EXECUTED.

## Acceptance check on your own machine (macOS Terminal, copy and paste)

Purpose: a human looks at the latest AI-DLC preview (v2.11.5 and v2.11.4, the final refinement data, `local_dry_run` true, not published) in a desktop browser. Nothing here publishes anything, enables GitHub Pages, Discussions or giscus, or approves anything. **The agent could not run any browser viewport test in its Linux sandbox (Chromium is not available and the download was not retried): browser viewport checks are NOT_EXECUTED by the agent.** Every command below was run in the Linux sandbox except where marked "not run" (see "What the agent ran").

Data used: `docs/evidence/phase-1/final-refinement/aidlc-final/site-data`. Older previews stay in git as history (content quality run 3, operational readiness); do not use them for this check.

### 1. Prerequisites (once)

```
git --version
node -v
npm -v
```

- Node: `site/package.json` says `"engines": {"node": ">=20"}`, CI uses Node 22 (`.github/workflows/build.yml`). Use **Node 22**. Astro 5.18.2 needs a current Node, so older than 20 will not work.
- If `node -v` is missing or older than 20, pick one: `brew install node@22` (then follow the PATH line Homebrew prints, open a new Terminal tab, check `node -v`), or with nvm `nvm install 22 && nvm use 22`.
- If `git` is missing, macOS offers to install the Command Line Tools; accept and rerun.
- Python 3 is only needed for step 6 (`publish-check`). The agent used Python 3.11; other versions are UNKNOWN.

### 2. Get the latest branch

First time (clone over https; no SSH key and no login needed for a public repository; if the repository is private Git asks for your GitHub credentials):

```
mkdir -p ~/work && cd ~/work
git clone --branch feat/phase1-autonomous-mvp https://github.com/nobu-13/agentic-dev-pulse.git
cd agentic-dev-pulse
```

You already have a clone:

```
cd ~/work/agentic-dev-pulse
git status --short
git fetch origin
git checkout feat/phase1-autonomous-mvp
git pull --ff-only origin feat/phase1-autonomous-mvp
```

`git status --short` should print nothing. If it prints files, stop, and use a fresh clone in another folder instead of changing your working copy.

Print the commit and compare it with the SHA in the body of PR #16 (the final HEAD is only known after the last commit; this file cannot contain it):

```
git rev-parse HEAD
git log --oneline -5
```

If the SHA differs from the PR body, run `git fetch origin` and `git pull --ff-only origin feat/phase1-autonomous-mvp` again. Write the SHA down: you record it with your results.

### 3. Install and build the preview

```
cd site
npm ci
ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run build
```

Expected: the last lines say `12 page(s) built` and `Complete!`. `ADP_SITE_DATA` is read by `site/src/lib/load.ts` and resolved relative to the directory where you run the command, which is `site/` here, so the path above starts with `../`. Without `ADP_SITE_DATA` the build reads an older default preview.

### 4. Open the preview

```
ASTRO_TELEMETRY_DISABLED=1 npm run preview
```

Open **http://localhost:4321/** in a browser (Safari, Chrome or Firefox). The default base path is `/` (`ADP_BASE` is unset; do not set it for this check, because it would move every URL under that path). If port 4321 is taken, Astro prints the port it used; open the URL it prints under `Local`.

Why `build` then `preview`: it serves the same static files that would be deployed, and the data is fixed at build time. `npm run dev` also works (same URL; set `ADP_SITE_DATA=...` in front of it exactly as in step 3 because dev reads the data too), but it is not the built output. Use `dev` only if you want to see changes immediately.

Stop the server with **Ctrl+C** in that Terminal window. Check that nothing is still listening: `lsof -i :4321` should print nothing. Do not expose the server to a network (do not add `--host`).

Page URLs (base `http://localhost:4321`): `/`, `/updates/aidlc-release-v2.11.5/`, `/updates/aidlc-release-v2.11.4/`, `/ja/`, `/ja/updates/aidlc-release-v2.11.5/`, `/ja/updates/aidlc-release-v2.11.4/`, `/about/`, `/privacy/`, `/corrections/`.

### 5. Browser checklist

Tick each box and write the result next to it. Leave a box unticked and write NOT_EXECUTED if you did not do it.

- [ ] **Top page** (`/`). Expect: heading "Latest updates"; the banner "Preview, not published, pending human review" at the top; two cards, "AIDLC v2.11.5 (stable)" and "AIDLC v2.11.4 (stable)"; "2 updates shown".
- [ ] **Package filter and list** (top page). Use Package (All, aidlc), Category (All only), Analysis (All, Analyzed by AI). Expect: choosing `aidlc` or `Analyzed by AI` still shows 2 updates (both records match); choosing All restores the list. The control must not break the page. (Only these values exist in this data, so the list cannot become shorter.)
- [ ] **AI-DLC v2.11.5 detail** (`/updates/aidlc-release-v2.11.5/`). Expect: title, version, a link "Open the official source" (GitHub release page), the preview banner, the AI notice ("This text was generated by an AI model", model UNKNOWN, "Facts have not been verified by a human").
- [ ] **AI-DLC v2.11.4 detail** (`/updates/aidlc-release-v2.11.4/`). Same expectations.
- [ ] **Quick Summary** (first section on each detail page, "Quick summary"; Japanese "クイックサマリー"). Expect 8 points. Each has a FACT, INFERENCE or UNKNOWN label, an action line (Action required / recommended / none) and "Details:" links that jump to the items below. Open two links per version and check the item says the same as the point. Specific points to read:
  - [ ] v2.11.5 point 3: `aidlc doctor` exit code 2 for `invalid-config`, otherwise 1 if a check failed, otherwise 0 ("as implemented in the code at this commit", not run).
  - [ ] v2.11.4 point 3: Copilot allow rule **and** the `--deny-tool` note (a deny of `shell(bun)` or `shell(aidlc)` no longer stops AI-DLC's commands; add `--deny-tool='shell(.aidlc/bin/aidlc-engine)'`; managed settings form).
  - [ ] v2.11.4 point 2: `guard_policy: off` for `infra` is shown as existing behavior since 2.11.0, not new.
- [ ] **Technical Analysis** (the sections below the quick summary: Specific changes, AWS developer impact, Use cases, How to use, Who this applies to, Constraints, Compatibility, Security, Unknowns). Expect: each item starts with a FACT, INFERENCE or UNKNOWN label as text. AWS developer impact items show their class (for example CONTEXTUAL_IMPACT) and, for an inference, the assumed context and what is unverified.
- [ ] **Evidence** (under each item). Expect: short quotes in a box and "Reference link" boxes with "Evidence rNN: CHANGELOG.md:Lnn-Lnn @<7-char commit>" (a quote box may show a section-line name instead of Lnn). v2.11.5 uses commit 30d674e, v2.11.4 uses 61fdb12.
- [ ] **ja/en switch** (link "日本語" in the header on an English page, "English" on a Japanese page). Expect: you stay on the same page type (home to home, detail to detail of the same version); headings and labels change language. Compare 3 claims (for example the quick summary points above) in both languages for the same meaning, conditions and certainty.
- [ ] **FACT / INFERENCE / UNKNOWN identification.** Expect: the legend near the top of the analysis explains the three labels; the label is readable without colour (text); an UNKNOWN item says what could not be determined.
- [ ] **Official source links.** Click 3 "Evidence" links per version. Expect: GitHub opens at `awslabs/aidlc-workflows/blob/<full commit SHA>/...#L...` (a commit-pinned permalink, not a branch) at the stated lines. Also check one doctor link in v2.11.5 (`core/tools/aidlc-doctor.ts`, lines 703-723) and the v2.11.4 Copilot lines (`CHANGELOG.md` L16 and L138).
- [ ] **Mobile view.** In Safari: Develop menu, Enter Responsive Design Mode (enable the Develop menu in Settings, Advanced). In Chrome: View, Developer, Developer Tools, then the device toolbar (Cmd+Shift+M), set the size to **360, 375, 768 and 1440** wide. At each width check the top page and one detail page. Expect: no horizontal scroll bar, text readable, header links and filters usable.
- [ ] **giscus disabled state.** At the bottom of each detail page the "Comments" section. Expect: the text "Comments are not enabled. When a maintainer turns them on, discussion for this update will use the key below. No external script is loaded." (Japanese: "コメントは有効ではありません。…") and a discussion key; no comment box and no request to giscus.app.
- [ ] **About, Privacy, Corrections** pages open in both languages.

Record the result for each box with the date, browser and version, and the commit SHA from step 2. This file does not record any approval.

### 6. Publication boundary check (the deploy path must refuse preview data)

Still in `site/`:

```
ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run build; echo "exit=$?"
```

Expected: the build fails, `exit=1`, with this message (followed by a stack trace you can ignore): `ADP_REQUIRE_PUBLISHED=1 but the site data is not positively published (preview_not_published alone is not accepted). Refusing to build:` and a list that includes `data directory is under docs/evidence`, `index.preview_not_published is not false`, `aidlc-release-v2.11.4: no human_review marker` and the same lines for v2.11.5. A refused build can leave `site/dist` incomplete, so run the step 3 build again before you start the preview again.

Then from the repository root:

```
cd ..
PYTHONPATH=src python3 -m adp.cli publish-check; echo "exit=$?"
```

Expected: `publish-check REJECTED NO_PUBLISHED_INDEX: site-data/index.json is missing (nothing is published)`, then `publish-check FAILED (1 problem(s))` and `exit=1`. This is the correct result: nothing is published.

### 7. Optional: repository tests

```
python3 -m pip install pytest   # only if pytest is missing
python3 -m pytest -q
cd site && HOME=/tmp ASTRO_TELEMETRY_DISABLED=1 npm test && npx astro check
```

Expected at the agent's last run: pytest all passed, vitest 93 passed, `astro check` 0 errors (see the final report for the counts and the tested SHA).

### What the agent ran for this procedure (Linux sandbox, Node v22.23.4, npm 11.4.2)

| Command | Result | Label |
|---|---|---|
| step 3 build exactly as written (`npm ci` not rerun; `node_modules` already present) | 12 pages built; `dist/` has `index.html`, `updates/aidlc-release-v2.11.{4,5}/index.html`, `ja/...` | VERIFIED |
| step 4 `npm run preview`, bounded to 25 s, checked with `curl` | `http://localhost:4321/` printed as `Local`; `/`, both detail pages, `/ja/` and a ja detail page returned HTTP 200; each detail page contained the Quick summary heading; the server was stopped by the time limit and no process or listener remained | VERIFIED |
| `ADP_SITE_DATA=... npm run dev`, bounded to 20 s, checked with `curl` | same URL `http://localhost:4321/`, HTTP 200 on three pages, stopped by the time limit, nothing left running | VERIFIED |
| step 6 refusal build exactly as written | refused, exit 1, message as above | VERIFIED |
| step 6 `publish-check` | `REJECTED NO_PUBLISHED_INDEX`, exit 1 | VERIFIED |
| Heading, option and link names in step 5 | read from the built HTML in `dist/` (static markup) | VERIFIED (markup only) |
| Cloning over https, `git fetch`/`pull`, nvm and brew commands, macOS Terminal, Safari/Chrome device mode, lsof | not run (the agent works in an existing clone in a Linux sandbox) | NOT_EXECUTED |
| Browser rendering and viewport widths 360, 375, 768, 1440; ja/en switch and filter behavior as clicked by a user; giscus display as rendered | no browser in the sandbox | NOT_EXECUTED |

### Optional: automated viewport test (Playwright)

This is the existing `site/tests/browser/viewports.playwright.mjs`. It downloads Chromium and installs a test library without changing `package.json`, so it is optional.

```
cd site
npm i --no-save @playwright/test && npx playwright install chromium
ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data ASTRO_TELEMETRY_DISABLED=1 npm run build
npm run preview
```

In a second Terminal window: `cd ~/work/agentic-dev-pulse/site && ADP_BASE_URL=http://localhost:4321/ npx playwright test tests/browser/viewports.playwright.mjs`. Stop the preview with Ctrl+C when done.

## Preview procedure with the final refinement data: result of the agent's run (final content refinement run B, 2026-12-09)

Commands (from `site/`, `HOME=/tmp ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/final-refinement/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data npm run build` | 12 pages built; both detail pages (English and Japanese) of v2.11.4 contain the Quick summary heading | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<that preview> npm run build` | refused, exit 1: "index.preview_not_published is not false", "aidlc-release-v2.11.4: no human_review marker" | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli publish-check` (repository root) | `REJECTED NO_PUBLISHED_INDEX` (nothing is published) | VERIFIED |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium is not available in this sandbox and the download was not retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above.

## History: preview procedure with the content quality data (content quality run 3, 2026-12-09)

The note below is kept as written. It refers to the content quality preview data (`docs/evidence/phase-1/content-quality/aidlc-final/site-data`), which the final refinement data above supersedes for review.

Commands (from `site/`, `HOME=/tmp ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/content-quality/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=../docs/evidence/phase-1/content-quality/aidlc-final/site-data npm run build` | 12 pages built | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<that preview> npm run build` | refused, exit 1: "index.preview_not_published is not false", "aidlc-release-v2.11.4: no human_review marker" | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli publish-check` (repository root) | `REJECTED NO_PUBLISHED_INDEX` (nothing is published) | VERIFIED |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium is not available in this sandbox and the download was not retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above.

## History: the earlier preview procedure (operational-readiness data, 2026-12-09)

The note below is kept as written. It refers to the earlier preview data (`docs/evidence/phase-1/operational-readiness/aidlc-final/site-data`), which the content quality data above supersedes for review.

### Preview procedure with the latest AI-DLC analysis: result of the agent's run (2026-12-09)

Commands (from `site/`, `ASTRO_TELEMETRY_DISABLED=1`), against `docs/evidence/phase-1/operational-readiness/aidlc-final/site-data`:

| Check | Result | Label |
|---|---|---|
| `ADP_SITE_DATA=<preview> npm run build` | 12 pages built (home, about, privacy, corrections, two detail pages, each in en and ja) | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=<preview> npm run build` | refused: detail is marked preview, detail has no human_review marker | VERIFIED |
| `ADP_REQUIRE_PUBLISHED=1 npm run build` (reads `../data/site-data`, which does not exist yet) | refused | VERIFIED |
| Built HTML check (grep of `dist/`): ja home and detail exist, home lists both releases, filter controls present, detail shows FACT, INFERENCE and UNKNOWN as text, link to `github.com/awslabs/aidlc-workflows`, link to the other release, preview banner, `viewport` meta, giscus block present but `data-giscus="disabled"` with no giscus script | all present | VERIFIED (static markup only) |
| Layout at 360, 375, 768, 1440 px; filter, ja/en switch and mobile readability as a user sees them | Chromium unavailable, no download was retried | NOT_EXECUTED |

Human steps for the NOT_EXECUTED row are the "Acceptance check on your own machine" section above. giscus, Discussions and Pages stay disabled (`site/src/config/community.ts`).

## Latest Updates URL state and Package Detail checks (WP5, WP6, WP8)

Run against the `many` fixture build (`ADP_SITE_DATA=tests/fixtures/many`) served on a local port:

- Global search: type a term in the top bar on Overview and press Enter. Expect `/updates/?q=<term>`, the term in the page search box and the filtered count.
- URL state: change Package, Period or Sort. The address gains `package`, `period`, `sort` (defaults are left out). Back and forward restore the previous filters. Opening `/updates/?q=foo&package=aidlc&page=2` restores the state (a page past the end is clamped).
- Language switch: the EN/JA link keeps the current query string.
- Package pages: Kiro shows the Product Lineup (one row at 1440, 2 columns with a full-width odd tile on a phone); AI-DLC and a package without definition show no lineup. Information Sources rows are compact and expand to the details; a granted permission reads "Permitted" and the details say "Collection not confirmed".
- Overflow: at 360, 375, 768, 1024 and 1440 (EN and JA) `document.documentElement.scrollWidth - innerWidth` must be 0 on Overview, Latest Updates, Article and Package pages.
- Inline text links (headings, breadcrumbs, locators) are not enlarged to 44px; buttons, summaries, language switch and list rows are.

## Preview run (SYNTHETIC preview under a Pages-like sub-path)

Status: EXECUTED in the sandbox (Chromium headless shell only, 938 checks, 0 failed; log `docs/design/phase-1/pages-preview/browser-run-preview.txt`; the existing final/tmpl/many/zeta builds still pass 535 checks, `browser-run-existing-sites.txt`). Safari, real phones: NOT_EXECUTED.

```
cd site
ADP_PREVIEW_DEPLOY=1 ADP_SITE_DATA=preview-data/synthetic-v1 ADP_BASE=/agentic-dev-pulse/preview/ ADP_SITE_URL=https://nobu-13.github.io \
  ADP_OUT_DIR=/path/gh-artifact-root/agentic-dev-pulse/preview npm run build
cd .. && python3 scripts/preview_artifact.py assemble --site-out /path/gh-artifact-root/agentic-dev-pulse/preview --out /path/gh-artifact-root/agentic-dev-pulse --base /agentic-dev-pulse/preview/
cd site && python3 tests/browser/pages_like_server.py /path/gh-artifact-root 4511 &     # unknown paths return the root 404.html like GitHub Pages
ADP_CHROMIUM=<chrome-headless-shell> ADP_SHOT_DIR=<dir> ADP_SITES='preview=http://localhost:4511/agentic-dev-pulse/preview/' node tests/browser/viewports.playwright.mjs
```

The `preview` key runs only the preview checks at 360, 375, 390, 430, 768, 1024 and 1440 in EN and JA (overflow, console errors, responses with status 400 or more, banner, noindex, internal anchors, deep links, reload, search, language switch, 404, artifact root notice).
