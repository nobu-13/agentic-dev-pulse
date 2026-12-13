# Phase 2 integration: acceptance conditions for the combined patch

Status: conditions and a scratch test. Nothing was applied to PR #18. `origin/feat/phase2-kiro-information-pipeline` is still `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e` (checked after the test).

## Why the earlier patch is not enough

PR #18 pins the Phase 1.1 CI setup in its own tests. Phase 1.1 changed that setup after the first patch (`phase2-integration-r3-r8-combined.patch.txt`, base `7bc73b5`), so that patch fails on the current Phase 1.1 HEAD.

| Pin in PR #18 tests | What it checks | Phase 1.1 change that breaks it |
| --- | --- | --- |
| `test_adp_evidence_guard_strict.py::test_S37_*` | no `conftest.py` in any directory except the root one, and the root one only with a pinned git blob | the root `conftest.py` changed (ALLOWED_SKIPS now lists four tests; the docstring names the always-run alternatives) |
| `test_adp_evidence_guard_strict.py::test_S32_*` | `build.yml` equals the pinned blob `4ba23f92...` after the known additions are removed | the site job gained a block (setup-python, pip install pytest, real preview build test with `ADP_REQUIRE_PREVIEW_BUILD=1`) |
| `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py` | every file in `scripts/` is classified once, with fixed counts | two scripts were added: `phase1_1_crew_handoff` (class C, `--audit-root`) and `phase1_1_crew_reclassify` (class D). Counts are now 73 scripts, 60 with a write construct, 31 direct, 2 indirect, 39 not frozen |

## Patch for the current HEAD

File: `phase2-integration-r3-r8-combined-r2.patch.txt` (10 files, sha256 `e450f85f68e687fb0e8f83593f6aeb4d801b209c5ec7138404a014a1641f1fb5`). It is generated against the merge of Phase 1.1 HEAD `f47d6a6` and `2b78fb6`, with the `tests/adp/test_adp_technical_evidence_audit.py` conflict resolved to the Phase 2 side.

| Tree | Git tree id |
| --- | --- |
| Merge result before the patch | `1aa23d4753c95fbc2ed3e624382c627827cd0b19` |
| After `git apply` of the r2 patch | `049ac9dd6e2bc575e6b64ac86d19bbb7821c62de` |

The patch touches only files that Phase 1.1 does not edit after `f47d6a6` (the tree id above is for that commit; later documentation commits change the base tree id but not the apply result for these 10 files, which `git apply --check` confirms).

Changes relative to the first patch, each by rule and none by weakening:

| File | Change |
| --- | --- |
| `test_adp_evidence_guard_strict.py` (S37) | `PINNED_ROOT_CONFTEST` is the blob of the current root `conftest.py`: `d4d4e14e9edaeaff42e914f82f8e36580eb17dd8`. All other directories stay conftest free. |
| `test_adp_evidence_guard_strict.py` (S32) | The test removes the one exact site job block before hashing (must occur once) and still compares to the unchanged pin `4ba23f92...`. |
| `script-audit-r2.md`, `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py` | The two new scripts are classified. The counts are updated to 73, 60, 31, 2, 39. |

## Acceptance conditions

A combined patch is accepted only if all of these hold. Any later change to the root `conftest.py` or to `build.yml` repeats conditions 4 and 5.

1. The base is the merge of the Phase 1.1 HEAD and `2b78fb6`. `git write-tree` of that merge equals the tree id recorded for that HEAD, or the patch passes `git apply --check` on it.
2. The patch applies with `git apply` and no `--exclude` and no `--reject`.
3. The patch changes no file outside its stated list (10 files) and no approved data, registered Evidence, `sources.json`, or Gate.
4. The two pins are met by rule: the root `conftest.py` blob in S37 equals `git hash-object conftest.py` of the tree under test, and S32 removes only named additions and still compares to `4ba23f92...`. No pin is deleted and no assertion is relaxed to a range.
5. `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q` passes. A skip is allowed only for the entries of `ALLOWED_SKIPS` in `conftest.py`, and each has a recorded reason and an always-run alternative (see `docs/ops/phase-1.1-crew-readiness.md`, WP5).
6. The scanner counts (scripts, with write construct, direct, indirect, not frozen) come from the tree, not from copied values, and any new script is classified.
7. Evidence Integrity passes with the base branch validator and with the tree's own validator, and `adp.cli publish-check` and `approval-check` pass.
8. The patch is tried only in a throwaway worktree. It is never committed to or pushed to PR #18.

## Why the conftest pin is kept, and the alternative

Moving the skip guard to a `tests/` plugin would avoid the S37 pin, but S37 also forbids any `conftest.py` under `tests/`, and a plugin needs registration through `pytest.ini` or `-p`. That changes the CI command pinned by Phase 2 tests, which is a larger change than re-pinning one blob. Recommendation: keep the root file and re-pin by rule (condition 4). If the human prefers the plugin route, it needs a Phase 2 owner decision, because it edits what S37 means.

## Scratch test (Linux, Python 3.11, git worktree in `/tmp`, removed afterwards)

| Step | Result |
| --- | --- |
| First (r1) patch on current HEAD | applies, 6 failures: S37, S32, `test_every_script_is_classified_exactly_once`, and three in `test_adp_wp6_review_r1.py` (classification, data scan, counts) |
| r2 patch: `git apply --check` and `git apply` on a second fresh worktree | PASS, tree after apply equals `049ac9dd6e2bc575e6b64ac86d19bbb7821c62de` |
| `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q` on the patched tree | 3750 passed, 1 skipped (an `ALLOWED_SKIPS` entry), 789 subtests passed, 0 failed |

Not run in the scratch tree: `npm ci`, the site job on GitHub, vitest, astro check, macOS and Windows (the Phase 1.1 site job runs these on the Phase 1.1 branch). H8 browser acceptance stays NOT_RUN.
