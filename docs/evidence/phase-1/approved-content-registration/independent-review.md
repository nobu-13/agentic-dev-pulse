# WP7 independent review

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

- Reviewer: a separate review agent (Kiro `semantic_reviewer` sub-agent), not the agent that made the change. Model: UNKNOWN (it reports "a Claude model", exact version unknown). This is an independent-agent review, not a different-model review.
- Range: `cbbaa0a..27de374`. Date: 2026-12-11 (review file timestamp 23:49:45Z). Full text: `independent-review-raw.md` (copied unchanged).
- Verdict: **CHANGES_REQUIRED**, with 3 blocking issues, all in evidence and governance records, and 6 non-blocking ones. The reviewer found the code, the data and the Publication Gate correct.

What the reviewer reproduced (REPORTED by the reviewer): live fetch of the approval comment (author, id, time, unedited, body hash); an independent script comparing every record in `data/` with `git show cbbaa0a:<record>` (all equal except approval metadata, reverted digests equal the package); pytest 1751 passed 2 skipped, Vitest 381 passed, `publish-check` PASSED, `approved_content_register.py --check` byte-equal; a digest-recompute attack on a temp copy (accepted by `publish-check`, caught by the manifest check).

## Findings and handling (after the review, commits after `27de374`)

| # | Finding | Severity | Handling | Status |
|---|---|---|---|---|
| 1 | Contract v2 decision not recorded in evidence | blocking | `contract-change.md` "Decision" section: the owner's chat instruction (Option 2 base, limited Schema/Gate/Loader/Analytics changes) is recorded as REPORTED; a confirming PR comment is listed as a human step before merge | FIXED (record); confirmation is a human step |
| 2 | `state.json` and `publication-state-proposal.md` stale | blocking | `state.json` rewritten; proposal marked SUPERSEDED with a pointer, body kept | FIXED |
| 3 | `publication-boundary.md` cites a missing `contract-change.md` | blocking | file added | FIXED |
| 4 | Package binding exists only in the pytest manifest check, docs overstated it | non-blocking | docstring and `publication-boundary.md` now state the limit and that `deploy-pages.yml` does not run the manifest check | FIXED (wording); residual risk in `final-report.md` |
| 5 | Negative-case names overstated coverage | non-blocking | renamed to "reviewed_record_sha256 recomputed"; new test `test_edit_with_every_marker_digest_recomputed_is_caught_by_the_manifest_check` | FIXED |
| 6 | `artifact-sha256.txt` missing, network-derived files not hash-pinned | non-blocking | written in the final evidence commit; `test_evidence_artifact_hashes` no longer skips | FIXED |
| 7 | `registered_approval_only()` couples five historical tests to this approval | non-blocking | documented in `tests/adp/adp_helpers.py`; a later registration must extend it | DOCUMENTED |
| 8 | Loader checks the APPROVED marker fields on the index only | non-blocking | `load.ts` now checks the detail marker too | FIXED |
| 9 | Pre-launch delta will be stale at merge | non-blocking | re-run listed as a human step before merge | OPEN (human step) |

No re-review of the fixes by the reviewer was run (NOT_EXECUTED). The fixes were verified by the full regression afterwards (`regression-results.md`).
