# Pages preview runbook (SYNTHETIC data)

Status: PREPARED, NOT DEPLOYED. The workflow has never been run. No setting was changed. Nothing here publishes anything.

## Purpose and non-goals

Purpose: let a human open the dashboard UI on a real phone through GitHub Pages, using only the committed synthetic data set (`site/preview-data/synthetic-v1`, 13 invented records, 2030 dates).

Non-goals: publishing real Kiro or AI-DLC information, replacing the official `deploy-pages.yml`, access control, search engine ranking, running any Publication Gate step.

## Architecture and separation from official publishing

| Item | Official publishing | Preview |
|---|---|---|
| Workflow file | `.github/workflows/deploy-pages.yml` (unchanged) | `.github/workflows/deploy-preview-pages.yml` |
| Branch | `main` only | exactly `feat/phase1-autonomous-mvp` (`github.ref == 'refs/heads/feat/phase1-autonomous-mvp'` in both jobs; any other ref, including `main`, skips both jobs) |
| Data | reviewed `data/site-data` (real) | `site/preview-data/synthetic-v1` (synthetic, checked against its generator) |
| Base path | `/agentic-dev-pulse/` | `/agentic-dev-pulse/preview/` |
| URL | https://nobu-13.github.io/agentic-dev-pulse/ | https://nobu-13.github.io/agentic-dev-pulse/preview/ (root shows a noindex notice that links to it) |
| Banner | none for published data | "PREVIEW ... SYNTHETIC data" on every page, `noindex` meta, `robots.txt` |
| Gate | `publish-check` and `ADP_REQUIRE_PUBLISHED=1` | none, because nothing real is published; the build refuses `ADP_REQUIRE_PUBLISHED=1`, non-SYNTHETIC data and REAL or PUBLISHED claims; `scripts/preview_artifact.py inspect` checks the artifact |
| Environment | `github-pages` | `github-pages` (Pages requires this name) |
| Trigger | `workflow_dispatch` + `ADP_PAGES_DEPLOY_ENABLED` | `workflow_dispatch` + `ADP_PREVIEW_DEPLOY_ENABLED=true` + confirm text `DEPLOY-PREVIEW-SYNTHETIC` |
| Concurrency | group `pages`, no cancel | group `pages`, no cancel (the same group, so the two never run at once) |

The preview workflow also has a pre-flight step that fails closed: it passes only when the live site root returns HTTP 404 (nothing deployed) or HTTP 200 with the preview notice marker (`data-adp-preview-root`). Any other result (200 without the marker, 5xx, 3xx, network error) aborts so an official site is never overwritten. The same step runs at the start of the deploy job, before `actions/deploy-pages`, so the minutes between the build job and the deploy job do not leave a stale check. A Pages site is one per repository: deploying the preview replaces whatever was deployed before, and a later official deploy replaces the preview.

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

## Dispatch prerequisite and the bootstrap stub

GitHub documents that a `workflow_dispatch` workflow must exist on the default branch to be dispatched ([Manually running a workflow](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)). `main` has no `.github` directory, so the preview workflow in PR #16 cannot be dispatched until a file with the same path is on `main`.

The Bootstrap PR (branch `chore/preview-workflow-bootstrap`, base `main`) adds one inert stub at `.github/workflows/deploy-preview-pages.yml`. It has the same name (`deploy-preview-pages`), `workflow_dispatch` and the same required `confirm` input. It has no checkout, no `pages: write`, no `id-token`, no deploy step, and its only job fails on purpose. Merging it publishes nothing and does not merge PR #16.

How the two files relate:

- The stub on `main` only registers the workflow name and path, so GitHub lists it and accepts a dispatch.
- Official docs: for `workflow_dispatch`, `GITHUB_REF` is the "Branch or tag that received dispatch" and `GITHUB_SHA` is the last commit on that ref ([Events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch)). The CLI `--ref` flag and the REST `ref` parameter select the branch.
- INFERENCE, to be verified on the first run: when dispatched with `--ref feat/phase1-autonomous-mvp`, the run uses the workflow file as it exists at that ref (the full preview workflow), not the stub on `main`. The pages above do not state this explicitly. Check the first run: the run page shows the branch, and the jobs `build` and `deploy` must appear, not the job `inert`.
- The same page says that, once a workflow has run at least once, it can be dispatched against any branch or tag through the API or CLI. Whether a never-run, registered workflow can be dispatched with `--ref` is also verified on the first attempt (UNKNOWN until then).

Dispatch commands (after the ordered steps below):

```
gh workflow run deploy-preview-pages.yml --ref feat/phase1-autonomous-mvp -f confirm=DEPLOY-PREVIEW-SYNTHETIC
```

Actions UI: repository > Actions > `deploy-preview-pages` (left sidebar) > Run workflow > Branch dropdown = `feat/phase1-autonomous-mvp` > `confirm` = `DEPLOY-PREVIEW-SYNTHETIC` > Run workflow.

Branch limit: both jobs require `github.ref == 'refs/heads/feat/phase1-autonomous-mvp'`. A dispatch from `main` or any other branch skips them. The stub on `main` also fails by design, so nothing can deploy from `main`.

Fallback if the `--ref` run does not pick up the branch file (the run shows only the `inert` job): this is an option that needs a human decision and is NOT built now. A self-contained workflow on `main` would carry the whole preview logic and check out `feat/phase1-autonomous-mvp`. It would put deploy permissions (`pages: write`, `id-token: write`) on the default branch and must go through the Publication Gate review process, so decide that deliberately. Other options: open a new PR that makes the preview workflow on `main` the real one, or stop and keep the preview local.

## Human procedure (every step is a human action; none was done)

1. Review and merge the Bootstrap PR into `main` (stub only; nothing is published). Do not merge PR #16.
2. Sync the PR #16 branch with `main`. Recommended: `git merge origin/main` into `feat/phase1-autonomous-mvp` (no rebase, no force push). The stub path is identical to the feature file, so expect an add/add conflict on `.github/workflows/deploy-preview-pages.yml`. Resolution: keep the feature-branch version (`git checkout --ours .github/workflows/deploy-preview-pages.yml` while on the feature branch, then `git add` and commit). Check that the file still has the `build` and `deploy` jobs and the exact-ref condition.
3. Settings > Pages > Build and deployment > Source = GitHub Actions.
   Before: Pages not enabled (404). After: Pages enabled with Actions as source, which creates the `github-pages` environment. Why: the deploy job cannot run without it. Security impact: the repository can serve a public site, nothing is served until a deployment succeeds. Rollback: Settings > Pages > Unpublish site.
4. Settings > Environments > github-pages > Deployment branches and tags > Selected branches and tags > add exactly `feat/phase1-autonomous-mvp`.
   Before: probably only the default branch is allowed (UNKNOWN until step 3). After: the preview branch may deploy. Why: otherwise the deploy job is rejected. Security impact: that branch can publish to the Pages site, so do not add `*` or a wide pattern. Rollback: remove the entry. Optional: add yourself under Required reviewers for a second confirmation. Confirm Settings > Actions > General allows `actions/checkout`, `setup-node`, `setup-python`, `upload-pages-artifact`, `deploy-pages` (API shows all actions allowed).
5. Settings > Secrets and variables > Actions > Variables > New repository variable `ADP_PREVIEW_DEPLOY_ENABLED` = `true`.
   Before: absent (UNKNOWN, 403 for the API). After: `true`. Why: the workflow jobs are skipped unless it is `true`. Security impact: arms the workflow; it still needs a manual run, the confirm text and the exact branch. Rollback: set it to `false` or delete it.
6. Dispatch with `--ref` as shown above (CLI or Actions UI).
7. Verify: the run used the branch file (jobs `build` and `deploy`, not `inert`), the guard step passed, then open https://nobu-13.github.io/agentic-dev-pulse/preview/ (the root https://nobu-13.github.io/agentic-dev-pulse/ shows a notice that links to it).
8. Stop and roll back: see "Stop and disable" below.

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

Recovery: after a stop, repeat steps 5 and 6 of the procedure (and step 3 if you unpublished). To return to the official flow, follow `docs/ops/publication-boundary.md`; the official deploy replaces the preview.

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
