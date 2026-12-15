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
