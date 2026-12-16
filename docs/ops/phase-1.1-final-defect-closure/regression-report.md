# Regression report (C7.1, C7.3)

## Verified commit

`23908c31ac32fa9646a20e99eccb11994e8171d1`: the last commit before this report and `final-defect-closure-report.md`. Those two files are the only later changes (documents; no source, test or data file). A file cannot contain the hash of the commit that adds it, so the final HEAD hash is recorded by the orchestrator and in the task record (`FEAT-005` findings). The full pytest run was repeated on the final HEAD in a second clean clone; its result is in the task record.

Environment: clean `git clone` of the local repository outside the work tree, detached at the verified commit, Linux x86_64, Python 3.11.15, Node 22.24.0 (nvm), `ASTRO_TELEMETRY_DISABLED=1` with a writable `XDG_CONFIG_HOME`. `origin` pointed at `https://github.com/nobu-13/agentic-dev-pulse.git` and `origin/main` was fetched.

## Results

| Check | Result | Detail |
|---|---|---|
| Python, all tests (`ADP_FAIL_ON_SKIP=1 ADP_REQUIRE_PREVIEW_BUILD=1`) | PASS | **2914 passed, 1 skipped**, 789 subtests passed |
| Skips against the baseline | no new skip | the one skip is `tests/adp/test_adp_backfill_wp6_evidence.py:77` (local-only variant, allowlisted; the baseline had the same). `git diff 849cdd2..HEAD -- tests conftest.py` adds no `skip` or `xfail` marker. The baseline's second CI skip (`test_preview_artifact`) runs here because `site/node_modules` is installed |
| Vitest | PASS | 40 files, 638 passed, 8 skipped (GA4 official build checks, suspended; same as the baseline) |
| Astro Check | PASS | 99 files, 0 errors, 0 warnings, 0 hints |
| Default build | PASS | 19 pages |
| Official build (`ADP_REQUIRE_PUBLISHED=1 ADP_SITE_DATA=../data/site-data`) | PASS | 83 pages; `scripts/phase1_1_official_build_pages.py`: 83 HTML pages, 34 approved records, 68 page checks |
| Candidate build in isolation (`scripts/phase1_1_review_build.py --out <dir outside the clone>`) | PASS | 34 review items, build ok, `git status` of the clone clean afterwards |
| Candidate Gate | PASS | candidate gate, closure revisions, candidate lineage tests: 142 passed |
| Quality Gate and Quality Contract v1 and v2 | PASS | gate, gate contract, quality, quality contract, quality contract v2: 188 passed |
| analyze-ingest, delivery (mock output, no model call) | PASS | agentic, delivery, delivery run, scheduled task tests: 150 passed |
| Publication Gate, `publish-check --dir data` | PASS | `publish-check PASSED` |
| `approval-check` | PASS | `approval-check PASSED (committed comment evidence)`. A check result only; no approval was given |
| `scheduled-check` (verification path only) | PASS | with the real origin and `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null`: `aidlc.json` and `kiro.json` both PASSED. No Scheduled Task was registered, enabled or started |
| Revision Provenance | PASS | revision contract tests: 27 passed |
| Evidence Integrity | PASS | `tests/test_evidence_integrity.py` 79 passed; `scripts/evidence_integrity_check.py --base-ref origin/main`: 0 violations, 2 notices (`ANCHOR_UNAPPROVED`, `VALIDATOR_CHANGED_VS_BASE`) |
| Prompt Contract | PASS | applicability, scheduled definition generations, legacy verification, prompt injection: 86 passed |
| Receipt negative tests | PASS | receipt and ops integration negatives: 46 passed (the receipt file alone has 30 tests, 25 negative) |
| Receipt mutation test (`scripts/receipt_mutation_check.py`) | PASS | 19 mutants, 19 killed, restored copy 33 passed |
| OPS mutation runner (`scripts/ops_integration_mutations.py`) | as before | survivors M09b and M13b (redundant second layers, `mutation-report.md`); M19 and M20 (Quality Contract v2) KILLED. The runner exits 1 because of the two known survivors |
| Candidate line uniqueness | PASS | `canonical-candidate-registry.json`: 34 updates, 34 CANONICAL_REVIEW_CANDIDATE, 0 CONFLICT_UNRESOLVED; the lineage tests pass |
| Quality Contract v2 | PASS | tests above; `ADOPTION["approved"]` is False |
| `git diff --check` | PASS | clean at the verified commit |

## Invariance (C7.3)

| Item | Result |
|---|---|
| Approved data, 34 updates | `data` tree `79f51a892b2b`, `data/updates` `f259cfb3260a`, `data/site-data` `186e28d761f5`: equal to `baseline.json` |
| Phase 0 and Phase 1 evidence | `docs/evidence/phase-0` `1aa4e13eaba9`, `phase-1` `5bae4f4640c5`, `phase-1.1` `e74f5d767bd4`, `docs/evidence` `28dfb2739abf`, `ledgers` `14f6e9fadef0`: equal to baseline (frozen; Phase 1.1 Ledger append-only, nothing appended) |
| Approval Registry | `docs/approvals` tree `2e9a2aba5d36`, `registry.json` blob `491dc9b8...`: equal |
| Public audit row digest | `docs/handoff/phase-1.1-crew/audit-line-digests.json` blob `e060b82d7e56...`: equal to PR #19 (no addition) |
| Old prompt contracts | `test_old_generation_entries_are_byte_identical_to_pr19` passes; generations v3 to v3-t unchanged |
| Trust Anchor | `trust-anchor.json` blob `601ad706...` equal; Evidence Integrity reports `ANCHOR_UNAPPROVED`: CANDIDATE_UNAPPROVED, not approved here |
| GA4 | `site/src/config/analytics-suspension.json` `"suspended": true`; stopped |
| D18 history, D-004, H6 plan A | unchanged; no file of those records was edited |
| Registered evidence | immutable; no registered file edited |
| GitHub protection settings, formal Ledger approval | not touched |

## Phase 2 integrated tree at the verified commit

Merge of PR #18 head `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` into `23908c31ac32` in a scratch clone, one conflict (`tests/adp/test_adp_technical_evidence_audit.py`) resolved to the Phase 2 side, `git write-tree`: **`3dae1e6533ae86277b2002b0b6ede66d757ade84`**. The test results on the integrated tree are those of `phase2-integration-report.md` (measured on `68cc24c`, tree `4c8fe1534e05...`); the commits between them change only documents and one script, so the test results were not repeated.

## Not executed

macOS, Windows, other Python and Node versions, H8 browser acceptance (Chromium, Firefox, WebKit), Remote CI for the final HEAD, any Scheduled Task, any real AI analysis, independent review.

## Re-measure after review iteration 1

Measured in the working tree of the iteration commit (not a clean clone): Python `ADP_FAIL_ON_SKIP=1 ADP_REQUIRE_PREVIEW_BUILD=1 python3 -m pytest -q`: **2919 passed, 1 skipped**, 789 subtests passed (2914 plus the 5 tests R1 to R5; the skip is the same allowlisted local-only skip). `scripts/receipt_mutation_check.py`: 22 mutants, 22 killed. The iteration changed no file under `site/`, `data/`, `docs/evidence/` or the Phase 0 and 1 evidence; Vitest, Astro Check and the builds were therefore not re-run and keep the numbers above (measured at `23908c3`). `git diff --check`: no problem.
