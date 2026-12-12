# Publication State Contract v2: human approval record (closure WP1)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

| Item | Value | Label |
|---|---|---|
| Comment | https://github.com/nobu-13/agentic-dev-pulse/pull/16#issuecomment-7640231883 (id 7640231883) | VERIFIED |
| Author | `nobu-13`, type User, `author_association` OWNER, not via a GitHub App | VERIFIED |
| Time | `2026-12-12T00:37:43Z`, not edited (`updated_at` equals `created_at`) | VERIFIED |
| Body SHA-256 | `contract-approval-comment.json` (`body_sha256`, full body stored) | VERIFIED |
| Content | approves the Publication State Contract based on Option 2; the four facts stay independent; `APPROVED` registration with all markers and integrity checks; deployment evidence independent of the record, no re-approval for unchanged content; the limited Schema, Publication Gate, Loader and Analytics changes; approval integrity must not be weakened | VERIFIED (9 text checks, all true) |
| Scope | the contract only. It does not approve content, merge, deployment or Scheduled Task activation | VERIFIED (text present) |

Checked by `python3 scripts/approved_content_approval.py --contract` (GET only).

This closes the earlier review finding that the contract decision existed only in the session chat (`../contract-change.md`, "Decision", REPORTED at the time). The earlier files are not edited.

The comment is not registered in `docs/approvals/registry.json`: it is not a content approval, and `approval-check` refuses it as a content approval reference (VERIFIED, `test_replaced_approval_reference_is_refused`).

Limit: the API proves the account and the time, not which person used the account.
