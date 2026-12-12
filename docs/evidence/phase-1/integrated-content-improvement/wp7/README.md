# WP7: reproducibility of the 34 revised candidates

Files: `offline-verification.json` (deterministic, evaluation time 2026-12-11T12:00:00Z, rerun with `python3 scripts/integrated_wp7_verify.py --check`) and `live-rebuild.json` (executed 2026-12-11T13:29:07Z with `--live`). Generated summary; the per-candidate values are in the JSON files and in `../review-package/`.

## Checks per candidate (VERIFIED)

| Check | Candidates passing |
|---|---|
| `agent_outputs_bound` | 27 of 27 |
| `all_changes_logged` | 34 of 34 |
| `base_is_formally_ingested_record` | 34 of 34 |
| `base_output_hash_kept` | 27 of 27 |
| `bundle_generator_current` | 27 of 27 |
| `changelog_blob_consistent` | 27 of 27 |
| `content_hash_recomputed` | 7 of 7 |
| `contract_valid` | 7 of 7 |
| `dual_provenance_unchanged` | 27 of 27 |
| `edited_not_new_analysis` | 34 of 34 |
| `fixed_commit_consistent` | 34 of 34 |
| `input_bundle_hash_chain` | 27 of 27 |
| `integration_input_bound` | 27 of 27 |
| `manifest_verifies` | 27 of 27 |
| `metadata_only_gate_clean` | 7 of 7 |
| `publication_gate_refuses` | 34 of 34 |
| `quality_gate_no_block` | 27 of 27 |
| `record_file_matches_log` | 34 of 34 |
| `review_digest_new` | 34 of 34 |
| `review_required_no_approval` | 34 of 34 |
| `revised_output_hash_recomputed` | 27 of 27 |
| `sources_formal_and_enabled` | 34 of 34 |

## Live rebuild

- Input Bundle rebuilt from the manifest alone (`adp.input_manifest.rebuild_bundle`, registry-scoped Contents API at the pinned commit, blob SHA verified): 27 of 27 MATCH, refused 0, not executed 0.
- Integration input rebuilt from the rebuilt bundle and the committed Agent A and B outputs: with the code of `4fbc8ef` 27 of 27 equal to the bound hash; with the current code 0.
- Rebuilt bundles stayed in a temporary directory and were deleted. No CHANGELOG text or API response is stored.

## Findings

- No Input Bundle loss: every analyzed candidate's bundle is reproduced from its committed manifest and the official source at the fixed commit.
- No hash mismatch in the chain manifest, bundle, Agent A and B outputs, Integration input, Integration output, ingested record, revised record.
- Integration generator changed after the runs (27 of 27 analyzed): FEAT-004 added Integration requirements to `adp.dual.REQUIREMENTS`. The bound Integration inputs rebuild only with the code of `4fbc8ef`. The binding check was not changed: a re-ingest of these runs with the current code is refused with INTEGRATION_GENERATOR_MISMATCH and would need a new Integration run. The revised candidates are edits of the ingested records and are not re-ingested, so their provenance is bound by the hashes above.
- Edited agent output is not shown as a new analysis: `content_revision.is_new_analysis` false, the base output hash is kept, the revised output hash is recomputed, Dual-Agent provenance is unchanged and every difference from the base record is named in `change-log.json`.
- Formal registry ingestion holds: the base of every candidate is the formally ingested record (ingest-result.json or source-registry-activation wp5), and every source used is an enabled formal source. Quality Gate BLOCK: none. Publication Gate refuses all 34: True.
- Problems: none.
