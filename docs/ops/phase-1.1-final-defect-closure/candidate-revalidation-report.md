# Current contract revalidation of the canonical line (C4)

New artifacts: `revalidation/canonical-revalidation.json`, `revalidation/publication-gate-probe.json`. The earlier output in `docs/ops/phase-1.1-legacy-revalidation` is unchanged.
Current generation: `prompt-contract-v3-u`. No stored candidate was restamped: the original generation stays `prompt-contract-v3-s` in each file.

## What was measured

- original generation: the stamp inside the stored candidate; verification generation: the generation the closed legacy registry binds the artifact to (verified against its pinned commit and Blob SHAs).
- generation-time verification problems: 0 of 27 canonical technical candidates have a problem (0 expected).
- current Candidate Gate on the candidate as stored: BLOCK 27. The only BLOCK cause is `candidate.prompt_contract` (the stored generation is not the current one); it is explained, never excepted.
- current Candidate Gate on an in-memory copy with the current stamp (measurement only): REVIEW 27.
- hash effect of a migration to the current stamp: Record Hash, Review Digest and Revision Hash change for all 27; the Content Hash changes for 0. The stamp is the only change, so no other hash churn is introduced.
- independent verification state and approval state are copied from the stored artifacts: {"NONE": 10, "VERIFIED": 17}; approval state CANDIDATE_UNAPPROVED, review status REVIEW_REQUIRED for all.

## Result

All 27 canonical technical candidates are `REVALIDATION_REQUIRED`: clean under the current contract once restamped, which needs a new current-generation artifact and a new human review. This task does not create it.
The 7 Metadata-only candidates carry no analysis stamp, so the prompt contract does not apply (`NOT_APPLICABLE`).

## Publication Gate

The 27 canonical technical candidates were offered to the Publication Gate as a site tree. Refused: True. Error codes: DATA_ORIGIN, NOT_MARKED_PUBLISHED, NO_HUMAN_REVIEW, PREVIEW, REVIEW_STATUS, TAG_ONLY_INCONSISTENT, TAG_ONLY_SOURCE_INVALID.

## Per update

| update_id | set | original generation | verification generation | gate as stored | gate with current stamp (memory) | state | independent verification |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aidlc-metadata-only-v0.1.0 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.1 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.2 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.3 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.4 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.5 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-metadata-only-v0.1.6 | closure-r2-metadata-only | NOT_APPLICABLE | NOT_APPLICABLE | - | - | NOT_APPLICABLE | NOT_APPLICABLE |
| aidlc-release-v0.1.7 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v0.1.8 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v1.0.0 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v1.0.1 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.10.0 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.11.0 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.11.1 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.11.2 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.11.3 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.11.4 | closure-r1 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.11.5 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-release-v2.12.0 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.7.0 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.8.0 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.8.1 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.8.2 | closure-r2 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-release-v2.9.0 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.1 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.2 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.3 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.4 | closure-r1 | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | NONE |
| aidlc-tag-v2.1.5 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.6 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.1.7 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.2.0 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.3.0 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
| aidlc-tag-v2.6.18 | crew-candidates | prompt-contract-v3-s | prompt-contract-v3-s | BLOCK | REVIEW | REVALIDATION_REQUIRED | VERIFIED |
