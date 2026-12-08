# POC-07C-2-R1 test case list (generated from c2-results.json and c2-results-r1.json)

Generated mechanically. The original 510 cases are listed in `test-case-list.md` (unchanged apart from a trailing blank line).

## A. Existing cases whose definition changed in R1 (13)

Reason for every row except the last one: R18 changed `publication_decision` to refuse every input with `PUBLICATION_NOT_IMPLEMENTED` (a spec change, not a way to make a failing test pass). The last row keeps its intent by moving the check to `evaluate_result`.

| Test ID | Case | Expected before | Expected after | Verdict after |
|---|---|---|---|---|
| C2-01 | publish_passed | value=[true, "publish.allowed"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | passed_publishable | value=[true, "publish.allowed"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | failed_not_publishable | value=[false, "publish.integrity_failed"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | not_verified_not_publishable | value=[false, "publish.integrity_not_verified"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | claims_passed_has_failed | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | claims_passed_has_not_verified | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | claims_not_verified_all_pass | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | claims_trusted | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-05 | garbage | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-13 | forged_v_not_publishable | value=[false, "publish.invalid_result"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-24 | nv_not_publishable | value=[false, "publish.integrity_not_verified"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-24 | failed_distinct_from_nv | value=[false, "publish.integrity_failed"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| C2-24 | nv_and_failed_codes_differ | value=true | value=true | PASS |

Cases present in the original suite and absent now: 0. Cases with an unchanged definition: 497.

## B. New R1 cases (180 cases, 9 Test IDs)

### R18-01 (P0, 19 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| catalogue_S1 | catalogue record for S1, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S2 | catalogue record for S2, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S3 | catalogue record for S3, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S4 | catalogue record for S4, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S5 | catalogue record for S5, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S6 | catalogue record for S6, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| catalogue_S7 | catalogue record for S7, no check executed | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| foreign_manifest_S2 | S2 record whose manifest hash/size are not those of the real Manifest | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| foreign_manifest_S7 | S7 record whose manifest hash/size are not those of the real Manifest | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| self_declared_github_actions | S7 record declaring executor github_actions | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| real_s1_report | record built from a real S1 execution | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| real_s2_report | record built from a real S2 execution | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| all_failed | S1 record with every check FAILED | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| all_not_verified | S1 record with every check NOT_VERIFIED | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| garbage | non-JSON bytes | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
| matrix_never_allowed | 3 results x 7 stages: allowed is False for all 21 records | value=[false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false] | value=[false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false, false] | PASS |
| non_bytes_inputs_refused | None, int, str, list, bytearray all give (False, PNI) without raising | value=[[false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"]] | value=[[false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"], [false, "PUBLICATION_NOT_IMPLEMENTED"]] | PASS |
| text_prefix | the explanation text starts with PUBLICATION_NOT_IMPLEMENTED: | value=true | value=true | PASS |
| return_shape_is_3_tuple | return contract (allowed, code, text) is kept | value=["bool", "str", "str"] | value=["bool", "str", "str"] | PASS |

### R18-02 (P0, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| catalogue_S3 | S3 catalogue: structure valid, check bodies NOT implemented, execution not proven | value=[true, false, false, "PASSED"] | value=[true, false, false, "PASSED"] | PASS |
| catalogue_S7 | S7 catalogue: same | value=[true, false, false, "PASSED"] | value=[true, false, false, "PASSED"] | PASS |
| real_S1 | S1 from a real run: bodies exist, but the record alone still proves nothing | value=[true, true, false, "PASSED"] | value=[true, true, false, "PASSED"] | PASS |
| failed_vs_not_verified | derived integrity distinguishes FAILED from NOT_VERIFIED | value=["FAILED", "NOT_VERIFIED"] | value=["FAILED", "NOT_VERIFIED"] | PASS |
| garbage_not_structurally_valid | non-JSON: structure invalid, nothing derived | value=[false, null, false, null] | value=[false, null, false, null] | PASS |
| forged_record_codes | forged record lacking required checks: structure invalid with vr.check_missing | value=[false, true] | value=[false, true] | PASS |
| evaluate_never_raises | evaluate_result returns structure_valid False for None/int/list/bytearray | value=[false, false, false, false] | value=[false, false, false, false] | PASS |
| implemented_stage_table | only S1 and S2 have check bodies | value=["S1", "S2"] | value=["S1", "S2"] | PASS |
| table_covers_all_stages | STAGE_CHECKS_IMPLEMENTED has exactly the seven stages | value=["S1", "S2", "S3", "S4", "S5", "S6", "S7"] | value=["S1", "S2", "S3", "S4", "S5", "S6", "S7"] | PASS |
| checks_executed_only_for_s1_s2 | no check function exists for S3..S7 in the module | value=["check_s1", "check_s2"] | value=["check_s1", "check_s2"] | PASS |
| decision_ignores_evaluation | decision is identical for a PASSED and a FAILED record except in the diagnostic text | value=[true] | value=[true] | PASS |

### R19-01 (P0, 17 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| reject_allOf_element | unsupported keyword at position allOf_element | reject schema.lint | rejected schema.lint | PASS |
| reject_anyOf_element | unsupported keyword at position anyOf_element | reject schema.lint | rejected schema.lint | PASS |
| reject_items_dict | unsupported keyword at position items_dict | reject schema.lint | rejected schema.lint | PASS |
| reject_if_branch | unsupported keyword at position if_branch | reject schema.lint | rejected schema.lint | PASS |
| reject_else_branch | unsupported keyword at position else_branch | reject schema.lint | rejected schema.lint | PASS |
| reject_then_branch | unsupported keyword at position then_branch | reject schema.lint | rejected schema.lint | PASS |
| reject_nested_items_allOf_if_else | unsupported keyword at position nested_items_allOf_if_else | reject schema.lint | rejected schema.lint | PASS |
| reject_via_ref_definition | unsupported keyword at position via_ref_definition | reject schema.lint | rejected schema.lint | PASS |
| reject_inside_additionalProperties_dict | unsupported keyword at position inside_additionalProperties_dict | reject schema.lint | rejected schema.lint | PASS |
| reject_deep_property_chain | unsupported keyword at position deep_property_chain | reject schema.lint | rejected schema.lint | PASS |
| reject_allOf_inside_anyOf | unsupported keyword at position allOf_inside_anyOf | reject schema.lint | rejected schema.lint | PASS |
| accept_allOf_supported | supported keywords at position allOf_supported | accept | accepted | PASS |
| accept_anyOf_supported | supported keywords at position anyOf_supported | accept | accepted | PASS |
| accept_items_supported | supported keywords at position items_supported | accept | accepted | PASS |
| accept_if_then_else_supported | supported keywords at position if_then_else_supported | accept | accepted | PASS |
| fail_closed_when_branch_not_taken | else holds an unsupported keyword, instance takes the then path; still refused | reject schema.lint | rejected schema.lint | PASS |
| fail_closed_array_element | unsupported keyword in items; instance is an empty array; still refused | reject schema.lint | rejected schema.lint | PASS |

### R19-02 (P0, 59 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| lint_minLength_string | invalid schema value: minLength_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_maxLength_negative | invalid schema value: maxLength_negative (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_minItems_float | invalid schema value: minItems_float (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_maxItems_bool | invalid schema value: maxItems_bool (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_minimum_string | invalid schema value: minimum_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_maximum_null | invalid schema value: maximum_null (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_minimum_nan | invalid schema value: minimum_nan (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_maximum_bool | invalid schema value: maximum_bool (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_type_integer_literal | invalid schema value: type_integer_literal (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_type_nested_list | invalid schema value: type_nested_list (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_type_dict | invalid schema value: type_dict (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_type_empty_list | invalid schema value: type_empty_list (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_enum_string | invalid schema value: enum_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_required_string | invalid schema value: required_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_required_non_string | invalid schema value: required_non_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_properties_list | invalid schema value: properties_list (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_properties_int | invalid schema value: properties_int (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_definitions_list | invalid schema value: definitions_list (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_allOf_dict | invalid schema value: allOf_dict (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_allOf_empty | invalid schema value: allOf_empty (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_ref_integer | invalid schema value: ref_integer (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_additionalProperties_null | invalid schema value: additionalProperties_null (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_if_string | invalid schema value: if_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_pattern_integer | invalid schema value: pattern_integer (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_root_none | invalid schema value: root_none (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_root_list | invalid schema value: root_list (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_root_string | invalid schema value: root_string (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| lint_property_schema_true | invalid schema value: property_schema_true (lint reports, does not raise) | reject schema.lint | rejected schema.lint | PASS |
| validate_minLength_string | validate_with_schema returns a failure for minLength_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_maxLength_negative | validate_with_schema returns a failure for maxLength_negative instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_minItems_float | validate_with_schema returns a failure for minItems_float instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_maxItems_bool | validate_with_schema returns a failure for maxItems_bool instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_minimum_string | validate_with_schema returns a failure for minimum_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_maximum_null | validate_with_schema returns a failure for maximum_null instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_minimum_nan | validate_with_schema returns a failure for minimum_nan instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_maximum_bool | validate_with_schema returns a failure for maximum_bool instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_type_integer_literal | validate_with_schema returns a failure for type_integer_literal instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_type_nested_list | validate_with_schema returns a failure for type_nested_list instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_type_dict | validate_with_schema returns a failure for type_dict instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_type_empty_list | validate_with_schema returns a failure for type_empty_list instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_enum_string | validate_with_schema returns a failure for enum_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_required_string | validate_with_schema returns a failure for required_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_required_non_string | validate_with_schema returns a failure for required_non_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_properties_list | validate_with_schema returns a failure for properties_list instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_properties_int | validate_with_schema returns a failure for properties_int instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_definitions_list | validate_with_schema returns a failure for definitions_list instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_allOf_dict | validate_with_schema returns a failure for allOf_dict instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_allOf_empty | validate_with_schema returns a failure for allOf_empty instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_ref_integer | validate_with_schema returns a failure for ref_integer instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_additionalProperties_null | validate_with_schema returns a failure for additionalProperties_null instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_if_string | validate_with_schema returns a failure for if_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_pattern_integer | validate_with_schema returns a failure for pattern_integer instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_root_none | validate_with_schema returns a failure for root_none instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_root_list | validate_with_schema returns a failure for root_list instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_root_string | validate_with_schema returns a failure for root_string instead of raising | reject schema.lint | rejected schema.lint | PASS |
| validate_property_schema_true | validate_with_schema returns a failure for property_schema_true instead of raising | reject schema.lint | rejected schema.lint | PASS |
| cyclic_ref_exception_is_failure | cyclic $ref passes lint but recurses at validation: RecursionError becomes a failure | reject schema.lint | rejected schema.lint | PASS |
| cyclic_ref_passes_static_lint | the cyclic schema itself is statically resolvable (so the runtime guard is what stops it) | accept | accepted | PASS |
| valid_types_accepted | correct keyword value types still validate | accept | accepted | PASS |

### R20-01 (P0, 15 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| size_at_limit | 1048576 bytes | accept | accepted | PASS |
| size_over_limit | 1048577 bytes | reject json.too_large | rejected json.too_large | PASS |
| depth_32_ok | 32 nested arrays | accept | accepted | PASS |
| depth_33_rejected | 33 nested arrays | reject json.too_deep | rejected json.too_deep | PASS |
| int_4300_digits_ok | 4300-digit integer | accept | accepted | PASS |
| int_4301_digits_rejected | 4301-digit integer | reject json.number_invalid | rejected json.number_invalid | PASS |
| neg_int_4300_ok | -(4300 digits) | accept | accepted | PASS |
| neg_int_4301_rejected | -(4301 digits) | reject json.number_invalid | rejected json.number_invalid | PASS |
| float_4300_chars_ok | float literal of 4300 characters | accept | accepted | PASS |
| float_4301_chars_rejected | float literal of 4301 characters | reject json.number_invalid | rejected json.number_invalid | PASS |
| limit_independent_of_interpreter_4301 | with the interpreter's own limit disabled, 4301 digits are still refused | value={"accepted": false, "codes": ["json.number_invalid"]} | value={"accepted": false, "codes": ["json.number_invalid"]} | PASS |
| limit_independent_of_interpreter_4300 | with the interpreter's own limit disabled, 4300 digits are accepted | value={"accepted": true, "codes": []} | value={"accepted": true, "codes": []} | PASS |
| interpreter_limit_restored | the interpreter limit was restored after the check | value=true | value=true | PASS |
| evidence_at_size_limit | Evidence padded with whitespace to exactly 1048576 bytes | accept | accepted | PASS |
| evidence_over_size_limit | Evidence of 1048577 bytes | reject json.too_large | rejected json.too_large | PASS |

### R20-02 (P0, 11 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| at_limit_20_files_of_1MiB | 20 files x 1048576 bytes = 20971520 bytes in total (all three limits exactly at the ceiling) | accept | accepted | PASS |
| manifest_21_entries | 21 Manifest entries | reject schema.invalid | rejected schema.invalid | PASS |
| manifest_exactly_1MiB | Manifest padded to exactly 1048576 bytes | accept | accepted | PASS |
| manifest_1MiB_plus_1 | Manifest of 1048577 bytes | reject json.too_large | rejected json.too_large | PASS |
| tightened_total_at_limit | total_bytes tightened to the exact sum: accepted | accept | accepted | PASS |
| tightened_total_over | total_bytes one below the sum | reject manifest.total_too_large,files.local_total_too_large | rejected files.local_total_too_large,manifest.total_too_large | PASS |
| tightened_file_at_limit | file_bytes tightened to the largest file: accepted | accept | accepted | PASS |
| tightened_file_over | file_bytes one below the largest file | reject manifest.file_too_large,files.local_file_too_large | rejected files.local_file_too_large,manifest.file_too_large | PASS |
| tightened_files_at_limit | files tightened to 2 with 2 files: accepted | accept | accepted | PASS |
| tightened_files_over | files tightened to 1 with 2 files | reject manifest.too_many_files,files.local_too_many | rejected files.local_too_many,manifest.too_many_files | PASS |
| total_limit_equals_files_times_file_limit | the real ceilings coincide: 20 x 1048576 == 20971520 (so the total is only reachable through tightened limits) | value=true | value=true | PASS |

### R20-03 (P0, 8 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| local_21_payload_files | 21 local payload files (2 registered + 19 extra) | reject files.local_too_many | rejected files.local_too_many | PASS |
| local_20_payload_files_unregistered | 20 local payload files: the count is within the limit, the extra files are unregistered | reject sets.unregistered_local_file | rejected sets.unregistered_local_file | PASS |
| local_file_over_file_limit | a local file of 1048577 bytes (limit 1048576) | reject files.local_file_too_large | rejected files.local_file_too_large | PASS |
| local_files_two_at_file_limit | two local files of exactly 1048576 bytes | accept | accepted | PASS |
| local_value_not_bytes | a local file given as str | reject files.local_not_bytes | rejected files.local_not_bytes | PASS |
| local_view_is_a_list | the local view is a list, not a dict | reject files.local_not_mapping | rejected files.local_not_mapping | PASS |
| local_manifest_over_limit | local MANIFEST.json of 1048577 bytes | reject files.local_manifest_too_large | rejected files.local_manifest_too_large,manifest.not_present | PASS |
| limit_check_does_not_hash_oversized_view | an oversized view is refused before hashing: no hash code is reported | value=[] | value=[] | PASS |

### R20-04 (P0, 31 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| reject_repeat_65 | path_regex outside the restricted grammar: repeat_65 | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_unbounded_comma | path_regex outside the restricted grammar: unbounded_comma | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_plus | path_regex outside the restricted grammar: plus | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_star | path_regex outside the restricted grammar: star | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_question | path_regex outside the restricted grammar: question | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_nested_group | path_regex outside the restricted grammar: nested_group | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_classic_redos | path_regex outside the restricted grammar: classic_redos | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_backreference | path_regex outside the restricted grammar: backreference | reject contract.regex_unsafe | rejected contract.optional_regex_invalid,contract.regex_unsafe | PASS |
| reject_lookahead | path_regex outside the restricted grammar: lookahead | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_negated_class | path_regex outside the restricted grammar: negated_class | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_unknown_class | path_regex outside the restricted grammar: unknown_class | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_class_without_quantifier | path_regex outside the restricted grammar: class_without_quantifier | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_lo_greater_than_hi | path_regex outside the restricted grammar: lo_greater_than_hi | reject contract.regex_unsafe | rejected contract.optional_regex_invalid,contract.regex_unsafe | PASS |
| reject_zero_lower_bound | path_regex outside the restricted grammar: zero_lower_bound | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_leading_zero | path_regex outside the restricted grammar: leading_zero | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_five_quantified | path_regex outside the restricted grammar: five_quantified | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_dot_wildcard | path_regex outside the restricted grammar: dot_wildcard | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_word_class | path_regex outside the restricted grammar: word_class | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_uppercase_class | path_regex outside the restricted grammar: uppercase_class | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_space_literal | path_regex outside the restricted grammar: space_literal | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_alternation | path_regex outside the restricted grammar: alternation | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| reject_braces_literal | path_regex outside the restricted grammar: braces_literal | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| accept_digits_1_5 | path_regex inside the restricted grammar: digits_1_5 | accept | accepted | PASS |
| accept_repeat_64 | path_regex inside the restricted grammar: repeat_64 | accept | accepted | PASS |
| accept_four_quantified | path_regex inside the restricted grammar: four_quantified | accept | accepted | PASS |
| accept_literal_only | path_regex inside the restricted grammar: literal_only | accept | accepted | PASS |
| accept_mixed_class | path_regex inside the restricted grammar: mixed_class | accept | accepted | PASS |
| regex_301_chars | path_regex longer than 300 characters | reject schema.invalid | rejected schema.invalid | PASS |
| match_optional_refuses_unsafe | match_optional re-checks the grammar and refuses an unvalidated unsafe contract | reject contract.regex_unsafe | rejected contract.regex_unsafe | PASS |
| shipped_contract_regex_in_grammar | the shipped contract's own path_regex is inside the grammar | value=[true] | value=[true] | PASS |
| redos_input_is_not_evaluated | a classic ReDoS-shaped contract is refused at validation, before any matching | value=false | value=false | PASS |

### R20-05 (P0, 9 cases)

| Case | Description | Expected | Actual | Verdict |
|---|---|---|---|---|
| limits_table | the PoC provisional limits equal the adopted values | value={"file_bytes": 1048576, "files": 20, "int_digits": 4300, "json_bytes": 1048576, "json_depth": 32, "total_bytes": 20971520} | value={"file_bytes": 1048576, "files": 20, "int_digits": 4300, "json_bytes": 1048576, "json_depth": 32, "total_bytes": 20971520} | PASS |
| override_zero | override 0 refused | value=true | value=true | PASS |
| override_above_ceiling_files | override files=21 refused | value=true | value=true | PASS |
| override_above_ceiling_total | override total_bytes=20971521 refused | value=true | value=true | PASS |
| override_unknown_key | unknown override key refused | value=true | value=true | PASS |
| override_bool | override files=True refused | value=true | value=true | PASS |
| override_float | override files=1.5 refused | value=true | value=true | PASS |
| override_valid | tightening within the ceiling is accepted | value=false | value=false | PASS |
| strict_constants_match | strict.py constants equal the adopted values | value=[1048576, 32, 4300] | value=[1048576, 32, 4300] | PASS |
