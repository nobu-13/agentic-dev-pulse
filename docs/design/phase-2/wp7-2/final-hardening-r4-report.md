# WP7.2 final hardening, Tracks E, F, G report (FEAT-005)

Status labels: PASS / FAIL / NOT_EXECUTED. Synthetic and local only. H-1 UNAPPROVED. WP8 NOT_APPROVED. PR #18 Draft. Nothing here is a formal integration approval.

## Track E: I-1 guard evaluation

The fix keeps the I-1 AST test (`test_revision_compat_has_no_phase11_contract_dependency_and_cannot_write_files`) and does not return to a file-nonexistence test. Conditional approval, with these findings:

| Question | Result |
|---|---|
| Does the AST guard check the intended dependency ban? | Yes for `kiro_revision_compat.py`: no import of `revision_contract`, no subprocess/shutil/os/pathlib/tempfile/io import, no write-like call. |
| Bypass by dynamic import or code execution | The old test did NOT catch `importlib.import_module("adp.revision_" + "contract")`, `__import__`, `exec`, `eval`, `getattr(__builtins__, ...)`, or the string `"revision_contract"`. `tests/adp/test_adp_wp72_i1_guard.py` adds a stricter scan (`violations()`), with 12 negative controls that show each of these is flagged. The existing test is unchanged. |
| Helper in another module | Not seen by any single-module scan. The compat module imports `kiro_analysis` and `util`, which use `os` and `Path`. A closure test requires that no module reachable from the compat module imports `revision_contract`, uses `__import__`/`exec`/`eval`/`compile` or names the contract. One reviewed exception: `schema.py` uses `importlib.util` with a fixed module-constant path (allow-listed by name; any other dynamic import in the closure fails). |
| Phase 1.1 files unchanged during synthetic execution | Dynamic tests: (1) `classify_revision`, `verify_reanalysis_record` and `phase11_compat` run with cwd in a sentinel tree that mimics `src/adp/revision_contract.py` and `docs/ops/phase-1.1-revision-candidates/`; every file open for writing and every path-changing `os` call is recorded and must be empty; tree hash of the sentinel and of `src`, `schemas`, `scripts`, `data/site-data`, `docs/ops`, `docs/evidence/phase-2` in the repository is identical before and after. (2) The same for a complete `run_dry` run: every recorded write must be below its output directory. (3) The Phase 1.1 contract module set in `sys.modules` is the same before and after (compared as a set, because in a merged tree other tests import it). |
| Does static analysis prove the write prohibition? | No, and it is not claimed. Static scans cannot see computed names, other modules, or code added later. The dynamic tests show that these runs wrote nothing outside their output directory; they do not show that no input could make code write. |

Mutation evidence for Track E: 6 I-1 mutations in harness r4 are KILLED (importlib, `__import__`, exec, transitive contract import, stray write, sentinel write).

## Track F: final regression (formal branch, HEAD after FEAT-005 tests)

| Check | Result |
|---|---|
| Python full (`pytest -q -p no:cacheprovider`, includes synthetic E2E) | PASS: 3688 passed, 1 skipped (`test_adp_backfill_wp6_evidence.py:76`), 789 subtests |
| Strict Evidence Guard | PASS: 95 passed |
| Site Vitest | PASS: 29 files, 499 tests |
| Astro Check | PASS: 90 files, 0 errors, 0 warnings, 0 hints |
| Build | PASS: 19 pages |
| `publish-check` | PASS |
| `approval-check` (committed comment evidence; `--live` needs network) | PASS |
| Isolated Python and Site | PASS, see below |
| Browser (WP7.1 harness reused) | PASS, see below |
| Official build contract (`scripts/approved_content_build_verify.py`, offline) | PASS: prod-fake-id and prod-no-id builds exit 0, all listed checks True. The script rewrites `docs/evidence/phase-1/approved-content-registration/production-build-results.json` (timestamps); that Phase 1 file was restored with `git checkout` and is unchanged. |
| `scripts/final_publication_verify.py --check` (offline) | PASS: "offline result unchanged; complete: True" |
| 68 URL | Local route verification only. 68 is 34 approved records x 2 languages: in the production-equivalent build (`site/dist-test/prod-fake-id`) 34 `updates/<id>/` and 34 `ja/updates/<id>/` pages exist (68), plus the 2 index pages (70 total with `updates` indexes). NOT_EXECUTED: any live check of the published URLs (real network forbidden). There is no 68-URL script. |
| GA4 real tag delivery | NOT_EXECUTED (no external access) |
| macOS, Windows, CI run, Safari/Firefox | NOT_EXECUTED (not available) |

### Browser acceptance (reuse of the WP7.1 harness)

The harness (`site/tests/browser/kiro-harness-build.mjs`) was reused unchanged: it embeds the built Kiro pages in one code file served through `page.route` in the remote Playwright Chromium. Variants ready, empty, degraded, long, in EN and JA at 1440, 768 and 375: **461 checks, 461 passed, 0 failed, 0 external requests, 0 missing same-origin files** (same total as WP7.1 run 3). The checks include lang, one h1, heading order, one main, no overflow or clipping, contrast at least 4.5:1, filter by Tab, Enter and Space, focus indicator, source attribution, scope and coverage sentences, empty state, no-JS fallback and the language switch. The acceptance run does not embed fonts (7 console errors are font 404s). Japanese rendering was checked in a separate run (`navigate --fonts`, ja/kiro/ at 375): 28 font faces loaded from `Inter Variable` and `Noto Sans JP Variable`, `document.fonts.check` true, five CJK characters at 20 px measure 100 px with the site font and 60 px with the generic fallback, and the screenshot shows real glyphs. Evidence: `docs/evidence/phase-2/wp7-2/feat007-browser-acceptance-r4.json` (the screenshot itself is not stored because the evidence guard allows no image files; its SHA-256 `8266d5d9371bf021885ead5f43bd9031a64db0079dad97818908bb6f33ba0874` is recorded). Limits: Chromium only; fonts were inlined as data URLs by the harness, not delivered by a real web server.

### Isolated integration

Detached worktree under /tmp of the Phase 2 HEAD `2c6a67a`, merged with `cdfc918f` (still the head of `origin/feat/phase1.1-content-quality-hardening`; one conflict in `tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side). The r2 patch (SHA-256 `92e8be49...983c`, 10 files) was read with `git show`; `git apply --check` failed on the Phase 2 tree alone (`test_adp_semantic_claim.py` exists only in Phase 1.1, as before) and passed on the merge, then it was applied. The r2 patch still applies, so no new patch was generated. Results: Python 4214 passed, 0 failed, 1 skipped, 789 subtests; guards 122 passed; Vitest 41 files 685 tests; Astro Check 0 errors; build 19 pages; publish-check and approval-check PASS; 34 data files unchanged. The first isolated run found 2 failures in the new I-1 dynamic tests (`sys.modules` assertion invalid in a merged tree); fixed in `2c6a67a` and the run repeated. The worktree was removed and pruned. Evidence: `feat007-isolated-integration-r4-evidence.json`.

## Track G: mutation harness r4

`kiro_mutation_check_r4.py.txt`: 84 mutations (45 r3 re-run + 39 new for the pre-Request budget check, Revision verification Pipeline wiring, mandatory reanalysis Artifact, Artifact Hash recomputation, Availability contradiction rejection, Preview suppression on no-update, and I-1), 84 KILLED. The first run found 4 survivors and 1 stale text; the survivors were closed by `tests/adp/test_adp_wp72_hardening_r4.py`. The old harness gives 17 KILLED and 2 NOT_APPLIED; old 19/19 is not claimed. Mapping: `mutation-mapping-r4.md`. Results: `feat007-mutation-r4-results.json`.
