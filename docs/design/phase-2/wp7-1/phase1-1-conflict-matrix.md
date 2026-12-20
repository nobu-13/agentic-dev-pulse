# Phase 1.1 parallel development conflict matrix (WP7.1, update of the overnight matrix)

Read only. No push, merge, cherry-pick or rebase involving Phase 1.1 was done. The trial merge ran in a detached throwaway worktree outside the branch, and the worktree was removed.

## State

| Item | At WP7.1 start (2026-12-12 ~22:20 UTC) | At WP7.1 end |
| --- | --- | --- |
| Phase 1.1 branch | not on origin; status UNKNOWN (not assumed inactive) | `origin/feat/phase1.1-content-quality-hardening` at `8c82fd2d2833f62d00cac60c99466827a96ce5c9` (first seen on the fetch before the first WP7.1 push; its latest commit is dated 2026-12-12 22:36:59 UTC) |
| Phase 1.1 PR | none visible | PR #19 "Phase 1.1: content quality & production hardening", draft, base `main` |
| origin/main | `e2aea21` | `e2aea21` (unchanged; merge base of both branches) |
| Phase 2 remote head | `86fb45d` | pushed by this WP only (`d1f2100`, `6ac5255`, final) |

Phase 1.1 changes 302 files against main. It changes:

- 7 modules under `src/adp/`, including `pinning.py` and `quality.py`;
- 3 schemas (`agentic-analysis`, `aws-impact-taxonomy`, `update-record-v2`);
- `packages/aidlc/*` and `packages/kiro/package.json`;
- `docs/ops/` (agentic instructions, analytics, `scheduled-tasks/run-prompt.md`);
- about 40 site files, including `Base.astro`, `global.css`, `astro.config.mjs`, many components and lib files, and the browser tests;
- 18 scripts;
- tests, and about 270 files under the new `docs/evidence/phase-1.1/` and `docs/design/phase-1.1/`.

## Matrix

| Area | Phase 2 (this branch) | Phase 1.1 | Textual conflict | Semantic risk |
| --- | --- | --- | --- | --- |
| `src/adp/` | new `kiro_*.py`, `permission_gate.py`; additive `registry.py` | `aws_impact`, `glossary`, `lang_residue`, `pinning`, `quality`, `reader_view`, `source_proposal` | none | Low. `kiro_pinning` and `kiro_division` import `adp.pinning`. Phase 1.1 changes 7 lines there. Not re-verified on the merge because the full suite was run on a trial merge only (see below) |
| `schemas/` | new `kiro-*.schema.json`, additive `sources.schema.json` | three other schemas | none | Low |
| `sources.json` | unchanged | unchanged | none | none |
| `packages/` | unchanged | `packages/kiro/package.json` wording (notes, `_ja` fields), `packages/aidlc/*` | none | Low. Kiro package notes say "No Kiro update is published yet", which matches Phase 2 (no publication) |
| `site/` | `ProductViewPage.astro`, Kiro pages and lib, Kiro tests, `display-names.ts` (overnight) | shared layout, CSS, components, lib, analytics | none | Medium. Kiro page uses the shared layout and CSS tokens, which Phase 1.1 changes. Kiro contrast and a11y tests were not run on the merged tree |
| `.github/` | unchanged | unchanged | none | none |
| `docs/ops/` | `kiro-operations-runbook.md` | `agentic-analysis-instructions.md`, `analytics.md`, `scheduled-tasks/run-prompt.md` | none | Pinned hash conflict (below) |
| `scripts/` | unchanged | 18 new scripts | none | Phase 2 WP6 audit pins the script list (43 scripts) |
| `docs/evidence/` | phase-2 only (append via ledger) | new `docs/evidence/phase-1.1/` | none | High. The Phase 2 evidence guard treats every file outside `phase-2/` as frozen Phase 0/1 evidence |
| `docs/evidence/phase-2/ledger.json` | appended | not touched | none | none |
| `tests/adp/test_adp_technical_evidence_audit.py` | WP2b changed the prefix check | adds `docs/evidence/phase-1.1/` to the same line | **CONFLICT** | needs a joint decision |

## Trial merge (`d1f2100` + Phase 1.1 `8c82fd2`, detached worktree, `--no-commit`)

- One textual conflict: `tests/adp/test_adp_technical_evidence_audit.py`, same line edited on both sides.
- After a union resolution (both prefixes), the full suite gave 3122 passed, 12 failed, 2 skipped, 789 subtests. The 12 failures:

| Test | Cause |
| --- | --- |
| `test_adp_evidence_guard.py::test_meta_phase1_prefixes_and_manifest_are_pinned` | union resolution added `phase-1.1/` to the pinned prefix tuple |
| `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations` | 374 Phase 1.1 evidence files are `UNEXPECTED_FILE` for the Phase 2 guard |
| `test_adp_evidence_guard_strict.py::test_S18_committed_addition_under_a_legacy_prefix[docs/evidence/phase-1.1/]` | same guard rule |
| `test_adp_evidence_guard_strict.py::test_P07_real_tree_strict_check` | same guard rule (CI uses strict mode) |
| `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` | same guard rule through `evidence_guard.check_evidence` |
| `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | Phase 1.1 changes `docs/ops/agentic-analysis-instructions.md`, pinned by WP5 |
| `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once`, `::test_scripts_dir_unchanged_by_wp6` | 18 new Phase 1.1 scripts are not in the WP6 audit |
| `test_adp_wp6_review_r1.py` (3 tests) | same script audit |
| `test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged` | it checked `git status` of the whole `docs/ops/scheduled-tasks/` directory, and the uncommitted merge showed `run-prompt.md`. Fixed on this branch (`0e23de7`): the test now pins only `kiro.json`, by sha256 (unchanged since `bb2325c`) and by `git status` of that file |

None of the 12 come from a Phase 2 runtime defect. They are Phase 2 guard and pin tests that assume the Phase 0/1 tree, the AI-DLC prompt contract and the script set are frozen, while Phase 1.1 extends all three.

## Avoided

- No shared module, shared site file, workflow, script or Phase 1.1 file was edited in WP7.1.
- Phase 1.1's `packages/kiro/package.json`, `pinning.py` and site layout were not touched.
- The scheduled-task pin was narrowed so a Phase 1.1 edit of `run-prompt.md` does not fail it, without loosening the `kiro.json` check.

## Unresolved (human decision, see FINAL_REPORT_JA.md)

1. **Merge order.** Recommended: Phase 1.1 to main first. Then integrate Phase 2 on a separate integration branch, re-run the full suite, strict guard and site tests there, and only then update PR #18.
2. **Phase 1.1 evidence in the Phase 2 guard.** The guard must learn a rule for `docs/evidence/phase-1.1/`. Options: frozen with a new manifest, or append-only under its own ledger. This is an evidence-governance decision. It also decides how to resolve the conflicting line in `test_adp_technical_evidence_audit.py`.
3. **AI-DLC prompt contract pin.** WP5 pins `agentic-analysis-instructions.md` as AI-DLC compatibility evidence. After Phase 1.1 the expected hash must be updated to the reviewed Phase 1.1 version.
4. **WP6 script audit.** The 18 new Phase 1.1 scripts need to be classified (write targets) before the audit pin is updated.

The success of this branch alone (CI green) is not success after integration with Phase 1.1. Integration is not verified.
