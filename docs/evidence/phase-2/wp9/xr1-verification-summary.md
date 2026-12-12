# XR-1 verification summary

Checks run on commit 0985c3d. Synthetic data only, no network access to real sources. The change in this commit has no independent review.

- Python: 2398 passed, 1 skipped, 789 subtests passed. The skip is `tests/adp/test_adp_backfill_wp6_evidence.py:76` (input bundles are not committed).
- `ADP_EVIDENCE_STRICT=1` guard tests: 177 passed.
- Site: build succeeded, `astro check` 0 errors, 0 warnings, 0 hints, vitest 27 files and 403 tests passed.
- `docs/evidence/phase-0`, `docs/evidence/phase-1` and `data` have no diff against origin/main.
- origin heads match the FEAT-001 record (origin/main e2aea21). Phase 1.1 status stays UNKNOWN.
- All Kiro entries in `sources.json` are `enabled: false`; no Kiro source has permission evidence.
- Gate wiring grep: no network import in `src/adp/kiro_*.py`; every transport call site runs `acquire` first. PROCESS and PUBLISH are enforced only in `kiro_scope`; `kiro_analysis` and `kiro_view` do not call the gate (see cross-cutting-review.md).
- Mutation testing: 24 hand-made mutants. 22 killed on the first run. The two survivors (kiro_dedupe) were pinned by a new test and then killed. Final 24 of 24, with the limits listed in the JSON file.

Details: `docs/design/phase-2/overnight/cross-cutting-review.md`.
