# Pages preview runbook (SYNTHETIC data)

Status: PREPARED, NOT DEPLOYED. The workflow has never been run. No setting was changed. Nothing here publishes anything.

## Purpose and non-goals

Purpose: let a human open the dashboard UI on a real phone through GitHub Pages, using only the committed synthetic data set (`site/preview-data/synthetic-v1`, 13 invented records, 2030 dates).

Non-goals: publishing real Kiro or AI-DLC information, replacing the official `deploy-pages.yml`, access control, search engine ranking, running any Publication Gate step.

## Architecture and separation from official publishing

| Item | Official publishing | Preview |
|---|---|---|
| Workflow file | `.github/workflows/deploy-pages.yml` (unchanged) | `.github/workflows/deploy-preview-pages.yml` |
| Branch | `main` only | any branch except `main` (intended: `feat/phase1-autonomous-mvp`) |
| Data | reviewed `data/site-data` (real) | `site/preview-data/synthetic-v1` (synthetic, checked against its generator) |
| Base path | `/agentic-dev-pulse/` | `/agentic-dev-pulse/preview/` |
| URL | https://nobu-13.github.io/agentic-dev-pulse/ | https://nobu-13.github.io/agentic-dev-pulse/preview/ (root shows a noindex notice that links to it) |
| Banner | none for published data | "PREVIEW ... SYNTHETIC data" on every page, `noindex` meta, `robots.txt` |
| Gate | `publish-check` and `ADP_REQUIRE_PUBLISHED=1` | none, because nothing real is published; the build refuses `ADP_REQUIRE_PUBLISHED=1`, non-SYNTHETIC data and REAL or PUBLISHED claims; `scripts/preview_artifact.py inspect` checks the artifact |
| Environment | `github-pages` | `github-pages` (Pages requires this name) |
| Trigger | `workflow_dispatch` + `ADP_PAGES_DEPLOY_ENABLED` | `workflow_dispatch` + `ADP_PREVIEW_DEPLOY_ENABLED=true` + confirm text `DEPLOY-PREVIEW-SYNTHETIC` |
| Concurrency | group `pages`, no cancel | group `pages`, no cancel (the same group, so the two never run at once) |

The preview workflow also has a pre-flight step that fails closed: it passes only when the live site root returns HTTP 404 (nothing deployed) or HTTP 200 with the preview notice marker (`data-adp-preview-root`). Any other result (200 without the marker, 5xx, 3xx, network error) aborts so an official site is never overwritten. The same step runs at the start of the deploy job, before `actions/deploy-pages`, so a wait in the shared `pages` concurrency group does not leave a stale check. A Pages site is one per repository: deploying the preview replaces whatever was deployed before, and a later official deploy replaces the preview.

Alternatives considered: a separate preview repository (cleanest isolation, needs a new repo), local only (no phone access), artifact download only (no phone access).

## Read-only findings from the GitHub API (orchestrator and FEAT-004 sessions)

- `GET repos/nobu-13/agentic-dev-pulse/pages`: 404, so Pages is not enabled.
- Environments: empty list (`github-pages` does not exist yet).
- Ruleset `main-human-gate` on the default branch: deletion, non_fast_forward, pull_request.
- Repository: public (`private=false`).
- `GET .../actions/permissions`: `enabled: true`, `allowed_actions: all`, `sha_pinning_required: false`.
- `GET .../actions/variables`: 403, so whether `ADP_PREVIEW_DEPLOY_ENABLED` exists is UNKNOWN (it should not exist).
- Environment branch policy default behaviour for `github-pages`: UNKNOWN until Pages is enabled.
- PR #16 is an open Draft.

## Human procedure (every step is a human action; none was done)

1. Settings > Pages > Build and deployment > Source = GitHub Actions.
   Before: Pages not enabled (404). After: Pages enabled with Actions as source, which creates the `github-pages` environment. Why: the deploy job cannot run without it. Security impact: the repository can serve a public site, nothing is served until a deployment succeeds. Rollback: Settings > Pages > Unpublish site.
2. Settings > Environments > github-pages > Deployment branches and tags > Selected branches and tags > add `feat/phase1-autonomous-mvp` (or a pattern such as `preview/*`).
   Before: probably only the default branch is allowed (UNKNOWN until step 1). After: the preview branch may deploy. Why: otherwise the deploy job is rejected. Security impact: that branch can publish to the Pages site, so keep the pattern narrow and do not add `*`. Rollback: remove the entry.
3. Optional: same screen > Required reviewers > add yourself. Why: a second confirmation before each deploy. Security impact: reduces accidental runs. Rollback: remove the reviewer.
4. Settings > Secrets and variables > Actions > Variables > New repository variable `ADP_PREVIEW_DEPLOY_ENABLED` = `true`.
   Before: absent (UNKNOWN, 403 for the API). After: `true`. Why: the workflow jobs are skipped unless it is `true`. Security impact: arms the workflow; it still needs a manual run and the confirm text. Rollback: set it to `false` or delete it.
5. Confirm Settings > Actions > General allows the workflow (API shows Actions enabled and all actions allowed). If you restrict actions, allow `actions/checkout`, `setup-node`, `setup-python`, `upload-pages-artifact`, `deploy-pages`.
6. Run: Actions > deploy-preview-pages > Run workflow > branch `feat/phase1-autonomous-mvp` > `confirm` = `DEPLOY-PREVIEW-SYNTHETIC` > Run workflow.
7. Open https://nobu-13.github.io/agentic-dev-pulse/preview/ (the root https://nobu-13.github.io/agentic-dev-pulse/ shows a notice that links to it).

Caveats:

- The repository is public. A public repository's Pages site is public to anyone with the URL. If the repository were private, Pages visibility depends on the plan. There is no access control either way. The data is synthetic only. The registry and source text (Product Lineup, Information Sources) comes from public repository config, not from analysis.
- `noindex` and `robots.txt` are requests to search engines, not protection. GitHub Pages honours `robots.txt` only at the domain root, so the file under the project path does not control crawlers.
- The workflow's concurrency group is `pages`, the same as `deploy-pages.yml`, so preview and official deployments never run at once.
- Official-site guard: the pre-flight check (build job and again in the deploy job) fails closed: only HTTP 404 or the preview notice passes.

## Stop and disable

1. Set `ADP_PREVIEW_DEPLOY_ENABLED` to `false` or delete it (blocks new runs).
2. Settings > Pages > Unpublish site (takes the site down).
3. Settings > Environments > github-pages > remove the branch from the deployment policy.
4. Actions > open the running run > Cancel workflow, if one is running.
5. Verify https://nobu-13.github.io/agentic-dev-pulse/preview/ returns 404. Search engine and browser caches may keep copies for a while.

Recovery: after a stop, repeat steps 4 to 6 of the procedure (and step 1 if you unpublished). To return to the official flow, follow `docs/ops/publication-boundary.md`; the official deploy replaces the preview.

## Smartphone acceptance checklist

Record date, device, OS and browser version, and the commit SHA. All results are NOT_EXECUTED (no real device or Safari was available).

| Check | iOS Safari | Chrome Android | Safari macOS |
|---|---|---|---|
| Preview banner visible on every page | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| noindex (not testable in a browser; view source only) | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Layout at the device width, no sideways scroll | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Menu opens and closes | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Search from Overview lands on Latest Updates with the query | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Filters work and the URL keeps them | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Language switch keeps the page and the query | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Article accordion opens and closes | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Back and forward | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Reload keeps the state | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Direct link to an article | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| 404 page for a wrong address | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Rotate the device | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Text zoom | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Tap targets (44 px) | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |
| Scrolling | NOT_EXECUTED | NOT_EXECUTED | NOT_EXECUTED |

## Residual risks

- `noindex` and `robots.txt` are not access control; `robots.txt` is not honoured at the project path.
- The preview is public to anyone with the URL once deployed.
- GitHub Pages caches; a stopped preview may stay visible for a while.
- Safari and real devices were not tested; only Playwright with Chromium headless shell.
- The dataset is synthetic, but the registry and sources text is public repository config.
- The workflow was never executed; its behaviour on GitHub is unverified.
- The environment branch policy default for `github-pages` is UNKNOWN until Pages is enabled.
- Sandbox evidence: `docs/design/phase-1/pages-preview/` (browser log, artifact inspection, gate regression, screenshots).
