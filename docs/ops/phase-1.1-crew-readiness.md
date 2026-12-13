# Phase 1.1 Crew Readiness Closure

## WP0 Baseline

- HEAD: a3b357b on feat/phase1.1-content-quality-hardening (PR #19). CI runs 49114967892 and 49114970183 succeeded (verified by the orchestrator).
- `ADP_FAIL_ON_SKIP=1 python3 -m pytest -q`: 2241 passed, 1 skipped, 789 subtests passed.
  - The skip is `tests/adp/test_adp_backfill_wp6_evidence.py:76` (private input bundles are not in the public repository). It is not counted as a pass. The test needs the private audit inputs to run.
- `cd site && npm test`: 38 files, 567 tests passed.
- `npx astro check`: 0 errors, 0 warnings, 0 hints (run with `ASTRO_TELEMETRY_DISABLED=1`; telemetry store writes fail in the sandbox otherwise).
- `npm run build`: complete, 19 pages built (the planner context quoted 83; this build reports 19).
- No code changes in WP0.

## WP1 Revision provenance

Gap: a hand-edited candidate carried the current prompt contract stamp and a recomputed `output_sha256`, and only the `content_revision` edit marker set it apart. Nothing recorded who produced it or whether anyone else checked it, so stamp plus digest could be misread as independent verification.

Change (extends `src/adp/revision_contract.py`; no new schema, `adp-revision/1` gets three fields):

- `content_revision.generation_path` on the candidate: `HAND_EDITED` (default) or `AGENT_GENERATED`. A record without the field is treated as `HAND_EDITED`.
- `independent_verification` on the revision document: `state` NONE/PENDING/VERIFIED, `by`, `verified_artifact_sha256`. `generate_revision` always writes NONE. VERIFIED counts only with a named verifier and the hash of this exact artifact.
- `provenance_class` on the revision document, recomputed by `classify_provenance`: `hand_edited_unverified`, `hand_edited_verified`, `agent_generated_unverified`, `agent_generated_verified`, or `unclassified` (no `content_revision`).
- `verify_revision` now also rejects: `GENERATION_PATH_FORGED` (claims AGENT_GENERATED while `revised_output_sha256` differs from `base_output_sha256`), `GENERATION_PATH_INVALID`, `GENERATION_PATH_MISMATCH`, `PROVENANCE_CLASS_MISMATCH`, `CONTENT_REVISION_MISSING`, `INDEPENDENT_VERIFICATION_INVALID`. Existing checks cover a modified artifact (`ARTIFACT_HASH_MISMATCH`), a foreign or stale gate result (`GATE_RESULT_NOT_FOR_ARTIFACT`) and a reused or embedded approval (`APPROVAL_STATE_INVALID`, `approval_covers`).
- The Quality Gate and its ruleset hash are unchanged.

Tests (`tests/adp/test_adp_revision_contract.py`): one negative test per case above. Each new check was removed in turn and a test failed every time (forged path, missing content_revision, verification artifact binding, path mismatch, gate binding, artifact hash, approval state).

Candidates: the 27 files under `docs/ops/phase-1.1-revision-candidates/` were regenerated with `scripts/phase1_1_revision_candidates.py` (output compared byte for byte by `test_candidates_regenerate_identically`). The diff is the three new fields plus the resulting hash changes. Classification result: 27 of 27 `hand_edited_unverified`, none independently generated or verified. Approved data under `data/` and registered evidence are unchanged.

Verification: `ADP_FAIL_ON_SKIP=1 python3 -m pytest -q` 2250 passed, 1 skipped (same private-input skip as WP0); `PYTHONPATH=src python3 -m adp.cli publish-check --dir data` PASSED.
