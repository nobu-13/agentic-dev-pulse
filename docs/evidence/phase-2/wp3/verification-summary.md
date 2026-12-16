# WP3 verification summary

Status: IMPLEMENTED_PENDING_REVIEW. Baseline commit f4df8e6. Implementation commit: the commit that adds this file (see git log).

- Tests: 2079 passed, 2 skipped, 789 subtests (before: 2010 passed). 69 new tests, 0 regressions.
- Dedupe fixtures: 22 of 22 (D1 to D22) pass. Fixtures: `tests/adp/fixtures/kiro_synthetic/dedupe_cases.json`.
- AI-DLC golden: 34 of 34 ids, URLs, canonical keys and content hashes identical (pinned digest).
- Gate: every adapter calls the ACQUIRE gate before any read. All 10 real Kiro sources are refused by every adapter.
- Network: none. Tests make `socket.socket` and `getaddrinfo` fail.
- Coverage of new code: 99.2 percent line coverage, measured with stdlib `sys.settrace` over the three new modules (the coverage package is not installed). Missed lines: kiro_dedupe.py 164, 186, 286; kiro_feed.py 180. Branch coverage not measured.
- Shared modules touched: `tests/adp/test_adp_extensibility.py` allow-list gains three file names. No `src/adp` shared module changed.
- Review: not executed here; the orchestrator performs it.
- Residual risks: real Kiro formats unknown; related-title threshold 0.5 and title version extraction are INFERENCE; branch coverage not measured.
- Not executed: site build, independent review, Phase 1.1 conflict check (status UNKNOWN), any real source access.
- Phase 0, Phase 1 evidence and AI-DLC production data are unchanged.
