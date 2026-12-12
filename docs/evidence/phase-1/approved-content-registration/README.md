# Approved content registration and pre-launch verification

The 34 candidates approved by the project owner in [PR #16 comment 7637558439](https://github.com/nobu-13/agentic-dev-pulse/pull/16#issuecomment-7637558439) are registered in `data/` as `review_status: APPROVED` under publication contract v2. Not merged, not deployed. Start: `final-report.md`.

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

| File | Content |
|---|---|
| `final-report.md` | the 23 report items, GO / NO-GO |
| `human-approval-record.md` | the approval, the field values derived from it, limits |
| `approval-comment.json` | the comment as read from the API, checks, body hash |
| `approval-manifest.json` | the 34 records bound to `cbbaa0a` (Record Hash, Review Digest, version, commit, re-review, STALE) |
| `publication-state-proposal.md` | the earlier stop for a decision (superseded) |
| `contract-change.md` | decision, state transitions, changed files, schema and gate difference, digest effect |
| `registration-results.json` | per record: before and after digests, `approved_review_digest`, changed fields, proofs, record-level Quality Gate |
| `publication-gate-results.json` | `publish-check`, approval-set check, counts, safety findings, 21 negative cases |
| `pre-launch-delta.json` | AI-DLC Releases and tags against the 34 and the last snapshot |
| `production-build-results.json`, `production-build-results.md` | official build checks |
| `browser-acceptance.md`, `browser-acceptance-results.json`, `browser-viewports-existing.txt` | real-browser checks |
| `regression-results.md` | test suites, changed assertions, evidence checks |
| `independent-review.md`, `independent-review-raw.md` | the separate agent's review and its handling |
| `state.json` | task state |
| `artifact-sha256.txt` | SHA-256 of every file above, checked by `tests/adp/test_adp_approved_content_registration.py` |

Scripts (one-off, deterministic where offline): `scripts/approved_content_bind.py`, `approved_content_approval.py`, `approved_content_delta.py`, `approved_content_register.py`, `approved_content_gate_verify.py`, `approved_content_build_verify.py`; browser: `site/tests/browser/approved-acceptance.playwright.mjs`. The registration script cannot approve, select or skip a record and has no input for future records.
