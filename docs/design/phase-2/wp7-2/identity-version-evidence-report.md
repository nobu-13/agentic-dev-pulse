# WP7.2-B Identity, Version, Manifest and Evidence Hardening Report

Status: implemented as tests and small helpers, synthetic only. H-1 UNAPPROVED. WP8 NOT_APPROVED.
Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Identity stability (reuses `kiro_identity`, no change to it)

| Scenario | Result | Label |
|---|---|---|
| Arrival order reversed | same ids | VERIFIED |
| Three batches, growing set | ids of earlier batches unchanged | VERIFIED |
| GUID added in a later batch (same URL) | id unchanged | VERIFIED |
| Same GUID, URL changed in a later batch | existing rule REVIEW `URL_CHANGED_MISMATCH`: new PROVISIONAL id, review pair, first id kept, not merged | VERIFIED |
| Two similar entries with different GUIDs and URLs | queued or kept apart, never auto merged | VERIFIED |
| Corrupted map file | `IdentityMapError MAP_*`, no silent reset | VERIFIED |
| Map content edited without its hash | validation errors | VERIFIED |
| Resume after a stopped collection | ids of the first batch reused | VERIFIED |

Stated limit (VERIFIED by the URL change case): a moved or renamed repository produces a second, provisional id until a human decides SAME. This avoids a wrong merge and costs a duplicate display until the decision. Published ids never change (VERIFIED by `check_transition`).

## 2. Version management

`compare_versions` parses numeric parts as integers, ranks a pre-release below its release, and returns `None` (UNKNOWN) for unparseable input and for two different pre-release labels. `latest_version` returns `None` when any pair is UNKNOWN. A string comparison would rank `v1.9.0` above `v1.10.0`; a test shows the correct order (VERIFIED). Ordering of pre-release labels (`rc` vs `beta`) is UNKNOWN by design.

## 3. Manifest traceability

The Kiro input manifest schema is not changed. `build_trace` writes a separate record (`adp-kiro-collection-trace/v1`) with: run id, source id, requests, pages, scope, `complete`, stop code, resume record, 304 reuse list, pins, manifest sha256, identity map sha256, outcome, counts, `agents_required`, data origin, and its own `trace_sha256`. `verify_trace` refuses: a changed hash, `complete=True` with a stop, a limited scope or a resume record, and `NO_UPDATES` with `complete=False` (all VERIFIED).

## 4. Evidence file handling

`save_trace` is atomic (temp file, fsync, replace), accepts a rerun with identical content, refuses different content for an existing path (`TRACE_EXISTS_DIFFERENT`), refuses a symlink in any path component (`TRACE_PATH_SYMLINK`, target not created), and `load_trace` refuses a tampered file (`TRACE_SHA256`) and a truncated file (`TRACE_CORRUPT`). All VERIFIED. Trace outputs in the tests are written to pytest temp directories outside the repository.

## 5. Phase 1.1 ledger v2

No v2 parser is written here. The Phase 1.1 ledger is not read by this feature (NOT_EXECUTED). The H6 decision stays with a human (UNKNOWN).

## 6. Not done

Real transport, real sources, registry enablement, approvals, `data/site-data`, Phase 0/1 evidence and existing ledger entries are untouched.
