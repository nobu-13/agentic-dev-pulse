# Quality Contract v2 adoption report (C5)

Result: `ADOPTION["approved"]` stays **False** (proposal state). Code and tests now match the approved three-layer structure, so the code-level blocker is resolved. The record-level blocker below is not, and this work cannot resolve it.

Labels: VERIFIED (checked in the repository), NOT_FOUND (searched, absent).

## Why it could not be adopted

| # | Blocker | Label | State now |
|---|---|---|---|
| 1 | The start condition in `ADOPTION["start_conditions"]` says a human approval is "recorded in the Ledger". Searches of `docs/`, `src/`, `scripts/`, `tests/` found no Ledger or Approval Registry record of a human approval of Quality Contract v2. `docs/approvals/registry.json` holds content approvals only. The only approval of a "contract v2" is the PR #16 comment for the Publication State Contract (`docs/evidence/phase-1/approved-content-registration/closure/contract-approval-record.md`), a different contract. `docs/handoff/phase-1.1-crew/human-decision-package.md` row 5 still lists the quality contract as "proposal, a human decides". `docs/ops/phase-1.1-ops-integration/hd-items-and-remaining-findings.md` (HD-V2-ADOPTION) recorded the same gap | NOT_FOUND | **Open.** This task must not write to the Approval Registry or Ledger as a formal approval, so it cannot supply the record |
| 2 | The code lacked the Layer 2 independent acceptance conditions (mandatory audit scope, source eligibility, Revision Provenance, CI success, Human Gate effectiveness, required environment verification, Phase 2 compatibility). Layer 2 was a score threshold only, so an incomplete audit or an ineffective Human Gate could reach ACCEPTED | VERIFIED (code before this change) | Resolved |
| 3 | An unmeasured axis could not be expressed. Only numbers were accepted, so a caller had to invent a value (0 or a pass) | VERIFIED | Resolved |
| 4 | Layer 3 reported the old 95 point goal, the new 90 point goal and the axis goal only. The qualitative goals (JA/EN naturalness, readability, practical value, UI/UX) were absent | VERIFIED | Resolved (reported only) |
| 5 | The earlier Layer 1 gap (semantic mismatch, Quality Gate BLOCK, Evidence Integrity violation) | VERIFIED | Already resolved in commit 74efce1 (HD-V2-ADOPTION), kept |

The user's statement that the structure was human-approved could not be matched to any repository record. It is therefore not treated as the Ledger record that the start condition requires.

## What changed

`src/adp/quality_contract_v2.py`:

- `LAYER2_CONDITIONS` (the eight conditions) and `layer2_conditions()`. Each value is True, False or None (not measured). Anything other than True keeps the verdict at NOT_ACCEPTED. Unknown keys or non-bool values raise ValueError.
- `assess(..., layer2=None, qualitative_goals=None)`. Omitting `layer2` means "not measured", not "pass".
- Axis values may be None (not measured). The score is then None, the verdict is NOT_ACCEPTED, and no "score below 90" reason is invented. A Layer 1 hit still gives FAIL.
- `layer3_goals` reports `score_target` 95 and `new_score_target` 90 (met is None when unmeasured), `axis_target` with `unmeasured_axes`, and the four qualitative goals (None when unmeasured). They never change the verdict.
- `ADOPTION["scope"]` (policy only, never an individual article, Finding or Trust Anchor) and `ADOPTION["unmet_conditions"]` (blocker 1).
- Unchanged: Layer 1 (CRITICAL, unresolved HIGH, open safety MEDIUM, fabricated analysis, major semantic mismatch, Quality Gate BLOCK, Evidence Integrity violation are forced FAIL), the TECHNICAL and METADATA rubrics, the 90 threshold, the 70 axis floor.

Separation of forced failure causes:

| Cause | Verdict | Forced |
|---|---|---|
| Any Layer 1 hit, at any score | FAIL (layer 1) | yes |
| Score below 90, axis below 70, Layer 2 condition False or not measured, unmeasured score | NOT_ACCEPTED (layer 2) | no |
| Missing the 95 or 90 goal alone | no effect when Layer 2 is satisfied | no |

Technical analysis articles use the TECHNICAL rubric. Metadata-only records use the METADATA rubric, which has no technical analysis axis, so lacking analysis is not penalized. Inventing analysis is a forced FAIL in both.

Not changed: `src/adp/quality_contract.py` (v1, including the old 95 target and its results), any past result, `data/`, the Approval Registry and the Ledger. v2 results still carry `adopted: false` and `reference_only: true`.

`tests/adp/test_quality_contract_v2.py`: existing tests that expect ACCEPTED now pass an explicit all-True `layer2` (omission is no longer a pass). `test_adoption_is_recorded_and_not_yet_approved` keeps asserting False and explains why.

## Required tests (all in `tests/adp/test_quality_contract_v2.py`)

| Requirement | Test |
|---|---|
| High score with CRITICAL, HIGH, safety MEDIUM still FAIL | `test_high_score_with_a_safety_defect_fails`, `test_a_serious_defect_is_never_offset_by_any_score_or_goal` |
| Major JA/EN mismatch FAIL | `test_a_major_ja_en_mismatch_fails_a_perfect_score_with_layer2_met` |
| Incomplete mandatory audit not PASS | `test_an_unsatisfied_layer2_condition_is_not_a_pass_even_at_a_perfect_score[mandatory_audit_scope_complete]` |
| Insufficient Human Gate effectiveness not PASS | same test with `human_gate_effective` |
| Not measured Layer 2 condition not PASS | `test_an_unmeasured_layer2_condition_is_not_a_pass` |
| Missing 90/95 alone is not forced FAIL | `test_missing_the_90_and_95_goals_alone_is_never_a_forced_fail` |
| Metadata-only not failed for lacking technical analysis | `test_metadata_only_is_not_failed_or_penalized_for_lacking_technical_analysis` |
| Unmeasured score is neither 0 nor pass | `test_an_unmeasured_score_is_neither_zero_nor_a_pass`, `test_an_unmeasured_score_still_fails_a_layer1_hit` |
| Past FAIL not rewritten, old 90/95 kept | `test_past_verdicts_are_not_rewritten_and_old_targets_are_kept` |

## To adopt

When the human approval of the contract adoption policy is recorded through the approved Ledger process by its owner, set `ADOPTION["approved"]` to True, empty `unmet_conditions`, and flip the assertion in `test_adoption_is_recorded_and_not_yet_approved` and `test_results_say_the_contract_is_not_adopted`. That approval covers the policy only. It is not an approval of any article, Finding or Trust Anchor, and it does not convert earlier v1 or 100 point results.
