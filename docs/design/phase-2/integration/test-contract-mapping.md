# Phase 2 integration: test contract mapping

Branch `integration/phase2-on-main` (merge of PR #18 head `2fcc4ecf` into `main` `c9d9ba67`, merge commit `cd98ab4`). Scope: Python side, tracks B (Evidence Guard), C (pins) and E (production isolation). Nothing under `.github/workflows/` or `docs/evidence/` was changed. Under `site/`, only commit `05402a7` changed files: `site/tests/kiro-a11y.test.ts`, `kiro-harness.test.ts` and `kiro-page.test.ts` now `await build()` (the async helper contract of the merged site code). No assertion in those three files was changed. No test was skipped or deleted. Several Python pins were replaced by property checks that are weaker than the byte or blob pin they replace; each is listed in section 2, and section 4 lists the weakened ones with the compensation or the accepted risk.

## 1. What was measured, and what the past documents claim

All numbers in the "measured now" column come from clean `git clone` copies of this repository under `/tmp`, never from this work tree. The trial: `main` (`c9d9ba67`) with an uncommitted `git merge --no-commit --no-ff origin/pr-18` (the one textual conflict, `tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side with `git checkout --theirs`, as in `conflict-resolution-plan.md` step 5), then the patch, then `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q`.

| Run | Measured now | Past document claim |
|---|---|---|
| Merge, no patch | 18 failed, 5303 passed, 2 skipped | `trial-results.json` `before_patch`: 8 failed, 3417 passed, 2 skipped |
| Merge + `evidence-guard-phase11.patch.txt` (applies cleanly, 18 new tests pass) | 18 failed, 5321 passed, 2 skipped. Guard failures left: `test_meta_real_tree_has_no_violations`, `test_P07_real_tree_strict_check`, `test_past_evidence_is_byte_identical_to_the_baseline_commit`, S32, S37 (5) | `after_evidence_guard_patch`: 5 failed (wp5 pin + 4 wp6), no guard failure |
| Merge + `phase2-patch-candidate-r3.json` patch as is (H1, H2, H5) | 16 failed, 5332 passed, 2 skipped. Guard failures left: S32, S37 | `trial-evidence-integrity-with-patch-candidate.txt`: 0 failed (3600 passed) |
| This branch, committed (`05402a7`) | 0 failed, 5365 passed, 2 skipped | not applicable |
| This branch after the review follow-up (`9cb383e`) | 0 failed, 5377 passed, 2 skipped | not applicable |

The 2 skips are the two entries of `ALLOWED_SKIPS` in the root `conftest.py`: `test_adp_backfill_wp6_evidence.py` (work tree `/projects/sandbox/adp-backfill-work` is never committed) and `test_preview_artifact.py` (needs `site/node_modules`; the site job runs it with `ADP_REQUIRE_PREVIEW_BUILD=1`). The count 5365 is not comparable with the `main` baseline of 3384 passed: this branch adds the PR #18 tests (about 1900) and the new tests below.

### Root cause of the discrepancy about the guard failures

The patch of `trial-results.json` was measured on a snapshot of the Phase 1.1 branch at `c01ebed` (2026-12-13) merged into PR #18 head `2b78fb6`. The tree of `main` today differs from that snapshot in ways the patch could not know:

1. `docs/evidence/ledgers/phase-1.1.json` and `trust-anchor.json` (added by `d3463fe`, WP2 evidence integrity) are `UNEXPECTED_FILE` for the guard.
2. `docs/evidence/phase-1.1/content-quality-hardening/unified-findings.json` is 1,071,371 bytes, over the guard's 1 MiB phase-2 limit (`TOO_LARGE`), and the registered dotfile `phase2-trial/.gitattributes` is `PATH_INVALID`. These are the 413 violations reported by `technical_evidence_audit` and the meta and P07 tests.
3. The root `conftest.py` (`7bc73b5`, 2026-12-13, after `c01ebed`) and `tests/adp/conftest.py` (`e5a676d`, 2026-12-15) did not exist in the snapshot, so S37 ("no conftest.py") could not fail there.
4. `build.yml` changed after the snapshot (`bc51855`, `8331a7d`, `857e084`, `fdb978a`, `3a19f2e`, `6f7daf2`): S32 pinned its blob.

So the first patch (`evidence-guard-phase11.patch.txt`) fixes the problem it was written for (Phase 1.1 files in general) and nothing of 1 to 4. The later patch candidate r3 (final-closure H1, H2, H5; `phase2-patch-candidate-r3.json`) fixes 1 and 2 and is what this branch applies (`src/adp/evidence_guard.py`, `tests/adp/test_adp_evidence_guard_phase11.py`, the technical audit hunks, the `wp6_script_scan.py` regex). It does not fix 3 and 4, because `main` moved again after r3 (H3 named the blob `428b72c3`; the build.yml of `main` today is different). Those were fixed with property checks (section 2, S32 and S37).

The earlier report of five guard failures (audit, `test_meta_real_tree`, S37, S32, P07) is reproduced by the first patch on current `main`. The documented "0 guard failures" is reproduced by neither patch on current `main`, because the base moved.

Also found: the merge commit `cd98ab4` resolved the conflict in `test_adp_technical_evidence_audit.py` as a hybrid (a `PHASE1_PREFIXES` tuple that includes `docs/evidence/phase-1.1/` and the ledger files). That grants Phase 1.1 as a legacy prefix, which `PHASE1_PREFIXES` pinned tests (`test_meta_phase1_prefixes_and_manifest_are_pinned`, `test_bypass_phase1_allowed_prefixes_no_longer_allow_additions`, S18 x3) refuse. This branch restores the Phase 2 side of the file and adds only the two documented skip lines. The guard is not used by the runtime, the Scheduled Task or CI (see the `test_no_python_module_launches_an_ai_run...` row).

Guard rule that was applied (no extension beyond the documented patch): Phase 1.1 evidence is append-only against the merge base; ledger files of the Phase 1.1 regime and one registered dotfile are accepted; the Phase 1.1 file limit is 4 MiB; Phase 0/1 stay frozen; `PHASE1_PREFIXES` still grants nothing. No ledger rule, receipt or trust anchor was added.

## 2. Changed tests

| Test | Old contract | Current contract | Replacement verification |
|---|---|---|---|
| `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations`, `test_adp_evidence_guard_strict.py::test_P07_real_tree_strict_check` | the real tree has no guard violation | same, with Phase 1.1 evidence (append-only) and the Phase 1.1 ledger files accepted | no test change. Fixed by the guard rule (`evidence_guard.py`: `validate_phase11_path`, `P11_*`, `PHASE11_CHANGED_VS_BASE`, `PORCELAIN_PHASE11`) and verified by `test_adp_evidence_guard_phase11.py` (new, positive and negative cases: modified, deleted, renamed, replaced past evidence is rejected) |
| `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` | no new file under `docs/evidence` except listed prefixes; porcelain shows only audit paths | Phase 1.1 paths and the Phase 1.1 ledger files are governed by the guard; Phase 2 paths already were | two `continue` lines (documented H2). The guard call in the same test (`check_evidence`, no violation) and the manifest and git blob comparison of Phase 0/1 stay |
| `test_adp_evidence_guard_strict.py::test_S32_ci_fetches_full_history_for_the_python_job_only` | build.yml equals a pinned blob except the `fetch-depth` lines of the python job | the python job and every job that compares with the base fetch full history, the site job does not, no job has a shallow fetch, the python job runs pytest with `ADP_FAIL_ON_SKIP: "1"` | property check on the text of `build.yml` (no workflow change). Removed constant `PINNED_BUILD_YML_BEFORE` and an unused import. Limit: the old pin also caught any other edit of build.yml; the publication, approval and gate steps of the workflow are covered by their own tests (`test_adp_ops07_delivery_gate.py`, `test_adp_publish_check.py`) |
| `test_adp_evidence_guard_strict.py::test_S37_nothing_in_the_test_run_can_switch_strict_mode_off` | no `conftest.py` at the root or on the test paths | the only `conftest.py` files are the root skip gate (two hooks, no strict variable, reads only `ADP_FAIL_ON_SKIP`) and `tests/adp/conftest.py` (deletes only the five listed `GITHUB_*` names, never `CI` or `ADP_EVIDENCE_STRICT`); `test_adp_merge_gated_publication.py` may monkeypatch `GITHUB_ACTIONS` if it never reaches the guard; `build.yml` sets no strict variable | AST checks on both conftest files in the same test; no direct environment mutation anywhere stays. Limit (stated, not hidden): strict mode in GitHub Actions now rests on `CI=true`, which Actions sets together with `GITHUB_ACTIONS=true` (`strict_required` is true with `CI` alone, S16 tests) |
| `test_adp_ops_integration_negatives.py::test_no_python_module_launches_an_ai_run_so_the_launch_gate_is_the_prompt_order_and_the_exit_codes` | every process start in `src/adp` belongs to a known git runner | `evidence_guard.py` is added to the list: its two `subprocess.run` calls build a literal `["git", "-C", root]` argv. Route: the minimal documented one, no change to `evidence_guard.py` | the test now also asserts the literal argv shape and that no module of `src/adp` or `scripts/` imports `evidence_guard` (so it is no Runtime Gate or Scheduled Task step) |
| `test_adp_candidate_lineage.py::test_approved_data_and_registered_evidence_are_unchanged` | `HEAD:docs/evidence` tree equals the pinned tree, porcelain empty | tree entries of `docs/evidence` without `phase-2` equal the entries of the pinned tree; the 59 PR #18 files under `docs/evidence/phase-2` are unchanged since `2fcc4ecf` (additions of later work are allowed, the guard checks them); Phase 0, Phase 1, Phase 1.1 and `docs/approvals` trees stay pinned | helpers `evidence_entries_without_phase2` and `phase2_evidence_changes_since_pr18` in `tests/adp/adp_helpers.py` (git diff `--name-status --no-renames` against `2fcc4ecf`: any M, D or T row fails) |
| `test_adp_semantic_claim.py::test_approved_records_untouched` | `git diff --stat b45371c -- docs/evidence docs/approvals` is empty | same with `:(exclude)docs/evidence/phase-2`, plus the PR #18 files check above | same helper |
| `test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged`, `test_adp_wp4_scope.py::test_t9_aidlc_package_unchanged_golden`, `test_adp_wp71_identity.py::test_aidlc_34_records_unchanged_by_wp71` | sha256 of the 34 rows (id, URL, canonical key, content hash, reviewed hash) of the current `data/site-data` equals a golden | the 27 analyzed items carry merge-gated content updates, so content hashes changed on purpose. The golden is kept unchanged and now pins the registered revisions read from git; the current data keeps the 34 ids, URLs and canonical keys in order and differs only by content updates superseding exactly the registered content hash | `aidlc_34_contract_problems` in `adp_helpers.py` (registered era golden, same ids, URLs and keys, `supersedes_content_sha256` equals the registered hash, approval ref `pr-merge`, `data_changes_beyond_content_updates() == []`). The golden constant was not changed. The JA/EN content of the updates is protected by `publish-check` and the approval tests, not by these tests |
| `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | blobs of `agentic.py`, `analysis.py`, `dual.py` and hashes of the run prompt and the instructions equal the Phase 2 baseline | Phase 1.1 changed all three modules on purpose (`basis_i18n`, quality gate), and main (generator contracts, Option B) no longer pins the run prompt on disk. The Kiro analysis must not touch the AI-DLC path | the three modules name no `kiro_*` module; wire ids `agentic-analysis-prompt/v3` and `adp-agentic-analysis/v1`; the CURRENT prompt contract stamp (`current_prompt_contract`) is the single registered CURRENT entry in `PROMPT_CONTRACTS`, carries well formed sha256 fields, and the instructions file and output schema exist. The instructions and schema bytes are deliberately not compared with the stamp, because Option B makes a prompt edit an ordinary Git change. The golden bundle and record output test (`test_aidlc_golden_bundle_and_record_output_identical`, unchanged, passing) is the behavior pin. Hashes were not refreshed |
| `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once` | 43 scripts | every `scripts/*.py` is listed once and the audit states exactly that number | count read from the audit and compared with the directory (77 now). The audit lists the 34 new scripts under their computed class (C 11, D 12, N 11; none has a frozen destination) |
| `test_adp_wp6_review_r1.py::test_every_script_is_classified_once_and_matches_the_static_scan` | 43 scripts | same | same |
| `test_adp_wp6_review_r1.py::test_audit_counts_follow_the_stated_rule` | counts (43, 42, 31, 2, 33, 10) | frozen direct 31, indirect 2, total 33 stay pinned (a new frozen writer needs a reviewed audit revision); scripts, with-write and not-frozen follow the scan | assertion of the audit counts against the scan result |
| `test_adp_wp6_review_r1.py::test_no_script_writes_to_phase_0_and_data_writers_are_known` | the only writer of `data/` is `approved_content_register` | `apply_candidates_to_data` (main, merge-gated content updates) is the second verified writer; `phase1_1_crew_reclassify` and `phase1_1_review_build` only read or copy | the list is exact; a source check pins `--check`, `DR.build_files` and a single `write_bytes` in `apply_candidates_to_data` |
| `wp6_script_scan.py` `FROZEN` | `phase-[01]\b` (also matches `phase-1.1`) | `phase-[01]\b(?!\.\d)` (documented H5): Phase 1.1 is append-only, not a frozen root | the scanner tests of `test_adp_wp6_review_r1.py` pass; no class A or B script changed |
| `test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged` | sha256 of `kiro.json` equals the Phase 2 baseline `e16d429f...` | `kiro.json` changed on main (OPS hotfix, handoff flow, Delivery Gate). It stays `NOT_REGISTERED`, `enabled: false`, package `kiro`, and carries the Scheduled Task contract of `aidlc.json` | property checks against `aidlc.json` (same keys, step ids, flow, cap 3, NO_UPDATES rule, analysis path, Runtime Gate, Delivery Gate, run-targets-verify, carry-over, one Draft PR, independent agents) and a clean `git status` of the file. The baseline bytes stay recorded as a legacy pin in `src/adp/scheduled_definition_pins.json` |
| `test_adp_wp71_ops.py::test_kiro_task_aidlc_run_state_references_match_the_audit` | the AI-DLC run state references of `kiro.json`, by path, equal the audit and appear in the runbook | re-audited on the current file: `steps[5]`, `steps[6]`, `steps[13]` changed, `session.cap_rule` and `run_state.work_state_note` are new | `AUDITED` updated, runbook section 8 table updated (`docs/ops/kiro-operations-runbook.md`). The equality check and the runbook check are unchanged |

## 3. New tests

| Test | Contract |
|---|---|
| `tests/adp/test_adp_evidence_guard_phase11.py` (patch r3, offline, throwaway repositories) | Phase 1.1 evidence is accepted when new and rejected when changed; Phase 0/1 stay frozen |
| `tests/adp/test_adp_phase2_production_isolation.py` (17 cases, Track E) | all 10 Kiro sources disabled; the four enabled sources are the AI-DLC ones of the current config; no production module, script or the CLI imports a Kiro module or has a Kiro command; Runtime Gate and Delivery Gate modules do not know the Kiro modules or the evidence guard; `kiro_run_state` shares no code or root with the production run state; stub output is `synthetic` and `ai_generated: false`, a stub document claiming to be real is refused (`NOT_SYNTHETIC`) and is refused by the production output validation; only Kiro modules use `stub_agent`; `data/` holds only the 34 AI-DLC items, no synthetic or Kiro record, Kiro fixtures only under `tests/`; the site default reads `data/site-data`; both scheduled task definitions keep cap 3, NO_UPDATES, dual agent flow, gates and carry-over; the run prompt keeps the order Runtime Gate, run-targets-verify, delegation check, Agent A, Delivery Gate |

## 4. Not done and limits

- `docs/evidence/phase-2` gained no file. No evidence script was run.
- The 4 guard findings were fixed on the Python side only. `.github/workflows/` was not edited. `site/` changed only by the three `await build()` test edits of `05402a7` (section 0).
- Weakened replacements, stated honestly: (a) `build.yml` lost its whole-file pin (S32, above). (b) `kiro.json` lost its byte pin; the property check alone did not assert that the file stays out of the registered Scheduled Task list (see the Minor 2 reinforcement below). (c) `test_audit_counts_follow_the_stated_rule` derives `not_frozen` from the scan (`len(scan) - 33`) and the audit scripts count is compared with the directory; only 31/2/33 frozen counts are fixed values. (d) The prompt contract test no longer compares instructions or schema bytes (correct under Option B). (e) `wp6_script_scan.FROZEN` no longer flags a script writing into `docs/evidence/phase-1.1/`; the guard's append-only rule is the remaining protection. (f) The 34-article golden now covers registered revisions; current content is protected by `publish-check` and the approval tests. (a) and (c) are accepted risks, not compensated. (b) and (e) are accepted risks that are only partially compensated: Minor 2 adds `test_adp_wp71_ops.py::test_kiro_json_is_not_in_the_registered_scheduled_task_list`, which checks the static repository definitions only and cannot prove that nothing is registered in Kiro Web; Minor 3 adds a `phase11` write-sink key to `tests/adp/wp6_script_scan.py`, which reports writers into `docs/evidence/phase-1.1/` without calling them frozen, and `test_real_scripts_phase11_sinks_never_overlap_the_frozen_roots` pins that they never overlap the frozen roots. Neither addition replaces the removed byte pin or the removed `FROZEN` match in full.
- S37 reads only tuples made of `GITHUB_*` names in `tests/adp/conftest.py` (exactly one is required), so an unrelated tuple does not fail it. Strict mode on Actions still rests on `CI=true`.
- Review follow-up: `validate_registry` now reports a malformed `permission_evidence` record (non-object, non-list `scope`, non-string dates) as `PERMISSION_EVIDENCE_MALFORMED` or `..._BAD_DATE` instead of raising. The schema pass that runs first already returned `SCHEMA` errors for missing fields and unknown stage keys, so the crash described in the review was not reachable through `validate_registry` with the current schema validator; the hardening is defensive and tested by bypassing the schema pass.
- S32 no longer pins the whole of `build.yml`; the other jobs are protected only by their own tests.
- The Phase 2 README did not exist; `docs/design/phase-2/README.md` was created with the note that `kiro_run_state` and the `kiro_analysis` stub are synthetic-only until WP8.

## 5. WP8-A3/A4: connected but disabled

Production files changed: `src/adp/kiro_pipeline.py` (new, the explicit Kiro path) and `src/adp/kiro_dryrun.py` (`PROMPT_GENERATION` now also carries the main `generator_contracts` generation). `cli.py`, `run_state.py`, `agentic.py`, `sources.json` and `.github` are unchanged, so default AI-DLC runs are byte-for-byte unaffected.

| Test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| `test_adp_phase2_production_isolation.py` module docstring | the Kiro code is synthetic-only and not connected to production until WP8 | connected through one explicit path (`adp.kiro_pipeline`, run by hand), disabled: Kiro sources `enabled:false`, EXECUTE refused while a source is disabled | all negative checks in the file are kept unchanged; `test_kiro_modules_reach_production_modules_only_through_the_wp8a_allow_list` and `test_kiro_pipeline_is_explicit_only_and_defaults_to_dry_run` (new) pin the connection |
| `test_adp_extensibility.py::test_kiro_name_appears_only_in_the_reviewed_files` (`ALLOWED_KIRO`) | the word kiro appears only in the listed modules | the same, plus the new reviewed module `kiro_pipeline.py` | no assertion changed, one entry added |
| (no existing test changed) `test_no_production_module_or_script_imports_a_kiro_module`, `test_the_production_cli_has_no_kiro_command...`, `test_runtime_gate_and_delivery_gate_modules_do_not_know_the_kiro_modules`, `test_kiro_run_state_is_not_the_production_run_state`, `test_every_kiro_source_is_disabled...` | unchanged | unchanged (still hold) | `test_adp_wp8a_pipeline.py` (new): limits, carry-over, NO_UPDATES, incomplete collection, DRY_RUN default, EXECUTE refusal, identity isolation, prompt generation (stale stop, bound new target, old artifacts kept, no bulk regeneration, resume mismatch) |
| prompt generation tests of `test_adp_wp72_*` (`DR.PROMPT_GENERATION`) | `adp-kiro-analysis/v1\|adp-kiro-analysis-input/v1` | the same plus `\|prompt-contract-v3-u` (current main generation) | tests compare to the constant, none changed |

## 6. WP8-A5/A6/A7: agent contract and synthetic end-to-end

No production file and no existing test changed. Old contract = new contract for every existing test.

| Test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| (no existing test changed) `test_adp_dual.py`, `test_adp_delivery.py`, `test_adp_permission_gate.py`, site Kiro tests (`kiro-page`, `kiro-harness`, `kiro-a11y`, which already cover the JA/EN rendering) | unchanged | unchanged | `test_adp_wp8a_agent_contract.py` (new): agent launch failure and single-agent fallback attempts stop the run, FACT/INFERENCE/UNKNOWN, ja/en consistency, prompt injection as data, synthetic records refused in EXECUTE, no Kiro-specific agent or delivery module. `test_adp_wp8a_e2e.py` (new): NO_UPDATES, open PR carry-over, budget exceeded, HTTP 403/429, Permission Gate deny, incomplete collection, prompt generation mismatch, delivery failure, Quality REVIEW/BLOCK, artifact mismatch, resume duplicate, gate bypass, synthetic data in production, all with injected transports, `SimulatedRemote` and zero remote writes |


### Registry-bound endpoint allowlist (review follow-up)

| Test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| `test_adp_wp8a_transport.py` (`make`, `test_redirect_to_an_allowlisted_url_is_followed_and_counted`, `test_cumulative_budget_resumes_from_saved_state`), `test_adp_wp8a_permission.py` (`transport`, gate and revocation tests), `test_adp_wp8a_e2e.py` (`transport`) | the transport accepted any valid https endpoint from the caller | the endpoints must also be in the registry source's `endpoints`; these tests register the same endpoints (`EP`, `OLD`) in the synthetic registry through `synthetic_registry(..., endpoints=[...])`, all assertions unchanged | `test_endpoint_outside_the_registry_source_endpoints_is_rejected_even_when_the_gate_permits` (new), `test_http_client_exceptions_become_network_errors` (new) |

Confirmed only synthetically: a real Agent launch on a Scheduled Task, a real GitHub PR and a real HTTPS fetch are not verified by these tests.

## WP8-A final, Track B: common CLI and Decision (old to new)

| Old test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| `test_adp_phase2_production_isolation.py::test_the_production_cli_has_no_kiro_command_and_does_not_name_a_kiro_module` | `cli.py` names no `kiro_*` module and has no command containing "kiro" | `cli.py` has exactly one Kiro command, `kiro-run`, names only `kiro_cli`, and imports it only inside functions (lazy). Renamed `..._has_one_explicit_kiro_command_and_no_other_kiro_name` | `test_adp_kiro_cli_isolation.py`: in a clean subprocess (no PATH, proxy to a closed port) `--help`, `run-state-verify`, `run-targets-verify`, `run-state-decide` leave `sys.modules` free of any `adp.kiro_*`; only `kiro-run` loads `adp.kiro_cli`. The property is stronger than the text match: it holds at run time, not only in the source text |
| `test_adp_phase2_production_isolation.py::test_no_production_module_or_script_imports_a_kiro_module` | no non-Kiro module imports a Kiro module | same, except `cli.py` may import `kiro_cli`, and never at module level (AST check) | same file, plus `kiro_cli` added to `ALLOWED_PRODUCTION_IMPORTS` (listed modules only) |
| `test_adp_wp8a_pipeline.py::test_an_open_kiro_pr_carries_delivery_over_but_an_aidlc_pr_does_not` | only an open `adp/kiro-*` PR holds delivery | ANY open `adp/` PR holds delivery and analysis (main contract: run-prompt step 6, `delivery_run.CARRY_OPEN_PR`, shared `index.json`). Replaced by `test_any_open_adp_pr_carries_delivery_over` (parametrized, also a non-`adp/` branch does not hold) | `test_adp_kiro_cli_run.py::test_any_open_adp_pr_carries_everything_over` |
| `test_adp_wp8a_pipeline.py::test_a_candidate_with_an_open_pr_is_not_analysed_again` | an open PR of one candidate skips only that candidate | an open `adp/` PR skips every analysis; the other candidates are carried over (`SHARED_INDEX_OPEN_PR`). Replaced by `test_any_open_adp_pr_stops_analysis_as_well_as_delivery` | same |

Added behavior (no old test): `kiro_pipeline` stops on a plan whose `package_state` is not `COMPLETE` or whose required source is not `OK` even if it reports `UPDATES`. The AI-DLC tests are unchanged.

## WP8-A final, Tracks C, D, E: Kiro Agent and Delivery flow, prompt generation, operations report (old to new)

Production changes: `src/adp/kiro_cli.py` (the real bundle builder replaces the stub bundle; target sidecar; resume restore; `deliver`; `build_report`), `src/adp/kiro_pipeline.py` (`_bind` writes `record_content_sha256`, resume finding action, `source_ids` for the EXECUTE check), and four small, default-preserving hooks in shared modules: `run_state.persist(record_content_sha256=None)` and the matching `verify_item` rule, `delivery_run.run_delivery(state_keys=None)`, `cli run-state-persist` (reads `record_content_sha256` from the plan candidate, absent in every AI-DLC plan), `cli deliver --state-keys-plan`, and the Kiro branch of `run-targets-verify`. AI-DLC tests are unchanged and pass.

| Old test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| `test_adp_kiro_cli_run.py` (all, rewritten on the production planner) | plans were hand-made `kiro-upd-N` dicts, the bundle was a stub copy of the plan candidate | plans come from `adp.pipeline.plan_only` over a synthetic Kiro Crew repository (`kiro_flow_fx.World`); the bundle is built by `adp.agentic.prepare`; every old assertion is kept (three analyses of five, DRY_RUN default, EXECUTE refused, PROCESS and PUBLISH refusal, any `adp/` PR, NO_UPDATES, incomplete collection, cap mismatch, non-Kiro refusal, origin versus target hash). `NO_UPDATES` now also writes `kiro-report.txt` | `test_a_bundle_without_its_target_sidecar_or_with_a_changed_body_is_refused` (new), `test_adp_kiro_flow_e2e.py::test_a_candidate_outside_the_decision_is_never_analysed` (new run-targets-verify test for Kiro decisions) |
| `test_adp_kiro_cli_run.py::test_run_targets_verify_is_kiro_aware` | the bundle's `candidate.content_sha256` had to equal the decision's hash | for package kiro the decision's hash is the re-analysis target: the bundle keeps the ORIGIN hash and a sidecar (`kiro-target/<id>.json`) states origin, target, generation and the bundle hash. The AI-DLC comparison is unchanged | `bundle_problems` in `kiro_cli`, tests above and `test_adp_kiro_generation.py::test_a_sidecar_with_another_generation_or_target_is_refused_by_run_targets_verify` |
| `test_adp_phase2_production_isolation.py::test_no_production_module_or_script_imports_a_kiro_module_except_the_lazy_cli_entry` (inner loop) | no `kiro_*` module imports `delivery_run`, `trust` or `pipeline` | only `kiro_cli` (the explicit entry) may, because the Draft PR contract and the planner are the shared ones and no Kiro copy exists; `cli`, `scheduled`, `handoff_delivery` stay banned for every Kiro module; the other `kiro_*` modules keep the full ban | `test_kiro_modules_reach_production_modules_only_through_the_wp8a_allow_list` with the extended `kiro_cli` entry (listed modules only) |
| `test_adp_wp8a_pipeline.py` / `test_adp_wp8a_e2e.py` (resume mismatch finding) | the finding only recorded the mismatch | the finding carries `action` and `replanned_ids`: the affected candidates are re-targeted (new hash, new directory), never resumed or delivered; the assertions on the finding code are unchanged | `test_adp_kiro_generation.py::test_resume_across_a_generation_change_replans_instead_of_resuming_and_never_delivers_the_old_run` |
| (no existing test changed) `test_adp_wp8a_agent_contract.py`, `test_adp_dual.py`, `test_adp_delivery_run.py`, `test_adp_run_state.py`, `test_adp_ops07_delivery_gate.py`, `test_adp_scheduled_task.py` | AI-DLC Flow fixtures (`syn` package) | unchanged. They proved the shared code on `syn`; the Kiro tests below prove it for `package=kiro` candidates | `test_adp_kiro_flow_e2e.py` (Track C: normal path, shipped package cannot be published, single agent, copy as agent B, no stub, out of decision, changed candidate, ja/en inconsistency, ungrounded quote and new fact, Quality Gate and Candidate Gate bypass, forged approval, Delivery Gate and PUBLISH permission, synthetic record, delivery failure, open PR), `test_adp_kiro_generation.py` (Track D), `test_adp_kiro_ops_report.py` (Track E: 14 items, ten scenarios) |

Phase 2 candidate constraint versus current main: the shipped Kiro package is `COLLECTION_PARTIAL` (ide, cli, web and powers are required without a source) and a raw seed title is `TITLE_VERSION_ONLY` (BLOCK), so no shipped Kiro candidate is publishable. A BLOCK result is a diagnostic artifact for a human and is never delivered. The AI-DLC REVIEW contract is unchanged: a REVIEW candidate is still a Draft PR for human review. The synthetic tests use a temp copy of the package (source-less divisions not required, `display_name` "Kiro Crew"); `packages/kiro/package.json`, `sources.json`, `.github/` and the Scheduled Task definitions are unchanged.

Not verified (synthetic or unreachable from here): a real Agent launch on a Scheduled Task, real GitHub reads and writes, gateway authenticity (stays `NOT_VERIFIABLE`), the Kiro UI (`kiro_view` consumes `adp-kiro-analysis/v1` statements, which the shared record pipeline does not produce, and the site is not driven from the CLI).

## WP8-A final integration, review round 2: Track A on the path production uses (old to new)

Production changes: `src/adp/kiro_cli.py` (`TransportClient`: a GET-only client over `net_transport.NetTransport`, one transport per Kiro GitHub source in scope, one shared cumulative `Budget`; `kiro-run` uses it whenever no client is injected, opens and closes the Kiro run state through `kiro_net_state`, refuses on a saved 403/429 stop, reports `API_REQUESTS` only from its own measured requests; `deliver_guard`), `src/adp/kiro_net_state.py` (`resume_after_acknowledgement`), `src/adp/net_transport.py` (contents shape decided before tags/releases, unknown `api.github.com` shapes refused, TLS handshake driven under the total deadline), `src/adp/cli.py` (`--request-budget`, lazy Kiro guard in `deliver`). The `gh` subprocess client (`GhApiClient`) is no longer used by `kiro-run`. `sources.json`, `.github/` and the Scheduled Task definitions are unchanged.

| Old test | Old contract | New contract | Replacement verification |
|---|---|---|---|
| `test_adp_phase2_production_isolation.py::test_only_kiro_collect_defines_the_request_budget_hooks` | only `kiro_collect.py` defines `budget_remaining` / `check_budget` | `kiro_cli.py` (`TransportClient`) defines them too; no other module may, and `GhApiClient` still has none | same test, expected list `["kiro_cli.py", "kiro_collect.py"]`; `test_the_adapter_budget_hook_is_a_no_op_for_the_production_ai_dlc_client` is unchanged |
| `test_adp_phase2_production_isolation.py::ALLOWED_PRODUCTION_IMPORTS["kiro_cli"]` | `kiro_cli` imports no transport module | `kiro_cli` may import `net_transport` (the guarded transport) | same allow-list, one entry added; the ban list for every other `kiro_*` module is unchanged |
| `test_adp_wp8a_netfinal.py` fakes `Ctx.wrap_socket`, `FakeSock` | `wrap_socket(sock, server_hostname)` ran the handshake | the opener calls `wrap_socket(..., do_handshake_on_connect=False)` and drives `do_handshake()` itself under the total deadline; the fake accepts the keyword and has a no-op `do_handshake`. No assertion was changed | `test_adp_wp8a_realpath.py` TLS tests (slow read-wants, write-wants, completing handshake, handshake that ends past the deadline) |
| `net_transport._github_metadata` (no test pinned the order) | the last path segment `tags` or `releases` decided the shape before `/contents/` | the `contents/` shape is decided first (anchored to `repos/<o>/<r>/contents/`); a directory listing is reduced without `content`; an unknown `api.github.com` shape is refused (`RESPONSE_INVALID`) instead of returned unreduced | `test_a_contents_file_named_tags_or_releases...`, `test_a_contents_directory_named...`, `test_real_tag_and_release_lists_are_still_reduced...`, `test_an_unknown_api_github_shape_is_refused...` |

New tests, all in `tests/adp/test_adp_wp8a_realpath.py` (no socket, no DNS, no `gh`: an injected opener over the synthetic world; `GhApiClient` construction fails the test):

| Requirement | Test |
|---|---|
| kiro-run collects through the transport; release body never reaches the adapters; measured `API_REQUESTS` and the count in the Kiro run state | `test_kiro_run_collects_through_the_transport_and_reports_measured_requests`, `test_release_body_never_reaches_the_adapters_on_the_real_path`, `test_an_injected_client_is_not_a_measured_transport_and_reports_not_measured` |
| EXECUTE stays refused, no request while the sources are disabled | `test_the_shipped_state_refuses_before_any_request_on_the_real_path` |
| cumulative budget, checked before each request, 0 requests over budget, across restarts | `test_budget_is_checked_before_each_request...`, `test_the_budget_is_cumulative_over_restarts`, `test_a_negative_budget_is_refused`, `test_the_transport_client_stops_before_the_opener_when_the_budget_is_spent` |
| 403/429 persisted with Retry-After, no retry, refused after restart and after Retry-After until the existing acknowledgement | `test_a_403_or_429_on_the_real_path_is_persisted_and_refuses_the_next_run`, `test_the_stop_is_cleared_only_by_the_existing_acknowledgement`, `test_after_a_stop_no_other_source_of_the_transport_client_sends_a_request` |
| the state of a foreign source keeps its ids | `test_a_foreign_saved_state_is_not_reused_with_other_ids_by_accident` |
| `cli deliver --package kiro` enforces PUBLISH, dual evidence, plan binding and `--state-keys-plan`; `--local-enable` cannot reach EXECUTE; other packages are untouched | `test_generic_deliver_*`, `test_the_non_kiro_deliver_command_is_untouched_by_the_guard` |

Mutation check of these boundaries (`.agents/tasks/task-wp8a-final-integration/scratch/mutate2.py`, one script, throwaway clone): 26 of 26 mutants killed. The first run had 3 survivors (other sources not stopped after a 403, write-wait handshake, a redundant deadline check). Two tests were added and the redundant check was removed.

Review round 3 (the `plan` step, `API_REQUESTS`, DRY_RUN wording). `adp.cli plan --package kiro` now builds the same `TransportClient` through a lazy `pkg == "kiro"` hook (`kiro_cli.plan_client`), with `--state-root` (required for Kiro) and `--request-budget`. Other packages keep the `gh` client and the same code path. Own-repo state reads (`--repo`) still use `gh` because they are not registry sources. `kiro-run` reports `API_REQUESTS: NOT_MEASURED` always (the `API_REQUESTS_BUNDLE_STAGE_ONLY` marker is removed); `requests_in_bundle_stage` and `requests_total` stay in `kiro-run.json`. The pilot plan section 10 now states that DRY_RUN sends metered requests and writes the local Kiro run state when a source is enabled.

| Old | New |
|---|---|
| `test_kiro_run_collects_through_the_transport_and_reports_measured_requests` asserted `API_REQUESTS == str(n)` and the bundle-stage marker | asserts `NOT_MEASURED`, `requests_in_bundle_stage == n` and the persisted `requests_total` |
| `test_budget_is_checked_before_each_request...` asserted `API_REQUESTS == "1"` | asserts `NOT_MEASURED`; the budget assertions are unchanged |

| Requirement | Test |
|---|---|
| plan requests go through the transport and count in the state | `test_plan_collects_through_the_transport_and_counts_in_the_state` |
| plan 403/429 persisted, no retry, refuses the next plan and the next kiro-run | `test_a_plan_403_or_429_is_persisted_and_refuses_the_next_plan_and_kiro_run` |
| one budget for plan and kiro-run; a plan over the budget sends nothing | `test_the_budget_is_shared_between_plan_and_kiro_run` |
| Kiro plan needs `--state-root`; other packages keep `GhApiClient` | `test_plan_for_kiro_requires_a_state_root_and_never_uses_gh`, `test_plan_of_another_package_still_uses_the_gh_client` |

Not verified: real HTTPS against `api.github.com` and a real certificate handshake.

## WP8-A final integration, review round 4: no `gh` reads of Kiro sources in other commands

Superseded for `analyze-prepare` by round 5 below. `src/adp/cli.py`: `analyze-prepare --package kiro` and `handoff-refetch --package kiro` without `--files-dir` were refused (exit 2, message names `kiro-run`) before any client, registry read or request. Chosen over routing through the transport because the pilot already runs Kiro through `kiro-run`/`plan`, and the transport state hook needs `--state-root`, which these commands lack. Other packages and the offline `--files-dir` refetch are unchanged. No existing test changed. Item 3 is documented in `wp8b-pilot-plan.md` section 10 (own-repo `--repo` reads are outside the 3-request cap; `run-prompt.md` step 5 consequence).

| Requirement | Test (`tests/adp/test_adp_wp8a_realpath.py`) |
|---|---|
| analyze-prepare refuses Kiro with no client and no request | `test_analyze_prepare_refuses_kiro_before_any_client_or_request` |
| handoff-refetch refuses Kiro without `--files-dir`; offline form not blocked by the guard | `test_handoff_refetch_refuses_kiro_without_files_dir_before_any_client`, `test_handoff_refetch_with_files_dir_for_kiro_is_not_refused_by_the_guard` |
| other packages untouched | `test_analyze_prepare_of_another_package_is_not_refused_by_the_kiro_guard` |


## WP8-A final integration, review round 5

### analyze-prepare for Kiro (contract change)

| Old contract | New contract | Replacement test (`tests/adp/test_adp_wp8a_realpath.py`) |
|---|---|---|
| `analyze-prepare --package kiro` exits 2 and names `kiro-run`, before any client or request (`test_analyze_prepare_refuses_kiro_before_any_client_or_request`) | It is connected to the common CLI through the metered transport. Without `--state-root`: exit 2, no client, request or file. With every Kiro source disabled or without PROCESS: exit 1 `PERMISSION_REFUSED`, no client, request or file. With a permitted source: it collects through `TransportClient`, writes `analysis-input/`, counts requests in the Kiro run state, honours the cumulative `--request-budget` and persists a 403/429 stop (exit 1, next run refused before any request). `GhApiClient` is never built for Kiro without `--repo` | `test_analyze_prepare_for_kiro_requires_a_state_root_before_any_client_or_request`, `test_analyze_prepare_for_kiro_checks_the_state_root_before_the_permission_gate`, `test_analyze_prepare_for_kiro_is_refused_while_the_sources_are_disabled`, `test_analyze_prepare_for_kiro_needs_the_process_permission`, `test_analyze_prepare_for_kiro_collects_through_the_metered_transport`, `test_analyze_prepare_for_kiro_respects_the_cumulative_budget_and_a_persisted_stop`, `test_analyze_prepare_for_kiro_never_uses_gh` |

The old test is replaced, not weakened: every refusal it proved (no request and no client when Kiro cannot be processed) is still asserted, and the permitted path adds the budget, stop and state guarantees. `test_analyze_prepare_of_another_package_is_not_refused_by_the_kiro_guard` and the `handoff-refetch` tests are unchanged. `handoff-refetch --package kiro` without `--files-dir` stays refused.

### `cli._deliver --execute` for Kiro (new, `tests/adp/test_adp_wp8a_deliver_cli.py`)

Only the external boundary is injected: the git and gh results read by `trust.evaluate_delivery_gate`, `remote_state.load_remote_state`, and the remote (`delivery.GhApiRemote` is replaced by a factory that returns `SimulatedRemote` and records the constructor arguments). The guard, the Delivery Gate verdict, the Quality Gate result re-check and the Candidate Gate are production code observed by call-through spies.

| Requirement | Test |
|---|---|
| order guard -> Delivery Gate -> remote -> Candidate Gate -> branch write and one Draft PR; remote built write-enabled with `WRITE_CONDITIONS_MET` | `test_execute_runs_guard_then_delivery_gate_then_candidate_gate_then_the_remote_and_creates_one_draft_pr` |
| no PUBLISH permission: refused before the gate and any remote | `test_execute_without_publish_permission_is_refused_before_the_gate_and_any_remote_call` |
| Kiro sources disabled (shipped registry): refused before any remote | `test_execute_with_every_kiro_source_disabled_is_refused_before_any_remote_call` |
| `--expect-dual`, plan required, no `--local-enable` | `test_execute_order_guard_refuses_before_the_gate_and_the_remote` |
| plan that does not bind the run directory | `test_execute_with_a_plan_that_does_not_bind_the_run_directory_is_refused` |
| writes env missing | `test_execute_without_the_writes_env_is_refused_and_no_remote_is_built` |
| Delivery Gate BLOCK (tip, repo id, dirty tree) stops before the remote | `test_a_blocked_delivery_gate_stops_before_the_remote` |
| Candidate Gate BLOCK after the Delivery Gate writes nothing | `test_a_candidate_gate_block_after_the_delivery_gate_writes_nothing_to_the_remote` |

Not verified: a real `gh api` write.

### Kiro UI link (new, `tests/adp/test_adp_wp8a_kiro_view.py`, `src/adp/kiro_view_adapter.py`)

| Requirement | Test |
|---|---|
| the delivered record becomes a valid `adp-kiro-view/v1` item (12 axes, anchors are verbatim record excerpts, statement texts are record claim texts, availability UNKNOWN) | `test_the_delivered_record_becomes_a_valid_kiro_view_item` |
| synthetic mode only, written only outside the repository | `test_the_view_is_written_only_outside_the_repository_and_is_always_synthetic` |
| declared scope and REDISTRIBUTE still required by the view | `test_the_view_still_demands_a_valid_declared_scope_and_the_permissions` |
| the adapter invents nothing: a tampered quote, an unmapped section, a non-Kiro record, an unknown division are refused | `test_the_adapter_invents_nothing_a_tampered_record_is_refused` |
| default build inputs untouched | `test_the_default_build_inputs_are_untouched_by_the_chain` |

Module lists updated (additions only, nothing relaxed): `test_adp_extensibility.py` ALLOWED_KIRO and `test_adp_phase2_production_isolation.py` ALLOWED_PRODUCTION_IMPORTS gain `kiro_view_adapter`. The module docstring of `test_adp_kiro_flow_e2e.py` now points to the new tests.

Not verified: the rendered Kiro page. The shipped package limits (`COLLECTION_PARTIAL`, `TITLE_VERSION_ONLY`) are documented in `wp8b-pilot-plan.md` section 11.

## WP8a collection-first round: old to new test mapping

No test was deleted, skipped or weakened. An assertion that stated the permission-first rule was replaced by one that states the collection-first rule, with the same subject. Tests that pin the strict rule still exist (`evaluate_strict`, `permit_strict`, REDISTRIBUTE).

| Old assertion | New assertion | Where |
|---|---|---|
| A source without a recorded permission is refused for ACQUIRE, PROCESS, PUBLISH (`PERMITTED` only) | Allowed with `COLLECTABLE_PERMISSION_UNCONFIRMED`. `PERMITTED` still needs GRANTED plus valid evidence. Known prohibition, OUT_OF_SCOPE, disabled, NOT_GRANTED, robots DISALLOWED are refused. REDISTRIBUTE stays strict | `tests/adp/test_adp_collection_first.py` and the gate tests |
| Consumers compare `code == PERMITTED` | Consumers test `d.allowed` or `ALLOWED_CODES` | `kiro_review.py` and its tests |
| Package state `COLLECTION_PARTIAL` always stops | Accepted when every REQUIRED source is `OK` with an exhaustive scope. A failed, disabled or LIMITED required source still stops | `tests/adp/test_adp_wp8a_pipeline.py` and per division tests |
| A scope declaration names every source of a division | Names every non-AUXILIARY source. A named source must be `OK` | `tests/adp/test_adp_wp8a_kiro_view.py` |
| Kiro view is always SYNTHETIC (`REAL_VIEW_NOT_SUPPORTED`) | A REAL view is accepted only when bound to records published on `main` | `tests/adp/test_adp_wp8a_kiro_view_real.py`, `site/tests/kiro-real-published.test.ts` |
| UI wording Permission Pending, Permission Granted | In Scope, Out of Scope. `ui-hardening.test.ts` sourceCounts and `round3-review.test.ts` counts updated | `site/tests/scope-labels.test.ts` |
| Request budget could be raised by a later process | A different value is refused (`BUDGET_CONFLICT`). A new Run takes a new budget | `tests/adp/test_adp_wp8a_realpath.py::test_the_budget_is_cumulative_over_restarts` |
| No title field in the agent output | Optional `title {en, ja}`, section T | `tests/adp/test_adp_wp8a_title_prompt_contract.py` |

Mutation checks of these boundaries (one textual mutation at a time in a throwaway clone, killed when a test fails): first run 12 survivors, each answered by a new test, none weakened; final run 52 mutations in the permission gate, registry check_stage, Kiro pipeline, scope declaration, package role override, agentic title check and net state: 52 killed, 0 survived; REAL view re-run 20 mutations (19 refusal codes plus a record missing from the index): 20 killed, 0 survived. The open prohibition guard (`prohibition_review`) has its own mutation: removing the structured check fails 3 tests.

## WP8-B Track C: fixed hash to property checks (C3)

No test was deleted, skipped or weakened. Artifact integrity hashes (evidence, approvals, published data, ledgers, historical prompt contract generations verified in git) are kept.

| Old assertion | New assertion | Where |
|---|---|---|
| `test_common_prompts_are_byte_identical_to_the_pre_title_contract` (SHA-256 of `run-prompt.md`, the four role prompts of `aidlc.json` and `kiro.json`) | `test_common_prompts_keep_the_aidlc_execution_contract`: the six sections of `run-prompt.md` once and in order, the 17 steps, the AI-DLC state root `<WORK>/state`, the 14 report items, no product value (`kiro-state`, `scheduled-task-parameters`, `section T`) in the common steps, role prompts with the `<WORK>/agentic/` inputs and `<ROLE>`, and the same role prompts for both packages | `tests/adp/test_adp_wp8a_title_prompt_contract.py` |
| (new, same subject) AI-DLC definition is unchanged by Kiro parameters | `test_aidlc_effective_definition_is_unaffected_by_kiro_parameter_loading`, `test_aidlc_json_keeps_its_execution_contract_properties` (dual method, forbidden fallbacks, flow, run state, run parameters) | `tests/adp/test_adp_wp8b_scheduled_params.py` |

The pins of the historical prompt contract generations (`test_scheduled_task_definitions_are_unchanged`, `test_adp_scheduled_definition_generations.py`) hash git objects at fixed commits, not the working files. They stay.

## WP8-B A3: expired evidence (explicit time-limited grant vs stale confirmation)

No test was deleted, skipped or weakened. Tests that encoded "any expired evidence is allowed as UNCONFIRMED" were replaced by property tests of the new contract: an expired explicit time-limited grant is refused, a stale confirmation stays collectable and keeps its conditions.

| Old contract | New contract | Replacement test |
|---|---|---|
| `test_adp_wp71_ops::test_expired_or_absent_acquire_evidence_is_not_a_gate_denial`: expired or absent ACQUIRE evidence is allowed as `COLLECTABLE_PERMISSION_UNCONFIRMED` | absent or stale evidence is allowed; an expired permitting-basis grant is refused (`EVIDENCE_EXPIRED`) and `GATE_DENIALS[expired]` refuses the approval again | `test_absent_or_stale_acquire_evidence_is_not_a_gate_denial_but_an_expired_grant_is`, `test_gate_denial_refuses_the_approval[expired]` |
| `test_adp_wp71_permission` `test_malformed_acquire_record_is_refused_by_the_adapters[expired]` and `test_malformed_later_stage_record_is_refused_by_analysis_and_view[PROCESS-expired]`, `[PUBLISH-expired]`: `expired` is an absence case, allowed | `expired` (permitting basis) is refused by the adapters, analysis and view; the absence case is now `stale_confirmation` (expired, human decision only) | the same parametrised tests, `MALFORMED["stale_confirmation"]` in `ABSENCE_CASES` |
| `test_adp_collection_first_consistency::test_expired_evidence_stays_unconfirmed_and_collectable`, `test_expired_grant_keeps_its_unsatisfied_conditions`, `test_expired_grant_is_still_not_a_redistribution_permission`, `test_expired_evidence_still_allows_display_without_conditions_but_not_with_unmet_ones` | expired grant refused at ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE, registry check and display for every permitting basis, state and condition set; stale confirmation allowed with its unmet conditions still binding; known prohibitions survive both kinds; never a redistribution permission | `test_expired_explicit_time_limited_grant_is_refused_at_every_stage`, `..._in_the_display_rule`, `test_a_grant_still_inside_its_period_is_not_expired`, `test_stale_confirmation_without_a_time_limited_grant_stays_unconfirmed_and_collectable`, `test_stale_confirmation_keeps_its_unsatisfied_conditions`, `test_known_prohibitions_survive_expired_evidence_of_either_kind`, `test_expired_evidence_never_becomes_a_redistribution_permission` |
| `test_adp_wp8b_mutation_kills` expired-grant tests: a HUMAN_DECISION expired record with unmet conditions is allowed; an expired LICENSE grant with unmet conditions is `CONDITIONS_UNSATISFIED`; `check_stage` allows an expired grant | stale + unmet conditions is `CONDITIONS_UNSATISFIED` (detail `EVIDENCE_STALE`); expired grant is `EVIDENCE_EXPIRED`; `check_stage` refuses an expired grant and allows a stale one | the same three tests, edited |
| `site/tests/kiro-real-published.test.ts` "an expired time-limited grant keeps its unmet conditions" and `product-view-displayable-edges.test.ts` "only a permitting basis makes a grant count as expired" | `sourceDisplayable` refuses an expired grant (also when the publication state is GRANTED) and a revoked record under GRANTED; a stale confirmation keeps its unmet conditions | the same files, edited and extended |
| `tokens_not_printed` in `scripts/wp8b_pilot1.py` was added to the passed list without a check | a real probe (redactor, recorder, opener) runs before any request | `test_adp_wp8b_pilot1.py` token tests |

