# WP7 review response (round 1)

Review: `2026-wp7-review-v1.md` (verdict APPROVED, 1 Major, 5 Minor). Base commit c7ba8aa.

| # | Issue | Decision | Change |
|---|---|---|---|
| 1 | Self-asserted SYNTHETIC label (Major) | Fixed | `kiroSyntheticProblems` in `site/src/lib/product-view.ts`. In a preview build every item source URL must be on `example.invalid` (exact hostname), and the view and each item must carry none of `human_review`, `review_status`, `published`, `approved`, `approved_by`, `publication_approved`. View paths under `docs/evidence`, `data/site-data` and `data/updates` are refused (`KIRO_VIEW_UNDER_PRODUCTION_DATA`). Regression tests in `site/tests/kiro-page.test.ts`: a real-host view labelled SYNTHETIC fails in unit and in a real `astro build`; with the check removed those tests fail. |
| 2 | `ADP_KIRO_ALLOW_SYNTHETIC` escape hatch (Minor) | Fixed by removal | The flag is gone. A SYNTHETIC view needs `ADP_PREVIEW_DEPLOY=1`. A test sets the old flag and confirms it no longer has an effect. Site tests now build with the synthetic preview data set and `ADP_PREVIEW_DEPLOY=1`. |
| 3 | Incomplete field validation (Minor) | Fixed | TS validates `availability`, `published_date`, `declared_at`, `valid_until`, `approved_scope[]` (division, source_id, window dates, basis), `declared_unsupported[].review_date`, statement `id` and its uniqueness, anchor-id charset and uniqueness, and `update_id` charset `[A-Za-z0-9._-]`. `schemas/kiro-view.schema.json` now types the nested objects, so the Python builder rejects the same malformed values (parametrized test in `tests/adp/test_adp_wp7_view.py`). |
| 4 | Invalid view builds with exit 0 (Minor) | Fixed | `requireKiroView` throws in `getStaticPaths` of both routes when `ADP_KIRO_VIEW` is set and the view is not publishable. `astro build` exits non-zero and no Kiro page is emitted. The error component remains as a defensive fallback. Build tests assert non-zero status, the problem code in the log, and no `kiro/index.html`. |
| 5 | Dead `data-pv-filter-empty` (Minor) | Fixed | Element removed. Per-division notes (`data-pv-filter-note`) are unchanged. |
| 6 | Accessibility checks manual only (Minor, possible) | Not fixed | No browser exists in this sandbox and the page is opt-in and absent from production. Contrast of `pv-*` classes and keyboard operation of the filter stay in the open browser check (`docs/ops/ui-browser-check.md`), recorded as NOT_EXECUTED in the WP7 evidence. This is carried as an open item, not claimed done. |

## Verification

See `docs/evidence/phase-2/wp7/verification-summary-r2.{json,md}`. The AI-DLC pages stay byte-identical between a preview build with and without a Kiro view. The default (non-preview) build emits no Kiro route.
