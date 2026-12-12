# Phase 2 WP1 baseline

Status: DESIGN_ONLY_NOT_APPROVED. Labels: VERIFIED (observed in this repository or a command run here), INFERENCE, UNKNOWN, NOT_EXECUTED.

## Starting point

| Item | Value | Label |
|---|---|---|
| Repository | `nobu-13/agentic-dev-pulse` | VERIFIED |
| Branch | `feat/phase2-kiro-information-pipeline` | VERIFIED (`git branch --show-current`) |
| Start SHA | `e2aea21c420b76867e6718f86115508d95a11359` (`Merge pull request #16 from nobu-13/feat/phase1-autonomous-mvp`) | VERIFIED (`git rev-parse HEAD`) |
| Python | 3.11.15 | VERIFIED |
| Working tree at start | clean | VERIFIED |

## Baseline test run

Command: `python3 -m pytest -q` (config `pytest.ini`: `testpaths = scripts/poc-04d/tests tests`, `pythonpath = src`).

Result at the start SHA, run twice (orchestrator, then again at the start of WP1 feature 1): `1794 passed, 2 skipped, 789 subtests passed` in about 66 s. VERIFIED.

Not run in WP1: the site test suite (`site/`, vitest) and the Astro build. NOT_EXECUTED (WP1 changes no site file).

## Scope of WP1

WP1 investigates the existing implementation and the official Kiro sources and terms, and writes design documents. It writes only under `docs/design/phase-2/wp1/` (no `docs/evidence/phase-2` path, see final-report.md). It does not change `sources.json`, `data/`, `schemas/`, `src/`, `site/`, `.github/` or `docs/ops/`. It does not push, merge, deploy, register a Scheduled Task, enable a source, or collect or backfill any Kiro data. WP2 and later are not started.

## Phase 1 facts that bound Phase 2 (all VERIFIED unless noted)

- Published data is 34 AI-DLC records under `data/site-data/updates/`. No Kiro record exists.
- `packages/kiro/package.json` declares the divisions `ide`, `cli`, `web`, `crew`, `powers`. Only `crew` has sources, and its verification used synthetic data (`docs/design/phase-1/quality-integration/kiro-product-division.md`).
- All 10 `kiro-*` sources in `sources.json` have `enabled: false`. The three `kiro.dev` sources are `CONDITIONAL` with automation, processing and publication permission `UNCONFIRMED` (H-1, UNAPPROVED).
- `FeedAdapter` refuses any real host (`FEED_ADAPTER_SYNTHETIC_ONLY`) and a test pins this.
- `docs/ops/scheduled-tasks/kiro.json` is `NOT_REGISTERED` and `enabled: false`.
- `evidence/runs/` (scheduled run state) does not exist at the start SHA.

## Where the details are

- Audit of the existing code, schemas, tests, site, docs and workflows: `existing-implementation-audit.md`.
- Per capability reuse classification with evidence: `reuse-matrix.json`.
