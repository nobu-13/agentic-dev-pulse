# Automated deployment runbook

Status: implemented and DISABLED. Nothing in this repository changed a GitHub variable, secret, ruleset or Pages setting. No deployment was run.

## 1. Publication rule (who approves)

Approval is the GitHub PR review plus the human merge into `main`. There is no approval comment, no registry edit, no ledger and no signature.

| Item kind | Marker | `publish-check` accepts it |
|---|---|---|
| The 34 earlier approved items | `human_review` with `approval_ref` in `docs/approvals/registry.json` | always, unchanged (`approval-check` still verifies them) |
| New item from a reviewed PR | `human_review` with `approval_mode: PR_MERGE`, `reviewed_by: github-pr-merge`, `approval_ref: pr-merge`, record `review_status: APPROVED` with the same `approval` block, and the usual content digests | only with `--merge-context main` |
| Anything without a valid marker | none or malformed | never |

`--merge-context` values:

- `main`: the item counts as approved. Used by the deploy job and by `build` on a push to `main`. On GitHub Actions it also requires `GITHUB_REF == refs/heads/main`.
- `pr`: the item is fully validated (schema, sources, digests, secret scan) and reported as `PENDING_MERGE`. It is never treated as approved. Used by `build` on pull requests and non-main pushes.
- not given: a PR_MERGE item is refused (`MERGE_APPROVAL_CONTEXT`).

Why this is consistent: the marker is a claim written inside the PR before review. The claim becomes true only by merge, because only a merge puts the files on `main`. The digests bind the marker to the exact article text, so the text reviewed in the PR is the text published. After the merge nothing edits the article.

Same-identity limit: the repository token cannot tell a human merge from an agent merge when both use one GitHub identity. "Merge by a human only" is therefore a GitHub setting, not something this code proves. A human must configure it (see HUMAN_ACTIVATION_CHECKLIST.md). Those settings were not read, measured or changed here (NOT_MEASURED).

## 2. The workflow

File: `.github/workflows/auto-deploy-pages.yml`.

- Trigger: `workflow_run` of `build`, type `completed`. No `pull_request`, `push`, `schedule` or `workflow_dispatch` trigger.
- Job `build` runs only when all hold: the `build` run succeeded, its event was `push`, its branch is `main`, `vars.ADP_PAGES_DEPLOY_ENABLED == 'true'` and `vars.ADP_AUTO_DEPLOY == 'enabled'`. With either variable unset the workflow is skipped and nothing happens.
- Checkout is the tested commit (`workflow_run.head_sha`), never a branch name.
- Order guard (`python3 -m adp.deploy_guard guard`): only the tip of `main` is deployed. A commit that is an ancestor of a newer `main` is skipped. A commit not on `main` fails. The guard runs again in the deploy job right before `deploy-pages`.
- Build with `ADP_REQUIRE_PUBLISHED=1`, after `publish-check --merge-context main`. No approval comment lookup (`approval-check --live` is not used on this path).
- Deploy job: `pages: write` and `id-token: write` only there, `concurrency: pages` with `cancel-in-progress: false`.
- Smoke test (`python3 -m adp.deploy_guard smoke`): the public page must answer 200 and contain the site name (5 tries, 10 s apart).
- GA4: `PUBLIC_GA_MEASUREMENT_ID` is not set in this workflow, so analytics stays off.

The manual `deploy-pages.yml` is kept as the rollback and emergency path. It runs only on `main`, only on `workflow_dispatch`, with the same `ADP_PAGES_DEPLOY_ENABLED` switch, and still runs `approval-check --live`.

## 2a. Updates of published articles

An update PR changes `data/site-data/updates/<id>.json` and `index.json` and adds `data/updates/<id>/<newhash8>/data.json`. `build.yml` allows M on `data/site-data/updates` (validated by `publish-check --base-ref`) and still forbids M, D, R, T on `data/updates`, `docs/approvals/registry.json` and phase-0/phase-1 evidence. On merge, the same auto deploy publishes the new text. Details and validator codes: OPERATIONS_AND_RECOVERY_RUNBOOK.md.

Enabling auto deploy (human, UNKNOWN until read): set `ADP_PAGES_DEPLOY_ENABLED=true` and `ADP_AUTO_DEPLOY=enabled`. Last known: the first is `true`, the second unset, so a merge does not deploy. Do this only after the human merge of PR #19 was reviewed, because the first auto deploy publishes every merged update.

## 3. Failure semantics

`actions/deploy-pages` replaces the live site only when the whole artifact is accepted. A failure in any earlier step (guard, publish-check, build, tests, upload) or in `deploy-pages` leaves the previously published site untouched. A failed smoke test happens after the switch: the new site is live, the run is red, and recovery is a `git revert` (OPERATIONS_AND_RECOVERY_RUNBOOK.md).

## 4. Stop and rollback

- Stop: set `ADP_AUTO_DEPLOY` to anything but `enabled`, or delete it. Effect is immediate for the next run.
- Roll back a bad article: for a new article open a PR with `git revert <merge commit>`, review, merge. For a wrong update of a published article prefer a new chained update (a plain revert deletes a `data/updates` file, which the protected-history step refuses; see OPERATIONS_AND_RECOVERY_RUNBOOK.md). The auto deploy publishes the revert. Manual alternative: dispatch `deploy-pages` on `main` after the revert merged.
- A rollback to a commit outside `main` is not supported on purpose.
