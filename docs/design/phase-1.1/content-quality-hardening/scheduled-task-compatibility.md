# Scheduled Task compatibility (WP12)

Scope: does Phase 1.1 change what the Kiro Web Scheduled Task does? The real Scheduled Task was not inspected or changed (agents cannot). Only repository files were read: `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `src/adp/scheduled.py`, `run_state.py`, `delivery_run.py`, `docs/ops/scheduled-run-state.md`. Nothing is registered in this repository either (README of the folder says so).

## Result

| Question | Answer | Basis |
|---|---|---|
| Does the task read any file Phase 1.1 added or changed? | No. The run uses `plan`, `analyze-prepare`, `dual-*`, `run-state-*`, `deliver`. Phase 1.1 touched none of `scheduled.py`, `run_state.py`, `delivery_run.py`, `agentic.py`, `dual.py`, `approval_check.py`, `generator_contracts.py` (`git diff e2aea21 HEAD --name-only` lists none of them) | git diff |
| Does Phase 1.1 change the Quality Gate or its contract fingerprint? | No. `PHASE11_RULES` in `quality.py` is separate from `CONTENT_RULES` and is not called by the Gate. The generator contract tests pass (14) | `regression-results.md` |
| Do the schema additions break agent output? | No for the existing flow. `aws_impact_class` and `basis_i18n` are optional properties added to `agentic-analysis.schema.json` and `update-record-v2.schema.json`. Existing outputs validate (pytest 1873 passed). A future agent that writes them is not asked to by the prompt | schema diff, pytest |
| Does the run read `docs/evidence/phase-1.1/` or the 34 candidates? | No. Candidates are unregistered review material, outside `data/` | run-prompt steps 5 to 14 |
| Is the committed run state affected? | `run-state-verify` PASSED. `evidence/runs/` does not exist yet, so there is nothing to conflict with | `regression/run-state-verify.log` |
| Definition check | `scheduled-check` PASSED for `aidlc.json` | `regression/scheduled-check-aidlc.log` |
| `packages/*/package.json` changed | Yes: Japanese note fields added (`repository_note_ja`, Kiro `note_ja`). `session_cap` and sources are not touched | git diff |

## NO_UPDATES versus fetch failure

The prompt and the code already separate them. `plan.py` returns COLLECTION_FAILED for any package state other than COMPLETE, and NO_UPDATES only when every REQUIRED source is OK and the scope is exhaustive. Step 5 and step 6 of the prompt say a REQUIRED source failure is never NO_UPDATES, HTTP 403 and 429 are not retried, and the local `data/` is never a fallback. Covered by `tests/adp/test_adp_plan.py` and `test_adp_scheduled_task.py` (84 passed with prompt injection tests). A real run was NOT_EXECUTED, so scheduler-side behaviour (clone permission, sub-agent start, time limit, credits) stays UNKNOWN.

## Scope per run

A run analyzes only new or changed candidates: `run-state-decide` skips published (same content hash), open-PR, orphan-branch and complete-state items, and the session cap is 3 updates. The 34 published articles are never re-audited or re-analyzed per run. The Phase 1.1 candidates are a one-off human review package and are not part of any run. This is now stated in the prompt notes (see below).

## Stale text found and fixed in the repository

`run-prompt.md`, Notes, said "With all 17 sources `enabled=false` (current state), step 3 ends the run as NOT_ENABLED". `sources.json` has 3 sources enabled (`aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`), the folder README and `publication-runbook.md` already say so. The note was replaced with the current state, the condition under which NOT_ENABLED applies (a REQUIRED source of the package is disabled, which is every `kiro` run today), the per-run scope, and the fact that `aidlc-release-notes` stays disabled. No instruction step was edited. The pytest suites that pin the prompt (scheduled task, run state, prompt injection) pass after the edit (105 passed).

The real Scheduled Task prompt in Kiro Web was NOT changed and was not read. If a human pasted an older version of this prompt there, the same stale note may exist in the real task. That is unverified.

## Open points

- Human: when the Phase 1.1 candidates are approved they need a new Approval Manifest and registry entries; a scheduled run would then see them as published content (same content hash logic). No change to the task is needed for that.
- If `PHASE11_RULES` are wired into the Gate, the generator contract generation changes, and `run-state` states persisted under the old generation would need the migration rules of `scheduled-run-state.md`. Not done, so not a current risk.

## Final closure update (WP3, WP4)

- The Phase 1.1 rules now run at candidate generation through `adp.candidate_gate`, which wraps the unchanged Quality Gate. `gate.py`, the generator contract generations and `adp-gate/2` are unchanged, so the open point above about migrating run states does not apply. The Scheduled Task definitions and the run prompt steps are unchanged; a BLOCK candidate ends step 12 with FAILED_VALIDATION (exit 1) and step 14 refuses it (REFUSED_GATE).
- Prompt contract: the wire identifier stays `agentic-analysis-prompt/v3`; the Phase 1.1 semantic change is registered as prompt contract generation `prompt-contract-v3-s`. See `final-closure/prompt-contract-version.md`.
