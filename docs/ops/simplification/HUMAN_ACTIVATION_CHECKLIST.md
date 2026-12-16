# Human activation checklist

Last-known values come from read-only checks and are not re-verified. Nothing below was done by this work. No GitHub setting, variable, secret or ruleset was read successfully or changed, and nothing was deployed. Reading repository variables returned HTTP 403, so the state of both variables is UNKNOWN:

| Item | State |
| --- | --- |
| `ADP_PAGES_DEPLOY_ENABLED` | last known `true`, current value UNKNOWN (variables return 403 here) |
| `ADP_AUTO_DEPLOY` | last known unset, current value UNKNOWN |
| `PUBLIC_GA_MEASUREMENT_ID` | last known unset, current value UNKNOWN |
| Ruleset on `main` | last known: `main-human-gate` active, 1 required PR approval, no required status checks; everything else UNKNOWN |
| `github-pages` environment settings | last known: deployment limited to `main`; everything else UNKNOWN |
| Browser rendering of the 34 candidate pages | NOT_EXECUTED (no browser in the build environment) |

Do the nine steps in order. Until step 7, automatic deployment cannot run.

1. **Kiro Crew limited browser check.** State of the content: of the 34 candidates, the 27 technical ones are applied as article updates and are prepared for human review in PR #19. They are not formally published or approved. The 7 metadata-only candidates were left unchanged (schema decision) and #192 is unchanged. Items for the human and the Kiro Crew: three JA claims with English quotes (v2.11.1, v2.11.2, v2.12.0) and the aws_impact REVIEW warnings on v2.11.1 and v2.11.2 (see OPERATIONS_AND_RECOVERY_RUNBOOK.md, "PR review and merge").

   Open the candidate build (Candidate Build of the 34 candidates, 27 technical and 7 Metadata-only) in a real browser. Check rendering, the EN/JA language toggle and the mobile layout on a small sample. Record the result as a PR comment. Browser checks are NOT_EXECUTED so far.
2. **Fixed-article focus check.** Read the 11 Finding-article combinations fixed or confirmed in WP1 (B-004: v0.1.7, v0.1.8, v1.0.0, v1.0.1; A-017: v1.0.0, v2.11.0, v2.11.5; SA-002: v1.0.0; SC-010: v2.11.1; SC-014: v2.11.4; SC-036: tag-v2.1.4). Confirm the fixed claim in both EN and JA against the cited source. The new v0.1.8 text lives in `docs/ops/phase-1.1-final-release-candidates/`.
3. **PR review.** Review the Phase 1.1 pull request. Read `docs/ops/simplification/AUTOMATED_DEPLOYMENT_RUNBOOK.md` and `OPERATIONS_AND_RECOVERY_RUNBOOK.md` once. Candidate Gate result: the gate now accepts the genuine registered LEGACY stamps `prompt-contract-v3-s` and `v3-t` for these candidates (new work stays strict), so the 27 technical canonical candidates report BLOCK 0 and REVIEW only. The earlier BLOCK 26 documents (candidate-migration-matrix, current-contract-gate) are frozen point-in-time artifacts.
4. **Ruleset and required checks.** In Settings, Rules, set a ruleset on `main`: require a pull request with at least 1 approving review, require the status checks `python`, `publication-check` and `site` (exact check run names, see below), block force pushes and deletion, and set **no bypass for the agent identity**. If the agent and the human share one GitHub identity, GitHub cannot tell their merges apart: use a separate agent identity or token without merge rights, or accept that "human merge only" is a convention. The code cannot enforce it.
   There is no check run named `build`: `build` is the workflow name. The check runs of `.github/workflows/build.yml` on commit `135e47d` (read by REST, `commits/135e47dcb8a03e355594d7ff286f276a5b6eae1f/check-runs`, app `github-actions`, all `success`) are exactly `python`, `publication-check` and `site`, each reported once for the pull request run and once for the push run. Add them under Settings, Rules, Rulesets, `main-human-gate`, "Require status checks to pass", "Add checks", and pick the three names. Do not require `build` (it would never report and would block every PR). The CI job formerly named `evidence-integrity` is now `publication-check`: remove the old name if it is listed. This work did not change any GitHub setting.
   The token of the scheduled task has no merge permission, no admin, no ruleset bypass and no `workflow` scope beyond what delivery needs.
5. **Auto-deploy workflow settings check.** GitHub Pages source is "GitHub Actions". Environment `github-pages`: deployment branches `main` only. Required reviewers on this environment would make every auto deploy wait for approval (NOT_MEASURED today). Check that `.github/workflows/deploy-pages.yml` and `auto-deploy-pages.yml` are as reviewed. Read the current values of the variables in step 7 (UNKNOWN until you do).
6. **Merge Phase 1.1.** A human merges the reviewed PR into `main`. The scheduled task and the agent never merge. With both variables unset or not enabled, the merge does not deploy.
7. **Enable auto deploy.** Repository variables (Settings, Secrets and variables, Variables). Both are needed, and neither is set by this repository:
   - `ADP_PAGES_DEPLOY_ENABLED` = `true` (existing switch)
   - `ADP_AUTO_DEPLOY` = `enabled` (new, second explicit condition)

   GA4 stays off: do not set `PUBLIC_GA_MEASUREMENT_ID`. Decide separately and explicitly if analytics is ever wanted.
8. **First publication check.** After the first merge with auto deploy on, check the Actions run, the smoke test and the live page, in EN and JA, and compare one updated article with the merged text (OPERATIONS_AND_RECOVERY_RUNBOOK.md, "First publication check"). Practice one rollback on a harmless change. Use a new chained update: a plain revert of an update PR is refused by the protected-history step (see "Rolling back a wrong article update").
9. **Scheduled task migration.** Update the Kiro Web scheduled task prompt as described in `SCHEDULED_TASK_MIGRATION.md`. Keep it disabled, run DRY_RUN once, read the report, then enable it. The migration of the 34 prepared updates is a separate PR path and is not a scheduled run: the cap of 3 new articles per run is not relaxed and does not count them.

To turn everything off: remove `ADP_AUTO_DEPLOY` (stops auto deploy), then `ADP_PAGES_DEPLOY_ENABLED` (stops the manual deploy too), then disable the scheduled task.
