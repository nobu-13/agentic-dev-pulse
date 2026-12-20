# XR-1 cross-cutting review

Scope: WP2 to WP7 as committed on feat/phase2-kiro-information-pipeline (HEAD before this review 64a20e5, review fixes in 0985c3d). Synthetic fixtures only. This document is a self-check by the implementing agent plus the evidence listed below. The per-WP independent review files (outside the repository, in the task directory) cover WP2 to WP7 up to their fix rounds. The changes made in XR-1 itself (commit 0985c3d and the evidence commit) were reviewed once by the independent XR-1 review v1 (file `2026-xr1-review-v1.md` in the task directory, HEAD 026dca5). Its verdict is **NEEDS_CHANGES** (three Major, seven Minor). The fixes listed under "XR-1 v1 review and fixes" below were made after that review and have NO independent review yet. XR-1 v2 (a re-review of the fixes) is performed by the orchestrator next. Neither review is a human or architect approval.

This review does not state that the whole system is safe. Unconnected paths and unexecuted checks are listed in the last two sections.

## Results per focus item

| # | Item | Result | Basis |
| --- | --- | --- | --- |
| 1 | Permission Gate wired into all paths | PARTIAL | Every request path in `src/adp/kiro_*.py` calls `kiro_feed.acquire` (permission gate ACQUIRE) before the injected transport: `FeedAdapter.fetch`, `HtmlAdapter.fetch`, `github_entries`, `kiro_backfill._fetch_page` (once per request). Mutants that remove these calls are killed (M22, M24). After the XR-1 v1 fixes: `kiro_analysis.build_input` requires PROCESS, `kiro_view.build_view` requires PROCESS, PUBLISH and REDISTRIBUTE, `kiro_analysis.render` requires REDISTRIBUTE (all take a `registry` argument, `None` means the repository `sources.json` and is refused for every Kiro source). `kiro_scope.REQUIRED_STAGES` (ACQUIRE, PROCESS, PUBLISH) is unchanged. Before the fixes `kiro_analysis` and `kiro_view` did not call the gate and REDISTRIBUTE was called nowhere. No run-time caller of any of this exists yet (no CLI, no scheduler). |
| 2 | Gate bypass | NO BYPASS FOUND by grep and tests | No `urlopen`, `http.client`, `requests` or `socket` import in `src/adp/kiro_*.py` or `permission_gate.py`. All transports are injected, `run_backfill` refuses a transport without `simulated = True`. XR-1 v1 found that `validate_declaration`, `evaluate_scope` and `run_gate_scoped` accepted a public `permit=` callable that replaced the gate (a bypass seam). It is removed; tests now set the module private `kiro_scope._TEST_PERMIT_HOOK` with monkeypatch. The legacy `registry.check_stage` is a separate older path; it was not changed and does not guard Phase 2 code. The risk that a future caller passes its own real transport to `FeedAdapter` is not technically prevented there (only backfill checks `simulated`). |
| 3 | Source Registry consistency | OK | All 10 Kiro entries have `enabled: false` (an earlier version of this document said 9, which was wrong; `sources.json` has 10 `kiro-*` entries). The three crew entries (git-tags, release-meta, git-files) carry agent-proposed GRANTED states (text says "Not verified by a human") but have no `permission_evidence`, so the new gate denies them. `sources.json` has no diff against bb2325c. |
| 4 | Adapter boundary | OK | Adapters take bytes from an injected transport and return `Entry` objects. They do not write files or state. |
| 5 | Deduplication | OK with limits | D1..D22 pass. Mutation testing found two gaps (outcome of PRODUCT_DIFFERS and cross-source GUID rule); both are now pinned. Known Minor items in remaining-work.md (record ids depend on input order, collision suffix, plain-text hash ignores markup-only edits). |
| 6 | Evidence integrity | OK | Strict guard tests 177 passed. Phase 0/1 and `data/` have no diff against origin/main. New evidence is under `docs/evidence/phase-2/wp9/` with ledger entries appended. The directory name `wp9` was chosen because the guard requires `wp[0-9]+[a-z]?(-[0-9]+)?`. |
| 7 | Manifest consistency | OK for synthetic input | WP4 inventory and `kiro-input-manifest` schema agree in tests. The inventory format has no schema file (Minor). |
| 8 | Fact / Insight separation | OK with limits | Validator requires verbatim anchors for SOURCE_FACT and a basis for interpretation. Availability cue lists are a blocklist; XR-1 added cues (pre-GA, deprecated, removed, retired, discontinued, sunset, unclear, whether, question marks). Scoped claims ("GA only for enterprise") still pass as package-level GA (documented, Minor). The agents are stubs; no model output has been validated. |
| 9 | Prompt injection | OK for tested patterns | Injection flags on source text and on anchors, surfaced to reviewers. Detection is pattern based and cannot catch novel phrasing. No real model was run. |
| 10 | Japanese / English consistency | PARTIAL | Views carry JA and EN text with matching ids and the schema requires both. Quality of the Japanese wording was not reviewed by a native speaker. |
| 11 | Quality Gate | OK | `src/adp/gate.py` is not edited. `run_gate_scoped` waives only the partial-coverage findings when a declaration is approved; the waiver is blocked when records are undated (fail closed, Minor). |
| 12 | Backfill control | OK for simulated runs | Budget, per-session limit, checkpoint, resume, 403/429 stop with human acknowledgement. Never run against a real source. XR-1 fixed an uncaught OverflowError/ValueError for odd `Retry-After` values. |
| 13 | AI-DLC compatibility | OK | AI-DLC golden hash pinned in tests and unchanged; the AI-DLC pages are byte-identical in the site test; `agentic`, `analysis`, `dual` modules untouched. |
| 14 | Phase 1.1 conflict | UNKNOWN to LOW | No Phase 1.1 branch or PR exists on origin at re-check. origin/main is still e2aea21 and is an ancestor of HEAD, so a merge would be a fast-forward. Shared files changed (all additive): `src/adp/registry.py`, `schemas/sources.schema.json`, `tests/adp/test_adp_extensibility.py`, `site/src/config/display-names.ts`, `docs/evidence/phase-2/ledger.json`. Tests were not re-run on a merge with a newer main because main did not move. |
| 15 | UI display and public contract | PARTIAL | `adp-kiro-view/v1` is validated in TS and Python; Kiro route is built only when `ADP_KIRO_VIEW` is set; a SYNTHETIC view is refused in an official build; a REAL view is always refused. Browser check NOT_EXECUTED. Automated accessibility checks not done. |
| 16 | Production impact | NONE EXPECTED | No change under `data/`, no workflow change in this run, no Kiro route in the default build. CI has not run on the new commits. |

## Cross-cutting checks run in XR-1

- Gate wiring grep over `src/adp/kiro_*.py` and `permission_gate.py` (see item 1 and 2).
- Registry check: every Kiro source disabled (item 3).
- `git diff --stat origin/main -- docs/evidence/phase-0 docs/evidence/phase-1 data` is empty.
- `git fetch origin` (read only): heads match the FEAT-001 record in `execution-plan.md`.
- Full pytest: 2398 passed, 1 skipped, 789 subtests passed. Strict guard tests: 177 passed. Site: build succeeded, `astro check` 0/0/0, vitest 403 passed.
- Mutation testing (below).

## Mutation testing

Method: 24 hand-written mutants, each applied to a copy of the repository outside the work tree (the repository `src` was never edited for a mutant). Each mutant removes or flips one guard. Tests per mutant were limited to the relevant test files and run with `-x`.

| Module | Mutants | Killed first run | Killed after new tests |
| --- | --- | --- | --- |
| permission_gate | 8 (disabled source, eligibility, reeval date, revoked_at, scope, expiry, missing evidence, robots) | 8 | 8 |
| kiro_dedupe | 4 (GUID_AND_URL outcome, URL_REUSE outcome, PRODUCT_DIFFERS outcome, cross-source GUID rule) | 2 | 4 |
| kiro_scope | 2 (BLOCK verdict, required stages) | 2 | 2 |
| kiro_analysis | 4 (quote in source, quote limit, quote budget, negation cue) | 4 | 4 |
| kiro_backfill | 5 (simulated transport, total budget, 403 stop, acquire call, URL in registry) | 5 | 5 |
| kiro_feed | 1 (acquire call in FeedAdapter) | 1 | 1 |
| Total | 24 | 22 | 24 |

Survivors on the first run: M11 (`PRODUCT_DIFFERS` returned SAME with the same reason code; the test checked only the reason) and M12 (the cross-source GUID branch ran for different GUIDs). A test was added and both mutants were killed. After the new tests only M11 and M12 were re-run; the other 22 were not re-run because no test they depend on was changed.

Limits: 24 mutants is a small sample of hand-picked guard flips. It is not a mutation score. `kiro_view`, `kiro_division`, `kiro_pinning`, `kiro_html`, `kiro_run_state` and the site code were not mutated. The 1 equivalent-mutant question was not analysed beyond the two survivors above.

## Findings and fixes

| Severity | Finding | Action |
| --- | --- | --- |
| Major | None found by the XR-1 author's own self-check (this table). The independent XR-1 v1 review found three Major issues, listed below. | See the next rows |
| Major (XR-1 v1) | REDISTRIBUTE was called nowhere, yet the view republishes verbatim anchor quotes | Fixed: `kiro_view.build_view` and `kiro_analysis.render` refuse unless REDISTRIBUTE is PERMITTED (quotes are not withheld, the item is refused). Regression tests in `tests/adp/test_adp_xr1_fixes.py` |
| Major (XR-1 v1) | PROCESS and PUBLISH not enforced at `kiro_analysis` and `kiro_view` (previously listed here as Open) | Fixed: `build_input` (PROCESS), `build_view` (PROCESS, PUBLISH, REDISTRIBUTE), `registry` argument required. Regression tests added |
| Major (XR-1 v1) | Public `permit=` override on `validate_declaration`, `evaluate_scope`, `run_gate_scoped` | Fixed: parameter removed; module private test hook `_TEST_PERMIT_HOOK`. Tests check the signatures and that only `kiro_scope.py` mentions the hook |
| Minor (XR-1 v1) | A huge `Retry-After` was parsed as "no constraint" (fail open) | Fixed: an overflowing numeric or date value now refuses acknowledgement (`ACK_TOO_EARLY`). A value that is not a delay at all (for example `garbage`) still means same-UTC-day rule only |
| Minor (XR-1 v1) | Docs said 9 Kiro registry entries; there are 10 | Corrected here, in `FINAL_REPORT_JA.md`. The evidence file `xr1-cross-cutting-verification.json` also says 9 and cannot be edited; `wp9/xr1-v1-fixes-r2.json` states 10 |
| Minor (XR-1 v1) | "No Major" claim conflicted with an open Major; WP7 listed as both complete and partial | Reworded here; `FINAL_REPORT_JA.md` section 1 now lists WP7 once (partial) |
| Minor (XR-1 v1) | Backfill budget self-attested, no delay floor or ceilings | Partly fixed: floors and ceilings (`kiro_backfill.BUDGET_LIMITS`), date order, `approved_on` not in the future. Still open: approval is a self-attested name and `terms_ref`, not linked to a gate-verified approval record |
| Minor (XR-1 v1) | Adapters accept any transport | Not fixed, justified: needs a decision on how real transports are approved, which belongs to WP8 (see remaining-work.md) |
| Minor | `Retry-After` huge or non-ASCII digits raised OverflowError/ValueError in `acknowledge_block` | Fixed in `kiro_backfill._retry_after_until`, regression test added |
| Minor | Availability blocklist missed pre-GA, deprecated, removed, retired, questions | Cues added in `kiro_analysis.NEGATION_RE`, tests added (fail on the old code) |
| Minor | `approved_content_delta` filed as class A in the WP6 script audit although it reads `--out` from `sys.argv` | Corrected in `script-audit-r2.md` (A 18, B 14), test added. The WP6 evidence file `verification-summary-r2.*` still says 19/13; evidence is append only and was not edited |
| Minor | WP7 synthetic marker check was case-sensitive and two levels deep; symlink to a forbidden directory not refused | Fixed in `site/src/lib/product-view.ts`, tests added |
| Minor | Two dedupe mutation survivors | Tests added |
| Open | Other Minor items | remaining-work.md |

## Not connected, not verified

- No run-time entry point connects the gate, adapters, backfill, analysis and view. They are tested as modules with injected fakes.
- No real source access, no real model call, no real Kiro content. All Kiro behaviour is untested against real data shapes.
- Browser rendering of the Kiro page, accessibility and Japanese wording quality are unchecked.
- CI for the new commits has not run.
- Integration with a main newer than e2aea21 could not be verified because none exists.

## XR-1 v1 review and fixes

- Independent review XR-1 v1 of HEAD 026dca5: verdict **NEEDS_CHANGES**. No Critical issue. The ACQUIRE gate was found wired on every request path.
- Fixes (source and tests) are in the commit that follows 026dca5. New evidence is `docs/evidence/phase-2/wp9/xr1-v1-fixes-r2.json` and `.md` with ledger entries appended. Earlier evidence files were not edited.
- The fixes have not been independently reviewed. XR-1 v2 is performed by the orchestrator next. Until then the XR-1 status is NEEDS_CHANGES with fixes pending re-review.
- Signature changes: `kiro_analysis.build_input(bundle_id, sources, registry, now=None)`, `render(doc, lang, registry, now=None)`, `check_consistency(doc, registry, now=None)`, `kiro_view.build_view(evaluation, decl, entries, registry, synthetic=True, now=None)`. The committed synthetic view fixture is unchanged and is built with an in-test registry (`tests/adp/kiro_synth_registry.py`) that has PERMITTED evidence for made-up source ids.
- Test totals after the fixes: 2424 passed, 1 skipped, 789 subtests passed. Strict guard tests 177 passed (before the new evidence files were added; re-run result in the evidence file). Site files were not changed, so the site build and vitest were not re-run for this change.
