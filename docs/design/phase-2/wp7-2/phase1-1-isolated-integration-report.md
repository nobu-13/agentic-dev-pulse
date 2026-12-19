# WP7.2-F Phase 1.1 Isolated Integration Report

Status labels: VERIFIED / INFERENCE / UNKNOWN / NOT_EXECUTED. Synthetic and local only. H-1 UNAPPROVED. WP8 NOT_APPROVED. Nothing here is a human approval.

## 1. Inputs

| Item | Value |
|---|---|
| Phase 2 start (this task) | `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e` |
| Phase 2 HEAD tested | `f3417ae22ee9e1fecef0b6c45f24638e8fd5299e` (2b78fb6 plus 4 WP7.2 commits) |
| Phase 1.1 reference (read only) | `cdfc918f0719ef72d7c42dd640553851d1e73ab5` |
| Patch | `docs/ops/phase-2-integration/phase2-integration-r3-r8-combined-r2.patch.txt` read with `git show` from cdfc918. Not edited. Not copied into the repository |
| Patch sha256 | `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c` (equal to the claim, VERIFIED) |
| Patch files | 10: `script-audit-r2.md`, `evidence_guard.py`, `test_adp_evidence_guard_phase11.py` (new), `test_adp_evidence_guard_strict.py`, `test_adp_semantic_claim.py`, `test_adp_technical_evidence_audit.py`, `test_adp_wp5_analysis.py`, `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py`, `wp6_script_scan.py` |

## 2. Method

Each sequence ran in one shell command in a detached `git worktree` under `/tmp` (the sandbox does not keep `/tmp` between commands). Worktrees were removed with `git worktree remove --force` and `git worktree prune` afterwards. `git worktree list` shows only the main checkout. The test merge commit was made in a detached worktree only. No branch, tag or remote ref was created or moved. Nothing was pushed. `origin/feat/phase2-kiro-information-pipeline` stays `2b78fb6`, `origin/main` stays `e2aea21`.

## 3. Patch application

| Tree | `git apply --check` (plain, no `--exclude`, no `--reject`) | Result |
|---|---|---|
| Pure `2b78fb6` | `error: tests/adp/test_adp_semantic_claim.py: No such file or directory`, rc 1 | FAIL, class A (see below) |
| Current Phase 2 HEAD `f3417ae` alone | same error, rc 1 | FAIL, class A |
| Merge of `cdfc918` and `f3417ae` (one conflict, resolved to the Phase 2 side) | rc 0, then `git apply` rc 0 | PASS |

Failure class A: the patch edits `tests/adp/test_adp_semantic_claim.py`, which only exists on the Phase 1.1 side. It is a patch for the merged tree, not for the Phase 2 branch alone. The failure on the pure baseline is therefore expected by design (acceptance condition 1 says the base is the merge). It is not a defect of the patch and not a defect of the WP7.2 work. No other failure class occurred (no hunk mismatch, no pin drift).

Merge conflicts: exactly one, `tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side (`git checkout --ours`), as the patch documentation requires. `.github/workflows/build.yml` auto-merged.

Tree ids (git tree of the test merge): before the patch `8ddb9d5882bd2327aa617cf51a3b1b84136de542`, after `git apply` `f92db4a834e3bc6fb0edfe3f6f0c7801d5c21356`. These differ from the ids in the acceptance document (`1aa23d47...`, `049ac9dd...`) because that document was made for Phase 1.1 `f47d6a6` and `2b78fb6`. The base here has the four WP7.2 commits and later Phase 1.1 commits. The document itself says a changed base changes the tree id and that `git apply --check` is the deciding test (condition 1). INFERENCE: the ids cannot be compared; the apply result is what counts.

Files changed by the patch in the test merge (`git status`): 9 modified, 1 new (`test_adp_evidence_guard_phase11.py`). No file outside the 10 listed, no approved data, no registered evidence, no `sources.json`.

## 4. Regression in the patched merged tree (VERIFIED unless stated)

| Check | Command | Result |
|---|---|---|
| Python suite | `PYTHONPATH=src ADP_FAIL_ON_SKIP=1 python3 -m pytest -q -p no:cacheprovider -rs` (before `npm ci`) | 3923 passed, 2 skipped, 789 subtests passed, 123 s |
| Skips | | `test_adp_backfill_wp6_evidence.py:77` (27-version work tree never committed; always-run alternatives named in the skip text) and `test_preview_artifact.py:160` (`site/node_modules` missing before `npm ci`) |
| Preview artifact test after `npm ci` | `pytest tests/adp/test_preview_artifact.py` | 16 passed (the skip vanishes) |
| Pin and audit tests (second run) | `test_adp_evidence_guard_strict.py`, `test_adp_evidence_guard_phase11.py`, `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py` | 157 passed |
| Root `conftest.py` blob | `git hash-object conftest.py` | `e85c663298cb11513ec6fec0a821ce6b54c6fa1d`, equals the S37 pin |
| Evidence integrity, tree's own validator | `python3 scripts/evidence_integrity_check.py --base-ref <ref>` for `e2aea21`, `2b78fb6`, `f3417ae` | PASSED each, 0 violations, 2 notices (`ANCHOR_UNAPPROVED`, `VALIDATOR_CHANGED_VS_BASE`), strict=False |
| Evidence integrity, base branch validator | CI runs the base copy of the validator | NOT_EXECUTED (needs the CI job) |
| Strict evidence guard | included in the suite (`test_adp_evidence_guard_strict.py`) | PASSED |
| `publish-check` | `python3 -m adp.cli publish-check` | PASSED |
| `approval-check` | `python3 -m adp.cli approval-check` | PASSED (committed comment evidence) |
| Site install | `cd site && npm ci` | OK |
| Site build | `npm run build` | 19 pages built |
| Astro check | `npx astro check` | 105 files, 0 errors, 0 warnings, 0 hints |
| Site tests | `npm test` | 41 files, 685 tests passed |
| Golden Records (34 approved records) | count of `data/site-data/updates/*.json`; the data tree is identical to HEAD and the data tests pass | 34 files, unchanged (VERIFIED) |
| Browser acceptance (H8) | no browser binary in the sandbox | NOT_EXECUTED |
| Official build workflow, GitHub CI, macOS, Windows | | NOT_EXECUTED (no push, no CI) |
| Merged tree without the patch (failure list of r1) | | NOT_EXECUTED here. The acceptance document reports 6 failures for r1 on the earlier head, not reproduced |

Script count re-measured from the git trees (no pins edited): `ls scripts/*.py` gives 43 on Phase 2 HEAD and 73 on the merged tree. The pinned counts (73, 60, 31, 2, 39) are checked by `test_adp_wp6_audit.py` and `test_adp_wp6_review_r1.py` through `wp6_script_scan.scan_dir`, and those tests pass.

Observation: the WP7.2 test additions (170 tests) and the two allow list entries in `test_adp_extensibility.py` coexist with Phase 1.1 and the patch without failure: 3923 passed on the merged tree equals the Phase 2 suite plus Phase 1.1 tests.

## 5. Dependencies on unresolved human items

| Item | Effect on integration |
|---|---|
| H6 (ledger v2 analyzer) | Option A (one v2 parser in `evidence_integrity`) is what the patched tree does. The choice is not approved. The Phase 2 `evidence_guard` still does not parse v2. Final choice BLOCKED on a human |
| D18 (Phase 1.1 decision on the registered `artifact-hashes.json`, current blob `a213ec9b383ec62253792c9a7fad2e9c87f4dd96`, rewritten in `4742e3f`) | Accept or revert is a human decision in Phase 1.1. This task did not read or change it. The ledger stays `CANDIDATE_UNAPPROVED`. BLOCKED on a human |
| Trust anchor D-002 | `ANCHOR_UNAPPROVED` notice in all three validator runs. Protection against a coordinated ledger plus anchor rewrite is not active. BLOCKED on a human |
| Phase 1.1 `registration.main_commit` | stays `null` until the approval procedure |
| H8 browser acceptance | NOT_EXECUTED |

## 6. Not claimed

The patch was not applied to PR #18, not committed, and not run in GitHub CI. The merged tree is gone. GA4 real tag verification was not executed. This report is not an Architect approval.
