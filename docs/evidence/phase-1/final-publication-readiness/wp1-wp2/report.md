# WP1 and WP2: generator contracts and reproducibility of the final 34 candidates

Files: `offline-verification.json` (deterministic, `python3 scripts/final_publication_verify.py --check`) and `live-reproducibility.json` (executed with `--live`, 2026-12-11). Labels: VERIFIED (recomputed or executed in this run), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## WP1 version-aware verification

- VERIFIED: the 27 manifests bind Integration generator fingerprint `079813d4` (registry entry `integration-gen-1`, LEGACY, commit `4fbc8eff081003f20a3dd9c581dcfa27e176123f`). The current code computes `43e869dd` (`integration-gen-2`, CURRENT, commit `8cb990d77084d521d97fec98ea6fd619af755427`). No manifest, hash or past evidence file was changed.
- VERIFIED (live, 27 of 27): with the generation-time contract (`verify_bindings(..., allow_legacy=True)`) every bound Integration input hash is reproduced exactly, and the A, B and Integration output hashes match. With the strict latest contract (the path of new analyses) the same 27 are refused with `INTEGRATION_GENERATOR_MISMATCH`. Hash comparison is not relaxed in either path.
- VERIFIED (tests/adp/test_adp_generator_contracts.py): old generator verifies an existing artifact; new generator verifies a new artifact; generator mismatch, unknown generator, prompt tampering, Integration Input Hash mismatch, altered artifact, bundle generator fingerprint change and an older Quality Gate (version, content review off, rule set hash) are rejected; changed requirements without a new registry generation are detected.
- VERIFIED: negative cases are also executed in `offline-verification.json` (`negative_cases`, all refused).
- VERIFIED: latest Quality Gate = `adp-gate/2`, content review on, rule set hash `03b828e0...`. Publication candidates are judged only by it.

## WP2 final 34 candidates

- VERIFIED (offline): 34 candidates (27 analyzed, 7 Metadata-only), WP7 provenance checks have 0 problems (fixed commit, CHANGELOG blob SHA, Input Manifest, Input Bundle Hash, Agent A/B/Integration output hashes, Integration Input Hash, limited edit history with `is_new_analysis` false, post-edit Record Hash, new Review Digest, base = formally ingested record).
- VERIFIED: Quality Gate BLOCK 0 on all 34. Publication Gate refuses all 34 (`NO_HUMAN_REVIEW`). No `HUMAN_APPROVED`, nothing in `data/site-data`.
- VERIFIED: Metadata-only (v0.1.0 to v0.1.6): unanalyzed reason code (`NO_CHANGELOG_FILE` or `NO_CHANGELOG_SECTION`), Version, release URL tag, commit, `FORMAL_RELEASE`, source `aidlc-release-meta`, Record Hash and Review Digest are in the JSON. They have no Input Manifest, Agent output or Integration, by design.
- VERIFIED: persisted artifacts exist and are git-tracked for 27 of 27 (manifest, A, B, Integration outputs, dual run manifest, base record, ingest result, revised record, change log). The branch `feat/phase1-autonomous-mvp` exists on GitHub at the base commit (`git ls-remote`); the new commits of this task are local until pushed (NOT_EXECUTED: push).
- VERIFIED (live, session loss): an empty `mktemp` work directory (empty at start: true, deleted at end: true) was used; for all 27 the Input Bundle was rebuilt from the persisted manifest and the official source at the pinned commit with blob SHA check (27 of 27 MATCH, 0 refused). All 27 use the OLD generator generation (`integration-gen-1`), so the old generator case is shown 27 times.
- VERIFIED (new generator): no persisted real artifact was produced by the CURRENT generation. For v0.1.7 the Integration input was rebuilt under the current contract twice from the rebuilt bundle and the persisted A and B outputs: deterministic, differs from the generation 1 hash. The unit test shows a new artifact bound and verified under the current generation (synthetic fixture).
- NOT_EXECUTED: an Integration output under the current generation (needs a new Integration agent run, a re-analysis, forbidden here). No external LLM API, no AWS, no full re-analysis.
- INFERENCE: the 27 corrected candidates can connect to the formal ingestion and approval path, since each revised record keeps the ingested record's dual provenance unchanged and is REVIEW_REQUIRED; a human approval is still required and is not given.
- UNKNOWN: whether the next publication will re-ingest under generation 1 or request a new Integration run; the generation-time path exists, the strict path for new analyses is unchanged.
- No candidate was found that cannot be legitimately reused.
