# Regression results (WP10)

Run date 2026-12-12, branch `feat/phase1.1-content-quality-hardening`, start HEAD of this feature `e729ebc`. Environment: Python 3.11, Node 24.23.0 (CI uses Node 22, not run here), `HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`. Raw output files are in `regression/`. Each line below is a command that was run; the result is copied from its output.

## Build types (kept separate)

| Build | Data | Command | Result |
|---|---|---|---|
| Production-equivalent | official approved `data/site-data` (34 items), `ADP_REQUIRE_PUBLISHED=1`, no analytics ID | `cd site && npm run build` | 83 pages built (`regression/build-official.log`) |
| Production-equivalent with analytics on, dummy ID | same data, `PUBLIC_GA_MEASUREMENT_ID=G-TEST123456`, output to a scratch dir | `ADP_OUT_DIR=<scratch> npm run build` | 83 pages; used only to exercise the consent banner. Not a deployable build |
| Isolated candidate review build | 34 WP9 candidates (REVIEW_REQUIRED, unregistered) exported to a scratch dir, no `ADP_REQUIRE_PUBLISHED` | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | "review build ok", 83 pages. Never published, never copied into the repository |

`site/dist` and `data/` were not written by the review build.

## Suites

| Check | Command | Result | Log |
|---|---|---|---|
| Python tests | `python3 -m pytest -q` | 1873 passed, 1 skipped, 789 subtests passed (65.75 s) | `pytest-full.log` |
| Vitest | `cd site && npm test` | 29 files, 424 tests passed | `vitest.log` |
| Astro check | `cd site && npx astro check` | 87 files, 0 errors, 0 warnings, 0 hints | `astro-check.log` |
| Site build (official) | `ADP_REQUIRE_PUBLISHED=1 npm run build` | 83 pages | `build-official.log` |
| Publication Gate (publish-check) | `adp.cli publish-check --dir data` | PASSED, exit 0 | `publish-check.log` |
| Approval check | `adp.cli approval-check` (committed comment evidence; `--live` NOT_EXECUTED, needs GitHub API and the deploy workflow) | PASSED, exit 0 | `approval-check.log` |
| Evidence integrity | `adp.cli verify-refs --package aidlc --site-data data/site-data` (reads GitHub Contents API) | 660 MATCH, 7 NON_GIT, exit 0 | `verify-refs.log`, `verify-refs-report.json` |
| Generator contract | `pytest tests/adp/test_adp_generator_contracts.py` | 14 passed | `pytest-generator-contract.log` |
| Source registry | registry, reingest, final proposal, phase 1.1 source coverage tests | 64 passed | `pytest-source-registry.log` |
| Recovery and run state | recovery batch, recovery review package, run state tests | 69 passed | `pytest-recovery.log` |
| Run state verify | `adp.cli run-state-verify --state-root evidence/runs --package aidlc` | PASSED (no `evidence/runs` directory exists yet) | `run-state-verify.log` |
| Delivery | `test_adp_delivery.py`, `test_adp_delivery_run.py` | 57 passed. Real `deliver --execute` NOT_EXECUTED | `pytest-delivery.log` |
| Scheduled task | scheduled task, prompt injection, plan tests | 84 passed | `pytest-scheduled.log` |
| Scheduled definition | `adp.cli scheduled-check --definition docs/ops/scheduled-tasks/aidlc.json ...` | PASSED | `scheduled-check-aidlc.log` |
| Gate and approval tests | gate, approval check, publish check tests | 136 passed | `pytest-gate-approval.log` |
| Phase 1.1 tests | quality, AWS impact, glossary, WP9 candidates, findings | 61 passed | `pytest-phase11.log` |
| Whitespace | `git diff --check` | clean, exit 0 | `git-diff-check.log` |
| Browser acceptance | see `browser-acceptance.md` | executed in real headless Chrome 151 | `ui/phase11-acceptance/` |

## Not executed

- CI on Node 22 and GitHub Actions `build` (the orchestrator pushes; no workflow ran for this branch here).
- `approval-check --live` and `deliver --execute` (need GitHub writes or API, out of bounds).
- A real Scheduled Task run, real Google tag behaviour, Safari and Firefox (only Chromium 151 is installed).
- Docker build: the repository has no Dockerfile.

## Baseline comparison

| | Baseline (WP0) | Now |
|---|---|---|
| pytest | 1794 passed, 2 skipped | 1873 passed, 1 skipped |
| Vitest | 381 | 424 |
| astro check | 0 errors | 0 errors |
| build | success | success |

The skipped test count dropped by one against the baseline. The cause was not investigated here; no test file was deleted since the baseline (`git diff e2aea21 HEAD --diff-filter=D -- tests` is empty).

## Phase 2 simulation

Not part of this branch's regression. See `phase2-trial-merge.log` and `docs/design/phase-1.1/content-quality-hardening/phase2-compatibility.md`: merging PR #18 into this branch (simulated in a scratch clone) fails 3 tests.

## Round 1 (independent review response)

Run after the round 1 changes, branch `feat/phase1.1-content-quality-hardening`. Environment as above (`HOME` and `XDG_CONFIG_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`).

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` (committed tree) | 1877 passed, 1 skipped, 789 subtests passed (`pytest-full.log`) |
| Vitest | `cd site && npx vitest run` | 30 files, 437 tests passed (13 new in `round1-review.test.ts`, which builds the candidate review site for real) |
| Astro check | `cd site && npx astro check` | 88 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_OUT_DIR=<scratch> npm run build` | 83 pages |
| Candidate review build | `python3 scripts/phase1_1_review_build.py` | review build ok (temp dir deleted, never published) |
| Official data unchanged | `git diff --stat -- data docs/approvals` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed, 120 Japanese basis drafts, 5 AWS class proposals (v2.1.5 withdrawn) |

Changed tests: `site/tests/agentic.test.ts` asserted the old approval sentence on a REVIEW_REQUIRED preview record. It now asserts the pending wording. `tests/adp/test_wp9_candidates.py` still requires unchanged claim text and evidence, with the single allowance of the literal replacements listed in `scripts/_wp9/round1.py`.
