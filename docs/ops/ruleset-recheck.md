# Ruleset recheck procedure (read-only)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Run this before a human registers a Scheduled Task (T6.6) or enables the deploy variable. The procedure only reads settings. Agents must not change any setting, ruleset or variable.

## Checks

Use `gh api` REST calls (GraphQL is not available in the agent sandbox). Replace `OWNER/REPO` with `nobu-13/agentic-dev-pulse`.

| # | Check | Command | Expected |
|---|---|---|---|
| 1 | Default branch protected by a ruleset | `gh api repos/OWNER/REPO/rulesets` | A ruleset targets the default branch with a pull request rule and a block on force push and deletion |
| 2 | Ruleset detail | `gh api repos/OWNER/REPO/rulesets/<id>` | Rules as in 1. Record bypass actors. |
| 3 | Workflow token default | `gh api repos/OWNER/REPO/actions/permissions/workflow` | `default_workflow_permissions` is `read` |
| 4 | Actions allowed | `gh api repos/OWNER/REPO/actions/permissions` | Record the allowed actions policy |
| 5 | Deploy variable unset | `gh api repos/OWNER/REPO/actions/variables` | No `ADP_PAGES_DEPLOY_ENABLED`, or its value is not `true`, until a human decides to deploy |
| 6 | Pages state | `gh api repos/OWNER/REPO/pages` | A 404 means Pages is not enabled. That is expected before T4.7. |
| 7 | Workflows in the repo | `ls .github/workflows` | Only `build.yml` and `deploy-pages.yml`. No `schedule` trigger. |
| 8 | Static test | `python3 -m pytest -q tests/adp/test_adp_automation.py` | Passes |

## Recording

Write the date, the commands, the status codes and a PASS or FAIL per row in `docs/evidence/phase-1/`. A call that returns 403 or 404 because of missing rights is `NOT_EXECUTED` for that row, not PASS. Reading rulesets may need repository admin rights, so a human may have to run rows 1 to 6.

## After the recheck

If every row is PASS, a human may register the Scheduled Task (T6.6). Any FAIL stops registration until it is resolved.
