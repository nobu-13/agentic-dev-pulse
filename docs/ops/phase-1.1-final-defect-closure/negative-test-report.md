# Negative and positive test report (C2)

Tests: `tests/adp/test_adp_verification_receipt.py` (35 test functions, 38 cases with parameters; R1 to R5 were added in review iteration 1). Mocks and fake clients only. No real AI, no Scheduled Task, no network. Result at this commit: all pass. Full suite: see the commit message and `.agents` task state.

## Mandatory negative cases

| No. | Case | Test | Verdict |
|---|---|---|---|
| N1 | no receipt in `dual-register-run` (also integration prepare, dual-ingest, analyze-ingest, deliver) | `test_n1_n2_no_receipt_stops_register_integration_ingest_and_delivery` | PASS |
| N2 | `run-targets-verify` not run | same test | PASS |
| N3 | verification failed | `test_n3_failed_verification_leaves_no_receipt_and_revokes_the_old_one` | PASS |
| N4 | tampered receipt | `test_n4_tampered_receipt` | PASS |
| N5 | receipt of another run | `test_n5_receipt_of_another_run` | PASS |
| N6 | stale-run receipt | `test_n6_stale_run_receipt` | PASS |
| N7 | Decision hash mismatch | `test_n7_n8_decision_and_plan_hash_mismatch[decision_sha256]` | PASS |
| N8 | `plan_sha256` mismatch | `test_n7_n8_...[plan_sha256]`, `test_n8_plan_given_to_the_check_must_match` | PASS |
| N9 | target Version mismatch | `test_n9_n10_n11_...[version]` | PASS |
| N10 | Source Commit mismatch | `test_n9_n10_n11_...[source_commit]` | PASS |
| N11 | `expected_hashes` mismatch | `test_n9_n10_n11_...[expected_hash]` | PASS |
| N12 | input artifact swap | `test_n12_input_artifact_swap` | PASS |
| N13 | Prompt generation mismatch | `test_n13_prompt_generation_mismatch` | PASS |
| N14 | unregistered legacy candidate | `test_n14_unregistered_legacy_candidate_is_not_a_target` | PASS |
| N15 | bypass via legacy verification path | `test_n15_legacy_verification_path_cannot_bypass`, plus the isolation test in `test_adp_legacy_verification.py` | PASS |
| N16 | illegal ANALYZE/RESUME switch | `test_n16_analyze_resume_switch` | PASS |
| N17 | cumulative cap 3 exceeded | `test_n17_cumulative_cap_exceeded` | PASS |
| N18 | receipt reuse | `test_n18_receipt_reuse` | PASS |
| N19 | Decision changed after issue | `test_n19_decision_changed_after_issue` | PASS |
| N20 | Run State changed after issue | `test_p2_valid_resume_receipt_binds_the_run_state` (second half, direct `check`) and `test_r3_resume_with_state_root_through_register_ingest_and_delivery` (CLI level: verify and receipt-check with `--state-root`, register, ingest check, delivery; a state change is refused by the pre-run check only) | PASS |
| N21 | illegal receipt-to-output-artifact binding | `test_n21_receipt_to_output_artifact_binding_is_illegal` | PASS |
| N22 | unverified artifact registration | `test_n22_unverified_artifact_registration` | PASS |
| N23 | unverified artifact delivery | `test_n23_unverified_artifact_delivery` | PASS |
| N24 | simultaneous receipt and hash edit | `test_n24_receipt_and_hash_edited_together_is_still_rederived` | PASS (bounded by limit 1 of receipt-threat-model.md) |
| N25 | abnormal termination of the verification | `test_n25_abnormal_termination_of_the_verification` | PASS |

## Positive cases

| Case | Test | Verdict |
|---|---|---|
| valid ANALYZE | `test_p1_valid_analyze_receipt_lets_the_run_proceed` (register A, B, INTEGRATION, ingest check, `run-receipt-check` exit 0) | PASS |
| valid RESUME | `test_p2_valid_resume_receipt_binds_the_run_state` | PASS |
| multiple targets within the cap | `test_p3_multiple_targets_within_the_cap` (3 of 3) | PASS |
| existing history verification | `test_p4_existing_history_still_verifies_after_the_new_generation` (v3, v3-s, v3-t from git; one CURRENT, v3-u) | PASS |
| current-contract revalidation of legacy candidates | `test_p5_current_contract_revalidation_of_legacy_candidates_is_unchanged` and `test_revalidation_artifacts_are_reproducible_and_classify_every_candidate` | PASS |

Other tests: canonical hash is key-order independent; a manual directory has no binding; prompt generation registry (`test_prompt_generation_v3u_follows_the_v3s_to_v3t_pattern_and_keeps_old_pins`); the prompt names `run-receipt-check`.

## Existing tests that were adapted (not weakened)

Tests that pinned `prompt-contract-v3-t` as CURRENT now pin `prompt-contract-v3-u` and, where they checked old pins, additionally verify v3-t as a legacy generation from git. `test_revalidation_artifacts_are_reproducible_and_classify_every_candidate` reproduces every stored revalidation artifact byte for byte except `current-contract-gate.json`. That file names v3-t as the CURRENT generation of the time it was produced and is not rewritten; the test checks its stored generation and compares the per-candidate verdicts with a run under v3-u. No skip was added and no limit changed.

## Negative Test 7 and Negative Test 8 (negative-test-map.md)

Two different properties are reported separately.

| Property | Test 7: `run-targets-verify` not executed | Test 8: AI execution after `run-targets-verify` failure |
|---|---|---|
| AI_LAUNCH_PREVENTION | NOT_ENFORCED | NOT_ENFORCED |
| UNVERIFIED_ARTIFACT_ACCEPTANCE_PREVENTION | ENFORCED in a bound directory (register, integration prepare, ingest, deliver refuse) | ENFORCED in a bound directory (a failed verification leaves no receipt, so the same refusals apply) |
| Overall verdict | **PARTIALLY_ENFORCED** | **NOT_ENFORCED** |

Reasons. Python does not launch, observe or stop the AI, so the AI can run in both cases. The overall verdict of Test 7 is PARTIALLY_ENFORCED because what the AI wrote cannot be registered, ingested or delivered, but a missing `run-binding.json` and the unprotected `dual-prepare` remain. Test 8 is not marked PASS or ENFORCED because of downstream refusal: its subject is the AI execution, which is uncontrolled. `run-receipt-check` and the sentence in `run-prompt.md` are an instruction to the Agent, counted as no runtime enforcement. NOT_EXECUTED applies to nothing here: both cases were exercised at the file level (N2, N3).

## Added in review iteration 1

| No. | Case | Test | Verdict |
|---|---|---|---|
| R1 | `run-binding.json` deleted after `dual-prepare`: register, integration prepare, dual-ingest, analyze-ingest, delivery and `run-receipt-check` all refuse | `test_r1_deleting_the_marker_after_dual_prepare_does_not_unbind_the_directory` | PASS |
| R2 | marker replaced by another valid marker | `test_r2_a_marker_other_than_the_one_dual_prepare_recorded_is_refused` | PASS |
| R3 | RESUME with `--state-root` through verify, receipt-check, register, ingest check and delivery | `test_r3_resume_with_state_root_through_register_ingest_and_delivery` | PASS |
| R4 | cap of the binding above the system maximum, and cap different from the definition | `test_r4_run_receipt_check_compares_the_cap_with_the_definition` | PASS |
| R5 | crash between post-run record, manifest and consumption writes | `test_r5_registration_write_order_leaves_a_recoverable_state` | PASS |

Not covered by a test and still open: a directory created with `analyze-prepare` without `--run-decision` (the manual flow, not bound by design).
