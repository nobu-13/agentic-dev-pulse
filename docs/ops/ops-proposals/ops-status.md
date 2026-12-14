# OPS-001 to OPS-010 status

Status: PROPOSED (status note, not a formal contract). Branch `fix/ops-scheduled-pipeline-integrity`: local commits only, nothing pushed.

| ID | Content | State | Notes |
|---|---|---|---|
| OPS-001 | Release identity for Metadata-only records | Implemented locally | `docs/ops/ops03-contracts.md`. Behavior on real data is NOT_PROVEN (synthetic fixtures and existing records only). |
| OPS-002 | Target repository check (`scheduled-check`, fetch and push URLs) | Implemented locally | `docs/ops/ops03-contracts.md`. Expected `FAILED_REPO_MISMATCH` outside the real repository. |
| OPS-003 | System cap (5) separate from session cap (3), `--scheduled-definition` | Implemented locally | Enforced only when the commands carry `--scheduled-definition`. The formal `run-prompt.md` does not yet, so scheduled runs are not code-enforced to 3 until a human applies `run-prompt-revision-proposal.md`. |
| OPS-004 | Not described in the repository | UNKNOWN | NOT_PROVEN. |
| OPS-005 | Two-axis aggregation contract, controlled `AGG_MALFORMED` errors | Implemented locally | Comparison with real data is NOT_VERIFIABLE. |
| OPS-006 | Phase A verification prompts S01 to S04 | Prepared, NOT_EXECUTED | `phase-a-prompts.md`. A human registers and runs them. |
| OPS-007 | Run lifecycle design | Design only (PROPOSED) | `run-lifecycle-design.md`, including watcher failure, least privilege, private record store, read/write separation, credential protection, monitoring vs pipeline failure. No implementation. |
| OPS-008 | run-prompt revision (A+D) | Proposal only (PROPOSED) | `run-prompt-revision-proposal.md`. Not applied. |
| OPS-009 | Integration order OPS, PR #19, PR #18 | Handover written | `docs/ops/phase2-integration-handover.md`. PRs unchanged. |
| OPS-010 | Persistence of deliverables | Sanitized public copies saved locally | This directory. Private audit material is not tracked. |

## Notes

- A human registers, changes and runs Scheduled Tasks. No scheduled setting was changed.
- Whether sub-agent delegation works in a Scheduled Task is UNVERIFIED (`docs/ops/scheduled-tasks/README.md`).
- No push, PR creation or merge was done.
