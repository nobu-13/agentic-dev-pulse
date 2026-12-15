# OPS integration: HD items and Remaining Finding Matrix

Rule used throughout: nothing is marked CLOSED. CLOSED needs an independent verification that this feature did not and could not perform. Where no source material exists in the repository, the finding is NOT_EXECUTED.

## HD-V2-ADOPTION (src/adp/quality_contract_v2.py)

Approved structure checked against the code before this feature:

| Layer | Approved content | State before | State now (commit 74efce1) |
|---|---|---|---|
| 1 Mandatory safety gate | CRITICAL 0, unresolved HIGH 0, safety MEDIUM 0, major semantic mismatch 0, Quality Gate BLOCK 0, Evidence Integrity violations 0 | CRITICAL, HIGH, open safety MEDIUM and fabricated analysis only. Semantic mismatch, Quality Gate BLOCK and Evidence Integrity violations were missing | all six forced FAIL conditions. The three new ones are counters (`semantic_mismatches`, `quality_gate_blocks`, `evidence_integrity_violations`), default 0, malformed values raise ValueError |
| 2 Independent acceptance | reached only without a Layer 1 hit | as approved | unchanged |
| 3 Continuous improvement | old 95 / new 90 targets | only the 95 target | both reported (`score_target` 95, `new_score_target` 90); neither changes the verdict |

`ADOPTION["approved"]` stays False: adoption needs a human approval recorded in the Ledger, which this feature does not provide. Results stay `reference_only`.

Negative tests: `tests/adp/test_quality_contract_v2.py` (end of file) show that CRITICAL, HIGH and safety MEDIUM findings force FAIL at score 100 in every rubric with both Layer 3 goals met, that each added Layer 1 counter forces FAIL at a perfect score, and that malformed counters are refused. Mutations M19 and M20 are killed.

## HD-MO-SCHEMA

Existing schema first: `schemas/metadata-only-record.schema.json` (`adp-metadata-only-record/v1`, `additionalProperties: false`, semantic rules in `adp.metadata_only`) is used as is. No schema was added or changed. No further source material for this item exists in the repository.

## HD-CVE-SOURCE (CVE-2026-111497)

Only source read: the follow-up CHANGELOG pinned by the stored v2.11.3 record, `awslabs/aidlc-workflows` commit a8721be3631e6a254cf524ea57e5932aa56b4149, path CHANGELOG.md, blob d23f72d39716902a3e41dd64ff4321fbe9ad1732 (size 731773, fetched with `gh api repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=<commit>`; the blob SHA was recomputed locally and matches). Status: EXECUTED for this one source, no other source was read.

What that CHANGELOG states (line 16): the native `aidlc` is built with Bun 1.4.4, which the CHANGELOG says fixes CVE-2026-111497 in Bun's bundled Brotli decoder; a native `aidlc` 2.11.2 or earlier has the affected decoder built in; the stated remedy is `aidlc update` and, for pinned projects, `aidlc config --pin 2.11.3`. These are the CHANGELOG's statements. This feature did not verify the CVE itself, its severity or any exploitation claim, and does not repeat the CHANGELOG's exploitation wording as a fact.

Consequence recorded, not acted on: the published v2.8.1 item (`data/site-data/updates/aidlc-release-v2.8.1.json`) still names `install.sh --version 2.8.1` as an upgrade path without this caveat. `data/` is frozen here, so nothing was changed. This feature recommends no install of an old version. A correction belongs in a reviewed candidate (the r6 and r7 candidates already carry the caveat) and a human decision.

## HD-NA008-RULE

Remains provisional. No rule text or decision was found in the repository; NA-008 appears only as a finding id in the v2.7.0 revision candidates. Nothing was changed.

## Remaining Finding Matrix

| Finding | Source material found | Status here | Reason |
|---|---|---|---|
| SA-002 | closure-revision-candidates/aidlc-release-v1.0.0/revision.json and the r2 candidate | FIXED_IN_CANDIDATE, unverified | candidate wording exists, unpublished, no independent verification. Counts as an open safety MEDIUM trigger for Layer 1 |
| SC-010 | closure-revision-candidates/aidlc-release-v2.11.1/revision.json, r2 candidate | FIXED_IN_CANDIDATE, unverified | same |
| SC-014 | closure-revision-candidates/aidlc-release-v2.11.4/revision.json | FIXED_IN_CANDIDATE, unverified | same |
| SC-036 | closure-revision-candidates/aidlc-tag-v2.1.4/revision.json | FIXED_IN_CANDIDATE, unverified | same |
| A-017 | handoff/phase-1.1-crew open-findings.json (status NEEDS_INDEPENDENT), v1.0.0 revision residual SA-001 | OPEN | status in source is NEEDS_INDEPENDENT; no independent review was run |
| B-004 | open-findings.json (HANDED_OFF_KIRO_CREW, needs_source_decision true), phase-2-ready/source-coverage | OPEN | README and release body caveats need a human source decision that is not in the repository |
| A-019 | open-findings.json (DEFERRED to site rendering) | DEFERRED | not a Crew item; no source change possible here |
| NA-013 | the five r2 metadata-only candidates carry `finding_ids` NA-013 and a pinned `follow_up_changelog` | FIXED_IN_CANDIDATE, unverified | candidates are CANDIDATE_UNAPPROVED; the follow-up CHANGELOG pins were not re-fetched here |
| SA-008 | only in the private audit record (a LOW residual) | NOT_EXECUTED | no public source material; private data is not cited or committed |
| ND-001, ND-002, ND-003, ND-007 | none in the repository or the audit folder | NOT_EXECUTED | no source material |
| SD-002 | only in the private audit record (Human Gate not effective) | OPEN | governance finding, outside code. Approvers, CODEOWNERS and required checks are human settings; the Approval Registry and Trust Anchor were not touched |

No safety MEDIUM was relabeled. No finding was moved to CLOSED.
