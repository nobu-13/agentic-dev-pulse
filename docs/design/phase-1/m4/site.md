# M4 site (Astro + TypeScript)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Pages is not enabled. Discussions and giscus are not enabled.

## Architecture

- `site/` is a static Astro 5 project (TypeScript strict, `output: "static"`, `trailingSlash: "always"`). Versions are pinned exactly in `site/package.json`; `site/package-lock.json` is committed.
- Input is only the `adp-site-data/v1` directory written by `src/adp/sitedata.py` (`index.json` and `updates/<update_id>.json`). The site never reads records, raw sources or Python code.
- `src/lib/validate.ts` checks schema_version, required fields, ja and en text, and index/detail consistency (update_id, package). `src/lib/load.ts` reads the directory and joins category data from the detail file onto each list item.
- Bad index (wrong schema_version, wrong shape, missing file) always fails the build. Bad items are skipped. Each skip is printed as `[adp-site] WARNING skipped <id>: <reason>` in the build log, and the home page shows a non-fatal notice listing them. `ADP_STRICT=1` turns any skip into a build failure.
- Pages exist in both languages: `<base>/` (en) and `<base>/ja/`. They are home, `updates/<id>/`, `about/`, `privacy/`, `corrections/`. UI strings are a typed dictionary in `src/lib/i18n.ts` (en and ja must have the same keys; a test checks this). Record text uses `title`, `summary` and claim text in the page language.
- Every internal link and asset path is built by `href()` or `asset()` in `src/lib/url.ts`, which prepend the base through `withBase()` in `src/lib/paths.ts`.
- Banners: "Sample data" when `data_origin` is SYNTHETIC or MIXED. "Preview, not published, pending human review" when `preview_not_published` is true. REVIEW_REQUIRED items carry a "Pending human review" badge. The footer carries the unofficial notice on every page.
- Detail page: facts, inferences and unknowns grouped, each with evidence refs and quoted excerpts. AWS developer impact (`record.localized.aws_developer_impact`), usage guidance and constraints (`record.usage_guidance`) are shown when present, otherwise an explicit "not analyzed" note. The AI disclosure follows `labels.analysis`: `ai_generated: false` says the text is template generated, no AI model was called, and accuracy is NOT_MEASURED.
- Filters: the list is complete static HTML. A small script unhides the package and category selects and hides non-matching rows using data attributes. The matching logic is the pure function in `src/lib/filters.ts` (unit tested). Without JS all items stay visible.
- Discussion area: `src/components/Giscus.astro` renders a disabled placeholder with the discussion key. `src/config/community.ts` has `giscus.enabled=false` and empty ids. No script is loaded.
- Correction guidance links to `https://github.com/<repo>/issues/new?template=correction-request.yml`. The template file `.github/ISSUE_TEMPLATE/correction-request.yml` is not created here (T6.3).
- No external requests: no web fonts, scripts or analytics. Dark mode uses `prefers-color-scheme` and CSS variables. The wordmark is text. No AWS or Kiro logos.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `ADP_SITE_DATA` | `../docs/evidence/phase-1/m3/aidlc-real-run/site-data` (relative to `site/`) | adp-site-data/v1 directory |
| `ADP_BASE` | `/` | Base path. GitHub Pages project site: `/agentic-dev-pulse/` |
| `ADP_SITE_URL` | `http://localhost:4321` | Origin, used for canonical and hreflang URLs |
| `ADP_STRICT` | unset | `1` fails the build on any skipped item |
| `ADP_OUT_DIR` | `dist` | Output directory |
| `ASTRO_TELEMETRY_DISABLED` | unset | Set to `1` where the home directory is not writable (the tests set it) |

## Build

```
cd site
npm ci
npm run build          # ADP_BASE=/agentic-dev-pulse/ ADP_SITE_URL=https://<owner>.github.io npm run build for Pages
npm run check          # astro check
npm test               # vitest
```

The default data directory is the Phase 1 M3 preview export (REAL data, preview_not_published true). Synthetic fixtures for tests are under `site/tests/fixtures/` (`make_fixtures.py` regenerates them; all are SYNTHETIC): `empty`, `many` (12 items, aidlc and kiro, several categories), `inconsistent` (missing detail, id mismatch, bad detail schema_version, missing ja text, unsafe id), `bad-index-schema`.

## Test results (2026-12, local sandbox)

| Check | Result |
|---|---|
| `npm ci` | PASS (483 packages added; `npm audit` reports 8 vulnerabilities in dev tooling, not addressed) |
| `npm run build` | PASS, 12 pages |
| `npx astro check` | PASS, 0 errors, 0 warnings, 0 hints |
| `npm test` (vitest) | PASS, 5 files, 56 tests |
| `python3 -m pytest -q` (repo root) | PASS, 489 passed, 789 subtests passed |
| Browser layout check at 375px | NOT_EXECUTED (see `docs/evidence/phase-1/m4/README.md`) |

The vitest suite runs real `astro build` runs: default data with base `/`, the many fixture with base `/agentic-dev-pulse/`, empty, inconsistent, inconsistent with `ADP_STRICT=1` (must fail), and a bad index (must fail). It checks en and ja page pairs, html lang, hreflang, language switch targets, that every internal href and asset in built HTML starts with the base and resolves to a file, banners and badges, detail page content, empty state, skip warnings, plus unit tests for the validator, filters, path helpers, dictionary parity and CSS rules (viewport meta, min-width queries only, no fixed pixel widths, dark mode, no external CSS loads).

## Limits

- The mobile layout is checked by CSS rules only. No rendered check was possible.
- Filters are client side only. Their DOM wiring is not browser tested; the filter function is.
- Only `aidlc` data exists in the default export. Kiro and multi-package views are tested with synthetic fixtures.
