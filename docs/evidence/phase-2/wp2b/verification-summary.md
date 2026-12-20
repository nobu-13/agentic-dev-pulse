# WP2b verification summary

Machine readable version: verification-summary.json (same directory).

- Start HEAD: c86e76ae1020a2653cb3dc8dc1171b13e9fa7c25
- Baseline full suite: 1794 passed, 2 skipped, 789 subtests passed.
- Full suite before this evidence existed: 1859 passed, 2 skipped, 789 subtests passed, 0 failed.
- Guard tests (tests/adp/test_adp_evidence_guard.py): 65 passed. All negative tests N01 to N24 passed (listed in the JSON file).
- Phase 0 and phase 1 immutability: `git diff --name-status c86e76ae -- docs/evidence/phase-0 docs/evidence/phase-1` is empty. Manifest blob sha 2986fee8b8a764d6155ccaf62b6fb4cbc03aac1b.

This file is not covered by the run it records; it is verified by the guard through the ledger.
