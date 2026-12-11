# WP1 root cause: why the 27 analyzed versions could not be re-ingested

Labels: VERIFIED (recomputed here), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. Data: `root-cause.json`, `restore-attempt.json`, `restore-attempt-pre-wp2-generator.json`, `integration-input-check-current.json`, `integration-input-check-pre-e125e2c.json`. Scripts: `scripts/recovery_wp1_restore.py`, `scripts/recovery_wp1_integration_check.py`, `scripts/recovery_wp1_root_cause.py`. No CHANGELOG text is stored here, only hashes, SHAs and line ranges. No hash search, no verification bypass.

## Result

- VERIFIED: the Input Bundle of all 27 versions is restorable. Each rebuilt bundle hash equals the manifest `input_sha256` (17 current generator, 10 with the generator of `bb8b9dd^`).
- VERIFIED: the 26 MISSING_ARTIFACT versions and v2.12.0 share a second cause. With a restored bundle, the integration input built by the current generator differs from the one the committed Integration output is bound to for 27 of 27 versions. The generator of `e125e2c^` reproduces it for 27 of 27.
- Consequence: restoring bundles removes MISSING_ARTIFACT, but `dual-ingest` still refuses every version on `integration_input_sha256` until a new Integration run exists on the current integration input (the hash check stays as it is).

## Six categories

### 1. Lost artifacts

VERIFIED (reuse matrix, wp4 re-ingest, wp1 README of the source registry activation)

- analysis-input bundle of 26 versions (the only one committed for the latest revision is v2.12.0)
- integration-input/ files (derived, never committed)
- plan.json of every backfill run
- inventory snapshot of the backfill work directory
- the work directory /projects/sandbox/adp-backfill-work as a whole (VERIFIED absent)
- cause: INFERENCE: the work directory lived outside git and was removed with the sandbox; the bundles were never committed except for v2.12.0 (wp4, wp4-rev1)

### 2. Artifacts stored on GitHub

VERIFIED (hashes of all 27 recomputed in the reuse matrix)

- dual-run manifests (input_sha256, output_sha256, session_ref, created_at)
- Agent A, Agent B and Integration outputs
- candidate records with source_references (retrieved_at, raw_sha256, content_sha256, blob_sha, commit_sha)
- gate results, review packages, evidence reference results
- the v2.12.0 Input Bundle (wp4-rev1)
- used-files and license audit (blob SHAs per commit, source-eligibility-final)

### 3. Restorable from pinned commits

VERIFIED (this run, GitHub Contents API through pinning.fetch_pinned_file, blob SHA checked)

- CHANGELOG.md at the pinned commit (blob SHA equal to the used-files audit and to the record for every version)
- section range and section hash (equal to the reuse matrix where it records one)
- the Input Bundle itself: rebuilt with the generator of its time and the runtime values stored in the committed record, its hash equals the manifest input_sha256 for every version
- prepared_at (stored as retrieved_at in the record source_references)

### 4. Non-restorable runtime metadata

VERIFIED that live values differ, INFERENCE for the cause

- the release and tag list page raw_sha256 and http_status as fetched at the time (a live fetch gives today's page; only the copy stored in the committed record is usable, so it is read from the record, never searched for)
- original fetch wall-clock times other than the recorded prepared_at and retrieved_at
- agent session transcripts and model identity (model_name is UNKNOWN in the manifests; session_ref values are kept as recorded)
- raw API response bodies (not committed by policy)
- cause: raw_sha256 of the release and tag list pages changes whenever any other release or tag changes

### 5. Bundle generator change (v2.12.0)

VERIFIED

- detail: v2.12.0 has its Input Bundle in the tree and it recomputes to the manifest hash (restore diff against the committed bundle is empty). Its Integration output is bound to an integration input built by the generator before e125e2c; the current generator builds a different integration input.

### 6. Integration input hash mismatch

VERIFIED (offline, restored bundles, committed A and B outputs)

- detail: The mismatch is not specific to v2.12.0. With a restored bundle every one of the 27 versions has an Integration output bound to an integration input from before e125e2c. The current generator gives a different hash for all 27; the generator of e125e2c^ gives the committed hash for all 27. Agent A and B outputs verify under the current validator for every version (agent_a_b_errors empty).
- consequence: Restoring the bundle (MISSING_ARTIFACT) is possible for all 27, but dual-ingest under the current code still refuses every version on integration_input_sha256 until a new Integration run is produced on the current integration input. The hash check is not relaxed.

## Per version

| Version | Matrix status | CHANGELOG blob SHA (= used-files audit) | Section lines | Bundle rebuild vs manifest | Restored by | Integration input, current generator | Integration input, pre-e125e2c |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v0.1.7 | REINGEST_BLOCKED | `408ce4b4b42f24edf18c9aa53aa984e3e31bc988` (equal) | 4-47 | MATCH | current generator | MISMATCH | MATCH |
| v0.1.8 | REINGEST_BLOCKED | `544b3975cbc26beb5da9b3308a130966f516d230` (equal) | 5-33 | MATCH | current generator | MISMATCH | MATCH |
| v1.0.0 | REINGEST_BLOCKED | `1d4599def039089b014dccaafbd6833e45f65966` (equal) | 5-45 | MATCH | current generator | MISMATCH | MATCH |
| v1.0.1 | REINGEST_BLOCKED | `6a7c6eb023a5a5bb16e5b99cf4f1c369dabb648d` (equal) | 5-14 | MATCH | current generator | MISMATCH | MATCH |
| v2.1.1 | REINGEST_BLOCKED | `05505c6248e7059008181889062821e376a93148` (equal) | 5-12 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.2 | REINGEST_BLOCKED | `e52eaf95893366e63982e849b98b3b8e32b29330` (equal) | 5-13 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.3 | REINGEST_BLOCKED | `0095e9de73010216ea155daf25b4ddc410ab7e5c` (equal) | 5-14 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.4 | REINGEST_BLOCKED | `1cd8fc5d0c4264ea40e0651b8484068eba5cbde7` (equal) | 5-14 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.5 | REINGEST_BLOCKED | `647d98bd47209ccfddc25e8a55d7051f5d5a2219` (equal) | 5-10 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.6 | REINGEST_BLOCKED | `e638c2eb7716663b46c5f7640c681c609a530e15` (equal) | 5-14 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.1.7 | REINGEST_BLOCKED | `c6c4d58a63ec39178d70433d1270ea9a458ccb5e` (equal) | 5-14 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.2.0 | REINGEST_BLOCKED | `d4647ee86bbaf8d412f171cf5d7606f3b1b000b5` (equal) | 5-21 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.3.0 | REINGEST_BLOCKED | `3fab0a627ccdab7ae9f4472ef70d3e5d0d3783f2` (equal) | 5-15 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.6.18 | REINGEST_BLOCKED | `3c4953bf3c4653d2efa6b295bb258be8cf023838` (equal) | 4-15 | MATCH | generator of bb8b9dd^ | MISMATCH | MATCH |
| v2.7.0 | REINGEST_BLOCKED | `143a039c6c9ed9e6eed35e7909fd47898d808612` (equal) | 4-17 | MATCH | current generator | MISMATCH | MATCH |
| v2.8.0 | REINGEST_BLOCKED | `9735645edd57d296eccbd45d7949eb6dfe345c6b` (equal) | 4-12 | MATCH | current generator | MISMATCH | MATCH |
| v2.8.1 | REINGEST_BLOCKED | `ee240a876693ddfb8839942e4d76c1e4d80f9f14` (equal) | 4-15 | MATCH | current generator | MISMATCH | MATCH |
| v2.8.2 | REINGEST_BLOCKED | `f823d3525f2e30c66882531672020cce2a62072d` (equal) | 4-16 | MATCH | current generator | MISMATCH | MATCH |
| v2.9.0 | REINGEST_BLOCKED | `fff1de0a7dcf4b4dcc3c111a04f564f25be529c2` (equal) | 4-20 | MATCH | current generator | MISMATCH | MATCH |
| v2.10.0 | REINGEST_BLOCKED | `eb798231af7703a53fee6afae6e3fcd01e870634` (equal) | 4-16 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.0 | REINGEST_BLOCKED | `ef2b7294c929f67013e899a442e7580b8441765c` (equal) | 4-29 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.1 | REINGEST_BLOCKED | `e4554e7c9b4111b73360d7d0b885daad96b21cb2` (equal) | 4-46 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.2 | REINGEST_BLOCKED | `e077eb343ba47a4f619153b4199c9b86a26f3403` (equal) | 4-90 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.3 | REINGEST_BLOCKED | `d23f72d39716902a3e41dd64ff4321fbe9ad1732` (equal) | 4-84 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.4 | REINGEST_BLOCKED | `44dead06e5e437f87f14c7a416951693f61b78c4` (equal) | 4-147 | MATCH | current generator | MISMATCH | MATCH |
| v2.11.5 | REINGEST_BLOCKED | `b3c43106fee7f61059d694e47f7d94497fcf907b` (equal) | 4-103 | MATCH | current generator | MISMATCH | MATCH |
| v2.12.0 | BUNDLE_PRESENT_REUSABLE | `e9ea979028968c34fe78ab23691932c4bd054835` (equal) | 4-136 | MATCH | current generator | MISMATCH | MATCH |

Manifest and rebuilt hashes per version are in `root-cause.json`.

## Labels

- VERIFIED: blob SHA of CHANGELOG.md at the pinned commit equals the earlier used-files audit and the committed record for 27 of 27 versions; tag commit equals `fixed_commit` for 27 of 27.
- VERIFIED: with live release and tag list page hashes only, 0 of 27 bundles equal the manifest hash. The page hashes are the only live difference (see category 4).
- INFERENCE: `bb8b9dd^` and `e125e2c^` are the generator states of the original runs. They are chosen from commit history (the Tag-only status line change and the SC10 change), not searched; the match itself is VERIFIED.
- UNKNOWN: model identity and session transcripts of the original agent runs.
