# WP7.2-0 Baseline Verification

Status: measured. Synthetic only. H-1 UNAPPROVED. WP8 NOT_APPROVED.

Base: branch `feat/phase2-kiro-information-pipeline`, HEAD `2b78fb6ee82f0d950525d707b1ea9aa7d1966d7e`, clean tree. Phase 1.1 reference: `cdfc918f0719ef72d7c42dd640553851d1e73ab5` (read only through `git show` and `git ls-tree`). Merge base of the two: `e2aea21c420b76867e6718f86115508d95a11359`.

Environment: Python 3.11, Node 24, npm 11.4.2. No real source, model or transport was used.

## Results

| Step | Command | Result |
|---|---|---|
| Site install | `cd site && npm ci` | OK, 314 top-level packages |
| Python suite (before `npm ci`) | `python3 -m pytest -q -p no:cacheprovider` | 3227 passed, 2 skipped, 789 subtests passed |
| Python suite (after `npm ci`) | same command, `-rs` | 3228 passed, 1 skipped, 789 subtests passed (89.8 s) |
| Site build | `npm run build` | OK, 19 pages |
| Astro check | `npx astro check` | 0 errors, 0 warnings, 0 hints (90 files) |
| Site tests | `npm test` | 29 files, 499 tests passed |

The strict evidence guard test (`tests/adp/test_adp_evidence_guard_strict.py`) is part of the Python suite and passed.

## Skip reasons

| Skip | Location | Reason | Status |
|---|---|---|---|
| Preview artifact build | `tests/adp/test_preview_artifact.py:155` | `site/node_modules` was missing | Resolved by `npm ci`. It ran and passed in the second run |
| WP6 evidence bundles | `tests/adp/test_adp_backfill_wp6_evidence.py:76` | "input bundles are not committed; the work tree is not present" | Remains. Not a defect of this branch. The always-run alternatives are in the same suite |

## Environment notes

- `astro` build and check failed with a telemetry `mkdirSync` error when the home config directory was not writable. Setting `ASTRO_TELEMETRY_DISABLED=1` and `XDG_CONFIG_HOME=<tmp dir>` fixes it. No repository file was changed for this.
- `npm ci` reports audit warnings. They were not acted on (no dependency change is in scope).
- `site/node_modules` is ignored by git. `git status` after the run shows only the untracked `.agents/` task directory.

## Not run

macOS, Windows, other Python versions, GitHub CI, and browser acceptance (H8, NOT_RUN, no browser binary is assumed).
