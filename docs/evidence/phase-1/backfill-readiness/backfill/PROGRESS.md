# Backfill progress

Inventory snapshot sha256: `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`
Snapshot fetched at: 2026-12-11T00:18:42Z
Targets: 34. By status: DONE 34. By tier: DETAILED 16, STANDARD 11, METADATA_ONLY 7.

Completed: v0.1.0, v0.1.1, v0.1.2, v0.1.3, v0.1.4, v0.1.5, v0.1.6, v0.1.7, v0.1.8, v1.0.0, v1.0.1, v2.1.1, v2.1.2, v2.1.3, v2.1.4, v2.1.5, v2.1.6, v2.1.7, v2.10.0, v2.11.0, v2.11.1, v2.11.2, v2.11.3, v2.11.4, v2.11.5, v2.12.0, v2.2.0, v2.3.0, v2.6.18, v2.7.0, v2.8.0, v2.8.1, v2.8.2, v2.9.0
Failed: none
Pending: 0

In flight (prepared, not finished): none
Next targets (required order): none

Resume: `python3 scripts/backfill_batch.py prepare` starts the next batch of at most 3 versions; `integrate` and `finish` continue the latest batch (add `--batch N` or `--version V` to choose). Completed versions are never prepared again. Every target is DONE: nothing is left to resume.

Notes:
- v2.10.0 pilot result: NOT_REUSED. It was written under older instructions (before the verbatim, own-wording and ja/en rules), so the version is analyzed again in its turn.
- Metadata-only versions (v0.1.0 to v0.1.6) get no AI analysis: facts candidates from `metadata --record-state`, gate_check PASS, publishable false, human approval NOT_GRANTED.
- v2.12.0 was finished in WP4 (one Integration revision); its evidence is under docs/evidence/phase-1/backfill-readiness/wp4-rev1.
- Credits are NOT_MEASURED unless the platform reports them. No candidate is published and HUMAN_APPROVED is never set.

| version | classification | tier | status | batch | reason |
|---|---|---|---|---|---|
| v0.1.0 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.1 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.2 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.3 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.4 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.5 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.6 | FORMAL_RELEASE | METADATA_ONLY | DONE | - | - |
| v0.1.7 | FORMAL_RELEASE | DETAILED | DONE | 6 | - |
| v0.1.8 | FORMAL_RELEASE | DETAILED | DONE | 5 | - |
| v1.0.0 | FORMAL_RELEASE | DETAILED | DONE | 5 | - |
| v1.0.1 | FORMAL_RELEASE | STANDARD | DONE | 5 | - |
| v2.1.1 | TAG_ONLY_FORMAL_CANDIDATE | DETAILED | DONE | 9 | - |
| v2.1.2 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 9 | - |
| v2.1.3 | TAG_ONLY_FORMAL_CANDIDATE | DETAILED | DONE | 8 | - |
| v2.1.4 | TAG_ONLY_FORMAL_CANDIDATE | DETAILED | DONE | 8 | - |
| v2.1.5 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 8 | - |
| v2.1.6 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 7 | - |
| v2.1.7 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 7 | - |
| v2.10.0 | FORMAL_RELEASE | STANDARD | DONE | 3 | - |
| v2.11.0 | FORMAL_RELEASE | DETAILED | DONE | 2 | - |
| v2.11.1 | FORMAL_RELEASE | DETAILED | DONE | 2 | - |
| v2.11.2 | FORMAL_RELEASE | DETAILED | DONE | 2 | - |
| v2.11.3 | FORMAL_RELEASE | DETAILED | DONE | 1 | - |
| v2.11.4 | FORMAL_RELEASE | DETAILED | DONE | 1 | - |
| v2.11.5 | FORMAL_RELEASE | DETAILED | DONE | 1 | - |
| v2.12.0 | FORMAL_RELEASE | DETAILED | DONE | - | - |
| v2.2.0 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 7 | - |
| v2.3.0 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 6 | - |
| v2.6.18 | TAG_ONLY_FORMAL_CANDIDATE | STANDARD | DONE | 6 | - |
| v2.7.0 | FORMAL_RELEASE | DETAILED | DONE | 4 | - |
| v2.8.0 | FORMAL_RELEASE | DETAILED | DONE | 4 | - |
| v2.8.1 | FORMAL_RELEASE | STANDARD | DONE | 4 | - |
| v2.8.2 | FORMAL_RELEASE | STANDARD | DONE | 3 | - |
| v2.9.0 | FORMAL_RELEASE | DETAILED | DONE | 3 | - |

## History of failed or revised versions

- v2.11.3 FAILED (batch 1): INTEGRATION_PREPARE_REFUSED (A and B disagree with the bundle or are invalid): - A: url: http://` in $.quick_summary[0].text.ja (scheme http is not https)   - A: url: https://` in $.quick_summary[0].t. Recovery: agent A revision 1 (status now FINISHED).
- v2.11.3 agent revisions (validator feedback, in place): A r1, B r1.
- v2.3.0 FAILED (batch 6): COLLECTION_FAILED (source terms, access or platform limit): rc=2 analyze-prepare failed: not a NEW/CONTENT_UPDATE candidate: aidlc-release-v2.3.0. Recovery: update id of a Tag-only version is aidlc-tag-<v> (was aidlc-release-<v>); collection itself was healthy (status now FINISHED).
- v2.6.18 FAILED (batch 6): COLLECTION_FAILED (source terms, access or platform limit): rc=2 analyze-prepare failed: not a NEW/CONTENT_UPDATE candidate: aidlc-release-v2.6.18. Recovery: update id of a Tag-only version is aidlc-tag-<v> (was aidlc-release-<v>); collection itself was healthy (status now FINISHED).

## Instructions sha256 used per role

Current docs/ops/agentic-analysis-instructions.md: `e77c86c9da5e`. The manifest holds the full sha256 values. Revisions in `-` = none. A role not run yet shows `-`. A version must use one sha for A, B and Integration; a revision of a role is listed after the role.

| version | A | B | Integration | revisions | mix |
|---|---|---|---|---|---|
| v0.1.7 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v0.1.8 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v1.0.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v1.0.1 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.1 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.2 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.3 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.4 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.5 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.6 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.1.7 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.10.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.11.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.11.1 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.11.2 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.11.3 | 95de5d2281ba | 95de5d2281ba | e77c86c9da5e | - | ACCEPTED |
| v2.11.4 | 95de5d2281ba | 95de5d2281ba | 95de5d2281ba | - | no |
| v2.11.5 | 95de5d2281ba | 95de5d2281ba | 95de5d2281ba | - | no |
| v2.12.0 | 43f0d17ef407 | 43f0d17ef407 | 43f0d17ef407 | INTEGRATION_REV1 `95de5d2281ba` | no |
| v2.2.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.3.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.6.18 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.7.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.8.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.8.1 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.8.2 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |
| v2.9.0 | e77c86c9da5e | e77c86c9da5e | e77c86c9da5e | - | no |

Instruction revisions since 8fe8137: `665828375454` = 8fe8137 (baseline); `43f0d17ef407` = 981d5f5 (WP3 rules 10 to 13 (own wording, reference units, MINOR reason, ja/en parity)); `95de5d2281ba` = 5c47282 (rule 9: agent-check VERBATIM_RUN_OVER_QUOTE_LIMIT warning hint); `e77c86c9da5e` = d42393c (rule 5: scheme strings in code spans count as URLs (hint for an existing check)).
