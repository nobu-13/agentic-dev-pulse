# Regression results (WP10)

Run date 2026-12-12, branch `feat/phase1.1-content-quality-hardening`, start HEAD of this feature `e729ebc`. Environment: Python 3.11, Node 24.23.0 (CI uses Node 22, not run here), `HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`. Raw output files are in `regression/`. Each line below is a command that was run; the result is copied from its output.

## Build types (kept separate)

| Build | Data | Command | Result |
|---|---|---|---|
| Production-equivalent | official approved `data/site-data` (34 items), `ADP_REQUIRE_PUBLISHED=1`, no analytics ID | `cd site && npm run build` | 83 pages built (`regression/build-official.log`) |
| Production-equivalent with analytics on, dummy ID | same data, `PUBLIC_GA_MEASUREMENT_ID=G-TEST123456`, output to a scratch dir | `ADP_OUT_DIR=<scratch> npm run build` | 83 pages; used only to exercise the consent banner. Not a deployable build |
| Isolated candidate review build | 34 WP9 candidates (REVIEW_REQUIRED, unregistered) exported to a scratch dir, no `ADP_REQUIRE_PUBLISHED` | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | "review build ok", 83 pages. Never published, never copied into the repository |

`site/dist` and `data/` were not written by the review build.

## Suites (round 0, WP10 first run; the latest figures are in the last section, "Round 7")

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
| Whitespace | `git diff --check e2aea21` (range check against the base commit) | clean, exit 0 after the fix. The earlier claim of clean covered only the working tree (`git diff --check` without a range), which missed trailing whitespace and EOF blank lines in committed files | `git-diff-check.log` |
| Browser acceptance | see `browser-acceptance.md` | executed in real headless Chrome 151 | `ui/phase11-acceptance/` |

## Not executed

- CI on Node 22 and GitHub Actions `build` (the orchestrator pushes; no workflow ran for this branch here).
- `approval-check --live` and `deliver --execute` (need GitHub writes or API, out of bounds).
- A real Scheduled Task run, real Google tag behaviour, Safari and Firefox (only Chromium 151 is installed).
- Docker build: the repository has no Dockerfile.

## Baseline comparison

| | Baseline (WP0) | Round 0 (WP10 first run) |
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

## Round 2 (independent review response)

Run after the round 2 changes, same branch and environment (`HOME` and `XDG_CONFIG_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`).

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` (committed tree) | 1889 passed, 1 skipped, 789 subtests passed (`pytest-full.log`) |
| Vitest | `cd site && npx vitest run` | 31 files, 453 tests passed (15 new in `round2-review.test.ts`, which builds the candidate review site twice: without and with a site URL) |
| Astro check | `cd site && npx astro check` | 89 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_URL=https://nobu-13.github.io ADP_OUT_DIR=<scratch> npm run build` | 83 pages, canonical `https://nobu-13.github.io/`, no robots meta |
| Candidate review build | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | review build ok, 83 pages, noindex, no canonical (never published) |
| Review build help | `python3 scripts/phase1_1_review_build.py --help` | prints usage, exits 0, builds nothing; `--bogus` exits 2 |
| Real browser | `phase11-acceptance.playwright.mjs`, 7 widths, 3 builds | see `browser-acceptance.md` (Round 2): 0 overflow, 0 console errors, 0 tap target hits |
| Official data unchanged | `git diff --stat c5490c7 -- data docs/approvals` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed, 120 Japanese basis drafts, 5 AWS class proposals |
| JA-013 | `tests/adp/test_adp_phase11_range_hash_definition.py`, `range-sha256-definition.md` | 5 tests pass; 544 of 544 LINK range hashes reproduce under the documented definition, 543 also under a plain LF join |

Changed tests (all assertions kept or made stricter except where noted):

- `site/tests/localize.test.ts`: the note translation test now also forbids internal names in EN and JA reader text.
- `site/tests/agentic.test.ts`: the model line is "Not recorded" (was "UNKNOWN (not recorded)").
- `site/tests/build.test.ts`: Kiro package status is "Not published yet" (was "Not available").
- `site/tests/preview.test.ts`: an official-mode build of unpublished synthetic data carries the plain `noindex` meta (was: no robots meta). The preview-deploy meta (`noindex, nofollow, noarchive`) must still be absent there. This adds a restriction; no check was relaxed.
- `tests/adp/test_wp9_candidates.py`: the "no new facts" test allows the round 2 literal replacements in the English basis as well as the claim text (same mechanism as round 1); review round is `independent-review-round-2`.

## Round 3 (independent review response)

Run after the round 3 changes, same branch and environment (`HOME` and `XDG_CONFIG_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`).

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` (committed tree) | 1898 passed, 1 skipped, 789 subtests passed (`pytest-full.log`) |
| Vitest | `cd site && npx vitest run` | 32 files, 470 tests passed (16 new in `round3-review.test.ts`, which builds the candidate review site; 1 new in `extract.test.ts`) |
| Astro check | `cd site && npx astro check` | 90 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_URL=https://nobu-13.github.io ADP_OUT_DIR=<scratch> npm run build` | 83 pages |
| Candidate review build | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | review build ok, 83 pages, noindex, no canonical (never published) |
| Real browser | `phase11-acceptance.playwright.mjs`, 7 widths, 3 builds | see `browser-acceptance.md` (Round 3): 0 overflow, 0 console errors, 0 tap target hits |
| Official data unchanged | `git diff --stat e2aea21 -- data docs/approvals` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed, 120 Japanese basis drafts, 5 AWS class proposals; v2.11.1 gains one UNKNOWN claim |
| Remediation matrix | `python3 scripts/phase1_1_remediation_matrix.py write` | RM-15 and RM-16 added; 530 findings, no VERIFIED_FIXED |

Changed tests (all assertions kept or made stricter except where noted):

- `site/tests/round1-review.test.ts`: a classified record with nothing in the three AWS buckets gives `notStated` (was `none`).
- `site/tests/package.test.ts`: the collection row is `published` or `none`, derived from data; the old text "Collection not confirmed" is forbidden. The sentence "This does not mean data was collected." is kept.
- `site/tests/round2-review.test.ts`: the metadata-only text and the privacy intro follow the new wording (the privacy intro no longer says Google collects data, which the analytics-off page contradicts).
- `site/tests/build.test.ts`: the accuracy line is "Not measured" (was the raw code `NOT_MEASURED`).
- `site/tests/overview.test.ts`: the glance total starts "1 claims counted in total" and carries the note about uncounted claims.
- `tests/adp/test_wp9_candidates.py`: review round is `independent-review-round-3`; eight round 3 tests added.

Pre-existing failures: none found. The one failure seen during the work (`package.test.ts`, no literal package name in `site/src`) was caused by an example id in new text and was fixed by using a neutral example.

## Round 4 (independent review response)

Run after the round 4 changes, same branch and environment (`HOME` and `XDG_CONFIG_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`).

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` (committed tree) | 1909 passed, 1 skipped, 789 subtests passed (`pytest-full.log`) |
| Vitest | `cd site && npx vitest run` | 33 files, 487 tests passed (17 new in `round4-review.test.ts`, which builds the candidate review site) |
| Astro check | `cd site && npx astro check` | 91 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_URL=https://nobu-13.github.io ADP_OUT_DIR=<scratch> npm run build` | 83 pages; with a dummy measurement ID also 83 pages |
| Candidate review build | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | review build ok, 83 pages, noindex, no canonical (never published) |
| Real browser | `phase11-acceptance.playwright.mjs`, 7 widths, 3 builds | see `browser-acceptance.md` (Round 4): 0 overflow, 0 console errors, 0 tap target hits |
| Official data unchanged | `git diff --stat e2aea21 -- data docs/approvals` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed (17 with round 4 fixes), 120 Japanese basis drafts, 5 AWS class proposals; no evidence added to any evidence list |
| Remediation matrix | `python3 scripts/phase1_1_remediation_matrix.py write` | RM-17 and RM-18 added; 530 findings, no VERIFIED_FIXED |
| CHANGELOG check for v0.1.5 | fetched by commit SHA from raw.githubusercontent.com | `## [0.1.5]` is at line 4 of the CHANGELOG at the v0.1.6 tag commit `4e3f7a0`; absent at `c86b663` (v0.1.5), at v0.1.7 and later pinned commits, and on `main` (`correction-candidate-v0.1.5-reason.md`) |

Changed tests (all assertions kept or made stricter except where noted):

- `site/tests/agentic.test.ts`: the model line is "Not named in the record" (was "Not recorded"), because the methodology box now says the record does not name the model.
- `site/tests/round2-review.test.ts`: the metadata-only text follows the new attributed wording (EN and JA). The check that the page names the recorded reason is stricter than before.
- `tests/adp/test_wp9_candidates.py`: review round is `independent-review-round-4`; 11 round 4 tests added.

Pre-existing failures: none found. The first full vitest run after the renderer change had the two expectation failures above and nothing else.

Note on the order of runs: the pytest run and the browser acceptance of the candidate build were repeated after one late candidate edit (the Japanese text of the added v2.11.1 UNKNOWN claim, `identity` term). The numbers above are from the final tree.

## Round 5 (independent review response)

Run after the round 5 changes, same branch and environment (`HOME` and `XDG_CONFIG_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`).

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` | 1923 passed, 1 skipped, 789 subtests passed (`regression/pytest-full.log`) |
| Vitest | `cd site && npx vitest run` | 34 files, 521 tests passed (32 new in `round5-review.test.ts`, which builds the candidate review site; 2 new in `glossary.test.ts`) |
| Astro check | `cd site && npx astro check` | 93 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_URL=https://nobu-13.github.io ADP_OUT_DIR=<scratch> npm run build` | 83 pages; with a dummy measurement ID also 83 pages |
| Candidate review build | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | review build ok, 83 pages, noindex, no canonical (never published) |
| Real browser | `phase11-acceptance.playwright.mjs`, 7 widths, 3 builds | see `browser-acceptance.md` (Round 5): 0 overflow, 0 console errors, 0 tap target hits |
| Official data unchanged | `git diff --stat e2aea21 -- data docs/approvals` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed (18 with round 5 fixes), 120 Japanese basis drafts, 5 AWS class proposals; no evidence added to any evidence list |
| Remediation matrix | `python3 scripts/phase1_1_remediation_matrix.py write` | RM-19 and RM-20 added; 530 findings, no VERIFIED_FIXED |
| CHANGELOG check for v0.1.5 | `gh api repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=<commit>` at six commits | `## [0.1.5] - 2026-02-24` is at line 4 at the v0.1.6 tag commit `4e3f7a0`; absent at `c86b663` (v0.1.5 tag commit) and at the v0.1.7, v0.1.8, v1.0.0 and v1.0.1 pinned commits (`v0.1.5-changelog-evidence.json`) |

Changed tests (all assertions kept or made stricter except where noted):

- `site/tests/glossary.test.ts`: the shipped glossary must contain Phase instead of Construction (Construction has no official entry, so it is UNVERIFIED_DEFINITION and not rendered). Two assertions added.
- `tests/adp/test_adp_phase11_glossary_reader.py`: the every-entry-verified check skips the unverified Construction row; one test added.
- `tests/adp/test_wp9_candidates.py`: review round is `independent-review-round-5`; 13 round 5 tests added.

Defects found by the work: a vitest run failed `package.test.ts` (no literal `aidlc` or `kiro` in site code) on two new lines (a command name in a regex and the repository URL in the loader); both were removed (the URL now comes from the shared content file). An early run also failed on a duplicate function name; renamed.

Pre-existing failures: none found.

## Round 6 (independent review response)

Run after the round 6 changes, same branch and environment (`HOME`, `XDG_CONFIG_HOME` and `XDG_CACHE_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`). The raw logs in `regression/` were rewritten from this run.

| Check | Command | Result |
|---|---|---|
| Python tests | `python3 -m pytest -q` (committed tree) | 1931 passed, 1 skipped, 789 subtests passed (`regression/pytest-full.log`, copied to `pytest-full.log`) |
| Vitest | `cd site && npm test` | 35 files, 538 tests passed (13 new in `round6-review.test.ts`, which builds the official data and the candidate review data and compares English and Japanese for all 34 articles; 4 new in `extract.test.ts`) (`regression/vitest.log`) |
| Astro check | `cd site && npx astro check` | 94 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_SITE_URL=https://nobu-13.github.io ADP_SITE_DATA=../data/site-data ADP_OUT_DIR=<scratch> npm run build` | 83 pages (`regression/build-official.log`); with a dummy measurement ID also 83 pages |
| Candidate review build | `python3 scripts/phase1_1_review_build.py --keep --out <scratch>` | review build ok, 83 pages (never published) |
| Publication Gate | `python3 -m adp.cli publish-check --dir data` | PASSED, exit 0 |
| Approval check | `python3 -m adp.cli approval-check` | PASSED (committed comment evidence; `--live` NOT_EXECUTED) |
| Evidence integrity | `python3 -m adp.cli verify-refs --package aidlc --site-data data/site-data` (reads the GitHub Contents API) | 660 MATCH, 7 NON_GIT, exit 0 |
| Run state | `adp.cli run-state-verify --state-root evidence/runs --package aidlc` | PASSED |
| Scheduled definition | `adp.cli scheduled-check ...` | PASSED |
| Generator contract and Phase 1.1 tests | `pytest tests/adp/test_adp_generator_contracts.py`; `pytest tests/adp/test_adp_phase11_*.py tests/adp/test_wp9_candidates.py tests/adp/test_adp_content_review_wp4.py` | 14 passed; 162 passed |
| Real browser | `site/tests/browser/phase11-acceptance.playwright.mjs`, 7 widths, 3 builds | see `browser-acceptance.md` (Round 6): 0 overflow, 0 console errors, 0 tap target hits |
| Whitespace | `git diff --check e2aea21` | clean, exit 0 after the fix (the earlier check was the working tree only, without the range; the generator now strips trailing spaces from truncated excerpts and two design documents lost their EOF blank line) |
| Official data unchanged | `git diff e2aea21 -- data docs/approvals docs/evidence/phase-0 docs/evidence/phase-1` | empty |
| Candidates regenerated | `python3 scripts/phase1_1_wp9_candidates.py` | 34 candidates, 27 changed (14 with round 6 fixes), 120 Japanese basis drafts, 5 AWS class proposals; no evidence added to any evidence list |

Changed tests:

- `tests/adp/test_wp9_candidates.py`: review round is `independent-review-round-6`; the round 5 v2.11.0 summary check follows the new summary (the three scripts-breaking changes are named first, the `[y/N]` change is separate); 8 round 6 tests added (the first run caught a key-point sentence of 168 characters, over the 160-character limit; it was shortened to 140).
- `site/tests/extract.test.ts`: key points are chosen on the English text, so the Japanese expectation of the first test changed from a Japanese-length decision to the English one.
- `site/tests/round3-review.test.ts`: the candidate package page no longer says `data-collection="published"` (it is `pending` or `mixed`, because the counted updates are drafts).

Defects found by the work: the first glossary layout squeezed the "Official source" link to 12 px (see `independent-review-response-r6.md`); the real-browser rerun caught it before the commit. A TypeScript string in `i18n.ts` with unescaped quotes failed `astro check` once and was fixed.

Pre-existing failures: none found.

## Round 7 (code review response)

Run after the round 7 changes, same branch and environment (`HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME` writable, `ASTRO_TELEMETRY_DISABLED=1`). This section supersedes the round 0 table above. Details in `docs/design/phase-1.1/content-quality-hardening/code-review-response-v1.md`.

| Check | Command | Result |
|---|---|---|
| Vitest | `cd site && npx vitest run` | 35 files, 540 tests passed |
| Astro check | `cd site && npx astro check` | 94 files, 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_OUT_DIR=<scratch> npm run build` | 83 pages |
| Python tests | `python3 -m pytest -q` (committed tree) | 1949 passed, 1 skipped, 789 subtests passed |
| Whitespace | `git diff --check e2aea21` | clean, exit 0 |

## Round 7 v2 (code review v2 response)

Same branch and environment as round 7. Details in `docs/design/phase-1.1/content-quality-hardening/code-review-response-v2.md`.

| Check | Command | Result |
|---|---|---|
| Vitest | `cd site && npx vitest run` | 35 files, 540 tests passed |
| Astro check | `cd site && npx astro check` | 0 errors, 0 warnings, 0 hints |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_OUT_DIR=<scratch> npm run build` | 83 pages |
| Real browser | `site/tests/browser/search-history.playwright.mjs` | 16 passed, 0 failed; negative control 3 failed as expected |
| Python tests | `python3 -m pytest -q` (committed tree) | 1949 passed, 1 skipped, 789 subtests passed (the report-only test rewrote `phase11-report-only-findings.json` identically, tree stayed clean) |
| Whitespace | `git diff --check e2aea21` | clean, exit 0 |

## Recovery final run (FEAT-005)

Run date 2026-12-13, branch `feat/phase1.1-content-quality-hardening`, start HEAD `c7bb7ea` (FEAT-001 to FEAT-004 committed). Node 24 (CI uses Node 22, not run), `ASTRO_TELEMETRY_DISABLED=1`, writable `HOME`. This section supersedes the Round 7 figures above. Logs: `regression/final/`, `analytics/final-*.log`, `ui/phase11-acceptance/*-final.json`. The `.log` files are added with `git add -f` because `.gitignore` ignores `*.log` (R52).

| Check | Command | Result | Log |
|---|---|---|---|
| Python tests | `pytest -q` | PASS: 2003 passed, 1 skipped, 789 subtests passed | `regression/final/pytest-full.log` |
| Vitest | `cd site && npx vitest run` | PASS: 36 files, 545 tests | `regression/final/vitest.log` |
| Astro check | `cd site && npx astro check` | PASS: 95 files, 0 errors, 0 warnings, 0 hints | `regression/final/astro-check.log` |
| Official build | `ADP_REQUIRE_PUBLISHED=1 ADP_OUT_DIR=<scratch> npm run build` | PASS: 83 pages | `regression/final/build-official.log` |
| Publication Gate | `python3 -m adp.cli publish-check --dir data` | PASS | `regression/final/publish-check.log` |
| Approval check | `python3 -m adp.cli approval-check` | PASS (committed comment evidence) | `regression/final/approval-check.log` |
| Run state | `python3 -m adp.cli run-state-verify --state-root evidence/runs --package aidlc` | PASS (no `evidence/runs` yet) | `regression/final/run-state-verify.log` |
| Evidence integrity | `python3 -m adp.cli verify-refs --package aidlc --site-data data/site-data` | PASS: 660 MATCH, 7 NON_GIT | `regression/final/verify-refs.log` |
| Whitespace | `git diff --check e2aea21` | PASS after adding `phase2-trial/.gitattributes` (`*.patch.txt -whitespace`: the patch files keep context lines that end in a space). The first run failed on the two patch files | `regression/final/git-diff-check.log` |
| Artifact hashes | `python3 scripts/phase1_1_artifact_hashes.py check` | run after the final `write` before the commit; see the commit | |
| Browser, official build | `phase11-acceptance.playwright.mjs`, 7 widths, EN and JA, headless Chrome 151 | PASS: 581 loads, overflow 0, console errors 0, status failures 0, tap target hits 0, JA residue 7 lines (1 string, a quoted UI label) | `ui/phase11-acceptance/official-final.json` |
| Browser, banner on (dummy ID `G-TEST123456`, scratch build) | same script | hard checks PASS; the banner covers a control in the first viewport on 418 of 581 loads (design unchanged, human decision) | `ui/phase11-acceptance/official-data-banner-enabled-dummy-id-final.json` |
| Analytics, stub tag | `analytics-privacy.playwright.mjs` | PASS: 26 passed, 0 failed. Negative control (`ADP_NEGATIVE_CONTROL=1`): 20 passed, 6 failed, exit 1 as expected | `analytics/final-default.log`, `analytics/final-negative-control.log` |
| Search history | `search-history.playwright.mjs` | PASS: 16 passed, 0 failed | `analytics/final-search-history.log` |

Pre-existing failures: none found. No test was failing, so no stash comparison was needed.

### Not executed

- CI on GitHub Actions (Node 22). `approval-check --live`. `deliver --execute`. A real Scheduled Task run.
- The real Google tag and GA4 property settings (enhanced measurement site search, outbound clicks). The stub-tag run did not reproduce a search term in `dl`, `dr` or the Referer. That is a result about the stub path only, not proof that real GA4 does not receive the term.
- Safari, Firefox, real devices, screen readers, colour contrast.
- Independent re-audit and human approval. Docker build: the repository has no Dockerfile.
