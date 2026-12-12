# Design: Phase 1 MVP (Agentic Dev Pulse)

Status: `IMPLEMENTED_PENDING_HUMAN_REVIEW` (M1). Not human-approved.

Detailed design lives in `docs/design/phase-1/m1/`: `architecture.md`, `data-model.md`, `requirements.md`, `quality-metrics.md`, plus the earlier `source-eligibility.md`. This file records the decisions and the repository layout that `tasks.md` implements. Authoritative upstream: `docs/evidence/phase-0/poc-07e/operational-design.md` (frozen, not edited).

## Decisions

| ID | Decision | Status |
|---|---|---|
| D-1 | Astro and TypeScript in `site/`; Python emits JSON consumed by Astro | Decided in M1, reviewable |
| D-2 | Python 3.11 stdlib plus pytest only | Decided |
| D-3 | AI-DLC: stable releases only in MVP | Provisional, human may change |
| D-4 | Expiry: notify 14 days before, treat as disabled after | Provisional |
| D-5 | M3 real-data target chosen by a human; default is AI-DLC front-loaded | OPEN (H-2) |
| D-6 | `NO_UPDATES` computed from `plan.json` by script | Decided |
| D-7 | M1 status is `IMPLEMENTED_PENDING_HUMAN_REVIEW` | Decided |

## Layout (target)

```
src/adp/                  Python package (registry, adapters, collect, plan, gate, delivery, oplog, export)
packages/<id>/            package.json, quality.json (per-package config)
sources.json              Source Registry (all sources enabled=false initially)
schemas/                  adp-sources, adp-update-record v2, adp-plan, adp-metrics
tests/adp/                pytest for src/adp
site/                     Astro and TypeScript app
data/                     public update records (Run directories)
metrics/                  quality metric records
.kiro/specs/phase1-mvp/   this spec
docs/design/phase-1/      design docs and final report
```

Existing `scripts/poc-04d` and `scripts/poc-07c` stay in place and keep passing. New code reuses them by import or copy with attribution, not by editing Phase 0 evidence.

## Component interfaces (summary)

- `registry.load(path) -> Registry`; `registry.validate(reg)` enforces the invariants in `data-model.md` section 3.
- `Adapter.fetch(source, ctx) -> AdapterResult(candidates, metadata, failures)`. Adapters reject any URL outside `source.endpoints`. A synthetic adapter exists for tests.
- `plan.build(candidates, published, open_prs, branches, registry_state) -> Plan`; `plan.verify(plan)` recomputes `outcome`.
- `gate.run(run_dir, plan, registry) -> GateResult(severity, findings)`; severity read from package `quality.json`.
- `delivery.Remote` has the same methods as the 07C `SimulatedRemote` (`main_tip`, `run_on_main`, `branch_exists`, `pr_exists`, `write_branch`, `read_branch`, `changed_paths`, `create_pr`) plus a dry-run mode. A real REST remote uses `gh api`.
- `oplog.render(result) -> markdown` with a redaction pass.

## Verification strategy

| Layer | Method |
|---|---|
| Python | `python3 -m pytest` on `scripts/poc-04d/tests`, `tests/poc-07c`, `tests/adp` |
| Site | `npm ci`, `npm run build`, `npx astro check`, a test runner for routing, filters and data validation |
| Contracts | JSON Schema tests with valid, invalid and boundary fixtures; synthetic fixtures are labelled `synthetic` |
| Real data | AI-DLC public GitHub metadata through `gh api` only; results labelled real; AI analysis labelled by whether an AI actually produced it |
| Not testable overnight | Pages deploy, Discussions, giscus posting, Scheduled Task runs, 14-day stability. Recorded as `NOT_EXECUTED` or `BLOCKED_ON_HUMAN` |

## Risks

| Risk | Mitigation |
|---|---|
| Kiro official site permission unconfirmed | Source stays disabled; Kiro Crew and manual registration are the only Kiro routes; no claim of completeness |
| Hash instability on real data | Measured in M3; same-session instability is BLOCK |
| Sandbox lacks npm or GitHub access | Verified in FEAT-001 (npm reachable). If it regresses, mark site tasks blocked |
| Scope creep in M2 | Keep M2 to what M3 needs (YAGNI) and review at the end of M3 |
| Raw text leaking into the public repo | Gate rejects HTML and long quotes; `.gitignore` for temp paths |
