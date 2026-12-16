# WP3: Phase 1.1 rules at candidate generation, approval contract, gate bypass tests

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing here approves a record. The 34 approved records, their IDs, URLs and hashes are unchanged (`git diff e2aea21 -- data/` is empty, pinned by `test_approved_records_are_unchanged_against_the_base_commit`).

Labels: **VERIFIED** (run or read in this work), **INFERENCE** (from code reading), **NOT_EXECUTED**, **HUMAN DECISION**.

## 1. Call path of `phase11_findings`

Before this change (VERIFIED by `grep`):

| Caller | Stage | Effect |
| --- | --- | --- |
| `src/adp/publish_check.py` `_check_phase11` (line 362), called from `_check_item` (line 287) and the Metadata-only branch (line 354) | publish time (`publish-check`, deploy workflow) | BLOCK findings are publication errors (`PHASE11_<code>`) |
| tests and report scripts | report only | none |
| `src/adp/gate.py` `run_gate` | candidate generation | **not called**. A candidate that fails a Phase 1.1 BLOCK rule got REVIEW and reached the Draft PR step |

The Quality Gate was called from three candidate paths: `adp.pipeline.run_package`, `adp.agentic.ingest` (used by `analyze-ingest` and `dual-ingest`) and `adp.delivery_run.run_delivery` (`adp.cli deliver`, the Draft PR step). `adp.delivery.deliver` refuses a gate result whose verdict is not PASS or REVIEW (`REFUSED_GATE`, `src/adp/delivery.py` line 209).

After this change (VERIFIED, `test_call_path_candidate_paths_use_the_candidate_gate_and_reproductions_use_the_quality_gate`):

| Caller | Line | Gate |
| --- | --- | --- |
| `adp.pipeline.run_package` | `src/adp/pipeline.py` 146 | `CG.run_candidate_gate` |
| `adp.agentic.ingest` | `src/adp/agentic.py` 1251 | `CG.run_candidate_gate` |
| `adp.delivery_run.run_delivery` | `src/adp/delivery_run.py` 157 | `CG.run_candidate_gate` with the approved base of every correction candidate read from main |
| `scripts/backfill_gate_rerun.py`, `scripts/integrated_wp7_verify.py` | unchanged | `G.run_gate`: they reproduce historical gate runs and must keep the gate of that time |
| `adp.publish_check._check_phase11` | unchanged | publish time, as before |

`adp.cli analyze-ingest` and `dual-ingest` exit 1 when the verdict is BLOCK (`src/adp/cli.py` lines 710 and 715), so a Scheduled Task run stops at step 12 with FAILED_VALIDATION and never reaches step 14.

## 2. Design: `src/adp/candidate_gate.py`

- `run_candidate_gate` runs `adp.gate.run_gate` unchanged and adds checks over the same stored records (`apply_phase11`). The verdict is recomputed and can only get stricter.
- Check ids: `phase11.<code>` for `MISSING_LANGUAGE_FIELD`, `UNINTENDED_LANGUAGE_FALLBACK`, `INVALID_CLASSIFICATION`, `SUMMARY_REFERENCE_MISMATCH`, `SOURCE_SCOPE_VIOLATION`, `UNAPPROVED_SOURCE_USE` (BLOCK) and `AWS_IMPACT_CLASS_MISMATCH` (REVIEW), severities taken from `Q.PHASE11_RULES`. `phase11.evidence_mutated` (BLOCK) runs at the Draft PR step for every correction candidate (`supersedes_content_sha256`); a base that cannot be read, is not JSON or has another hash BLOCKs (fail closed).
- `SOURCE_SCOPE_VIOLATION`: `publish_check` never passed an allowlist, so the rule could not fire there. The Candidate Gate checks evidence paths with `adp.pinning.safe_path` and against the registry use scope of the source (`final_eligibility.use_scope_paths`). Package path prefixes stay enforced at fetch time (`adp.pinning.allowed_path`).
- `candidate.prompt_version` (BLOCK): see section 5.
- `apply_phase11` calls `GC.require_phase11_rules_unweakened` first: a removed, added or downgraded rule raises `PHASE11_RULES_CHANGED`.
- No legacy exemption exists in the Candidate Gate (`candidate_gate.legacy_exemption: false` in every result). The Quality Gate `content_review` switch does not reach these checks.
- `gate.py` is byte identical to `origin/main` (blob `24cdebeb`), so `GC.quality_gate_ruleset_sha256`, the generator contract registry, the persisted run states and the Phase 2 pin `GATE_BLOB_SHA` (`test_adp_wp4_scope.py`) are unaffected (VERIFIED for the blob; Phase 2 suite NOT_EXECUTED here).

Why a wrapper and not an edit of `gate.py`: adding check ids to `DEFAULT_SEVERITY` changes the Quality Gate rule set hash and the result of every historical gate reproduction. Doing that made 20 tests fail, among them the committed reproductions (`test_adp_backfill_gate_rerun.py`, `test_adp_integrated_review_package.py`), which would need rewritten evidence. The wrapper reaches the same candidate paths without touching registered evidence.

## 3. E2E tests (`tests/adp/test_adp_final_closure_candidate_gate.py`, VERIFIED, 57 passed)

| Scenario | Test | Result |
| --- | --- | --- |
| PASS candidate | `test_E2E_pass_candidate` | PASS, every `phase11.*` and `candidate.prompt_version` check present and PASSED |
| REVIEW candidate | `test_E2E_review_candidate_reaches_the_draft_pr_dry_run` | REVIEW, `deliver` dry run DRY_RUN_OK |
| BLOCK candidate (ingest) | `test_E2E_block_candidate_is_blocked_at_ingest_and_never_exported` | BLOCK, 0 exported, no dry run; the Quality Gate alone says REVIEW |
| BLOCK candidate (collect and build pipeline) | `test_E2E_block_candidate_in_the_collect_and_build_pipeline` | BLOCK, delivery NOT_RUN |
| Draft PR for a BLOCK candidate | `test_E2E_block_candidate_draft_pr_submission_is_refused[False/True]` | REFUSED_GATE in dry run and with `execute=True`; no branch, no log entry, no main write |
| Unapproved candidate published | `test_E2E_unapproved_candidate_output_is_refused_by_the_publication_gate`, `test_E2E_candidate_added_to_the_published_tree_without_approval_is_refused` | `check_published` refuses |
| Old approval misuse | `test_an_approved_legacy_revision_resubmitted_as_a_candidate_gets_no_exemption`, `test_new_revision_reusing_an_old_approval_digest_is_not_legacy`, `test_edited_approved_record_with_recomputed_markers_is_refused_at_publish`, `test_a_future_approval_is_judged_by_contract_2`, `test_tampered_registry_or_manifest_yields_no_legacy_revision[4]` | contract 2 applies, refused |
| Old prompt version bypass | `test_old_prompt_version_candidate_is_blocked`, `test_old_prompt_version_bundle_does_not_reach_a_draft_pr` | BLOCK `candidate.prompt_version`, REFUSED_GATE |
| Correction candidate | `test_correction_candidate_is_compared_with_its_base_on_main_and_fails_closed` | changed evidence or unreadable base: BLOCK |

Finding (VERIFIED): before this change a v2 bundle was accepted by the validator (looser legacy path) and the Quality Gate skipped its strict checks for the resulting record (`is_strict_record` is false), so an otherwise valid candidate that named `agentic-analysis-prompt/v2` got REVIEW and a DRY_RUN_OK Draft PR. It now BLOCKs.

## 4. Approval contract: from a fixed list to the approval registry

Before: `publication_contract_for` returned LEGACY for any `(update_id, content_sha256, approved_review_digest)` in `src/adp/legacy_approved_revisions.json`.

After (`src/adp/generator_contracts.py`, `APPROVAL_PUBLICATION_CONTRACTS`, `approval_contract_for`, `registry_legacy_items`, `publication_contract_for`):

1. A revision is LEGACY only when it is in the closed list **and** `(update_id, review_digest)` is an item of the manifest of a registered approval in `docs/approvals/registry.json` whose manifest is mapped to contract 1.
2. The mapping is keyed by the manifest SHA-256 (`196c3197...`), with the manifest path, approval target `cbbaa0a` and total 34. The registry entry, the manifest file hash, the manifest target and the item count must all match. Any mismatch gives no legacy revision (fails toward contract 2).
3. An approval that is not mapped is judged by contract 2. A future approval needs no code change and gets no exemption. A future contract generation adds a mapping with its own contract value.
4. The digest is recomputed from the record (unchanged rule), so a copied marker digest does not help.
5. The closed list file is unchanged (byte identical). The 34 pins equal the 34 manifest items (`test_legacy_exemption_is_bound_to_both_the_closed_list_and_the_approval_registry`).
6. The generator contract side is unchanged: the 27 analyzed records belong to integration generation 1 (LEGACY) and are verified under it only when a caller asks for generation-time verification.

Proof that old-approval exceptions do not apply to new candidates (VERIFIED by tests): the Candidate Gate has no exemption at all; at publish time a new revision has a new content hash or digest and is not in either set; the exact approved revision resubmitted as a candidate BLOCKs.

## 5. Gate bypass mutation tests

Each mutant is applied with `monkeypatch` and the test asserts that the detector used by the E2E tests stops detecting the violation, so the E2E tests fail on that mutant (VERIFIED):

| Mutant | Test |
| --- | --- |
| each rule function returns no finding (5 functions) | `test_mutant_disabled_rule_function_is_detected` |
| scope check disabled | `test_mutant_disabled_scope_check_is_detected` |
| each BLOCK rule downgraded to REVIEW or removed (7 rules) | `test_mutant_downgraded_or_removed_rule_fails_closed` (raises `PHASE11_RULES_CHANGED`) |
| verdict ignores BLOCK | `test_mutant_verdict_that_ignores_block_is_detected` |
| candidate path calls the bare Quality Gate | `test_mutant_pipeline_using_the_bare_quality_gate_is_detected` |
| legacy exemption for everything at publish time | `test_mutant_legacy_exemption_everywhere_is_detected` |
| registry accepts any digest | `test_mutant_registry_items_accepting_any_digest_is_detected` |
| prompt version check removed | `test_mutant_prompt_check_removed_is_detected` |

No existing Quality Gate rule, severity, lock or threshold was changed. `LOCKED_BLOCK`, `DEFAULT_SEVERITY` and `CONTENT_RULES` are untouched.

## 6. Reader-visible differences from shared renderer and template changes (separate approval targets)

Measured (VERIFIED): both sites were built with the official settings (`ADP_REQUIRE_PUBLISHED=1`, `ADP_SITE_DATA=../data/site-data`, same `data/`) from `origin/main` `e2aea21` and from this branch. Evidence: `docs/evidence/phase-1.1/content-quality-hardening-r2/render-diff-main-vs-branch.json` (script `scripts/phase1_1_render_diff.py`, appended to the ledger). Result: 83 pages in both builds, **83 of 83 differ in reader text, including all 68 article pages** (34 records in 2 languages). The approved records did not change, so every difference comes from code.

The Phase 1 approval covered the record content as reviewed at `cbbaa0a`. It does not cover these code changes. Each group below is its own approval target and needs a human decision before release (HUMAN DECISION). None is approved here.

| Target | Change (files) | Reader effect | Risk row |
| --- | --- | --- | --- |
| RA-1 | Japanese fallback marking and language residue display (`site/src/lib/localize.ts`, `i18n.ts`) | English text in a Japanese page is marked | R6 |
| RA-2 | Approval and review wording (`site/src/lib/i18n.ts`, `i18n-ui.ts`, `DetailPage.astro`) | the human review line on every article reads differently | R6 |
| RA-3 | Key points, lead sentences, term cards ranked by action (`site/src/lib/extract.ts`, `analysis.ts`) | different key points on every analyzed article | R41 |
| RA-4 | Glossary and term boxes (`site/src/lib/glossary.ts`, `ClaimItem.astro`) | new term explanations | R6 |
| RA-5 | AWS impact labels, the context-only note (`awsContextNote`), "no impact" wording removed (`i18n.ts`, `DetailPage.astro`) | AWS section text changes; v2.1.5 example in the evidence | R49 |
| RA-6 | Metadata-only page wording and evidence (`site/src/lib/metadata-evidence.ts`, `PackageDetailPage.astro`) | the 7 Metadata-only pages read differently | R6 |
| RA-7 | Navigation, list, package and static pages (`UpdatesPage.astro`, `OverviewPage.astro`, `Base.astro`, about, privacy, corrections, 404) | all 15 non-article pages differ | R6 |
| RA-8 | Link stripping, code span handling, source type labels (`site/src/lib/extract.ts`, `display.ts`) | link text and model IDs render differently (HIGH fix for v2.1.5) | final-report |

The per-page sentence differences are in the evidence file (`segments_only_main`, `segments_only_branch`, up to 3 examples each). Which sentence belongs to which group is not attributed automatically (INFERENCE from the file list above).

Template change in this work: `src/adp/analysis.py` now writes `basis_i18n` for its one template INFERENCE claim. Template records are DETERMINISTIC_TEMPLATE, never delivered (run-prompt rule) and not part of the 34; no reader page changes from it.

## 7. Remaining REVIEW: `aidlc-tag-v2.1.5` (technical basis only, not a decision)

| Item | Fact | Source |
| --- | --- | --- |
| Finding | `AWS_IMPACT_CLASS_MISMATCH` (REVIEW, not BLOCK) on claim `aws-developer-impact-1` | `phase11_findings` on `docs/evidence/phase-1.1/content-quality-hardening/candidates/aidlc-tag-v2.1.5/record.candidate.json` (VERIFIED) |
| Claim | FACT, `classification: DIRECT_IMPACT`, no `aws_impact_class`. Text: the changed `ANTHROPIC_DEFAULT_*_MODEL` values are Bedrock model ID pins; a change to the Claude Code settings AI-DLC ships, not to Bedrock; the 1M context window requires Bedrock model access for those models | same file |
| Evidence | `e4`: `CHANGELOG.md` line 7, quote "The 1M-context window requires Bedrock model access for those models." `r1`: same line | same file |
| Why the heuristic fires | `adp.aws_impact.check_claim` sees the AWS term Bedrock used as a model provider and no keyword for an effect on the user's AWS resources, so it proposes `PRODUCT_AWS_DEPENDENCY` | `src/adp/aws_impact.py` |
| Argument for DIRECT | the quote states a requirement on the reader's own AWS account (model access) for the 1M window | `aws-impact-decisions.json`, rationale (implementer, confidence MEDIUM) |
| Argument for PRODUCT_AWS_DEPENDENCY | the change is to AI-DLC's shipped settings; Bedrock is the model provider; no AWS resource of the user changes | heuristic output |
| History | a PRODUCT_AWS_DEPENDENCY proposal was withdrawn in review round 1; the candidate keeps the approved legacy value | `finding-adjudication.md`, `remaining-risks.md` R4 |
| Effect of either choice | REVIEW only: does not block the candidate; changes the AWS badge count on the page (direct claims 1 or 0) | `finding-adjudication.md` line 113 |

Decision needed (HUMAN DECISION): `DIRECT_USER_AWS_IMPACT` for Bedrock users, or `PRODUCT_AWS_DEPENDENCY`. Clearing the REVIEW by editing the heuristic or the wording is not done, because it would hide an open decision.

## 8. Compatibility and test changes

- 14 existing tests failed once the Candidate Gate was wired in, because their synthetic agent outputs have a `basis` without `basis_i18n`, which contract 2 BLOCKs (intended). Their fixtures now use a new helper `_out_c2` (`tests/adp/test_adp_agentic.py`: `_out` plus `basis_i18n`); no assertion was changed or removed. Call sites switched: `test_adp_agentic.py` (`test_ingest_gate_and_tamper_detection`, `test_tag_only_classification_reaches_record_and_site_data`, `test_formal_release_bundle_and_record_carry_no_tag_only_classification`), `test_adp_dual.py` (`_agent`, `test_single_agent_flow_is_unchanged_and_deliverable`), `test_adp_final_refinement.py` (`_with_quick`), `test_adp_delivery_run.py` (`test_ingest_with_repo_reads_remote_state_not_local_data`), `test_adp_content_quality.py` (`test_gate_reports_flags_as_review_not_block`, plus a `basis_i18n` on its own INFERENCE item). `test_adp_run_state.py` follows through the dual helper. The old non-conformant `_out` output is now a BLOCK test case (`_no_basis_i18n(_out(b))`).
- `_out` itself is unchanged, because Phase 2 (PR #18) builds its pinned golden record from it. VERIFIED on this tree: the Phase 2 golden bundle hash `d743bd72...` and record hash `6ae73f6b...` still hold (`test_phase2_golden_bundle_and_record_hashes_still_hold`).
- Phase 2 pins (from `git show 2b78fb6:docs/design/phase-2/integration-readiness/prompt-contract-migration.md`): `gate.py` unchanged. `src/adp/analysis.py` and `src/adp/agentic.py` differ from the pinned `AIDLC_BLOBS` (agentic.py already differed before this work). The integration procedure there says to stop and review when a code blob differs; this is a reviewer item (HUMAN DECISION), not a pin to refresh.
- Full suite and site checks: see the feature record.

## 9. Limits

- `SOURCE_SCOPE_VIOLATION` in the Candidate Gate uses the registry use scope only; package prefixes are enforced at fetch time, not re-checked on the stored record.
- `EVIDENCE_MUTATED` runs only at the Draft PR step (the earlier steps have no remote base). The ingest preview of a correction candidate is not compared with its base.
- Someone who can change `candidate_gate.py`, the tests and the workflow in one merged change can defeat all of this; human PR review stays the authority.
- Real Scheduled Task runs: NOT_EXECUTED.
