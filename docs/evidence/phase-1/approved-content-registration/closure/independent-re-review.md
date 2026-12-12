# Independent final re-review (closure WP4)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Reviewer: a separate review agent (Kiro `semantic_reviewer` sub-agent) in each round, not the agent that made the changes. Model: UNKNOWN (it reports "Claude", exact version unknown). Independent-agent review, not a different-model review. Full texts are copied unchanged.

| Round | Reviewed | Verdict | Blocking | File |
|---|---|---|---|---|
| 1 | `cbbaa0a..874dff7` | CHANGES_REQUIRED | 1: reader-visible site fields outside the analyzed record (quick summary, sections, index dates and states) not checked at deploy time | `re-review-1-raw.md` |
| 2 | `874dff7..867bbcd` + whole PR spot checks | APPROVED_WITH_ISSUES (reviewer's own line: APPROVED) | 0 | `re-review-2-raw.md` |
| 3 | `867bbcd..2d39b94` + whole PR state | APPROVED_WITH_ISSUES (reviewer's own line: APPROVED) | 0 | `re-review-3-raw.md` |

Final state: **0 blocking findings.** The reviewer's verdict line is "APPROVED"; on the requested scale it is APPROVED_WITH_ISSUES because of the non-blocking items below.

## Earlier review (round 0, `../independent-review.md`): 3 blocking findings

All confirmed resolved by round 1 and re-confirmed in rounds 2 and 3: contract decision recorded (now also by the owner's PR comment 7640231883), `state.json` and the proposal updated, `contract-change.md` present.

## Findings and handling

| Round, # | Finding | Severity | Handling | Status |
|---|---|---|---|---|
| 1.1 | analyzed labels and index fields not bound at deploy time | blocking | `SITE_DATA_NOT_FROM_RECORD`: index item and detail labels must equal the exporter output of the approved record (commit `867bbcd`) | FIXED, confirmed in round 2 by 20+ tamper cases |
| 1.2 | `comment_must_contain` could be empty or a string | non-blocking | non-empty list of non-empty strings required | FIXED |
| 1.3 | `Total:` substring match | non-blocking | whole-token match | FIXED |
| 1.4 | registry paths unconstrained | non-blocking | plain repository-relative paths only | FIXED; `package_paths` not named in the comment: stated limit |
| 1.5 | top-level `state.json` contract field out of date | non-blocking | superseded by `closure/state.json` (earlier file left unchanged) | FIXED |
| 1.6, 2.4, 3.3 | closure state and artifact hashes not written | non-blocking (expected) | written in the final evidence commit; the artifact-hash test then runs | FIXED in the final commit |
| 2.1, 3.1 | Metadata-only "last verified" unbound | non-blocking | must be a UTC timestamp not in the future (`LAST_VERIFIED_INVALID`, commit `2d39b94`); any past value still possible | PARTLY FIXED; remaining part is a stated limit |
| 2.2 | index `whole_product_coverage` unchecked (pre-existing) | non-blocking | pinned with `unofficial` (`INDEX_CLAIM`) | FIXED |
| 2.3, 3.2 | dangling reference to `closure/regression-results.md` | non-blocking | file written in the final commit | FIXED in the final commit |
| 2.5 | no synthetic analyzed future approval | non-blocking | `test_synthetic_future_analyzed_approval` | FIXED |

What the reviewers reproduced (REPORTED by them): independent comparison of all 34 records with `git show cbbaa0a:<record_path>`; live reads of both approval comments; `approval-check --live` in a fresh depth-1 clone from github.com (target fetched by SHA, pass) and with a bad origin (fail closed); tamper cases on temporary copies; pytest and Vitest runs; workflow order and permissions; `main` at `25e9e17`, no deploy run in the range, `docs/evidence` only additions.

No further review round was run after the final evidence commit, which adds only documents and the artifact list (NOT_EXECUTED).
