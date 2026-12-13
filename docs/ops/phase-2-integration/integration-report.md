# Phase 2 integration trial report (WP10, FEAT-007)

Status: trial result, not applied anywhere. PR #18 (`origin/feat/phase2-kiro-information-pipeline`) was only read. Nothing was pushed to it and its ref was not modified.

## Inputs

| Item | Value |
|---|---|
| Phase 1.1 side | `7bc73b5` (HEAD of `feat/phase1.1-content-quality-hardening` when the trial ran) |
| Phase 2 side (pinned, read-only) | `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e` |
| Merge base | `e2aea21c420b76867e6718f86115508d95a11359` |
| Earlier incremental patches | r3: `docs/evidence/phase-1.1/content-quality-hardening-r3/phase2-patch-candidate-r3.json` (field `patch`, sha256 `ac8f366e...`). r8: `docs/evidence/phase-1.1/content-quality-hardening-r8/phase2-patch-r8-incremental.patch.txt`. Both are registered evidence and were not edited |

## The single patch

File: `phase2-integration-r3-r8-combined.patch.txt` (sha256 `0147c3ea0537efbcd256f7543dcd2b8d63ec08bedaa3059ccfd29a76dd231434`, 10 files).

Base tree: the merge of `2b78fb6` into `7bc73b5` with the one conflict (`tests/adp/test_adp_technical_evidence_audit.py`) resolved to the Phase 2 side. That merge result has git tree id `5ce2db3b68056e46c5d621ca555a339e9f80f43d`. The tree id is identical for any commit identity, so it can be compared.

Reproduce:

```
git worktree add --detach ../trial 7bc73b5 && cd ../trial
git fetch origin feat/phase2-kiro-information-pipeline            # must still be 2b78fb6
git merge --no-commit --no-ff 2b78fb6                            # one conflict
git checkout --theirs tests/adp/test_adp_technical_evidence_audit.py && git add -A
git write-tree                                                    # expect 5ce2db3b68056e46c5d621ca555a339e9f80f43d
git apply --check docs/ops/phase-2-integration/phase2-integration-r3-r8-combined.patch.txt   # run from a checkout that contains the patch file, or pass its absolute path
git apply <patch>
```

The patch applied cleanly in a second, independent worktree. The tree after `git apply` equals the tree that was tested (`fb840249fa1b2764f82d7ad3e3f41ddb7724b85b`).

## D-006 resolution

| D-006 defect | Cause | Fix in the combined patch |
|---|---|---|
| Duplicate addition of an existing file | The r8 increment adds `tests/adp/test_adp_evidence_guard_phase11.py` as a new file, but r3 already adds it. The two copies are byte identical (checked) | The combined patch contains the file once. r3 and r8 were applied in order and the duplicate hunk was excluded, so the result needs no `--exclude` |
| `with_write_construct` fixed value | r8 pinned 54. Scanning the 68 scripts of `b45371c` gives 55 (re-measured in this trial) | The values are re-measured on the current tree, not copied. See the next row |
| Insufficient script classification | r3 and r8 classified 68 scripts. Phase 1.1 now has 71. `phase1_1_revision_candidates` (class D), `phase1_1_semantic_status` and `phase1_1_wp0_manifest` (class C, output path from `--out`) were missing | Classified in `docs/design/phase-2/wp6/script-audit-r2.md`. Counts: scripts 71, with write construct 58, direct frozen 31, indirect 2, not frozen 37 |
| Scanner blind spot found while re-measuring | `scripts/evidence_ledger.py` now writes through `replace_atomic` (FEAT-003 hardening). The scan did not count it, so the script fell to class N and the count read 57 | `tests/adp/wp6_script_scan.py` treats `replace_atomic(path, ...)` as a write sink, like `write_*`. The count is 58 (55 at `b45371c` plus the three new scripts) and `evidence_ledger` stays class C |
| Stale CI fixed values | See H3 and the next table | Updated by rule, see below |

Further stale pins in the Phase 2 tests, caused by Phase 1.1 work after `b45371c`:

| Test | Stale value | Change |
|---|---|---|
| `test_adp_evidence_guard_strict.py::test_S32_*` | the pinned `build.yml` blob `4ba23f92...` covers the file without the FEAT-006 comment line and `ADP_FAIL_ON_SKIP` env block | The test removes those two exact additions (each must occur once) before hashing. The pin `4ba23f92...` is unchanged |
| `test_adp_evidence_guard_strict.py::test_S37_*` | no `conftest.py` may exist at the repository root. FEAT-006 added the skip guard `conftest.py` | The root `conftest.py` is allowed only with the pinned blob `7f9c41c43bc0960e1b75eb37cb4c1c7f384f221a`. All other directories stay conftest free. The file only reads `ADP_FAIL_ON_SKIP` and cannot switch strict mode off |
| `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | `agentic.py` blob `81c15bd5...` | `ad58a94f5d60ee002668128fa35a9e11ae83b5f7`. The change is the generation stamp in `ingest` (9e69f94). The golden output test still passes, because the stamp is added outside `build_record_from_output` |
| `test_adp_semantic_claim.py::test_approved_records_untouched` (Phase 1.1 test) | `git diff b45371c -- docs/evidence ...` must be empty, which fails once Phase 2 adds `docs/evidence/phase-2` | `:(exclude)docs/evidence/phase-2` added to the pathspec. Phase 2 evidence is guarded by `evidence_guard` and the Phase 2 ledger. Every other path is still compared |

No test was removed or loosened beyond these specific values.

## Trial results (Linux, Python 3.11, in a worktree outside the repository)

| Check | Result |
|---|---|
| `git apply --check` and apply of the combined patch | PASS |
| `python3 -m pytest` with `ADP_FAIL_ON_SKIP=1`, run in three chunks because of the 120 s limit (tests/adp files 1-90, files 91-end plus `test_adp_semantic_claim.py`, then `scripts/poc-04d/tests`, `tests/poc-07c`, `tests/test_*.py`) | 3702 collected, 0 failed, 2 skipped (the two exempt tests in `conftest.py`), 3700 passed. The semantic_claim file appears in two chunks, so the chunk sums are not added up here |
| Before the fixes in this patch | 1 failure in chunk 1 (`test_approved_records_untouched`) after r3 and r8 plus the script and pin updates above. Directly after r3 plus r8 alone, the targeted Phase 2 tests had 4 failures (script classification, S32, S37, agentic pin) |
| `python3 scripts/evidence_integrity_check.py --base-ref e2aea21` | PASSED, 0 violations, 2 notices (trust anchor is a CANDIDATE, validator files changed vs base) |
| same with `--base-ref 2b78fb6` | PASSED, same notices |
| `adp.cli publish-check --dir data`, `adp.cli approval-check` | PASSED |
| site: `npx vitest run` in three file groups (41 test files) | 685 tests passed, 0 failed |
| site: `npx astro check` | 0 errors, 0 warnings, 0 hints |
| site: `npm run build` | 19 pages built |

The trial worktree reused `node_modules` from the main checkout through a symlink, removed before the commit. `npm ci` was not run.

Not run: the Playwright browser acceptance (H8), macOS, Windows, Python other than 3.11, CI on GitHub. See `docs/ops/phase-1.1-handoff-drafts/browser-acceptance-plan.md`.

## H1 to H8 status

Definitions are from `docs/design/phase-1.1/content-quality-hardening/final-closure/final-closure-report.md`.

| ID | Topic | Status after this trial |
|---|---|---|
| H1 | `evidence_guard.py` Phase 1.1 rules | Resolved in the patch. `test_adp_evidence_guard_phase11.py` passes on Linux, including the `replace_with_same_name_other_case` case that failed on macOS |
| H2 | `test_adp_technical_evidence_audit.py` conflict | Resolved. Phase 2 side taken, one line added by the patch. Same procedure as r3 |
| H3 | `build.yml` fixed values (S32) | Resolved in the patch (see table above). Still needs the human review of the workflow diff that H3 named |
| H4 | prompt contract fixed values | Resolved. Only the `agentic.py` blob changed (generation stamp). `analysis.py`, `dual.py`, the instruction files and the golden outputs are unchanged and pass |
| H5 | script audit | Resolved. 71 scripts classified, counts re-measured, scanner extended for `replace_atomic` |
| H6 | ledger v2 parser | OPEN, needs a human decision. Design and recommendation in `h6-ledger-v2-analyzer-design.md` |
| H7 | ledger merge rule | Confirmed: validator PASSED for both base refs on the merged tree |
| H8 | Phase 2 browser acceptance | NOT_RUN. No browser binary in this environment. Handed to Kiro Crew |

## What this report does not claim

- The patch is not applied to PR #18 and not tested in GitHub CI.
- The trust anchor stays `CANDIDATE_UNAPPROVED`. No approval was created.
- `ADP_FAIL_ON_SKIP=1` was set for the trial, as in CI. The two skips are the exempt tests named in `conftest.py`.
- The counts above were measured on `7bc73b5` plus `2b78fb6`. Any later Phase 1.1 commit that adds a script or edits a pinned file needs the same re-measurement. `scan_dir` in `tests/adp/wp6_script_scan.py` prints the numbers the audit test compares against.
