# OPS-001 to OPS-013 status

Status: status note, not a formal contract. The A+D run-prompt change (OPS-008) is APPLIED in this PR; the lifecycle design and the Phase A prompts remain PROPOSED. Branch `fix/ops-scheduled-pipeline-integrity`: nothing merged by this work.

| ID | Content | State | Notes |
|---|---|---|---|
| OPS-001 | Release identity for Metadata-only records | Implemented locally | `docs/ops/ops03-contracts.md`. Behavior on real data is NOT_PROVEN (synthetic fixtures and existing records only). |
| OPS-002 | Target repository check (`scheduled-check`, fetch and push URLs) | Implemented locally | `docs/ops/ops03-contracts.md`. Expected `FAILED_REPO_MISMATCH` outside the real repository. |
| OPS-003 | System cap (5) separate from session cap (3), `--scheduled-definition` | Implemented locally | Enforced when the commands carry `--scheduled-definition`. Steps 5, 6 and 7 of the formal `run-prompt.md` now pass it (A+D applied). A Scheduled Task registered from an older prompt text is not changed until a human updates it. |
| OPS-004 | On hold (user report) | On hold, per user report | Day 1: NOT_MEASURED. Day 2: estimated 0.04. No in-repo Evidence. See "Ledger corrections". |
| OPS-005 | Two-axis aggregation contract, controlled `AGG_MALFORMED` errors | Implemented locally | Comparison with real data is NOT_VERIFIABLE. |
| OPS-006 | Phase A verification prompts S01 to S04 | Phase A/B nine runs done (user report); early termination cause UNKNOWN, NOT_REPRODUCED | Per user report, no in-repo Evidence. `phase-a-prompts.md` still says NOT_EXECUTED for prompts S01 to S04 as written; this ledger reflects the user report. See "Ledger corrections". |
| OPS-007 | Run lifecycle design | Design only (PROPOSED) | `run-lifecycle-design.md`, including watcher failure, least privilege, private record store, read/write separation, credential protection, monitoring vs pipeline failure. No implementation. |
| OPS-008 | run-prompt revision (A+D) | APPLIED (A+D only) | `run-prompt-revision-proposal.md`. Steps 5 to 7 of `run-prompt.md` pass `--scheduled-definition`. The other revision items in that document stay PROPOSED and are not applied. |
| OPS-008 (dependency) | PR #19 prompt contract | OPEN, human decision | The formal contract edit makes PR #19 fail `PROMPT_CONTRACT_STALE` after a merge. Options A, B, C and the details are in `phase2-integration-handover.md`. The hotfix branch does not change PR #19 or any evidence. |
| OPS-009 | Integration order OPS, PR #19, PR #18 | Handover written | `docs/ops/phase2-integration-handover.md`. PRs unchanged. Known incompatibility: PR #18 pins the blob SHA of `src/adp/agentic.py` and its Evidence guard conflicts with PR #19. Order: OPS hotfix, PR #19, PR #18 after an integration fix. No simple re-pin. |
| OPS-010 | Persistence of deliverables | Sanitized public copies saved locally. Encrypted backup verified (user report) | This directory. Private audit material is not tracked. Per user report, the encrypted backup was decrypted and integrity-checked on the Mac. No in-repo Evidence. |
| OPS-011 | Residual risk on delegated-safety constraints (user report) | Residual risk recorded, per user report | No further detail in the repository. No in-repo Evidence. |
| OPS-012 | Write-approval conditions, prevention policy (user report) | Prevention policy approved, per user report | No further detail in the repository. No in-repo Evidence. |
| OPS-013 | Gateway Trust Model | Design and local implementation done. Real-environment acceptance NOT done | Local implementation: WP-OPS-05.3 below. No acceptance in a real environment. |
| WP-OPS-05.3 | Trust boundary (`trust-check`, Write Gate, `trust-provenance-verify`) | Implemented locally, not merged | Branch `fix/ops-gateway-trust-boundary`. `docs/ops/trust-boundary.md`. Write Gate stays BLOCKED, the real gateway is NOT_VERIFIABLE. |
| WP-OPS-05.5 | Human Review Package handoff (`handoff-pack`, `handoff-verify`, `handoff-refetch`, `delivery-check`) | Implemented locally, not merged | Same branch. `docs/ops/human-handoff-runbook.md`. Tested on synthetic fixtures only. The 5-minute target is not proven (see the runbook). Integration trial with PR #18 and PR #19: `phase2-integration-handover.md`.

## Ledger corrections

Source of every correction: user-supplied report, WP-OPS-05.5.1; no repository Evidence found. Nothing below was verified from the repository. The columns "Old status" and "New status" are the State column of this table before and after this change.

| ID | Old status | New status | Reason | In-repo Evidence |
|---|---|---|---|---|
| OPS-004 | UNKNOWN (NOT_PROVEN) | On hold. Day 1 NOT_MEASURED. Day 2 estimated 0.04 | User-supplied report, WP-OPS-05.5.1; no repository Evidence found | None. All statements are report only. The 0.04 figure is an estimate, its unit and method are not given. |
| OPS-006 | Prepared, NOT_EXECUTED | Phase A/B nine runs done. Early termination cause UNKNOWN, NOT_REPRODUCED | User-supplied report, WP-OPS-05.5.1; no repository Evidence found | None. The nine runs and the non-reproduction have no run record in the repository. |
| OPS-010 | Sanitized public copies saved locally | Same, plus encrypted backup verified: decrypted and integrity-checked on the Mac | User-supplied report, WP-OPS-05.5.1; no repository Evidence found | None for the backup check. The backup is private and not tracked. |
| OPS-011 | UNKNOWN (NOT_PROVEN) | Residual risk on delegated-safety constraints | User-supplied report, WP-OPS-05.5.1; no repository Evidence found | None. |
| OPS-012 | UNKNOWN (NOT_PROVEN) | Write-approval conditions, prevention policy approved | User-supplied report, WP-OPS-05.5.1; no repository Evidence found | None. The approval itself is not recorded in `docs/approvals/`. |
| OPS-013 | UNKNOWN (NOT_PROVEN) | Gateway Trust Model design and local implementation done. Real-environment acceptance not done | User-supplied report, WP-OPS-05.5.1; no repository Evidence found for the report itself | Partial: the local implementation is in this branch (`docs/ops/trust-boundary.md`, `src/adp/trust.py`). The real gateway stays NOT_VERIFIABLE and the Write Gate stays BLOCKED. |

Consistency note for OPS-006: `phase-a-prompts.md` was not edited and still states `Execution state: NOT_EXECUTED` for prompts S01 to S04 as written. The ledger row follows the user report. The two differ until a human supplies run records.

## Regression test sensitivity check (local, one run)

Scope: a limited check, not a mutation testing program. Each of 20 single reverting changes to the OPS code or to `run-prompt.md` was applied in an isolated temporary worktree and the related tests were run. The worktrees were removed afterwards and no defect was left in the repository.

- 20 changes tried. 19 made at least one test fail. 1 is an equivalent change: the removed plan package type check is also covered downstream, because an invalid package value still ends in exit 2 through the package loader.
- 3 changes were first not detected (missing record commit in the Metadata-only comparison, the row sums and the reason code sum of the aggregation check). Focused tests were added and these 3 are now detected.
- Not detected means only that no test in the selected set failed. It is not a proof that other defects are absent.

## Handoff safety mutation check (local, WP-OPS-05.5.1, one run)

Scope: a limited check, not a mutation testing program. Each of 32 single reverting changes to `handoff_delivery.py`, `handoff.py` and `handoff_refetch.py` was applied in an isolated temporary worktree (removed afterwards). Covered controls: `--base` validation, leading `-` refusal and `--end-of-options`, temp-directory-then-rename extraction, cleanup on failure, `O_NOFOLLOW` and name recheck in `extract_verified`, report update-set equality, per-check recomputation of the overall result, report identity (package, run_id, target_commit), duplicate detection.

- 31 changes make at least one test fail. 5 of them were first not detected (cleanup on `BaseException`, report update id not in the manifest, exact check set, recomputed non-match as human decision, duplicated report update id). Focused tests were added and these 5 are now detected.
- 1 change is an equivalent change: dropping `O_NOFOLLOW`. Files are created with `O_CREAT|O_EXCL` in a fresh private directory, and `O_EXCL` already refuses a symlink at the final component. The flag stays as defence in depth.
- Not detected means only that no test in the selected set failed. It is not a proof that other defects are absent. The per-mutation list is in private audit storage (`mutation-results.txt`).

## Command checks on the working tree (local, WP-OPS-05.5 run)

- Full `pytest`: 2305 passed, 2 skipped before this documentation change (one run).
- `publish-check` PASSED and `approval-check` PASSED.
- `scheduled-check`: FAILED_REPO_MISMATCH for `aidlc.json` and `kiro.json`, kept. The clone origin and push URL are not the tracker repository here. The check was not weakened.
- `run-state-verify --state-root evidence/runs`: PASSED, but no persisted run state exists here, so this is an empty verification (nothing was checked). It is NOT a verification of operational Evidence.
- `trust-check` (read-only, no profile): `trust_state=UNKNOWN_GATEWAY`, `verdict=FAIL_UNKNOWN_GATEWAY` (`PROFILE_MISSING`), `write_gate=BLOCKED`. An unproven gateway is not allowed in the real environment.
- `handoff-pack`, `handoff-verify`, `handoff-refetch` and `delivery-check` ran on synthetic fixtures only, offline. No real handoff archive exists.
- Integration trials with PR #19 and PR #18: see `phase2-integration-handover.md`. Raw logs are in private audit storage.

## Notes

- A human registers, changes and runs Scheduled Tasks. No scheduled setting was changed.
- Whether sub-agent delegation works in a Scheduled Task is UNVERIFIED (`docs/ops/scheduled-tasks/README.md`).
- No push, PR creation or merge was done. WP-OPS-05.3 and WP-OPS-05.5 are local commits on `fix/ops-gateway-trust-boundary` only.
