# WP7.2 Isolated Integration Re-test Report (r2 Patch, Phase 2 HEAD 93bd6a7)

Status labels: PASS / FAIL / NOT_EXECUTED. Synthetic and local only. H-1 UNAPPROVED. WP8 NOT_APPROVED. PR #18 Draft. A success in the isolated tree is not a formal integration approval and not an Architect approval.

## 1. Fixed inputs

| Item | Value |
|---|---|
| Phase 2 HEAD tested | `93bd6a7db04d031b8a8d6e521bed0fc2853ad103` (branch `feat/phase2-kiro-information-pipeline`) |
| Phase 1.1 fixed HEAD | `cdfc918f0719ef72d7c42dd640553851d1e73ab5`. `origin/feat/phase1.1-content-quality-hardening` was fetched again and still equals it, so the fixed baseline did not change |
| r2 Patch | `docs/ops/phase-2-integration/phase2-integration-r3-r8-combined-r2.patch.txt`, read with `git show cdfc918:<path>` (not stored in this branch). SHA-256 `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c`: equal to the expected value, PASS |
| Patch files (10) | `docs/design/phase-2/wp6/script-audit-r2.md`, `src/adp/evidence_guard.py`, `tests/adp/test_adp_evidence_guard_phase11.py` (new), `tests/adp/test_adp_evidence_guard_strict.py`, `tests/adp/test_adp_semantic_claim.py`, `tests/adp/test_adp_technical_evidence_audit.py`, `tests/adp/test_adp_wp5_analysis.py`, `tests/adp/test_adp_wp6_audit.py`, `tests/adp/test_adp_wp6_review_r1.py`, `tests/adp/wp6_script_scan.py`. Matches the 10 `diff --git` headers, PASS |
| Environment | Linux sandbox, Python 3.11 line, Node 24, no network to real sources, no browser binary, no CI |

## 2. Method

A detached worktree (`git worktree add --detach`) was created outside the repository from `93bd6a7`, `cdfc918` was merged into it with `--no-ff` (merge commit `c5826e14ca7ad3bd4e3ed6ba0cbd48cbfe0aaf11`, detached, never on a branch), and the patch was applied there only. The worktree was removed with `git worktree remove --force` and `git worktree prune`; `git worktree list` shows only the main checkout afterwards. No branch, tag or remote ref was created or moved, nothing was pushed, and the patch was not applied to the formal branch (`git status` of the formal branch shows only the untracked `.agents/`).

## 3. Patch application

| Tree | `git apply --check` (plain) | Result |
|---|---|---|
| Phase 2 HEAD `93bd6a7` alone | `error: tests/adp/test_adp_semantic_claim.py: No such file or directory`, rc 1 | FAIL, class A (file exists only on the Phase 1.1 side; same as the first integration report) |
| Test merge `c5826e14` (`cdfc918` + `93bd6a7`) | rc 0, then `git apply` rc 0 | PASS, applied only after the check passed |

Merge conflicts: one, `tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side (`git checkout --ours`), the same single conflict as before. `.github/workflows/build.yml` auto-merged. Tree ids: merge before patch `b505ebfb374a2a8e3de4ba7267af8930f0a49655`, after patch `2e5f43e7a16538984a0efbe31c8f4aa96b5ce8e2`. The patch changed 9 files and added 1, no file outside the 10. `data/site-data/updates` is unchanged (34 files). `conftest.py` blob `e85c663298cb11513ec6fec0a821ce6b54c6fa1d` equals the pin.

## 4. Results: Phase 2 alone (`93bd6a7`, native tree)

| Check | Result |
|---|---|
| Python full suite | PASS: 3585 passed, 1 skipped (`test_adp_backfill_wp6_evidence.py:76`, work tree not committed), 789 subtests, 94 s |
| Strict Evidence Guard (`test_adp_evidence_guard_strict.py`) | PASS: 95 passed |
| `npm ci` | PASS (audit warnings only) |
| Site Vitest | PASS: 29 files, 499 tests |
| Astro Check | PASS: 0 errors, 0 warnings, 0 hints |
| Normal build (`npm run build`) | PASS: 19 pages |
| `publish-check --dir data` | PASS |
| `approval-check` | PASS (committed comment evidence) |
| AI-DLC Golden Records 34 | PASS: 34 files in `data/site-data/updates`, data tests pass, tree unchanged |
| Tree-side validator (`scripts/evidence_integrity_check.py`) | NOT_EXECUTED: the script does not exist on Phase 2 HEAD (`git cat-file -e` rc 128). It exists only on the Phase 1.1 side |
| Base-side validator | NOT_EXECUTED on Phase 2 alone, same reason. See section 5 for the isolated tree |
| Official build workflow (CI) | NOT_EXECUTED: no push, no CI. The normal build above uses the same commands as `build.yml` |
| Official article 68 URL check | NOT_EXECUTED: no script, test or workflow step with this name exists on either side (searched `scripts/`, `src/`, `tests/`, `site/tests`, `.github`); real network access to the sources is also forbidden. The 68 in Phase 1 documents is a claim count, not a URL list |
| Browser Acceptance (Desktop, Tablet, Mobile, JA/EN) | NOT_EXECUTED: no Chromium or Playwright browser in the sandbox. Harness reuse: `site/tests/browser/kiro-harness-build.mjs`, `kiro-acceptance.playwright.mjs`, `viewports.playwright.mjs` and `approved-acceptance.playwright.mjs` exist and could be reused by a runner that has a browser (a remote Playwright runner that accepts one `async (page) => {...}` function). No attempt was made to install a browser |
| Accessibility (browser part) | NOT_EXECUTED (needs the browser). The static checks `site/tests/kiro-a11y.test.ts` and `contrast.test.ts` run inside the Vitest result above |
| GA4 real tag delivery | NOT_EXECUTED: Crew side responsibility |
| macOS, Windows | NOT_EXECUTED: no such environment |

## 5. Results: isolated integration tree (merge `c5826e14` plus r2 patch, tree `2e5f43e7...`)

| Check | Result |
|---|---|
| Python full suite (`ADP_FAIL_ON_SKIP=1`) | FAIL, 1 test: 4109 passed, 1 failed, 2 skipped, 789 subtests, 131 s. See section 6 |
| Skips | `test_adp_backfill_wp6_evidence.py:77` and `test_preview_artifact.py:160` (`site/node_modules` missing before `npm ci`) |
| `test_preview_artifact.py` after `npm ci` | PASS: 16 passed (the second skip vanishes) |
| Strict guard plus Phase 1.1 guard tests (`test_adp_evidence_guard_strict.py`, `test_adp_evidence_guard_phase11.py`) | PASS: 122 passed |
| `npm ci`, build | PASS: 19 pages |
| Astro Check | PASS: 105 files, 0 errors, 0 warnings, 0 hints |
| Site Vitest | PASS: 41 files, 685 tests (equals the previous 685) |
| Tree-side validator vs base `e2aea21`, `2b78fb6`, `93bd6a7` | PASS each: 0 violations, 2 notices (`ANCHOR_UNAPPROVED`, `VALIDATOR_CHANGED_VS_BASE`), strict=False |
| Base-side validator (copy of `cdfc918` `scripts/evidence_integrity_check.py` and `src/adp/evidence_integrity.py` run with `--root` the tree and `--base-ref 93bd6a7`, the way `build.yml` runs it) | PASS: 0 violations, same 2 notices. This is a local emulation of the CI step, not the CI job itself |
| `publish-check`, `approval-check` | PASS, PASS |
| Golden Records 34 | PASS: 34 files, `git diff` of `data/` against the merge is empty |
| Script count (`ls scripts/*.py`) | 73, equals the pinned count in the first report |
| Browser acceptance, CI, macOS, Windows, GA4 | NOT_EXECUTED (see section 4) |

## 6. Comparison with the previous run (3923 passed, 2 skipped)

| Item | Previous (`f3417ae` + merge + patch) | Now (`93bd6a7` + merge + patch) |
|---|---|---|
| Python | 3923 passed, 2 skipped, 0 failed | 4109 passed, 2 skipped, 1 failed |
| Vitest | 685 | 685 |
| Astro check | 105 files, 0 errors | 105 files, 0 errors |
| Phase 2 alone | 3398 passed (WP7.2-E time) | 3585 passed |

Arithmetic: 3923 - 3398 = 525 tests come from Phase 1.1 and the patch; 3585 + 525 = 4110 = 4109 passed + 1 failed. The count change is fully explained by the new Phase 2 tests (FEAT-002 to FEAT-004, 187 tests net). No test is lost.

The one failure is `tests/adp/test_adp_wp72_provenance.py::test_phase11_revision_documents_at_cdfc918_are_compatible_read_only`, line 226: `assert not (ROOT / "src" / "adp" / "revision_contract.py").exists()`. The Phase 1.1 side ships `src/adp/revision_contract.py`, so the file exists in any merged tree. The assertion states that the Phase 1.1 contract file is not in the Phase 2 working tree, which is true on the formal branch (Phase 2 alone: PASS) and false by construction after the merge. Classification: integration finding I-1 (FEAT-004 test is valid for the Phase 2 branch and not for the merged tree). The failure comes from the merge, not from the r2 patch (the patch does not touch `src/adp/revision_contract.py`). The test was not edited, skipped or weakened. Resolution is a decision for the human integrator: when Phase 1.1 is really merged, this one assertion has to be re-expressed (for example as "the Phase 2 code does not modify the file", compared against the `cdfc918` blob). Until then the isolated tree is not fully green.

## 7. H1 to H8 re-evaluation (Phase 1.1 integration IDs, not the WP8 H1 to H13)

| ID | Item | Status now | Basis |
|---|---|---|---|
| H1 | `evidence_guard.py` Phase 1.1 rules | Resolved in the patch (Linux). macOS NOT_EXECUTED | patch applies, 122 guard tests pass |
| H2 | `test_adp_technical_evidence_audit.py` conflict | Resolved to the Phase 2 side, reproduced | one conflict, patch applies |
| H3 | `build.yml` fixed values | Tests pass; human review of the workflow diff still needed | auto-merged, S32 test passes in the suite |
| H4 | prompt contract fixed values | Resolved | `test_adp_wp5_analysis.py` passes |
| H5 | script audit | Resolved, counts re-measured (73) | audit tests pass |
| H6 | ledger v2 parser | OPEN, human decision. Option A is in effect in the isolated tree, NOT approved | validators pass |
| H7 | ledger merge rule | Confirmed by validators | PASS for 3 base refs |
| H8 | browser acceptance | NOT_EXECUTED | no browser |

Plus new item I-1 above. Still unapproved and unchanged: H6, D18 (Phase 1.1 decision on the registered `artifact-hashes.json`, not read or changed), the trust anchor (`ANCHOR_UNAPPROVED` notice in every validator run), `registration.main_commit` stays `null`.

## 8. Not claimed

The patch was not applied to PR #18, `main`, PR #19 or the Phase 1.1 branch. The isolated success (patch check, 685 Vitest, validators) is not a formal integration approval. A newer Phase 1.1 remote HEAD, if it appears, does not change this baseline. Evidence: `docs/evidence/phase-2/wp7-2/feat005-isolated-integration-r2-evidence.json`.

## 9. Addendum (FEAT-006): re-test after the I-1 fix, Phase 2 code HEAD f7e7f173878053d9e7011e95867dc60deb6b9630

Sections 1 to 8 above are unchanged and describe the FEAT-005 run at `93bd6a7`. The single failure of that run (I-1) was fixed in `f7e7f173878053d9e7011e95867dc60deb6b9630`: `test_phase11_revision_documents_at_cdfc918_are_compatible_read_only` no longer asserts that `src/adp/revision_contract.py` is absent. Before: that file must not exist (true on this branch, false on any merge with Phase 1.1, so the test failed on the merge). After: a separate test, `test_revision_compat_has_no_phase11_contract_dependency_and_cannot_write_files`, parses `src/adp/kiro_revision_compat.py` and requires that it imports no `revision_contract`, imports none of subprocess, shutil, os, pathlib, tempfile, io, and calls no file writing or process function. The protection (the compat module cannot depend on or change Phase 1.1 files) is kept and no longer depends on whether Phase 1.1 files exist in the tree. The new test does not need git history, so it also runs in a clone without history (the old assertion sat behind the history early return and the first mutation run showed that a mutation of the guard would have survived there; it is now killed, see `feat006-mutation-r3-results.json`).

Same method as section 2 (detached worktree outside the repository, merge of `cdfc918`, one conflict resolved to the Phase 2 side, `git apply --check` PASS then apply of the r2 patch, worktree removed): test merge `07e67bce6618b91494fb76b6d6569f83f20adf3f`, tree `28b1d8202e09ea658e722c647a1f1a6dda60d72a` before and `2afcf0a9421bc81d0ee5208cfdf9cb2f26cf0c57` after the patch. Results: Python 4111 passed, 0 failed, 2 skipped, 789 subtests; `npm ci` executed in the isolated worktree (486 packages); Vitest 41 files 685 tests; Astro Check 105 files 0 errors. Not executed again: browser, CI, base side validator. Evidence: `docs/evidence/phase-2/wp7-2/feat006-isolated-integration-r3-evidence.json` (new file; the FEAT-005 evidence file is untouched). An isolated success is not an integration approval.
