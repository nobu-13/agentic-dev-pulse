# Regression results for candidate r2 (WP7)

Run on 2026-12-10 after commit `a363ccb`, sequentially, in the sandbox. Labels: VERIFIED (a command ran in this task), NOT_EXECUTED.

| Check | Result | Label |
|---|---|---|
| `python3 -m pytest -q` (full) | 1074 passed, 789 subtests passed, 10 s (before this round: 1021 passed; +37 URL tests, +16 r2 tests) | VERIFIED |
| Evidence tests: `test_adp_technical_evidence_audit.py`, `test_adp_candidate_r2.py`, `test_adp_integration_evidence.py` | 38 passed | VERIFIED |
| HTTPS tests: `test_adp_https_urls.py` | 118 passed (81 before + 37 new for `_is_internal`) | VERIFIED |
| Publication Gate and Quality Gate: `test_adp_publish_check.py`, `test_adp_gate.py`, `test_adp_sitedata_state.py`, `test_adp_withdrawal.py` | 110 passed | VERIFIED |
| Prompt injection, content quality, final refinement tests | 129 passed | VERIFIED |
| ja/en consistency and quote size (`-k "parity or quote or ja_en or verbatim"`) plus the r2 tests of both | 30 passed in the keyword run; r2 tests check ja/en pairs, code-span parity, 0 mechanical parity flags, longest quote 103 characters | VERIFIED |
| `git diff --check 6ea2974..HEAD` | no output, exit 0 | VERIFIED |
| Immutability test in a shallow clone (`git clone --depth 1`) | 29 passed, 0 skipped; two warnings state that the git cross-check did not run; the manifest check ran. A one-line change to a past evidence file makes the test fail (tried and reverted) | VERIFIED |
| Past evidence modified or deleted since `6ea2974` | 0 files (`git diff --name-status 6ea2974..HEAD -- docs/evidence`: additions only) | VERIFIED |
| `site/` changed since `6ea2974` | 0 files | VERIFIED |
| `.github/`, `sources.json`, `packages/`, `schemas/` changed | 0 files | VERIFIED |
| `data/site-data/` | does not exist | VERIFIED |
| Determinism: `scripts/phase1_candidate_r2.py` run twice | identical bytes for all generated files (the optional `--gate-run` output has a run timestamp and is excluded) | VERIFIED |
| Vitest, `astro check`, `npm run build`, Playwright | not run: `site/` is unchanged, so the earlier results for the UI still stand (INFERENCE) | NOT_EXECUTED |
| CI on the new commits | not run: the commits are local and unpushed | NOT_EXECUTED |
