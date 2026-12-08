# POC-07C-5 Minimum Publication Quality Gate: implementation notes

Base: `origin/poc/07c-c3-filesystem-integrity` @ `5d18fbfb89ea7640868d6c83c8305e7834bab15c` (Draft PR #11, stacked on Draft PR #10; `main` @ `8523e84…` does not contain the C-2/C-3 code).
Working branch: `poc/07c-c5-quality-gate` (local only, not committed, not pushed). Delivery is simulated; nothing was written to GitHub.

## What was added (new files only; no existing file changed)
- `scripts/poc-07c/publication_gate.py`: orchestrator `run_gate()`, `classify_collection()`, `count_new_updates()`, `SimulatedRemote`.
- `tests/poc-07c/test_c5.py`: 25 cases.

## Order (R47)
collection outcome -> C-3 filesystem read + C-2 S1/S2 (one read, `ValidatedSnapshot`) -> content checks -> run_id / base existence checks -> write branch (simulated, bytes from the snapshot) -> re-read: changed paths, SHA-256, and C-2 S1/S2 again on the branch content -> PR only if every check PASSED -> human review and merge.

## States (R45), orchestrator results only
REVIEW_REQUIRED (PR created, human review pending), NO_UPDATES (normal end, no validation, no write, no PR), COLLECTION_FAILED, COLLECTION_PARTIAL, VALIDATION_FAILED (includes inconsistent or malformed input, remote unreadable, post-write mismatch). No schema value was added or changed.

## Information quality (R46)
Stop: collection not complete (any failed source; this PoC has no optional-source notion), Evidence not PRODUCTION, `data.json` fails the POC-04D `update-schema.json` (so `source_url` missing stops), product/category not in the registry, approval/publication/Discussion set by AI, `data.json` `source_url` + `content_sha256` not found together in one Evidence source, run_id mismatch.
Review items (listed in the PR body, no stop): `release_status == unknown`, null version / published_date / updated_date / primary_category, non-empty `unknowns`, non-empty `flagged_claims`, every collector warning string.

## Contract / schema name (compatibility checked)
The contract names `adp-update-record/v1` for `data.json`. POC-04D `update-schema.json` has `schema_version: const "adp-update-record/v1"` and validates with `schema_lite` with no unsupported keyword (case C5-25). The orchestrator maps the contract name to that file (`DATA_SCHEMAS`); contract, schemas and 04D files are unchanged.

## Not done / left to POC-07E
Idempotent re-run of the same run_id, concurrent runs, cleanup or resume of a branch left behind after a failed write (the result reports `branch_written`), main moving after the check, a real GitHub remote (same method set as `SimulatedRemote`), production wiring of the collector outcome (`new_update_count`, `warnings`).
Known limits: `publication_decision` still refuses and is not called. Trusted Anchor not used. The C-3 test seams in `filesystem_integrity.py` remain as before. Changed-path check is exact-set against the snapshot, in the simulation only.
