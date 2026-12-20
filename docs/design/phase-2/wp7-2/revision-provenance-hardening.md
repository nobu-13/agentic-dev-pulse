# Revision Provenance Hardening (WP7.2 completion, Track D)

Status labels: VERIFIED (test or source), INFERENCE, UNKNOWN, NOT_EXECUTED, BLOCKED. All data is synthetic. No model was called. This document does not report that an independent semantic reanalysis took place: none did.

## 1. Problem

`kiro_revision_compat.classify_revision` cleared `awaiting_independent_reanalysis` when the input state said `independent_reanalysis: true` and the origin was `AGENT_ANALYSIS`. The boolean was self-asserted: it was not bound to a record id, a revision, an analysis input or an artifact, so any input could claim an independent reanalysis. (VERIFIED: source before the change, and `analysis-revision-compatibility.md` section 1 named it as an open limit)

## 2. What changed

- The boolean is still accepted as a boolean (a non-boolean stays `INPUT_MALFORMED`) and is ignored. The result reports `self_asserted_flag: {value, effect: "IGNORED"}`. `awaiting_independent_reanalysis` is never cleared by this module. (VERIFIED: `test_the_boolean_alone_never_yields_independence`)
- `revision_sha256(state)` is the hash of an input state without the boolean, so flipping the flag neither invalidates nor validates a record. (VERIFIED: `test_flipping_the_boolean_does_not_change_the_revision_hash`)
- An input state may carry `analysis_input_sha256` (64 hex chars).
- New record `adp-kiro-reanalysis-record/v1`, checked by `verify_reanalysis_record(record, previous, current, artifact=None)` and passed to `classify_revision(previous, current, reanalysis_record, artifact)`.

| Field | Bound to |
|---|---|
| `record_id` | `current.record_id` |
| `previous_revision_sha256` | `revision_sha256(previous)`, or 64 zeros for a first analysis |
| `current_revision_sha256` | `revision_sha256(current)` |
| `analysis_input_sha256` | `current.analysis_input_sha256` (required) |
| `evidence_sha256` | `current.evidence_sha256` |
| `prompt_contract_version` | `current.prompt_generation` |
| `reanalysis_artifact_sha256` | sha256 of the canonical JSON of the artifact when given; must differ from both revision hashes |
| `reviewer` | `{identity: <string>, claim: "SELF_REPORTED"}`; any other claim is refused |
| `verdict` | `CONFIRMED`, `CHANGES_REQUESTED` or `REJECTED` |
| `record_sha256` | seal over all other fields |

Rejection codes: `RECORD_MALFORMED`, `RECORD_HASH_MISMATCH`, `RECORD_ID_MISMATCH`, `STALE_PREVIOUS_REVISION`, `STALE_CURRENT_REVISION`, `ANALYSIS_INPUT_UNBOUND`, `ANALYSIS_INPUT_MISMATCH`, `EVIDENCE_MISMATCH`, `PROMPT_CONTRACT_MISMATCH`, `ARTIFACT_NOT_DISTINCT`, `ARTIFACT_HASH_MISMATCH`, `HAND_EDIT_NOT_REANALYSIS`, `REVIEWER_MALFORMED`, `REVIEWER_CLAIM_UNSUPPORTED`, `VERDICT_INVALID`, and in `classify_revision` `REANALYSIS_NOT_REQUIRED` for a record given when no reanalysis is needed. (VERIFIED: `tests/adp/test_adp_wp72_provenance.py`)

A record for another record id or another revision is refused, and a record for an older revision cannot be reused after the state moves on, because both revision hashes are bound and the record is sealed. (VERIFIED: `test_a_record_for_another_record_id_is_rejected`, `test_an_old_revision_record_cannot_be_reused`, `test_each_bound_field_is_checked`, `test_an_edited_record_without_a_new_seal_is_rejected`)

## 3. Result fields and what they mean

| `reanalysis_record.status` | `independence` | Meaning |
|---|---|---|
| ABSENT | NOT_PROVEN (or NOT_APPLICABLE when no reanalysis is needed) | no record given |
| REJECTED | NOT_PROVEN | the record failed a check (codes listed) |
| HASH_BOUND_NOT_CONFIRMED | NOT_PROVEN | bound, verdict is not CONFIRMED |
| HASH_BOUND | HASH_BOUND_INDEPENDENCE_UNPROVEN | bound to this record and revision pair, verdict CONFIRMED |

`independence_verified` is always `false`, `independence_blocker` is `BLOCKED_NO_TRUST_ANCHOR` whenever a reanalysis is needed, `awaiting_independent_reanalysis` stays `true`, `state` stays `CANDIDATE_UNAPPROVED` and `approval` stays `null`.

## 4. BLOCKED parts

- Reviewer identity and independence: BLOCKED. A reviewer name is a self-reported string, and there is no trust anchor (signing key, identity provider) or human approval mechanism in this repository for Phase 2. Turning `HASH_BOUND` into proven independence needs a decision on a trust anchor or an approval process (H-1 UNAPPROVED, WP8 NOT_APPROVED).
- Artifact existence: the record binds an artifact hash, and `artifact=` checks it when the caller has the artifact. Where the artifact is stored and who may produce it is not decided (BLOCKED, same reason).
- Semantic independence (a second analysis made without seeing the first): NOT_EXECUTED and not checkable by hashes. The tests use synthetic fixtures only and verify hash integrity and contractual refusal.

## 5. Phase 1.1 `adp-revision/1` compatibility

The Phase 1.1 contract was read with `git show cdfc918f0719ef72d7c42dd640553851d1e73ab5:<path>` only (`src/adp/revision_contract.py`, `docs/ops/phase-1.1-revision-candidates/*/revision.json`). Nothing of Phase 1.1 is in this branch's working tree, and nothing was changed or ingested.

`phase11_compat(doc)` is a read only comparison. Field correspondence:

| adp-revision/1 | reanalysis record |
|---|---|
| `update_id` | `record_id` |
| `parent_record_sha256` | `previous_revision_sha256` |
| `revision_hash` | `current_revision_sha256` |
| `input.input_sha256` | `analysis_input_sha256` |
| `prompt_contract.generation` | `prompt_contract_version` |
| `artifact_sha256` | `reanalysis_artifact_sha256` |
| `independent_verification.by` | `reviewer.identity` |
| `independent_verification.state` | `verdict` |
| (no single evidence digest, only `evidence_refs` ids) | `evidence_sha256` (unmapped) |

Results at cdfc918: 27 `revision.json` documents, all `schema: adp-revision/1`, `approval_state: CANDIDATE_UNAPPROVED`, `generation_path: HAND_EDITED`, `independent_verification.state: NONE` with `by: null`. Every mapped key exists in every document; `reviewer.identity` is null in all of them, so `independence` is `NOT_PROVEN`. (VERIFIED: `test_phase11_revision_documents_at_cdfc918_are_compatible_read_only`; the test returns early when the clone has no history, the synthetic shape test covers the mapping in that case)

Phase 1.1 `classify_provenance` treats `VERIFIED` with a named verifier bound to the artifact hash as `_verified`. Under this contract the same information is a self-reported name bound to a hash, so `phase11_compat` maps it to `HASH_BOUND_INDEPENDENCE_UNPROVEN` at most. The Phase 2 adapter still refuses to ingest a Phase 1.1 document (`PHASE11_CANDIDATE_NOT_INGESTED`), and a Phase 1.1 document given as a reanalysis record is `RECORD_MALFORMED`. (VERIFIED: `test_phase11_shape_maps_onto_the_record_fields_and_is_not_ingested`)

## 6. Changed test expectations (no test deleted or skipped)

| Test | Before | After | Reason |
|---|---|---|---|
| `test_adp_wp72_review.py::test_independent_reanalysis_clears_the_wait_but_a_hand_edit_never_does` | `independent_reanalysis=True` with a prompt change gives `awaiting_independent_reanalysis` False | True, `independence` NOT_PROVEN, flag effect IGNORED, `independence_verified` False | Track D: the self-asserted boolean is not proof |
| `test_adp_wp72_review_fixes.py::test_only_true_clears_awaiting_and_a_truthy_string_cannot` | `True` gives False | `True` gives True; non-boolean values are still refused | same |

All other assertions of these tests are unchanged, including the hand edit cases and the non-boolean refusal.

## 7. Verification

- New tests: `tests/adp/test_adp_wp72_provenance.py` (34 tests).
- Ad hoc mutation check, Track D part: boolean honoured again, previous revision check disabled, current revision check disabled, record id check disabled, reviewer claim check disabled, any present record counted as hash bound. All killed (13 of 13 in total with Track C).
- `docs/design/phase-2/wp7-2/analysis-revision-compatibility.md` section 1 describes the earlier boolean behaviour; this document supersedes that paragraph.
