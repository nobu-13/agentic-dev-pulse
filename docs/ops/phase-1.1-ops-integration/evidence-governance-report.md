# OPS integration: Evidence Governance report

## What changed, and in which commit

| Kind | Commit | Content |
|---|---|---|
| Validator code | fe67fd0 | `src/adp/limits.py`: a null `session_cap` no longer means "system max" |
| Validator code | 74efce1 | `src/adp/quality_contract_v2.py`: Layer 1 and Layer 3 completed |
| Tests | 4e687e7, 6c46852, 02c7bf7 | new negative tests, mutation runner (`scripts/ops_integration_mutations.py`) |
| Ledger fixture | e3d9e11 | `tests/fixtures/phase2-ledger-v1/` (byte-exact PR #18 Ledger v1 plus provenance), `tests/test_evidence_integrity.py`, `.gitattributes` (`-text` for the fixture so no line ending conversion) |
| Reports | this directory | new files only |

Validator, ledger fixture and report changes are in separate commits. Phase 0 and Phase 1 evidence, `data/`, the Approval Registry and the Trust Anchor were not changed. The Trust Anchor stays CANDIDATE_UNAPPROVED. The Phase 1.1 evidence ledger was not appended to.

## Ledger v1 fixture

Repo nobu-13/agentic-dev-pulse, PR #18, commit 2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e, path docs/evidence/phase-2/ledger.json, blob SHA 408d50974badbd2330e83a1465d89be8fbe28785, SHA-256 02a52840904567860e97eb621828054d3f63d961e85da5bad84315278d3ffd69, 4018 bytes. Retrieval: local ref pr-18 (from `git fetch origin pull/18/head`), `git show <commit>:<path>`. The file lists repository paths and Git blob SHAs only.

`test_real_phase2_ledger_v1_parses_when_object_is_available` keeps its name and now reads the fixture, checks size, SHA-256 and blob SHA against the recorded provenance, parses it with the v1 parser, and compares it byte for byte with the commit object when `git show` finds it. A missing object does not skip. It was run with `GIT_DIR=/nonexistent` to simulate the absent object and passed. A tamper test shows that an appended byte, a same-size edit and a CRLF conversion each fail the check.

## What separate commits do not protect

Separate commits make a review easier. They do not stop one change from touching a validator and the evidence it judges at the same time, because one author, one branch and one push can contain both, and a reviewer sees them together. A validator change in commit A can make a tampered evidence file in commit B pass. This feature kept them apart by convention only. The only independent protection is the human Human Gate on main.

## Bootstrap problem

The Evidence Integrity validator, its policy and the Trust Anchor are files in the same repository they protect. A change that edits the validator and the data in one pull request is checked by the edited validator unless CI runs the base version of the validator. The Trust Anchor would break this circle, but it is CANDIDATE_UNAPPROVED, and approvals need a human with an effective Human Gate. The Human Gate is not effective yet (see SD-002 in hd-items-and-remaining-findings.md: approvers list empty, no CODEOWNERS, no required checks). Until a human approves the anchor, every integrity result from this repository is a statement by the checked code about itself. This report does not resolve that. It only records it, and it did not touch the Approval Registry.

## Limits of this feature

* The ledger fixture protects the parser test from a missing external object. It is not evidence and is not an approval.
* The mutation runner proves that selected checks are covered by tests. It does not prove the checks are sufficient.
* Cases 7 and 8 have no runtime enforcement at the point where AI roles start (see negative-test-map.md).
