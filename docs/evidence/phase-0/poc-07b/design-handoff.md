# POC-07B Design Handoff to Phase 1

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `e1f4eeb6e4c948963883e9cd370bcb62cce7006d`

Status: **design requirements.** Nothing here is implemented. Complements `docs/evidence/phase-0/poc-05c/design-handoff.md` and `docs/evidence/phase-0/poc-07a/design-handoff.md` and does not change them.

Supporting documents: `filesystem-boundary-report.md`, `persistence-report.md`.

## 1. POC-07B judgment

**CONDITIONAL PASS.**

| Step | Judgment |
|---|---|
| B-1 Runtime Filesystem Audit | CONDITIONAL PASS |
| B-2 Allowed Filesystem Operations | CONDITIONAL PASS |
| B-3 Synthetic Filesystem Boundary | PASS |
| B-4 Path Validation Robustness | PASS (limited to 12 cases) |
| B-5A Persistence Marker | MARKER_CREATED |
| B-5B Persistence Verification | NOT_PERSISTED |

All step results are REPORTED, not re-observed while writing these documents.

## 2. MUST requirements

1. Create a dedicated working directory for each execution unit.
2. Keep working state across multiple Shell calls under the sandbox workspace.
3. Do not rely on persistence of `/tmp` or `/dev/shm`.
4. Do not rely on local persistence between Scheduled Task runs.
5. Use GitHub as the first candidate for external state management.
6. Implement a common module for file operations.
7. Prohibit string prefix matching as a path boundary check.
8. Normalize paths and check containment.
9. Reject symlinks conservatively.
10. Verify the safety of the allowed root and its ancestors.
11. Design a TOCTOU mitigation.
12. Design a hard link mitigation.
13. Implement deterministic regression tests.
14. Do not confuse prompt constraints with technical access control.
15. If verification fails, do not proceed to publication.

## 3. SHOULD requirements

- Use OS-level isolation together with application-level checks.
- Record a history of file operations.

## 4. Rationale

| Requirement | Basis |
|---|---|
| 1 to 3 | B-2: only the sandbox workspace persisted across Shell calls. |
| 4, 5 | B-5B: the marker was not found in a later Scheduled Task run. Cause UNKNOWN. |
| 6 to 8 | B-4: prefix matching had 6 false allows in 12 cases. |
| 9 to 12 | B-4: open issues for Validator C. |
| 13 | INFERENCE: the B-4 case set may be reusable as regression tests. The original cases and validator source are not available, so reproducibility is not established. |
| 14 | B-2: a helper file was written in violation of an explicit instruction. B-3: ordinary OS operations reached the denied area. |
| 15 | Consistent with POC-07A principle 6. |

## 5. Handed over to POC-07E

The following are not examined in POC-07B and move to POC-07E:

- Idempotency of state management on GitHub.
- Concurrent runs.
- Recovery from partial failure.

S3 and DynamoDB are not added at this stage.

## 6. Phase 1 actions for path validation

Phase 1 must:

- Fix the set of validation cases.
- Implement deterministic regression tests.
- Design and verify TOCTOU mitigation.
- Design and verify hard link mitigation.

These are planned work. None has been done.

## 7. Known limits to carry forward

- Host isolation and effective privilege restriction are not proven. The process reported UID 0 and a full capability set. This is not proof of unrestricted privileges on the host.
- The effective mount of `/dev/shm` is UNKNOWN.
- The 12-case B-4 details and validator source are not available and were not reconstructed. Reproducible regression tests from B-4 are therefore not established (UNKNOWN).
- Validator C is not a finished production boundary. Symlink checks on path components and ancestors, TOCTOU, and hard links remain open.
- The B-3 SHA-256 comparison was not an independent check.
- The cause of the B-5B result is UNKNOWN. The two runs are not assumed to share or not share a session.
- GitHub-based external state management is a design candidate. It is not implemented.
- All requirements above are design requirements. None is implemented.
