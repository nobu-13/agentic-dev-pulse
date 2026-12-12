# Phase 1 Pre-Acceptance Finalization: Final Report

Language: English with Japanese headings. 日本語見出し付きの英語レポート。
Labels: VERIFIED (run in this task), REPORTED (stated by the orchestrator or a file, not re-run), INFERENCE, UNKNOWN, NOT_EXECUTED.
Three states stay apart: IMPLEMENTED, VERIFIED, HUMAN-APPROVED. **Nothing in this report is human-approved.** This report holds the currently valid results. Earlier reports keep their historical numbers and point here.

> Later work: see `docs/design/phase-1/operational-readiness/final-report.md` (Operational Readiness: `deliver`, fact-checked AI-DLC analysis, Kiro policy, runbook, npm audit). Its test counts supersede the numbers below; the numbers below stay as the historical record of this task.

## 1. SHA record / SHA記録

| Item | Value | Label |
|---|---|---|
| main SHA | `aaa1d5e0965976c0d3adaf2cb2e2bb28bc4c965c` | REPORTED (orchestrator) |
| Starting HEAD of this task | `a32ab11502e6f718e3ba1e376eb29c64065e1f68` (clean, local equal to remote) | REPORTED (orchestrator) |
| **Tested SHA** (all counts below ran on this tree) | `26c573a0631c696b12facdf9d28924c2c460d66d` | VERIFIED (`git rev-parse HEAD` before and after the runs, clean tree) |
| Report commit | `6dd2bbca07f52d3501da0f8edb6604e040cec0f8` | VERIFIED (`git rev-parse` after the commit) |
| Final HEAD | the newest line of `git log --oneline -1` | see section 11 |
| PR | Draft PR #16, not touched; nothing was pushed | REPORTED |

A commit cannot contain its own SHA. The tested SHA is the last commit that changes code, tests or site files. The **docs-only follow-up commits** (this report, then the record of the report SHA) change only this report. `git diff 26c573a HEAD --stat` must list only `docs/design/phase-1/pre-acceptance/final-report.md` (check it yourself). So the counts of the tested SHA apply to the final HEAD for code and site files.

## 2. Test results at the tested SHA / テスト結果

| Command | Result | Label |
|---|---|---|
| `python3 -m pytest -q` | **725 passed, 789 subtests passed** (was 674 at `40fa5e9`; +51 tests: 50 in `tests/adp/test_adp_pre_acceptance.py`, 1 in `test_adp_publish_check.py`) | VERIFIED |
| `cd site && npm ci && npm test` (vitest) | 7 files, **87 passed** (unchanged) | VERIFIED |
| `ASTRO_TELEMETRY_DISABLED=1 npm run build` | **12 pages** built | VERIFIED |
| `ASTRO_TELEMETRY_DISABLED=1 npx astro check` | **0 errors, 0 warnings, 0 hints** | VERIFIED |
| `python3 -m adp.cli publish-check` | REJECTED `NO_PUBLISHED_INDEX`, exit 1 (fails closed, `data/site-data` does not exist; expected) | VERIFIED (run again after the last code change) |
| `"enabled": true` in `sources.json` | 0 sources enabled | VERIFIED (at `bb2ee36`; no later change to `sources.json`) |
| `git ls-files` for `analysis-input/` | 0 tracked bundles | VERIFIED (at `bb2ee36`) |
| `ruff check src --select F,E9` | passed | VERIFIED |
| Browser viewport test (360/375/768/1440) | NOT_EXECUTED. Chromium unavailable; no download was retried | NOT_EXECUTED |
| `npm audit` | 8 findings, unchanged, no SemVer-compatible fix | VERIFIED |

The regression items asked for are covered by named tests in `tests/adp/test_adp_pre_acceptance.py` (quote total, retention manifest, coverage anomalies, publication boundary together with `test_adp_publish_check.py`, Scheduled Task definition consistency).

## 3. Work packages / WP別結果

| WP | Result | Label |
|---|---|---|
| WP1 Quote volume and old input | Validator enforces 200 per quote, 1,500 per record, no unused or duplicate quote. Numbers are a **project standard, not a legal limit** (`quote-policy.md`). Records keep trace data. Old `analysis-input` bundles removed (option C) with a manifest | IMPLEMENTED, VERIFIED by tests; option C not human-approved |
| WP2 Known defects | Five defects fixed (section 6). Existing remote-state and GitHub delivery code re-checked by code reading and existing tests; no new PoC | IMPLEMENTED, VERIFIED by tests (fake clients); real remote NOT_EXECUTED |
| WP3 Final analysis | Both AI-DLC versions re-analyzed; v2.11.4 lines 211 to 246 read; 2 CONTEXTUAL items per version; bilingual review table | IMPLEMENTED; fact accuracy UNCONFIRMED_PENDING_HUMAN_REVIEW |
| WP4 Kiro package and operation policy | Division scheme kept; Gate not weakened; Kiro Scheduled Task not registered; AI-DLC early operation is not MVP or Public Beta completion | IMPLEMENTED (docs, config tests) |
| WP5 Acceptance preparation | Local steps added to `docs/ops/ui-browser-check.md`; npm audit re-triaged in `docs/ops/npm-audit-triage.md` | IMPLEMENTED (docs); browser test NOT_EXECUTED |
| WP6 Final regression and reports | This section, section 2, `tasks.md` section "Pre-Acceptance Finalization", pointer note in the older report | IMPLEMENTED |

## 4. Quote volume and retention (WP1) / 引用量と旧入力

| Record | Quotes before | Characters before | Claims before | Quotes after | Characters after | Longest | Claims after |
|---|---|---|---|---|---|---|---|
| aidlc-release-v2.11.5 | 34 | 3,198 | 51 | 15 | 1,140 | 133 | 27 |
| aidlc-release-v2.11.4 | 34 | 3,794 | 51 | 14 | 1,337 | 145 | 28 |

VERIFIED by counting the outputs and the exported records (`aidlc-final/site-data`); every quote has `file_line`, `source_line_sha256`, `quote_sha256`, `source_content_sha256`. A commit SHA of the CHANGELOG read is not available (the contents API on the default branch gives none); the file hash is kept instead (`quote-policy.md`). Claims were cut or made UNKNOWN where a short quote could not support them; claims dropped are listed in the review table.

Retention option C: three files removed in commit `081822e`: `functional/aidlc-agentic/analysis-input/aidlc-release-v2.11.5.json` (26,773 bytes), `.../aidlc-release-v2.11.4.json` (27,060), `functional/kiro-crew-agentic/analysis-input/kiro-release-v0.14.3.json` (5,813). Manifest: `docs/evidence/phase-1/quality-integration/input-retention-manifest.json` (SHA-256 and `input_sha256` of each file, sources, scope, counts, reason). The hash can no longer be recomputed from the tree. The files stay in Git history (last present at `a32ab11`) and in earlier clones. No history rewrite, no force push, no Phase 0 evidence change (VERIFIED: no diff under `docs/evidence/phase-0` against main). The old `aidlc-reanalysis/` outputs (3.2 to 3.8 KB of quotes each) stay as history and are marked superseded.

## 5. AI-DLC final analysis (WP3) / 分析結果

Path: `docs/evidence/phase-1/pre-acceptance/aidlc-final/` (`review-table.md` is the bilingual table for a human, `analysis-output/*.json`, `input-manifest.json`, `ingest-summary.json`, `gate-result.json`, `site-data/`, `README.md`).

- Both outputs ACCEPTED by `analyze-ingest` (Python validator), gate REVIEW (only `review.unknowns`). VERIFIED.
- The agent wrote the analysis. Model name UNKNOWN. The check of claims against quotes is by the same agent, not independent and not human. Bundles stayed outside git (temp area).
- v2.11.4: lines 104 to 246 read (107 non-blank lines, 9 chunks, none unread). The earlier gap (lines 211 to 246) is closed. The prepare budget was raised by the new `--max-input-chars` option (default unchanged).
- AWS impact: 2 CONTEXTUAL_IMPACT items per version (CI job exit codes and Kiro plugin rebuild for v2.11.5; `infra` plan writing CDK or Terraform behind a code plan approval and the Kiro harness rename for v2.11.4), each with assumed context, conditions and unverified items. 0 DIRECT_IMPACT. The third weak item of each version was dropped.
- Human fact check: NOT_DONE.

## 6. Defects fixed (WP2) / 修正した不具合

| Defect | Fix | Tests (`tests/adp/test_adp_pre_acceptance.py` unless noted) |
|---|---|---|
| `_check_coverage` accepted a bundle with a found section and no chunks, and an empty declared chunk list | Rejected for prompt v2 bundles; legacy bundles still need no coverage | `test_found_section_without_chunks_is_rejected`, `test_empty_declared_chunk_list_is_rejected`, `test_legacy_bundle_without_chunks_still_needs_no_coverage` |
| Unknown chunk status accepted | Explicit status check (`ANALYZED` or `UNANALYZED`) | `test_unknown_chunk_status_is_rejected` |
| Run prompt had no handling for an unreadable remote state | Step 5 and 7 of `run-prompt.md`, `aidlc.json`, `kiro.json`, README: stop with `FAILED_REMOTE_STATE`, no fallback to local `data/` | `test_run_prompt_handles_remote_state_failure_and_target_check`, `test_remote_state_failure_exits_2_with_the_message_the_run_prompt_names[plan, analyze-prepare]` |
| No validation of the target repository of a Scheduled Task | `adp.scheduled.verify_target` and `adp.cli scheduled-check` (tracker only, never the upstream, clone origin checked); prompt step 2 runs it (`FAILED_REPO_MISMATCH`) | `test_target_check_accepts_only_the_tracker`, `..._rejects_other_or_malformed_repos`, `..._rejects_wrong_clone_origin`, `..._rejects_definition_with_foreign_clone_command`, `test_scheduled_definitions_prompt_and_cli_agree_on_target_and_failure_codes` |
| Dry-run data could be taken for published data | `local_dry_run` and `registry_overrides` in `index.json` and detail labels when `--local-enable` was used; `publish-check` rejects it (`LOCAL_DRY_RUN`); ingest summary records it | `test_local_dry_run_is_labelled_and_never_publishable`, `test_final_site_preview_is_labelled_dry_run_and_never_publishable`, `test_local_dry_run_index_or_detail_is_rejected` (`test_adp_publish_check.py`) |

Existing remote-state and GitHub delivery: checked by reading `cli.py` (remote read failure exits 2 before any write; `GhApiRemote(enabled=True, env={})` refuses writes) and by the existing suites `test_adp_pagination.py`, `test_adp_delivery.py`, `test_adp_managed.py` (fake clients, pass). No real GitHub write was made. Real remote behavior beyond earlier read-only runs: NOT_EXECUTED.

## 7. Kiro package and operation policy (WP4)

Divisions (IDE, CLI, Web, Crew, Powers) stay inside the `kiro` package; only Crew is verified (`test_kiro_divisions_unchanged_and_only_crew_verified`). The Completeness Gate is not weakened (existing `test_adp_division.py`). No Scheduled Task is registered and no source is enabled (`test_no_scheduled_task_is_registered_and_no_source_is_enabled`). An AI-DLC early operation is possible but does **not** satisfy the original two-package MVP completion condition or the Public Beta start condition (`docs/ops/scheduled-tasks/README.md`, `tasks.md`, this report). Final human approval stays pending.

## 8. Acceptance preparation (WP5)

Steps: `docs/ops/ui-browser-check.md`, section "Acceptance check on your own machine" (site start, 360/375/768/1440 px, filters, ja/en, detail, technical analysis, related items, publication boundary). npm audit: `docs/ops/npm-audit-triage.md`, section "Pre-acceptance re-check" with impact by build, dev, CI/CD and public site, and the accept, mitigate or fix options a human must choose from. No major upgrade, no lockfile change.

## 9. Not executed or not done / 未実施

- Browser viewport test: NOT_EXECUTED (Chromium unavailable).
- Real scheduler run, real deploy, real PR creation, real Crew collection beyond one page: NOT_EXECUTED.
- Human fact check of the AI analyses, human decision on retention option C, quote standard and Crew package definition: NOT_DONE.
- Lint beyond `--select F,E9`: deferred. Vitest sits in `dependencies`: noted, not changed.
- Old `aidlc-reanalysis/` outputs keep the larger quote volume as history.

## 10. Remaining Human Gates / 残るHuman Gate

T1.6, T3.2, T3.6, T3.8, T4.6, T4.7, T5.3, T5.4, T6.6, T6.7; fact check with `review-table.md`; acceptance of retention option C and of the quote standard; Kiro package definition; npm audit decision (accept, mitigate or fix); final approval. None is recorded as approved.

## 11. Commit record / コミット記録

Local commits of this task (nothing pushed), oldest first:

| SHA | Message |
|---|---|
| `081822e` | docs: replace old analysis-input bundles with a retention manifest and add quote volume policy (WP1) |
| `9db23b5` | feat: enforce quote volume policy and record trace data (WP1); fix coverage, dry-run label and target repo checks (WP2) |
| `e0cf4cf` | feat: final AI-DLC v2.11.5/v2.11.4 analysis within the quote budget, v2.11.4 lines 211-246 read, bilingual review table (WP3) |
| `f19e242` | docs: keep Kiro product divisions, state that AI-DLC early operation is not MVP or Public Beta completion (WP4) |
| `331bc66` | docs: acceptance check steps and npm audit re-triage with decision input (WP5) |
| `bb2ee36` | docs: reconcile tasks.md with the pre-acceptance work, add report stub and pointer note in the old report (WP6) |
| `26c573a` | test: pin the remote-state failure exit code and message that the run prompt relies on (WP2). **Tested SHA** |

WP1 and WP2 code share `9db23b5` because the hunks in `agentic.py` and `cli.py` interleave. The report commit `6dd2bbc` and the SHA follow-up commit (the final HEAD, which wrote the report SHA into section 1) come after the tested SHA; read the final HEAD from `git log --oneline -1`.
