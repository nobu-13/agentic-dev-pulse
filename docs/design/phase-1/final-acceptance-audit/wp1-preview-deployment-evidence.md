# WP1: Preview deployment evidence

Audited HEAD: `04798d4c8a03c1a14f194d6637352e43f23324d3` on `feat/phase1-autonomous-mvp` (PR #16 head).
Labels: VERIFIED (run or read in this audit), REPORTED (existing docs or the human), INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Baseline (VERIFIED, run sequentially, Python 3.11, Node 22)

| Command | Result |
| --- | --- |
| `python3 -m pytest -q` | 892 passed, 1 skipped, 789 subtests passed (8.22 s) |
| `cd site && npm ci` | completed |
| `npm run build` | 19 pages built, Complete |
| `npx astro check` | 72 files, 0 errors, 0 warnings, 0 hints |
| `npm test` (vitest) | 20 files, 294 tests passed (117 s) |

Environment note (VERIFIED): the first `npm run build` and `astro check` in the sandbox printed a stack trace from Astro telemetry (`mkdirSync` on the config dir, not writable). Re-running with `ASTRO_TELEMETRY_DISABLED=1 XDG_CONFIG_HOME=/tmp/xdg` built and checked cleanly. The failure is a sandbox filesystem limit, not a code defect. Vitest passed in both environments.

## 2. Workflow run 48462790540 (VERIFIED via `gh api`, read-only)

| Field | Value |
| --- | --- |
| Workflow | deploy-preview-pages |
| Event | workflow_dispatch (actor nobu-13), attempt 1 |
| head_branch | feat/phase1-autonomous-mvp |
| head_sha | 04798d4c8a03c1a14f194d6637352e43f23324d3 (matches audited HEAD) |
| Status / conclusion | completed / success |
| Started / updated | 2026-12-10T03:14:17Z / 2026-12-10T03:14:59Z |

Jobs:

- build (148867115002): success. Steps: checkout@v4, setup-node@v4, setup-python@v5, Install site dependencies, "Synthetic data set equals its generator output", Build preview site, Assemble artifact, Inspect artifact, "Pre-flight official site guard (fail closed)", upload-pages-artifact@v3, post steps. All success.
- deploy (148867300994): success. Steps: "Pre-flight official site guard (fail closed)", deploy-pages@v4. All success.

Artifact: one, `github-pages`, 6,030,074 bytes, not expired.

Annotations (VERIFIED, warning level, from the run summary):

- build job: "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run on Node.js 24: actions/checkout@v4, actions/setup-node@v4, actions/setup-python@v5, actions/upload-artifact@v4." The upload-artifact@v4 reference comes from upload-pages-artifact@v3 (INFERENCE from the action's dependency).
- deploy job: same warning for actions/deploy-pages@v4.
- Impact: warnings only, run succeeded (VERIFIED). Future risk if the runner stops forcing Node 24 (INFERENCE). No change made here.

`gh run view 48462790540 --log` failed locally ("failed to determine base repo", GH_HOST mismatch). The deploy job log was read through the REST endpoint `actions/jobs/148867300994/logs` instead (VERIFIED). It shows the fail-closed guard curl against `https://nobu-13.github.io/agentic-dev-pulse/` and `Evaluated environment url: https://nobu-13.github.io/agentic-dev-pulse/`.

Deployments and environments (VERIFIED, read-only):

- Deployment 8429920077: environment `github-pages`, ref `feat/phase1-autonomous-mvp`, sha 04798d4, statuses waiting, queued, in_progress, success. Final `environment_url` is the site root `https://nobu-13.github.io/agentic-dev-pulse/`, not `/preview/`. This is expected: the artifact root holds a preview notice page (`data-adp-preview-root`) and the preview lives under `/preview/` (VERIFIED in the local artifact, section 3).
- Environment `github-pages`: protection rule `branch_policy`, custom branch policies enabled.
- Pages config: `build_type` workflow, html_url `https://nobu-13.github.io/agentic-dev-pulse/`.

No run was triggered and no setting was changed.

## 3. Local reproduction of the preview artifact (VERIFIED)

Commands per `docs/ops/pages-preview-runbook.md`: `ADP_PREVIEW_DEPLOY=1 ADP_BASE=/agentic-dev-pulse/preview/ ADP_SITE_URL=https://nobu-13.github.io ADP_SITE_DATA=preview-data/synthetic-v1 ADP_OUT_DIR=../preview-build/preview npm run build` (41 pages), then `scripts/preview_artifact.py assemble` and `inspect`. `preview-build/` was deleted afterwards and not committed.

- `inspect`: RESULT PASS, 186 files, 7,574,569 bytes.
- File types: 43 html, 136 woff2, 1 css, 1 js, 2 mjs (`content-assets.mjs`, `content-modules.mjs`, 25 bytes each, no URLs), 2 txt (robots), 1 `.nojekyll`.
- Preview notice marker `data-adp-preview-root` appears once, in the artifact root `index.html` only (VERIFIED). Preview pages carry a preview banner (21 pages contain "PREVIEW"; the remaining pages were not individually checked, UNKNOWN).
- noindex: all 43 html files carry `<meta name="robots" content="noindex, nofollow, noarchive">`. `robots.txt` is Disallow-all at `/preview/robots.txt` and at the root. It is a request to crawlers, not access control (REPORTED in the final report, consistent with the file text).
- Data: `inspect` host list is aws.amazon.com, awslabs.github.io, docs.github.com, example.invalid, github.com, kiro.dev, nobu-13.github.io. `example.invalid` (476 refs) is the synthetic source host. The other hosts are static site chrome and policy links (repo, discussions, GitHub ToS, AWS terms, Kiro docs and changelog feed URL, aidlc-workflows and KiroCrew repo links). They are registry and policy text, not published real update data (INFERENCE from the link list; no real update records found).
- Base path `/agentic-dev-pulse/preview/` was applied; `assemble` reported base and repo root consistently.
- `preview_artifact.py` ROOT_MARKER and root page are defined at `scripts/preview_artifact.py:22,57`.

## 4. Preview cannot publish unapproved real data (VERIFIED)

Code read: `site/src/lib/preview.ts` (`previewProblems` requires `ADP_SITE_DATA` set explicitly, rejects `docs/evidence` and `data/site-data` paths, requires `data_origin` SYNTHETIC, `preview_not_published` true, `published` not true, no PUBLISHED status, no `human_review` marker, every source and evidence URL on `example.invalid`), `site/src/lib/load.ts:121-140` (preview mode throws on `ADP_REQUIRE_PUBLISHED=1` or missing/invalid synthetic data), `site/astro.config.mjs` (Disallow-all robots only when `ADP_PREVIEW_DEPLOY=1`).

Gate regression re-run in this audit (all exit 1 as required; `ADP_OUT_DIR=/tmp/gate`):

| Case | Result |
| --- | --- |
| `ADP_REQUIRE_PUBLISHED=1` | Refused: no published site data |
| `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=preview-data/synthetic-v1` | Refused: not positively published (published not true, preview_not_published not false, data_origin SYNTHETIC) |
| `ADP_PREVIEW_DEPLOY=1 ADP_REQUIRE_PUBLISHED=1` | Refused: mutually exclusive |
| `ADP_PREVIEW_DEPLOY=1` without `ADP_SITE_DATA` | Refused: must name synthetic set explicitly |
| `PYTHONPATH=src python3 -m adp.cli publish-check` | REJECTED NO_PUBLISHED_INDEX, exit 1 |

These match `docs/design/phase-1/pages-preview/gate-regression.txt` (REPORTED earlier, now re-VERIFIED). The synthetic data set equals its generator output: `make_preview_data.py` re-run left `git status` clean for `site/` (VERIFIED).

## 5. Live Preview URL

- Fetch of `https://nobu-13.github.io/agentic-dev-pulse/preview/` from the sandbox: `curl: (7) CONNECT tunnel failed, response 403`, HTTP 000 (VERIFIED failure). Live page content is NOT_EXECUTED here.
- Deployment success and URL are VERIFIED through the GitHub API only (section 2). That the page is actually served is REPORTED by the human visual check below.

## 6. Human visual confirmation vs unconfirmed interactions

REPORTED by the human (smartphone, per the orchestrator): Overview, Latest Updates, AI-DLC Package, Kiro Package, Article Detail were viewed and looked correct. This audit could not re-observe them.

Not confirmed by a human on the live preview, status UNKNOWN for the live site (not PASS):

- Search, filters, sort, pagination, URL parameters
- Language switch (en/ja)
- External links
- Mobile navigation
- Keyboard and focus behavior, other pages (About, Privacy, Corrections, 404)

Partial automated evidence (REPORTED/VERIFIED, not a substitute for live confirmation): vitest covers filters, query, updates, paths and shell logic (294 passing, VERIFIED). A prior Chromium run against a local preview server is recorded in `docs/design/phase-1/pages-preview/browser-run-preview.txt` (REPORTED; Chromium only, no Safari or real device, per the final report's residual risks).

## 7. Observations

- Node 20 deprecation warnings on five actions (section 2) are non-blocking now. Candidate follow-up: bump action versions before the runner stops forcing Node 24.
- `deployment.environment_url` points at the official site root, because the root path hosts the notice page. Operators should not read it as an official publication (INFERENCE; the guard permits only 404 or a `data-adp-preview-root` page there).
- `gh run view --log` needs a matching git remote or no `GH_HOST`; the REST log endpoint works.
