# Correction candidate: recorded reason of the metadata-only record v0.1.5

Status: REVIEW_REQUIRED. Not applied. The record `data/updates/aidlc-metadata-only-v0.1.5/*/data.json` is approved and is not edited. A person decides whether to publish a new revision.

## What the reviewers found

Both round 4 reviewers (JA C1, EN S-9) said the page for v0.1.5 states that a later CHANGELOG has a section for this version, and that none of the 27 pinned CHANGELOGs and `main` has `## [0.1.5]`. The recorded reason (`reason_not_analyzable.detail`) says: "The section appears in a later CHANGELOG, which is not analyzed under the one-commit-per-version policy".

## What was verified (fetched from raw.githubusercontent.com by commit SHA, 2026-12-12)

| Commit | What it is | `## [0.1.5]` section |
|---|---|---|
| `c86b663f3b5f` | tag commit of v0.1.5 (the commit the analysis reads) | no. The top section is `## [0.1.4] - 2026-02-24` |
| `4e3f7a06930a` | tag commit of v0.1.6 | yes. Line 4: `## [0.1.5] - 2026-02-24` (then `## [0.1.4]` on line 10) |
| `2556c507641656` (v0.1.7), `9491deae33e697` (v0.1.8), `31edd1622284dbcf` (v1.0.0) and every later pinned commit | pinned CHANGELOGs of analyzed records | no. They list 0.1.4, 0.1.6, 0.1.7 and so on, with no 0.1.5 |
| `main` | | no (3723 lines, the only 0.1.x heading is `## [0.1.0] - 2026-04-24`) |

So the recorded reason is true, but only for the CHANGELOG at the v0.1.6 tag commit. The reviewers checked the pinned CHANGELOGs, which are the commits of analyzed records, and did not look at the tag commit of the metadata-only record v0.1.6. The other six metadata-only versions do have their section in later pinned CHANGELOGs (v0.1.0 to v0.1.4 and v0.1.6 in `2556c50` and later).

## What changed on the pages

The renderer no longer asserts the statement. It says that the analysis pipeline recorded a reason for this update (a CHANGELOG at a later commit has a section for this version), that this later CHANGELOG was not analyzed, and that analyzing it needs a human policy decision. It does not say which commit, because the reason code does not carry one. This is accurate for all seven records (`site/src/lib/analysis.ts`, `site/tests/round4-review.test.ts`).

## Round 5 update

Round 5 (EN C1, HIGH) asked the page to make the statement reproducible. The page (official and candidate, renderer change) now adds one sentence for v0.1.5: the CHANGELOG at the tag commit of v0.1.6 (`4e3f7a0`) has `## [0.1.5] - 2026-02-24` on line 4, the v0.1.5 tag commit (`c86b663`) starts at `## [0.1.4]`, and the CHANGELOGs pinned at v0.1.7, v0.1.8, v1.0.0 and v1.0.1 have no such section, with a link to line 4 and the date of the check. The data is in `packages/aidlc/metadata-only-evidence.json` (shared content) and `v0.1.5-changelog-evidence.json` (the verification with file hashes, tag refs and a reproduction command). The record and its `detail` are still not edited; the revision below stays REVIEW_REQUIRED.

## Proposed correction (needs a person)

New revision of the v0.1.5 record with `detail`: "No CHANGELOG section for this version at its tagged commit. The section first appears in the CHANGELOG at the tag commit of v0.1.6 (`4e3f7a0`) and is absent from the CHANGELOGs pinned at v0.1.7 and later. It is not analyzed under the one-commit-per-version policy; whether to analyze from the later commit is a human policy decision." The same change (naming the first commit that has the section) could be made for the other six records. It is not required for accuracy.
