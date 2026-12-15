# Canonical candidate registry (Phase 1.1 final defect closure, C3)

Source of truth: `canonical-candidate-registry.json` (written by `scripts/canonical_candidate_lineage.py`, measured from the repository files; the
directory name and the modification time decide nothing). Every candidate stays `REVIEW_REQUIRED` and `CANDIDATE_UNAPPROVED`. Nothing is registered into official data.

## Rule

exactly one CANONICAL_REVIEW_CANDIDATE per update_id, or CONFLICT_UNRESOLVED with a reason; decided from repository content only.

Human decision: lineage starts from the Crew candidates and is not unconditionally final: a later candidate is canonical only if every Crew fix is preserved.

## Lineage found in the repository

The Crew candidate records name the earlier revision-candidates artifact as `content_revision.previous_candidate` (artifact SHA-256 and Revision Hash,
both verified for 27 of 27). The closure candidates name the Crew candidate (or closure r1) as their base in their closure summary, and each declared
delta equals the measured claim level difference. So the line is: approved parent, revision-candidates, Crew candidate, closure r1, closure r2.

## Counts

| State | Candidates |
| --- | --- |
| CANONICAL_REVIEW_CANDIDATE | 34 |
| HISTORICAL_REVISION | 39 |
| SUPERSEDED | 0 |
| MIGRATION_REQUIRED | 0 |
| REVALIDATION_REQUIRED | 0 |
| CONFLICT_UNRESOLVED | 0 |

Canonical candidate by set: closure-r1 2, closure-r2 8, closure-r2-metadata-only 7, crew-candidates 17.

## Per update

| update_id | canonical set | lineage | Record Hash | Revision Hash | stamped generation | independent verification | conflict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| aidlc-metadata-only-v0.1.0 | closure-r2-metadata-only | closure-r2-metadata-only | bc1f31d4c79a | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.1 | closure-r2-metadata-only | closure-r2-metadata-only | f9d7848b6d4e | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.2 | closure-r2-metadata-only | closure-r2-metadata-only | 87adf6eb75c1 | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.3 | closure-r2-metadata-only | closure-r2-metadata-only | cff5438ce80f | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.4 | closure-r2-metadata-only | closure-r2-metadata-only | 51b8c58bf504 | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.5 | closure-r2-metadata-only | closure-r2-metadata-only | 00339b540d11 | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-metadata-only-v0.1.6 | closure-r2-metadata-only | closure-r2-metadata-only | 9e61848d626d | NOT_APPLICAB | NOT_APPLICABLE | NOT_APPLICABLE |  |
| aidlc-release-v0.1.7 | crew-candidates | revision-candidates > crew-candidates | e338b278a14c | 4c9832d086e5 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v0.1.8 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | 6dfca6f2e3ce | 5458d351660d | prompt-contract-v3-s | NONE |  |
| aidlc-release-v1.0.0 | closure-r2 | revision-candidates > crew-candidates > closure-r1 > closure-r2 | 078d716f9078 | f9c5e1c0150b | prompt-contract-v3-s | NONE |  |
| aidlc-release-v1.0.1 | crew-candidates | revision-candidates > crew-candidates | b9e9164bc748 | 0c00d4a6e67a | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.10.0 | crew-candidates | revision-candidates > crew-candidates | 0de7b2e14a99 | 6f087f35ceaf | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.11.0 | crew-candidates | revision-candidates > crew-candidates | a8ff23f44c6a | 215466ab3ca3 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.11.1 | closure-r2 | revision-candidates > crew-candidates > closure-r1 > closure-r2 | 8ceadab01515 | 3726e304276b | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.11.2 | crew-candidates | revision-candidates > crew-candidates | a1d86ffcf89a | 64ba614f650b | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.11.3 | crew-candidates | revision-candidates > crew-candidates | 5ce63b7ac04a | a8da8e6079d8 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.11.4 | closure-r1 | revision-candidates > crew-candidates > closure-r1 | d6b8a629ee09 | 7e047a5bc505 | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.11.5 | crew-candidates | revision-candidates > crew-candidates | 17b43b433a19 | b047b2b2b2ee | prompt-contract-v3-s | VERIFIED |  |
| aidlc-release-v2.12.0 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | 7eaa5e9be76c | 47c2fee04ec6 | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.7.0 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | 2de130f7b4d2 | 2144d8c2b5b3 | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.8.0 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | 96589bc88e6c | 73e7607ce69f | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.8.1 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | bd7bf1f4e4ab | 9ea3690c2af3 | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.8.2 | closure-r2 | revision-candidates > crew-candidates > closure-r2 | 685eabd3078a | d1d48f9b0d11 | prompt-contract-v3-s | NONE |  |
| aidlc-release-v2.9.0 | crew-candidates | revision-candidates > crew-candidates | c1786940ce2c | e07ea42664d8 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.1 | crew-candidates | revision-candidates > crew-candidates | 056b752be411 | c4c1d72e9784 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.2 | crew-candidates | revision-candidates > crew-candidates | 5ced7104d5bb | 4c51441803d1 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.3 | crew-candidates | revision-candidates > crew-candidates | c307f25463ea | cdeff799761f | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.4 | closure-r1 | revision-candidates > crew-candidates > closure-r1 | 0cc0405464b7 | d633ac03a7b7 | prompt-contract-v3-s | NONE |  |
| aidlc-tag-v2.1.5 | crew-candidates | revision-candidates > crew-candidates | a235cf43f256 | a75c15610c3f | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.6 | crew-candidates | revision-candidates > crew-candidates | ae354530c62a | 136f14ab9303 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.1.7 | crew-candidates | revision-candidates > crew-candidates | 0a222266b073 | b60582ea3a81 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.2.0 | crew-candidates | revision-candidates > crew-candidates | ddeae4deba1d | 2fb3a5cd5d8e | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.3.0 | crew-candidates | revision-candidates > crew-candidates | c10cf22a4657 | 5573bf8bc4e5 | prompt-contract-v3-s | VERIFIED |  |
| aidlc-tag-v2.6.18 | crew-candidates | revision-candidates > crew-candidates | 4472f16c1baf | ec22180b136d | prompt-contract-v3-s | VERIFIED |  |

Full hashes (Record Hash, Review Digest, Content Hash, Evidence Hash, Revision Hash, parent hashes, source_commit) are in the JSON.

## Crew baseline carried

- open review FAILs in the Crew candidates: []; review FAIL count total: 0.
- Crew independent verification by update: {"VERIFIED": 27}.
- findings that were CANDIDATE_FIXED before the Crew run and are not fixed in the Crew status: none.
- closure candidates (10 canonical heads) are limited hand edits of Crew output. Their independent verification state is NONE; the changed claims need a new review.
  Crew VERIFIED state is not copied onto them. VERIFIED on a Crew candidate means a crew-internal agent review (`independent_verification.by` names AGENT reviewers),
  not a human review and not a separate party.

## Phase 1 fix labels

The Crew regeneration does not list the Phase 1 integrated finding ids (INT-*, TAG-ONLY-EVIDENCE, WP4-QUOTE-NOT-VERBATIM) that the approved record already carries in
`content_revision.finding_ids`. This tool compares labels, not text. For 27 updates the label list of the canonical candidate lacks the approved record's ids.
Whether the Phase 1 fixes survive in the Crew text was judged by the Crew review (open_review_fails empty). It is listed per update in the JSON (`phase1_fix_labels`) as a
human review item. It is not claimed as verified here.

## Metadata-only (7)

Candidates use the existing schema `adp-closure-metadata-only-candidate/1`, kept apart from technical analysis (`analysis_state` NOT_ANALYZED, no claims, no stamp, no Review Digest).
Each is bound to its approved Metadata-only record by `parent_content_sha256`; the approved records (schema `adp-metadata-only-record/v1`) are unchanged. Every candidate carries NA-013 and a
pinned `follow_up_changelog`. NA-013 stays FIXED_IN_CANDIDATE, unverified (docs/ops/phase-1.1-ops-integration/hd-items-and-remaining-findings.md says "five" candidates;
seven exist and all seven carry it; that older document is not edited). New revisions stay REVIEW_REQUIRED.
