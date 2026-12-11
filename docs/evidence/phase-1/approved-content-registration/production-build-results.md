# WP5 production-equivalent build

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. Machine-readable results: `production-build-results.json` (written by `scripts/approved_content_build_verify.py`).

Environment (VERIFIED, the same as the `build` job of `.github/workflows/deploy-pages.yml`): `ADP_BASE=/agentic-dev-pulse/`, `ADP_SITE_URL=https://nobu-13.github.io`, `ADP_REQUIRE_PUBLISHED=1`, `ADP_SITE_DATA=../data/site-data`, `npm run build`. Two builds into `site/dist-test/` (git-ignored, never uploaded):

- `prod-fake-id`: `PUBLIC_GA_MEASUREMENT_ID=G-FAKETEST01` (fake).
- `prod-no-id`: no measurement ID.

Any measurement ID in the shell is removed first. The real measurement ID reported by the owner was not used, not written to the repository and not sent anywhere. Nothing was deployed.

| Check | prod-fake-id | prod-no-id | Label |
|---|---|---|---|
| `publish-check` before the build | PASSED | PASSED | VERIFIED |
| Build with `ADP_REQUIRE_PUBLISHED=1` | exit 0, 83 HTML pages | exit 0, 83 HTML pages | VERIFIED |
| 34 items, EN and JA detail page each (68) | all present | all present | VERIFIED |
| `<html lang>` en / ja | correct on every page | correct | VERIFIED |
| Preview banner (`data-banner`) | none on any page | none | VERIFIED |
| Tag-only (10): link to the fixed commit of the tag, no `releases/tag/` link, "no GitHub Release exists" / "GitHub Release はありません" | all 10 in EN and JA | same | VERIFIED |
| Metadata-only (7): "No analysis." / "分析なし。" and the official source link | all 7 in EN and JA | same | VERIFIED |
| Evidence links: every `evidence_references[].url` of the 27 analyzed records is a link on its EN and JA page | 54 pages, 0 missing | same | VERIFIED |
| Latest Updates: 34 cards, search box, 4 filters, pager markup | EN and JA | same | VERIFIED (static markup); behavior: `browser-acceptance.md` |
| Review status wording | "Human-approved" / "人間承認済み", not "Published" | same | VERIFIED (sample pages) |
| Privacy Notice | mentions Google Analytics; consent settings control present | mentions Google Analytics as not active; no control | VERIFIED |
| Consent-gated analytics | own-origin `adp-analytics.js`, consent bar on 83 pages, fake ID only | no bundle, no consent bar, no ID | VERIFIED |
| Google URL in static HTML | none | none | VERIFIED |
| Canonical URL `https://nobu-13.github.io/agentic-dev-pulse/<path>` | all 82 pages (404 excluded) | same | VERIFIED |
| Internal links (`href`, `src` under the base) | 0 broken | 0 broken | VERIFIED |
| Sitemap | not generated | not generated | VERIFIED absent. The site has no sitemap integration; adding one is a new feature and out of scope (finding, non-blocking) |

Default build (no `ADP_REQUIRE_PUBLISHED`, default preview data): 19 pages, exit 0 (VERIFIED, `regression-results.md`).
