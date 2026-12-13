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
| All-item evidence check | 178 (153 by edit type: 69 INFERENCE bases, 6 removals, 9 hand-written semantic rewrites, 69 Japanese wording changes; 25 more because the claim is a safety or applicability claim, see WP7 follow-up) |
| Style, sampled 20 percent | 16 (5 register, 11 notation), sample of 8 |

Final Crew targets: 570 claim packages = 64 FULL_REANALYSIS + 325 FOCUSED_RECHECK + 181 EVIDENCE_RECHECK (3 original + 178 promoted). Total changed claims stay 586.

The first WP2 result (153 promoted, 41 style, 545 packages) is superseded by the WP7 follow-up below.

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

Result: the regenerated 33 files (34 after the WP7 follow-up added `audit-line-digests.json`) are byte-identical to the files committed before WP4, so no committed output changed. Because the original script is gone, the rebuild is a reconstruction. Three values come from the WP11 files and could not be derived, so they are constants in the script: the problem and scope sentences, the free-text `scope` of the 14 findings that have no claim, and `baseline_tree_commit`. Any later difference would show in `--check`.

Not generated, only hash-pinned in provenance (hand-authored in WP11 and FEAT-003): the seven Markdown plans and `source-coverage-manifest.json`.

`provenance.json` holds: the private repository and pinned commit, both audit sha256 values and the manifest hash, digests of the repository inputs, the generation method, sha256 of the scripts, sha256 of every output, the finding ID map (68 findings, each confirmed present in the private inputs by ID only), the claim ID map (570 package claims and 16 sampled-style claims) and the classification rationale. It holds no audit text. The audit originals stay in the private repository.

Commands:

- `python3 scripts/phase1_1_crew_handoff.py --check [--audit-root DIR]` regenerates into a temporary tree and compares bytes (needs the private inputs, default `/projects/sandbox/audit-input`; refetch with the REST raw contents API at the pinned commit). It refuses to run if either audit sha256 differs.
- `python3 scripts/phase1_1_crew_handoff.py --verify-committed` checks the committed outputs, scripts and repository-input digests against `provenance.json` and needs no private input.
- `--write` rewrites the outputs and `provenance.json`.

Tests (`tests/adp/test_phase1_1_crew_handoff.py`) all run in CI with no skip. `test_committed_outputs_match_provenance` fails on any changed, missing or unlisted output. `test_no_audit_line_is_committed_to_the_repository` compares every line of 80 or more characters in the repository text files with the salted digests in `audit-line-digests.json` (see WP7 follow-up). Byte-for-byte regeneration needs the private repository and is the local command `--check`, not a pytest test (the WP4 skip entries in `conftest.ALLOWED_SKIPS` were removed, see the follow-up).

Audit text check: no line of 80 or more characters from either audit appears in any tracked or untracked text file of the repository (the test automates this from digests).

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

## WP7 Final Crew readiness verification

Verified HEAD: `35ea6f72df3195bef54cfd6f65ee5c0b628a9569` (base `a3b357b`, main `e2aea21`). The commit that adds this section changes only this file, so every result below applies to the final HEAD (tree identical apart from this document). Environment: Linux sandbox, Python 3.11, node 24, `ADP_FAIL_ON_SKIP=1`. The clean checkout was a fresh `git clone` of the local repository at that commit (0 untracked or modified files), then `npm ci`.

| Check | Result | Detail |
| --- | --- | --- |
| Clean checkout, `npm ci` | PASS | 486 packages, 0 changes to the tree |
| Python full suite | PASS | `ADP_FAIL_ON_SKIP=1 python3 -m pytest -q`: 2290 passed, 1 allowed skip, 789 subtests passed |
| Preview artifact, revision contract, semantic claim, findings tests with `ADP_REQUIRE_PREVIEW_BUILD=1` | PASS | 73 passed, 0 skipped. These include the Revision negative tests (`test_adp_revision_contract.py`) |
| Vitest | PASS | 38 files, 567 tests |
| Astro Check | PASS | 97 files, 0 errors, 0 warnings, 0 hints |
| Official build | PASS | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data npm run build`: 83 pages. `scripts/phase1_1_official_build_pages.py site/dist`: `dist_html_pages` 83, `approved_records` 34, `page_checks` 68, `page_failures` 0, `candidate_only_text_in_build` 0 |
| Quality Gate | PASS | `publish-check --dir data` and `approval-check` passed |
| Evidence Integrity | PASS | `evidence_integrity_check.py --base-ref origin/main`: 0 violations, 2 notices (trust anchor is a CANDIDATE, validator changed vs base; both known) |
| Approved 34 unchanged | PASS | `git diff --stat` of `data/site-data` against `e2aea21` and against `a3b357b` is empty |
| Phase 0/1 Evidence unchanged | PASS | `git diff --name-status e2aea21 HEAD -- docs/evidence` lists only additions (`A`); no modified, deleted or renamed file; `docs/evidence/phase-0` and `docs/evidence/phase-1` have no diff |
| Handoff regeneration | PASS | `phase1_1_crew_handoff.py --check`: byte identical regeneration of 33 files (private inputs at the pinned commit). `--verify-committed`: committed outputs match `provenance.json` |
| Phase 2 isolated integration | PASS | See below |
| push CI | PENDING | Not pushed yet. To be recorded after the orchestrator pushes |
| pull_request CI | PENDING | Same |

### 19 pages versus 83 pages

`npm run build` without environment variables reads the default site data (`DEFAULT_SITE_DATA` in `site/src/lib/load.ts`) and builds 19 pages. The official build sets `ADP_REQUIRE_PUBLISHED=1` and `ADP_SITE_DATA=../data/site-data`, loads the 34 approved records in strict mode and builds 83 pages (34 records, EN and JA pages, plus index and static pages). The 83-page build is the publication build and the one checked by `phase1_1_official_build_pages.py`. The `site` job in `build.yml` runs the plain `npm run build` (19 pages) as a build smoke test and the real preview build test. Both were run here; the official one is the acceptance number. Running astro in the sandbox needs `ASTRO_TELEMETRY_DISABLED=1` and a writable `XDG_CONFIG_HOME`, otherwise telemetry fails on mkdir (environment, not code).

### Phase 2 isolated integration

In a throwaway worktree of this HEAD, `origin/feat/phase2-kiro-information-pipeline` (`2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e`) was merged (conflict in `test_adp_technical_evidence_audit.py` resolved to the Phase 2 side). Pins were re-checked: since `f47d6a6` no change to `conftest.py` (blob `d4d4e14e9edaeaff42e914f82f8e36580eb17dd8`, the S37 pin in the r2 patch), `build.yml` or `scripts/`, so the r2 patch (sha256 `92e8be49...a983c`) is not stale and was not regenerated. `git apply --check` and `git apply` of `phase2-integration-r3-r8-combined-r2.patch.txt` succeeded without `--exclude` or `--reject`. On the patched tree: Evidence Integrity PASS, `publish-check` and `approval-check` PASS, `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q`: 3750 passed, 1 allowed skip, 789 subtests passed, 0 failed. The worktree was removed. PR #18 and `2b78fb6` were not modified (ref re-checked after the test). Tree ids differ from those in `phase2-acceptance-conditions.md` because documentation commits changed the base tree; the apply result for the 10 patched files is unchanged.

### Skips

Exactly one skip in each full run, and it is in `conftest.ALLOWED_SKIPS`: `test_adp_backfill_wp6_evidence.py::test_source_measures_are_recomputed_when_the_work_tree_bundles_exist`. Reason: the 27-version work tree `/projects/sandbox/adp-backfill-work` is local only and never committed. Alternatives that always run and passed: `test_source_measures_are_recomputed_from_a_synthetic_work_tree` and `test_source_measures_agree_with_the_record_where_both_know_the_same_thing`. The real preview build test did not skip (node_modules present, `ADP_REQUIRE_PREVIEW_BUILD=1`). The follow-up removed the two private-input skips from `conftest.ALLOWED_SKIPS`; the allowlist is back to its two original entries. Not run: H8 browser acceptance (NOT_RUN), macOS and Windows.

### Final Crew target counts

570 packages (64 full + 325 focused + 181 evidence) from 392 independent claims plus 178 promoted deterministic fixes; 586 changed claims (570 package claims and 16 sampled-style claims, 8 in the seeded sample); 57 open findings; 8 INFERENCE claims without a supported Japanese basis; A-015 not done; A-019 deferred; 1615 Japanese register targets (`japanese-register-targets.json`, `correction_targets`). No target was reduced, no severity lowered, no source enabled, no approved data or registered Evidence changed.

Status: CREW_READY for the Crew handoff, conditional on the pending CI runs. Human decisions D18 and the eight others in `human-decision-package.md` remain open and were not taken.

### Follow-up after review (2026-12-14)

Review issues and what was done. Gate and test strength was not reduced; approved data, registered Evidence and PR #18 are unchanged.

1. Leak scan could not fail in CI. Fixed. `scripts/phase1_1_crew_handoff.py` now writes `docs/handoff/phase-1.1-crew/audit-line-digests.json`: salted sha256 (salt `adp-phase1.1-audit-line-digest-v1`) of each audit line of 80 or more characters, digests only, no text. `test_no_audit_line_is_committed_to_the_repository` compares every repository text line of that length with the digests, runs in CI and cannot skip. The file is a generated output pinned in `provenance.json` (34 generated files). Limit: only whole lines match; a copied fragment shorter than a full line is not found. The 80-character minimum and the extension list are unchanged.
2. Skip gate. Fixed by reverting. `conftest.ALLOWED_SKIPS` has its two original entries again. The byte-identical regeneration test is no longer a pytest test (it could only skip in CI); it remains the documented local check `phase1_1_crew_handoff.py --check --audit-root DIR`, and `test_committed_outputs_match_provenance` and the digest scan are the CI checks. This is a reduction of one test that never ran in CI, stated here on purpose.
3. Safety escalation. Fixed in `src/adp/crew_classification.py`: the applicability and safety topic checks no longer sit inside `if cats`, so a register-only or notation-only edit to a `security-considerations-*`, `applicability-*`, `compatibility-*` or `constraints-*` claim, or to a claim whose text has safety wording, is an all-item evidence check. Test `test_register_only_edit_to_safety_or_applicability_claim_is_all_item` covers it. In `test_notation_only_change_is_sampled` the sentence あなたが承認します (approval wording is now safety) was replaced by あなたが実行します; the assertion is unchanged. Effect on data: 25 of the 41 sampled style fixes moved to the all-item check.
4. Append-only log. `test_corrections_log_keeps_every_previously_committed_line` pins the sha256 of each committed line (`COMMITTED_LINE_SHA256`); a consistent rewrite of an existing line fails. New corrections only add lines, and their digests are added to the tuple.
5. Site job dependencies. Not changed. `conftest.py` imports `os`; `test_preview_artifact.py` and `scripts/preview_artifact.py` import only the standard library and pytest, so `pip install pytest` suffices. The test file ran locally with only pytest installed. The CI run itself is still pending.
6. Machine path in provenance. Fixed: `default_location` is now the note `sibling directory audit-input of the repository checkout (not committed)`; a test rejects any `/projects/` string in `provenance.json`.

Final Crew target counts after the follow-up:

| Item | Before | After |
|---|---|---|
| Claim packages | 545 | 570 (64 FULL + 325 FOCUSED + 181 EVIDENCE) |
| Promoted deterministic fixes (all-item) | 153 | 178 |
| Style fixes, sampled | 41 (sample 16) | 16 (5 register, 11 notation; sample 8) |
| Changed claims | 586 | 586 |
| Generated handoff files | 33 | 34 |

Verification of this follow-up: `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q`, `phase1_1_crew_handoff.py --check` (byte identical, 34 files) and `--verify-committed` pass. The S37 pin in the r2 patch is now the blob of the new `conftest.py` (see `phase2-acceptance-conditions.md`).

Phase 2 re-check after the follow-up (`conftest.py` changed, so the r2 patch pin was updated: `PINNED_ROOT_CONFTEST` now `e85c663298cb11513ec6fec0a821ce6b54c6fa1d`, patch sha256 `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c`). In a throwaway worktree of the follow-up commit `d61abf9`, `origin/feat/phase2-kiro-information-pipeline` (`2b78fb6`, unchanged) was merged (same conflict, Phase 2 side kept), `git apply --check` and `git apply` of the r2 patch succeeded, and `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q` gave 3753 passed, 2 allowed skips (WP6 work tree, real preview build without node_modules), 0 failed. The worktree was removed. PR #18 was not modified.
