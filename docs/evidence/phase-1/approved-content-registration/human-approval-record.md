# Human approval record (DRAFT, identity fields pending)

Status: PENDING_APPROVER_IDENTITY. No `human_review` marker, `approval` or `publication` field has been written to any record. `data/` does not exist yet.

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## What was stated (REPORTED)

Source: the task instruction given to the agent in the Kiro Web session (chat message, not a GitHub artifact). The project owner ("プロジェクト責任者") states that on 2026-12-12 they explicitly approved:

1. Accepting the 13 safety REVIEW items with their warnings kept.
2. Publishing all 34 candidates, including Tag-only and Metadata-only.
3. After reading the EN and JA articles of the latest Human Review Package, all 34 candidates as publication targets.
4. Publishing AI-DLC first.
5. Using GA4 and the Privacy Notice text.

Scope stated by the owner: only the latest Human Review Package at HEAD `cbbaa0a01367e494cf1a5603d8486521b2f5565f` and its Record Hashes and Review Digests. The 34 bound records are listed in `approval-manifest.json` (VERIFIED: 34 of 34 bound, 0 mismatches).

The agent did not approve anything. The agent records the owner's statement.

## What the existing approval contract requires

From `docs/ops/publication-boundary.md`, `docs/ops/publication-runbook.md` (step 3), `review-package/index.md` ("How a human records an approval") and `schemas/update-record-v2.schema.json`:

| Field | Required content | Available now |
|---|---|---|
| `human_review.reviewed_by` | a named human | UNKNOWN: the instruction names a role, not a person |
| `human_review.reviewed_at` | approval time | UNKNOWN: only the date 2026-12-12 is stated, no time and no time zone |
| `record.approval.approved_by` | named approver | UNKNOWN |
| `record.approval.approved_at` | approval time | UNKNOWN |
| `record.approval.approval_ref` | reference to the approval | UNKNOWN: no PR comment, review or issue on PR #16 (VERIFIED: 0 comments, 0 reviews, 0 review comments at 2026-12-11T22:3xZ) |
| `record.publication.published_at`, `deployment_ref` | schema-required once `review_status` is `PUBLISHED` | UNKNOWN: no deployment exists; the value to use before deployment is a human decision |

The owner instructed: identity and exact time follow the existing contract, and if they cannot be confirmed, ask; do not guess. They could not be confirmed, so registration (WP2) has not started.

Observation (VERIFIED): the GitHub credential of this sandbox is the account `nobu-13`, the repository owner. That shows who owns the token the agent uses, not who approved. It is not used as approval identity.
