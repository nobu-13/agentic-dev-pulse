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

## WP2 Work package reclassification

Problem: the 194 claims that `adp.reanalysis_triage` called deterministic were not packaged for the Crew and only 20 percent of them were to be sampled. The class included Japanese wording changes that alter terminology, English claims rewritten by hand from semantic items, hand-written INFERENCE bases and removed claims.

Counts reproduced from the candidates, revisions and approved records: 586 changed claims = 64 full reanalysis + 328 focused recheck (325 focused + 3 evidence recheck) + 194 deterministic. `index.json` showed 392 packages (64 + 325 + 3).

Rule (`src/adp/crew_classification.py`, driven by `scripts/phase1_1_crew_reclassify.py`; the later generator can import the module):

- Every deterministic fix with a technical category goes to an all-item evidence check: technical meaning, FACT / INFERENCE / UNKNOWN, evidence reference, applicability, safety, hand-written technical claim. Each is promoted to an `EVIDENCE_RECHECK` package (problem code `PROMOTED_FROM_DETERMINISTIC`).
- Only a pure style, notation or display change is sampled: Japanese register (plain form to desu/masu, spacing) or notation (ひとつ to 1つ, あなた to 利用者) with English, kind, evidence, basis and every ASCII identifier equal. Any added, removed or replaced word counts as a technical change (for example 複数選択式 to 選択式の質問, 決定的 to 決定論的).
- The sample is seeded (`adp-phase1.1-crew-readiness-wp2-v1`) and drawn per update with ceil(20 percent), so every update with a style fix is sampled at least once. The sample state is NOT_VERIFIED: the classification does not check it. A technical defect in the sample switches that style class to every item (`escalate`).

Result for the 194 (`docs/handoff/phase-1.1-crew/deterministic-classification.json`):

| Class | Count |
|---|---|
| All-item evidence check | 153 (69 INFERENCE bases, 6 removals, 9 hand-written semantic rewrites, 69 Japanese wording changes) |
| Style, sampled 20 percent | 41 (14 register, 27 notation), sample of 16 |

Final Crew targets: 545 claim packages = 64 FULL_REANALYSIS + 325 FOCUSED_RECHECK + 156 EVIDENCE_RECHECK (3 original + 153 promoted). Total changed claims stay 586.

Carried explicitly in `claim-work-packages/open-findings.json` (`carried`): A-015 (not done, glossary from the pinned tree), A-019 (deferred to site rendering), 57 open findings (46 NEEDS_INDEPENDENT, 10 HANDED_OFF_KIRO_CREW, 1 DEFERRED) and the 8 INFERENCE claims without a Japanese basis (A-021; all 8 are in claim packages). `index.json` candidate digests were refreshed because WP1 regenerated the candidate files.

Japanese plain-form sentences (`japanese-register-targets.json`): the detector reports 1615. The exclusion rules (sentence ends inside a quote, code-only, heading, noun/counter ending, no Japanese text) match 0 of them: the detector only reports sentences ending in a kana verb or copula form, so quotes, code, headings and technical identifiers do not reach it. The correction target is 1615 sentences, split by claim state: 591 in independent packages, 217 in deterministic claims, 807 in claims unchanged from the approved record. Each is rewritten by hand; no bulk conversion.

## WP3 Finding state

- D-001 was recorded as `CANDIDATE_FIXED` with the note "Closed in FEAT-002". The 0 BLOCK result resolves the structural problem only. D-001 is now `STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED` (`structural_block` RESOLVED, `semantic_quality` UNVERIFIED), severity HIGH.
- `CANDIDATE_FIXED` means a fix candidate exists. It is not independently verified. Every finding row has `independent_verification: NONE`. Definitions are in `docs/ops/phase-1.1-semantic/finding-status.md`.
- The earlier record is not overwritten. `docs/ops/phase-1.1-semantic/finding-status-corrections.jsonl` is an append-only, hash-chained log (COR-001 for D-001, COR-002 for the CANDIDATE_FIXED meaning). Registered Evidence and approved data are unchanged.
- `awaiting_independent_verification` in `open-findings.json` lists the 11 candidate or structurally resolved findings. They are not counted as closed.

## WP4 Handoff reproducibility

The temporary script that produced the handoff JSON was lost. `scripts/phase1_1_crew_handoff.py` replaces it: one entry point that regenerates every generated handoff output, and `docs/handoff/phase-1.1-crew/provenance.json` records how.

Regenerated: `claim-work-packages/*.json` (27 update files, `index.json`, `open-findings.json`), `deterministic-classification.json`, `japanese-register-targets.json`, `semantic-regeneration-targets.json` and `docs/ops/phase-1.1-wp0-input-manifest.json`. Stage 1 rebuilds the 392 independent packages and the first index, open-findings and targets files from the candidates, `revision.json`, `data/site-data/updates` digests and `finding-status.json`. Stage 2 runs `scripts/phase1_1_crew_reclassify.py`. Stage 3 derives the WP0 manifest from the private inputs.

Result: the regenerated 33 files are byte-identical to the files committed before WP4, so no committed output changed. Because the original script is gone, the rebuild is a reconstruction. Three values come from the WP11 files and could not be derived, so they are constants in the script: the problem and scope sentences, the free-text `scope` of the 14 findings that have no claim, and `baseline_tree_commit`. Any later difference would show in `--check`.

Not generated, only hash-pinned in provenance (hand-authored in WP11 and FEAT-003): the seven Markdown plans and `source-coverage-manifest.json`.

`provenance.json` holds: the private repository and pinned commit, both audit sha256 values and the manifest hash, digests of the repository inputs, the generation method, sha256 of the scripts, sha256 of every output, the finding ID map (68 findings, each confirmed present in the private inputs by ID only), the claim ID map (545 package claims and 41 sampled-style claims) and the classification rationale. It holds no audit text. The audit originals stay in the private repository.

Commands:

- `python3 scripts/phase1_1_crew_handoff.py --check [--audit-root DIR]` regenerates into a temporary tree and compares bytes (needs the private inputs, default `/projects/sandbox/audit-input`; refetch with the REST raw contents API at the pinned commit). It refuses to run if either audit sha256 differs.
- `python3 scripts/phase1_1_crew_handoff.py --verify-committed` checks the committed outputs, scripts and repository-input digests against `provenance.json` and needs no private input.
- `--write` rewrites the outputs and `provenance.json`.

Tests (`tests/adp/test_phase1_1_crew_handoff.py`): `test_committed_outputs_match_provenance` always runs and fails on any changed, missing or unlisted output. `test_regeneration_from_private_inputs_is_byte_identical` (two regenerations) and `test_no_audit_line_is_committed_to_the_repository` need the private repository. Without the inputs they skip with the reason recorded in the skip message. CI cannot read the private repository, so both are in `conftest.ALLOWED_SKIPS`; a skip is never a pass of the regeneration check, and the hash test is the check that remains. In this session the inputs were present and both ran and passed.

Audit text check: no line of 80 or more characters from either audit appears in any tracked or untracked text file of the repository (the second test automates this).

## WP5 CI coverage

Root `conftest.py` `ALLOWED_SKIPS` has four entries. A skip outside them fails the run when `ADP_FAIL_ON_SKIP=1`.

| Allowed skip | Why it can skip | What runs instead |
| --- | --- | --- |
| `test_adp_backfill_wp6_evidence.py::test_source_measures_are_recomputed_when_the_work_tree_bundles_exist` | The 27-version work tree (`/projects/sandbox/adp-backfill-work`) is local-only and never committed | `test_source_measures_are_recomputed_from_a_synthetic_work_tree` always runs. It builds a work tree under `tmp_path` from the one committed bundle (v2.12.0) and recomputes the entry through the work-root branch of `cmd_source_measures`. `test_source_measures_fail_when_the_work_tree_bundle_is_missing` shows a missing bundle is an error, not a pass. `test_source_measures_agree_with_the_record_where_both_know_the_same_thing` also runs |
| `test_preview_artifact.py::test_real_preview_build_passes_inspection` | Needs `site/node_modules` | The `site` job in `.github/workflows/build.yml` now runs it after `npm ci` with `ADP_REQUIRE_PREVIEW_BUILD=1` and `ADP_FAIL_ON_SKIP=1`. With that variable a missing `node_modules` is a failure. Checked locally by moving `node_modules` away: 1 failed. The python job still skips it (allowed), and the synthetic-site tests in the same file always run |
| two private-input tests in `test_phase1_1_crew_handoff.py` | Need `nobu-13/agentic-dev-pulse-private`, which CI cannot read | `test_committed_outputs_match_provenance` (see WP4) |

No gate or test was weakened. The CI change adds a step and does not remove one. It changes the root `conftest.py` and `build.yml`, which Phase 2 tests pin; see `docs/ops/phase-2-integration/phase2-acceptance-conditions.md`.

Phase 2: PR #18 pins `build.yml` (S32) and the root `conftest.py` blob (S37). The first combined patch fails 6 tests on this HEAD. `phase2-integration-r3-r8-combined-r2.patch.txt` passes the full suite in a scratch worktree (3750 passed, 1 allowed skip). PR #18 was not modified.

## WP6 Human decision package

`docs/handoff/phase-1.1-crew/human-decision-package.md` lists nine decisions (D18, ledger trust anchor, D-004, H6, quality assessment contract, Release Notes, README, implementation files, official docs). Each has options, a recommendation, rationale, risk and the impact after approval. For README and implementation files it names the target files, the pinned commits (v1.0.0, v1.0.1, v2.8.0, v2.8.1), the license scope (root MIT-0) and the exceptions. The nested per-path license check is not done, so no "no exception" claim is made. `sources.json` is unchanged and no source was enabled. `provenance.json` was regenerated with `scripts/phase1_1_crew_handoff.py --write` (the authored file hashes changed; generated files are byte identical).
