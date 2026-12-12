# Finding adjudication

Per-finding adjudication lives in `docs/evidence/phase-1.1/content-quality-hardening/unified-findings.json` (530 entries). Final counts at the end of WP13 are in `docs/evidence/phase-1.1/content-quality-hardening/remediation-matrix.json`. `adjudication` uses only CONFIRMED, PARTIALLY_CONFIRMED, NOT_CONFIRMED, UNVERIFIABLE, DUPLICATE. `final_status` uses only FIXED, VERIFIED_FIXED, DEFERRED, HUMAN_DECISION_REQUIRED, NOT_APPLICABLE. The finer nuance is in the `adjudication_detail` and `status_detail` fields. Counts: 527 `UNVERIFIABLE` / `DEFERRED`, JA-013 `CONFIRMED` / `FIXED` (documentation only), EN-001 `NOT_CONFIRMED` / `NOT_APPLICABLE` (the referrer gap was a separate issue and is FIXED under RM-01), JA-245 `PARTIALLY_CONFIRMED` / `HUMAN_DECISION_REQUIRED`. No finding is `VERIFIED_FIXED`. This file records cross-audit discrepancies.

## Method

A finding is `CONFIRMED` only when reproduced from repo files with a command recorded here. Otherwise `UNVERIFIABLE`. Nothing is inferred from score alone.

## Cross-audit discrepancies

### JA-013 vs EN 660/660 (range_sha256, v2.11.5 r1)

Command: `PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --detail data/site-data/updates/aidlc-release-v2.11.5.json --out docs/evidence/phase-1.1/content-quality-hardening/ja-013-verify-refs-v2.11.5.json`

Result on 2026-12-12: 64 references, 64 MATCH (59 LINK refs hash-checked by `range_sha256` at pinned commit `30d674ed196c`). Reference `r1` is MATCH. Output: `ja-013-verify-refs-v2.11.5.json`.

Round 0 adjudication (superseded by the round 2 paragraph below): JA-013 NOT REPRODUCED for the published record. Possible reasons, unverified: JA audit used a different line-range normalisation (blank lines are dropped by `pinning.range_sha256`), a different commit, or a different ref ID mapping (the record uses ids like `e73`, verify-refs output uses `rN`). The JA report text is not available to decide. Status: `NOT_REPRODUCED`, report detail UNVERIFIABLE.

Round 2 adjudication (independent JA review r2, F-L1): **CONFIRMED** as a reproducibility and documentation defect. The reviewer's JA-013 mismatch is real for a plain LF join: lines 6 to 8 of the CHANGELOG at the pinned commit are text, a blank line, text, and `pinning.range_sha256` drops blank lines. Project definition `348f3469...` equals the stored value, plain join `8048f124...` does not. The earlier possible reason "different line-range normalisation" was the right one. Only 1 of 544 LINK range hashes (this one) contains a blank line. The definition is in `docs/evidence/phase-1.1/content-quality-hardening/range-sha256-definition.md`, the numbers in `ja-013-reproduction-r2.json`, the test in `tests/adp/test_adp_phase11_range_hash_definition.py`.

### Other discrepancies (not yet adjudicated)

| Topic | State |
| --- | --- |
| Preview workflow | `deploy-preview-pages.yml` is manual (`workflow_dispatch`, confirm string). Whether audits expected it automatic is UNVERIFIABLE |
| Branch protection vs ruleset | Classic branch protection returns 404; ruleset `main-human-gate` is active. Audits' claim not available. Settings not touched |
| Metadata-only derived fields | Needs comparison of `src/adp/metadata_only.py` output with site data. NOT_EXECUTED |
| Scheduled task environment | Not inspectable by agents. NOT_EXECUTED |
| Claim count difference (JA vs EN) | Needs report text. UNVERIFIABLE |

## Final status (WP13)

| Finding | Adjudication | Final status | Why |
|---|---|---|---|
| EN-001 | NOT_CONFIRMED | NOT_APPLICABLE | Detail: NOT_REPRODUCED for the query-string payload. Payload `dl` and `dr` had no `?q=` before and after (browser run, stub tag). A separate Referer header gap existed and is FIXED (RM-01). Real Google tag NOT_EXECUTED |
| JA-013 | CONFIRMED (round 2, was NOT_REPRODUCED in round 0) | FIXED (documentation only) | Detail: CONFIRMED_REPRODUCIBILITY_DEFECT, not a content error. The stored hash is correct under the project definition (blank lines dropped; `verify-refs` MATCH, 660 MATCH and 7 NON_GIT in WP10). The round 2 JA reviewer's plain LF join of L6 to L8 differs because L7 is blank. Reproduced, documented in `range-sha256-definition.md`, pinned by a test. Approved evidence unchanged |
| JA-245 | PARTIALLY_CONFIRMED | HUMAN_DECISION_REQUIRED | Detail: the badge and text mismatch theme is present on 5 articles in the repository and AWS class proposals exist in candidates (RM-02, unregistered, pending human review). The report text of JA-245 is not on disk, so the exact claim is not confirmed |
| 527 others | UNVERIFIABLE | DEFERRED | Detail: OPEN_UNVERIFIED. Only the ID is known. The full audit text is needed. No remediation is mapped to them and none is claimed |

`scripts/phase1_1_remediation_matrix.py write` applies these statuses and rebuilds the matrix; `check` fails if the matrix is stale, contains VERIFIED_FIXED, or holds a value outside the two vocabularies (`scripts/phase1_1_findings.py validate` enforces the same).

## Round 6 additions

| Item | Adjudication | Basis |
|---|---|---|
| EN r5 HIGH: v0.1.5 "a CHANGELOG at a later commit has a section" | NOT_CONFIRMED | The orchestrator verified commit `4e3f7a0` (the v0.1.6 tag commit): its `CHANGELOG.md` has `## [0.1.5] - 2026-02-24` on line 4. The recorded reason is true for that commit and absent at `c86b663` (the v0.1.5 tag commit) and at the v0.1.7, v0.1.8, v1.0.0 and v1.0.1 pinned commits. The page names the commit and line with a link (round 5). Evidence: `v0.1.5-changelog-evidence.json`. The round 6 reviewers read the same commits and raised no finding on v0.1.5 except the check date (JA X-12, answered in round 6) |
| JA-013 | CONFIRMED | Unchanged since round 2 (see Final status). Not a content error: the stored `range_sha256` is correct under the project definition (blank lines dropped); the definition was undocumented. Documented in `range-sha256-definition.md` and fixed by a test |
| Round 6 findings (JA r6, EN r6, parity) | see `independent-review-response-r6.md` | Each finding has a status there: FIXED_RENDERER, CANDIDATE, JUSTIFIED or OFFICIAL_ONLY. None is marked VERIFIED_FIXED, because no independent session has re-run after the fixes |
