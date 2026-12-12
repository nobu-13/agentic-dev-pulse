# Final regression (closure WP5)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. All runs VERIFIED on commit `2d39b94` (2026-12-12 01:22Z to 01:35Z, local sandbox). The final evidence commit adds only documents and `artifact-sha256.txt`; pytest is re-run after it and reported in the handoff (this file is hashed).

| Check | Result | Previous baseline |
|---|---|---|
| `python3 -m pytest -q` | 1794 passed, 2 skipped, 789 subtests | 1753 passed, 1 skipped |
| skips | `test_adp_backfill_wp6_evidence` (pre-existing); `test_closure_evidence_artifact_hashes` (runs after the final commit) | |
| new tests | `tests/adp/test_adp_approval_check.py`: 41 (all pass) | |
| `npx vitest --run` | 26 files, 381 passed | 381 passed |
| `npx astro check` | 0 errors, 0 warnings, 0 hints | 0 errors |
| Production build (`scripts/approved_content_build_verify.py` build and check functions; `production-build-results.json` in this directory) | with fake ID and without ID: exit 0, 83 pages each, every check ok (sitemap absent, known) | 83 pages |
| Browser acceptance (headless Chromium 151, `approved-acceptance.playwright.mjs`, closure build) | 605 of 605 (`browser-acceptance-results.json`); only external request attempted: gtag.js with the fake ID after Accept, aborted | 605 of 605 |
| `publish-check` | PASSED | PASSED |
| `approval-check` (offline, committed comment evidence) | PASSED | n/a (new) |
| `approval-check --live` (GitHub API) | PASSED | n/a |
| `approval-check --live` in a depth-1 clone from github.com | PASSED; `cbbaa0a` absent before, fetched by SHA (VERIFIED at `867bbcd`; the reviewer repeated it, REPORTED) | n/a |
| `approved_content_bind/register/gate_verify.py --check` | up to date, BOUND, byte-equal, ok | same |
| `integrated_review_package.py --check` | stale files: none | none |
| `git diff --check cbbaa0a HEAD` | clean | clean |
| Past evidence | `git diff --name-status cbbaa0a HEAD -- docs/evidence`: only additions; files of the earlier round of this task not modified in the closure round | |
| CI `build.yml` | success on `874dff7`, `867bbcd`, `2d39b94` (pushed heads); final head: handoff | success on `696de67` |

Known and kept: Featured card 303.5 px against a 300 px budget (EN, 1440 px; existing viewport script); not fixed by instruction.
