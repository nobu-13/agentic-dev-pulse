# Phase 2 migration handoff (PR #18 on the simplified branch)

Purpose: tell the person who rebases or merges PR #18 (`feat/phase2-kiro-information-pipeline`) what breaks on the simplified branch and what to change. Nothing here was applied to PR #18.

## What was tried

| Item | Value |
|---|---|
| PR #18 head | `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` |
| Merge base with main | `e2aea21c420b76867e6718f86115508d95a11359` |
| Trial A | simplified branch HEAD merged with PR #18 (`git merge --no-commit --no-ff`) in a throwaway worktree outside the repository, temporary local branch deleted afterwards |
| Trial B (control) | the same merge on PR #19 start `21469a8`, before any simplification |
| Pushes, commits to real branches, changes to PR #18 | none |

Merge result: one textual conflict, `tests/adp/test_adp_technical_evidence_audit.py` (both sides edited the same assertion). The trial resolution takes the PR #18 side. It is saved as `implementation/phase2/conflict-resolution-technical-evidence-audit.patch` in the report folder. The auto-merged files are `.github/workflows/build.yml`, `schemas/sources.schema.json` and `src/adp/registry.py`.

## Test result of the trial

| Trial | Passed | Failed | Skipped |
|---|---|---|---|
| A: simplified + PR #18 | 4,779 | 15 | 2 |
| B: PR #19 start + PR #18 | 4,839 | 16 | 2 |

Fifteen of the failures occur in both trials. Trial B has one more (`test_hardcoding_audit_is_deterministic_and_pinned`), which the simplification fixed by removing a pinned audit. No failure is caused only by the simplification. No real defect was found.

## Classification of every failure (trial A)

| # | Test | Cause | Class | Fix on the PR #18 side |
|---|---|---|---|---|
| 1 | `test_adp_candidate_lineage.py::test_approved_data_and_registered_evidence_are_unchanged` | `git status` of `docs/evidence` shows the staged `docs/evidence/phase-2` files of the uncommitted trial merge | obsolete baseline-diff (trial artifact) | none expected after a real commit; confirm after the merge commit |
| 2 | `test_adp_semantic_claim.py::test_approved_records_untouched` | same as 1 | obsolete baseline-diff (trial artifact) | same as 1 |
| 3 | `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations` | the PR #18 evidence guard has a closed list of files under `docs/evidence` and reports `docs/evidence/ledgers/phase-1.1.json`, `trust-anchor.json` and `phase-1.1/content-quality-hardening-r2/*` as UNEXPECTED_FILE | old ledger dependency | add the three prefixes to the guard's allowlist, or drop the ledger-specific rules and keep only "phase-0, phase-1, phase-1.1 files are unchanged" |
| 4 | `test_adp_evidence_guard_strict.py::test_P07_real_tree_strict_check` | same as 3 | old ledger dependency | same as 3 |
| 5 | `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` | `PHASE1_PREFIXES` does not list `docs/evidence/ledgers/phase-1.1.json` and `trust-anchor.json` | old ledger dependency | same as 3 |
| 6 | `test_adp_evidence_guard_strict.py::test_S32_ci_fetches_full_history_for_the_python_job_only` | the test pins the whole text of `build.yml` apart from the `fetch-depth` lines | excess fixed hash (a pinned file) | pin only what the test is about: `fetch-depth` in the python job |
| 7 | `test_adp_evidence_guard_strict.py::test_S37_nothing_in_the_test_run_can_switch_strict_mode_off` | the repository root has a `conftest.py` (PR #19) and the test forbids one | PR conflict, not caused by simplification | allow the root `conftest.py` that sets only `ADP_FAIL_ON_SKIP`, or check that it does not touch `ADP_EVIDENCE_STRICT`, `CI`, `GITHUB_ACTIONS`. Since the trial, `tests/adp/conftest.py` also exists (see "Changes since the trial"); the test forbids a conftest in `tests/adp` too |
| 8 | `test_adp_ops_integration_negatives.py::test_no_python_module_launches_an_ai_run_...` | the new module `src/adp/evidence_guard.py` starts git processes and is not in the allowlist | obsolete baseline-diff (allowlist) | add `evidence_guard.py`; the test already checks that every call is git |
| 9 | `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | pins the git blob id of `src/adp/agentic.py` | excess fixed hash, old prompt generation dependency | delete the blob pin; the prompt contract is checked by `tests/adp/test_adp_generator_contracts.py` |
| 10 | `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once` | the script inventory (`scripts/`) differs from the PR #18 audit | obsolete baseline-diff | regenerate the script classification on the merged tree |
| 11 | `test_adp_wp6_review_r1.py::test_every_script_is_classified_once_and_matches_the_static_scan` | same as 10 | obsolete baseline-diff | same as 10 |
| 12 | `test_adp_wp6_review_r1.py::test_no_script_writes_to_phase_0_and_data_writers_are_known` | same as 10 | obsolete baseline-diff | same as 10 |
| 13 | `test_adp_wp6_review_r1.py::test_audit_counts_follow_the_stated_rule` | counts (76, 64, 42, 2) against the pinned (43, 42, 31, 2) | obsolete baseline-diff | same as 10 |
| 14 | `test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged` | pins the sha256 of `docs/ops/scheduled-tasks/kiro.json`, which changed (PR #19 and the simplification, step 15 of the prompt) | excess fixed hash | check `enabled: false` and "not registered" only; drop the digest |
| 15 | `test_adp_wp71_ops.py::test_kiro_task_aidlc_run_state_references_match_the_audit` | JSON path references of the prompt differ after the prompt edit | old prompt generation dependency | compare against the current prompt, or retire the check and keep `tests/adp/test_adp_run_state.py::test_prompt_names_real_commands_and_flags_and_registers_nothing` |

No failure was classified "real defect" and none is a "retired contract dependency" (no PR #18 test imports a retired module: `verification_receipt`, `anchor_approval`, `evidence_integrity`).

## Changes since the trial

The trial ran on `56a0800`. Phase 1.1 final release prep added the following afterwards. None of it changes the 15 failures above or adds a new failing class on the simplified branch alone. Only the first item adds a second reason to a failure that is already listed.

| Change | Effect on a PR #18 merge |
|---|---|
| `tests/adp/conftest.py` (commit `e5a676d`): an autouse fixture that removes `GITHUB_ACTIONS`, `GITHUB_REF`, `GITHUB_EVENT_NAME`, `GITHUB_BASE_REF`, `GITHUB_HEAD_REF` through `monkeypatch.delenv` | Row 7 (`test_S37...`) forbids any `conftest.py` under `tests/adp`, so it fails for this file as well as for the root one. The fixture is needed by the main-context guard tests, so keep it. Change the PR #18 test to allow these two conftest files. Its second rule (no `delenv` line that names `GITHUB_ACTIONS`) is not triggered, because the fixture loops over a list of names |
| `.github/workflows/build.yml` edits (`3a19f2e`, 5 lines) | Row 6 already pins the whole text of the file and fails; apply the row 6 fix and the pin no longer matters |
| `docs/ops/scheduled-tasks/{aidlc,kiro}.json` and `run-prompt.md` edited again (`3a19f2e`) | Rows 14 and 15 already fail for this file and are fixed the same way |
| `src/adp/approval_check.py` (20 lines), `scripts/closure_content_revisions.py` (+72 lines, no new script file), new tests, new candidate set `docs/ops/phase-1.1-final-release-candidates/` | The script inventory has the same files (rows 10 to 13 unchanged). The candidate set is under `docs/ops`, not `docs/evidence`, so rows 1 to 5 are unchanged. No PR #18 test was re-run on `HEAD`: this table is a static review, not a measurement |

## Impact of the final publication closure

| Change | Effect on a PR #18 merge |
|---|---|
| `publish-check --base-ref` and `build.yml` (M allowed on `data/site-data/updates`, validated; M still forbidden on `data/updates`) | Phase 2 must not edit published details except through the update path (`supersedes_content_sha256` chain, `content_revision`). `publish_check.py` now runs `git` through `subprocess`, so the allowlist in `tests/adp/test_adp_ops_integration_negatives.py` names it (git only). |
| Candidate Gate accepts LEGACY `v3-s` and `v3-t` stamps; registry set `final-release` is canonical for v0.1.8 | Tests that compare the registry with `candidate_lineage.measure()` undo that one edit. Not an issue for PR #18 unless it reads the registry. |
| 27 content updates in `data/` | Tests that pin "data/ unchanged" use the registered era helpers in `tests/adp/adp_helpers.py`. PR #18 tests that read approved records must do the same. |
| `scripts/phase1_1_review_build.py` reads the registry canonical set, `--candidates-dir` selects a fixed set | PR #18 vitest or pytest code that runs the review build must pass `--candidates-dir` if it asserts old WP9 content. |
| Not re-run on a PR #18 merge | Static review, not a measurement. |

## Impact of the integration with main (PR #21)

Static review of PR #18 head `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (still open, read by `git` and `gh api` only) against the merged tree (main with PR #21 plus PR #19). Not a pytest run.

| Item | Result |
|---|---|
| Files of PR #18 outside `docs/` and `tests/` | `build.yml`, `schemas/*`, `site/*` Kiro view files, `src/adp/kiro_*.py`, `evidence_guard.py`, `permission_gate.py`, `adapters.py`, `registry.py` |
| Files of PR #21 (`trust.py`, `handoff*.py`, `cli.py`, `delivery.py`, `run-prompt.md`, `aidlc.json`, `kiro.json`, `human-handoff-runbook.md`) that PR #18 touches | none |
| `git merge-tree` of the merged tree with PR #18 | one textual conflict, the same `tests/adp/test_adp_technical_evidence_audit.py` as before. `build.yml`, `schemas/sources.schema.json`, `src/adp/adapters.py` and `src/adp/registry.py` merge cleanly |
| New risk from PR #21 | The allowlist test for modules that start processes (`test_no_python_module_launches_an_ai_run_...`) now also names `trust.py`, `handoff_delivery.py` and `publish_check.py` (git only). Add `evidence_guard.py` to the same list (row 8). A PR #18 module that starts a process other than git must not be added |
| Prompt Contract | PR #18 does not edit the prompt or the generator contracts. Rows 14 and 15 still apply to the `kiro.json` and prompt pins |

Verdict is unchanged: MIGRATION_REQUIRED, with the same 15 test and allowlist edits. Rows 14 and 15 also meet the PR #21 prompt text, so compare with the current prompt, not a digest.

## Steps for the merger

1. Merge or rebase PR #18 onto the simplified branch (after PR #19 reaches main). Resolve `tests/adp/test_adp_technical_evidence_audit.py` as in the saved patch, then add the ledger prefixes to `PHASE1_PREFIXES`.
2. Apply the fixes in the table (rows 3 to 15). They are test and allowlist edits on the PR #18 side. No production module of the simplified branch has to change.
3. Do not add a new fixed hash for `agentic.py`, `kiro.json` or `build.yml`. Check the property the test is about.
4. Run `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q`. Expected: no failure from rows 1 and 2 once the merge is a real commit.
5. Keep the delivery rule: Phase 2 delivery must go through `adp.delivery_run.build_files`, which writes the `PR_MERGE` marker. Phase 2 code must not write `human_review` by itself.
6. The simplified publication boundary applies to Phase 2 sources unchanged: `publish-check --merge-context main` on main, `pr` on a PR branch.

## Verdict

MIGRATION_REQUIRED: PR #18 does not run green on the simplified branch without the test and allowlist edits above. The edits are limited to PR #18 tests and `evidence_guard` data. This was measured by a trial merge, not estimated. Rows 1 and 2 were not rerun as a committed merge.
