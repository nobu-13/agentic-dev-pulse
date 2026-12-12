# WP5 autonomous operation readiness

Scope: the Scheduled Task path from collection to official publication, as defined in `docs/ops/scheduled-tasks/` (README, `run-prompt.md`, `aidlc.json`, `kiro.json`) and implemented in `src/adp`. No Scheduled Task was registered or run, no source was enabled, no network call was made, nothing was written to GitHub. Branch `feat/phase1-autonomous-mvp`.

Labels: EXECUTED (VERIFIED) means it ran in this audit with local code and synthetic or fake clients. SIMULATED means it ran against fakes or fixtures that stand in for the real system. UNVERIFIED means no real execution exists (UNKNOWN or NOT_EXECUTED).

## 1. What was run

| Run | Result | Label |
|---|---|---|
| `python3 -m pytest -q tests/adp/test_adp_scheduled_task.py test_adp_automation.py test_adp_oplog.py test_adp_operational_readiness.py test_adp_delivery_run.py test_adp_delivery.py test_adp_plan.py`, run twice in a row | 134 passed both times; `git status` shows no changed files after either run (no state leaks between runs) | VERIFIED |
| `PYTHONPATH=src python3 -m adp.cli scheduled-check` with the tracker repo and origin | `PASSED`, exit 0 | VERIFIED |
| Same with `--repo evil/other` | `FAILED_REPO_MISMATCH`, exit 2 | VERIFIED |
| `python3 -m adp.cli plan --package aidlc --out <dir>` against the real registry, run twice, no network | Both: `state=NOT_ENABLED outcome=COLLECTION_FAILED to_process=0`, 7 AI-DLC sources listed as disabled, `remote_writes: 0`. `diff -r` of the two output directories differs only in `generated_at` and `session_id` (timestamps). So the run is repeatable and a disabled REQUIRED source is never reported as NO_UPDATES | VERIFIED |
| Synthetic dry run record `docs/evidence/phase-1/quality-integration/scheduled-task-dry-run.md` | Existing evidence, not re-run beyond the tests above | REPORTED |

## 2. Stage table (12 stages)

| # | Stage | Where | Status | Evidence and gap |
|---|---|---|---|---|
| 1 | Collection | `plan` (`pipeline.plan_only`), adapters, `EndpointGuard` | SIMULATED. Real registry run EXECUTED up to NOT_ENABLED | All 17 sources are `enabled: false`, so no real fetch has happened under this code. Adapters ran against fake clients (`test_adp_collection.py`, `test_adp_adapters.py`). Real GitHub or HTTP behavior, rate limits, 403 and 429 handling: UNVERIFIED |
| 2 | Update detection | `plan.py` classification NEW, CONTENT_UPDATE, UNCHANGED, PENDING; `derive_outcome` | SIMULATED | `test_adp_plan.py`. NO_UPDATES requires state COMPLETE and every REQUIRED source OK (see WP4). Real-data detection: UNVERIFIED |
| 3 | Dedupe | Published hash, open PR set, orphan branch set (`remote_state.py`), Gate `already_published`, `open_pr` | SIMULATED | `test_adp_gate.py`, `test_adp_pipeline.py::test_duplicate_rerun_is_caught_by_gate`, `test_adp_managed.py`. Reading real open PRs and branches over the REST API has not run |
| 4 | AI analysis | `analyze-prepare`, Kiro agent writes `analysis-output`, `analyze-ingest` | SIMULATED for prepare and ingest. UNVERIFIED for the agent step in a Scheduled Task | Ingest validation is tested with fixture outputs. Real Kiro Web agent run, agent file access, time limit, credits: UNKNOWN. Committed AI-DLC analyses (`docs/evidence/phase-1/`) came from interactive agent sessions, REPORTED. Prompt injection hardening is missing in the instructions (F-SEC-02) |
| 5 | Evidence generation | `analyze-ingest`, `pinning.py`, `verify-refs` | SIMULATED | Pinned permalinks, quote checks and line hashes tested. `verify-refs` re-check against real pinned files is REPORTED in earlier evidence, not run here (needs network) |
| 6 | Quality Gate | `gate.run_gate`, re-run inside `deliver` | EXECUTED (VERIFIED) by tests | `test_adp_gate.py` and WP4 table. Runs fully offline |
| 7 | PR creation | `deliver`, `delivery.py` (`SimulatedRemote`, `GhApiRemote`) | SIMULATED. Real path UNVERIFIED | `test_adp_delivery_run.py::test_execute_delivers_payload_then_rerun_is_pending_not_a_second_pr` uses a simulated remote. `ADP_ENABLE_REMOTE_WRITES=1` plus `--execute` plus a non-local record are all required. The real GitHub REST path, branch protection response, token scope: NOT_EXECUTED |
| 8 | Human approval | PR review, `human_review` marker with digests, `publish-check` | EXECUTED (VERIFIED) for the machine side; human act UNVERIFIED | The code never writes the marker (WP4). No human approval of any real article exists in the repository. Not marked PASS |
| 9 | Official publication | `deploy-pages.yml` (manual, main only, `ADP_PAGES_DEPLOY_ENABLED`) | UNVERIFIED | Workflow read and policy tests run. It has never run: Pages is off and `data/site-data` holds no published index (`publish-check` exits 1, VERIFIED in WP4). The merge of PR #16 to `main` is also a precondition for the Scheduled Task itself (README row 1) |
| 10 | Failure stop and recovery | Failure codes, `FAILED_*` states, `STOPPED_*`, `branch_may_exist` | SIMULATED | Stop rules tested (`test_adp_scheduled_task.py`, `test_adp_delivery_run.py`): first failed record stops the command, exit 2 on unreadable remote state, no fallback to local `data/`. `scheduled-check` stopping a wrong repo is EXECUTED here. Real orphan-branch cleanup is a human step, never exercised |
| 11 | Rerun idempotency | Plan marks open PR, existing branch, published hash as PENDING or STOPPED | EXECUTED (VERIFIED) at plan and test level; real PR level SIMULATED | Two real-registry `plan` runs matched except timestamps. Test suite ran twice with identical results and no file changes. `test_rerun_after_delivery_is_blocked_not_duplicated`, `test_duplicate_rerun_creates_no_second_record`, `test_rerun_is_idempotent_and_creates_no_duplicates` cover delivery and records. Concurrent runs (two tasks at once, two open PRs touching `index.json`): README says merge one then re-run; not tested end to end |
| 12 | Logs and audit trail | `oplog.render_run_log`, `render_failure_issue`, credit record `adp-credit-record/v1` | EXECUTED (VERIFIED) by tests | Whitelisted codes only, redaction of tokens, keys, e-mail, local paths (`test_adp_oplog.py`). Where the log is stored in a real Scheduled Task, and whether Kiro Web exposes credits, are UNKNOWN. The credit field is `null` and `NOT_MEASURED` unless the platform reports it |

## 3. Observations

- Session cap: `plan-summary.json` for AI-DLC shows `session_cap: 5` (from the package `max_updates_per_session`), while the Scheduled Task passes `--latest-stable 3`. The definition and prompt both say 3 and the code refuses a value above the package cap, so this is consistent (INFERENCE from reading). No defect.
- Preconditions that block a first real run, all human: merge of PR #16, Ruleset recheck (`docs/ops/ruleset-recheck.md`), a reviewed PR enabling sources, registration (T6.6). The workflow cannot start without them and nothing here weakens them.
- `kiro.json` stays `NOT_REGISTERED`: the Kiro package would fail daily until its divisions have sources (documented, REPORTED).
- Gap: failure Issue creation, `ORPHAN_BRANCH` reporting and three-failure escalation are documented as run behavior, but the Scheduled Task prompt is an instruction to an LLM agent, so compliance is not enforced by code. `adp.oplog` renders text only. Finding F-OPS-01 (P2).
- Gap: no end-to-end test chains `plan`, `analyze-prepare`, `analyze-ingest` and `deliver` over the same output directory with a fake agent output twice. Individual steps are tested. Finding F-OPS-02 (P3).
- Bundle and agent output stay in a temp directory outside git. Deleting nothing is required for a rerun.

## 4. Verdict

The machine-checkable parts (Gate, dedupe, publish-check, failure codes, redaction, repo guard) are EXECUTED or SIMULATED and pass. The parts that depend on real platforms (Kiro Web agent run, real GitHub write path, Pages deployment, human review) are UNVERIFIED and are not claimed as passing. Autonomous operation is not demonstrated; it is designed, inert and gated on human steps.
