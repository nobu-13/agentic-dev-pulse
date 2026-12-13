# Security Review request: Phase 1.1 script safety (WP1)

To: independent Security Reviewer (not the author of this change). Status: REVIEW_REQUIRED. The author does not approve this change.

## What to review

1. `scripts/phase1_1_review_build.py`: `validate_out`, `open_dir`, `still_same`, `make_owned_temp`, `delete_owned_temp`, `main`. Question: can any `--out` value or race cause a write or delete outside a directory the script itself created or an empty directory the user named?
2. `scripts/phase1_1_audit_parse.py` and `scripts/phase1_1_ja013_verify.py`: exclusive create (`open(..., "x")`) of `--out`.
3. `tests/test_phase1_1_review_build_safety.py`: do the tests actually prove "dangerous path, zero change"? Missing cases?
4. `script-safety-audit.md` in this folder: are the 23 rows complete and accurate? Any script missed (`git diff 8c82fd2..HEAD --name-only -- scripts`)?

## Specific questions

- Is the residual TOCTOU window (path based `mkdir` and the `npm` child after the inode re-check) acceptable, or should the build run with a directory fd (`dir_fd`, `openat` style) throughout?
- Is rejecting every path inside the repository too strict or correct? (Intended: review output never belongs in the repository.)
- Fixed-path regenerators (audit rows 3, 5, 7, 17, 19, 20) replace their own derived Evidence files. Accept, or require new-file-only output?
- Case-insensitive file systems and Windows are not handled. Acceptable for a Linux CI and sandbox tool?

## How to reproduce

```
python3 -m pytest -q tests/test_phase1_1_review_build_safety.py
python3 scripts/phase1_1_review_build.py --out site ; echo $?      # refused, exit 2
python3 scripts/phase1_1_review_build.py --out . ; echo $?         # refused, exit 2
python3 scripts/phase1_1_review_build.py --data-only               # temp dir created and removed
git diff 8c82fd2..HEAD --name-status -- scripts
```

Destructive experiments: use a synthetic tree under a temporary directory only, never the real repository.

## Constraints kept by the author

No Phase 0/1 evidence and no registered Evidence was changed. The 34 approved records are untouched. No push, no human approval was given on anyone's behalf. Verdict space for the reviewer: APPROVE, APPROVE_WITH_CONDITIONS, REJECT; record it in a new file, do not edit this one.
