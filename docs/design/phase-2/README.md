# Phase 2 design documents

Design, review and readiness documents of Phase 2 (Kiro information pipeline). Evidence lives under `docs/evidence/phase-2/` and is governed by `src/adp/evidence_guard.py`.

## Status of the Kiro modules in this repository

WP8-A is implemented: the Kiro pipeline is connected through one explicit path (`src/adp/kiro_pipeline.py`, run by hand, `DRY_RUN` by default) and stays disabled. Nothing real has run. See `integration/wp8a-handoff.md` and `wp8b-pilot-plan.md` (draft, unapproved). The statements below still hold for `kiro_run_state` and the `kiro_analysis` stub agents, which are synthetic-only and are not read or written by the production path:

- `src/adp/kiro_run_state.py` (schema `adp-kiro-run-state/v1`) is not read or written by the production CLI, the Scheduled Task or the Runtime and Delivery Gates. The production run state is `src/adp/run_state.py` (`adp-run-state/v1`, `evidence/runs`).
- `src/adp/kiro_analysis.py` holds deterministic stub agents (Agent A, Agent B, Integration). Their output is marked `synthetic: true` and `ai_generated: false`, and the production output validation refuses it. A stub result is never a real agent analysis.
- All ten Kiro sources in `sources.json` are `enabled: false`. The only enabled sources are the four AI-DLC sources. `docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED` and `enabled: false`.
- No Kiro synthetic data enters `data/` or the default site build. Fixtures live under `tests/adp/fixtures/kiro_synthetic/`.

`tests/adp/test_adp_phase2_production_isolation.py` checks these statements. Connecting any of them to production is WP8 work and needs its own review.

Integration of PR #18 with `main`: `integration/test-contract-mapping.md` lists every test whose check changed and why.
