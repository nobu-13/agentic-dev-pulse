# Phase 2 compatibility (WP12, updated by Phase 1.1 recovery WP5)

Target: PR #18, branch `feat/phase2-kiro-information-pipeline`. Merge base with this branch and with `main`: `e2aea21`. Everything below was read with `git fetch` and run in an isolated clone (`/projects/sandbox/_p2_trial/repo`, outside this repository). Nothing was pushed, and nothing in PR #18 was edited.

PR #18 head: `git ls-remote` returned `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e` at the start and at the end of the trial. The briefing named `d1f2100`, and an earlier version of this document named `bb2325c`. The branch moved by its own commits before the trial (last commit 2026-12-13T01:17:28Z). The "head still d1f2100" check cannot hold; what holds is that the head did not change during this work.

## Where the guard is and why it rejects `docs/evidence/phase-1.1/`

`src/adp/evidence_guard.py` (new in PR #18, 734 lines). `check_evidence` walks `docs/evidence`. A regular file outside `docs/evidence/phase-2/` is accepted only if it is in the past-evidence manifest or the phase-1 extended manifest (1540 files in all). Every other file is `UNEXPECTED_FILE`. In an uncommitted merge `git status` also reports each file as `PORCELAIN_PHASE1`. The `phase1_prefixes` argument grants nothing (WP2b.1). Phase 1.1 has 187+ files that exist in no manifest, so the guard rejects all of them. `FROZEN_ROOTS` does not match `phase-1.1` (git pathspecs match whole components), so no `FROZEN_CHANGED_VS_BASE` appears.

## Trial and result

Snapshot of this branch's working tree (on top of `c01ebed`) merged into the PR #18 head. Machine-readable record: `docs/evidence/phase-1.1/content-quality-hardening/phase2-trial/trial-results.json`.

| Step | Result |
|---|---|
| Textual conflict | 1 file: `tests/adp/test_adp_technical_evidence_audit.py` (one hunk). Resolved with the Phase 2 side verbatim |
| Merged, no patch | 8 failed, 3417 passed, 2 skipped. 3 evidence tests: `test_meta_real_tree_has_no_violations`, `test_P07_real_tree_strict_check`, `test_past_evidence_is_byte_identical_to_the_baseline_commit`. 1 prompt contract test and 4 script audit tests |
| Merged, with `evidence-guard-phase11.patch.txt` | 5 failed, 3438 passed, 2 skipped. The 3 evidence tests pass, 18 new tests pass. The 5 left are the prompt contract test and the 4 script audit tests |

The 5 remaining failures are steps 7 and 8 of `docs/design/phase-2/integration-readiness/conflict-resolution-plan.md`. They are not fixed by this patch and were not fixed here:

- `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical`: pins `docs/ops/agentic-analysis-instructions.md` and `run-prompt.md` (changed by Phase 1.1 before this work). **New with this work:** it also pins the blob of `src/adp/agentic.py`, which now keeps `basis_i18n` (blob `008d981236aa381d0b06213c9ba68424f867dc72`, was `8f4409216a0c...`). `step7-prompt-pins.patch.txt` updates the three values; with it `test_adp_wp5_analysis.py` passes (58 passed, that file only). The golden bundle and record hashes did not change.
- 4 script audit tests (`test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py`): the audit counts 43 scripts, the tree has more, among them the Phase 1.1 scripts and now `scripts/phase1_1_legacy_revisions.py`. This needs a reviewed audit revision (`script-classification.md` in PR #18). Not attempted.

## The guard patch

`phase2-trial/evidence-guard-phase11.patch.txt` (`.txt` so that the Phase 2 guard accepts the file under its own extension list). It changes `src/adp/evidence_guard.py`, `tests/adp/test_adp_technical_evidence_audit.py` and adds `tests/adp/test_adp_evidence_guard_phase11.py`.

Rule: Phase 1.1 evidence is append-only against the merge base.

| Case | Verdict |
|---|---|
| New file under `docs/evidence/phase-1.1/<slug>/...` (uncommitted, staged, committed) with extension `.json .md .txt .csv .png .mjs .log`, a valid path, at most 1 MiB, no secret pattern | accepted |
| A file the merge base already has: modified, deleted, replaced (symlink, case variant) or renamed | `PHASE11_CHANGED_VS_BASE` (committed), `PORCELAIN_PHASE11` (uncommitted), `SYMLINK_OR_SPECIAL`, `CASE_COLLISION` |
| Bad directory, extension or path (`P11_DIR_INVALID`, `EXT_NOT_ALLOWED`, `PATH_INVALID`), secret in a text file (`CONTENT_SCAN`) | rejected |
| Phase 0/1 files | unchanged: `PHASE1_MODIFIED`, `FROZEN_CHANGED_VS_BASE`; `FROZEN_ROOTS` and `PHASE1_PREFIXES` unchanged and still grant nothing |

Why this and not the options of the earlier version: it needs no move of Phase 1.1 files (option A, C) and does not add Phase 1.1 to a legacy prefix list (which the Phase 2 conflict plan rejects). It differs from the ledger design in `evidence-governance-design.md` (a `adp-evidence-ledger/v2` file registered from the merged `main` commit): it has no registration and no pinned tree id, so it cannot detect a Phase 1.1 file changed while the branch is still unmerged (the base does not have it yet), nor history rewrite. Once `main` contains Phase 1.1, any later change of a file is rejected. The ledger can replace this rule later without conflict; the new tests would then move to the ledger regime. `.log` is allowed because 25 logs exist in the tree; the Phase 2 design has it as open decision D-E1.

## Required changes and application order

PR #18 is not edited by this program. A human decides when and where these apply, on the integration branch of the Phase 2 plan.

1. Merge Phase 1.1 (PR #19) into `main` first. The guard then sees Phase 1.1 files at the merge base and protects them.
2. On the integration branch: merge `main` with the Phase 2 side for `test_adp_technical_evidence_audit.py` (plan step 5). Expected: the 8 failures above.
3. Apply `evidence-guard-phase11.patch.txt` (plan step 6, replaces the ledger work or precedes it). Expected: 5 failures.
4. Apply `step7-prompt-pins.patch.txt` after a human review of the prompt contract change (plan step 7). Expected: 4 failures.
5. Script audit revision (plan step 8). Expected: 0 failures. Not done and not verified here.

## Shared pipeline changes that a Phase 2 pipeline touches

| Phase 1.1 item | Phase 2 impact |
|---|---|
| Publication contract 2 (`publish_check`, `generator_contracts`) | A Kiro record is judged by `PHASE11_RULES` like any new revision. An INFERENCE claim needs `basis_i18n.ja`. The Kiro analysis path (`kiro_analysis.py`) was not examined for whether it writes `basis_i18n`; NOT_EXECUTED. A Kiro record without it is refused at publication |
| `aws_impact_class` (optional claim field) | Optional. Kiro records can use `UNDETERMINED` |
| Glossary, `reader_view.py`, approval wording | Package neutral; Kiro needs its own glossary file |
| `agentic.py` keeps `basis_i18n` | Changes a file that PR #18 pins (see step 7) |

## Not checked

PR #18 CI results. A rebase of PR #18. The Kiro pipeline code. The full suite on the merged tree after step 7 and step 8.
