# WP6 GitHub Actions Node 20 deprecation investigation

Scope: the five actions used by `.github/workflows/build.yml`, `deploy-pages.yml` and `deploy-preview-pages.yml`. Source: release notes, `action.yml` and README of each official repository, read through the GitHub REST API (`gh api repos/actions/<name>/releases`, `contents`). No workflow was run and no workflow file was changed. Date of reading: the sandbox clock shows 2026-12 (release dates below are as the API returned them).

Labels: VERIFIED (read from the upstream file in this audit), REPORTED (upstream release note text), INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Current use in this repository

| Action | Pinned now | Used in | Runtime of pinned version |
|---|---|---|---|
| `actions/checkout` | `v4` | all three workflows (4 uses) | Node 20 (INFERENCE: v4 line predates Node 24; v6 is the first line that README documents as Node 24) |
| `actions/setup-node` | `v4` | all three (3 uses), `node-version: "22"`, `cache: npm`, `cache-dependency-path: site/package-lock.json` | Node 20 (INFERENCE) |
| `actions/setup-python` | `v5` | `build.yml`, `deploy-preview-pages.yml`, `python-version: "3.11"` | Node 20 (INFERENCE) |
| `actions/upload-pages-artifact` | `v3` | `deploy-pages.yml`, `deploy-preview-pages.yml` | Composite; its `action.yml` at v3.0.1 calls `actions/upload-artifact@v4` and excludes only `.git` and `.github` from the tar (VERIFIED) |
| `actions/deploy-pages` | `v4` | both deploy workflows | `v4.0.5` is `node20` (VERIFIED) |

The task text mentions "upload-pages-artifact@v3 -> upload-artifact@v4": v3 already depends on `upload-artifact@v4`, which itself is a Node 20 action (INFERENCE). The newer `upload-pages-artifact` lines move to newer `upload-artifact` majors.

## 2. Target versions

| Action | Target | Runtime | Minimum runner | Source | Breaking change that matters here |
|---|---|---|---|---|---|
| `actions/checkout` | `v6.1.0` (latest `v7.0.1` is also available) | `node24` (VERIFIED `action.yml`) | v2.327.1 for Node 24 actions; Docker container actions from `git` need v2.329.0 (REPORTED README) | [v6.0.0](https://github.com/actions/checkout/releases/tag/v6.0.0), [v7.0.0](https://github.com/actions/checkout/releases/tag/v7.0.0), [v7.0.1](https://github.com/actions/checkout/releases/tag/v7.0.1) | v6: `persist-credentials` stores the token in a separate file under `$RUNNER_TEMP` instead of `.git/config`. No workflow here runs authenticated git commands after checkout, so no impact. v7: ESM migration, and checkout refuses fork PR code under `pull_request_target` or `workflow_run`; this repository uses neither, so no impact |
| `actions/setup-node` | `v6.5.0` (latest `v7.2.0`) | `node24` (VERIFIED) | v2.327.1 (REPORTED README) | [v6.0.0](https://github.com/actions/setup-node/releases/tag/v6.0.0), [v7.0.0](https://github.com/actions/setup-node/releases/tag/v7.0.0), [v7.2.0](https://github.com/actions/setup-node/releases/tag/v7.2.0) | v5 turned on automatic npm caching when `packageManager` or `devEngines.packageManager` names npm; v6 limits automatic caching to npm. Workflows already set `cache: npm` explicitly and `site/package.json` has no `packageManager` field (VERIFIED), so behavior is unchanged. v7 only adds outputs, ESM, and a documentation change recommending against caching in privileged workflows. The `deploy-*` jobs that hold `pages: write` only in a separate job, with a read-only build job, so the cache poisoning advice does not apply to a privileged job. Consider `package-manager-cache: false` on the deploy builds as defense in depth (optional) |
| `actions/setup-python` | `v6.3.0` (latest `v7.1.0`) | `node24` (VERIFIED) | v2.327.1 (REPORTED v6.0.0 note) | [v6.0.0](https://github.com/actions/setup-python/releases/tag/v6.0.0), [v7.0.0](https://github.com/actions/setup-python/releases/tag/v7.0.0) | v6: Node 24 only. v7: ESM, removes the `pip-install` input (not used here), drops EOL Python versions (3.11 is supported). No cache input is used |
| `actions/upload-pages-artifact` | `v5.0.0` | composite; uses `actions/upload-artifact@v7.0.0` pinned by SHA (VERIFIED) | `upload-artifact` v7 is Node 24 (INFERENCE); GitHub-hosted `ubuntu-latest` satisfies it | [v4.0.0](https://github.com/actions/upload-pages-artifact/releases/tag/v4.0.0), [v5.0.0](https://github.com/actions/upload-pages-artifact/releases/tag/v5.0.0) | **Hidden files are excluded by default since v4** (REPORTED, VERIFIED in `action.yml`: `--exclude=.[^/]*` unless `include-hidden-files: "true"`). v5 adds that input. The Preview artifact needs `.nojekyll` at its root (`scripts/preview_artifact.py` line 93, `ROOT_FILES`). Without `include-hidden-files: true` the file would be dropped and GitHub Pages would run Jekyll on it. The official build (`site/dist`) contains no dotfiles (Astro writes none; `site/public` does not exist), so it is not affected |
| `actions/deploy-pages` | `v5.0.1` | `node24` (VERIFIED) | v2.327.1 (INFERENCE from the Node 24 requirement) | [v5.0.0](https://github.com/actions/deploy-pages/releases/tag/v5.0.0), [v5.0.1](https://github.com/actions/deploy-pages/releases/tag/v5.0.1) | Release note: "Update Node.js version to 24.x". Inputs and the `pages: write`, `id-token: write` permissions are unchanged in the README read. v5.0.1 adds polling backoff. Works on github.com only (other products: see the compatibility table) |

## 3. Affected workflows and safe to update

| Workflow | Needed edit | Risk | Safe to update |
|---|---|---|---|
| `build.yml` (PR and push CI) | `checkout@v6`, `setup-node@v6`, `setup-python@v6` | Low. Hosted runners are above v2.327.1. The only risk is a runner too old, which cannot happen on `ubuntu-latest` | Yes |
| `deploy-pages.yml` (manual, inert) | the same plus `upload-pages-artifact@v5`, `deploy-pages@v5` | Low. Not run; a change cannot deploy because the guards (`workflow_dispatch`, `vars.ADP_PAGES_DEPLOY_ENABLED`, `refs/heads/main`) are untouched | Yes, in a reviewed PR, no workflow run needed to merge. Real behavior: NOT_EXECUTED |
| `deploy-preview-pages.yml` (manual, synthetic) | the same, plus `include-hidden-files: true` on `upload-pages-artifact@v5` | Medium. Omitting `include-hidden-files` silently drops `.nojekyll`. The preview was reported as deployed (WP1), so a regression here would show only on the next deploy | Yes with `include-hidden-files: true`. After the change, `scripts/preview_artifact.py inspect` should also assert that `.nojekyll` is in the artifact (it lists it in `ROOT_FILES`; check whether a missing file is a violation). Note that the Actions artifact for Pages is a tar, so this can be tested locally by listing a tar built with the same exclude pattern |

Pinning: the repository pins by major tag. A SHA pin for each action is an option (the upstream `upload-pages-artifact` does it internally); it needs a human decision on maintenance cost (F-SEC-03, P3).

## 4. Proposed change (not applied here, for FEAT-004)

```
actions/checkout@v4              -> actions/checkout@v6
actions/setup-node@v4            -> actions/setup-node@v6
actions/setup-python@v5          -> actions/setup-python@v6
actions/upload-pages-artifact@v3 -> actions/upload-pages-artifact@v5   (preview: with include-hidden-files: true)
actions/deploy-pages@v4          -> actions/deploy-pages@v5
```

`tests/adp/test_preview_workflow.py` lines 60 to 61 assert the exact old list (`checkout@v4`, `deploy-pages@v4`, `setup-node@v4`, `setup-python@v5`, `upload-pages-artifact@v3`) for the Preview workflow (VERIFIED by grep). FEAT-004 must update that assertion together with the workflow. Do not run the workflows to validate; `build.yml` runs on the PR itself and is the real check for the three setup actions (NOT_EXECUTED until the PR runs).
