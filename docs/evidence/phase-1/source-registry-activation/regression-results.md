# WP8: regression results

Labels: VERIFIED (run in this task), REPORTED (from an earlier feature record), NOT_EXECUTED.
Environment: Python 3 with pytest, Node with npm (registry.npmjs.org reachable). Commands were run on branch `feat/phase1-autonomous-mvp` after the brand and review package commits (HEAD `ba13261`).

## Python

| Check | Command | Result |
|---|---|---|
| Baseline at 52f4c81 | `python3 -m pytest -q` | VERIFIED (WP1): 1481 passed, 2 skipped, 789 subtests passed |
| Full suite now | `python3 -m pytest -q` | VERIFIED: 1531 passed, 1 skipped, 789 subtests passed |
| Registry, source final, fetch control, pagination, inventory | `pytest -q tests/adp/test_adp_*{registry,source_final,fetch_control,pagination,inventory}*.py` | VERIFIED: 159 passed |
| Dual, backfill, Metadata-only | `pytest -q tests/adp/test_adp_*{dual,backfill,metadata_only}*.py` | VERIFIED: 302 passed, 1 skipped |
| Gate, publish check, quality | `pytest -q tests/adp/test_adp_*{gate,publish_check,quality}*.py` | VERIFIED: 167 passed |
| Source registry re-ingest | `pytest -q tests/adp/test_adp_source_registry_reingest.py` | VERIFIED: 17 passed |
| `scripts/poc-04d/tests` | `pytest -q scripts/poc-04d/tests` | VERIFIED: 122 passed, 31 subtests passed |
| `tests` outside `tests/adp` | `pytest -q tests --ignore=tests/adp` | VERIFIED: 104 passed, 758 subtests passed |

Note (VERIFIED): `test_past_evidence_is_byte_identical_to_the_baseline_commit` fails while new evidence directories are untracked (it reads `git status`). It failed once with the review package uncommitted and passed after the commit. It is not a product defect.

The skipped test count fell from 2 to 1 relative to the baseline. The cause was not investigated (UNKNOWN); a test that was skipped at the baseline was changed or removed by the registry activation work in FEAT-002.

## Evidence references

VERIFIED in WP4/WP6 (`wp4/README.md`, `wp6/README.md`): live check through the registry-scoped GitHub Contents API for all 27 analyzed candidates, 27 requests, 1 s spacing, no 403/429. The CHANGELOG blob SHA was verified, the section hash equals the recorded one for 27 of 27, and every stored evidence reference is MATCH. This was not repeated in WP8 (NOT_EXECUTED here, no new network fetch).

## Past evidence immutability

- `git diff 52f4c81 --name-status -- docs/evidence docs/design`: VERIFIED, only `A` (added) entries; no `M`, `D` or `R`. 44 entries.
- `git diff 52f4c81 --name-status -- data`: VERIFIED, empty. `data/site-data` is not written.
- `git diff --check`: VERIFIED, clean.

## Site

| Check | Result |
|---|---|
| `npm ci` | VERIFIED: success |
| `npm test` | VERIFIED: 23 files, 312 tests passed |
| `npx astro check` | VERIFIED: 76 files, 0 errors, 0 warnings, 0 hints |
| `npm run build` | VERIFIED: 19 pages built |

`astro check` and `build` need `ASTRO_TELEMETRY_DISABLED=1` and a writable `XDG_CONFIG_HOME` in this sandbox (telemetry otherwise fails on `mkdirSync`). No site test expected the old subtitle strings, so no test changed. The built `dist` contains the new EN and JA subtitles (VERIFIED by grep).

## Not executed

Preview deployment, GitHub Pages deployment, any external LLM call, any real GitHub delivery, any push.
