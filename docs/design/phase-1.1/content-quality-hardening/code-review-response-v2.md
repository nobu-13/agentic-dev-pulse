# Code review response v2

Review file: `.agents/tasks/task-phase1-1-content-quality-hardening/2026-12-12-221603-review.md` (verdict NEEDS_CHANGES, 5 issues). Program restrictions kept: Publication Gate and approval-check not changed, no edit to approved records, the approval registry or past evidence, no `HUMAN_APPROVED`, no push, no GA admin change.

| # | Issue | Decision |
|---|---|---|
| 1 | Search state lost on history navigation | FIXED. Term kept in `history.state`, restored on `popstate` |
| 2 | `q` wiring tested only by source substring | FIXED. Real-browser Playwright script added |
| 3 | Privacy benefit of the `q` removal unverified | FIXED by measurement, wording corrected |
| 4 | Report-only quality test cannot fail on findings | PARTLY FIXED, rest JUSTIFIED. Test is not enforcement and says so |
| 5 | Unrelated version sort in the diff | JUSTIFIED as a WP7 requirement |

## 1. Search state on history navigation

`UpdatesPage.astro` now stores `{ q }` as the state object of each history entry when the build has a GA ID (`pushState`, `replaceState`), and the `popstate` handler restores `q` from `event.state` after parsing the address. The address still never contains `q`. Typing replaces the state of the current entry so the term follows the entry. The Back/forward cost no longer exists; reload, sharing and the EN/JA switch still lose the term (R47). Without an ID nothing changes (state is `null`).

## 2. Browser test

`site/tests/browser/search-history.playwright.mjs` (Chrome 151 headless, Playwright linked into `site/node_modules`, all external traffic blocked, Google hosts stubbed with a replay stub that is not Google's tag). It builds against the dummy ID `G-TEST000000` with the official flags, loads `/updates/?q=<synthetic>`, asserts the address is stripped, types a synthetic term, checks no `q` is written, changes the sort (push), then Back and Forward, and asserts the search box and the result list are restored. It also asserts that no captured request (URL, `dl`, `dr`, Referer) contains a synthetic term. Result: 16 passed. On the previous code (built separately) 3 checks fail, which shows the test detects the regression. Evidence in `docs/evidence/phase-1.1/content-quality-hardening/analytics/search-history*.{log,json}`. The script is not run by Vitest or CI (needs a browser); `query.test.ts` keeps source checks for the new state wiring only as a guard against deletion and says where behavior is tested.

## 3. Privacy claim

Measured, not assumed. The script records the time of the `replaceState` that removes an incoming `?q=` and the start time of the tag script request, and the page address when the request was issued. In the recorded run the strip came 1.1 ms before the request and the address had no `q`. That is one run with a local server and no mechanism enforces the order, so the claim "before a consented tag script can finish loading" was removed from `analytics-privacy-report.md` section 6 (the same wording in v1 issue 4 is superseded by this section) and replaced by the measurement with its limits. Real Google traffic stays NOT_EXECUTED.

## 4. Report-only quality test

Not turned into enforcement: wiring `PHASE11_RULES` into the Gate changes the pinned `CONTENT_RULES` fingerprint and verdicts of approved records, which the restrictions forbid and which is a human decision. The test now asserts what it can: the candidate list and count come from `article-revision-manifest.json` (no hard-coded 34), every candidate is processed, every finding code is a known rule and severity, and the findings are written to `docs/evidence/phase-1.1/content-quality-hardening/phase11-report-only-findings.json` (deterministic, no timestamp). Finding counts are recorded, not asserted, so an adversarial finding cannot fail CI by design. The first evidence file shows real findings: 7 BLOCK `MISSING_LANGUAGE_FIELD` and 1 REVIEW `AWS_IMPACT_CLASS_MISMATCH` over 34 candidates. They are disclosed in `remaining-risks.md` R7 and left for the human decision; candidates were not changed. The test is not cited as enforcement anywhere.

## 5. Version sort

The `version` and `version-asc` sort keys are kept. WP7 (UI hardening) of the Phase 1.1 task specification (not quoted elsewhere in the repository) says to add an explicit version-order choice where needed ("必要に応じて明示的なVersion順の選択肢を追加する"), and the list is otherwise date-ordered, which mixes versions published on the same day. It is a template-level change like the others, so it belongs to the human template-change package; the human review package README now lists the sort option under template-level changes.

## Verification

See "Round 7 v2" in `docs/evidence/phase-1.1/content-quality-hardening/regression-results.md` and `browser-acceptance.md`. `artifact-hashes.json` was regenerated with `scripts/phase1_1_artifact_hashes.py write`.
