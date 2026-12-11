# Human approval record

Status: HUMAN_APPROVED (VERIFIED from the GitHub API). Not yet registered: no `human_review` marker, `approval` or `publication` field has been written, `data/` does not exist. Registration waits for the publication state decision (`publication-state-proposal.md`).

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## The approval

| Item | Value | Label |
|---|---|---|
| Approval reference | https://github.com/nobu-13/agentic-dev-pulse/pull/16#issuecomment-7637558439 (issue comment id 7637558439) | VERIFIED |
| Author | GitHub account `nobu-13` (id 297753529), type User, `author_association` OWNER, not posted via a GitHub App | VERIFIED |
| Time | `2026-12-11T22:47:20Z` (2026-12-12 07:47 JST, matching the stated approval date 2026-12-12); `updated_at` equals `created_at`, so not edited | VERIFIED |
| Body SHA-256 | in `approval-comment.json` (the full body is stored there) | VERIFIED |
| Target commit | `cbbaa0a01367e494cf1a5603d8486521b2f5565f` named in the comment, equal to the approval target HEAD of `approval-manifest.json` | VERIFIED |
| Counts | 17 analyzed formal releases, 10 analyzed Tag-only, 7 Metadata-only, 34 total, equal to `approval-manifest.json` | VERIFIED |
| Five decisions | safety REVIEW 13 accepted with warnings kept; all 34 including Tag-only and Metadata-only; JA and EN content of the latest Human Review Package at the commit; AI-DLC first; GA4 and the current Privacy Notice | VERIFIED (text present, `approval-comment.json` checks) |
| Restrictions | no other or modified content, no merge, no deployment, no scheduled task, no gate relaxation | VERIFIED (text present) |

Checks are made by `scripts/approved_content_approval.py` (GET only). The comment names the 34 by commit and counts, not by version list; the version list is fixed by the package at that commit (`approval-manifest.json`).

## Field values derived from the comment

| Field | Value |
|---|---|
| `human_review.reviewed_by`, `record.approval.approved_by` | `nobu-13` |
| `human_review.reviewed_at`, `record.approval.approved_at` | `2026-12-11T22:47:20Z` |
| `record.approval.approval_ref` | the comment URL above |
| `record.publication` | not decided: see `publication-state-proposal.md`; no publication time or deployment reference is invented |

## Limits

- The API proves which account posted the comment and when. It cannot prove which person used the account (UNKNOWN). The sandbox credential the agent uses is the same account. The agent sent no POST, PATCH or DELETE request to issue comments in this task (REPORTED by the agent; the session's command history is the record).
- The agent did not approve anything. It records the approval made in the comment.
