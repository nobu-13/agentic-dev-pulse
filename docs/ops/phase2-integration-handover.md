# Phase 2 integration handover (OPS-009)

Status: PROPOSED (handover note, not a formal contract). Nothing here changes PR #18 or PR #19, and no merge was made into any branch.

## Recommended order

1. OPS hotfix branch (`fix/ops-scheduled-pipeline-integrity`).
2. Phase 1.1 PR #19.
3. Phase 2 PR #18, only after an integration fix commit is made on PR #18 (agreed). PR #18 is not merged as it stands.

## Known incompatibility of PR #18 (stated plainly)

- PR #18 pins the git blob SHA of `src/adp/agentic.py`. The OPS hotfix and PR #19 both change that file, so the pin no longer matches once either is merged first. A simple update of the pinned SHA is not an accepted fix. Re-pinning is allowed only under the conditions in "Conditions to re-pin the blob SHA" below.
- The Evidence guard that PR #18 adds conflicts with PR #19: both edit the same assertion in `tests/adp/test_adp_technical_evidence_audit.py`, and the guard does not know the Phase 1.1 evidence paths and ledgers from PR #19. The guard must be extended deliberately. It must not be loosened to make tests pass.
- Recommended order: OPS hotfix, then PR #19, then PR #18 after the integration fix. PR #18 and PR #19 are not modified by the OPS branch.

## Known incompatibility of Phase 1.1 PR #19 with the formal contract edit (newly found)

Found by local trial merges in temporary worktrees (since removed). Nothing was kept, and neither PR #19 nor any evidence was changed.

- PR #19 head `45f7323a29ac11fe5db8c8df8db0c5e24b7e06f4`. The earlier hotfix HEAD `65fcddd` (before the formal contract edit of `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `kiro.json`) merged with PR #19 cleanly: 2581 passed, 2 skipped.
- The current hotfix branch merged with PR #19 has no textual conflicts, but 84 tests fail and 33 error (2485 passed).
- Cause: `PROMPT_CONTRACTS` in `src/adp/generator_contracts.py` of PR #19 has a CURRENT entry, `prompt-contract-v3-s`, that pins `run_prompt_sha256` (`cc1ca518...`, the sha256 of the `run-prompt.md` bytes in PR #19). After the merge, `run-prompt.md` differs, so `current_prompt_contract()` raises `PROMPT_CONTRACT_STALE` ("docs/ops/scheduled-tasks/run-prompt.md changed without a new prompt contract generation").
- That CURRENT `run_prompt_sha256` is stamped into 112 committed PR #19 files: `docs/ops/phase-1.1-crew-candidates/*`, `docs/ops/phase-1.1-revision-candidates/*`, two `docs/evidence/phase-1.1` files and three phase-2-integration patch texts.
- Trial only: replacing the pinned hash with the merged file's hash leaves 7 failures: `tests/adp/test_adp_final_closure_candidate_gate.py::test_scheduled_task_definitions_are_unchanged` (PR #19 pins the scheduled definitions), `tests/adp/test_adp_semantic_claim.py::test_candidates_regenerate_identically`, and five cases of `tests/adp/test_contextual_type_contract.py::test_candidate_gate_blocks_a_resealed_malformed_candidate`.
- Therefore a simple re-pin of the hash is forbidden (Evidence pinned SHA) and also insufficient.

Integration options (human decision required; no option is chosen here):

- A. Keep the formal contract edit in the OPS hotfix. When PR #19 is rebased after the hotfix, PR #19 registers a new prompt contract generation under its own generator-contracts rule (append a new entry, keep the old ones, old evidence keeps the old generation name) and updates its definition pin test. PR #19 also decides whether its unmerged candidates are regenerated or stay bound to the older generation. This is a PR #19-side change and needs human approval.
- B. Reorder: merge PR #19 first, and the OPS hotfix adds the new prompt contract generation. This changes the recommended order and needs human approval.
- C. Drop the formal contract edit from the hotfix. This re-opens the state of cap enforcement merged without the formal contract, which was to be avoided.

The recommended order (1. OPS hotfix, 2. PR #19, 3. PR #18) is kept. The OPS hotfix branch itself does not change PR #19 or any evidence.

## Method of the local recheck

Heads read with `git ls-remote origin 'refs/pull/*/head'`: PR #19 `45f7323a29ac11fe5db8c8df8db0c5e24b7e06f4`, PR #18 `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001`. Both PR refs were fetched read-only. Each combination was merged into a temporary detached worktree created from the OPS branch HEAD `35ee34748daad920a145af51f298f356e720a29e`, tested with the full `pytest`, and the worktrees and temporary refs were then removed. No branch was changed. Merge base of OPS, #19 and #18 is `e2aea21c420b76867e6718f86115508d95a11359`.

| Combination | Merge | Full pytest result |
|---|---|---|
| OPS + #19 | clean | 2581 passed, 2 skipped, 0 failed |
| OPS + #18 | clean | 1 failed, 3873 passed, 2 skipped |
| OPS + #19 + #18 | conflict in `tests/adp/test_adp_technical_evidence_audit.py` | see below |

These results are from one local run each. The three-way result depends on how the conflict is resolved, and no real resolution was made.

## Affected files

- `src/adp/agentic.py`: pinned by PR #18 by blob SHA. Blob at base `e2aea21`: `8f4409216a0c3d2fa251c84853707fefe4f4cce8`. OPS HEAD: `f68b81f4d0196a8297c4d20ad86246ad80104828`. PR #19: `ad58a94f5d60ee002668128fa35a9e11ae83b5f7`. PR #18 leaves the file at the base blob.
- `tests/adp/test_adp_wp5_analysis.py`: added by PR #18 (absent in PR #19 and the base). Holds the pin (`AIDLC_BLOBS`).
- `tests/adp/test_adp_technical_evidence_audit.py`: changed by both PRs. The conflict is in `test_past_evidence_is_byte_identical_to_the_baseline_commit`, where #19 extends the allowed `docs/evidence` prefixes and #18 replaces the prefix assertion with `PHASE1_PREFIXES`, a `docs/evidence/phase-2/` skip and an `evidence_guard.check_evidence` call.
- `tests/adp/test_adp_semantic_claim.py`, `tests/adp/test_adp_wp6_audit.py`, `tests/adp/test_adp_wp6_review_r1.py`, `tests/adp/test_adp_evidence_guard.py`, `tests/adp/test_adp_evidence_guard_strict.py`: affected in the three-way run.

## Cause of the incompatibility

1. PR #18 pins the git blob SHA of `src/adp/agentic.py` as part of its prompt-contract byte-identity check. Any change to that file on the base side (OPS and PR #19 both change it) makes the pinned blob differ.
2. PR #18 adds an Evidence guard (`evidence_guard`) and a Phase 1 prefix list. PR #19 adds Phase 1.1 evidence paths and ledger files (`docs/evidence/phase-1.1/`, `docs/evidence/ledgers/phase-1.1.json`, `docs/evidence/ledgers/trust-anchor.json`) to the same assertion. Both edit the same lines, so they conflict textually. The guard does not know the Phase 1.1 paths, which is a semantic gap beyond the text conflict.
3. PR #18 adds and classifies scripts and checks a static-scan count (`wp6` tests). Scripts added by the other branch change the counts.

## Failed tests

OPS + #18 (1 failure):
- `tests/adp/test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` (`agentic.py` blob differs: expected `8f44...4cce8`, found `f68b...4828`).

OPS + #19 + #18, conflicting file excluded from the run, collection errors continued:
- Collection errors in `test_adp_evidence_guard.py` and `test_adp_evidence_guard_strict.py` (they import the conflicted file state; `IndentationError` from the conflict markers).
- `test_adp_semantic_claim.py::test_approved_records_untouched`, `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical`, `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once`, and three tests in `test_adp_wp6_review_r1.py` (`test_every_script_is_classified_once_and_matches_the_static_scan`, `test_no_script_writes_to_phase_0_and_data_writers_are_known`, `test_audit_counts_follow_the_stated_rule`).

OPS + #19 + #18 with the conflicted file taken from PR #18's side (a test-only probe, not a proposed resolution): 11 failed, 4507 passed. The failures were the 7 above (without the two collection errors) plus `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations`, `test_adp_evidence_guard_strict.py` (S32, S37, P07) and `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit`. An earlier recheck reported 15 failures from the Evidence guard; the count differs by conflict handling and was not reproduced exactly. Some strict-guard failures may also depend on git history available in the temporary worktree. This was not separated out.

## Effect on the Evidence contract

- Approved content and Evidence ledgers must stay byte-identical to the baseline. `test_approved_records_untouched` fails in the three-way run because it diffs `data`, `docs/evidence` and `docs/approvals` against its pinned commit and sees the Phase 2 evidence tree added by #18. That is a test-baseline question for Phase 2, not a content change by OPS.
- The Evidence guard of #18 must be extended deliberately to accept the Phase 1.1 prefixes and ledgers from #19. Loosening the guard to make tests pass is not acceptable.
- OPS changes no data, approval or evidence file (diff against `e2aea21` for those paths is empty).

## Revalidation needed

After the update commit to #18, on top of OPS and #19 in that order:
1. Full `pytest`, with no skipped conflict file.
2. `publish-check`, `approval-check`, and `scheduled-check` (the last expects `FAILED_REPO_MISMATCH` outside the real repository).
3. `git diff e2aea21..HEAD -- data docs/approvals docs/evidence` limited to the intended Phase 2 additions, reviewed by a human.
4. The Evidence guard run in strict mode in an environment with full git history.
5. A fresh check of both PR heads, since they moved before (PR #19 earlier head `cdfc918f0719ef72d7c42dd640553851d1e73ab5`).

## Conditions to re-pin the blob SHA

Never replace the pinned SHA by simply copying the new value. Re-pin only when all of these hold:
1. The change to `agentic.py` (OPS and #19) is reviewed and shown not to alter the prompt contract that the pin protects, for example by diffing the prompt-contract parts of the file, not the blob only.
2. The byte-identity test is otherwise unchanged, and the old and new blob SHAs are both recorded with the reason in the Phase 2 evidence ledger.
3. The re-pin is a separate, reviewed commit on PR #18, made after OPS and #19 are merged, so the pin refers to the final merged content.
4. A human approves the re-pin. If the contract part of `agentic.py` did change, the Phase 2 prompt-contract evidence must be regenerated instead of re-pinned.

## Not done

No change to PR #18 or PR #19, no merge into any branch, no resolution of the conflict in the repository, no change to the pinned SHA.

## WP-OPS-04.4 (scheduled target integrity): files that affect PR #18 and PR #19

WP-OPS-04.4 binds the scheduled `analyze-prepare` to the targets approved by `run-state-decide` and verifies them with `run-targets-verify` before any AI role starts. Nothing in PR #18 or PR #19 was changed.

Files touched on the OPS branch:
- `src/adp/agentic.py` (`prepare` takes `expected_hashes`), `src/adp/cli.py` (`analyze-prepare --run-decision`, new `run-targets-verify`), `src/adp/run_state.py` (`validate_decision`, `plan_sha256`, `DUPLICATE_CANDIDATE`).
- `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `kiro.json` (step 7 uses `--run-decision` and `run-targets-verify`, no `--latest-stable`), `README.md`, `docs/ops/ops03-contracts.md`, `docs/ops/scheduled-run-state.md`.

Effect on PR #19 (prompt-contract pin): the hashes of `run-prompt.md` and its twins change. The pinned hashes were not updated here. A human decides whether and how to re-pin, under the conditions already listed in this document.

Effect on PR #18 (Phase 2): `agentic.py` changes again, so the pinned `agentic.py` blob SHA differs once more (same re-pin conditions as above). Further `cli.py`, `run_state.py` and `agentic.py` edits in #18 will conflict textually in `analyze-prepare`, `prepare` and `decide`/`validate_decision`. Resolve by keeping both sets of changes and rerun the full suite and `scheduled-check`.

## WP-OPS-05.3 (trust boundary): files that affect PR #18 and PR #19

Branch `fix/ops-gateway-trust-boundary`. PR #18 and PR #19 were not modified, and nothing was pushed or merged.

Files changed on this branch (since `28a5a86`): `src/adp/trust.py` (new), `src/adp/adapters.py` (read-only guard), `src/adp/delivery.py` (`write_authorization`), `src/adp/cli.py` (`trust-check`, `trust-provenance-verify`, `--execute` Write Gate), `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `kiro.json`, `docs/ops/scheduled-tasks/README.md`, `docs/ops/ops03-contracts.md`, `docs/ops/publication-runbook.md`, `docs/ops/trust-boundary.md` (new), this file, and tests (`test_adp_trust_model.py`, `test_adp_ops053_contract.py`, and call-site updates in the delivery, delivery-run and aidlc tests). WP-OPS-05.5 adds `src/adp/handoff.py`, `src/adp/handoff_refetch.py`, `src/adp/handoff_delivery.py`, the CLI commands `handoff-pack`, `handoff-verify`, `handoff-refetch` and `delivery-check` in `src/adp/cli.py`, `docs/ops/human-handoff-runbook.md`, `tests/adp/test_adp_handoff.py`, `tests/adp/test_adp_handoff_refetch.py`, and changes step 14 of `run-prompt.md`, `aidlc.json` and `kiro.json`.

Prompt Contract Option A (documentation only here, because `main` has no `PROMPT_CONTRACTS`; that table lives in PR #19):
- The bytes of `run-prompt.md`, `aidlc.json` and `kiro.json` change again (failure Issue instructions removed, READ_ONLY_POLICY added). After PR #19 is rebased onto this change, its `PROMPT_CONTRACTS` entry marked CURRENT (`run_prompt_sha256`) and the PR #19 test that pins the `aidlc.json` and `kiro.json` hashes will fail. That failure is expected.
- Integration requirement: keep every existing generation entry and the old evidence names unchanged. Append a NEW prompt-contract generation in the Phase 1.1 line of PR #19 with the new hashes, and update the definition pin test only through that deliberate new generation. Do not replace hashes in place, and do not change the hashes stamped in old evidence.
- This branch does not touch any Evidence pinned value (`data/`, `docs/evidence`, `docs/approvals` are unchanged, see the check below).

PR #18 (pinned `agentic.py` blob): `git diff --stat 28a5a86 -- src/adp/agentic.py` is empty, so this change does not touch `agentic.py` and the pinned blob is unaffected by it. The Evidence guard needs no change. New files (`src/adp/trust.py`, tests) and the new CLI commands may change script or static-scan counts that PR #18 pins. This was first NOT_VERIFIED. The trial below tried it (WP-OPS-05.5).

## WP-OPS-05.3 + 05.5 integration trial (local, read-only)

Method: PR heads read with `gh api --method GET`. PR refs were fetched into throwaway local refs, each combination was merged into a temporary detached worktree created from this branch HEAD `51810c4c8543cbfbf9aa2d449cdc4d31af9006df`, the full `pytest` ran once per combination, and then every worktree and temporary ref was removed. Nothing was pushed, merged into a real branch, or written to a PR. Raw logs are kept in private audit storage, not in the repository.

Heads used: PR #19 `34fbe617a8ed9fa690ea4e610ebc39aaf19c7032` (moved: earlier trials used `45f7323a29ac11fe5db8c8df8db0c5e24b7e06f4`), PR #18 `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (unchanged).

| Combination | Merge | Full pytest (one run) | `test_adp_handoff*.py` alone |
|---|---|---|---|
| 05.3/05.5 + #19 | clean | 96 failed, 116 errors, 2820 passed, 2 skipped | 8 passed, 82 errors |
| 05.3/05.5 + #18 | clean | 3 failed, 4239 passed, 2 skipped | 90 passed |
| 05.3/05.5 + #19 + #18 | conflict in `tests/adp/test_adp_technical_evidence_audit.py` | probe, see below: 109 failed, 116 errors, 4744 passed, 2 skipped | 8 passed, 82 errors |

Baseline of this branch alone: 2305 passed, 2 skipped.

Classification:
- PR #19: every failure and error traces to `PROMPT_CONTRACT_STALE` (193 error lines in the log). `run-prompt.md` differs from the `run_prompt_sha256` pinned by the CURRENT entry of `PROMPT_CONTRACTS` in PR #19. The fixtures of the 05.5 handoff tests build a dual run, so they error for the same reason: the 05.5 code itself is not at fault. Probe only (not a proposal): with PR #19's own `run-prompt.md` restored in the throwaway worktree, the failures fell from 212 to 17. The 17 are the tests that compare `run-prompt.md` with this branch's `aidlc.json` and `kiro.json`, and the `trust_model` and Prompt Contract checks, which is the expected mismatch.
- PR #18: 1 known failure (`test_aidlc_prompt_contract_files_are_byte_identical`, the `agentic.py` blob pin) and 2 new ones in `test_adp_wp71_ops.py`: `test_kiro_task_stays_not_registered_disabled_and_unchanged` pins the sha256 of `kiro.json`, and `test_kiro_task_aidlc_run_state_references_match_the_audit` pins the audited references (this branch adds `run-state-decide` in `$.session.cap_rule` and step 6). Both follow from the earlier edits of `kiro.json`, same class as the Prompt Contract pin. Not caused by the 05.5 handoff code, and PR #18 files were not touched.
- Three-way: the conflict is the known one in `test_past_evidence_is_byte_identical_to_the_baseline_commit`. The probe took the conflicted file from PR #18's side (a probe to count failures, not a resolution). It adds the known Evidence guard and Phase 2 script count failures (`test_adp_evidence_guard.py`, `test_adp_evidence_guard_strict.py`, `test_adp_semantic_claim.py::test_approved_records_untouched`, `test_adp_technical_evidence_audit.py`, `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py`) on top of the two sets above. No new failure comes from the 05.5 code. 05.5 adds no script under `scripts/`.

Required actions (Option A kept, existing generations and Evidence untouched):
- PR #19: when rebased onto this branch, append a NEW prompt contract generation for the changed `run-prompt.md`, `aidlc.json` and `kiro.json`. Keep every old entry and the hashes in old Evidence. Update the definition pin test only through that new generation. Do not replace hashes in place.
- PR #18: the integration fix commit also has to deal with the `kiro.json` sha256 pin and the audited reference set in `test_adp_wp71_ops.py` (deliberate, reviewed update, same conditions as for the blob SHA), in addition to the `agentic.py` blob pin and the Evidence guard extension described above.
- After both are merged in the recommended order, rerun the full suite, `publish-check`, `approval-check`, `scheduled-check` (expect `FAILED_REPO_MISMATCH` outside the real clone), `run-state-verify` on real state, and the strict Evidence guard with full git history.

No PR, branch or Evidence file was changed. All trial worktrees and temporary refs were removed.

## WP-OPS-05.5.1 re-trial (local, read-only)

This section records a fresh integration trial. It is separate from the safety verification of this branch (handoff module audit and limited fixes, recorded in `docs/ops/human-handoff-runbook.md` and `docs/ops/trust-boundary.md`). Nothing here changes the code of this branch.

Method: PR heads were fetched read-only into throwaway local refs (`refs/adp-tmp/pr19`, `refs/adp-tmp/pr18`). Each combination was merged with `git merge --no-commit --no-ff` into its own detached worktree created from this branch HEAD `87235aac0d75cb8e1f5d324c44da8192021616f1`. Nothing was committed in the worktrees. The full `pytest`, `publish-check`, `approval-check` and `scheduled-check` ran once per combination. Merges were then aborted, the worktrees and the temporary refs were removed, and the main worktree HEAD and status were confirmed unchanged. Nothing was pushed or merged into a real branch, and the PR heads were not modified. Raw logs are kept outside the repository.

SHAs:
- This branch HEAD: `87235aac0d75cb8e1f5d324c44da8192021616f1`.
- PR #19 head `849cdd2842a850ae269c9a38e62f84200c0996c9` (base `main` `28a5a86`). It moved since the previous trial (`34fbe617a8ed9fa690ea4e610ebc39aaf19c7032`).
- PR #18 head `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (merge base `e2aea21c420b76867e6718f86115508d95a11359`). Unchanged since the previous trial.
- Baseline of this branch alone: 2420 passed, 2 skipped.

| Combination | Text merge | Full pytest (one run) | publish-check / approval-check | scheduled-check |
|---|---|---|---|---|
| branch + #19 | clean | 306 failed, 158 errors, 2767 passed, 2 skipped | PASSED / PASSED | FAILED_REPO_MISMATCH (kept) |
| branch + #18 | clean | 3 failed, 4354 passed, 2 skipped | PASSED / PASSED | FAILED_REPO_MISMATCH (kept) |
| branch + #19 + #18 | text conflict in `tests/adp/test_adp_technical_evidence_audit.py` (octopus merge refused) | probe: 320 failed, 158 errors, 4690 passed, 2 skipped | PASSED / PASSED | FAILED_REPO_MISMATCH (kept) |

The three-way probe took the conflicted file from PR #18's side. That is a probe to count failures, not a proposed resolution. Other files merged without text conflicts. In every combination the check commands pass, so the incompatibilities are in the test contracts, not in the publish or approval checks.

### Text conflicts versus contract incompatibilities

Text conflicts: only `tests/adp/test_adp_technical_evidence_audit.py` in the three-way combination (both PRs edit `test_past_evidence_is_byte_identical_to_the_baseline_commit`). The two pairwise merges are clean.

Contract incompatibilities:

- Branch + #19: the large majority of the failures and errors carry `PROMPT_CONTRACT_STALE`. `run-prompt.md` of this branch differs from the `run_prompt_sha256` pinned by the CURRENT entry of `PROMPT_CONTRACTS` in PR #19. The handoff fixtures build a dual run, so `test_adp_handoff.py` (44 errors) and `test_adp_handoff_refetch.py` (64 errors, 2 failures) fail for the same reason, not because of the handoff code. Also affected: `test_adp_run_state.py` (33 errors), `test_adp_input_manifest.py`, `test_adp_dual.py` (65 failures), `test_adp_agentic.py` (37 failures), `test_adp_ops044_target_integrity.py` and other suites that use the Prompt Contract.
  - Two failures in the PR #19 combination do not show `PROMPT_CONTRACT_STALE` in their own traceback. `test_adp_final_closure_candidate_gate.py::test_scheduled_task_definitions_are_unchanged` fails because PR #19 pins the sha256 of `aidlc.json` and `kiro.json`, which this branch changes (expected under Option A). `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` reports `A docs/evidence/ledgers/phase-1.1.json` as an unexpected change under `docs/evidence`. The cause was not isolated in this trial (UNRESOLVED, see below).
- Branch + #18 (3 failures, all pins, not handoff code):
  - `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical`: the `src/adp/agentic.py` blob pin (PR #18 pins the base blob). This branch changes `agentic.py` relative to the base blob pinned by PR #18.
  - `test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged`: pinned sha256 of `kiro.json`.
  - `test_adp_wp71_ops.py::test_kiro_task_aidlc_run_state_references_match_the_audit`: audited reference set of `kiro.json`.
- Branch + #19 + #18: the failures above plus the Evidence guard and Phase 2 script count tests: `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations`, `test_adp_evidence_guard_strict.py` (`test_S32_ci_fetches_full_history_for_the_python_job_only`, `test_S37_nothing_in_the_test_run_can_switch_strict_mode_off`, `test_P07_real_tree_strict_check`), `test_adp_semantic_claim.py::test_approved_records_untouched`, `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit`, `test_adp_wp6_audit.py` (2 tests), `test_adp_wp6_review_r1.py` (3 tests). These match the known Evidence guard and static-scan gaps described earlier in this document. Some strict-guard failures may depend on git history in a throwaway worktree, which was not separated out.

### Decisions kept

- Prompt Contract versioning stays Option A: PR #19 appends a new generation after rebasing, keeps old entries and old Evidence names, and updates its definition pin test only through that generation.
- No hash was re-pinned. The Evidence guard was not loosened. No Evidence file was edited. `data/`, `docs/evidence/` and `docs/approvals/` are unchanged on this branch (diff against `28a5a86` is empty).

### Unresolved items

- Whether PR #19 alone (after its own new generation) passes with this branch: not tried here, because that requires a change on PR #19.
- The cause of the `docs/evidence/ledgers/phase-1.1.json` failure in `test_past_evidence_is_byte_identical_to_the_baseline_commit` for branch + #19 was not isolated.
- The extension of the Evidence guard for the Phase 1.1 paths, the `agentic.py` blob and `kiro.json` pins, and the Phase 2 script counts remain deliberate, human-approved changes on PR #18.
- Real data and a real gateway are not involved. Everything here is NOT_VERIFIABLE against production.
- Each result is one local run. The three-way count depends on the probe choice above.

## WP-OPS-05.5.3 (operability): new Prompt Contract generation for the successors

WP-OPS-05.5.3 changes the bytes of `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json` and `kiro.json` again (Read Gate placement in step 2, run state in `<WORK>/state`, RESUME directories, encrypted Handoff as the end of Stage 1, outcomes `SUCCESS_HANDOFF_READY`, `FAILED`, `NO_UPDATES`, `INCOMPLETE`, failure codes `FAILED_TRUST` and `FAILED_HANDOFF`, corrected sources statement). This is a new Prompt Contract generation after WP-OPS-05.5.3. Prompt Contract Option A still applies: the successors append a new generation, keep the old entries and old Evidence names.

What the successors must update (not done on this branch):

- PR #19: the `PROMPT_CONTRACTS` entry must pin the new `run_prompt_sha256`, and the pinned sha256 of `aidlc.json` and `kiro.json` (and the tests that read them) must follow the new bytes.
- PR #18: the pinned sha256 of `kiro.json` (`test_adp_wp71_ops.py`) and the audited reference set of `kiro.json` must follow the new bytes.
- Evidence hashes are NOT modified. No file under `docs/evidence/` is edited and no past Evidence hash is re-pinned; only the new generation is added.

File overlaps with this branch (expect text conflicts or pin failures when rebasing):

- PR #19: `docs/ops/scheduled-tasks/aidlc.json`, `kiro.json`, `run-prompt.md`, `src/adp/cli.py`, `src/adp/delivery.py`, and three test files that pin prompt or definition bytes.
- PR #18: `src/adp/adapters.py`.

Real data and a real gateway are not involved. This note is NOT_VERIFIABLE against production.
