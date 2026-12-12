# WP2b verification summary r2 (after review v1 fixes)

Machine readable version: verification-summary-r2.json. The first summary (verification-summary.json and .md) is unchanged.

- Full suite before the fixes: 1859 passed, 2 skipped, 789 subtests passed, 0 failed.
- Full suite after the fixes: 1876 passed, 2 skipped, 789 subtests passed, 0 failed.
- Guard tests (tests/adp/test_adp_evidence_guard.py): 82 passed.
- Added: phase-1 extended manifest (1346 files, blob shas at c86e76ae), pinned frozen ledger entries, shallow clone warning, GIT_COMMAND_FAILED, stricter structural meta test, warnings instead of silent returns.
- Phase 0 and phase 1 files and past-evidence-manifest.json are unchanged.

This file is not covered by the run it records; it is verified by the guard through the ledger.
