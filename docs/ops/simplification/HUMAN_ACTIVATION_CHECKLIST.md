# Human activation checklist

Nothing below was done by this work. No GitHub setting, variable, secret or ruleset was read successfully or changed, and nothing was deployed. Reading repository variables returned HTTP 403, so the state of both variables is UNKNOWN:

| Item | State |
| --- | --- |
| `ADP_PAGES_DEPLOY_ENABLED` | UNKNOWN |
| `ADP_AUTO_DEPLOY` | UNKNOWN |
| Ruleset on `main` and required checks | NOT_MEASURED |
| `github-pages` environment settings | NOT_MEASURED |
| Browser rendering of the 34 candidate pages | NOT_EXECUTED (no browser in the build environment) |

Do the nine steps in order. Until step 7, automatic deployment cannot run.

1. **Kiro Crew limited browser check.** Open the candidate build (Candidate Build of the 34 candidates, 27 technical and 7 Metadata-only) in a real browser. Check rendering, the EN/JA language toggle and the mobile layout on a small sample. Record the result as a PR comment. Browser checks are NOT_EXECUTED so far.
2. **Fixed-article focus check.** Read the 11 Finding-article combinations fixed or confirmed in WP1 (B-004: v0.1.7, v0.1.8, v1.0.0, v1.0.1; A-017: v1.0.0, v2.11.0, v2.11.5; SA-002: v1.0.0; SC-010: v2.11.1; SC-014: v2.11.4; SC-036: tag-v2.1.4). Confirm the fixed claim in both EN and JA against the cited source. The new v0.1.8 text lives in `docs/ops/phase-1.1-final-release-candidates/`.
3. **PR review.** Review the Phase 1.1 pull request. Read `docs/ops/simplification/AUTOMATED_DEPLOYMENT_RUNBOOK.md` and `OPERATIONS_AND_RECOVERY_RUNBOOK.md` once. Decide what to do with the Candidate Gate result: 26 candidates report BLOCK only because of `candidate.prompt_contract` (generation stamp `prompt-contract-v3-s` against the current `prompt-contract-v3-u`). This is a generation contract difference, not a content defect, and it needs a human decision.
4. **Ruleset and required checks.** In Settings, Rules, set a ruleset on `main`: require a pull request with at least 1 approving review, require status check `build`, block force pushes and deletion, and set **no bypass for the agent identity**. If the agent and the human share one GitHub identity, GitHub cannot tell their merges apart: use a separate agent identity or token without merge rights, or accept that "human merge only" is a convention. The code cannot enforce it.
   The CI job formerly named `evidence-integrity` is now `publication-check`. If a ruleset or branch protection lists the old name as required, remove it (or it hangs the PR as never reported); requiring `build` is enough.
   The token of the scheduled task has no merge permission, no admin, no ruleset bypass and no `workflow` scope beyond what delivery needs.
5. **Auto-deploy workflow settings check.** GitHub Pages source is "GitHub Actions". Environment `github-pages`: deployment branches `main` only. Required reviewers on this environment would make every auto deploy wait for approval (NOT_MEASURED today). Check that `.github/workflows/deploy-pages.yml` and `auto-deploy-pages.yml` are as reviewed. Read the current values of the variables in step 7 (UNKNOWN until you do).
6. **Merge Phase 1.1.** A human merges the reviewed PR into `main`. The scheduled task and the agent never merge. With both variables unset or not enabled, the merge does not deploy.
7. **Enable auto deploy.** Repository variables (Settings, Secrets and variables, Variables). Both are needed, and neither is set by this repository:
   - `ADP_PAGES_DEPLOY_ENABLED` = `true` (existing switch)
   - `ADP_AUTO_DEPLOY` = `enabled` (new, second explicit condition)

   GA4 stays off: do not set `PUBLIC_GA_MEASUREMENT_ID`. Decide separately and explicitly if analytics is ever wanted.
8. **First publication check.** After the first merge with auto deploy on, check the Actions run, the smoke test and the live page, in EN and JA. Practice one rollback (revert PR) on a harmless change.
9. **Scheduled task migration.** Update the Kiro Web scheduled task prompt as described in `SCHEDULED_TASK_MIGRATION.md`. Keep it disabled, run DRY_RUN once, read the report, then enable it.

To turn everything off: remove `ADP_AUTO_DEPLOY` (stops auto deploy), then `ADP_PAGES_DEPLOY_ENABLED` (stops the manual deploy too), then disable the scheduled task.
