# Phase 2 compatibility (WP12)

Target: PR #18, branch `feat/phase2-kiro-information-pipeline`, head `bb2325c7d52d`, merge base with this branch `e2aea21`. Read with `git show`, `git diff` and `git fetch` of the remote ref only. Nothing was merged, cherry-picked or pushed in the repository or in PR #18.

## What PR #18 contains

47 files. The briefing described it as docs only plus `build.yml`. That is not complete:

| Area | Files |
|---|---|
| Docs | `docs/design/phase-2/**` (wp1, wp1-1, wp2b, wp2b-1) |
| Evidence | `docs/evidence/phase-2/ledger.json`, wp2b and wp2b-1 verification summaries, `phase1-extended-manifest.json` (1354 lines) |
| **Code** | `src/adp/evidence_guard.py` (734 lines, new) |
| **Tests** | `tests/adp/test_adp_evidence_guard.py`, `test_adp_evidence_guard_strict.py` (new), `test_adp_technical_evidence_audit.py` (edited, 12 lines) |
| CI | `.github/workflows/build.yml`: `fetch-depth: 0` for the python job |

## Overlap with Phase 1.1

Files changed on both sides since `e2aea21`: exactly one, `tests/adp/test_adp_technical_evidence_audit.py` (Phase 1.1 added the prefix `docs/evidence/phase-1.1/` to the allowed list in the same assertion line that PR #18 rewrote). No overlap in `src/adp/*` (PR #18 adds only `evidence_guard.py`), `schemas`, `site`, `packages`, `sources.json`.

## Trial (scratch clone, simulation only)

A throwaway local clone outside the repository was merged with the PR ref (`phase2-trial-merge.log`):

1. Textual conflict in `test_adp_technical_evidence_audit.py` (one hunk).
2. After taking PR #18's version of that file: **3 tests fail**, 2046 pass, 2 skipped:
   - `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations`
   - `test_adp_evidence_guard_strict.py::test_P07_real_tree_strict_check`
   - `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit`
3. Cause: `evidence_guard` freezes every regular file under `docs/evidence` outside `docs/evidence/phase-2/` unless it is in the past-evidence manifest or the phase-1 extended manifest. It reports `UNEXPECTED_FILE` for each file of `docs/evidence/phase-1.1/` (159 at trial time, and every further file adds one). Its docstring says `phase1_prefixes` "grants nothing any more", so re-adding the prefix to the test does not help (trial 2 still failed the guard assertion).

Verdict: **INCOMPATIBLE as it stands.** Whichever of the two branches merges second must change something. This is a decision for a human, not fixed here. Options (none applied):

| Option | Effect | Cost |
|---|---|---|
| A. Move Phase 1.1 evidence under `docs/evidence/phase-2/` ledger rules | guard accepts it only through ledger entries | rewrites paths used by tests, scripts and docs of this branch; Phase 1.1 is not phase 2 |
| B. Extend the guard with a `phase-1.1` allow rule (append-only like phase 2) | small guard change in PR #18 | PR #18 is out of bounds for this program; its pinned constants and tests must change in the same change, per its own governance doc |
| C. Merge PR #18 first, keep Phase 1.1 evidence outside `docs/evidence` (for example `docs/review/phase-1.1/`) | no guard change | moves files and rewrites references here |

## Shared pipeline changes (Phase 1.1) that a Phase 2 pipeline would touch

PR #18 adds no code that reads these, so there is no mechanical conflict. Design risk, not tested because PR #18 has no ingest code:

| Phase 1.1 item | Phase 2 impact |
|---|---|
| `aws_impact_class` (optional claim field, `aws_impact.py`, taxonomy schema) | Kiro sources would need the same classes or `UNDETERMINED`. Optional, so older and Kiro records stay valid |
| `basis_i18n` (optional, `localized`) | Optional. A Kiro record without it falls back to the marked English path in JA pages |
| Glossary (`packages/<id>/glossary.json`, loaded by package id) | Only `packages/aidlc/glossary.json` exists. Kiro would need its own file or shows no definitions. Both `package.json` files gained Japanese note fields (`repository_note_ja`, Kiro `note_ja`) that a Phase 2 Kiro package definition must keep |
| `PHASE11_RULES` in `quality.py` | Not in the Gate, so no effect now. If wired in, the contract generation bumps for every package |
| `reader_view.py`, approval wording, marked English fallback | Package neutral. Kiro pages get the same wording |
| `evidence_guard` vs `docs/evidence/phase-1.1/` | The conflict above |
| `build.yml` `fetch-depth: 0` | No effect on this branch's jobs |

## Not checked

PR #18 CI results, whether a rebase of PR #18 onto a later main changes the picture, and the Kiro pipeline code (not in the PR; its design docs were not evaluated beyond file names).
