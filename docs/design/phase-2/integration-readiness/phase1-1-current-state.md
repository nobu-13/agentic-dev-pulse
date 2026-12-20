# Integration readiness: Phase 1.1 current state (read only)

Status: documents only. Nothing in Phase 1.1, PR #19, PR #18 or the Phase 2 work tree was changed. Phase 1.1 files were read with `git show` from the remote ref. All runs happened in a detached throwaway worktree outside the repository, which was removed afterwards.

Labels: **VERIFIED** (read or run in this session), **INFERENCE** (reasoned, not run), **UNKNOWN** (the repository does not say), **NOT_EXECUTED** (a check that needs a run that was not done).

Session time: 2026-12-13, about 00:40 to 01:20 UTC.

## 1. Refs, PR and CI

| Item | Value | Label |
| --- | --- | --- |
| Phase 1.1 branch | `origin/feat/phase1.1-content-quality-hardening` at `8c82fd2d2833f62d00cac60c99466827a96ce5c9`, dated 2026-12-12 22:36:59 UTC, message "docs: consistency pass on Phase 1.1 final report, state, matrix and hashes after code review v3" | VERIFIED (`git fetch origin`, `git log -1`) |
| Commits since `8c82fd2` | 0 (`git log 8c82fd2..origin/feat/phase1.1-content-quality-hardening` is empty) | VERIFIED |
| Commits on the branch since `origin/main` | 47 | VERIFIED |
| Merge base with Phase 2 (`c22d28e`) | `e2aea21c` = `origin/main` | VERIFIED |
| PR #19 | open, draft, base `main`, head `8c82fd2`, `merged: false`, `mergeable_state: blocked`, last update 2026-12-12 22:39:17 UTC | VERIFIED (`gh api repos/nobu-13/agentic-dev-pulse/pulls/19`) |
| CI on `8c82fd2` | `python` success and `site` success, two runs each (runs 49035559191 and 49035546095) | VERIFIED (`gh api .../commits/8c82fd2.../check-runs`) |
| PR #18 for comparison | open, draft, head `c22d28e`, CI `python` and `site` success | VERIFIED |

## 2. File inventory (`git diff --name-status e2aea21 8c82fd2`)

302 files: 254 added, 48 modified, none deleted or renamed (VERIFIED).

| Area | Files | Detail | Label |
| --- | --- | --- | --- |
| `src/adp/` | 7 | added `aws_impact.py`, `glossary.py`, `lang_residue.py`, `reader_view.py`, `source_proposal.py`; modified `pinning.py`, `quality.py` | VERIFIED |
| `schemas/` | 3 | added `aws-impact-taxonomy.schema.json`; modified `agentic-analysis.schema.json` (+2 lines), `update-record-v2.schema.json` | VERIFIED |
| `packages/` | 4 | added `aidlc/glossary.json`, `aidlc/metadata-only-evidence.json`; modified `aidlc/package.json`, `kiro/package.json` | VERIFIED |
| `docs/ops/` | 3 | modified `agentic-analysis-instructions.md` (new section S, +37 lines), `analytics.md`, `scheduled-tasks/run-prompt.md` (1 line replaced, 1 added) | VERIFIED |
| `scripts/` | 15 | 7 top level `phase1_1_*.py` and 8 under `scripts/_wp9/`. Earlier Phase 2 documents said 18; the diff has 15 (also found by `script-classification.md`) | VERIFIED |
| `site/` | 45 | `astro.config.mjs`; `src/layouts/Base.astro`, `src/styles/global.css`, `src/pages/404.astro`, `src/scripts/analytics-client.ts`; 10 components; 16 lib files (3 new); 4 browser scripts (3 new); 20 Vitest files (9 new). `site/package.json` and the lock file are unchanged | VERIFIED |
| `tests/adp/` | 11 | 10 new test files; modified `test_adp_technical_evidence_audit.py` (one line, the prefix tuple) | VERIFIED |
| `docs/design/phase-1.1/` | 19 | reports, responses, risks, compatibility | VERIFIED |
| `docs/evidence/phase-1.1/` | 187 | all under `content-quality-hardening/`: 105 `.json`, 54 `.md`, 22 `.png`, 6 `.mjs`; all mode `100644`; largest 742,131 bytes; no path over 200 characters; no hidden or invalid path component | VERIFIED (`git ls-tree -r -l`) |
| `docs/evidence/phase-0/`, `phase-1/`, `phase-2/` | 0 | the 1540 Phase 0/1 files are identical on `e2aea21`, `c22d28e` and `8c82fd2` (same `ls-tree` digest; tree id of `docs/evidence/phase-1` is `5bae4f46` on `e2aea21` and `c22d28e`) | VERIFIED |
| `.github/`, `data/`, `docs/approvals/`, `sources.json` | 0 | untouched | VERIFIED |

Only one file is changed on both branches: `tests/adp/test_adp_technical_evidence_audit.py` (VERIFIED, `comm` of both name lists).

## 3. What Phase 1.1 says about Phase 2

Sources: `docs/design/phase-1.1/content-quality-hardening/phase2-compatibility.md`, `final-report.md` sections 8, 11 and 12, `remaining-risks.md` R8.

| Statement in Phase 1.1 | Current reality | Label |
| --- | --- | --- |
| PR #18 is "INCOMPATIBLE as it stands"; whichever branch merges second must change something; resolution is a human decision among options A (move Phase 1.1 evidence under phase-2 ledger rules), B (extend the guard with a phase-1.1 append-only rule) and C (merge PR #18 first and move Phase 1.1 evidence out of `docs/evidence`) | Still true. The trial in `conflict-resolution-plan.md` reproduces it on `c22d28e` | VERIFIED (read and reproduced) |
| PR #18 had 47 files at `bb2325c`; 3 tests failed in its trial (2046 passed); 159 Phase 1.1 evidence files at that time | Outdated. PR #18 now changes 208 files at `c22d28e` (35 commits), Phase 1.1 now has 187 evidence files, and the trial on `c22d28e` fails 8 to 11 tests depending on how the merge is resolved and committed | VERIFIED |
| No mechanical conflict in shared pipeline code (`aws_impact_class`, `basis_i18n`, glossary, `PHASE11_RULES`, reader view) because PR #18 had no code reading them | Still true at test level: on the trial merge all Kiro Python tests and the Kiro Vitest suites (including the Kiro contrast and a11y checks against the changed shared CSS) pass | VERIFIED (trial runs) |
| Final verdict: "GO" only in the sense that the human candidate approval procedure may start; explicitly not a quality pass, not a merge GO, not a production GO. Condition: item 8 of section 11 (the PR #18 incompatibility) must be resolved before PR #18 merges | Unchanged | VERIFIED (read) |

Stale details inside Phase 1.1's own report (not ours to fix, reported so the Architect sees them): `final-report.md` section 1 still says the branch was not pushed and the PR URL is a placeholder, while PR #19 exists (VERIFIED).

## 4. Is Phase 1.1 "development complete"?

**UNKNOWN.** No Phase 1.1 document declares development complete. What the documents do say (VERIFIED, read):

- Code review v3 is APPROVED with 4 non-blocking findings, but the content quality reviews (rounds 1 to 6) are all NEEDS_CHANGES, the target score 95 is not met, and the score after the round 6 fixes is NOT_EXECUTED.
- Section 11 of `final-report.md` lists 15 open human decisions (consent banner, 120 machine-drafted Japanese texts, AWS impact classes, wiring `PHASE11_RULES` into the Gate, template changes, the PR #18 incompatibility, the approval of 34 candidates, and others).
- `remaining-risks.md` lists R1 to R48.

So this document does not assume that `8c82fd2` is the commit that will be accepted. Every procedure in the other three documents uses "the Architect-approved Phase 1.1 commit" as a parameter (INFERENCE that it will differ from `8c82fd2`, because several open decisions change files).

## 5. How Phase 1.1 protects its own evidence today

| Mechanism | What it does | Gap | Label |
| --- | --- | --- | --- |
| `scripts/phase1_1_artifact_hashes.py` and `docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json` (schema `adp-phase1.1-artifact-hashes/v1`, sha256, 230 files: 211 under `docs/evidence/phase-1.1/`, 19 under `docs/design/phase-1.1/`) | `write` regenerates the list from the current files; `check` exits 1 on any difference | (1) It is a snapshot that its own author regenerates "after every final edit", so it records the latest state and does not stop a change. (2) No test and no CI job runs `check`. (3) 25 listed files are `.log` files that `.gitignore` excludes (`*.log`), so they are not in git. On a clean checkout `check` fails with `MISMATCH` for those 25 files, so it cannot tell a tampered tree from a clean one. (4) The hash file excludes itself | VERIFIED (ran `check` on a clean throwaway checkout: rc 1, the 25 logs listed first) |
| `tests/adp/test_adp_technical_evidence_audit.py` (Phase 1.1 version) | allows any new file whose path starts with `docs/evidence/phase-1.1/` | It checks only the path prefix. It does not detect modification or deletion of a Phase 1.1 evidence file | VERIFIED (code read) |
| Evidence guard | none: `src/adp/evidence_guard.py` exists only on the Phase 2 branch | | VERIFIED (`git show origin/main:src/adp/evidence_guard.py` fails; the file is added by Phase 2) |

Direct test of the gap (VERIFIED): on a detached throwaway commit on top of `8c82fd2`, one line was appended to `cross-language-parity.md` and `ui/screenshots/toc-en-360.png` was deleted. The full Phase 1.1 suite still passed: 1948 passed, 2 skipped, 789 subtests (the 2 skips are `site/node_modules missing` and the uncommitted backfill bundles).

Consequence: if Phase 1.1 merges to `main` first, its 187 evidence files are unprotected on `main` until the Phase 2 integration lands with a Phase 1.1 rule (VERIFIED for the absence of any check on `main`; the interim options are in `evidence-governance-design.md` section 11).

Other Phase 1.1 behaviour that affects an append-only rule (VERIFIED, code read):

- `tests/adp/test_adp_phase11_quality.py::test_report_mode_runs_phase11_findings_over_all_candidates_without_blocking` rewrites `docs/evidence/phase-1.1/content-quality-hardening/phase11-report-only-findings.json` on every pytest run. The output was byte-identical in every run of this session (the work tree stayed clean), but any change to `quality.py` or to a candidate changes a committed evidence file. Code review v3 named this as non-blocking finding 4.
- `phase1_1_artifact_hashes.py write`, `phase1_1_findings.py`, `phase1_1_remediation_matrix.py write` and `phase1_1_wp9_candidates.py` overwrite existing files under `docs/evidence/phase-1.1/content-quality-hardening/`.

Both are legitimate during Phase 1.1 development. After registration under an append-only ledger they become violations, which `evidence-governance-design.md` section 10 addresses.

## 6. Numbers measured in this session

| Run | Result | Label |
| --- | --- | --- |
| Phase 1.1 alone (`8c82fd2`), full pytest | 1948 passed, 2 skipped, 789 subtests (1950 collected). Phase 1.1 reports 1949 passed, 1 skipped with `site/node_modules` present; the difference is the skipped `test_preview_artifact.py` | VERIFIED |
| Phase 2 alone (`c22d28e`), full pytest | 3227 passed, 2 skipped, 789 subtests (3229 collected). WP7.1 recorded 3228 passed, 1 skipped with `site/node_modules` present; same explanation | VERIFIED |
| `main` baseline implied by both | 3229 + 1950 - 3383 = 1796 collected, which matches Phase 1.1's WP0 baseline (1794 passed, 2 skipped) | VERIFIED (arithmetic on measured numbers) |
