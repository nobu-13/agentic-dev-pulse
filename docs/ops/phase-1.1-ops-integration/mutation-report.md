# OPS integration: mutation report

Runner: `scripts/ops_integration_mutations.py`. It clones the committed HEAD into a temporary directory, disables one check at a time in the clone, runs the listed tests and compares the failing set with the unmutated clone. The working tree and the branch are never modified (`git status` is clean after a run). A mutation is KILLED when at least one test that passes unmutated fails on the mutant.

Run on commit 02c7bf7 plus the M15b test-list fix. Mutation numbers map to the negative cases in negative-test-map.md.

| Mutation | Negative test | File | Result | Failing tests (first 4) |
|---|---|---|---|---|
| M01 | 1 | src/adp/cli.py | KILLED | test_scheduled_analyze_prepare_requires_a_decision_and_refuses_latest_stable |
| M02 | 2 | src/adp/run_state.py | KILLED | test_tampered_decision_is_rejected_by_validate_prepare_and_verify[outcome_changed] |
| M03 | 3 | src/adp/agentic.py | KILLED | test_candidate_vanished_after_decide_exits_2_without_substitute; test_decision_id_that_is_not_in_the_plan_prepares_nothing |
| M04 | 4 | src/adp/agentic.py | KILLED | test_candidate_content_changed_after_decide_exits_2_and_writes_no_bundle; test_decision_hash_differing_from_the_candidate_exits_2_and_writes_no_bundle |
| M05 | 5 | src/adp/cli.py | KILLED | test_verify_fails_for_a_decision_of_another_plan |
| M06 | 6 | src/adp/cli.py | KILLED | test_analyze_and_resume_targets_are_prepared_and_verified_together; test_verify_fails_for_a_bundle_with_another_hash_or_another_id |
| M07 | 7, 8 | src/adp/cli.py | KILLED | test_analyze_and_resume_targets_are_prepared_and_verified_together; test_decision_id_that_is_not_in_the_plan_prepares_nothing; test_verify_cross_checks_the_decision_items_against_the_plan; test_verify_fails_for_a_bundle_with_another_hash_or_another_id (+2) |
| M08 | 9 | src/adp/run_state.py | KILLED | test_a_decision_listing_more_than_the_cap_is_invalid[0-4]; test_a_decision_listing_more_than_the_cap_is_invalid[2-2]; test_a_decision_listing_more_than_the_cap_is_invalid[3-1]; test_tampered_decision_is_rejected_by_validate_prepare_and_verify[over_cap_list] |
| M09 | 10 | src/adp/run_state.py | KILLED | test_a_decision_listing_more_than_the_cap_is_invalid[0-4]; test_a_decision_listing_more_than_the_cap_is_invalid[2-2]; test_a_decision_listing_more_than_the_cap_is_invalid[3-1] |
| M09b | 10 (second layer, defence in depth) | src/adp/cli.py | SURVIVED |  |
| M10 | 11 | src/adp/limits.py | KILLED | test_cap_from_definition_rejects_bad_definitions[definition9]; test_a_definition_with_another_session_cap_matches_no_generation_pin[aidlc]; test_a_definition_with_another_session_cap_matches_no_generation_pin[kiro] |
| M11 | 11 | src/adp/generator_contracts.py | KILLED | test_a_text_edit_without_a_new_generation_is_refused_for_each_pinned_file; test_a_changed_scheduled_definition_without_a_new_generation_is_stale |
| M12 | 12, 18 | src/adp/generator_contracts.py | KILLED | test_a_legacy_generation_stamp_cannot_start_new_work_with_the_old_cap_rules; test_a_registered_legacy_candidate_is_still_refused_by_the_strict_current_path; test_registry_membership_never_changes_the_current_generation_or_the_strict_check_outside_the_historical_context; test_a_legacy_verification_never_enables_the_legacy_generation_for_new_work (+1) |
| M13 | 13 | src/adp/delivery.py | KILLED | test_pass_of_another_artifact_is_refused |
| M13b | 13 (content hash only, second layer) | src/adp/delivery.py | SURVIVED |  |
| M14 | 14 | src/adp/delivery.py | KILLED | test_record_changed_after_the_gate_ran_is_refused |
| M15 | 15 | src/adp/publish_check.py | KILLED | test_same_version_cannot_be_published_twice |
| M15b | 15 (analyzed path) | src/adp/publish_check.py | KILLED | test_two_analyzed_items_for_one_version_are_refused |
| M16 | 16, 17 | src/adp/legacy_verification.py | KILLED | test_a_forged_current_stamp_on_a_legacy_artifact_is_not_registered_and_not_current; test_an_unlisted_or_edited_candidate_is_refused; test_every_bound_field_matters[content_sha256]; test_every_bound_field_matters[evidence_hash] (+7) |
| M17 | 19 | src/adp/scheduled.py | KILLED | test_a_foreign_push_url_is_refused_and_never_printed; test_one_foreign_url_among_several_push_urls_is_refused; test_repo_dir_option_is_used_by_the_cli; test_url_rewriting_that_redirects_pushes_is_seen |
| M17b | 19 | src/adp/scheduled.py | KILLED | test_git_target_swapped_to_another_repository_or_the_upstream_is_refused |
| M17c | 19 | src/adp/scheduled.py | KILLED | test_a_claimed_origin_cannot_stand_in_for_the_real_git_origin |
| M18 | 20 | src/adp/publish_check.py | KILLED | test_marker_and_status_negatives[index not PUBLISHED-<lambda>-REVIEW_STATUS]; test_unapproved_record_is_not_publishable |
| M19 | HD-V2 | src/adp/quality_contract_v2.py | KILLED | test_a_serious_defect_is_never_offset_by_any_score_or_goal[finding0]; test_a_serious_defect_is_never_offset_by_any_score_or_goal[finding1]; test_a_serious_defect_is_never_offset_by_any_score_or_goal[finding2]; test_each_remaining_layer1_condition_forces_a_fail_at_a_perfect_score[evidence_integrity_violations-Evidence Integrity violation] (+9) |
| M20 | HD-V2 | src/adp/quality_contract_v2.py | KILLED | test_each_remaining_layer1_condition_forces_a_fail_at_a_perfect_score[evidence_integrity_violations-Evidence Integrity violation]; test_each_remaining_layer1_condition_forces_a_fail_at_a_perfect_score[quality_gate_blocks-Quality Gate BLOCK]; test_each_remaining_layer1_condition_forces_a_fail_at_a_perfect_score[semantic_mismatches-major semantic mismatch]; test_layer1_counters_reject_malformed_values_instead_of_passing[-1-evidence_integrity_violations-Evidence Integrity violation] (+14) |

## Survivors

* M09b (second cap check in `run-targets-verify`) and M13b (content hash comparison in `gate_binding_problem`) survive. Both are second layers behind a check that is itself killed: `validate_decision` already rejects a decision above the cap before `run-targets-verify` reaches its own comparison (M09), and the record digest comparison that follows the content hash comparison covers the same artifact (M13). They are not reachable by a test without first defeating the primary check, so they were left as defence in depth and no test was weakened or added for them.
* M07 shows exit code 1 can not be dropped from `run-targets-verify`. It does not show that the AI launch is blocked; see the limit for cases 7 and 8 in negative-test-map.md.
* The first run left M09 (original form), M13 (original form), M15, M17 and M18 surviving because the mutants hit a redundant line. The mutants were corrected to hit the primary check, and tests were added for the paths no test covered (analyzed duplicate version, repo/tracker swap, claimed origin). Original forms are not listed as results.

## Update: receipt mutations

`scripts/receipt_mutation_check.py` mutates an isolated copy of the repository for the receipt-required check, Decision binding, Run ID binding, target Version and Commit binding, Prompt generation check, cumulative cap check and downstream refusal (19 mutants, all killed, no survivor). Per-mutant results: `docs/ops/phase-1.1-final-defect-closure/mutation-test-report.md`. The survivor note for M07 above is unchanged: exit codes alone do not block an AI launch.
