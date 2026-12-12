# WP2b implementation plan: evidence protection

Baseline before changes: 1794 passed, 2 skipped, 789 subtests passed (`python3 -m pytest -q -p no:cacheprovider`).

## Files to change

| File | Reason |
|---|---|
| `src/adp/evidence_guard.py` (new) | Pure library: `check_evidence(root, manifest, phase1_prefixes, ...)` returning stable violation codes and warnings. Stdlib only, no network. |
| `tests/adp/test_adp_evidence_guard.py` (new) | Tests N1 to N24 from `docs/design/phase-2/wp1-1/evidence-design-phase2.md` section 4, bypass tests, positive tests, meta-protection tests. They build temporary git repos. |
| `tests/adp/test_adp_technical_evidence_audit.py` (edit, additive) | Extract the existing twelve phase-1 prefixes into `PHASE1_PREFIXES` (same strings), skip phase-2 files in the "unexpected new file" loop and delegate them to the guard, ignore phase-2 lines in the final `git status` loop, forward guard warnings. No existing assertion is removed or weakened. |
| `docs/evidence/phase-2/ledger.json` | Not created here. It is created in FEAT-004. |

Nothing under `docs/evidence/phase-0`, `docs/evidence/phase-1`, `data/`, `sources.json`, `schemas/`, `site/` or `.github/` changes.

## Deviation from the design

The design text allows work package directories matching `wp[0-9]+(-[0-9]+)?`. This work package is named `wp2b`, so the guard uses
`^wp[0-9]+[a-z]?(-[0-9]+)?$`. Names such as `wp2c-x` stay invalid.

## Review v1 follow-up (guard hardening)

* Phase-0 and phase-1 files outside `past-evidence-manifest.json` (1346 files) are covered by the append-only
  `docs/evidence/phase-2/wp2b/phase1-extended-manifest.json` (blob shas from `git ls-tree` at c86e76ae). The guard checks each listed file
  against the working tree (exists, regular, same blob). It works without history. The original manifest and the twelve prefixes are unchanged.
* The extended manifest blob sha and the frozen ledger entries (path to sha) are pinned in `tests/adp/test_adp_evidence_guard.py`.
  `check_evidence(..., frozen_entries=...)` compares them with the ledger, so rewriting a file together with its ledger sha is caught in a shallow clone.
* A shallow repository adds an explicit warning that the ledger history rules are not enforced. A missing base ref or a merge-base equal to HEAD
  in the meta test is a `warnings.warn`, never a silent return.
* With git usable, a failing `ls-files`, `status` or `rev-list` is the violation `GIT_COMMAND_FAILED`.
* The structural meta test matches each protecting assertion by its exact test expression and position, so `assert True or ...` fails it.
* The 200 character quote limit (P2-9) stays a review gate. The acceptance row now says so.

## Recommended residual-risk mitigations (not implemented, outside the WP2b authorization)

* Set `fetch-depth: 0` on the python job in `.github/workflows/build.yml`, so the ledger history rules and the base ref comparison run in CI.
  Until then the pinned frozen entries and the extended manifest are the only protection against a rewrite in a shallow checkout, and the
  shallow warning is shown.
* Add a CODEOWNERS entry for `src/adp/evidence_guard.py`, `tests/adp/test_adp_evidence_guard.py`, `tests/adp/test_adp_technical_evidence_audit.py`,
  `docs/evidence/` and `.github/`, with branch protection requiring owner review. The pinned constants live next to the code they protect,
  so review of that diff is the final control.

## Known limits

* The 200 character quote limit is a review gate and is not enforced by the guard. The guard only scans for UTF-8 validity, NUL bytes and secret patterns.
* The ledger history check needs git history. In a shallow clone it degrades to an explicit warning, and all filesystem checks, the extended manifest and the pinned frozen entries still run.
* Someone who edits the guard, its tests and the pinned constants together is only stopped by human review of that diff (residual risk).
