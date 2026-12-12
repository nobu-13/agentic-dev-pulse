# Phase 2 evidence storage design (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. No test, source or evidence file is changed by WP1.1. No path under `docs/evidence/phase-2/` exists or is created.

## 1. Existing test (read only)

`tests/adp/test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` (VERIFIED by reading the test):

1. Loads `past-evidence-manifest.json` (path to git blob SHA, baseline commit 6ea2974, more than 150 files). Every listed file must exist and its blob SHA must match.
2. Walks `docs/evidence`. A file not in the manifest must start with one of twelve hard-coded `docs/evidence/phase-1/...` prefixes, else it fails with "unexpected new file under docs/evidence".
3. If git history for the manifest commit and for baseline 1b63374 exists, compares the manifest with `git ls-tree` and checks the blobs in the working tree. If history is missing, it warns and the manifest check still runs.
4. Runs `git status --porcelain -- docs/evidence` and requires every changed line to mention technical-evidence-audit or the two dual-agent directories.

Consequence: any file under `docs/evidence/phase-2/` fails check 2, and an uncommitted one also fails check 4. This is why WP1 put its fetch log under `docs/design/`. Phase 1 evidence immutability must stay.

## 2. Requirements

- R1: Phase 1 files stay byte-identical. No edit, delete, rename or mode change. Existing manifest check unchanged.
- R2: Only additions are allowed under `docs/evidence/phase-2/`.
- R3: A phase-2 file, once committed on the base branch, is also immutable. Corrections are new files.
- R4: No new file elsewhere under `docs/evidence`.
- R5: No symlinks, no path escape, no hidden or special paths.
- R6: The check must not depend on full git history (CI uses shallow clones).

## 3. Proposed approach (for a later WP, not now)

Which WP: a small, separately reviewed change in WP2 (first WP that needs evidence) or a dedicated housekeeping step before it. The orchestrator and human decide (see work-packages-v2.md). It is a test change, so it needs human approval because it touches `tests/`.

### 3.1 Keep the phase-1 check as is

Do not edit the manifest, the baseline commits, the twelve phase-1 prefixes or checks 1 and 3. Only the "unexpected new file" rule (check 2) and the porcelain rule (check 4) learn about phase 2.

### 3.2 Phase-2 allowance

Constant `PHASE2_ROOT = docs/evidence/phase-2/`. A new file (not in the phase-1 manifest) is accepted if either it starts with a phase-1 prefix (as now) or all hold:
1. its path starts with `docs/evidence/phase-2/` and, after normalization, contains no `..`, no empty or `.` component, no component starting with `.git`, no backslash, no absolute form, no NUL, no non-NFC characters, and no pair of paths differing only by case;
2. it is a regular file (not a symlink, not a directory entry that is a symlink, not a device or fifo);
3. its path is under a per-WP directory such as `docs/evidence/phase-2/<wp-id>/`, where `<wp-id>` matches `^wp[0-9]+(-[0-9]+)?$` (this keeps the shape predictable);
4. it is listed in the append-only ledger (3.3).

### 3.3 Append-only ledger

`docs/evidence/phase-2/ledger.json` maps each phase-2 file path to its git blob SHA. Rules enforced by the test:
- every file under phase-2 (except the ledger) is in the ledger and matches its blob SHA;
- every ledger entry has a file;
- the ledger is checked against the same ledger at the base ref (`origin/main`, or the merge base) when that ref exists: every entry there must still be present with the same SHA; new entries may be added; none removed or changed. If the base ref is not available, the test warns, as the phase-1 test does, and the other checks still run;
- the ledger file itself is allowed to change only by added entries (this is the one file that is not frozen). That is the "only additions" rule applied to its content.

This gives R3 without shallow-clone failures: the freeze of committed phase-2 files rests on the ledger plus a git cross-check when possible.

### 3.4 Porcelain rule

For uncommitted state, a changed line under `docs/evidence/phase-2/` is accepted only with status `??` or `A` (added), or `M` on the ledger file. `M`, `D`, `R`, `T` or `C` on any other path under `docs/evidence` fails. Phase-1 rules for the three existing directories stay as they are.

### 3.5 Content rules (not a test, a gate)

Phase-2 evidence follows the WP1 prohibitions: no raw body of an unconfirmed-terms source, quotes at most 200 characters, no secrets. A scan test over the phase-2 directory is added with the ledger (raw-text scan already exists as a gate check type). Rights for storing any real kiro.dev derived content come from `terms-and-rights.md` first.

## 4. Negative tests (to write in the later WP)

Each uses a temporary copy of the repo tree (or a parametrized ROOT) so the real tree is not touched.

| # | Case | Expected |
|---|---|---|
| N1 | Modify one byte in a phase-1 file listed in the manifest | fail (blob mismatch) |
| N2 | Delete a phase-1 file | fail (missing) |
| N3 | Rename a phase-1 file | fail (old path missing, new path unexpected) |
| N4 | Add a file under a phase-1 directory not in the allowed prefixes | fail |
| N5 | Add a file under `docs/evidence/phase-0/` | fail |
| N6 | Add a file directly under `docs/evidence/` (not in phase-1 or phase-2) | fail |
| N7 | Add a file under `docs/evidence/phase-2x/` or `docs/evidence/Phase-2/` | fail |
| N8 | Add a valid phase-2 file listed in the ledger | pass |
| N9 | Add a phase-2 file not listed in the ledger | fail |
| N10 | Modify a committed phase-2 file (ledger SHA mismatch) | fail |
| N11 | Modify a committed phase-2 file and also update its ledger entry | fail (ledger entry changed against base ref) |
| N12 | Delete a committed phase-2 file | fail |
| N13 | Rename a committed phase-2 file | fail |
| N14 | Remove a ledger entry | fail (against base ref) |
| N15 | Symlink under phase-2 pointing inside the repo | fail |
| N16 | Symlink under phase-2 pointing outside the repo | fail |
| N17 | Symlinked directory under phase-2 | fail |
| N18 | Path with `..` component or an absolute path in the ledger | fail |
| N19 | Two ledger paths differing only by case or Unicode normalization | fail |
| N20 | Hidden or `.git`-prefixed component | fail |
| N21 | Phase-2 file in a directory name not matching the wp pattern | fail |
| N22 | Porcelain state `M` on a phase-1 file | fail |
| N23 | Base ref missing (shallow clone) | warning, other checks still run |
| N24 | File mode changed (executable bit) on a phase-1 file | fail |

Phase-1 positive controls: the unmodified tree still passes; the existing three phase-1 prefixes still accept new files as before.

## 5. Why this is acceptable

It adds one allowed directory and one ledger. It does not make any phase-1 path writable. The only mutable file is the ledger, and only by appending. Adding a path is explicit and reviewable in a PR diff. A test change is a protected change: the test file must be in the PR review scope and approved by a human.

## 6. Alternatives rejected

- Add `docs/evidence/phase-2/` to the allowed prefix tuple only: allows modifications of phase-2 files and the symlink and traversal cases.
- Regenerate a combined manifest each WP: edits the phase-1 manifest, forbidden.
- Keep using `docs/design/phase-2/...` for evidence: works now but blurs design and evidence and is not what later WPs want.

## 7. Open points

Base ref name in CI (`origin/main`) is VERIFIED only as the branch name in this repo, not as available in every runner: UNKNOWN. Ledger format versioning: decide in the WP. Whether `evidence/runs/` (run state, outside docs) is a better home for run output: decided in WP6.
