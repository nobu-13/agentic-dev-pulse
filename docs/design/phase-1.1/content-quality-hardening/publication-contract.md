# Publication contract 2: PHASE11_RULES in the Publication Gate

Scope: Phase 1.1 recovery, WP2. Code: `src/adp/publish_check.py` (`_check_phase11`), `src/adp/generator_contracts.py` (publication contract section), `src/adp/legacy_approved_revisions.json`, `scripts/phase1_1_legacy_revisions.py`. Tests: `tests/adp/test_adp_phase11_gate_contract.py`.

## Root cause of the 7 BLOCK and the 1 REVIEW

| Finding | Root cause | Fix | Not done |
|---|---|---|---|
| 7 x `MISSING_LANGUAGE_FIELD` (`aidlc-metadata-only-v0.1.0` to `v0.1.6`) | `language_field_findings` read `rec["summary"]` of every record. A Metadata-only contract record has no summary, claims or Quick Summary by design (`adp.metadata_only`), so the rule reported a missing `ja`/`en` text that does not exist. The page of such an article is fixed template wording (the reader-facing `record` in the site detail has a `ja` and an `en` summary and passes the rule). The stored `reason_not_analyzable.detail` is English data; the site reads only its `code` (`site/src/lib/analysis.ts`), pinned by `test_P_site_never_renders_the_reason_detail`. | `quality.is_metadata_only_record` scopes the missing-summary case to records that are `METADATA_ONLY`, `NOT_ANALYZED`, without claims and without a `summary` key. Rule ids and severities are untouched. | A present but broken summary, an analyzed record without a summary and a Metadata-only record with claims are still BLOCK (negative tests). |
| 1 x `AWS_IMPACT_CLASS_MISMATCH` (REVIEW, `aidlc-tag-v2.1.5`, claim `aws-developer-impact-1`) | A real semantic candidate: declared `DIRECT_IMPACT`, text reads as `PRODUCT_AWS_DEPENDENCY` (Bedrock named as a provider, no stated effect on the user's AWS resources). The candidate keeps the claim as it is. | None here. REVIEW stays REVIEW. | The class proposal belongs to FEAT-004 (5 AWS class proposals) and the final class is a human decision. REVIEW is not an error in the Publication Gate. |

Generator root cause for new records: `agentic.build_record_from_output` copied `basis` but dropped `basis_i18n`, which the agent output schema already allows. A new INFERENCE claim therefore always reached the record without a Japanese basis. The merge now keeps `basis_i18n` (`test_P_agentic_merge_keeps_basis_i18n`). The agent still has to write it; the Publication Gate rejects a revision that does not.

## The contract

| | publication-contract/1 | publication-contract/2 |
|---|---|---|
| Applies to | The 34 revisions approved before Phase 1.1 and pinned in `src/adp/legacy_approved_revisions.json` | Every other revision: new articles, new revisions of old articles, candidates, edited records |
| `PHASE11_RULES` BLOCK findings | Not applied | Publication errors, code `PHASE11_<RULE>` |
| REVIEW findings | Not applied | Reported, never an error |
| Human approval | As before (marker digests, `approved_review_digest`, approval manifest) | As before, plus the rules |

Pin key: `(update_id, content_sha256, approved_review_digest)`. The digest is recomputed from the record in the tree (`publish_check.approved_review_digest`, or `metadata_only.approved_review_digest` for the contract record), never read from the marker. A copied marker therefore cannot make an edited record legacy. The list is closed: `scripts/phase1_1_legacy_revisions.py write` refuses to run when the file exists, and `check` never adds entries. The Quality Gate (`adp.gate`, `adp-gate/2`) and the pinned `CONTENT_RULES` fingerprint are unchanged. They are part of the generator contract fingerprint, and changing them would invalidate the verdicts of approved records.

**An old approval is not proof of conformance to contract 2.** The approved analyzed records still have claims without `basis_i18n.ja` (about 120 strings, FEAT-004 scope). They publish because a human approved that exact revision under contract 1 and the pin says so, not because they meet the new rules. This is recorded in the `note` of the legacy list and asserted by `test_P_old_approval_is_not_proof_of_conformance_and_is_recorded_as_such`. Before such an article can get a new revision, the revision must pass contract 2.

## What cannot publish

- A revision with a new `content_sha256` or an edited body: not in the pin list, so contract 2 judges it, and the marker digests (`STALE_REVIEW`, `RECORD_CHANGED_AFTER_REVIEW`, `APPROVAL_TARGET_MISMATCH`) reject it unless a human reviewed that exact record.
- An unapproved revision (`REVIEW_REQUIRED`) with an old approval marker: `REVIEW_STATUS` and the digest checks.
- A rule-violating new revision: `PHASE11_MISSING_LANGUAGE_FIELD`, `PHASE11_UNINTENDED_LANGUAGE_FALLBACK`, `PHASE11_INVALID_CLASSIFICATION`, `PHASE11_SUMMARY_REFERENCE_MISMATCH`, `PHASE11_UNAPPROVED_SOURCE_USE`, `PHASE11_SOURCE_SCOPE_VIOLATION`.
- A weakened rule table: `require_phase11_rules_unweakened` raises `ContractError` when `PHASE11_RULES` differs from `PINNED_PHASE11_RULES` (ids and severities). A downgrade or removal needs a new contract generation.

## Limits

- `EVIDENCE_MUTATED` needs the approved base record. `check_published` sees one tree, so it does not run that rule. It is checked where a candidate is compared with its approved base (`quality.evidence_mutation_findings`).
- `SOURCE_SCOPE_VIOLATION` runs only when a path allowlist is given. `check_published` passes none.
- The rules are keyword and structure checks. A pass says nothing about semantic accuracy.
- Past evidence under `docs/evidence/phase-1/approved-content-registration/` was produced under contract 1. `scripts/approved_content_gate_verify.py` hides `PHASE11_*` codes in its negative cases so that evidence stays reproducible and unchanged.
- Two existing tests changed meaning: an approved article edited with every marker digest recomputed used to pass `check_published` (documented limit); it now fails with `PHASE11_*` codes only, because the edit makes it a non-pinned revision. `approval-check` still refuses it too.
- The shared test helper `make_record` now carries `basis_i18n` on its INFERENCE claim, and the delivery test adds it to the agent output. The shared `_out` fixture of `test_adp_agentic.py` was left alone because PR #18 pins its golden record hash.

## Final closure update (WP3)

- Candidate generation now runs the same rules: `adp.candidate_gate.run_candidate_gate` is called by `adp.pipeline.run_package`, `adp.agentic.ingest` and `adp.delivery_run.run_delivery`. A BLOCK finding stops the Draft PR (`REFUSED_GATE`). The Candidate Gate has no legacy exemption. `EVIDENCE_MUTATED` runs at the Draft PR step against the approved base read from main; `SOURCE_SCOPE_VIOLATION` runs there against the registry use scope.
- The legacy exemption is now bound to the approval registry as well as the closed list: a revision is LEGACY only when it is pinned in `legacy_approved_revisions.json` and is an item of the registered approval whose manifest (`196c3197...`) is mapped to contract 1 (`GC.APPROVAL_PUBLICATION_CONTRACTS`). Every other approval is judged by contract 2.
- Details and tests: `final-closure/quality-gate-enforcement.md`. The two limits above about `EVIDENCE_MUTATED` and `SOURCE_SCOPE_VIOLATION` still hold for `check_published` itself.
