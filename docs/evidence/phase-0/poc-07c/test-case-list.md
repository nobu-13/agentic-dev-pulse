# POC-07C-2 test case list (generated from c2-results.json)

Generated mechanically from the recorded results. `expected` and `actual` are the values recorded by the test runner; `verdict` is computed by `judge()` in `tests/poc-07c/test_c2.py`. Full inputs are in `c2-results.json`.

Totals: 50 Test IDs, 510 cases.

## C2-01 (P0, 25 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_valid | valid Evidence at S1 | accept | accepted | PASS |
| s2_valid | valid Evidence + Manifest + local view at S2 | accept | accepted | PASS |
| s2_valid_optional_notes | valid S2 including an allowed optional notes file | accept | accepted | PASS |
| evidence_smoke_no_sources | smoke kind without sources | accept | accepted | PASS |
| evidence_delivery_report | delivery_report kind with sources | accept | accepted | PASS |
| evidence_run_manifest_sha256 | optional run_manifest_sha256 present | accept | accepted | PASS |
| evidence_http_status_omitted | optional http_status omitted | accept | accepted | PASS |
| vr_S1_real | Validation Result from a real S1 report | accept | accepted | PASS |
| vr_S2_real | Validation Result from a real S2 report | accept | accepted | PASS |
| vr_S3 | S3 catalogue record (manifest set, head null) | accept | accepted | PASS |
| vr_S4 | S4 catalogue record (head set) | accept | accepted | PASS |
| vr_S5 | S5 catalogue record | accept | accepted | PASS |
| vr_S6 | S6 catalogue record | accept | accepted | PASS |
| vr_S7 | S7 catalogue record | accept | accepted | PASS |
| contract_valid | the PoC external contract file as shipped | accept | accepted | PASS |
| anchor_transport_pre_write | TRANSPORT anchor, head null | accept | accepted | PASS |
| anchor_transport_post_write | TRANSPORT anchor with head | accept | accepted | PASS |
| anchor_trusted_structure | TRUSTED anchor structure from github_actions issuer (structure only) | accept | accepted | PASS |
| publish_passed | PASSED Validation Result is publishable | value=[true, "publish.allowed"] | value=[true, "publish.allowed"] | PASS |
| generator_deterministic | two synthetic generations give identical bytes | value=true | value=true | PASS |
| schema_lint_evidence | shipped evidence schema passes the strict lint | accept | accepted | PASS |
| schema_lint_manifest | shipped manifest schema passes the strict lint | accept | accepted | PASS |
| schema_lint_validation-result | shipped validation-result schema passes the strict lint | accept | accepted | PASS |
| schema_lint_contract | shipped contract schema passes the strict lint | accept | accepted | PASS |
| schema_lint_anchor | shipped anchor schema passes the strict lint | accept | accepted | PASS |

## C2-02 (P0, 24 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_missing_schema_version | Evidence without schema_version | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_run_id | Evidence without run_id | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_executed_at_utc | Evidence without executed_at_utc | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_base_commit_sha | Evidence without base_commit_sha | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_evidence_kind | Evidence without evidence_kind | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_evidence_class | Evidence without evidence_class | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_missing_collection | Evidence without collection | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_sources_required | collected_summary without sources | reject evidence.sources_required | rejected evidence.sources_required | PASS |
| evidence_sources_empty | collected_summary with empty sources | reject evidence.sources_required | rejected evidence.sources_required | PASS |
| evidence_source_field_missing | source without raw_sha256 | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_collection_failures_missing | collection without failures | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_schema_version | Manifest without schema_version | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_run_id | Manifest without run_id | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_base_commit_sha | Manifest without base_commit_sha | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_generated_at_utc | Manifest without generated_at_utc | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_contract_sha256 | Manifest without contract_sha256 | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_missing_files | Manifest without files | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_file_entry_field_missing | Manifest file entry without sha256 | reject schema.invalid | rejected schema.invalid | PASS |
| vr_missing_checks_digest | Validation Result without checks_digest | reject schema.invalid | rejected schema.invalid | PASS |
| vr_missing_target | Validation Result without target | reject schema.invalid | rejected schema.invalid | PASS |
| vr_missing_authenticity | Validation Result without authenticity | reject schema.invalid | rejected schema.invalid | PASS |
| vr_head_key_missing | target.head_commit_sha key absent (null is allowed, absence is not) | reject schema.invalid | rejected schema.invalid | PASS |
| contract_missing_required | contract without required | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_missing_manifest_sha256 | anchor without manifest_sha256 | reject schema.invalid | rejected schema.invalid | PASS |

## C2-03 (P0, 20 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_kind_OK | evidence_kind 'OK' | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_class_REAL | evidence_class 'REAL' | reject schema.invalid | rejected schema.invalid | PASS |
| collection_status_OK | collection.status 'OK' | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_kind_lowercase | evidence_kind case variant | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_kind_binary | Manifest file kind 'binary' | reject schema.invalid | rejected schema.invalid | PASS |
| vr_integrity_OK | integrity 'OK' | reject schema.invalid | rejected schema.invalid | PASS |
| vr_stage_S9 | stage 'S9' | reject schema.invalid | rejected schema.invalid | PASS |
| vr_executor_unknown | executor 'manual' | reject schema.invalid | rejected schema.invalid | PASS |
| kind_not_allowed_by_contract | smoke kind when the contract allows only collected_summary | reject evidence.kind_not_allowed | rejected evidence.kind_not_allowed | PASS |
| partial_not_allowed | partial collection under default contract | reject evidence.incomplete_collection | rejected evidence.incomplete_collection | PASS |
| partial_allowed_when_contract_allows | partial with failures when contract allows | accept | accepted | PASS |
| partial_without_failures | partial with empty failures | reject evidence.failures_inconsistent | rejected evidence.failures_inconsistent | PASS |
| complete_with_failures | complete with a failure entry | reject evidence.failures_inconsistent | rejected evidence.failures_inconsistent | PASS |
| source_url_http | source_url with http scheme | reject evidence.source_url | rejected evidence.source_url | PASS |
| source_url_space | source_url with whitespace | reject evidence.source_url | rejected evidence.source_url | PASS |
| source_url_no_host | source_url without host | reject evidence.source_url | rejected evidence.source_url | PASS |
| sha256_uppercase | raw_sha256 uppercase hex | reject schema.invalid | rejected schema.invalid | PASS |
| sha256_short | content_sha256 63 chars | reject schema.invalid | rejected schema.invalid | PASS |
| base_sha_uppercase | base_commit_sha uppercase | reject schema.invalid | rejected schema.invalid | PASS |
| base_sha_mismatch | base_commit_sha valid but differs from the fixed Base | reject base_commit.mismatch | rejected base_commit.mismatch | PASS |

## C2-04 (P0, 5 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_with_verification | Evidence carrying a verification block | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_with_status_PASSED | Evidence carrying status PASSED | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_agent_self_report | Evidence with agent_self_report verification | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_with_integrity | Evidence carrying integrity PASSED | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_with_authenticity | Evidence claiming authenticity | reject schema.invalid | rejected schema.invalid | PASS |

## C2-05 (P0, 8 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| passed_publishable | derived PASSED | value=[true, "publish.allowed"] | value=[true, "publish.allowed"] | PASS |
| failed_not_publishable | derived FAILED (consistent record) | value=[false, "publish.integrity_failed"] | value=[false, "publish.integrity_failed"] | PASS |
| not_verified_not_publishable | derived NOT_VERIFIED (consistent record) | value=[false, "publish.integrity_not_verified"] | value=[false, "publish.integrity_not_verified"] | PASS |
| claims_passed_has_failed | claims PASSED but a check FAILED | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |
| claims_passed_has_not_verified | claims PASSED but a check is NOT_VERIFIED | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |
| claims_not_verified_all_pass | claims NOT_VERIFIED though all checks passed | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |
| claims_trusted | claims TRUSTED_ANCHORED | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |
| garbage | non-JSON bytes | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |

## C2-06 (P0, 15 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_trailing_comma | Evidence bytes: trailing_comma | reject json.invalid | rejected json.invalid | PASS |
| evidence_truncated | Evidence bytes: truncated | reject json.invalid | rejected json.invalid | PASS |
| evidence_plain_text | Evidence bytes: plain_text | reject json.invalid | rejected json.invalid | PASS |
| evidence_single_quotes | Evidence bytes: single_quotes | reject json.invalid | rejected json.invalid | PASS |
| evidence_comment | Evidence bytes: comment | reject json.invalid | rejected json.invalid | PASS |
| evidence_unquoted_key | Evidence bytes: unquoted_key | reject json.invalid | rejected json.invalid | PASS |
| evidence_trailing_garbage | Evidence bytes: trailing_garbage | reject json.invalid | rejected json.invalid | PASS |
| evidence_two_documents | Evidence bytes: two_documents | reject json.invalid | rejected json.invalid | PASS |
| evidence_empty | Evidence zero bytes | reject json.empty | rejected json.empty | PASS |
| evidence_array_top_level | valid JSON but not an object | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_truncated | Manifest truncated | reject json.invalid | rejected json.invalid | PASS |
| manifest_empty | Manifest zero bytes | reject json.empty | rejected json.empty | PASS |
| contract_trailing_comma | contract with trailing comma | reject json.invalid | rejected json.invalid | PASS |
| vr_truncated | Validation Result truncated | reject json.invalid | rejected json.invalid | PASS |
| anchor_plain_text | anchor plain text | reject json.invalid | rejected json.invalid | PASS |

## C2-07 (P1, 6 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| dup_simple | {"a":1,"a":2} | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_same_value | same value twice | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_nested | duplicate in nested object | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_in_array_object | duplicate inside array element | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_escaped | "a" and "\u0061" decode to the same key | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| case_different_keys_ok | keys differing only by case are distinct | accept | accepted | PASS |

## C2-08 (P0, 9 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_NaN | NaN literal as http_status | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| evidence_Infinity | Infinity literal | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| evidence_neg_Infinity | -Infinity literal | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| evidence_1e999 | 1e999 overflows to infinity | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| evidence_neg_1e999 | -1e999 overflows to -infinity | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| top_level_NaN | {"a": NaN} | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| array_Infinity | [Infinity] | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| manifest_NaN | NaN as Manifest bytes | reject json.nan_rejected | rejected json.nan_rejected | PASS |
| finite_float_loads | finite float is valid JSON (type is judged by the schema) | accept | accepted | PASS |

## C2-09 (P1, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| evidence_top_level | unknown top-level field | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_source_item | unknown field in a source | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_collection | unknown field in collection | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_top_level | unknown field in Manifest | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_file_item | unknown field in a file entry | reject schema.invalid | rejected schema.invalid | PASS |
| vr_top_level | unknown field in Validation Result | reject schema.invalid | rejected schema.invalid | PASS |
| vr_target | unknown field in target | reject schema.invalid | rejected schema.invalid | PASS |
| vr_check_item | unknown field in a check | reject schema.invalid | rejected schema.invalid | PASS |
| contract_top_level | unknown field in contract | reject schema.invalid | rejected schema.invalid | PASS |
| contract_required_item | unknown field in a required entry | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_top_level | unknown field in anchor | reject schema.invalid | rejected schema.invalid | PASS |

## C2-10 (P1, 2 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| legacy_api_pr_smoke | legacy api-pr-smoke.json shape as a new payload | reject schema.invalid | rejected schema.invalid | PASS |
| legacy_plus_schema_version | legacy shape with only schema_version added | reject schema.invalid | rejected schema.invalid | PASS |

## C2-11 (P0, 3 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| manifest_ref_object | Evidence with manifest_ref {path, sha256} | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_ref_null | Evidence with manifest_ref null | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_sha256_field | Evidence with manifest_sha256 | reject schema.invalid | rejected schema.invalid | PASS |

## C2-12 (P0, 4 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| manifest_verification | Manifest with verification block | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_required_artifacts | Manifest with required_artifacts | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_entry_required_flag | file entry with required flag | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_self_hash_field | Manifest embedding its own hash | reject schema.invalid | rejected schema.invalid | PASS |

## C2-13 (P0, 4 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| nested_verification_kind | verification.kind deterministic_script + PASSED inside Evidence | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_checks_array | Evidence embedding a checks array | reject schema.invalid | rejected schema.invalid | PASS |
| vr_claim_passed_without_required_checks | agent-written V: PASSED with only one check | reject vr.check_missing,vr.overall_mismatch | rejected vr.check_missing,vr.overall_mismatch | PASS |
| forged_v_not_publishable | forged PASSED V lacking required checks is not publishable | value=[false, "publish.invalid_result"] | value=[false, "publish.invalid_result"] | PASS |

## C2-14 (P0, 29 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| reject_oneOf | schema with oneOf must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_not | schema with not must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_uniqueItems | schema with uniqueItems must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_patternProperties | schema with patternProperties must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_dependencies | schema with dependencies must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_format | schema with format must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_exclusiveMinimum | schema with exclusiveMinimum must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_multipleOf | schema with multipleOf must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_propertyNames | schema with propertyNames must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_minProperties_in_then | schema with minProperties_in_then must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_unsupported_in_definitions | schema with unsupported_in_definitions must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_pattern_unanchored | schema with pattern_unanchored must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_pattern_no_caret | schema with pattern_no_caret must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_pattern_unicode_class | schema with pattern_unicode_class must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_pattern_not_compiling | schema with pattern_not_compiling must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_open_object | schema with open_object must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_additional_schema_valued | schema with additional_schema_valued must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_additional_true | schema with additional_true must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_items_list | schema with items_list must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_ref_missing | schema with ref_missing must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_ref_external | schema with ref_external must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_unknown_type | schema with unknown_type must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_required_undeclared | schema with required_undeclared must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_empty_enum | schema with empty_enum must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| reject_nested_open_object | schema with nested_open_object must fail the lint | reject schema.lint | rejected schema.lint | PASS |
| accept_minimal | minimal closed schema with anchored pattern | accept | accepted | PASS |
| fail_closed_validate | validate_strict refuses to validate against a schema with an unsupported keyword | reject schema.lint | rejected schema.lint | PASS |
| fail_closed_unevaluated_branch | unsupported keyword in a branch that would never be evaluated still fails | reject schema.lint | rejected schema.lint | PASS |
| valid_instance_ok | same minimal schema validates a valid instance | accept | accepted | PASS |

## C2-15 (P0, 33 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| nonexistent_0 | executed_at_utc '2026-02-30T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_1 | executed_at_utc '2026-12-08T24:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_2 | executed_at_utc '2026-12-08T23:59:60Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_3 | executed_at_utc '2026-13-01T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_4 | executed_at_utc '2027-02-29T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_5 | executed_at_utc '0000-01-01T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_6 | executed_at_utc '1969-12-31T23:59:59Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_7 | executed_at_utc '2101-01-01T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_8 | executed_at_utc '2026-04-31T00:00:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| nonexistent_9 | executed_at_utc '2026-12-08T00:60:00Z' | reject datetime.invalid | rejected datetime.invalid | PASS |
| badformat_0 | executed_at_utc '2026-1-1T0:0:0Z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_1 | executed_at_utc '２０２６-12-08T00:05:00Z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_2 | executed_at_utc '2026-12-08T00:05:00Z\n' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_3 | executed_at_utc '2026-12-08 00:05:00Z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_4 | executed_at_utc '2026-12-08T00:05:00+00:00' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_5 | executed_at_utc '2026-12-08T00:05:00' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_6 | executed_at_utc '2026-12-08T00:05:00z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_7 | executed_at_utc '2026-12-08T00:05:00.000Z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_8 | executed_at_utc '' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_9 | executed_at_utc ' 2026-12-08T00:05:00Z' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_10 | executed_at_utc '20261208' | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_11 | executed_at_utc 20261208 | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_12 | executed_at_utc None | reject schema.invalid | rejected schema.invalid | PASS |
| badformat_13 | executed_at_utc True | reject schema.invalid | rejected schema.invalid | PASS |
| before_run_id_time | executed before the run_id timestamp | reject datetime.before_run | rejected datetime.before_run | PASS |
| future_beyond_skew | one second beyond now+300s | reject datetime.future | rejected datetime.future | PASS |
| future_boundary_ok | exactly now+300s | accept | accepted | PASS |
| equal_run_time_ok | equal to the run_id timestamp | accept | accepted | PASS |
| source_retrieved_invalid | source retrieved_at 2026-02-30 | reject datetime.invalid | rejected datetime.invalid | PASS |
| source_retrieved_future | source retrieved_at in the future | reject datetime.future | rejected datetime.future | PASS |
| manifest_generated_invalid | Manifest generated_at 2026-02-30 | reject datetime.invalid | rejected datetime.invalid | PASS |
| vr_started_invalid | Validation Result started_at 24:00:00 | reject datetime.invalid | rejected datetime.invalid | PASS |
| anchor_issued_invalid | anchor issued_at 2026-13-01 | reject datetime.invalid | rejected datetime.invalid | PASS |

## C2-16 (P0, 17 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| http_status_true | http_status true | reject schema.invalid | rejected schema.invalid | PASS |
| http_status_false | http_status false | reject schema.invalid | rejected schema.invalid | PASS |
| http_status_string | http_status "200" | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_true | Manifest files[0].bytes true | reject schema.invalid | rejected schema.invalid | PASS |
| vr_manifest_bytes_true | target.manifest_bytes true (nullable integer) | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_manifest_bytes_true | anchor manifest_bytes true | reject schema.invalid | rejected schema.invalid | PASS |
| contract_max_files_true | contract max_files true | reject schema.invalid | rejected schema.invalid | PASS |
| contract_bool_as_int | allow_incomplete_collection 0 | reject schema.invalid | rejected schema.invalid | PASS |
| contract_bool_as_string | allow_incomplete_collection "false" | reject schema.invalid | rejected schema.invalid | PASS |
| const_1_true | const 1 vs true | reject schema.invalid | rejected schema.invalid | PASS |
| const_true_1 | const true vs 1 | reject schema.invalid | rejected schema.invalid | PASS |
| enum_01_true | enum [0,1] vs true | reject schema.invalid | rejected schema.invalid | PASS |
| enum_01_false | enum [0,1] vs false | reject schema.invalid | rejected schema.invalid | PASS |
| enum_nested | enum [[1]] vs [true] | reject schema.invalid | rejected schema.invalid | PASS |
| const_1_int | const 1 vs 1 | accept | accepted | PASS |
| enum_12_int | enum [1,2] vs 2 | accept | accepted | PASS |
| integer_type_true | type integer vs true | reject schema.invalid | rejected schema.invalid | PASS |

## C2-17 (P0, 12 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| manifest_bytes_float | Manifest bytes 10.0 | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_exponent | Manifest bytes 1e2 (float) | reject schema.invalid | rejected schema.invalid | PASS |
| http_status_float | http_status 200.0 | reject schema.invalid | rejected schema.invalid | PASS |
| http_status_exponent | http_status 2e2 | reject schema.invalid | rejected schema.invalid | PASS |
| vr_bytes_float | target.manifest_bytes 5.5 | reject schema.invalid | rejected schema.invalid | PASS |
| contract_max_files_float | max_files 20.0 | reject schema.invalid | rejected schema.invalid | PASS |
| const_1_float | const 1 vs 1.0 | reject schema.invalid | rejected schema.invalid | PASS |
| const_float_int | const 1.0 vs 1 | reject schema.invalid | rejected schema.invalid | PASS |
| enum_1_float | enum [1] vs 1.0 | reject schema.invalid | rejected schema.invalid | PASS |
| integer_type_1_5 | type integer vs 1.5 | reject schema.invalid | rejected schema.invalid | PASS |
| number_type_accepts_int_and_float | type number vs 1.5 | accept | accepted | PASS |
| number_type_accepts_int | type number vs 1 | accept | accepted | PASS |

## C2-18 (P0, 15 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| invalid_utf8_ff_fe | bytes FF FE 7B 7D | reject json.utf8 | rejected json.utf8 | PASS |
| truncated_multibyte | truncated 3-byte sequence | reject json.utf8 | rejected json.utf8 | PASS |
| overlong_encoding | overlong C0 AF | reject json.utf8 | rejected json.utf8 | PASS |
| encoded_surrogate | UTF-8 encoded surrogate ED A0 80 | reject json.utf8 | rejected json.utf8 | PASS |
| bom_prefix | UTF-8 BOM | reject json.bom | rejected json.bom | PASS |
| lone_high_surrogate_value | \ud800 in a value | reject json.surrogate | rejected json.surrogate | PASS |
| lone_low_surrogate_value | \udc00 in a value | reject json.surrogate | rejected json.surrogate | PASS |
| lone_surrogate_key | \ud800 in a key | reject json.surrogate | rejected json.surrogate | PASS |
| reversed_pair | low then high surrogate | reject json.surrogate | rejected json.surrogate | PASS |
| utf16le_document | '{}' encoded as UTF-16LE | reject json.invalid | rejected json.invalid | PASS |
| raw_control_char | raw 0x01 inside a string | reject json.invalid | rejected json.invalid | PASS |
| valid_surrogate_pair | escaped surrogate pair is a valid character | accept | accepted | PASS |
| valid_japanese | valid UTF-8 text | accept | accepted | PASS |
| evidence_with_bom | valid Evidence preceded by a BOM | reject json.bom | rejected json.bom | PASS |
| evidence_surrogate_in_failures | lone surrogate escape in collection.failures | reject json.surrogate | rejected json.surrogate | PASS |

## C2-19 (P0, 6 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| dup_evidence | duplicate key in Evidence | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_manifest | duplicate key in Manifest | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_contract | duplicate key in contract | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_vr | duplicate key in Validation Result | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_anchor | duplicate key in anchor | reject json.duplicate_key | rejected json.duplicate_key | PASS |
| dup_nested_evidence | duplicate nested key in Evidence collection | reject json.duplicate_key | rejected json.duplicate_key | PASS |

## C2-20 (P0, 20 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| format_trailing_newline | run_id '20261208T000000Z-0a1b2c3d\n' | reject schema.invalid | rejected schema.invalid | PASS |
| format_fullwidth_digits | run_id '２０２６１２０８T000000Z-0a1b2c3d' | reject schema.invalid | rejected schema.invalid | PASS |
| format_uppercase_hex | run_id '20261208T000000Z-0A1B2C3D' | reject schema.invalid | rejected schema.invalid | PASS |
| format_short_hex | run_id '20261208T000000Z-0a1b2c3' | reject schema.invalid | rejected schema.invalid | PASS |
| format_long_hex | run_id '20261208T000000Z-0a1b2c3d0' | reject schema.invalid | rejected schema.invalid | PASS |
| format_no_Z | run_id '20261208T000000-0a1b2c3d' | reject schema.invalid | rejected schema.invalid | PASS |
| format_empty | run_id '' | reject schema.invalid | rejected schema.invalid | PASS |
| format_leading_space | run_id ' 20261208T000000Z-0a1b2c3d' | reject schema.invalid | rejected schema.invalid | PASS |
| format_lowercase_t | run_id '20261208t000000Z-0a1b2c3d' | reject schema.invalid | rejected schema.invalid | PASS |
| format_number | run_id 20261208 | reject schema.invalid | rejected schema.invalid | PASS |
| impossible_date | run_id with month 13 | reject run_id.invalid | rejected run_id.invalid | PASS |
| impossible_time | run_id with hour 24 | reject run_id.invalid | rejected run_id.invalid | PASS |
| impossible_feb30 | run_id with Feb 30 | reject run_id.invalid | rejected run_id.invalid | PASS |
| valid_but_other_run | valid run_id, different time | reject run_id.mismatch | rejected run_id.mismatch | PASS |
| valid_but_other_suffix | valid run_id, different suffix | reject run_id.mismatch | rejected run_id.mismatch | PASS |
| manifest_other_run | Manifest with another valid run_id | reject run_id.mismatch | rejected run_id.mismatch | PASS |
| vr_run_id_trailing_newline | Validation Result target.run_id with newline | reject schema.invalid | rejected schema.invalid | PASS |
| strict_parse_ok | parse_run_id accepts the fixture | accept | accepted | PASS |
| strict_parse_newline | parse_run_id rejects trailing newline | reject run_id.invalid | rejected run_id.invalid | PASS |
| strict_parse_fullwidth | parse_run_id rejects full-width digits | reject run_id.invalid | rejected run_id.invalid | PASS |

## C2-21 (P1, 14 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| depth_30_ok | 30 nested arrays | accept | accepted | PASS |
| depth_40_rejected | 40 nested arrays | reject json.too_deep | rejected json.too_deep | PASS |
| depth_100000_recursion | 100000 nested arrays (parser recursion) | reject json.too_deep | rejected json.too_deep | PASS |
| oversize_document | document larger than 1 MiB | reject json.too_large | rejected json.too_large | PASS |
| huge_integer_literal | 5000-digit integer literal | reject json.number_invalid | rejected json.number_invalid | PASS |
| manifest_400_digit_integer | Manifest bytes with a 400-digit integer | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_21_files | Manifest with 21 files (schema maxItems 20) | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_over_cap | files[0].bytes 1048577 | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_zero | files[0].bytes 0 | reject schema.invalid | rejected schema.invalid | PASS |
| contract_max_files_exceeded | 3 files under a contract with max_files 2 | reject manifest.too_many_files | rejected manifest.too_many_files | PASS |
| contract_max_bytes_exceeded | evidence larger than max_bytes_per_file 100 | reject manifest.file_too_large | rejected manifest.file_too_large | PASS |
| contract_max_files_21 | contract max_files 21 | reject schema.invalid | rejected schema.invalid | PASS |
| contract_max_bytes_over | contract max_bytes_per_file 1048577 | reject schema.invalid | rejected schema.invalid | PASS |
| contract_max_bytes_zero | contract max_bytes_per_file 0 | reject schema.invalid | rejected schema.invalid | PASS |

## C2-22 (P0, 13 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| derive_all_passed | all PASSED | value="PASSED" | value="PASSED" | PASS |
| derive_one_failed | one FAILED | value="FAILED" | value="FAILED" | PASS |
| derive_one_not_verified | one NOT_VERIFIED | value="NOT_VERIFIED" | value="NOT_VERIFIED" | PASS |
| derive_failed_beats_not_verified | FAILED + NOT_VERIFIED | value="FAILED" | value="FAILED" | PASS |
| derive_missing_required | required check absent | value="FAILED" | value="FAILED" | PASS |
| derive_unknown_result | unknown result string | value="FAILED" | value="FAILED" | PASS |
| derive_bool_result | result is boolean true | value="FAILED" | value="FAILED" | PASS |
| derive_empty | empty checks | value="FAILED" | value="FAILED" | PASS |
| derive_bad_stage | unknown stage | value="FAILED" | value="FAILED" | PASS |
| derive_not_a_list | checks is not a list | value="FAILED" | value="FAILED" | PASS |
| e2e_bad_evidence_yields_FAILED | S1 on broken Evidence gives integrity FAILED and a structurally valid record | value=["FAILED", true] | value=["FAILED", true] | PASS |
| e2e_bad_evidence_unrun_checks_not_verified | checks after the parse failure are NOT_VERIFIED, not PASSED | value=["NOT_VERIFIED"] | value=["NOT_VERIFIED"] | PASS |
| e2e_valid_yields_PASSED | real S2 on valid artifacts gives PASSED with every required id recorded once | value=["PASSED", true] | value=["PASSED", true] | PASS |

## C2-23 (P0, 6 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| claims_passed_with_failed | claims PASSED, a check FAILED (digest fixed) | reject vr.overall_mismatch | rejected vr.overall_mismatch | PASS |
| claims_passed_with_not_verified | claims PASSED, a check NOT_VERIFIED | reject vr.overall_mismatch | rejected vr.overall_mismatch | PASS |
| claims_failed_all_pass | claims FAILED, all PASSED | reject vr.overall_mismatch | rejected vr.overall_mismatch | PASS |
| claims_not_verified_all_pass | claims NOT_VERIFIED, all PASSED | reject vr.overall_mismatch | rejected vr.overall_mismatch | PASS |
| claims_passed_digest_stale | check flipped to FAILED, digest and integrity left stale | reject vr.digest_mismatch | rejected vr.digest_mismatch,vr.overall_mismatch | PASS |
| claims_failed_when_not_verified | claims FAILED while derived NOT_VERIFIED | reject vr.overall_mismatch | rejected vr.overall_mismatch | PASS |

## C2-24 (P1, 5 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| nv_record_is_structurally_valid | consistent NOT_VERIFIED record is a valid record | accept | accepted | PASS |
| nv_not_publishable | NOT_VERIFIED is not publishable | value=[false, "publish.integrity_not_verified"] | value=[false, "publish.integrity_not_verified"] | PASS |
| failed_distinct_from_nv | FAILED is reported with a different code than NOT_VERIFIED | value=[false, "publish.integrity_failed"] | value=[false, "publish.integrity_failed"] | PASS |
| nv_and_failed_codes_differ | the two refusal codes differ | value=true | value=true | PASS |
| nv_recorded_for_unreached_checks | an invalid Evidence leaves later checks NOT_VERIFIED in the report | value=["NOT_VERIFIED"] | value=["NOT_VERIFIED"] | PASS |

## R10-01 (P0, 5 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| s1_manifest_null_head_null | S1 with manifest fields and head null | accept | accepted | PASS |
| s1_manifest_present | S1 with a valid manifest hash and size | accept | accepted | PASS |
| s1_sha_only | S1 sha set, bytes null | reject vr.manifest_fields_inconsistent | rejected vr.manifest_fields_inconsistent | PASS |
| s1_bytes_only | S1 bytes set, sha null | reject vr.manifest_fields_inconsistent | rejected vr.manifest_fields_inconsistent | PASS |
| s1_head_valid_allowed | S1 with a valid head sha | accept | accepted | PASS |

## R10-02 (P0, 8 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| s2_manifest_null | S2 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s3_manifest_null | S3 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s4_manifest_null | S4 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s5_manifest_null | S5 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s6_manifest_null | S6 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s7_manifest_null | S7 with null manifest fields | reject vr.manifest_required | rejected vr.manifest_required | PASS |
| s2_sha_only | S2 bytes null only | reject vr.manifest_fields_inconsistent,vr.manifest_required | rejected vr.manifest_fields_inconsistent,vr.manifest_required | PASS |
| s2_both_set | S2 with both set | accept | accepted | PASS |

## R10-03 (P0, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| s2_head_null | S2 head null | accept | accepted | PASS |
| s3_head_null | S3 head null | accept | accepted | PASS |
| s3_head_set | S3 head set | accept | accepted | PASS |
| s4_head_null | S4 with head null | reject vr.head_required | rejected vr.head_required | PASS |
| s4_head_set | S4 with head set | accept | accepted | PASS |
| s5_head_null | S5 with head null | reject vr.head_required | rejected vr.head_required | PASS |
| s5_head_set | S5 with head set | accept | accepted | PASS |
| s6_head_null | S6 with head null | reject vr.head_required | rejected vr.head_required | PASS |
| s6_head_set | S6 with head set | accept | accepted | PASS |
| s7_head_null | S7 with head null | reject vr.head_required | rejected vr.head_required | PASS |
| s7_head_set | S7 with head set | accept | accepted | PASS |

## R10-04 (P0, 7 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| head_uppercase | head sha uppercase | reject schema.invalid | rejected schema.invalid | PASS |
| head_39_chars | head sha 39 chars | reject schema.invalid | rejected schema.invalid | PASS |
| head_integer | head sha integer | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_sha_uppercase | manifest sha256 uppercase | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_zero | manifest bytes 0 | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_bytes_negative | manifest bytes -1 | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_sha_not_string | manifest sha256 integer | reject schema.invalid | rejected schema.invalid | PASS |

## R11-01 (P0, 13 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| current_run_ok | notes under the current run | accept | accepted | PASS |
| name_with_digits_dash | notes-0-9.md | accept | accepted | PASS |
| name_40_chars_ok | 40 chars after notes- | accept | accepted | PASS |
| name_41_chars_rejected | 41 chars after notes- | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| other_run_id | valid run_id of a different run | reject manifest.outside_publish_root,manifest.path_not_allowed | rejected manifest.outside_publish_root,manifest.path_not_allowed | PASS |
| uppercase_hex_run_id | uppercase hex in run_id directory | reject manifest.outside_publish_root,manifest.path_not_allowed | rejected manifest.outside_publish_root,manifest.path_not_allowed | PASS |
| run_id_with_suffix | run_id directory with an extra suffix | reject manifest.outside_publish_root,manifest.path_not_allowed | rejected manifest.outside_publish_root,manifest.path_not_allowed | PASS |
| uppercase_name | notes-A.md | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| wrong_extension | notes-a.txt | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| nested_directory | notes-a/b.md | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| wrong_prefix | NOTES-a.md | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| unlisted_name | extra.json under the run directory | reject manifest.path_not_allowed | rejected manifest.path_not_allowed | PASS |
| kind_mismatch | notes file registered with kind data | reject manifest.kind_mismatch | rejected manifest.kind_mismatch | PASS |

## R11-02 (P0, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| old_style_no_placeholder | regex fixed to [0-9TZ-]+ without {run_id} | reject contract.optional_not_run_bound | rejected contract.optional_not_run_bound | PASS |
| dollar_instead_of_Z | ends with $ (allows trailing newline) | reject contract.regex_unanchored | rejected contract.regex_unanchored | PASS |
| no_caret | no ^ anchor | reject contract.regex_unanchored | rejected contract.optional_outside_root,contract.regex_unanchored | PASS |
| dot_star | contains .* | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| alternation | contains \| | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| unicode_class | contains \d | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| placeholder_twice | two {run_id} | reject contract.optional_not_run_bound | rejected contract.optional_not_run_bound | PASS |
| broken_regex | uncompilable character class | reject contract.optional_regex_invalid | rejected contract.optional_regex_invalid | PASS |
| outside_publish_root | regex outside publish_root | reject contract.optional_outside_root | rejected contract.optional_outside_root | PASS |
| valid_variant | valid run-bound regex | accept | accepted | PASS |
| no_optional_ok | empty optional list | accept | accepted | PASS |

## R11-03 (P0, 12 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| expand_ok | expand_template with the fixed run_id | accept | accepted | PASS |
| expand_regex_metachar | run_id '..*' is refused before substitution | reject run_id.invalid | rejected run_id.invalid | PASS |
| expand_newline | run_id with trailing newline is refused | reject run_id.invalid | rejected run_id.invalid | PASS |
| expand_uppercase | uppercase hex run_id is refused | reject run_id.invalid | rejected run_id.invalid | PASS |
| expand_two_placeholders | template with two placeholders is refused | reject contract.template_invalid | rejected contract.template_invalid | PASS |
| expand_no_placeholder | template without a placeholder is refused | reject contract.template_invalid | rejected contract.template_invalid | PASS |
| match_optional_bad_run | match_optional refuses an invalid run_id | reject run_id.invalid | rejected run_id.invalid | PASS |
| match_current_run | matches a path of the current run | value="doc" | value="doc" | PASS |
| no_match_other_run | does not match a path of another run | value=null | value=null | PASS |
| no_match_uppercase_run | does not match an uppercase-hex run directory | value=null | value=null | PASS |
| no_match_trailing_newline | does not match a path with a trailing newline | value=null | value=null | PASS |
| other_run_matches_its_own | the same regex fixed to the other run matches that run only | value=["doc", null] | value=["doc", null] | PASS |

## R12-01 (P0, 32 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| sets_equal_ok | local files equal the Manifest entries plus MANIFEST.json | accept | accepted | PASS |
| unregistered_local_file | extra local file not in the Manifest | reject sets.unregistered_local_file | rejected sets.unregistered_local_file | PASS |
| missing_local_file | Manifest entry without a local file | reject sets.missing_local_file | rejected sets.missing_local_file | PASS |
| manifest_absent_locally | no MANIFEST.json in the local view | reject manifest.not_present | rejected manifest.not_present | PASS |
| manifest_differs_locally | local MANIFEST.json bytes differ from the checked bytes | reject manifest.not_present | rejected manifest.not_present | PASS |
| hash_mismatch | local data.json changed, same size | reject files.hash_mismatch | rejected files.hash_mismatch | PASS |
| size_and_hash_mismatch | local data.json grown by one byte | reject files.hash_mismatch,files.size_mismatch | rejected files.hash_mismatch,files.size_mismatch | PASS |
| empty_local_file | local data.json is empty | reject files.empty,files.hash_mismatch | rejected files.empty,files.hash_mismatch,files.size_mismatch | PASS |
| evidence_unbound | checked Evidence differs from the registered one | reject files.evidence_unbound | rejected files.evidence_unbound | PASS |
| kind_mismatch_evidence_as_data | evidence entry registered with kind data | reject manifest.kind_mismatch | rejected manifest.kind_mismatch | PASS |
| contract_hash_mismatch | Manifest contract_sha256 differs from the Base contract | reject manifest.contract_mismatch | rejected manifest.contract_mismatch | PASS |
| base_sha_mismatch | Manifest base_commit_sha differs | reject base_commit.mismatch | rejected base_commit.mismatch | PASS |
| required_missing_both_sides | data.json removed from Manifest and local view | reject contract.required_missing | rejected contract.required_missing | PASS |
| evidence_removed_both_sides | evidence.json removed from Manifest and local view | reject contract.required_missing,files.evidence_unbound | rejected contract.required_missing,files.evidence_unbound | PASS |
| self_reference_upper_same_dir | Manifest lists docs/evidence/runs/20261208T000000Z-0a1b2c3d/MANIFEST.json | reject manifest.self_reference | rejected files.hash_mismatch,files.size_mismatch,manifest.path_not_allowed,manifest.self_reference,sets.missing_local_file | PASS |
| self_reference_lower_same_dir | Manifest lists docs/evidence/runs/20261208T000000Z-0a1b2c3d/manifest.json | reject manifest.self_reference | rejected manifest.path_not_allowed,manifest.self_reference | PASS |
| self_reference_upper_ext | Manifest lists docs/evidence/runs/20261208T000000Z-0a1b2c3d/MANIFEST.JSON | reject manifest.self_reference | rejected manifest.path_not_allowed,manifest.self_reference | PASS |
| self_reference_nested | Manifest lists docs/evidence/runs/20261208T000000Z-0a1b2c3d/sub/MANIFEST.json | reject manifest.self_reference | rejected manifest.path_not_allowed,manifest.self_reference | PASS |
| path_invalid_traversal | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/../x.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_absolute | Manifest path '/etc/x.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_backslash | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/a\\b.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_nul | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/a\x00b.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_dot_git | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/.git/x.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_space | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/a b.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_dot_component | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/./x.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| path_invalid_double_slash | Manifest path 'docs/evidence/runs/20261208T000000Z-0a1b2c3d/a//b.md' | reject manifest.path_invalid | rejected manifest.path_invalid,manifest.path_not_allowed | PASS |
| duplicate_casefold | Data.json next to data.json | reject manifest.duplicate_path | rejected manifest.duplicate_path,manifest.path_not_allowed | PASS |
| duplicate_exact | the same entry listed twice | reject manifest.duplicate_path | rejected manifest.duplicate_path | PASS |
| not_sorted | files not in ascending path order | reject manifest.not_sorted | rejected manifest.not_sorted | PASS |
| protected_scripts | Manifest registers protected path scripts/x.py | reject manifest.protected_path,manifest.outside_publish_root | rejected manifest.outside_publish_root,manifest.path_not_allowed,manifest.protected_path | PASS |
| protected_contracts | Manifest registers protected path docs/contracts/x.json | reject manifest.protected_path,manifest.outside_publish_root | rejected manifest.outside_publish_root,manifest.path_not_allowed,manifest.protected_path | PASS |
| protected_github | Manifest registers protected path .github/x.yml | reject manifest.protected_path,manifest.outside_publish_root | rejected manifest.outside_publish_root,manifest.path_not_allowed,manifest.protected_path | PASS |

## R12-02 (P0, 5 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| s2_records_exactly_the_required_ids | S2 report ids equal required_checks('S2') in order | value=true | value=true | PASS |
| s2_has_no_github_ids | no GitHub-side check id appears in an S2 report | value=[] | value=[] | PASS |
| s4_ids_are_github_side | GitHub-side ids belong to S3 or later only | value=[] | value=[] | PASS |
| s2_needs_no_changeset_input | check_s2 takes no changed-path input (valid without any GitHub data) | value=["evidence_bytes", "manifest_bytes", "local_files", "ctx"] | value=["evidence_bytes", "manifest_bytes", "local_files", "ctx"] | PASS |
| s2_catalogue_cumulative | required_checks('S3') extends S2 without removing ids | value=true | value=true | PASS |

## R12-03 (P0, 3 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| drop_required_consistent_manifest | internally consistent Manifest without data.json | reject contract.required_missing | rejected contract.required_missing | PASS |
| contract_required_ignores_manifest | required set is derived from the contract, not the Manifest | value=["docs/evidence/runs/20261208T000000Z-0a1b2c3d/data.json", "docs/evidence/runs/20261208T000000Z-0a1b2c3d/evidence.json"] | value=["docs/evidence/runs/20261208T000000Z-0a1b2c3d/data.json", "docs/evidence/runs/20261208T000000Z-0a1b2c3d/evidence.json"] | PASS |
| manifest_cannot_add_required_flag | Manifest cannot mark extra files as required | reject schema.invalid | rejected schema.invalid | PASS |

## R13-01 (P0, 8 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| missing_json.strict | S1 record without json.strict (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_schema.lint | S1 record without schema.lint (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_schema.evidence | S1 record without schema.evidence (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_evidence.run_id | S1 record without evidence.run_id (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_evidence.base_commit | S1 record without evidence.base_commit (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_evidence.datetimes | S1 record without evidence.datetimes (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| missing_evidence.semantics | S1 record without evidence.semantics (digest and integrity recomputed) | reject vr.check_missing | rejected vr.check_missing | PASS |
| s2_missing_sets_local_equal | S2 record without sets.local_equal | reject vr.check_missing | rejected vr.check_missing | PASS |

## R13-02 (P0, 3 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| duplicate_appended | first check repeated at the end | reject vr.check_duplicate | rejected vr.check_duplicate | PASS |
| duplicate_replacing | second check renamed to the first check id (also leaves one missing) | reject vr.check_duplicate,vr.check_missing | rejected vr.check_duplicate,vr.check_missing | PASS |
| duplicate_with_conflicting_results | same id PASSED and FAILED | reject vr.check_duplicate | rejected vr.check_duplicate | PASS |

## R13-03 (P0, 5 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| unknown_bogus | extra check 'bogus.check' | reject vr.check_unknown | rejected vr.check_unknown | PASS |
| later_stage_id_in_s1 | S1 record containing github.ancestry | reject vr.check_unknown | rejected vr.check_unknown | PASS |
| renamed_check | a required id renamed | reject vr.check_unknown,vr.check_missing | rejected vr.check_missing,vr.check_unknown | PASS |
| s2_ids_in_s1_record | S2 check ids inside an S1 record | reject vr.check_unknown | rejected vr.check_unknown | PASS |
| empty_id | empty check id | reject schema.invalid | rejected schema.invalid | PASS |

## R13-04 (P0, 8 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| result_OK | result 'OK' | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_lowercase_passed | result 'passed' | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_true | result True | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_null | result None | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_one | result 1 | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_empty | result '' | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_padded | result 'PASSED ' | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |
| result_skipped | result 'SKIPPED' | reject vr.result_invalid | rejected schema.invalid,vr.result_invalid | PASS |

## R13-05 (P0, 6 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| digest_zeroed | checks_digest all zeros | reject vr.digest_mismatch | rejected vr.digest_mismatch | PASS |
| digest_of_other_data | checks_digest of different bytes | reject vr.digest_mismatch | rejected vr.digest_mismatch | PASS |
| detail_changed_after_digest | check detail edited, digest not recomputed | reject vr.digest_mismatch | rejected vr.digest_mismatch | PASS |
| order_changed_after_digest | checks reordered, digest not recomputed | reject vr.digest_mismatch | rejected vr.digest_mismatch | PASS |
| digest_uppercase | checks_digest uppercase | reject schema.invalid | rejected schema.invalid | PASS |
| digest_is_stable | compute_checks_digest is deterministic | value=true | value=true | PASS |

## R13-06 (P0, 6 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| claim_passed_missing_checks_digest_fixed | claims PASSED with a missing check, digest recomputed | reject vr.check_missing,vr.overall_mismatch | rejected vr.check_missing,vr.overall_mismatch | PASS |
| claim_passed_with_duplicate | claims PASSED with a duplicate id, digest recomputed | reject vr.check_duplicate,vr.overall_mismatch | rejected vr.check_duplicate,vr.overall_mismatch | PASS |
| claim_passed_with_unknown | claims PASSED with an unknown id, digest recomputed | reject vr.check_unknown,vr.overall_mismatch | rejected vr.check_unknown,vr.overall_mismatch | PASS |
| consistent_failed_is_valid | FAILED derived and claimed: a valid record | accept | accepted | PASS |
| consistent_not_verified_is_valid | NOT_VERIFIED derived and claimed: a valid record | accept | accepted | PASS |
| derivation_never_reads_claim | derive_overall output is unchanged by a claimed integrity value | value="PASSED" | value="PASSED" | PASS |

## R13-07 (P0, 9 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| ids_unique_S1 | required ids of S1 are unique | value=true | value=true | PASS |
| ids_unique_S2 | required ids of S2 are unique | value=true | value=true | PASS |
| ids_unique_S3 | required ids of S3 are unique | value=true | value=true | PASS |
| ids_unique_S4 | required ids of S4 are unique | value=true | value=true | PASS |
| ids_unique_S5 | required ids of S5 are unique | value=true | value=true | PASS |
| ids_unique_S6 | required ids of S6 are unique | value=true | value=true | PASS |
| ids_unique_S7 | required ids of S7 are unique | value=true | value=true | PASS |
| stage_sizes | required id counts per stage are cumulative | value=[7, 24, 26, 32, 34, 36, 39] | value=[7, 24, 26, 32, 34, 36, 39] | PASS |
| catalogue_each_stage_valid_S3 | S3 catalogue with all PASSED is a valid record | accept | accepted | PASS |

## X-01 (P1, 16 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| control_files_enabled | control_files_enabled non-empty (disabled in Phase 1) | reject schema.invalid | rejected schema.invalid | PASS |
| no_evidence_required | no required entry of kind evidence | reject contract.evidence_count | rejected contract.evidence_count | PASS |
| two_evidence_required | two required entries of kind evidence | reject contract.evidence_count | rejected contract.evidence_count | PASS |
| duplicate_required_path | required paths equal after casefold | reject contract.duplicate_path | rejected contract.duplicate_path | PASS |
| required_without_placeholder | required path without {run_id} | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| required_outside_root | required path outside publish_root | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| required_traversal | required path with .. | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| protected_overlaps_root | protected path covering publish_root | reject contract.protected_overlap | rejected contract.protected_overlap | PASS |
| protected_no_slash | protected path without trailing slash | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| manifest_outside_root | manifest_path outside publish_root | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| manifest_listed_as_required | manifest_path also listed as required | reject contract.path_invalid | rejected contract.path_invalid | PASS |
| publish_root_no_placeholder | publish_root without {run_id} | reject contract.path_invalid | rejected contract.evidence_count,contract.optional_outside_root,contract.path_invalid | PASS |
| required_exceeds_max_files | 2 required entries with max_files 1 | reject contract.limits_inconsistent | rejected contract.limits_inconsistent | PASS |
| evidence_kinds_empty | evidence_kinds empty | reject schema.invalid | rejected schema.invalid | PASS |
| evidence_kind_unknown | evidence_kinds with an unknown value | reject schema.invalid | rejected schema.invalid | PASS |
| schema_label_bad | required.schema label malformed | reject schema.invalid | rejected schema.invalid | PASS |

## X-02 (P1, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| trusted_head_null | TRUSTED anchor with head null | reject anchor.head_required | rejected anchor.head_required | PASS |
| trusted_no_verifier_sha | TRUSTED anchor without verifier commit | reject anchor.verifier_not_pinned | rejected anchor.verifier_not_pinned | PASS |
| trusted_verifier_not_base | TRUSTED anchor with verifier commit other than Base | reject anchor.verifier_not_pinned | rejected anchor.verifier_not_pinned | PASS |
| trusted_agent_issuer | TRUSTED anchor issued by agent_process | reject anchor.issuer_not_independent | rejected anchor.issuer_not_independent | PASS |
| trusted_human_ok | TRUSTED structure by human_out_of_band (structure only) | accept | accepted | PASS |
| anchor_other_run | anchor with another valid run_id | reject run_id.mismatch | rejected run_id.mismatch | PASS |
| anchor_other_base | anchor with another base sha | reject base_commit.mismatch | rejected base_commit.mismatch | PASS |
| anchor_type_unknown | anchor_type 'SIGNED' | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_issuer_unknown | issuer.kind 'robot' | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_head_bad | head sha uppercase | reject schema.invalid | rejected schema.invalid | PASS |
| anchor_validation_is_not_authenticity | a structurally valid TRUSTED anchor does not make the verifier output TRUSTED_ANCHORED | value="NOT_PROVEN" | value="NOT_PROVEN" | PASS |

## X-03 (P0, 10 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| authenticity_trusted_claimed | TRUSTED_ANCHORED cannot be accepted in C-2 | reject vr.authenticity_unverifiable | rejected vr.authenticity_unverifiable | PASS |
| other_run | target.run_id of another run | reject run_id.mismatch | rejected run_id.mismatch | PASS |
| other_base | target.base_commit_sha differs | reject base_commit.mismatch,vr.contract_not_base_pinned,vr.code_not_base_pinned | rejected base_commit.mismatch,vr.code_not_base_pinned,vr.contract_not_base_pinned | PASS |
| contract_commit_not_base | contract.commit_sha differs from Base | reject vr.contract_not_base_pinned | rejected vr.contract_not_base_pinned | PASS |
| code_commit_not_base | verifier.code_commit_sha differs from Base (code from the PR head) | reject vr.code_not_base_pinned | rejected vr.code_not_base_pinned | PASS |
| contract_hash_differs | contract.sha256 differs from the Base contract | reject vr.contract_mismatch | rejected vr.contract_mismatch | PASS |
| times_reversed | finished before started | reject vr.time_order | rejected vr.time_order | PASS |
| started_before_run | started before the run_id timestamp | reject datetime.before_run | rejected datetime.before_run | PASS |
| finished_in_future | finished beyond now+300s | reject datetime.future | rejected datetime.future | PASS |
| executor_github_actions_ok | executor github_actions is a valid value (no trust implied) | accept | accepted | PASS |

## OBS-01 (P2, 4 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-01a_const_accepts_bool_for_int | baseline Validator accepts true for const 1 | value=true | value=true | PASS |
| OBS-01b_enum_accepts_bool_for_int | baseline Validator accepts true for enum [0,1] | value=true | value=true | PASS |
| OBS-01c_enum_accepts_float_for_int | baseline Validator accepts 1.0 for enum [1] | value=true | value=true | PASS |
| OBS-01d_strict_rejects_all_three | StrictValidator rejects the same three inputs | value=[true, true, true] | value=[true, true, true] | PASS |

## OBS-02 (P2, 2 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-02a_dollar_accepts_trailing_newline | baseline: pattern ^abc$ accepts 'abc\n' | value=true | value=true | PASS |
| OBS-02b_backslash_Z_rejects | pattern ^abc\Z rejects 'abc\n' | value=true | value=true | PASS |

## OBS-03 (P2, 3 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-03a_trailing_newline_matches | adp_common.RUN_ID_RE matches a run_id with trailing newline | value=true | value=true | PASS |
| OBS-03b_fullwidth_digits_match | adp_common.RUN_ID_RE matches full-width digits | value=true | value=true | PASS |
| OBS-03c_strict_parse_rejects_both | strict.parse_run_id rejects both | value=[false, false] | value=[false, false] | PASS |

## OBS-04 (P2, 2 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-04a_unsupported_recorded_not_failing | baseline: oneOf is recorded in .unsupported and validation returns no error | value=[[], ["oneOf"]] | value=[[], ["oneOf"]] | PASS |
| OBS-04b_unevaluated_branch_not_recorded | baseline: keyword inside a branch that is not evaluated is not recorded at all | value=[[], []] | value=[[], []] | PASS |

## OBS-05 (P2, 1 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-05a_schema_valued_additional_not_enforced | baseline: additionalProperties {type: string} does not reject {a: 1} | value=true | value=true | PASS |

## OBS-06 (P2, 3 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| OBS-06a_strptime_accepts_short_fields | datetime.strptime accepts '2026-1-1T0:0:0Z' for the full format | value=true | value=true | PASS |
| OBS-06b_strict_rejects_it | strict.parse_utc rejects it | value=false | value=false | PASS |
| OBS-06c_strptime_rejects_second_60 | datetime.strptime rejects second 60 (so the strict path is not stricter here) | value=false | value=false | PASS |
