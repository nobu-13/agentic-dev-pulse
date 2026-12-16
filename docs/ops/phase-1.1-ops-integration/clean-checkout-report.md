# OPS integration: Clean Checkout Reproducibility Report

Tested commit: `df25312c12825bc3f3a3e6b2e50f35fc520bc6dc` (last code commit of the OPS integration). The later FEAT-004 commits change only files under `docs/ops/phase-1.1-ops-integration/` and remove one blank line at the end of `tests/adp/test_phase1_1_findings.py`; the full pytest run was repeated on the final commit in a second fresh clone (see the last section).

Checkout: `git clone` of the local repository into `/projects/sandbox/adp-p11-clean` (outside the work tree), detached at the tested commit. The clone has no local `pr-18` or `pr-19` branch, only `origin/*` refs, like a CI checkout with `fetch-depth: 0`.

Environment: Linux 6.1 (x86_64), Python 3.11.15, pytest 9.2.0, git 2.50.1, Node 22.24.0 with npm 11.4.2. The sandbox default is Node 24.24.0; Node 22.24.0 was already installed under nvm and was put first on `PATH` for every site step. `npm ci` was repeated under Node 22 after a first run under Node 24. Astro telemetry was disabled (`ASTRO_TELEMETRY_DISABLED=1`, writable `XDG_CONFIG_HOME`) because the sandbox home configuration directory is read only; the first `npm run build` and `astro check` failed on that directory, not on the code.

## Results

| Check | Result | Detail |
|---|---|---|
| `npm ci` (Node 22) | PASS | exit 0. `npm audit` reports 11 advisories (1 low, 4 moderate, 3 high, 3 critical); triage stays in `docs/ops/npm-audit-triage.md`, not changed here |
| Python full tests (`ADP_FAIL_ON_SKIP=1 ADP_REQUIRE_PREVIEW_BUILD=1`) | PASS after one fix | first run: 2 failed, 2826 passed. Both failures read the local branch name `pr-19`, which a clone does not have. Fixed in `df25312` (the tests now read the PR #19 commit id). Rerun: 2828 passed, 1 skipped (allowlisted: WP6 local work tree), 789 subtests |
| Vitest | PASS | 40 files, 638 passed, 8 skipped. The 8 are `analytics.test.ts` "official build with a test ID", skipped by `describe.skipIf(ANALYTICS_SUSPENDED)` |
| Astro Check | PASS | 99 files, 0 errors, 0 warnings, 0 hints |
| Default build | PASS | 19 pages (preview data) |
| Official build (`ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data`) | PASS | 83 pages. `scripts/phase1_1_official_build_pages.py site/dist`: 83 HTML pages, 34 approved records, 68 page checks, 0 page failures, 0 candidate-only texts |
| Preview build test in the site job (`tests/adp/test_preview_artifact.py`, `ADP_REQUIRE_PREVIEW_BUILD=1`) | PASS | 16 passed |
| Candidate build in isolation | PASS | `scripts/phase1_1_review_build.py --out <dir outside the repo>`: 34 review items, 83 pages, `git status` of the clone clean afterwards |
| Quality Gate | PASS | gate, gate contract and quality contract v2 tests: 127 passed |
| Candidate Gate | PASS | final closure candidate gate, candidate r2, WP9 candidates: 138 passed |
| analyze-ingest (mock AI output, no model call) | PASS | agentic, scheduled task and delivery run tests: 107 passed |
| Publication Gate, `publish-check --dir data` | PASS | `publish-check PASSED` |
| `approval-check` | PASS | `approval-check PASSED (committed comment evidence)`. A check result only; no approval was given |
| `scheduled-check`, verification path only | PASS with the real origin | see below. No Scheduled Task was registered, enabled or started |
| Revision Provenance | PASS | revision contract and closure content revision tests: 84 passed |
| Evidence Integrity, validator of this tree | PASS | `--base-ref origin/main`: 0 violations, 2 expected notices (`ANCHOR_UNAPPROVED`, `VALIDATOR_CHANGED_VS_BASE`) |
| Evidence Integrity, validator of the base branch | NOT APPLICABLE | `origin/main` has no `scripts/evidence_integrity_check.py` yet; CI prints the bootstrap notice in that case |
| Ledger mutation test | PASS | throwaway clones: edited registered file gives `PHASE11_MODIFIED`; changed ledger entry gives `PHASE11_MODIFIED` and `LEDGER_ENTRY_CHANGED`; removed ledger entry gives `UNLISTED_PHASE11_FILE` and `LEDGER_ENTRY_REMOVED`; edited Phase 0 file gives `FROZEN_TREE_MISMATCH` and `FROZEN_CHANGED_VS_BASE`. Each exit 1 |
| Prompt Contract negative tests | PASS | applicability, scheduled definition generations, legacy verification, prompt injection: 86 passed |
| OPS Runtime negative tests | PASS | ops044, session cap, ops041, ops integration negatives, run state: 213 passed |
| Mutation runner (`scripts/ops_integration_mutations.py`) | as before | 24 killed, 2 survivors M09b and M13b (redundant second layers, see `mutation-report.md`). Exit 1 because of the survivors |
| The 130 historical CI failures | PASS | the 130 node ids of the failed CI run: 130 passed |
| `git diff --check` | PASS for the OPS integration commits | `644cf37b..HEAD` is clean. `origin/main...HEAD` still reports trailing whitespace and blank lines at EOF in 9 raw tool logs under `docs/evidence/phase-1.1/` (PR #19). They are registered in the Phase 1.1 ledger and must not change; editing them would be `PHASE11_MODIFIED`. The one non-evidence case (`tests/adp/test_phase1_1_findings.py`) was fixed |

### scheduled-check

The sandbox rewrites `https://github.com/` to a gateway host through `url.<gateway>.insteadOf` in the global git configuration. With that rewrite, `scheduled-check` reads the gateway URL as the origin and refuses it (`FAILED_REPO_MISMATCH`, exit 2), which is the intended fail-closed behavior. With the origin set to `https://github.com/nobu-13/agentic-dev-pulse.git` and the global and system git configuration ignored (`GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null`), both definitions pass: `scheduled-check --definition docs/ops/scheduled-tasks/aidlc.json` and `kiro.json` with `--repo nobu-13/agentic-dev-pulse`: `PASSED`. A foreign `--repo` is refused with three problems.

## Tree identity

| Path | origin/main | PR #19 `34fbe617` | tested HEAD |
|---|---|---|---|
| `data` (34 approved records) | `79f51a892b2b` | `79f51a892b2b` | `79f51a892b2b` |
| `data/site-data` (34 items, 34 update files) | `186e28d761f5` | `186e28d761f5` | `186e28d761f5` |
| `docs/approvals` (Approval Registry) | `2e9a2aba5d36` | `2e9a2aba5d36` | `2e9a2aba5d36` |
| `docs/evidence/phase-0` | `1aa4e13eaba9` | same | same |
| `docs/evidence/phase-1` | `5bae4f4640c5` | same | same |
| `docs/evidence` (Phase 1.1 additions are 413 new files, no change to main's files) | `f8ea7feef1c2` | `28dfb2739abf` | `28dfb2739abf` |
| `docs/handoff/phase-1.1-crew/audit-line-digests.json` (public audit-row digest) | absent | `e060b82d7e56` | `e060b82d7e56` |
| the four candidate directories | absent | unchanged | unchanged |

Old prompt contract definitions: `test_old_generation_entries_are_byte_identical_to_pr19` passes (the v3 and v3-s entries equal PR #19 except the recorded CURRENT to LEGACY status token). New generation enforced: `agentic.prepare`, `agentic.ingest`, `pipeline.run_package`, `scheduled-check` and `delivery_run.run_delivery` refuse a stale generation (tests above).

GA4: disabled. `site/src/config/analytics-suspension.json` has `"suspended": true`; both builds contain no `googletagmanager`, `gtag(` or measurement id. The repository variable `PUBLIC_GA_MEASUREMENT_ID` could not be read (`gh api .../actions/variables` returns 403), so the remote setting is not verified; the suspension switch makes the tag absent regardless of that variable.

## Resolution of the 130 historical CI failures

One root cause, PROMPT_CONTRACT_STALE: main's OPS Hotfix (#20) changed `docs/ops/scheduled-tasks/run-prompt.md` and both scheduled definitions, while the CURRENT prompt contract generation of PR #19 still pinned the old hashes. `current_prompt_contract()` raised, so every path that prepares, ingests, gates or delivers failed. Symptom groups after the merge `644cf37b`: about 111 direct `ContractError` failures and fixture errors (run state 33, revision contract 22, delivery run 12, contextual type contract 10, dual 10 and others), 12 closure revision checks that returned `PROMPT_CONTRACT_STALE`, 5 gate verdicts BLOCK instead of PASS or REVIEW, 1 scheduled definition hash expectation and 1 applicability traceback.

Resolution (FEAT-002): a new generation `prompt-contract-v3-t` binds the new run prompt and the scheduled definitions (instructions and output schema unchanged); `prompt-contract-v3-s` moved from CURRENT to LEGACY with a recorded transition and is verified against commit `34fbe617`. Tests that regenerate stored v3-s candidates now name that generation, and a current-generation test was added next to each. No test was weakened or skipped.

## Not executed

| Item | Status | Reason |
|---|---|---|
| macOS, Windows, other Python and Node versions | NOT_EXECUTED | Linux sandbox only |
| Browser acceptance (H8) | NOT_EXECUTED | no browser binary; `npx playwright install chromium` failed to download (network) |
| Starting or registering a Scheduled Task, real AI analysis | NOT_EXECUTED by design | only the verification path was run |
| Remote CI for this HEAD | see `remote-ci-report.md` | filled by the orchestrator after the push |

## Repeat on the final commit

A second fresh clone of the final commit (the one that adds this file) ran the full pytest suite with `ADP_FAIL_ON_SKIP=1`. The result is recorded in the FEAT-004 task record, not in this file, because the file cannot name the commit that contains it.
