# AI-DLC real-data run evidence

REAL data (GitHub tags, Release metadata and one CHANGELOG heading per record, read through `gh api` GET on 2026-12-08).
TEMPLATE text: the ja and en wording is not AI analysis. Accuracy is NOT_MEASURED. DRY RUN: nothing was pushed or published.
Details and platform fixes: `docs/design/phase-1/m3/aidlc-real-run.md`.

| File | Content |
|---|---|
| `run/plan.json`, `run/updates/*.json` | Run directory checked by the Quality Gate |
| `gate-result.json` | Gate verdict (REVIEW) |
| `delivery-dry-run.json` | Dry run results (no writes) |
| `run-log.md`, `run-summary.json`, `metrics.json` | Ops log, summary, metrics (mostly NOT_MEASURED) |
| `site-data/` | `adp-site-data/v1` preview for the Astro site (`preview_not_published=true`) |
