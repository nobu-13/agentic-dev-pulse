# Pages preview deployment: final report

Status: PREPARED, NOT DEPLOYED. No workflow was run, no setting was changed, nothing was pushed.

## 1. Preview method

The SYNTHETIC data set (`site/preview-data/synthetic-v1`) is built with `ADP_PREVIEW_DEPLOY=1`, base `/agentic-dev-pulse/preview/`, and assembled by `scripts/preview_artifact.py` into a Pages artifact (`preview/`, noindex root notice, `robots.txt`, `404.html`, `.nojekyll`). The manual workflow `.github/workflows/deploy-preview-pages.yml` deploys it from the preview branch `feat/phase1-autonomous-mvp` only (exact-ref condition; it needs an inert stub on `main` to be dispatchable, see the runbook). Details: `docs/ops/pages-preview-runbook.md`.

## 2. Separation from official publishing

Separate workflow file, branch (exactly `feat/phase1-autonomous-mvp`), data (synthetic only), base path, banner and variable (`ADP_PREVIEW_DEPLOY_ENABLED`). The build refuses `ADP_REQUIRE_PUBLISHED=1` together with preview mode and refuses non-SYNTHETIC data. `deploy-pages.yml`, `build.yml`, `src/adp/publish_check.py` and `publishedProblems` in `site/src/lib/load.ts` are unchanged (see `gate-regression.txt`). Both workflows use the concurrency group `pages` (cancel-in-progress false), so they never run at once. A pre-flight step refuses to overwrite a live official site.

## 3. Changed files (`git diff --stat 81b7e25cc7ff4b8d3d2e529771da544e5f6c3925..HEAD`, taken before this report was committed)

```
 .github/workflows/deploy-preview-pages.yml         |  86 ++
 .../phase-1/pages-preview/artifact-inspection.txt  |  15 +
 .../pages-preview/browser-run-existing-sites.txt   | 538 ++++++++++++
 .../phase-1/pages-preview/browser-run-preview.txt  | 942 +++++++++++++++++++++
 .../phase-1/pages-preview/gate-regression.txt      |  30 +
 .../phase-1/pages-preview/screenshots/404-375.jpg  | Bin 0 -> 55420 bytes
 .../screenshots/article-analyzed-430.jpg           | Bin 0 -> 135771 bytes
 .../screenshots/artifact-root-375.jpg              | Bin 0 -> 14950 bytes
 .../pages-preview/screenshots/overview-en-375.jpg  | Bin 0 -> 117798 bytes
 .../pages-preview/screenshots/overview-ja-1440.jpg | Bin 0 -> 179758 bytes
 .../pages-preview/screenshots/package-kiro-768.jpg | Bin 0 -> 180436 bytes
 .../screenshots/updates-filters-390.jpg            | Bin 0 -> 112071 bytes
 docs/ops/pages-preview-runbook.md                  | 103 +++
 docs/ops/publication-boundary.md                   |   4 +
 docs/ops/ui-browser-check.md                       |  15 +
 scripts/preview_artifact.py                        | 252 ++++++
 site/astro.config.mjs                              |  15 +
 site/preview-data/make_preview_data.py             | 185 ++++
 site/preview-data/synthetic-v1/index.json          | 350 ++++++++
 .../updates/aidlc-synthetic-0-1-0.json             |  99 +++
 .../updates/aidlc-synthetic-0-1-2.json             | 326 +++++++
 .../updates/aidlc-synthetic-0-2-0.json             |  97 +++
 .../updates/aidlc-synthetic-0-2-1.json             |  56 ++
 .../updates/aidlc-synthetic-0-3-0.json             | 351 ++++++++
 .../updates/aidlc-synthetic-0-3-1.json             |  75 ++
 .../updates/aidlc-synthetic-0-3-2.json             | 326 +++++++
 .../synthetic-v1/updates/kiro-synthetic-0-1-0.json | 326 +++++++
 .../synthetic-v1/updates/kiro-synthetic-0-1-1.json |  99 +++
 .../synthetic-v1/updates/kiro-synthetic-0-2-0.json | 349 ++++++++
 .../synthetic-v1/updates/kiro-synthetic-0-2-1.json |  56 ++
 .../synthetic-v1/updates/kiro-synthetic-0-3-0.json |  77 ++
 .../synthetic-v1/updates/kiro-synthetic-0-3-1.json | 324 +++++++
 site/src/layouts/Base.astro                        |  12 +-
 site/src/lib/i18n.ts                               |   6 +-
 site/src/lib/load.ts                               |  15 +
 site/src/lib/preview.ts                            |  50 ++
 site/src/pages/404.astro                           |  16 +
 site/src/styles/global.css                         |   1 +
 site/tests/agentic.test.ts                         |   2 +-
 site/tests/browser/pages_like_server.py            |  37 +
 site/tests/browser/viewports.playwright.mjs        | 191 +++++
 site/tests/helpers.ts                              |   4 +-
 site/tests/preview.test.ts                         | 182 ++++
 site/tests/shell.test.ts                           |   2 +-
 tests/adp/test_adp_automation.py                   |   2 +-
 tests/adp/test_preview_artifact.py                 | 167 ++++
 tests/adp/test_preview_dataset.py                  |  54 ++
 tests/adp/test_preview_workflow.py                 |  87 ++
 48 files changed, 5918 insertions(+), 6 deletions(-)
```

## 4. Test results

| Command | Result |
|---|---|
| `python3 -m pytest -q` | 892 passed, 789 subtests passed |
| `cd site && npm test` (Vitest) | 294 passed, 20 files |
| `cd site && npx astro check` | 0 errors, 0 warnings, 0 hints |
| Browser, preview build at `/agentic-dev-pulse/preview/` served by `site/tests/browser/pages_like_server.py` | 938 passed, 0 failed, exit 0 (`browser-run-preview.txt`), widths 360, 375, 390, 430, 768, 1024, 1440, EN and JA |
| Browser, existing final/tmpl/many/zeta builds | 535 passed, 0 failed, exit 0 (`browser-run-existing-sites.txt`) |

The browser script first failed 6 checks, all defects in the new test code (a text query that matches nothing in JA because record text is English only, and a menu check that rejected external GitHub links). No site defect was found. Chromium headless shell 151 only.

## 5. Artifact inspection

`inspect`: RESULT PASS, 186 files, 7574569 bytes. By extension: woff2 136, html 43, txt 2, mjs 2, js 1, css 1, .nojekyll 1. External hosts: aws.amazon.com, awslabs.github.io, docs.github.com, example.invalid, github.com, kiro.dev, nobu-13.github.io. Full output: `artifact-inspection.txt`.

## 6. Publication Gate regression

| Case | Expected | Observed |
|---|---|---|
| `ADP_REQUIRE_PUBLISHED=1 npm run build`, no data | exit 1 | exit 1, "no published site data ... Refusing to build." |
| plus `ADP_SITE_DATA=preview-data/synthetic-v1` | exit 1 | exit 1, "not positively published" with 4 listed problems |
| `ADP_PREVIEW_DEPLOY=1 ADP_REQUIRE_PUBLISHED=1` | exit 1 | exit 1, "mutually exclusive" |
| `adp.cli publish-check` | existing fail-closed | `REJECTED NO_PUBLISHED_INDEX`, exit 1 |
| diff of `publish_check.py`, `deploy-pages.yml`, `build.yml` vs 81b7e25 | none | none |
| diff of `load.ts` | additions only | 15 added, 0 removed |

## 7. GitHub settings for the human

See the ordered procedure in the runbook (Bootstrap PR merged first, then PR #16 branch synced with main, then): Pages source = GitHub Actions; `github-pages` environment deployment branch `feat/phase1-autonomous-mvp`; variable `ADP_PREVIEW_DEPLOY_ENABLED=true`; optional required reviewers; confirm Actions permissions (API: enabled, all actions allowed). Repository is public; variables API returned 403 (UNKNOWN).

## 8. Expected URL

https://nobu-13.github.io/agentic-dev-pulse/preview/ (root notice: https://nobu-13.github.io/agentic-dev-pulse/).

## 9. Smartphone acceptance steps

Checklist table in the runbook (iOS Safari, Chrome Android, Safari macOS). All items NOT_EXECUTED.

## 10. Stop procedure

Set the variable to false or delete it, Settings > Pages > Unpublish site, remove the environment branch, cancel running runs, verify the URL returns 404 (caches may persist).

## 11. Residual risks

noindex and robots.txt are not access control and robots.txt is ignored at the project path; the preview is public; Pages caching; Safari and real devices not tested; Chromium only; registry and sources text is public repo config; the workflow was never executed; environment branch policy default is UNKNOWN until Pages is enabled.

## 11a. Review follow-up decisions

- Official-site guard now fails closed (passes only on HTTP 404, or HTTP 200 with `data-adp-preview-root`) and runs again at the start of the deploy job before `actions/deploy-pages`.
- `site/src/pages/404.astro` is not gated on preview mode. Adding `404.html` (noindex) to the official build output is an intentional change: a project Pages site needs a 404 page that works under the sub-path. The Publication Gate is unaffected.
- `test_real_preview_build_passes_inspection` now has a subprocess timeout (300 s). It already writes its build output to an isolated `tmp_path` (`ADP_OUT_DIR`) and uses a temporary `HOME`. It still shares `site/.astro` and `node_modules` with vitest, because isolating the Astro cache needs a change to `site/astro.config.mjs`, which is out of scope here. Run it sequentially with `npm test`, not in parallel.

- The branch condition is now the exact ref `github.ref == 'refs/heads/feat/phase1-autonomous-mvp'` in both jobs (was: any branch except `main`). Dispatch prerequisite and ordered steps are in the runbook.

## 12. Final HEAD SHA

See final `git rev-parse HEAD`; recorded by the orchestrator.

## 13. Self-assessment: 82 / 100

The site, tool, tests and runbook are complete and verified in a headless browser under a Pages-like sub-path. Deductions: the workflow never ran on GitHub (-8), no Safari or real device (-6), repo variables and environment policy could not be read (-4).
