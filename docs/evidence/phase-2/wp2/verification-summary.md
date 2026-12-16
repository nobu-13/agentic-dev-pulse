# WP2 verification summary

Status: IMPLEMENTED_PENDING_REVIEW (not approved). Baseline commit bd799af.

- Full pytest before: 1971 passed, 2 skipped, 789 subtests. After: 2010 passed, 2 skipped, 789 subtests, 0 failed (39 new tests, 0 regressions).
- Truth table: 4 stages x 5 registry states x 24 evidence shapes x 4 condition variants (480 cases per stage), plus cross-cutting tests. The doc `docs/design/phase-2/wp2/truth-table.md` is checked against the rendering in the tests.
- 23 denial codes plus `PERMITTED` are pinned in order. Every code is shown reachable by a test.
- All 10 Kiro sources in `sources.json` are denied at ACQUIRE, PROCESS, PUBLISH and REDISTRIBUTE. `sources.json` is not modified.
- Shared modules touched: `schemas/sources.schema.json` (additive), `src/adp/registry.py` (additive validation block).
- Existing tests unchanged. No network access. No change to Phase 0/1 evidence or AI-DLC data.

Residual risks: the gate checks recorded evidence only; CONDITIONAL conditions are source-wide; legacy AI-DLC entries are denied by the new gate and keep using `check_stage`; three disabled kiro-crew entries record GRANTED states without evidence (denied, unchanged).

Not executed: independent semantic review (orchestrator), site build, Phase 1.1 conflict check (Phase 1.1 status UNKNOWN).
