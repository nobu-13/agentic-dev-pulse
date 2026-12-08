# POC-07C-3 Filesystem Integrity Verification Report

Repository: `nobu-13/agentic-dev-pulse`
Base: `review/poc-07c-c2-independent-audit` @ `ff1da023eab4b9da8c073f75f71a82ac240dc7d9` (parent `main` @ `8523e8487535314f3d36ecbf9ab9e1c8008cc322`)
Working branch: `poc/07c-c3-filesystem-integrity` (not committed, not pushed)

Labels used below: **VERIFIED** = observed in this task by a command or the test runner. **REPORTED** = taken from an earlier record. **INFERENCE** = reasoning from the code or from OS documentation, not observed. **UNKNOWN** = not checked.

## 1. Scope

PoC only. The Evidence / Manifest / contract checks of C-2-R1 are applied to real files through an independent Filesystem Adapter. Not implemented: Trusted Anchor (C-4), GitHub-side checks and publication (C-5), production code.

## 2. Start conditions (VERIFIED)

- `main` = `8523e84…` locally and on the remote (`git ls-remote`). Review branch = `ff1da023…` locally and on the remote.
- PR #10: Draft, open, not merged, head `ff1da023…` (read through `gh api`).
- Working tree clean; `artifact-sha256.txt` (27 entries) all OK.
- The base commit changes 28 files, all added, all inside the three allowed directories.
- `tests/poc-07c/.scratch/` did not exist before the run.
- Only network use: `git ls-remote` and one read of PR #10.

## 3. Files

New (nothing existing was modified; the 9 pre-existing implementation/test files have the same SHA-256 as in the base commit; `scripts/poc-04d` has no diff):
- `scripts/poc-07c/filesystem_integrity.py`: the adapter.
- `tests/poc-07c/test_c3.py`: builds artificial situations and measures; expectations are loaded from `c3/test-cases.json`.
- `docs/evidence/phase-0/poc-07c/c3/`: this report, `test-cases.json`, `test-results.json`, `test-run.txt`, `regression-c2-r1.txt`, `c2-regression-results.json`, `artifact-sha256.txt`.

Reused unchanged: `strict.load_json_bytes` (strict JSON, size, depth, number length), `integrity.check_s2` (S1+S2 checks on in-memory bytes), `integrity.Report`, `integrity.expand_template`, `integrity.path_problem`, `integrity.make_ctx` (limits), the schemas and the contract.

## 4. Design

The adapter turns a directory into the `local_files` view that `check_s2` already understands, and hands over only bytes it has read and verified itself.

1. **Capabilities (VERIFIED on this host):** `O_NOFOLLOW`, `O_DIRECTORY`, `O_CLOEXEC`, `O_NONBLOCK`, `open`/`stat` with `dir_fd`, `stat` with `follow_symlinks=False`, `scandir(fd)`, `fstat`. If any is missing the result is FAILED (`fs.capability_missing`) before anything is opened.
2. **Root and ancestors:** the base directory is opened from `/` one component at a time with `O_NOFOLLOW|O_DIRECTORY`; then every component of the publish root from the contract is opened the same way relative to the previous fd. A symlink, a missing component or a non-directory fails the check (`fs.root_symlink`, `fs.root_missing`, `fs.root_not_directory`). Paths are never joined into one string and reopened. The ancestors of the scratch area on this host are plain directories (VERIFIED by `lstat`).
3. **Path boundary:** the allowed root comes from the contract (`publish_root` with the validated run id). Containment is by fd chain, not by string prefix. Names are checked against the same allow-list as the Manifest (`path_problem`), so `..`, `.`, backslash, NUL, spaces and look-alike directories are refused; manifest paths outside the root are rejected by S2 and are never opened (the look-alike, traversal and absolute-path decoys are never read: VERIFIED).
4. **Enumeration:** `scandir` on the root fd under an entry cap (64) and a depth cap (4); the cap stops the listing early. Every entry is classified with `lstat` (no content read). Directories are opened with `O_NOFOLLOW|O_DIRECTORY` and compared with the `lstat` identity.
5. **File types:** only regular files with `st_nlink == 1` are read. Symlinks, hard links, FIFOs, sockets, devices, directories at a registered path and unregistered directories are refused; an unclassifiable type gives NOT_VERIFIED with the reason. The type is known before any open, so a FIFO is never opened.
6. **Read:** `lstat` (compare with the enumeration) → `open(O_NOFOLLOW|O_NONBLOCK)` → `fstat` (device, inode, type, link count, size) → bounded read of at most size+1 bytes → `lstat` by name again (must still be the same inode and link count) → `fstat` again (device, inode, type, link count, size, mtime, ctime unchanged). The bytes returned are the bytes hashed by S2 and recorded in `handed_sha256`.
7. **Limits (PoC provisional, same as C-2-R1):** JSON 1048576 bytes, depth 32, 4300 digits, 20 files, 1048576 bytes per file, 20971520 bytes in total. Sizes come from `lstat` and are checked before any payload read; a failure means no payload file is read (VERIFIED by the `payload_reads` counter). The Manifest is read first (bounded by the JSON limit) because its registered paths decide which files are read; unregistered files are never read.
8. **Root recheck:** at the end the base directory and every component of the root chain are compared with the identities recorded when they were opened (`fs.root_replaced`).
9. **Fail closed:** any unexpected exception becomes FAILED (`internal.exception`); checks that did not run are NOT_VERIFIED.

### Report completeness
`integrity.Report.accepted` is true when every *recorded* check passed; it does not know which checks were required. VERIFIED (case `verdict_missing_id`): a report with one required id missing is `accepted == True`. The adapter therefore decides with `fs_verdict(checks, REQUIRED)`: a missing, duplicate or unknown id, or an invalid result, gives FAILED; not-run checks give NOT_VERIFIED; PASSED only if every required id is present once and PASSED. `Report` itself was not changed (the existing contract is intact).

### Test seams in production code
`check_filesystem(..., hooks=, platform=)` exposes deterministic hook points (`after_root_open`, `after_enumeration`, `after_lstat`, `after_open`, `after_read`, `before_root_recheck`), a `disable` list that simulates a missing capability, and a `kind_override` that simulates an unclassifiable type. They exist only to make C3-09 and C3-10 deterministic. A production version must remove them or isolate them in tests.

## 5. TOCTOU: what is and is not claimed

Mitigated (VERIFIED by deterministic hooks inside `.scratch`):
- replacement of the file by another regular file between the check and the open (identity differs: `fs.identity_changed`);
- replacement by a symlink between the check and the open (`O_NOFOLLOW`: `fs.symlink`);
- growth of the same inode after the open (`fs.changed_during_read`);
- an in-place rewrite of the same size after the open, 50 ms later (mtime/ctime: `fs.changed_during_read`);
- replacement of the name after the read (`fs.replaced_after_read`; the changed content never enters the local view);
- replacement of the publish root by a symlink after it was opened (the already opened directory fd keeps being used; `fs.root_replaced` at the end).

Not claimed (INFERENCE / UNKNOWN):
- **This is not a proof of TOCTOU resistance.** The hooks are deterministic single events, not a race test.
- An in-place rewrite of identical size that falls inside the filesystem timestamp granularity may not change mtime/ctime and would not be detected by the metadata comparison. It would still have to match the Manifest hash, because S2 hashes the very bytes that were read; a writer who can also change the Manifest is outside what hashes can show (see C-2 trust boundaries).
- A process with the same privileges can change anything between any two syscalls; ancestors above the verified base directory are checked once at the start and once for the base identity at the end only.
- Bind mounts, mount changes, case-insensitive filesystems, non-Linux hosts, `O_PATH` behaviour and real device nodes were not exercised (UNKNOWN). Device types are only covered by classifying synthetic `st_mode` values.
- The test environment is a sandbox that reported UID 0 earlier (REPORTED in POC-07B); isolation boundaries were not probed.

## 6. Results

All figures come from `test-results.json` / `test-run.txt` (VERIFIED, written by the runner).

- C-3: 12 Test IDs, 50 cases: PASS 50, FAIL 0, SKIPPED 0, INCONCLUSIVE 0; false accepts 0, false rejects 0, exceptions 0. P0: 43 cases, all PASS. `Ran 13 tests ... OK` (12 IDs + a check that every spec entry was recorded).
- The case file `test-cases.json` (SHA-256 `a52617df241f825a2038943ae84a2ae599d9f367fa6dc4505f2897a27973bad0`) was written before the first run and has not changed since.
- C-2-R1 regression (`regression-c2-r1.txt`, `c2-regression-results.json`): 59 Test IDs, 690 cases, 690 PASS; P0 610/610; `Ran 60 tests ... OK`.
- POC-04D: not re-run (as instructed). No diff under `scripts/poc-04d`; the 9 existing implementation/test files are byte-identical to the base commit.
- `publication_decision` still returns `(False, "PUBLICATION_NOT_IMPLEMENTED", …)`, also right after a PASSED filesystem result (case `fs_pass_then_publication_refused`).
- The socket case could be created in this sandbox (through `/proc/self/fd/<dirfd>/name`), so it is not INCONCLUSIVE.

### Scratch area clean-up (VERIFIED)
Every artificial entry was registered when created: 412 registered, 409 removed by `unlink`/`rmdir` one by one (never recursive), 3 had already been consumed by the test's own `os.replace`; no problems; `.scratch` removed; no leftover. No file was created outside `tests/poc-07c/.scratch/`, none in `/tmp` or `/dev/shm`, no bytecode cache. No symlink or hard link pointed outside the scratch area; no device node was created.

## 7. Per Test ID: expectation and measurement

The table is generated from `test-cases.json` and `test-results.json`.

| Test ID | Case | Pri | Expected (fixed before the run) | Measured | Verdict |
|---|---|---|---|---|---|
| C3-01 | normal_basic | P0 | PASSED +side-assertion | PASSED side-assertion=True | PASS |
| C3-01 | normal_with_optional_notes | P0 | PASSED +side-assertion | PASSED side-assertion=True | PASS |
| C3-01 | normal_check_ids_exact | P0 | value=true | value=true | PASS |
| C3-02 | missing_data_json | P0 | FAILED [sets.missing_local_file] | FAILED [sets.missing_local_file] | PASS |
| C3-02 | missing_evidence_json | P0 | FAILED [sets.missing_local_file,json.empty] | FAILED [files.evidence_unbound,json.empty,sets.missing_local_file] | PASS |
| C3-02 | missing_manifest | P0 | FAILED [manifest.not_present] | FAILED [json.empty,manifest.not_present] | PASS |
| C3-03 | unregistered_file_root | P0 | FAILED [sets.unregistered_local_file] | FAILED [sets.unregistered_local_file] | PASS |
| C3-03 | unregistered_empty_dir | P0 | FAILED [fs.unregistered_directory] | FAILED [fs.unregistered_directory] | PASS |
| C3-04 | tamper_same_size | P0 | FAILED [files.hash_mismatch] | FAILED [files.hash_mismatch] | PASS |
| C3-04 | tamper_evidence | P0 | FAILED [files.evidence_unbound,files.hash_mismatch] | FAILED [files.evidence_unbound,files.hash_mismatch] | PASS |
| C3-05 | empty_data_file | P0 | FAILED [files.empty] | FAILED [files.empty,files.hash_mismatch,files.size_mismatch] | PASS |
| C3-05 | size_mismatch_shorter | P0 | FAILED [files.size_mismatch,files.hash_mismatch] | FAILED [files.hash_mismatch,files.size_mismatch] | PASS |
| C3-06 | similar_dir_name_not_read | P0 | FAILED [manifest.outside_publish_root] +side-assertion | FAILED [manifest.outside_publish_root,manifest.path_not_allowed,sets.missing_local_file] side-assertion=True | PASS |
| C3-06 | traversal_decoy_not_read | P0 | FAILED [manifest.path_invalid] +side-assertion | FAILED [manifest.path_invalid,manifest.path_not_allowed,sets.missing_local_file] side-assertion=True | PASS |
| C3-06 | absolute_path_decoy_not_read | P0 | FAILED [manifest.path_invalid] +side-assertion | FAILED [manifest.path_invalid,manifest.path_not_allowed,sets.missing_local_file] side-assertion=True | PASS |
| C3-06 | root_missing | P0 | FAILED [fs.root_missing] | FAILED [fs.root_missing] | PASS |
| C3-06 | invalid_filename_on_disk | P1 | FAILED [fs.name_invalid] +side-assertion | FAILED [fs.name_invalid] side-assertion=True | PASS |
| C3-07 | symlink_registered_file | P0 | FAILED [fs.symlink] +side-assertion | FAILED [fs.symlink,sets.missing_local_file] side-assertion=True | PASS |
| C3-07 | symlink_directory | P0 | FAILED [fs.symlink] | FAILED [fs.symlink,fs.unregistered_directory] | PASS |
| C3-07 | symlink_publish_root | P0 | FAILED [fs.root_symlink] | FAILED [fs.root_symlink] | PASS |
| C3-07 | symlink_ancestor | P0 | FAILED [fs.root_symlink] | FAILED [fs.root_symlink] | PASS |
| C3-08 | hardlink_registered | P0 | FAILED [fs.hardlink] | FAILED [fs.hardlink,sets.missing_local_file] | PASS |
| C3-08 | hardlink_from_outside_root | P0 | FAILED [fs.hardlink] | FAILED [fs.hardlink,sets.missing_local_file] | PASS |
| C3-09 | fifo_registered | P0 | FAILED [fs.not_regular] +side-assertion | FAILED [fs.not_regular,sets.missing_local_file] side-assertion=True | PASS |
| C3-09 | directory_at_registered_path | P0 | FAILED [fs.not_regular] | FAILED [fs.not_regular,sets.missing_local_file] | PASS |
| C3-09 | socket_registered | P1 | FAILED [fs.not_regular] | FAILED [fs.not_regular,sets.missing_local_file] | PASS |
| C3-09 | classify_special_modes_unit | P1 | value=["file", "dir", "symlink", "fifo", "socket", "chr", "blk", "unknown"] | value=["file", "dir", "symlink", "fifo", "socket", "chr", "blk", "unknown"] | PASS |
| C3-09 | capability_missing_fail_closed | P0 | FAILED [fs.capability_missing] +side-assertion | FAILED [fs.capability_missing] side-assertion=True | PASS |
| C3-09 | unclassifiable_type_not_verified | P1 | NOT_VERIFIED +side-assertion | NOT_VERIFIED side-assertion=True | PASS |
| C3-10 | swap_regular_between_lstat_open | P0 | FAILED [fs.identity_changed] +side-assertion | FAILED [fs.identity_changed,sets.missing_local_file] side-assertion=True | PASS |
| C3-10 | swap_to_symlink_between_lstat_open | P0 | FAILED [fs.symlink] +side-assertion | FAILED [fs.symlink,sets.missing_local_file] side-assertion=True | PASS |
| C3-10 | append_after_open | P0 | FAILED [fs.changed_during_read] | FAILED [fs.changed_during_read,sets.missing_local_file] | PASS |
| C3-10 | same_size_rewrite_after_open | P0 | FAILED [fs.changed_during_read] | FAILED [fs.changed_during_read,sets.missing_local_file] | PASS |
| C3-10 | replace_after_read | P0 | FAILED [fs.replaced_after_read] +side-assertion | FAILED [fs.replaced_after_read,sets.missing_local_file] side-assertion=True | PASS |
| C3-10 | root_replaced_after_open | P0 | FAILED [fs.root_replaced] | FAILED [fs.root_replaced] | PASS |
| C3-10 | benign_hook_pass | P1 | PASSED | PASSED side-assertion=True | PASS |
| C3-11 | files_at_limit_20 | P1 | PASSED | PASSED | PASS |
| C3-11 | files_21_on_disk | P0 | FAILED [fs.too_many_files] +side-assertion | FAILED [fs.too_many_files] side-assertion=True | PASS |
| C3-11 | enumeration_cap_tightened | P0 | FAILED [fs.enumeration_limit] +side-assertion | FAILED [fs.enumeration_limit] side-assertion=True | PASS |
| C3-11 | file_size_over_tightened_limit | P0 | FAILED [fs.file_too_large] +side-assertion | FAILED [fs.file_too_large] side-assertion=True | PASS |
| C3-11 | total_over_tightened | P0 | FAILED [fs.total_too_large] +side-assertion | FAILED [fs.total_too_large] side-assertion=True | PASS |
| C3-11 | ceiling_1MiB_file_ok | P1 | PASSED | PASSED | PASS |
| C3-11 | ceiling_plus_one_rejected | P0 | FAILED [fs.file_too_large] +side-assertion | FAILED [fs.file_too_large] side-assertion=True | PASS |
| C3-11 | manifest_over_limit | P0 | FAILED [fs.manifest_too_large] +side-assertion | FAILED [fs.manifest_too_large] side-assertion=True | PASS |
| C3-12 | hook_exception_fail_closed | P0 | FAILED [internal.exception] | FAILED [internal.exception] | PASS |
| C3-12 | verdict_missing_id | P0 | value={"legacy_accepted": true, "verdict": "FAILED"} | value={"legacy_accepted": true, "verdict": "FAILED"} | PASS |
| C3-12 | verdict_duplicate_id | P0 | value="FAILED" | value="FAILED" | PASS |
| C3-12 | verdict_unknown_id | P0 | value="FAILED" | value="FAILED" | PASS |
| C3-12 | verdict_not_run_is_not_verified | P0 | value="NOT_VERIFIED" | value="NOT_VERIFIED" | PASS |
| C3-12 | fs_pass_then_publication_refused | P0 | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | value=[false, "PUBLICATION_NOT_IMPLEMENTED"] | PASS |

## 8. Instruction compliance

- Network: `git ls-remote` and one `gh api` read of PR #10 for the start conditions; no other external access. No `git clone`, no fetch.
- No file outside `scripts/poc-07c/`, `tests/poc-07c/` (including `.scratch`) and `docs/evidence/phase-0/poc-07c/`; no `/tmp` or `/dev/shm` file; no bytecode cache; no chmod/chown/sudo; no recursive deletion; no mount or namespace change; no credential access; no environment dump; no package installation.
- No commit, push or PR; PR #10 and the review branch were not touched.
- No violation of this task's instructions is known (UNKNOWN is not claimed as none: the checks above are the ones that were run).
- Earlier violations remain recorded in `poc-07c-r1-report.md` section 8.

## 9. Not implemented / residual issues

1. Trusted Anchor, GitHub-side checks, publication decision (C-4, C-5). `publication_decision` stays a constant refusal.
2. TOCTOU: see section 5. No concurrency stress test, no claim of general resistance.
3. Real device nodes, mounts, bind mounts, non-Linux hosts, case-insensitive filesystems were not tested.
4. The hook / `disable` / `kind_override` seams are in the adapter and must not ship to production as they are.
5. The enumeration cap (64 entries) and depth (4) are PoC provisional values; a larger legitimate tree would be refused (fail closed).
6. `Report.accepted` of C-2 still ignores required ids; only the adapter's `fs_verdict` is strict. Whether to fix `Report` itself is a decision for the reviewer (changing it would touch the existing report contract).
7. Unregistered regular files are not read: they are passed as empty placeholders so that S2 reports them as unregistered; their size is therefore only limited by the entry/file-count limits.
8. No mutation testing of the adapter was done (not requested), so the detection power of the C-3 tests against weakened code is not measured.
9. Time and credit use were not measured by the platform.

## 10. Hand-over

C-4 / C-5 must treat the adapter's PASSED as "these bytes were read from regular files under a verified root and are consistent with the contract and the Manifest", not as proof of authenticity, and must not use it as a publication decision.
