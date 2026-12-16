# OPS integration: Remaining Finding Matrix (final)

This file adds the findings of FEAT-004 to the matrix in `hd-items-and-remaining-findings.md`, which stays as it is. No finding is moved to CLOSED and no safety MEDIUM is relabeled.

## Carried over (status unchanged, see `hd-items-and-remaining-findings.md`)

SA-002, SC-010, SC-014, SC-036 (FIXED_IN_CANDIDATE, unverified, open safety MEDIUM triggers), A-017 (OPEN), B-004 (OPEN), A-019 (DEFERRED), NA-013 (FIXED_IN_CANDIDATE, unverified), SA-008 and ND-001, ND-002, ND-003, ND-007 (NOT_EXECUTED), SD-002 (OPEN, governance), HD-V2-ADOPTION, HD-MO-SCHEMA, HD-CVE-SOURCE, HD-NA008-RULE (human decisions).

The scope of the original 530 findings stays unconfirmed: this feature did not run a finding-level check on them and closes none.

## New in FEAT-004

| Id | Finding | Status | Detail |
|---|---|---|---|
| F4-01 | Two legacy verification tests read the local branch name `pr-19`; a CI checkout has no such branch, so both would fail in CI | FIXED in `df25312` | the tests read the PR #19 commit id `34fbe617`, which is an ancestor of the branch. Found by the clean checkout |
| HD-AI-LAUNCH-GATE | No Python code starts the AI roles. run-targets-verify gates the launch only through its exit codes and the prompt order; `dual-register-run` does not require a passed verification | OPEN, human decision | see `scheduled-definition-contract.md`. Option: a verification receipt required by `dual-register-run` (an OPS contract change) |
| HD-CANDIDATE-LINE | `scripts/legacy_candidate_revalidation.py` ranks the candidate sets by a fixed order (crew, revision, closure-r1, closure-r2) and marks the 27 Crew candidates SUPERSEDED. All four sets are sibling revisions of the same approved parent (same `parent_content_sha256`), and the Crew set (first commit `f422358`, 2026-12-14) is newer than the revision set (`9e69f94`, 2026-12-13). The order is an assumption, not provenance | OPEN, human decision | which candidate line is the publication line decides which prior verification can be reused. The matrix JSON is append-only evidence and was not rewritten |
| F4-02 | `scheduled-check` refuses the sandbox gateway origin produced by `url.insteadOf` | expected behavior | passes with the real GitHub origin (`clean-checkout-report.md`) |
| F4-03 | Remote value of `PUBLIC_GA_MEASUREMENT_ID` not readable (403) | NOT_VERIFIED | GA4 stays off through `analytics-suspension.json` regardless |
| F4-04 | H8 browser acceptance (Chromium, Firefox, WebKit) | NOT_EXECUTED | browser download failed in the sandbox. macOS Tab behavior is not claimed as resolved |
| F4-05 | Node 22 | EXECUTED locally | Node 22.24.0 was available under nvm; CI uses Node 22 as well |
| F4-06 | Phase 2 integration (PR #18 head `2fcc4ecf`) | PATCH READY, not applied | isolated merge outside the repository; the conflicts and the reviewed re-pins are listed in the non-public Phase 2 report. PR #18 was not changed |
