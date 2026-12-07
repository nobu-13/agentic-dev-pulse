# POC-07A Risk Acceptance Record

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `3963e9c2e95d56c42ff26e0897861c2bbbd72b85`

Status: record of decisions reported by the repository owner. Labels (VERIFIED / REPORTED / INFERENCE / UNKNOWN) follow `human-gate-verification-report.md`.

## 1. Accepted risks (REPORTED: accepted by the repository owner)

| ID | Accepted risk | Basis |
|---|---|---|
| RA-1 | The "require approval of the most recent push" (separate pusher and approver) requirement is disabled on the production Ruleset 28970322. | With it enabled, an approved PR stayed `blocked`; disabling it gave `clean` (INFERENCE, strong). Needed for solo-development usability. |
| RA-2 | An approved PR can be merged by the Agent through the REST API. | Observed in POC-07A-4g (HTTP 200). |
| RA-3 | GitHub-visible identity alone cannot distinguish a human operation from an Agent operation. | PR #7: `merged_by` was `nobu-13` for an Agent-initiated merge. |

## 2. Operating constraint

The production implementation must not give the Agent any merge logic. Approval and merge are done by a human.

This is an **operational constraint, not a technical separation of merge permission.** The credentials in use can technically merge (UNKNOWN which credential).

## 3. Not accepted (open issues)

These are not treated as accepted risk.

1. Actual API authentication path (UNKNOWN).
2. Least-privilege permissions.
3. Exact cause of the Ruleset-change rejection (4e).
4. Exact cause of the direct-write rejection (4c).
5. Exact cause of the unapproved-merge rejection (4d).
6. Re-test of unapproved-merge rejection under the final Ruleset configuration.

## 4. Consequences

- RA-1 weakens the guard against a single actor both pushing and approving. Under RA-3, the Ruleset cannot be shown to enforce human review of Agent-authored changes (INFERENCE).
- Production safety is **not** claimed to be fully proven.
- Accepted risks (section 1) are decisions by the owner. Open issues (section 3) are unresolved and are not covered by that acceptance.
