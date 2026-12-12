# WP2b.1 verification summary, round 2 (after independent review v1)

Implementation commit reviewed in v1: `f5482a33aee792e0d07f1f34ec4a943b3349bff0`. Verdict v1: NEEDS_CHANGES (1 MAJOR, 5 MINOR, 4 NOTE).

Local results on the working tree before this file and its ledger entry existed. `verification-summary.md` of round 1 is frozen and is
not edited. The final HEAD and the GitHub Actions results are in `docs/design/phase-2/wp2b-1/final-report.md`.

| v1 finding | Severity | Fix | Test |
|---|---|---|---|
| A tag or branch named `origin/main` shadows the remote tracking ref | MAJOR | refs resolved by full name `refs/remotes/origin/main` | S34 (tag, branch) |
| Replace refs or a grafts file hide history from the graph walk | MINOR | `GIT_NO_REPLACE_OBJECTS=1`, `GIT_GRAFT_FILE=/dev/null`, `GIT_NO_LAZY_FETCH=1`, object-store variables removed | S35 (replace, grafts) |
| A missing object reads as "no ledger" | MINOR | every `missing` answer resolved with `ls-tree`; a missing commit, tree or blob is `GIT_COMMAND_FAILED` | S36 |
| Strict mode can be switched off inside the pytest process | MINOR | static test: no `conftest.py`, no change of the strict variables outside monkeypatch in the strict test file; a separate CI step is proposed | S37 |
| Squash merge would break strict CI for good (baseline `c86e76ae` branch only) | MINOR | baseline commit no longer required; manifests must equal the phase-0/1 tree of the merge base (`PHASE1_COVERAGE_MISMATCH`) | S08 (3 cases), S08 baseline-not-required |
| No evidence of the strict CI run yet | MINOR | reported in `final-report.md` after the push | not a test |
| Non-strict fallback to local `main` reported FULL | NOTE | fallback is LIMITED | S38 |
| Base trust argument ignored ref shadowing | NOTE | `design.md` section 1 updated | not a test |
| PR re-run after `main` moves; invalid ledger on `main` cannot be repaired | NOTE | stated as fail-closed behaviour in `design.md` section 4 | not a test |
| `_blob_at` unused; mutation probe not rerunnable | NOTE | `_blob_at` removed; probe results recorded here | not a test |

| Check | Result |
|---|---|
| Full suite, default environment | 1969 passed, 2 skipped, 789 subtests passed, 0 failed |
| Full suite, `GITHUB_ACTIONS=true` | 1969 passed, 2 skipped, 789 subtests passed, 0 failed |
| Against the WP2b baseline (1876 passed, 789 subtests) | 0 regressions; 93 new tests in `test_adp_evidence_guard_strict.py` |
| Mutation probe | 16 mutants, 15 killed. Survivor: removing the strict-only restriction to `origin/main`. It survives because the non-strict fallback is now LIMITED, which strict mode turns into the same `STRICT_BASE_REF_MISSING`; the protection holds |
| Phase-0/1 | 1540 tracked files, 0 changed against `70dfe5bd` and against `origin/main` |
| Existing test file `test_adp_evidence_guard.py` | changes limited to those listed in `docs/design/phase-2/wp2b-1/implementation-plan.md` |
| Sources enabled | 0. H-1 UNAPPROVED |
