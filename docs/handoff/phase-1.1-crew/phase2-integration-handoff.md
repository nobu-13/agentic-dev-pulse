# Phase 2 integration handoff

Source of truth: `docs/ops/phase-2-integration/integration-report.md`. Summary for the Crew and the human reviewer.

| Item | State |
|---|---|
| Current patch | `docs/ops/phase-2-integration/phase2-integration-r3-r8-combined-r2.patch.txt` (10 files). It replaces the combined patch below for Phase 1.1 HEAD `f47d6a6` and later, because the earlier one no longer passes the pinned tests (root `conftest.py` pin, `build.yml` pin, script count). Acceptance conditions: `docs/ops/phase-2-integration/phase2-acceptance-conditions.md` |
| Earlier combined patch | `docs/ops/phase-2-integration/phase2-integration-r3-r8-combined.patch.txt` (10 files, sha256 `0147c3ea...`), applies cleanly to merge(`7bc73b5`, `2b78fb6`) with the `technical_evidence_audit` conflict resolved to the Phase 2 side |
| Linux trial | 3702 pytest collected, 0 failed, 2 exempt skips; vitest 685 passed (41 files); astro check 0 errors; build 19 pages; evidence-integrity PASSED for base `e2aea21` and `2b78fb6` |
| H1 to H5, H7 | Resolved or confirmed in the report |
| H6 ledger v2 parser | OPEN. Recommendation: option A (single v2 parser in `evidence_integrity`). Design: `docs/ops/phase-2-integration/h6-ledger-v2-analyzer-design.md`. Human decision |
| H8 browser acceptance | NOT_RUN (no browser binary in the sandbox). Plan: `browser-acceptance-plan.md` in this directory |
| Not run | `npm ci` on the merged tree, GitHub CI, macOS and Windows, other Python versions |
| Push | Nothing was pushed. PR #18 and `origin/feat/phase2-kiro-information-pipeline` (at `2b78fb6`) are unchanged |

Order of work: (1) human decides H6 and D-004, (2) apply the patch in a throwaway worktree, (3) run `browser-acceptance-plan.md` on that tree, (4) report results as a new task. The Crew must not push to PR #18.
