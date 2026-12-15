# Candidate lineage correction (C3)

This note ADDS correction evidence. The earlier record `docs/ops/phase-1.1-legacy-revalidation/candidate-migration-matrix.json` (SHA-256 `c9afb61785d9d3ce9173292b7ddb4da0a7f0dab907823828c78477ed3eff4a28`) and the script `scripts/legacy_candidate_revalidation.py` (SHA-256 `592266410f0dc984815d87bb9a26cba3dede61272b73bb6268da5cd282b76428`) are not edited. They stay as written; this note and
`canonical-candidate-registry.json` supersede their judgment.

## The wrong judgment

The earlier legacy revalidation classified all 27 Crew candidates as SUPERSEDED with the reason "a later revision exists in revision-candidates".
It classified 17 revision-candidates as REVALIDATION_REQUIRED (the line to carry forward) and kept 10 revision-candidates as SUPERSEDED because a closure set exists.

## Why it happened

`scripts/legacy_candidate_revalidation.py` holds a constant `ORDER = ["crew-candidates", "revision-candidates", "closure-r1", "closure-r2"]` and treats a later position as a later revision. That
position is an assumption. The repository says the opposite for the first two: every Crew candidate record names the revision-candidates artifact as
`content_revision.previous_candidate`, so revision-candidates is the PARENT of the Crew candidate. The script never read that field. It also treated the closure sets as replacing the
Crew candidates, although each closure summary declares the Crew candidate (or closure r1) as its base and a limited delta. A child that declares its base is a descendant, not a rival line.

## Correct parent and child (one update as the example: aidlc-release-v1.0.0)

| candidate | state | Record Hash | Revision Hash | parent record hash | generation | independent verification |
| --- | --- | --- | --- | --- | --- | --- |
| revision-candidates | HISTORICAL_REVISION | 39ead692d7f03235b31f3ee5e4c9791d29c9e6f121b4873acc994c3f6ed69ddd | f06bf4831a1b5873c05bc2753229162bcc990a747899f101d3ef2af5c85ab4a0 | 28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901 | prompt-contract-v3-s | NONE |
| crew-candidates | HISTORICAL_REVISION | 970e47934d913a102043121cb5164ec289803c606dbb62038da43b205e9d3b8c | 094cf80930112f54e31b847beda14edc4f0a241c41b44ad1074f93397f9e568b | 28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901 | prompt-contract-v3-s | VERIFIED |
| closure-r1 | HISTORICAL_REVISION | e88e2de6ec056daef3bf69cc2c079b9490c253a52c577d97560fe18538192b6e | 0a30c910e386065993168e957ce87c1271fa7eba07fd71d89c0b26b34faab1ee | 28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901 | prompt-contract-v3-s | NONE |
| closure-r2 | CANONICAL_REVIEW_CANDIDATE | 078d716f9078563db41c84020f2528c197636308243ec4c92ec3d803c274bca4 | f9c5e1c0150b8249d42637963f63dcfaac7f32f8eaca0ab1284d5a4524e5701c | 28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901 | prompt-contract-v3-s | NONE |

All candidates of an update name the same approved parent record (Parent Record Hash 28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901, Parent Review Digest 66afc6882bf0ef89e861ec3798e14e1fd96a89242ecdbbb6334aa806ac9ea763). The chain between candidates is carried by
`previous_candidate` (revision-candidates to Crew) and by the closure summaries (Crew to r1 to r2). Every other update is in the JSON.

## Corrected line

- 27 Crew candidates are the base of the lineage (human decision) and stay on it. 17 of them have no closure edit and are the canonical candidate; 10 are HISTORICAL_REVISION ancestors of a closure head.
- closure r1 canonical: 2 (v2.11.4, tag-v2.1.4); r2 canonical: 8; closure r1 for v1.0.0 and v2.11.1 are HISTORICAL_REVISION ancestors of r2 (r2 declares them as base and keeps their edits).
- the 27 revision-candidates are HISTORICAL_REVISION ancestors (the pre-Crew line). No candidate is SUPERSEDED: every candidate of an update is on one line.
- the fixes of every ancestor are checked per claim (an ancestor change that the head lacks is a LOST_FIXED_FINDING); the registry has no such case at label and claim level. This is not a text-level proof that the Phase 1 fixes survive in the updates whose canonical candidate lacks the Phase 1 fix labels (see the section on Phase 1 fix labels).

## Old to new correspondence

Counts of the earlier class against the new state (one row per candidate is in `canonical-candidate-registry.json` under `correction.old_to_new`):

| set | old class | new state | candidates |
| --- | --- | --- | --- |
| closure-r1 | REVALIDATION_REQUIRED | CANONICAL_REVIEW_CANDIDATE | 2 |
| closure-r1 | SUPERSEDED | HISTORICAL_REVISION | 2 |
| closure-r2 | REVALIDATION_REQUIRED | CANONICAL_REVIEW_CANDIDATE | 8 |
| closure-r2-metadata-only | LEGACY_CANDIDATE_REUSABLE | CANONICAL_REVIEW_CANDIDATE | 7 |
| crew-candidates | SUPERSEDED | CANONICAL_REVIEW_CANDIDATE | 17 |
| crew-candidates | SUPERSEDED | HISTORICAL_REVISION | 10 |
| revision-candidates | REVALIDATION_REQUIRED | HISTORICAL_REVISION | 17 |
| revision-candidates | SUPERSEDED | HISTORICAL_REVISION | 10 |

Old judgments that were wrong: 27 Crew SUPERSEDED rows (all of them), and the 17 revision-candidates REVALIDATION_REQUIRED rows (they pointed the revalidation at the older line).
The measurements in the old files (Record Hash, Revision Hash, stamp effect) are correct for the artifacts they name; only the selection was wrong.

## Hash lines that matter

No candidate file was changed, so no Record Hash, Review Digest, Content Hash or Revision Hash changed. The registry compares them with the legacy registry (`src/adp/legacy_verification_registry.json`)
and the file hashes of `baseline.json`. Under a current stamp the Record Hash, Review Digest and Revision Hash would change and the Content Hash would not (see `candidate-revalidation-report.md`).

## Recurrence prevention

- `src/adp/candidate_lineage.py` decides the line from record bindings (`previous_candidate`, declared base, measured delta, Parent Record Hash), never from a list order.
- `tests/adp/test_adp_candidate_lineage.py` rejects: a stale candidate chosen as latest, a parent hash mismatch, a Revision Hash mismatch, a lost fixed finding, duplicate canonical candidates, a
  wrong SUPERSEDED (including the Crew case above), a forged generation, overwritten past evidence and a reused old approval.
- the registry is checked against the repository by that test, so a later edit of a candidate or of the registry fails.

No candidate is CONFLICT_UNRESOLVED: 34 of 34 updates have exactly one canonical candidate (the line is determined). Whether the Phase 1 fixes survive is not verified for the updates without the Phase 1 fix labels.
