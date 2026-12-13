# Phase 1.1 script safety audit (WP1)

Scope: the 15 Phase 1.1 scripts at base HEAD 8c82fd2 (7 in `scripts/`, 8 in `scripts/_wp9/`), plus every script added or changed in `scripts/` between 8c82fd2 and this branch
(`git diff 8c82fd2..HEAD --name-status -- scripts`: 7 added, 6 modified). `approved_content_gate_verify.py` is not a Phase 1.1 script by name but changed in that range, so it is included.
Method: read each script, grep for write, delete, subprocess and network calls, run the changed ones against synthetic data. Status of this document: author's audit, to be checked by the independent Security Reviewer (see `security-review-request.md`).

## Finding and fix

| ID | Script | Problem | Fix |
|---|---|---|---|
| S-1 (HIGH) | `phase1_1_review_build.py` | `--out DIR` was taken as is. `mkdir(parents=True)`, then `shutil.rmtree(out, ignore_errors=True)` at the end unless `--keep`. `--out site`, `--out .` or `--out ..` deleted existing user directories, errors hidden. | Rewritten, see below. |
| S-2 (MEDIUM) | `phase1_1_audit_parse.py`, `phase1_1_ja013_verify.py` | `--out` overwrote any file, including the registered Evidence default (`audit-parse-result.json`, `ja-013-reproduction-r3.json`). | Output opened with mode `"x"` (exclusive create). An existing file gives exit 1 and a message; a new file name must be chosen. No existing Evidence file was changed. |

### S-1 design (`validate_out`, `open_dir`, `still_same`, `make_owned_temp`, `delete_owned_temp`)

1. Validation runs first, before any `mkdir`, write or delete. It only reads (`lstat`, `scandir`).
2. Rejected: empty value, NUL byte, any `..` component, any symbolic link in any existing component (nothing is followed), a non-directory, a missing parent (parents are never created).
3. Protected, compared in lexical and resolved form so relative and absolute spellings meet: the repository root, anything inside it (so `site`, `data`, `src`, `docs`, `scripts`, `tests`, `packages`, `schemas`, `.git`, `.github` and every child), anything that is an ancestor of the repository (its parent, `/`), the home directory and its ancestors.
4. An existing `--out` must be an empty real directory; a non-empty one is refused, never reused.
5. The script never deletes a `--out` directory, with or without `--keep`.
6. Without `--out` the script makes a private directory with `tempfile.mkdtemp(prefix="adp-review-build-")` (mode 0700) after validating the temp base itself (a `TMPDIR` inside the repository is refused), writes a marker file with a random token, and may delete only that directory.
7. TOCTOU: after validation the directory is created with `os.mkdir` (fails if anything, including a link, exists) and opened with `O_NOFOLLOW|O_DIRECTORY`; its `(st_dev, st_ino)` is recorded. Before the export, before the build, and immediately before deletion the script re-checks that the path is still not a link, has the same inode and still resolves to itself. Deletion additionally requires the parent to equal the temp base, the name prefix, and the marker content to equal the token. Deletion uses `shutil.rmtree` without `ignore_errors`; on Linux this is the fd-based implementation that does not follow links during the walk.
8. Rejected paths exit 2, message on stderr, nothing created.

Residual risk (stated, not hidden): a local attacker who can write in the parent directory can still win a race between the final inode re-check and the next path-based operation (`Path.mkdir`, the `npm` child using `ADP_OUT_DIR`). The window is small, the inode check narrows it, and the worst case for a user `--out` is writing into a directory the attacker substituted, never deleting. Deletion only happens in the private 0700 temp directory the script created. Case-insensitive file systems (macOS default) are not specially handled; symlinked system temp locations such as `/var` on macOS would be refused for `--out` (the default temp mode resolves the base first).

### Tests

`tests/test_phase1_1_review_build_safety.py` copies the script into a synthetic repository under `tmp_path` and checks that 30 dangerous `--out` values (relative and absolute `site`, `.`, `..`, repository root, `data`, `data/site-data`, `src`, `docs`, `scripts`, child of each, parent, grandparent, `/`, home, symlink to `site`, symlink child, symlink inside the repository, traversal spellings, existing file, empty string) exit non-zero with a byte-identical tree (path, type, mode, content, link target, hashed before and after). Further tests: non-empty directory, missing parent, safe `--out` kept, empty existing directory accepted, relative safe `--out`, default temp deleted while a foreign `adp-review-build-*` neighbour survives, `TMPDIR` inside the repository refused, replacement after validation (directory swapped for a symlink to `site`) is detected and nothing is deleted, wrong marker blocks deletion. Destructive cases run only on synthetic trees.

## Per-script table

Legend. Write: files the script can create or change. Delete: removals. Network: external communication. Overwrite: can it replace existing Evidence. Recovery: what is left after a failure and how to restore.
"Evidence dir" = `docs/evidence/phase-1.1/content-quality-hardening/`. Network column: `none` means no socket, HTTP or `gh` use in the script.

| # | Script | Origin | Write | Delete | Network | Overwrite of existing Evidence | Failure recovery |
|---|---|---|---|---|---|---|---|
| 1 | `phase1_1_review_build.py` | base | `--out` or private temp dir: `site-data/`, `dist/`, `xdg/` (npm build) | only own private temp dir (marker, inode, location checked); never a `--out` dir | `npm run build` child (local; may fetch nothing by itself, uses installed `node_modules`) | none (output outside the repository, refused inside) | Partial output stays in the temp dir only if `--keep`; otherwise deleted in `finally`. Exit codes: 2 refused, npm status otherwise. |
| 2 | `phase1_1_artifact_hashes.py` | base | `write`: Evidence dir `artifact-hashes.json` | none | none | `write` creates a new index file (`--out`, exclusive create) and refuses a different-content overwrite of any existing file, including the registered `artifact-hashes.json` (identical bytes are a no-op); `check` is read only and defaults to the current index `artifact-hashes-r4.json` | Rerun `write --out` with a new name; `git checkout` restores. Reads whole Evidence and design dirs only. |
| 3 | `phase1_1_findings.py` | base, modified | `generate`/`manifest`: `unified-findings.json`, `audit-input-manifest.json` in Evidence dir | none | none | `generate` replaces the findings file with a deterministic rebuild; `validate` is read only. Not run in this work package. | `git checkout`; validate reports errors. |
| 4 | `phase1_1_lang_residue.py` | base | none (stdout) | none | none | none | Read only. `--dist DIR` is read, any path accepted, never written. |
| 5 | `phase1_1_remediation_matrix.py` | base, modified | `write`: `unified-findings.json`, `remediation-matrix.json` | none | none | `write` replaces both with a deterministic rebuild; `check` read only | `git checkout`; `check` flags STALE. |
| 6 | `phase1_1_safety_review.py` | base | none (stdout) | none | none | none | Read only (`argv[1]` is a CHANGELOG directory that is read). |
| 7 | `phase1_1_wp9_candidates.py` | base, modified | `candidates/*/record.candidate.json`, `diff.json`, `article-revision-manifest.json`, `basis-ja-drafts.json`, `human-review-package/*` under Evidence dir (fixed `OUT`, `mkdir(parents=True)` inside it) | none | none | Regenerates candidate files in place. Reads `data/updates` read only. Not run in this work package. | Partial run leaves some regenerated and some old files; `git checkout` restores, rerun is idempotent. |
| 8 | `_wp9/ja_part1.py` | base, modified | none | none | none | none | Data module (Japanese strings), imports nothing with I/O. |
| 9 | `_wp9/ja_part2.py` | base, modified | none | none | none | none | Data module. |
| 10 | `_wp9/round1.py` | base, modified | none | none | none | none | Data and `re` only; the replacements run in memory. |
| 11 | `_wp9/round2.py` | base | none | none | none | none | Data and `re` only. |
| 12 | `_wp9/round3.py` | base | none | none | none | none | Data and `re` only. |
| 13 | `_wp9/round4.py` | base | none | none | none | none | Data and `re` only. |
| 14 | `_wp9/round5.py` | base | none | none | none | none | Data and `re` only. |
| 15 | `_wp9/round6.py` | base | none | none | none | none | Data and `re` only. |
| 16 | `_wp9/round7.py` | added | none | none | none | none | Data and `re` only. |
| 17 | `phase1_1_adjudicate.py` | added | `write`: `unified-findings.json` (fixed path) | none | `git -C <clone>` (local) and `gh api repos/awslabs/aidlc-workflows/releases/tags/<tag>` (read only GET through the GitHub gateway); reads the private audit inputs from `--inputs` | `write` replaces `unified-findings.json` with a rebuild; `check` read only. Not run in this work package. | Writes only after `validate_final` passes (single write call at the end); a failure leaves the old file. |
| 18 | `phase1_1_audit_parse.py` | added | `write`: `--out` (default `audit-parse-result.json`) | none | none (reads `--inputs`) | **Fixed (S-2)**: exclusive create, refuses existing files | Writes only when status is PASS; refusal exits 1. |
| 19 | `phase1_1_basis_review.py` | added | `write`: `basis-ja-review.json` (fixed path) | none | none (`git show <BASELINE_COMMIT>:<path>`, local) | `write` replaces its own derived review file; `check` read only. Not run in this work package. | `git checkout`. |
| 20 | `phase1_1_feat004_pass2.py` | added | `write`: `feat004-pass2.json` (fixed path) | none | none (reads dist directories passed by option) | `write` replaces its own derived file; `check` read only. Not run in this work package. | `git checkout`. |
| 21 | `phase1_1_ja013_verify.py` | added | `--out` (default `ja-013-reproduction-r3.json`) | none | none (`git` against a local clone only, "no network use by this script") | **Fixed (S-2)**: exclusive create, refuses existing files | Exit 2 if the clone lacks the pinned objects (nothing written); exit 1 if the output exists. |
| 22 | `phase1_1_legacy_revisions.py` | added | `write`: `legacy_approved_revisions.json` via `GC.LEGACY_REVISIONS_PATH` | none | none | Already refuses when the file exists ("the legacy list is closed"); `check` read only | Refusal exits 1; no partial write. |
| 23 | `approved_content_gate_verify.py` | modified (excludes `PHASE11_*` codes) | `main` without `--check`: `publication-gate-results.json` (past Evidence path via `write_json`) | `shutil.rmtree` of a `tempfile.mkdtemp()` copy it created (`run_case`, in `finally`) | none | Past registered Evidence: `--check` compares only. Writing without `--check` would replace it; it was not run. The change in this range only filters codes so stored evidence stays reproducible. | Temp dir removed in `finally`; official data copied, never edited in place. |

Totals: 23 scripts audited. Delete operations in this set: 2 (S-1 owned temp dir, row 23 own temp copy). Network use: 1 (`gh api` GET in row 17). No script pushes, posts or writes to a remote. No script was found that deletes or writes outside its documented target after S-1 and S-2.

## Remaining observations (no code change)

- Rows 3, 5, 7, 17, 19, 20: fixed-path regenerators replace their own derived Evidence files. They are generator outputs, tracked by `artifact-hashes.json` and git, and they were not run for this work package (no Evidence file changed). A policy "new file names only" for them would break the existing `check`/`write` contract and the tests that depend on it; recommended instead: the hash check and the Phase 2 ledger detect drift. The Security Reviewer is asked to confirm this decision.
- Row 23 and the older `scripts/*.py` outside Phase 1.1 were not audited beyond this one script.
- `__pycache__` directories are created by imports (ignored by `.gitignore`; `artifact_hashes` skips them).
