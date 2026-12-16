# OPS integration: map of the 20 mandatory negative tests

Base: branch feat/phase1.1-content-quality-hardening. Test files are under `tests/adp/`. "New" means added in this feature (`test_adp_ops_integration_negatives.py`, N). Every row was also checked by a mutation (see mutation-report.md).

| # | Negative case | Test (file::name) | Mutation |
|---|---|---|---|
| 1 | run without Decision | ops044::test_scheduled_analyze_prepare_requires_a_decision_and_refuses_latest_stable | M01 |
| 2 | tampered Decision | ops044::test_tampered_decision_is_rejected_by_validate_prepare_and_verify | M02 |
| 3 | swapped target Version (update id) | ops044::test_decision_id_that_is_not_in_the_plan_prepares_nothing; ops044::test_verify_fails_for_a_bundle_with_another_hash_or_another_id | M03 |
| 4 | swapped target Commit (content hash) | ops044::test_candidate_content_changed_after_decide_exits_2_and_writes_no_bundle; ops044::test_decision_hash_differing_from_the_candidate_exits_2_and_writes_no_bundle | M04 |
| 5 | plan_sha256 mismatch | ops044::test_verify_fails_for_a_decision_of_another_plan | M05 |
| 6 | expected_hashes mismatch | ops044::test_decision_hash_differing_from_the_candidate_exits_2_and_writes_no_bundle; ops044::test_verify_fails_for_a_bundle_with_another_hash_or_another_id | M04, M06 |
| 7 | run-targets-verify not run | N::test_prompt_orders_target_verification_before_delegation_and_every_role_and_stops_on_failure; N::test_no_python_module_launches_an_ai_run_so_the_launch_gate_is_the_prompt_order_and_the_exit_codes (see limit below) | none possible (prompt text) |
| 8 | AI run after run-targets-verify failure | ops044 run-targets-verify tests (exit 1 and 2 for every mismatch); N::test_run_targets_verify_exits_nonzero_for_missing_and_unreadable_inputs; N prompt-order test | M07 (exit code) |
| 9 | exceeding limit 3 | ops044::test_a_decision_listing_more_than_the_cap_is_invalid; ops041::test_decide_rejects_more_bundles_than_the_cap; session_cap::test_check_selection | M08 |
| 10 | ANALYZE + RESUME cumulative cap bypass | ops044::test_cumulative_analyze_plus_resume_over_cap_is_rejected; ops044::test_decide_itself_caps_analyze_plus_resume_when_the_plan_limits_check_is_bypassed | M09 |
| 11 | old prompt generation cap bypass | N::test_a_definition_with_another_session_cap_matches_no_generation_pin; N::test_a_legacy_generation_stamp_cannot_start_new_work_with_the_old_cap_rules; generations::test_a_changed_scheduled_definition_without_a_new_generation_is_stale; ops041::test_cap_from_definition_rejects_bad_definitions (null cap added) | M10, M11 |
| 12 | verification-only registry to new execution bypass | N::test_a_registered_legacy_candidate_is_still_refused_by_the_strict_current_path; N::test_registry_membership_never_changes_the_current_generation_or_the_strict_check_outside_the_historical_context; generations::test_a_legacy_verification_never_enables_the_legacy_generation_for_new_work; legacy::test_legacy_verification_is_isolated_from_new_work_paths | M12 |
| 13 | Gate result reuse for another artifact | delivery::test_pass_of_another_artifact_is_refused | M13 |
| 14 | stale Gate result reuse | delivery::test_record_changed_after_the_gate_ran_is_refused; delivery::test_checks_edited_after_sealing_are_refused | M14 |
| 15 | Metadata-only duplicate registration | metadata_only_publication::test_same_version_cannot_be_published_twice; N::test_two_analyzed_items_for_one_version_are_refused; ops044::test_decide_rejects_a_duplicate_candidate_id_and_records_the_plan_hash; ops041::test_metadata_only_plus_analyzed_record_on_one_key_keeps_the_tag_pending | M15, M15b |
| 16 | forged legacy stamp | legacy::test_a_forged_current_stamp_on_a_legacy_artifact_is_not_registered_and_not_current; N::test_a_forged_current_stamp_on_a_legacy_candidate_is_not_registered_even_with_valid_current_hashes | M16 |
| 17 | unregistered legacy candidate | legacy::test_an_unlisted_or_edited_candidate_is_refused; N::test_an_unregistered_candidate_of_a_registered_set_is_not_verifiable | M16 |
| 18 | invalid new-generation stamp | generations::test_unknown_forged_altered_and_missing_stamps_are_rejected | M12 |
| 19 | Git target swap | ops041::test_a_foreign_push_url_is_refused_and_never_printed; ops041::test_url_rewriting_that_redirects_pushes_is_seen; N::test_git_target_swapped_to_another_repository_or_the_upstream_is_refused; N::test_a_claimed_origin_cannot_stand_in_for_the_real_git_origin | M17, M17b, M17c |
| 20 | publication of an unapproved candidate | metadata_only_publication::test_unapproved_record_is_not_publishable; final_closure_candidate_gate::test_E2E_unapproved_candidate_output_is_refused_by_the_publication_gate | M18 |

## Limit for cases 7 and 8 (stated, not closed)

No Python module in `src/adp` starts an AI run. The AI roles (Agent A, Agent B, Integration Agent) are started by the scheduled-task agent that follows `docs/ops/scheduled-tasks/run-prompt.md`. A scan of every `subprocess` and `os` process call in `src/adp` finds only git and the adapter fetch helper (test N::test_no_python_module_launches_an_ai_run...). Therefore the only code level facts are:

* `run-targets-verify` returns exit 0 only when the prepared bundles equal the decision targets, 1 on any mismatch, 2 on invalid input.
* The prompt orders `run-targets-verify` before the delegation check and before Agent A, and maps exit 1 and 2 to a stop (FAILED_VALIDATION, FAILED_PREFLIGHT).

A missing or failed verification is not blocked by code at the point where the roles are started. `dual-register-run`, `dual-integration-prepare` and `analyze-ingest` do not check that `run-targets-verify` passed. A prompt prohibition is not runtime enforcement. Closing this needs a design decision (for example a verification receipt that `dual-register-run` requires). It was not added here because it changes the OPS Hotfix contract. Reported as an open risk to the orchestrator.

## Defects found while mapping

* `LIM.cap_from_definition` accepted `"session_cap": null` and returned None, which `effective_session_cap` treats as "no cap" (system max 5). A scheduled definition with a null cap therefore ran with 5. Fixed in commit fe67fd0 (validator) with a regression case in ops041::test_cap_from_definition_rejects_bad_definitions.

## Update: cases 7 and 8 after the verification receipt

The limit stated above (a missing or failed verification is not blocked by code) holds for the AI launch only. For artifacts, a bound directory now refuses registration, integration, ingest and delivery without a valid receipt. Case 7 (`run-targets-verify` not executed): PARTIALLY_ENFORCED. Case 8 (AI execution after a failed verification): NOT_ENFORCED, because Python cannot prevent an AI launch and downstream refusal is not counted as launch control. AI_LAUNCH_PREVENTION is NOT_ENFORCED; UNVERIFIED_ARTIFACT_ACCEPTANCE_PREVENTION is ENFORCED for bound directories. The 25 mandatory cases and 5 positive cases are in `docs/ops/phase-1.1-final-defect-closure/negative-test-report.md`.
