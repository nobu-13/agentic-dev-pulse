# WP8 Repository Governance Proposal

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

This restates and extends `docs/design/phase-2/wp2b-1/governance.md` for WP8. No CODEOWNERS file was added and no repository setting was changed. Agents must not change settings (`docs/ops/ruleset-recheck.md`). The facts below come from that earlier document (read-only `gh api` on 2026-12-12) and were not re-read for this draft, so they may be stale.

## 1. Known state (as recorded in wp2b-1)

Ruleset `main-human-gate` is active with deletion, non_fast_forward and pull_request (1 approving review) rules, no bypass actors. No required status checks. No CODEOWNERS. No classic branch protection.

## 2. Proposed changes for a human to decide

| Item | Proposal | Status |
|---|---|---|
| Required status check `build / python` | Add, so the strict evidence guard can block a merge | NOT APPLIED |
| CODEOWNERS for guard code, guard tests, `docs/evidence/`, `.github/` | Add the content proposed in wp2b-1 | NOT APPLIED |
| `require_code_owner_review` | Decide after CODEOWNERS exists. With one human owner, an owner-authored PR cannot get an owner approval, so the owner must weigh this | NOT DECIDED |
| Kiro-specific paths (`src/adp/permission_gate.py`, `kiro_backfill.py`, `kiro_scope.py`, `kiro_view.py`, `sources.json`, `docs/ops/scheduled-tasks/kiro.json`) | Add to CODEOWNERS so changes to gate behavior, source enablement and the task definition need the owner | PROPOSED |
| Separate strict guard CLI step in `build.yml` | Later WP | NOT DECIDED |
| Tag protection | Optional | NOT DECIDED |

## 3. WP8 specific rules

- A `sources.json` change that moves a real Kiro source away from `UNCONFIRMED` or `enabled: false` is reviewed by the human on its own, not bundled with code.
- The `run_state` block of `kiro.json` still points to the AI-DLC run state file. Fixing it is a reviewed change at WP8.
- Agents never register Scheduled Tasks, merge, or deploy.

## 4. Human controls that remain

Reading diffs of protected paths, choosing the merge method, approving ruleset changes.
