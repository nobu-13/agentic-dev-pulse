# H1 to H8 Acceptance Matrix (Phase 1.1 integration)

Namespace: this matrix uses the Phase 1.1 integration IDs H1 to H8 (from `docs/ops/phase-2-integration/integration-report.md` at `cdfc918`). They are separate from the WP8 checklist items H1 to H13 in `docs/design/phase-2/wp8-prep/`. Do not mix them. C1 to C8 are the numbered acceptance conditions of `phase2-acceptance-conditions.md`.

Status: measured in a detached worktree of the test merge (`cdfc918` plus Phase 2 `f3417ae`) with the r2 patch. Commit under test: Phase 2 `f3417ae`, Phase 1.1 `cdfc918`; the patch is not committed anywhere. Details: `phase1-1-isolated-integration-report.md`.

## A. Acceptance conditions C1 to C8

| ID | Original text (short) | Command | Result | Evidence | Human approval needed | Residual |
|---|---|---|---|---|---|---|
| C1 | Base is the merge of Phase 1.1 HEAD and 2b78fb6; tree id equals the recorded id, or the patch passes `git apply --check` | merge, `git write-tree`, `git apply --check` | PASS by the second clause. Tree id `8ddb9d58...` differs from the recorded `1aa23d47...` because the base moved | report section 3 | No | The recorded tree ids cannot be reproduced on this base |
| C2 | Applies with `git apply`, no `--exclude`, no `--reject` | `git apply` | PASS, rc 0 | report section 3 | No | Fails on pure 2b78fb6 and on Phase 2 HEAD alone (class A, by design) |
| C3 | Changes no file outside the 10 listed, no approved data, registered evidence, `sources.json` or gate | `git status --short` | PASS: 9 modified, 1 new, all in the list | report section 3 | No | none found |
| C4 | Pins are met by rule: S37 root conftest blob equals `git hash-object conftest.py`; S32 removes only named additions and compares to `4ba23f92...`; no pin deleted | `git hash-object conftest.py`, strict guard tests | PASS: `e85c6632...` equals the pin; 157 pin tests passed | report section 4 | No | Pin by rule means a later `conftest.py` or `build.yml` change repeats C4 and C5 |
| C5 | `ADP_FAIL_ON_SKIP=1` pytest passes, skips only from `ALLOWED_SKIPS` with reasons | `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q` | PASS: 3923 passed, 2 skipped, 789 subtests | report section 4 | No | The preview skip vanishes after `npm ci` (16 passed). The acceptance document counted 1 skip on another head |
| C6 | Scanner counts come from the tree and new scripts are classified | `scan_dir` through `test_adp_wp6_audit.py`, `ls scripts/*.py` | PASS: 73 scripts in the merged tree, 43 on Phase 2 HEAD; tests pass | report section 4 | No | Any new script needs classification |
| C7 | Evidence Integrity passes with the base branch validator and the tree's own; `publish-check` and `approval-check` pass | `evidence_integrity_check.py --base-ref ...`, CLI checks | PARTIAL: tree's own validator PASSED for 3 base refs; `publish-check` and `approval-check` PASSED; base branch validator NOT_EXECUTED (CI job) | report section 4 | No | Base copy validator needs CI |
| C8 | Tried only in a throwaway worktree, never committed or pushed to PR #18 | `git worktree list`, `git ls-remote` | PASS: worktrees removed, no ref created, nothing pushed | report section 2 | No | none |

## B. Phase 1.1 items H1 to H8

| ID | Topic | State at cdfc918 (from the integration report) | State in this run | Human approval needed | Residual |
|---|---|---|---|---|---|
| H1 | `evidence_guard.py` Phase 1.1 rules | Resolved in the patch | Patch applies; `test_adp_evidence_guard_phase11.py` passes on Linux (VERIFIED). macOS case NOT_EXECUTED | No | macOS and Windows not run |
| H2 | `test_adp_technical_evidence_audit.py` conflict | Resolved to the Phase 2 side plus one line | Reproduced: one conflict, resolved to the Phase 2 side, patch applies (VERIFIED) | No | none |
| H3 | `build.yml` fixed values (S32) | Resolved by rule; a human must review the workflow diff | S32 passes (VERIFIED). The workflow diff review is not done | Yes, review of the workflow diff | Needs a human reader |
| H4 | prompt contract fixed values | Resolved (`agentic.py` blob) | `test_adp_wp5_analysis.py` passes in the patched tree (VERIFIED) | No | none |
| H5 | script audit | Resolved, counts re-measured | Counts re-measured, audit tests pass (VERIFIED) | No | Re-measure after any script change |
| H6 | ledger v2 parser | OPEN, human decision | Option A in effect in the patched tree and validators pass. Decision NOT approved | Yes | Evidence guard does not parse v2 |
| H7 | ledger merge rule | Confirmed by validator | Validator PASSED for 3 base refs (VERIFIED) | No | none |
| H8 | Phase 2 browser acceptance | NOT_RUN | NOT_EXECUTED, no browser binary | Yes (browser run and acceptance) | Open |

Status words: H3, H6 and H8 need a human. No row is an approval. H-1 UNAPPROVED. WP8 NOT_APPROVED.
