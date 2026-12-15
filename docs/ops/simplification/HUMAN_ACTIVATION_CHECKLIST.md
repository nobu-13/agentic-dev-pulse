# Human activation checklist

Nothing below was done by this work. Settings were not read or measured (NOT_MEASURED). Do them in order. Until step 6, automatic deployment cannot run.

1. GitHub ruleset on `main` (Settings, Rules): require a pull request with at least 1 approving review, require status check `build`, block force pushes and deletion, and set **no bypass for the agent identity**. If the agent and the human share one GitHub identity, GitHub cannot tell their merges apart: use a separate agent identity or token without merge rights, or accept that "human merge only" is a convention. The code cannot enforce it.
   The CI job formerly named `evidence-integrity` is now `publication-check`. If a ruleset or branch protection lists the old name as required, remove it (or it hangs the PR as never reported); requiring `build` is enough.
2. Token of the scheduled task: no merge permission, no admin, no ruleset bypass, no `workflow` scope beyond what delivery needs.
3. GitHub Pages: source "GitHub Actions". Environment `github-pages`: deployment branches `main` only. Required reviewers on this environment would make every auto deploy wait for approval (NOT_MEASURED today).
4. Review once: `docs/ops/simplification/AUTOMATED_DEPLOYMENT_RUNBOOK.md` and OPERATIONS_AND_RECOVERY_RUNBOOK.md.
5. Kiro Web scheduled task: update the prompt as described in SCHEDULED_TASK_MIGRATION.md. Keep it disabled, run DRY_RUN once, read the report.
6. Repository variables (Settings, Secrets and variables, Variables). Both are needed, and neither is set by this repository:
   - `ADP_PAGES_DEPLOY_ENABLED` = `true` (existing switch)
   - `ADP_AUTO_DEPLOY` = `enabled` (new, second explicit condition)
7. GA4 stays off: do not set `PUBLIC_GA_MEASUREMENT_ID`. Decide separately and explicitly if analytics is ever wanted.
8. After the first merge with auto deploy on: check the Actions run, the smoke test and the live page. Practice one rollback (revert PR) on a harmless change.

To turn everything off: remove `ADP_AUTO_DEPLOY` (stops auto deploy), then `ADP_PAGES_DEPLOY_ENABLED` (stops the manual deploy too), then disable the scheduled task.
