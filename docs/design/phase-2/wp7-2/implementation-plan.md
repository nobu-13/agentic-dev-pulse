# WP7.2 Implementation Plan

Status: plan. Synthetic only. H-1 UNAPPROVED. WP8 NOT_APPROVED. No push, no main, no PR #19 change, no real network source.

Goal: show that Phase 2 (Kiro pipeline, `2b78fb6`) and Phase 1.1 (`cdfc918`) integrate in an isolated worktree, and prepare pilot readiness evidence, without approving or enabling anything.

## Inputs

- Baseline: `baseline-verification.md` (3228 passed, 1 skipped, 789 subtests; site build 19 pages; astro check 0 errors; vitest 499 passed).
- Interface classification: `dependency-matrix.json` (17 interfaces, all 7 classes used).
- r2 patch: sha256 `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c` (verified against the claim), 10 files, base is the merge of Phase 1.1 `f47d6a6` and `2b78fb6`. The patch is applied only in a throwaway worktree.
- Gaps: `remaining-gap-analysis.md`. Ownership: `file-ownership-matrix.md`.

## Steps

1. WP7.2-0 (this feature): baseline, dependency classification, patch inspection, plan documents.
2. Isolated integration: create a detached worktree outside the repo, merge `cdfc918` with `2b78fb6` there, check `git apply --check` and apply the r2 patch, run the full Python suite with `ADP_FAIL_ON_SKIP=1`, strict evidence guard, `evidence_integrity_check`, site build, astro check, vitest. Compare tree ids with the recorded `1aa23d47...` and `049ac9dd...`. Record results as new evidence; do not alter the repo branch.
3. Adapter design for the `COMPATIBILITY_ADAPTER_REQUIRED` rows (I02, I03, I04, I05, I11): provenance mapping, gate entry point, gate result binding, JA/EN fields. Prototype in the worktree only.
4. Synthetic E2E in the worktree: Kiro dry run through the integrated gate and delivery, output in a temp dir outside the repo.
5. Pilot readiness: update the WP8 checklist status for items that the work above changes (T7, T8, T17). Human items stay NOT_DONE.

## Out of scope

Real transport, real sources, `sources.json` edits, enabling any `kiro-*` source, scheduled task registration, approvals, edits to `data/site-data`, Phase 0/1 evidence, existing ledger entries, `build.yml`, `conftest.py`.

## Stop conditions

Stop and report if any pin must be weakened, if the patch needs `--exclude` or `--reject`, if a real network call would be needed, or if a human decision (I06, I07, I17) blocks the step.
