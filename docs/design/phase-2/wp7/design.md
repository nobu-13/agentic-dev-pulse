# WP7 design: Kiro UI and publication contract

Status: IMPLEMENTED_PENDING_REVIEW. Inputs: `docs/design/phase-2/wp1/ui-design.md`, `wp1-1/completeness-design.md` section 5, WP4 `kiro_scope.public_statement`, WP5 `kiro_analysis` documents.

## Decisions

1. **Separate display view, not site-data.** The Kiro page reads one JSON file `adp-kiro-view/v1` (`schemas/kiro-view.schema.json`), named by the build variable `ADP_KIRO_VIEW`. The AI-DLC `adp-site-data/v1` contract, `data/site-data` and the site loader are not changed (additive only).
2. **No view, no page.** Without `ADP_KIRO_VIEW` the route `/kiro/` and `/ja/kiro/` is not built at all (`getStaticPaths` returns an empty list). Production has no view, so the production build is byte-identical to before (tested). This implements "no empty Kiro page" and "do not display as if Kiro information had been acquired".
3. **Fail closed.** `kiroViewProblems` returns stable problem codes. Any problem renders only an error state (no items, no filter, no coverage). A view with items but no declared-scope statement gives `KIRO_SCOPE_STATEMENT_MISSING`. The statement must carry the sentence "This list is not a complete record of Kiro changes." (`KIRO_SCOPE_SENTENCE_MISSING`).
4. **Synthetic stays out of production.** A `SYNTHETIC` view needs `ADP_PREVIEW_DEPLOY=1`; otherwise `KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD`. The earlier `ADP_KIRO_ALLOW_SYNTHETIC` flag was removed. Even in a preview build the label is cross-checked (`kiroSyntheticProblems`): every source URL host must be `example.invalid` and no publication or review marker (`human_review`, `review_status`, `published`, `approved`) may be present. A `REAL` view is refused (`KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION`) until a human approves publication (WP8). A view path under `data/site-data`, `data/updates` or `docs/evidence` is refused. A supplied view that is not publishable makes `astro build` fail (non-zero), so no error page is published. The synthetic fixture lives in `site/tests/fixtures/kiro-synthetic/view.json`; a Python test pins it to `adp.kiro_view.build_view`.
5. **Empty state.** A valid view with zero items shows "Nothing has been published for Kiro" and no product or coverage list.
6. **Fact and insight.** SOURCE_FACT statements (with evidence quotes and anchor links) are in a facts section. TECHNICAL_INTERPRETATION and ORIGINAL_INSIGHT are in a separate, bordered section labelled AI, unofficial. UNKNOWN statements are shown as "not stated in the source".
7. **Coverage.** Per product status COVERED, NOT_COVERED, UNSUPPORTED_DECLARED, UNKNOWN. `whole_product_coverage` must be false and the page says coverage is not whole-product. A declared unsupported item shown as COVERED fails validation.
8. **Division filter.** Buttons are revealed by script (without JavaScript all items are shown with division badges). A division without items shows its status ("not covered", "unsupported", "unknown"), never a bare "none".
9. **JA and EN.** `/kiro/` and `/ja/kiro/`, with the existing language switch. All texts come from the view (en and ja) or `product-view-i18n.ts`. Full source text is never translated.
10. **Accessibility and responsive.** Landmarks and headings per article, `role=alert` for errors, `role=status` for empty and filter notes, `aria-pressed` on filter buttons, `time` elements, a mobile rule for the filter. Browser checks are in the evidence file.

## Existing site rule

`site/tests/package.test.ts` forbids the literal `kiro` in site code (comments excepted). Site code therefore uses neutral names (`product-view`, `data-pv-*`, `pv-*` classes). The literal route segment and schema id are in `config/display-names.ts`, which that test allows. No existing test was edited.

## Navigation and analytics

`layouts/Base.astro`, navigation and analytics are unchanged. The Kiro page has no sidebar entry yet (a link is a publication decision for WP8). It is `noindex`. `pageTypeOf` maps it to `other`; adding an analytics page type is out of scope.

## Python side (additive)

`src/adp/kiro_view.py` `build_view(evaluation, decl, entries)` validates each analysis with `kiro_analysis.validate_analysis`, refuses items without a valid `PARTIAL_SCOPE_DECLARED` declaration, builds `public_statement`, and validates against the schema. It only emits synthetic views.
