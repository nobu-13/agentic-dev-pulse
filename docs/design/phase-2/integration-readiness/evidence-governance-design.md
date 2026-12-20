# Integration readiness: evidence governance for Phase 0/1, Phase 1.1 and Phase 2

Status: DESIGN ONLY, NOT APPROVED, NOT IMPLEMENTED. No code, test, manifest, ledger or evidence file was changed. Every code change below is a proposal for step 6 of `conflict-resolution-plan.md`.

Labels: **VERIFIED** (read or run in this session), **INFERENCE** (reasoned, not run), **UNKNOWN**, **NOT_EXECUTED**.

## 0. Summary

| Phase | Regime | Protection | Change needed |
| --- | --- | --- | --- |
| Phase 0 and Phase 1 (`docs/evidence/phase-0/`, `docs/evidence/phase-1/`) | full freeze | `past-evidence-manifest.json` (194) plus `phase1-extended-manifest.json` (1346) = 1540 files; frozen diff and coverage against the merge base; strict mode | none |
| Phase 1.1 (`docs/evidence/phase-1.1/`) | append-only | new ledger `docs/evidence/ledgers/phase-1.1.json`, format `adp-evidence-ledger/v2`, registered once from the `main` commit that contains the Architect-approved Phase 1.1 tree | new guard regime, new ledger, new tests |
| Phase 2 (`docs/evidence/phase-2/`) | append-only | existing `docs/evidence/phase-2/ledger.json`, `adp-evidence-ledger/v1`, 38 entries | none (only generalised code paths) |

Adding `docs/evidence/phase-1.1/` to an exclusion or prefix list is rejected (section 12).

## 1. Current guard (VERIFIED, `src/adp/evidence_guard.py` at `c22d28e`, 734 lines)

- Constants: `PHASE2_ROOT = "docs/evidence/phase-2/"`, `LEDGER_PATH = "docs/evidence/phase-2/ledger.json"`, `LEDGER_SCHEMA = "adp-evidence-ledger/v1"`, `FROZEN_ROOTS = ("docs/evidence/phase-0/", "docs/evidence/phase-1/")`, `WP_ID_RE = wp[0-9]+[a-z]?(-[0-9]+)?`, `COMPONENT_RE = [A-Za-z0-9._-]+`, `ALLOWED_EXT = (.json, .md, .txt, .csv)`, `MAX_FILE_BYTES = 1 MiB`, `MAX_PATH_LEN = 200`.
- File walk without following links. Every regular file outside phase-2 that is in neither manifest is `UNEXPECTED_FILE`, tracked or not. The only exception is an untracked `__pycache__/*.cpython-*.pyc`.
- `validate_phase2_path`: under `docs/evidence/phase-2/`, either `ledger.json` or `<wp-id>/<...>` with `WP_ID_RE`, allowed extension, no hidden, empty, `.` or `..` component, NFC, no backslash or NUL.
- `porcelain_violations`: any `git status` line for a path under `docs/evidence` outside phase-2 is `PORCELAIN_PHASE1`. Under phase-2 only additions are allowed, and `M` only on the ledger.
- `_history_checks`: the ledger at HEAD, at the merge base and at the base tip must be kept by the working ledger. Every parent-to-child edge of `rev-list --parents HEAD <base tip>` must not remove or change an entry. Every ledger version must parse. The frozen diff `git diff --name-status --no-renames <merge base> -- docs/evidence/phase-0 docs/evidence/phase-1` must be empty. Both manifests together must equal the Phase 0/1 tree of the merge base.
- Strict mode: on under `GITHUB_ACTIONS=true`, `CI=true` or `ADP_EVIDENCE_STRICT=1`. Any condition that prevents a complete check is a `STRICT_*` violation (or `PHASE1_EXT_MISSING`).

What the guard does with Phase 1.1 today: all 187 files are `UNEXPECTED_FILE`. In an uncommitted merge they are also `PORCELAIN_PHASE1`. The frozen diff does not see them, because git pathspecs match whole path components and `docs/evidence/phase-1` does not match `docs/evidence/phase-1.1` (VERIFIED in the trial, `conflict-resolution-plan.md` section 4).

## 2. Requirements

| ID | Requirement |
| --- | --- |
| G1 | Phase 0/1: the 1540 files stay byte-identical, with no addition, edit, deletion, rename or mode change. Existing manifests, pins and strict mode unchanged |
| G2 | Phase 1.1: every file present at registration stays byte-identical forever. New files are allowed only under the Phase 1.1 root, only with a ledger entry, and only by adding entries. No edit, deletion or rename of a ledger-listed file |
| G3 | Phase 2: unchanged rules |
| G4 | No file may leave one phase and enter another (cross-phase move). A move counts as a deletion plus an addition and fails at the source |
| G5 | Every new condition that prevents a complete check is a `STRICT_*` violation in strict mode and a LIMITED result outside it |
| G6 | A merge of two branches that both append keeps the union of entries. Two different blobs for one path are a violation, never a choice |
| G7 | The ledger lives where no Phase 1.1 writer writes, and its registration is verifiable without git history |

## 3. Phase 0/1: full freeze (unchanged)

Proof of the count (VERIFIED in this session):

- `git ls-tree -r --name-only <ref> docs/evidence/phase-0 docs/evidence/phase-1 | wc -l` is 1540 on `e2aea21`, `c22d28e` and `8c82fd2`, and the `ls-tree` digest is the same on all three (`f3fbcd50507d9db8...`).
- The past-evidence manifest has 194 entries and the extended manifest 1346. They do not overlap, and their union equals the `e2aea21` tree path by path and blob by blob.
- `docs/evidence` on `8c82fd2` contains `phase-0` (80), `phase-1` (1460) and `phase-1.1` (187). Nothing else.

Design: keep `FROZEN_ROOTS`, both manifests, `PINNED_MANIFEST_BLOB`, `PINNED_EXT_MANIFEST_BLOB`, the coverage check and `FROZEN_CHANGED_VS_BASE` exactly as they are. Do not add `phase-1.1` to `FROZEN_ROOTS`: the coverage check would then compare the manifests with a tree that contains 187 files no manifest lists.

## 4. Phase 1.1: allowed paths and file rules

Phase 2's rules cannot be reused unchanged (VERIFIED by applying `validate_phase2_path` to the 187 paths with `phase-1.1` replaced by `phase-2`): all 187 give `WP_DIR_INVALID`, because the directory is `content-quality-hardening` and not a WP id, and 28 give `EXT_NOT_ALLOWED` (22 `.png`, 6 `.mjs`).

Proposed rule `validate_phase11_path(path)`:

- Same generic checks as `validate_phase2_path`: a string, no backslash, no NUL, not absolute, NFC, every component matches `COMPONENT_RE`, no empty, `.`, `..` or dot-prefixed component, length at most 200 (`PATH_TOO_LONG`).
- `parts[:3] == ["docs", "evidence", "phase-1.1"]`, otherwise `PATH_INVALID`.
- At least two components below the root, and the first matches `P11_SLUG_RE = [a-z][a-z0-9]*(?:-[a-z0-9]+)*`, otherwise `P11_DIR_INVALID`. `content-quality-hardening` matches; a file directly under `docs/evidence/phase-1.1/` does not. `WP_ID_RE` stays Phase 2 only.
- Extension in `P11_EXT = (".json", ".md", ".txt", ".csv", ".png", ".mjs")`, otherwise `EXT_NOT_ALLOWED`. Whether new `.mjs` files (browser probe scripts kept as evidence) stay allowed after registration is decision D-E1.
- Size at most `MAX_FILE_BYTES` (largest today 742,131 bytes, VERIFIED), otherwise `TOO_LARGE`.
- Content: text extensions go through `content_problems` (UTF-8, no NUL, no secret pattern). Running it on the 165 non-PNG files at `8c82fd2` found no problem (VERIFIED). A `.png` must start with the 8-byte PNG signature (`P11_CONTENT_INVALID` otherwise).
- Mode `100644` in the index (`MODE_CHANGED`), regular file (`SYMLINK_OR_SPECIAL`), no case or NFC collision (`CASE_COLLISION`). These walk-level checks already cover all of `docs/evidence` (VERIFIED, code read). All 187 files are `100644` today (VERIFIED).

The only other new allowed path under `docs/evidence` is exactly `docs/evidence/ledgers/phase-1.1.json`. Any other file under `docs/evidence/ledgers/` is `UNEXPECTED_FILE`.

## 5. Phase 1.1 ledger

### 5.1 Location: `docs/evidence/ledgers/phase-1.1.json`

| Option | For | Against | Verdict |
| --- | --- | --- | --- |
| `docs/evidence/ledgers/phase-1.1.json` | No Phase 1.1 writer writes there. The scanner lists the Phase 1.1 scripts' fixed destinations under `docs/evidence/phase-1.1/content-quality-hardening/`, and the report-only test writes there too (VERIFIED). The Phase 1.1 root then holds evidence only, so the rule is "every file is a ledger entry", with no self-entry exception. One CODEOWNERS line covers all future ledgers. A later phase (1.2, 3) gets `ledgers/<phase>.json` without a new exception | Not symmetric with `phase-2/ledger.json`. One new allowed path outside the phase roots | **Chosen** |
| `docs/evidence/phase-1.1/ledger.json` | Mirrors Phase 2 | Inside the tree that Phase 1.1 tooling treats as its own: `phase1_1_artifact_hashes.py` already globs the Phase 1.1 evidence directory and rewrites a file there (VERIFIED). A future Phase 1.1 job writing next to its evidence could touch it | Acceptable fallback |
| `docs/evidence/phase-2/ledgers/phase-1.1.json` | Under the guarded Phase 2 tree | `ledgers` fails `WP_ID_RE` (`WP_DIR_INVALID`), and a mutable file cannot be a Phase 2 ledger entry. Mixes Phase 1.1 governance into Phase 2 evidence | Rejected |
| Move `phase-2/ledger.json` to `ledgers/phase-2.json` for symmetry | Symmetric | Deleting the ledger path is `LEDGER_REMOVED_IN_HISTORY` on the next edge, and every earlier commit would fail the history walk against the new path. No benefit | Rejected |

### 5.2 Format: `adp-evidence-ledger/v2`

```json
{
 "schema": "adp-evidence-ledger/v2",
 "phase": "phase-1.1",
 "root": "docs/evidence/phase-1.1/",
 "registration": {
  "source_commit": "<P11_APPROVED, 40 hex>",
  "main_commit": "<M1, 40 hex>",
  "tree": "<T11 = git tree id of docs/evidence/phase-1.1 at M1>",
  "file_count": 187,
  "entries": {"docs/evidence/phase-1.1/content-quality-hardening/...": "<blob sha>"}
 },
 "entries": {}
}
```

Rules:

- Exact key sets at each level; duplicate keys rejected (same `_no_duplicates` hook as v1). Every sha matches `SHA_RE`.
- `phase` and `root` must equal the values bound to the ledger path. Each ledger path accepts exactly one schema: v1 at `docs/evidence/phase-2/ledger.json`, v2 at `docs/evidence/ledgers/phase-1.1.json`. A v1 document at the Phase 1.1 path, or the reverse, is `LEDGER_INVALID` (no downgrade).
- `registration.entries` and `entries` are disjoint, and every path passes `validate_phase11_path`.
- `registration.file_count == len(registration.entries)`.
- `registration.tree` must equal the git tree id computed in pure Python from `registration.entries`. This is a recursive tree object with mode `100644`, entries sorted the git way (a directory sorts as `name/`), and SHA-1 over `tree <len>\0<entries>`. This check needs no git and no history. It ties the whole registration to one 40-hex value that tests can pin (`PINNED_P11_REGISTRATION_TREE`).
- `registration` never changes on any history edge once it exists (`LEDGER_REGISTRATION_CHANGED`). `entries` only grows.

Why v2 and not v1. v1 allows exactly the keys `schema` and `entries` (`parse_ledger`), so the provenance of the registration (approved commit, tree id, count) would need a separate file, such as an extended-manifest-style file under phase-2 pinned in tests. That works too and is the fallback. v2 keeps the provenance and the entries in one reviewed file. It makes the registered subset distinguishable from later appends without history, and it binds phase and root into the content. The Phase 2 ledger stays v1: migrating it would change its blob for no gain, and the history walk must parse its v1 versions anyway.

Cost: a pure-Python git tree hash (about 30 lines). Its test compares it with `git rev-parse <commit>:docs/evidence/phase-1.1` on a synthetic repository and on the real `M1` (INFERENCE that it is small; NOT_EXECUTED).

### 5.3 Initial registration procedure (step 6)

Inputs: `P11_APPROVED`, `M1` and `T11` from the Architect's acceptance record (`conflict-resolution-plan.md` steps 1 to 3).

1. Check identity of the trees: `git rev-parse "$P11_APPROVED:docs/evidence/phase-1.1"`, `git rev-parse "$M1:docs/evidence/phase-1.1"` and the recorded `T11` are equal. Stop on any difference. That means the tree changed between acceptance and merge, or after the merge on `main` during the unguarded window.
2. List: `git ls-tree -r -z "$M1" -- docs/evidence/phase-1.1`. Stop if any record is not `100644 blob`, or any path fails `validate_phase11_path`. Do not drop or rename a file to make it pass; that is a human decision.
3. Generate the ledger with a generator (proposed `scripts/evidence_ledger_register.py`), using the same canonical JSON as the Phase 2 ledger (`sort_keys`, `indent=1`, trailing newline) and `entries: {}`.
4. Verify inside the generator: the computed tree id from `registration.entries` equals `T11`, and `file_count` equals the `ls-tree` count (187 at `8c82fd2`, VERIFIED).
5. Independent recomputation by the Reviewer with plain git and no generator code:
   `git ls-tree -r "$M1" -- docs/evidence/phase-1.1 | awk '{print $4" "$3}' | sort > a.txt` and
   `python3 -c 'import json;d=json.load(open("docs/evidence/ledgers/phase-1.1.json"))["registration"]["entries"];[print(p,s) for p,s in sorted(d.items())]' > b.txt`, then `diff a.txt b.txt` is empty.
6. Freeze the output: commit the ledger; pin `PINNED_P11_REGISTRATION_TREE = T11` and `PINNED_P11_FILE_COUNT` in the guard tests; store a registration record (inputs, outputs, the generator's blob sha, the reviewer's diff result) as Phase 2 evidence under `docs/evidence/phase-2/<wp>/phase11-registration.json`, with a Phase 2 ledger entry added to `PINNED_FROZEN_LEDGER`. This is the same pattern as the extended manifest.
7. Sign-off: the Implementer generates; the Reviewer recomputes (step 5) and confirms; the Architect signs the registration record; the Owner approves the PR, because it changes protected paths (`docs/design/phase-2/wp2b-1/governance.md`).

## 6. Detection of modification, deletion and unlisted files

| Case | Code | Mode | Label |
| --- | --- | --- | --- |
| Ledger-listed Phase 1.1 file differs from its blob | `PHASE11_MODIFIED` | both | INFERENCE (design) |
| Ledger-listed file missing or not a regular file | `PHASE11_MISSING` | both | INFERENCE |
| File under the Phase 1.1 root not in the ledger (tracked or untracked, including git-ignored files such as the 25 `.log` files if present locally) | `UNLISTED_PHASE11_FILE` | both | INFERENCE |
| Files under the root but no ledger, or the ledger is not a regular file | `LEDGER_MISSING` with the ledger path in the detail | both | INFERENCE |
| Ledger invalid | `LEDGER_INVALID` | both | INFERENCE |
| `git status` line other than `??`, `A `, `AM`, ` A` for a Phase 1.1 path; for the ledger file `X` and `Y` in ` AM` | `PORCELAIN_PHASE11` | both | INFERENCE |
| Phase 1.1 file at the merge base missing from the ledger or with another blob | `P11_BASE_MISMATCH` | both (needs a merge base, see 7.2) | INFERENCE |

`PHASE11_*` codes are separate from `PHASE1_*`, so a report says which regime failed. `porcelain_violations` keeps `PORCELAIN_PHASE1` for Phase 0/1 and for any path under `docs/evidence` that belongs to no regime.

## 7. History verification and strict mode

### 7.1 History per ledger

Generalise `_history_checks` steps (1), (2) and (4) to a list `LEDGERS = [(LEDGER_PATH, v1, PHASE2_ROOT), (P11_LEDGER_PATH, v2, P11_ROOT)]`:

- `_ledger_blob_ids(root, commits, path)` takes the ledger path, with the same missing-object handling as today.
- HEAD, merge base and base tip comparisons per ledger, using the same codes (`LEDGER_ENTRY_REMOVED`, `LEDGER_ENTRY_CHANGED`, `LEDGER_BASE_ENTRY_MISSING`). The detail names the ledger path.
- Graph walk per ledger: every parent-to-child edge, `LEDGER_REMOVED_IN_HISTORY` per ledger, and `LEDGER_HISTORY_INVALID` for every unparsable version. For v2 the compared map is `registration.entries ∪ entries`, and `registration` must be equal on both sides of every edge where both exist (`LEDGER_REGISTRATION_CHANGED`).
- Before the registration commit, the Phase 1.1 ledger is absent in history. Absence is fine (`None` in `_ledger_blob_ids`), exactly as Phase 2's ledger was before WP2b.

The Phase 0/1 steps (frozen diff, coverage) stay as they are.

### 7.2 Base coverage for Phase 1.1

With a merge base, every file under `docs/evidence/phase-1.1/` in the merge base tree must be in the working ledger with the same blob (`P11_BASE_MISMATCH`). This is the Phase 1.1 counterpart of `PHASE1_COVERAGE_MISMATCH`, but a subset check instead of equality, because the branch may append. After Phase 1.1 is on `main` this needs only the merge base, so a squash merge does not break it.

### 7.3 Strict mode preserved

| New condition that prevents a complete check | Strict | Non-strict |
| --- | --- | --- |
| No merge base or base ref, so 7.2 cannot run | the existing `STRICT_HISTORY_INCOMPLETE` or `STRICT_BASE_REF_MISSING` (the implementation must call `res.incomplete`, never skip silently) | warning, LIMITED |
| Shallow clone, so the per-ledger history cannot run | the existing `STRICT_SHALLOW_REPOSITORY` | warning, LIMITED |
| The registration tree object `T11` is not in the object store (partial clone), so the optional git cross-check `ls-tree T11` against `registration.entries` cannot run | new `STRICT_P11_TREE_UNAVAILABLE` | warning, LIMITED |
| `use_git=False` or git unavailable | the existing `STRICT_GIT_DISABLED` or `STRICT_GIT_UNAVAILABLE` | warning, LIMITED |

Defects stay violations in both modes: an invalid ledger, a registration whose computed tree differs from `registration.tree` (`LEDGER_REGISTRATION_INVALID`), a failing git command (`GIT_COMMAND_FAILED`). `Result.ci_acceptable` keeps its definition. No environment variable may switch strict mode off, and S37's text scan stays.

## 8. Merges and cross-phase moves

### 8.1 Merge-time ledger conflicts

Rule (union): for the ledger maps of the merge base `B`, our side `O` and their side `T`, the result `R` must contain every entry of `O` and of `T`. For a path present on both sides with different blobs there is no valid result. That is a violation that one branch must remove by putting its file under a new path in a new commit. For v2, `registration` must be identical on both sides. It is set once, so a difference means one side is not built on the registration commit.

The guard already enforces the rule on the merge commit for Phase 2. The edges from both parents to the merge child must not lose or change entries, and the working ledger must keep the base tip entries (VERIFIED, code read and test P03). Generalising history per ledger (7.1) enforces it for Phase 1.1.

Tool (proposal): `scripts/evidence_ledger_merge.py <ledger path>` runs during a conflicted merge. It reads stages `:1:`, `:2:` and `:3:` with `git show`, writes the union in canonical form and exits 1, printing both shas, when a path has two values or the registrations differ. It never picks a side. It is a manual helper. Registering it as a git merge driver would need a local git config change, so that stays optional and out of scope.

### 8.2 Cross-phase moves

A move is a deletion at the source and an addition at the destination. Each regime fails on the deletion, so the source side decides:

| Move | Source violation | Destination | Label |
| --- | --- | --- | --- |
| Phase 1.1 to Phase 2 | `PHASE11_MISSING`, plus `LEDGER_ENTRY_REMOVED` if the entry is also removed | looks like a legal Phase 2 append if the ledger lists it | INFERENCE |
| Phase 1.1 to Phase 1 | `PHASE11_MISSING` | `UNEXPECTED_FILE`, `FROZEN_CHANGED_VS_BASE` | INFERENCE |
| Phase 1 to Phase 1.1 | `PHASE1_MISSING`, `FROZEN_CHANGED_VS_BASE` | looks like a legal Phase 1.1 append | INFERENCE |
| Phase 2 to Phase 1.1 | `PHASE2_MISSING`, `LEDGER_ENTRY_REMOVED` | looks like a legal Phase 1.1 append | INFERENCE |
| Rename inside Phase 1.1 | `PHASE11_MISSING` (append-only forbids renames) | `UNLISTED_PHASE11_FILE` or a new entry | INFERENCE |

Additional diagnostic `CROSS_PHASE_MOVE`, always reported together with the source violation:

- Committed: `git diff --name-status -z -M50% <merge base> -- docs/evidence`. An `R` record whose two paths lie under different phase roots.
- Uncommitted: `R` records of `git status --porcelain -z` (already parsed by `parse_porcelain_z`).
- Blob identity: a blob listed at the merge base under root A (manifest or ledger) that is gone from A and appears under root B.

Copies (no deletion) stay legal, because duplicate blobs are normal. At `8c82fd2`, 33 blobs occur more than once under `docs/evidence`, all within a single phase, and no blob is shared between two phase roots (VERIFIED). So the cross-root identity check has no false positives today, but it must stay diagnostic-only, so that a later legitimate copy is never refused for being identical.

## 9. Code and test changes that will be needed (not made now)

| # | Change | Positive tests | Negative tests |
| --- | --- | --- | --- |
| C1 | Phase table: `P11_ROOT`, `P11_LEDGER_PATH = "docs/evidence/ledgers/phase-1.1.json"`, `P11_SLUG_RE`, `P11_EXT`; the walk classifies each path as Phase 0/1, Phase 1.1, Phase 1.1 ledger, Phase 2, or unexpected | real tree has no violation; `docs/evidence/ledgers/phase-1.1.json` accepted | `docs/evidence/ledgers/other.json`, `docs/evidence/phase-1.1x/a.json`, `docs/evidence/Phase-1.1/a.json`, `docs/evidence/phase-1.2/a.json`, a file directly under `docs/evidence/` are `UNEXPECTED_FILE` |
| C2 | `validate_phase11_path` (section 4) | `content-quality-hardening/x.json`, `.png`, `.mjs` accepted | file directly under the root, `Content-QH/x.json`, `.hidden/x.json`, `a/../b.json`, NFD name, backslash, 201-character path, `.exe`, `.log`, `.py` rejected with the stated codes |
| C3 | `parse_ledger_v2` and schema per ledger path; pure-Python tree id | v2 ledger parses; tree id equals `git rev-parse` on a synthetic repo | v1 at the Phase 1.1 path; v2 at the Phase 2 path; extra key; duplicate key; bad sha; `file_count` mismatch; overlap of `registration.entries` and `entries`; computed tree differs from `registration.tree` |
| C4 | Phase 1.1 file checks (section 6) and content checks | appended file with entry passes; registered PNG passes | one-byte edit (`PHASE11_MODIFIED`), delete (`PHASE11_MISSING`), unlisted file, untracked ignored `.log` under the root, symlink, executable bit, NUL in `.md`, secret pattern in `.json`, `.png` without signature, file over 1 MiB, ledger missing with files present |
| C5 | Phase-aware `porcelain_violations` | `??`, `A `, `AM` for a new Phase 1.1 file; ` M` on the Phase 1.1 ledger | `M`, `D`, `R`, `T`, `C` on a ledger-listed Phase 1.1 file are `PORCELAIN_PHASE11`; Phase 0/1 behaviour unchanged (existing tests) |
| C6 | `_history_checks` per ledger (7.1) | two appends on two commits; registration commit after commits without a ledger | entry removed in a later commit; entry changed; ledger deleted and recreated; invalid ledger in history; registration changed; second-parent-only removal in a merge (the S27 pattern) |
| C7 | Base coverage 7.2 | merge base equals the registration tree | a Phase 1.1 file at the merge base missing from the ledger; one with another blob |
| C8 | Strict conditions 7.3 | full-history repository is `ci_acceptable` | shallow clone, missing base ref, no merge base, missing `T11` object: strict gives the `STRICT_*` code, non-strict gives LIMITED with `ci_acceptable` False |
| C9 | `CROSS_PHASE_MOVE` diagnostic (8.2) | a copy across roots without deletion has no move code | committed and uncommitted moves for each row of the 8.2 table, each with its source violation |
| C10 | `scripts/evidence_ledger_merge.py` (8.1) | disjoint appends, identical appends | conflicting values exit 1; differing registrations exit 1; the output never drops an entry |
| C11 | `scripts/evidence_ledger_register.py` (5.3) | the synthetic repo registration equals `ls-tree`; the real `M1` gives `T11` | non-`100644` mode, symlink in the tree, invalid path, tree mismatch: the generator stops with exit 1 and writes nothing |
| C12 | Tests: `test_adp_technical_evidence_audit.py` skip lines (`conflict-resolution-plan.md` section 3); new pins `PINNED_P11_REGISTRATION_TREE`, `PINNED_P11_FILE_COUNT`; meta test that the Phase 1.1 ledger registration equals the pin; `test_meta_real_tree_has_no_violations` and P07 unchanged in text | existing meta and structure tests still pass | the existing S18 parametrisation stays the 12 legacy prefixes, so a Phase 1.1 entry in `PHASE1_PREFIXES` fails `test_meta_phase1_prefixes_and_manifest_are_pinned` (today's behaviour, keep it) |
| C13 | Docs: guard docstring, `wp2b-1/design.md` follow-up, `docs/ops/ruleset-recheck.md` (already flagged in WP2b.1) | text tests where they exist | none |
| C14 | Scanner rule `tests/adp/wp6_script_scan.py` `FROZEN`: change to a pattern that does not match `phase-1.1`, for example `phase-[01](?![.0-9])` (owned by `script-classification.md`) | `phase-1.1` write classified as Phase 1.1 append | `phase-1/` and `phase-0` still frozen |

Mutation probe after implementation (as in WP2b.1): weaken each new check one at a time and confirm a test fails (NOT_EXECUTED).

## 10. Phase 1.1 prerequisites (owned by Phase 1.1, before step 1)

| # | Item | Why | Label |
| --- | --- | --- | --- |
| P1 | `test_report_mode_runs_phase11_findings_over_all_candidates_without_blocking` writes to `tmp_path`, or compares with the committed file instead of overwriting it | After registration, any change in its output is `PHASE11_MODIFIED` on every local run. Code review v3 already lists it as finding 4 | VERIFIED (code read) |
| P2 | `artifact-hashes.json` lists 25 git-ignored `.log` files. Remove them from the list, or commit the logs in an allowed form (for example `.txt`) | `check` fails on every clean checkout today, so it detects nothing. Local logs under the root would be `UNLISTED_PHASE11_FILE` | VERIFIED |
| P3 | Scripts that overwrite files under `content-quality-hardening/` (`phase1_1_artifact_hashes.py write`, `phase1_1_findings.py`, `phase1_1_remediation_matrix.py write`, `phase1_1_wp9_candidates.py`) must not run against registered files after registration. They can write to a new slug directory instead | Append-only. The guard will refuse the overwrite, so this is about avoiding surprise, not about safety | VERIFIED (scanner and code) |
| P4 | Evidence produced after registration (for example from the candidate approval) goes into a new slug directory such as `content-quality-hardening-r2/`, with ledger entries | G2 | INFERENCE |

## 11. Gap until integration, and interim options

VERIFIED: the guard exists only on the Phase 2 branch. On `main` and on the Phase 1.1 branch, no check detects modification or deletion of a Phase 1.1 evidence file. A tamper-and-delete commit passed the full Phase 1.1 suite (`phase1-1-current-state.md` section 5). INFERENCE: if Phase 1.1 merges first, this stays true on `main` from step 3 to step 11.

| Option | Effect | Cost | Label |
| --- | --- | --- | --- |
| I1. Record `T11` (tree id of `docs/evidence/phase-1.1`) in the Architect's acceptance record and in the PR #19 merge description. Anyone can check `git rev-parse origin/main:docs/evidence/phase-1.1` at any time, and step 6 refuses to register if it differs | detection with one 40-hex value, merge-method independent. At `8c82fd2` it is `fbc87ef3325470edf9315510c27964e4e98e2514` | none (process) | VERIFIED (value), INFERENCE (effect) |
| I2. Process freeze: no PR that touches `docs/evidence/phase-1.1/` merges into `main` between steps 3 and 11, except the integration | prevention by review | Owner discipline | INFERENCE |
| I3. CODEOWNERS for `/docs/evidence/` with code-owner review (already proposed in `wp2b-1/governance.md`, not applied) | review is forced | repository setting change by the Owner | INFERENCE |
| I4. A small Phase 1.1-side test that pins `T11` with `git rev-parse HEAD:docs/evidence/phase-1.1` (warning when git is missing) | automatic detection on `main` | a Phase 1.1 code change and a re-review; must be removed or replaced at step 6 | INFERENCE |
| I5. Run steps 4 to 11 right after step 3 | shortens the window | scheduling | INFERENCE |

Recommendation: I1 plus I2, and I3 if the Owner agrees. I4 only if the window is expected to be long.

## 12. Rejected alternatives

**Adding `docs/evidence/phase-1.1/` to an exclusion list or to `PHASE1_PREFIXES`.** Rejected because:

1. It allows modification and deletion. A prefix or exclusion accepts any file under it in any state, which is the WP2b residual risk that WP2b.1 closed (S19: a file added under a legacy prefix could later be edited without a violation).
2. It also accepts symlinks, executables, files of any size, binary files with secret patterns, and untracked files. The guard checks none of these for excluded paths.
3. It would not even pass: the guard documents that `phase1_prefixes` "grants nothing any more", and trial A shows the union still fails (`conflict-resolution-plan.md` rows 1 to 5).
4. It hides the change in a constant. A reviewer sees one added string, not that 187 evidence files lost protection.
5. It carries today's VERIFIED gap (tamper and delete pass) into the integrated `main`.

**Full freeze with a third manifest for Phase 1.1.** Technically simple and acceptable if the Owner states that Phase 1.1 evidence will never grow. Not recommended: Phase 1.1 is not declared complete and has 15 open human decisions, including the approval of 34 candidates, which are likely to produce new evidence. Each addition would need a new manifest, which repeats the "regenerate a combined manifest" pattern that WP1.1 section 6 rejected.

**Phase 1.1 option A (move its evidence under `docs/evidence/phase-2/`).** Rewrites paths that Phase 1.1 tests, scripts and documents use (VERIFIED: `test_wp9_candidates.py` asserts `candidate_record.startswith("docs/evidence/phase-1.1/")`), and labels Phase 1.1 work as Phase 2.

**Phase 1.1 option C (move its evidence out of `docs/evidence`).** Removes it from evidence protection altogether.

## 13. Open decisions

| # | Decision | Owner |
| --- | --- | --- |
| D-E1 | Allow new `.mjs` files under Phase 1.1 after registration, or only the registered ones | Architect |
| D-E2 | Ledger path: `docs/evidence/ledgers/phase-1.1.json` (recommended) or `docs/evidence/phase-1.1/ledger.json` | Owner |
| D-E3 | Ledger format: v2 (recommended) or v1 plus a separate registration file | Architect |
| D-E4 | Append-only (recommended) or full freeze for Phase 1.1 | Owner |
| D-E5 | Interim option set (section 11) | Owner |
| D-E6 | Whether git-ignored files under evidence roots stay fail-closed in local runs (recommended) | Architect |
