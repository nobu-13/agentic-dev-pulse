# WP7.1 Integration and Hardening: implementation plan

Baseline: branch `feat/phase2-kiro-information-pipeline`, HEAD `86fb45d501a1094baf903e2a5228a2d7bc921d7c` (equal to the remote head at start). origin/main `e2aea21c420b76867e6718f86115508d95a11359`. CI on `86fb45d`: success (push run 49001261819, pull_request run 49001267553). Local baseline re-run at start: 2424 passed, 1 skipped, 789 subtests. Site baseline (overnight record): 403 vitest passed. H-1: UNAPPROVED.

Inputs read: `docs/design/phase-2/overnight/{FINAL_REPORT_JA,morning-handoff,remaining-work,cross-cutting-review}.md`, XR-1 v2 review record (task directory outside the repository, verdict APPROVED with 4 Minor).

## Tracks and file ownership

Only the owner edits a file. Agents do not commit, stash, reset or check out; the orchestrator commits each track by path after its tests pass.

| Track | Owner | Files (write) | Depends on |
| --- | --- | --- | --- |
| A Record ID stability | Identity engineer | `src/adp/kiro_identity.py` (new), `src/adp/kiro_dedupe.py`, `src/adp/kiro_division.py`, `schemas/kiro-identity-map.schema.json` (new), `tests/adp/test_adp_wp71_identity.py` (new), dedupe fixtures (additive) | none |
| B Permission and transport boundary | Permission engineer | `src/adp/kiro_transport.py` (new), `src/adp/kiro_feed.py`, `src/adp/kiro_html.py`, `src/adp/kiro_scope.py`, `src/adp/permission_gate.py`, `tests/adp/test_adp_wp71_permission.py` (new) | none |
| C Analysis quality | Analysis engineer | `src/adp/kiro_analysis.py`, `schemas/kiro-analysis.schema.json`, `tests/adp/test_adp_wp71_analysis.py` (new) | none |
| D Backfill and operations | Operations engineer | `src/adp/kiro_backfill.py`, `src/adp/kiro_run_state.py`, `src/adp/kiro_approval.py` (new), `schemas/kiro-inventory.schema.json` (new), `schemas/kiro-backfill-approval.schema.json` (new), `tests/adp/test_adp_wp71_ops.py` (new), `docs/ops/kiro-operations-runbook.md` | none (transport check switched to B's API in E) |
| E Synthetic E2E | Integration engineer | `src/adp/kiro_dryrun.py` (new), `tests/adp/test_adp_wp71_e2e.py` (new), `tests/adp/fixtures/kiro_synthetic/e2e/` (new) | A, B, C, D |
| F UI and browser | Frontend engineer | `site/` (Kiro files and new tests only), `site/tests/browser/kiro-*.mjs` (new) | none (final view from E) |
| G Evidence and reports | Orchestrator | `docs/design/phase-2/wp7-1/*`, `docs/evidence/phase-2/wp7-1/*`, ledger append | all |
| XR-2 | Independent reviewer (semantic reviewer agent, not an implementer) | review file only | A to G |

The orchestrator pre-added allow-list lines for the four planned new modules in `tests/adp/test_adp_extensibility.py` (subset check, additive).

## Interfaces fixed by the planner

- `kiro_transport.require_synthetic(transport)` raises `kiro_transport.TransportError` with code `TRANSPORT_NOT_SYNTHETIC` for anything that is not a transport built by the module's own factory. A `simulated = True` attribute is not sufficient.
- Synthetic transports serve fixture bytes from memory only, refuse hosts outside the reserved synthetic namespaces, and never import a network module.
- `kiro_approval.verify_budget_approval(budget, approval, registry, now)` binds an approval to the budget digest and to the gate (ACQUIRE).
- Record ids come from identity material and a persistent identity map, never from input position. Ambiguous identity is never confirmed automatically.

## Forbidden in WP7.1

Push to main, merge, deployment, real source access, real model, real backfill, source enabling, Scheduled Task registration, repository settings, Phase 1.1 integration, edits to Phase 0/1 evidence or `data/`, `sources.json` permission changes, H-1 approval, WP8, weakening any gate or test.

## Acceptance

Section 11 of the WP7.1 instruction. Browser acceptance uses the Playwright MCP Chromium with the built preview embedded in a route-served harness, because the sandbox browser cannot reach local ports and the Chromium download CDN is blocked (both observed at start). If that harness cannot run, browser acceptance is NOT_EXECUTED and WP7 final acceptance stays on hold.
