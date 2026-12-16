# Phase 1.1 final verification (FEAT-008, WP12)

Tested HEAD: `1383d3210071aa7fc38b8d8f718470b5f92d3b4b` (contains the WP11 handoff package). The commit that adds this file changes only this file. Environment: Linux sandbox, Python 3.11, node 24, `ADP_FAIL_ON_SKIP=1` where noted. Everything marked NOT RUN was not run, and no success is claimed for it.

| Check | Result | Detail |
|---|---|---|
| Full pytest (`ADP_FAIL_ON_SKIP=1`) | PASS | 2242 collected: `tests/adp` 1928 passed + 1 skipped (allowlisted: WP6 local work tree), the rest 313 passed. Run in two chunks because of the 120 s limit |
| vitest (`site/tests`) | PASS | 38 files, 567 tests passed, run in three chunks |
| `astro check` | PASS | 97 files, 0 errors, 0 warnings, 0 hints |
| Official build, 83 pages | PASS | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data npm run build`: 83 pages. `scripts/phase1_1_official_build_pages.py site/dist`: `dist_html_pages` 83, `approved_records` 34, `page_failures` empty, `candidate_only_text_in_build` empty |
| 68 approved article URLs | PASS | `page_checks` 68 (34 records, EN and JA), all HTTP 200 with the marker found, no failures |
| Clean checkout test | PASS | `git clone --no-hardlinks` of the repo to a temp dir outside the repo (`--local` hardlinks failed across devices), checked out the tested HEAD. `tests/adp`: 1927 passed, 2 skipped (both allowlisted: WP6 work tree, `node_modules` absent); remaining tests 313 passed. Evidence integrity, publish-check and approval-check also PASSED there |
| Evidence integrity | PASS | `scripts/evidence_integrity_check.py --base-ref b45371c...`: 0 violations, 2 notices (`ANCHOR_UNAPPROVED`, `VALIDATOR_CHANGED_VS_BASE` for `scripts/evidence_ledger.py`, both expected) |
| Ledger mutation test | PASS | Two mutations in a throwaway clone: edited registered file `artifact-hashes.json` gave `PHASE11_MODIFIED` (exit 1); changed ledger entry gave `PHASE11_MODIFIED`, `LEDGER_ENTRY_CHANGED`, `P11_BASE_MISMATCH` (exit 1). Plus `tests/test_evidence_integrity.py` and `tests/test_evidence_write_hardening.py`: 59 passed |
| Script safety | PASS | `tests/test_phase1_1_review_build_safety.py`, `tests/adp/test_adp_phase11_safety_review.py`: 16 passed |
| Quality Gate E2E and mutation tests | PASS | gate, gate contract, final closure candidate gate, phase11 quality and content quality tests: 195 passed (part of the full run) |
| Prompt contract tests | PASS | prompt contract applicability, prompt injection, revision contract, generator contracts: 73 passed (part of the full run) |
| publish-check | PASS | `PYTHONPATH=src python3 -m adp.cli publish-check --dir data` |
| Approval check | PASS | `python3 -m adp.cli approval-check`: PASSED (committed comment evidence). This is the check result only; no approval was given |
| Tree identity vs `b45371c` | PASS | `git diff --stat b45371c... HEAD -- data docs/evidence docs/design/phase-1.1` is empty: approved 34 data records, Phase 0/1 evidence and the hash-pinned Phase 1.1 trees are byte-identical |
| PR push CI (`push`) | NOT RUN | The orchestrator pushes. No GitHub Actions run exists for this HEAD |
| PR `pull_request` CI | NOT RUN | Same |
| `npm ci`, macOS, Windows, other Python and node versions | NOT RUN | Local sandbox only (node 24, CI uses 22) |
| Browser acceptance (H8) and GA4 verification | NOT RUN | No browser binary and no real measurement property; plans are in `docs/handoff/phase-1.1-crew/` |
| 95 point re-audit score | NOT EXECUTED | Left unmeasured by design; no estimate |

## Notes

- Independent reanalysis has not been done. The 27 candidates are hand-edited (`revision-summary.json` reason), and the handoff package asks the Crew to analyze 392 claims independently (64 full, 325 focused recheck, 3 evidence recheck). The 194 deterministic items were reclassified in crew readiness WP2: 178 became evidence-check packages (570 packages in total, 181 evidence recheck) and 16 style-only items are sampled (8 drawn); see the WP7 follow-up (see `phase-1.1-crew-readiness.md`).
- The approved site and data are unchanged. D18 and the ledger stay `CANDIDATE_UNAPPROVED`.
- `/tmp` is cleared between tool calls in this sandbox, so the clean checkout and mutation clones were created and removed within single calls.
