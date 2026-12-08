# Publication boundary

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing is published. No Pages, Discussions or Scheduled Task is enabled.

## Rule

The repository `data/` directory on `main` is the only canonical published source. Its site data lives in `data/site-data/` (`adp-site-data/v1`). Validation output, run directories and everything under `docs/evidence/` are never published. The site build default (`docs/evidence/.../site-data`) is a preview for local work only.

## Positive evidence

Publishability is decided by evidence that something is published, never by the absence of `preview_not_published`.

| Where | Required |
|---|---|
| `data/site-data/index.json` | `published: true`, `preview_not_published: false`, `data_origin: REAL` |
| each index item | `review_status: PUBLISHED`, `data_origin: REAL`, `human_review` with `decision: APPROVED`, `reviewed_by`, `reviewed_at`; not removed or corrected |
| each `updates/<id>.json` | record passes the v2 schema, `review_status: PUBLISHED` (schema then requires `approval` and `publication`), not synthetic, not removed, not corrected, `labels.preview_not_published: false`, `human_review` marker |
| sources of each record | registered, `ELIGIBLE`, `publication_permission.state` GRANTED |

The exporter (`sitedata.export_site_data`) always writes `published: false` and never writes `human_review`. Only a human-reviewed change to `data/` sets them. This repository records no approval.

## Commands

- `python3 -m adp.cli publish-check` checks the repository `data/` directory. Exit 1 lists every rejection. `--dir` must still resolve to the repository `data/`. A hidden test-only flag allows other directories for fixtures, and only takes effect when `ADP_TEST_ALLOW_ANY_DIR=1` is also set. An empty `items` list is rejected. The site loader's `ADP_REQUIRE_PUBLISHED=1` check is a secondary gate (markers and labels only); `publish-check` is authoritative for the source registry, canonical directory and symlinks. Paths under `docs/evidence` are rejected even with that flag.
- Site build: `ADP_REQUIRE_PUBLISHED=1` reads `../data/site-data` by default and fails unless the same positive evidence holds.

## Workflow `deploy-pages.yml`

- Trigger is `workflow_dispatch` only. Both jobs run only when `vars.ADP_PAGES_DEPLOY_ENABLED == 'true'` and `github.ref == 'refs/heads/main'`.
- `publish-check` runs before `npm run build`. The repository variable `ADP_SITE_DATA_DIR` is no longer used.
- No push or schedule trigger, no environment dump. Enabling Pages stays a human action (T4.7).

## Status labels

- Python tests (`tests/adp/test_adp_publish_check.py`) and site tests (`site/tests/build.test.ts`): VERIFIED by local runs.
- A real deployment, and the content of a future `data/site-data`: NOT_EXECUTED.
- `data/site-data` does not exist yet, so `publish-check` fails on this repository by design.
