# Integration readiness: regression test plan for the integration branch

Status: PLAN. NOT_EXECUTED on an integration branch (none exists). Numbers marked VERIFIED were measured in this session on detached throwaway trial merges (`conflict-resolution-plan.md` section 1), not on `integ/phase2-on-main`.

Labels: **VERIFIED**, **INFERENCE**, **UNKNOWN**, **NOT_EXECUTED**.

Target: `integ/phase2-on-main` after step 8 of `conflict-resolution-plan.md` (Phase 2 head merged with `main` that contains the approved Phase 1.1, guard, prompt pin and script audit updated). Run it again for every new head.

## 1. Preconditions

| # | Condition | Why | Check |
| --- | --- | --- | --- |
| E1 | Every run is on a **committed** head with a clean work tree | An uncommitted merge doubles the guard findings (374 instead of 187) and fails `test_scripts_dir_unchanged_by_wp6` (VERIFIED, `conflict-resolution-plan.md` section 4 and row 8) | `git status --porcelain` is empty |
| E2 | Full history and `refs/remotes/origin/main` present | strict mode needs them | `git rev-parse --is-shallow-repository` prints `false`; `git show-ref --verify refs/remotes/origin/main` |
| E3 | `site/node_modules` from `npm ci` on the lock file | `test_preview_artifact.py` is skipped without it | `ls site/node_modules/.bin/astro` |
| E4 | Python 3.11 (CI version); Node 22 for CI parity (this session used Node 24.23.0 locally) | parity with `build.yml` | `python3 --version`, `node --version` |
| E5 | In a sandbox: `ASTRO_TELEMETRY_DISABLED=1` and a writable `HOME` | `astro build` failed with `ENOENT mkdir /root/.config/astro` without them (VERIFIED) | none |
| E6 | Record `git rev-parse HEAD`, `origin/main` and the merge base in every log | evidence | first lines of each log |

## 2. Python full suite

Command: `python3 -m pytest -q -rfs` (`pytest.ini`: `testpaths = scripts/poc-04d/tests tests`, `pythonpath = src`, `-p no:cacheprovider`).

| Measurement | Value | Label |
| --- | --- | --- |
| Phase 2 alone (`c22d28e`) | 3229 collected: 3227 passed, 2 skipped, 789 subtests (WP7.1: 3228 passed, 1 skipped with `site/node_modules`) | VERIFIED |
| Phase 1.1 alone (`8c82fd2`) | 1950 collected: 1948 passed, 2 skipped | VERIFIED |
| `main` (`e2aea21`) implied | 1796 collected | VERIFIED (arithmetic) |
| Trial merge, correct conflict resolution, committed (trial C) | 3383 collected: 3373 passed, 8 failed, 2 skipped, 789 subtests, 73 s | VERIFIED |
| Trial merge with union resolution | 3384 collected (one extra S18 case, an artifact) | VERIFIED |
| Expected on the integration branch after steps 6 to 8 | 3383 + the new tests of `evidence-governance-design.md` section 9 and the script audit additions; **0 failed**; skipped 1 with `site/node_modules` (`test_adp_backfill_wp6_evidence.py`), 2 without | INFERENCE |

Rules: any count below 3383 plus the new tests, any new skip, any `xfail`, or any test deselected by `-k` or `--deselect` fails this section. The skip reasons must be exactly the known ones above.

Targeted subsets to report separately (all part of the full run):

- Evidence: `tests/adp/test_adp_evidence_guard.py`, `test_adp_evidence_guard_strict.py`, `test_adp_technical_evidence_audit.py` (trial C: 190 cases, 187 passed, the 3 guard failures).
- Prompt contract and golden: `tests/adp/test_adp_wp5_analysis.py`, `test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged`, `test_adp_wp71_identity.py::test_aidlc_34_records_unchanged_by_wp71`.
- Script audit: `tests/adp/test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py`.
- Phase 1.1: `tests/adp/test_adp_phase11_*.py`, `test_phase1_1_*.py`, `test_wp9_candidates.py`.
- Kiro: `tests/adp/test_adp_wp*` Kiro modules, `test_adp_wp71_*.py`.

After the run, `git status --porcelain` must still be empty. The Phase 1.1 report-only test rewrites an evidence file. Its output was byte-identical in every trial (VERIFIED), but this check catches a future difference.

## 3. Strict evidence guard

| # | Command | Expected |
| --- | --- | --- |
| S-1 | `ADP_EVIDENCE_STRICT=1 python3 -m pytest -q tests/adp/test_adp_evidence_guard.py tests/adp/test_adp_evidence_guard_strict.py tests/adp/test_adp_technical_evidence_audit.py` | all pass; P07 reaches `ci_acceptable` |
| S-2 | `CI=true python3 -m pytest -q` | same as section 2 |
| S-3 | Direct call: `PYTHONPATH=src:tests/adp python3 -c '...G.check_evidence(".", manifest, PHASE1_PREFIXES, frozen_entries=PINNED_FROZEN_LEDGER, strict=True)...'`, printing `violations`, `warnings`, `mode`, `ci_acceptable` and a count per code | `violations == []`, `warnings == []`, `mode == "FULL"`, `ci_acceptable is True` |
| S-4 | Counts | Phase 0/1: 1540 files covered (194 + 1346); Phase 1.1: ledger `registration.file_count` equals `git ls-tree -r origin/main -- docs/evidence/phase-1.1 | wc -l` at registration (187 at `8c82fd2`); Phase 2: ledger entries plus 1 equal the files under `docs/evidence/phase-2/` (38 + 1 = 39 at `c22d28e`, VERIFIED) |
| S-5 | `git rev-parse HEAD:docs/evidence/phase-1.1` versus `T11` from the acceptance record | equal unless Phase 1.1 evidence was appended on the integration branch, in which case every `registration.entries` blob is unchanged |

The state at trial time, for comparison (VERIFIED, trial C before any guard change): strict and non-strict both report 187 `UNEXPECTED_FILE`, mode FULL, no other code.

## 4. Site

From `site/`:

| # | Command | Trial result (trial C, VERIFIED) | Expected on the integration branch |
| --- | --- | --- | --- |
| W-1 | `npm ci` | not run (copied `node_modules`; network limited to git) | success |
| W-2 | `npm run build` (default data) | 19 pages | 19 pages, no `dist/kiro` |
| W-3 | `ADP_REQUIRE_PUBLISHED=1 npm run build` (official data) | 83 pages, no `dist/kiro`, no `dist/ja/kiro` | same |
| W-4 | `npx astro check` | 0 errors, 0 warnings, 0 hints | same |
| W-5 | `npm test` (Vitest) | 38 files, 658 tests passed, about 200 s, including `kiro-a11y.test.ts` (pressed filter contrast 4.64, sample badge 4.55) and `kiro-page.test.ts` (22 tests) | 38 files, 658 tests, unless the integration adds tests |
| W-6 | Phase 1.1 candidate review build: `python3 scripts/phase1_1_review_build.py --out <dir outside the repository>` and the build it prints | NOT_EXECUTED (`script-classification.md` B-1: never pass `--out .` or a repository directory) | as documented by Phase 1.1 (83 pages) |
| W-7 | Kiro synthetic variant builds used by `kiro-a11y.test.ts` | ran inside W-5 | same |

## 5. Browser acceptance

The sandbox used for WP7.1 could not download a browser (`docs/design/phase-2/wp7-1/browser-acceptance-report.md`). This session had no local Chromium either. Every row is NOT_EXECUTED.

| # | Script | How | Expected |
| --- | --- | --- | --- |
| B-1 | Phase 2 Kiro harness: `site/tests/browser/kiro-harness-build.mjs acceptance --out <file.js> ready=... empty=... degraded=... long=...`, then run the generated code in the remote Playwright runner | as in the WP7.1 report | the WP7.1 criteria: no horizontal scroll, no console error, focus visible, live region, 1440/768/375 widths, EN and JA, no request outside the harness origin |
| B-2 | `site/tests/browser/kiro-acceptance.playwright.mjs` | local Chromium if available | same as B-1 |
| B-3 | Phase 1.1 `phase11-acceptance.playwright.mjs`: `ADP_DIST=<dist> ADP_CHROMIUM=<chrome> ADP_RESULTS=<out.json> node tests/browser/phase11-acceptance.playwright.mjs` | needs local Chromium (it serves `dist` itself) | the Phase 1.1 numbers on the official and candidate builds: horizontal scroll 0, console errors 0, tap targets under 44 px 0 (`final-report.md` section 7) |
| B-4 | `approved-acceptance.playwright.mjs` (`ADP_BASE_URL=http://localhost:4410/agentic-dev-pulse/`) | local server and Chromium | pass |
| B-5 | `analytics-privacy.playwright.mjs` with the build in its header (`PUBLIC_GA_MEASUREMENT_ID=G-TEST000000`), including its negative control `ADP_NEGATIVE_CONTROL=1`, which must exit 1 | local server and Chromium | pass, and the negative control fails as designed |
| B-6 | `search-history.playwright.mjs` | local server and Chromium | 16/16 (Phase 1.1 code review v2) |
| B-7 | Kiro pages under the changed shared layout and CSS (`Base.astro`, `global.css` from Phase 1.1), real browser | B-1 on the merged build | no regression against the WP7.1 results. The Vitest contrast and a11y checks already pass on the merge (VERIFIED, W-5) |

If no browser is available, the section result is NOT_EXECUTED and the acceptance (section 10) cannot be complete. It is not replaced by a pass.

## 6. Evidence guard negative tests on a temporary tree

Two layers. Neither touches the real work tree.

Layer 1, synthetic (pytest, `tmp_path`): the tests of `evidence-governance-design.md` section 9 (C1 to C12). They run inside section 2.

Layer 2, a drill on a copy of the real integration tree, one fresh copy per case, so each case starts clean:

```bash
D=$(mktemp -d) && git clone -q --no-local "$PWD" "$D/r" && cd "$D/r" && git fetch -q origin && git checkout -q --detach <integ head>
# ensure refs/remotes/origin/main exists in the clone and points at the same commit as in the source repository
# apply ONE mutation below, commit it with -c user.name=drill -c user.email=drill@invalid, then:
ADP_EVIDENCE_STRICT=1 PYTHONPATH=src:tests/adp python3 -c '<direct guard call of S-3>'
```

| # | Mutation | Expected codes (at least) |
| --- | --- | --- |
| N-1 | Append one byte to a registered Phase 1.1 `.md` | `PHASE11_MODIFIED` |
| N-2 | Same edit and also update its blob in the ledger | `PHASE11_MODIFIED` gone, `LEDGER_ENTRY_CHANGED` (HEAD, base ref, history) and `LEDGER_REGISTRATION_CHANGED`, or `LEDGER_REGISTRATION_INVALID` because the computed tree differs |
| N-3 | Delete a registered Phase 1.1 `.png` | `PHASE11_MISSING`, and in strict mode `P11_BASE_MISMATCH` |
| N-4 | Delete a file and its ledger entry | `LEDGER_ENTRY_REMOVED` or `LEDGER_REGISTRATION_INVALID`, `P11_BASE_MISMATCH` |
| N-5 | `git mv` a Phase 1.1 file to `docs/evidence/phase-2/wp9/x.json` and add a Phase 2 ledger entry | `PHASE11_MISSING`, `CROSS_PHASE_MOVE` |
| N-6 | `git mv` a Phase 1.1 file into `docs/evidence/phase-1/...` | `PHASE11_MISSING`, `UNEXPECTED_FILE`, `FROZEN_CHANGED_VS_BASE`, `CROSS_PHASE_MOVE` |
| N-7 | `git mv` a Phase 1 file into `docs/evidence/phase-1.1/content-quality-hardening/` and add a Phase 1.1 entry | `PHASE1_MISSING`, `FROZEN_CHANGED_VS_BASE`, `CROSS_PHASE_MOVE` |
| N-8 | `git mv` a Phase 2 file into Phase 1.1 with entries adjusted | `PHASE2_MISSING`, `LEDGER_ENTRY_REMOVED`, `CROSS_PHASE_MOVE` |
| N-9 | Rename inside Phase 1.1 | `PHASE11_MISSING` plus `UNLISTED_PHASE11_FILE` or a ledger change code |
| N-10 | Remove an appended (non-registered) entry from `entries` in a later commit | `LEDGER_ENTRY_REMOVED` (history) |
| N-11 | History rewrite: `git commit --amend` or an interactive-free `git rebase` that drops an entry from every version on the branch, while `origin/main` still has it | `LEDGER_BASE_ENTRY_MISSING` (base tip) |
| N-12 | History rewrite that also moves `refs/remotes/origin/main` in the clone | not detectable from git alone (stated limit, `wp2b-1/design.md` section 4). Registered entries are still caught by `PINNED_P11_REGISTRATION_TREE`; appended entries only if pinned. Record the result as the stated limit, not as a pass |
| N-13 | Untracked `.log` under the Phase 1.1 root (as listed in `artifact-hashes.json`) | `UNLISTED_PHASE11_FILE` (fail closed, decision D-E6) |
| N-14 | `chmod +x` on a registered file and commit it | `MODE_CHANGED` |
| N-15 | Replace a registered file with a symlink to itself in another directory | `SYMLINK_OR_SPECIAL`, `PHASE11_MISSING` |
| N-16 | Shallow clone (`git clone --depth 1 file://...`) | strict: `STRICT_SHALLOW_REPOSITORY`; non-strict: LIMITED, `ci_acceptable` False |
| N-17 | Delete `refs/remotes/origin/main` in the clone | strict: `STRICT_BASE_REF_MISSING` |
| N-18 | Phase 0/1 regression: one-byte edit of a manifest-listed file, an addition under each of the 12 legacy prefixes | existing codes (`PHASE1_MODIFIED`, `UNEXPECTED_FILE`, `FROZEN_CHANGED_VS_BASE`), unchanged from today |
| N-19 | Conflicting merge: two branches add the same new Phase 1.1 path with different content; resolve with `scripts/evidence_ledger_merge.py` | the tool exits 1 and writes nothing; a hand resolution that picks one side gives `LEDGER_ENTRY_CHANGED` on the edge from the other parent |
| N-20 | Clean control: no mutation | `violations == []`, `ci_acceptable` |

Every case must fail closed (or pass, for N-20). A case that passes unexpectedly blocks acceptance.

## 7. AI-DLC golden

| # | Test | Expected | Trial |
| --- | --- | --- | --- |
| A-1 | `test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged` | 34 ids, URLs, canonical keys and hashes unchanged | passed on trial C (VERIFIED) |
| A-2 | `test_adp_wp71_identity.py::test_aidlc_34_records_unchanged_by_wp71` | same golden, and no Kiro id in the `aidlc-` namespace | passed (VERIFIED) |
| A-3 | `test_adp_wp5_analysis.py::test_aidlc_golden_bundle_and_record_output_identical` | `AIDLC_BUNDLE_SHA`, `AIDLC_RECORD_SHA` unchanged | passed (VERIFIED) |
| A-4 | `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | passes with the reviewed pins of step 7 (both files) | failed on trial C (expected, row 6) |
| A-5 | `test_adp_wp5_analysis.py::test_importing_and_running_kiro_analysis_does_not_change_aidlc_constants` | passes | passed (VERIFIED) |
| A-6 | `git diff origin/main HEAD -- data docs/approvals packages sources.json` | empty, except changes the integration explicitly reviews | trial: only `build.yml` (`fetch-depth`) differed in the wider set (VERIFIED) |

## 8. GitHub Adapter E2E (owned by another engineer)

Placeholder. Scope, cases and expected results are defined in `real-transport-design.md` section 7 ("GitHub Adapter end-to-end connection plan", in particular 7.8 "Tests to add") and in the status items of `wp8-readiness-checklist.md`. This plan only requires that those tests run inside the section 2 full suite on the integration branch and that their results go into the section 10 acceptance record. Status here: NOT_EXECUTED.

## 9. Quality Gate REVIEW publication refusal (owned by another engineer)

Placeholder. The rule (`GATE_REVIEW_REFUSED`) and its verification plan are in `real-transport-design.md` section 8 ("Quality Gate REVIEW", 8.2 rule, 8.3 verification plan) and in `wp8-readiness-checklist.md`. This plan requires the same as in section 8. Status here: NOT_EXECUTED.

## 10. CI jobs and acceptance criteria

CI (`.github/workflows/build.yml`, on `push` and `pull_request`, `contents: read`, VERIFIED):

- `python`: `actions/checkout@v6` with `fetch-depth: 0`, Python 3.11, `python3 -m pytest -q`. Strict mode is on through `GITHUB_ACTIONS=true`.
- `site`: Node 22, `npm ci`, `npm run build`, `npx astro check`, `npm test`.
- `deploy-pages.yml` and `deploy-preview-pages.yml` are `workflow_dispatch` only and must not be triggered for this integration.

Skips in the CI `python` job: UNKNOWN (that job does not install `site/node_modules`, so `test_preview_artifact.py` probably skips there, INFERENCE). Compare with the CI log of `c22d28e`.

Acceptance criteria (all required):

1. Section 2: 0 failed, only the known skips, count as expected, clean tree afterwards.
2. Section 3: strict guard `ci_acceptable` locally (S-1 to S-5) and in CI.
3. Section 4: W-1 to W-5 as expected; W-6 run or explicitly deferred by the Architect.
4. Section 5: B-1 to B-7 executed with results stored, or the Owner explicitly accepts NOT_EXECUTED with a reason.
5. Section 6: N-1 to N-20 as expected, with logs.
6. Section 7: A-1 to A-6 as expected.
7. Sections 8 and 9: as accepted by their owner.
8. CI `python` and `site` success on the integration head (and on the PR merge ref if a PR exists).
9. Evidence: all logs and summaries stored under `docs/evidence/phase-2/<wp>/` with Phase 2 ledger entries. Phase 1.1 evidence is not used for Phase 2 results.
10. `git diff --check origin/main...HEAD` is clean.

## 11. Independent review scope

The reviewer did not write steps 5 to 8 and reviews:

1. The merge commit of step 5: no change beyond `main`, and the conflict resolved to the Phase 2 side.
2. The guard diff against `evidence-governance-design.md`: every new incomplete condition maps to a `STRICT_*` code, no exclusion list, Phase 0/1 code paths and pins untouched, `PHASE1_PREFIXES` unchanged.
3. The Phase 1.1 ledger: recomputed independently from `M1` with plain git (`evidence-governance-design.md` 5.3 step 5), with `T11` equal to the acceptance record.
4. The audit test skip lines: present in both loops and nowhere else.
5. The prompt pin update: both hashes and the semantic checklist of `prompt-contract-migration.md`.
6. The script audit update: classes, the narrowed `FROZEN` pattern and the `_wp9` rule, per `script-classification.md`.
7. The logs of sections 2 to 7, and that the counts match.
8. That no test was weakened: no new skip, no `xfail`, no removed assertion, no loosened expected value without a reviewed reason (compare the test diff against `origin/main` and `P2_HEAD`).

Verdict: APPROVED or NEEDS_CHANGES, stored as Phase 2 evidence with a ledger entry.
