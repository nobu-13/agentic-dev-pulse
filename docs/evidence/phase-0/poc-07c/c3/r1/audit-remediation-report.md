# POC-07C-3-R1 Audit Remediation Report

Repository: `nobu-13/agentic-dev-pulse`
Branch: `poc/07c-c3-filesystem-integrity` (HEAD `e5394e35b300a849011df68cd2a329a748f42f43` at the start; changes are NOT committed)
C-2 base commit: `ff1da023eab4b9da8c073f75f71a82ac240dc7d9`; `main`: `8523e8487535314f3d36ecbf9ab9e1c8008cc322`

Labels: **VERIFIED** = observed in this task. **REPORTED** = from an earlier record. **INFERENCE** = reasoning, not observed. **UNKNOWN** = not determined.

## 1. Start conditions (VERIFIED)

HEAD, local and remote branch, `main` and the C-2 review branch matched the expected SHAs; working tree clean; the C-2 hash list (27 entries) and the C-3 hash list (8 entries) were all OK; no `.scratch`; no bytecode. No `git_clone` was run. The only network use was one `git ls-remote` for these checks.

## 2. Findings reproduced before the fix (VERIFIED, `reproduction-before.txt`)

With the code of commit `e5394e35…` and artificial data inside `tests/poc-07c/.scratch/`:

| Scenario | Result before the fix |
|---|---|
| R21-a a stray file added after the first enumeration | **PASSED** |
| R21-b a registered file removed after it had been read | **PASSED** |
| R21-c a read file replaced by a new inode with identical content | **PASSED** |
| R21-d a read file rewritten in place with the same bytes | **PASSED** |
| R21-h 70 files added after the first enumeration | **PASSED** |
| R21-e a nested directory replaced | FAILED, but only because of other codes; no file-set change was reported |
| R23-o metadata of a file changed between lstat and open (same inode, same bytes) | **PASSED** |
| R22 a snapshot API | did not exist |
| public `check_filesystem(..., hooks=)` | accepted (signature `base_dir, ctx, hooks, platform, max_entries, max_depth`) |

Five scenarios were false accepts of the adapter, so a changed file set was accepted as PASSED.

## 3. R21: file-set re-verification

- After all reads, the publish root is enumerated a second time (`fs.fileset_unchanged`, new required check id). The walk is repeated by name from the root fd, so a replaced nested directory is opened again with `O_NOFOLLOW|O_DIRECTORY` and seen as a different inode. It is bounded by the same entry cap (64) and depth cap (4) and uses only `lstat` and directory opens: **no file content is read**, so an added file is never read.
- It compares, per directory: the set of names, the kind, the identity (device, inode) and the metadata (type, link count, size, mtime, ctime) of every entry, and the metadata of the root directory itself. Any difference gives FAILED with `fs.fileset_changed`. The fd-based boundary checks and the end-of-run root-chain check are unchanged.
- After the fix (VERIFIED, `reproduction-after.txt`, R21 cases): all of a, b, c, d, e, h are FAILED with `fs.fileset_changed`.
- **Not claimed**: this narrows the window between the first and the last look. A change that happens after the final enumeration, or a change that restores identity and timestamps, is not detected. TOCTOU in general is not solved.

## 4. R22: Validated Snapshot

- `FsResult.get_snapshot()` returns a `ValidatedSnapshot` only when the overall result is PASSED. For FAILED or NOT_VERIFIED it raises `SnapshotUnavailable`; the result object holds no snapshot (and no file bytes) in those cases.
- The snapshot holds: `files` (read-only `MappingProxyType` of verified path to `bytes`, registered payload files only), `sha256` (read-only mapping), `manifest_path`, `manifest_bytes`, `manifest_sha256`, `run_id`, `base_commit_sha`. Attributes are frozen (`__slots__`, `__setattr__`/`__delattr__` raise); values are of type `bytes`.
- It is built from the bytes recorded when each file was read and verified (`verified` set), never from placeholders; it is built only if the verified set equals the local payload set, otherwise the result becomes FAILED (`fs.snapshot_inconsistent`). The placeholders for unregistered files stay internal and are never in the snapshot.
- Accessing a snapshot never touches the disk (test: all scratch files changed/removed afterwards, the snapshot is unchanged, and no `os.open` is called during access).
- **Constraints**: this is an in-process API contract, **not a security boundary**: code in the same process can bypass it (for example through `object.__setattr__`). The snapshot says nothing about who produced the bytes. Authenticity, an independent verifier and the use of a snapshot for publication are left to C-4 / C-5.

## 5. R23: read-time consistency and limits

- After `open`, the metadata from `fstat` is compared in full (device, inode, type, link count, size, mtime, ctime) with the `lstat` taken just before; a difference gives `fs.metadata_changed` (identity or type differences keep `fs.identity_changed`).
- The pre-read size limits (from `lstat`) are kept. A cumulative budget now also limits the bytes actually read: each `os.read` is limited by the remaining budget and `fs.read_budget_exceeded` is raised before reading past it. The budget equals the total-size limit for payload files; the Manifest has its own (JSON) limit. Growth after the `fstat` is detected by reading exactly the expected number of bytes and then probing one more byte.
- `O_NONBLOCK` is kept; a test swaps the file for a FIFO between `lstat` and `open` (10 s alarm, finished in under 5 s). File descriptors are still released on exceptions (test: the lowest free descriptor number is the same before and after a run in which a hook raises).
- **Note (INFERENCE)**: with the full metadata comparison, a file cannot legitimately become larger than its `lstat` size before the read starts, so the cumulative budget is a second line of defence. Its exceeding case is exercised through the test-only read-budget override, not by a real growth race.

## 6. Interface separation (test seams)

- Public: `check_filesystem(base_dir, ctx)`: exactly two parameters. `hooks`, `platform`, `disable`, `kind_override`, `max_entries`, `max_depth` each raise `TypeError` (test `public_interface_rejects_test_arguments`).
- Test only: `_check_filesystem_with_test_seams(base_dir, ctx, hooks, platform, max_entries, max_depth)`; both call the same internal `_check`.
- **This is an interface separation, not a security boundary**: a leading underscore does not prevent a caller from using the seam function; a production build must still remove the seams from the module.
- Call changes in existing tests (recorded as required): in `tests/poc-07c/test_c3.py`, `run_fs` now calls `_check_filesystem_with_test_seams` instead of `check_filesystem`; `Scratch.start` resets its registry; `Scratch.replace_with_fifo` and `Scratch.replace_dir` were added. No case, expectation or description of the 50 C-3 cases was changed.

## 7. Report.accepted: design requirement for later work

`integrity.Report.accepted` was **not** changed. It is true when every recorded check passed and does not know which checks were required (VERIFIED in C-3, case `verdict_missing_id`). **Requirement for any later publication decision: it must not depend on `Report.accepted` alone.** It must use a verdict that checks the required check ids (such as `fs_verdict` against `REQUIRED`) and, in C-5, results produced by checks that the deciding process executes itself.

## 8. Publication

`publication_decision` is unchanged and still returns `(False, "PUBLICATION_NOT_IMPLEMENTED", ...)`, also for a PASSED result that carries a snapshot (test `publication_still_refused_with_snapshot`).

## 9. Test results (VERIFIED; written by the runner)

- New R1 tests (`test-cases.json` fixed before the implementation, SHA-256 `f52a9feb28403f4937c88013dce44b890d9c447d25a7a4e1e1aa46d524fab0c5`): 5 Test IDs, 18 cases, **18 PASS**, 0 FAIL, 0 SKIPPED, 0 INCONCLUSIVE; 0 false accepts, 0 false rejects, 0 exceptions; P0 18/18 (`test-run.txt`, `test-results.json`).
- Run 1 had **one failure caused by a defect in the test code, not in the implementation**: `snapshot_mapping_immutable` used `snap.files.__setitem__(...)`, but a `mappingproxy` has no `__setitem__` attribute, so the test raised `AttributeError` instead of exercising the assignment. The test was changed to use real `snap.files[x] = ...` / `del snap.files[x]` statements. The expected value was not touched. Run 1 is kept as `test-run-1-test-defect.txt` and `test-results-1-test-defect.json` (17 PASS, 1 EXCEPTION).
- Regression, existing C-3: 12 Test IDs, 50 cases, **50 PASS**, P0 43/43 (`regression-c3.txt`, `c3-regression-results.json`). Compared with the earlier C-3 results: same case set, same expectations, same verdicts, same overall results. The reported code sets grew in 5 cases (C3-10: `swap_regular_between_lstat_open`, `swap_to_symlink_between_lstat_open`, `append_after_open`, `same_size_rewrite_after_open`, `replace_after_read`), each by `fs.fileset_changed` because their hooks change the directory; the expected codes are still contained.
- Regression, C-2-R1: 59 Test IDs, 690 cases, **690 PASS**, P0 610/610 (`regression-c2-r1.txt`). The result JSON of this run is byte-identical to `c3/c2-regression-results.json` (SHA-256 `d2f3bbe955490d12add23013306e9ae1584c8f48758b6e29369b0a25a8ae644c`), so it was not stored again.
- POC-04D: not re-run; no change under `scripts/poc-04d`.
- No mutation testing was done (not requested), so the detection power of the R1 tests against weakened code is not measured.

## 10. Effect on existing evidence

The existing C-2 and C-3 evidence files were not modified. Because `filesystem_integrity.py` and `test_c3.py` were changed, the two matching entries of `c3/artifact-sha256.txt` no longer match their files; this is expected (the list is the record of the earlier commit). The new hashes are in `r1/artifact-sha256.txt`. C-2 files and the C-2 list are unchanged.

## 11. R24: record of unnecessary `git_clone` calls and other violations

| Item | Record |
|---|---|
| Tool call occurred | **VERIFIED from the conversation**: `git_clone` with `{"repository": "nobu-13/agentic-dev-pulse"}` was called without having been requested, at least three times: (A) at the very start of the first task (POC-07C-1), together with `get_learnings_for_prompt`; (B) after the final report of POC-07C-2, again with `get_learnings_for_prompt`; (C) after the final report of POC-07C-3. The Draft PR task for C-3 followed (C), which is why it was reported there. Whether there were further calls is UNKNOWN. |
| Return value | `{"repository":"nobu-13/agentic-dev-pulse"}` each time (the learnings calls returned an empty list). |
| Observed effect on Git state | VERIFIED at the start of this task: `git reflog` contains only the original `clone` entry (00:33:33) before our own checkout/commit entries; there is no `.git/FETCH_HEAD`; the local branches and remote-tracking refs are exactly the ones created by our own pushes plus those from the original clone. No change to the working tree was observed. |
| External communication | **UNKNOWN** (it cannot be determined from the repository state). |
| Cause | **UNKNOWN**. |
| Earlier records | The earlier reports (`poc-07c-r1-report.md` section 8 in PR #10, and the notes of the C-3 PR task) are not overwritten. |
| New violations in this task | None known. No `git_clone` was run on purpose; no file outside the three allowed directories (including `/tmp`, `/dev/shm`) was written; no bytecode; no chmod/chown/sudo; no recursive deletion; no commit, push or PR change. The one duplicate result file created by this task (`c2-regression-results.json`, byte-identical to an existing one) was removed because a stored copy was not needed. One test-code defect is recorded in section 9. |

## 12. Residual issues

1. Trusted Anchor, GitHub-side checks and publication (C-4, C-5) are not implemented; publication stays refused.
2. TOCTOU: the final re-enumeration narrows the window only. Same-granularity timestamp changes, privileged actors, mounts, bind mounts, case-insensitive filesystems, non-Linux hosts and real device nodes remain untested.
3. The snapshot and the interface separation are in-process conventions, not security boundaries.
4. The test seams are still in the module (as an underscore function and internal parameters) and must be removed from a production build.
5. `Report.accepted` is unchanged (design requirement in section 7).
6. The cumulative read budget is exercised only through the test override.
7. The R1 tests were not mutation-tested.
8. Enumeration cap (64) and depth (4) are provisional; time and credit use were not measured.

## 13. Per-case expectation and measurement

Generated from `test-cases.json` and `test-results.json`.

| Test ID | Case | Expected (fixed before the implementation) | Measured | Verdict |
|---|---|---|---|---|
| R21 | late_unregistered_file_added | FAILED [fs.fileset_changed] +side-assertion | FAILED [fs.fileset_changed] side-assertion=True | PASS |
| R21 | registered_file_removed_after_read | FAILED [fs.fileset_changed] | FAILED [fs.fileset_changed] | PASS |
| R21 | read_file_replaced_same_content_new_inode | FAILED [fs.fileset_changed] | FAILED [fs.fileset_changed] | PASS |
| R21 | read_file_rewritten_in_place_same_bytes | FAILED [fs.fileset_changed] | FAILED [fs.fileset_changed] | PASS |
| R21 | nested_directory_replaced | FAILED [fs.fileset_changed] | FAILED [fs.fileset_changed,fs.unregistered_directory,sets.unregistered_local_file] | PASS |
| R21 | many_files_added_bounded | FAILED [fs.fileset_changed] +side-assertion | FAILED [fs.fileset_changed] side-assertion=True | PASS |
| R22 | snapshot_available_when_passed | PASSED +side-assertion | PASSED side-assertion=True | PASS |
| R22 | snapshot_refused_when_failed | FAILED [files.hash_mismatch] +side-assertion | FAILED [files.hash_mismatch] side-assertion=True | PASS |
| R22 | snapshot_refused_when_not_verified | NOT_VERIFIED +side-assertion | NOT_VERIFIED side-assertion=True | PASS |
| R22 | snapshot_mapping_immutable | value=["TypeError", "TypeError", "AttributeError", true] | value=["TypeError", "TypeError", "AttributeError", true] | PASS |
| R22 | snapshot_unchanged_after_disk_change | value={"no_os_open_on_access": true, "snapshot_unchanged": true} | value={"no_os_open_on_access": true, "snapshot_unchanged": true} | PASS |
| R23 | metadata_changed_between_lstat_and_open | FAILED [fs.metadata_changed] | FAILED [fs.fileset_changed,fs.metadata_changed,sets.missing_local_file] | PASS |
| R23 | read_budget_exceeded | FAILED [fs.read_budget_exceeded] | FAILED [files.evidence_unbound,fs.read_budget_exceeded,json.empty,sets.missing_local_file] | PASS |
| R23 | read_budget_exact_boundary | PASSED | PASSED | PASS |
| R23 | fd_release_after_exception | value=true | value=true | PASS |
| R23 | nonblock_swap_to_fifo_does_not_block | FAILED [fs.identity_changed] +side-assertion | FAILED [fs.fileset_changed,fs.identity_changed,sets.missing_local_file] side-assertion=True | PASS |
| R24-IF | public_interface_rejects_test_arguments | value={"disable": "TypeError", "hooks": "TypeError", "kind_override": "TypeError", "max_depth": "TypeError", "max_entries": "TypeError", "platform": "TypeError", "signature": ["base_dir", "ctx"]} | value={"disable": "TypeError", "hooks": "TypeError", "kind_override": "TypeError", "max_depth": "TypeError", "max_entries": "TypeError", "platform": "TypeError", "signature": ["base_dir", "ctx"]} | PASS |
| R24-PUB | publication_still_refused_with_snapshot | value=[true, false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[true, false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |
