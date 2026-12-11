# WP2: Reproducible Input Manifest (adp-input-manifest/v1)

Status: IMPLEMENTED. Evidence labels: VERIFIED (executed here), INFERENCE, NOT_EXECUTED.

## Why

An Input Bundle holds CHANGELOG line excerpts, so it lives in a temp workspace and is never committed. When that workspace is gone, the Agent A, B and Integration outputs lose the input they are bound to (`input_sha256`). WP1 showed the bundles can be rebuilt, but only with values read from committed evidence and an old generator for 10 versions. The manifest turns that into a persisted, text-free recipe.

## What the manifest holds (`schemas/adp-input-manifest.schema.json`, `src/adp/input_manifest.py`)

| Requirement | Field |
|---|---|
| version, Source ID | `identity.version`, `identity.update_id`, `identity.source_id` |
| fixed Commit SHA, file path, Blob SHA | `analysis_target.changelog.commit_sha`, `.path`, `.blob_sha` (plus `raw_file_sha256`, `content_sha256`) |
| extraction range, section hash | `analysis_target.changelog.extraction` (`section_range`, `analyzed_range`, `section_sha256` = `pinning.range_sha256`, `analyzed_range_sha256`, `inventory_section_sha256` = the backfill snapshot hash) |
| bundle generator version, schema version | `generator` (`version`, `fingerprint_sha256` of the source of every generator function and its constants, `input_schema`, `prompt_version`, `limits`) |
| normalization and serialization conditions | `serialization` (canonical JSON, LF folding, `normalize_text`, line numbering, hash definitions) |
| runtime metadata | `original_fetch.fetched_at` (original, never rewritten) and `bundle_inputs.transport` (original HTTP status and list page response hash) |
| Input Bundle Hash | `input_bundle_sha256` |
| Agent A/B output hashes, Integration input and output hashes | `outputs.*` (set by `manifest-bind`, checked by `manifest-verify --dual-out`) |

Also stored: the public release or tag metadata the bundle embeds (`bundle_inputs.candidate`, content hash is a metadata hash, not a Release Notes body hash), the plan decision, the collection block and the input budget (`max_input_chars`, which the bundle itself does not record).

## Rules kept

- Original fetch metadata (`original_fetch`, `transport`) is separate from rebuild metadata. A rebuild returns a report with its own `rebuilt_at` and fetch status; it never writes a fetch time into the manifest or the bundle.
- Transport response hashes (`bundle_inputs.transport.transport_response_sha256`) are kept apart from analysis target hashes (blob SHA, section hashes, release metadata hash). The list page response also covers Release Notes bodies (out of licence), so the hash is carried only because the bundle format embeds it and is never an input identifier.
- No CHANGELOG text, API response or credential is stored (test `test_manifest_holds_no_changelog_text_response_or_credential`).
- `build_manifest` issues a manifest only if the generator, fed with the manifest values alone, reproduces the bundle hash. Otherwise `NOT_REPRODUCIBLE`. There is no search over inputs.
- `rebuild_bundle` checks in order: schema, self hashes (`MANIFEST_TAMPERED`), generator (`GENERATOR_VERSION_MISMATCH`), the Contents API read at the pinned commit with mandatory blob SHA, `COMMIT_MISMATCH`, `BLOB_SHA_MISMATCH`, `EXTRACTION_RANGE_MISMATCH`, `SECTION_HASH_MISMATCH`, then `INPUT_BUNDLE_HASH_MISMATCH`. The self hashes detect naive edits and are not a signature: a resealed edit is still stopped by the official source and the bundle hash.
- Output bindings: `verify_bindings` re-reads the bundle, the A and B outputs, rebuilds the Integration input from them and compares every hash (`OUTPUT_HASH_MISMATCH`, `INTEGRATION_INPUT_HASH_MISMATCH`, `INTEGRATION_GENERATOR_MISMATCH`).
- No existing hash check was relaxed. `dual-ingest --input-manifest-dir DIR` and `backfill-complete --input-manifest-dir DIR` add a requirement (a verified, output-bound manifest per update). Without the option the old behaviour is unchanged (1543 earlier tests still pass). New analyses (FEAT-003, FEAT-004) are to pass the option.

## CLI

`manifest-build` (read the pinned file, write the manifest), `manifest-bind` (record the output hashes of a dual run), `manifest-verify [--dual-out DIR]` (offline), `manifest-rebuild` (rebuild the bundle from manifest and official source, write a report).

## Survey of the 27 restored bundles (VERIFIED, `manifest-build-survey.json`)

Using the bundles restored in WP1 and the per-version input budget of the ingest-readiness evidence: `manifest-build` succeeds for the 17 versions the current generator reproduces and is refused (`NOT_REPRODUCIBLE`) for the 10 Tag-only versions (v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18), which need the generator of `bb8b9dd^`. The manifest does not hide this: its `generator.fingerprint_sha256` is the current one only. INFERENCE for FEAT-003: Tag-only versions cannot get a manifest from this code without versioned generator dispatch (not implemented, out of scope); they need a new bundle and a new A/B analysis, or an explicit decision.

## Limits

Supplement files are not supported (`UNSUPPORTED_BUNDLE`). The manifest proves the bundle can be rebuilt, not that the A/B outputs were independent. A change to `SEMANTIC_CHECKLIST` or `REQUIREMENTS` changes the Integration input hash and needs a new Integration run (reported as `INTEGRATION_GENERATOR_MISMATCH`).
