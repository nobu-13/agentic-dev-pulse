# Integration report

Branch feat/phase2-kiro-information-pipeline. Start HEAD bb2325c. Commits since start are listed with `git log bb2325c..HEAD`.

## Commits (oldest first)

| Commit | Content |
| --- | --- |
| bd799af | Overnight plan, conflict matrix, progress tracker |
| f4df8e6 | WP2 permission gate, registry evidence fields |
| 86e617f, 1900895 | WP3 adapters and dedupe, review round 1 fixes |
| 687eff6, a21aeea | WP4 pinning, scope declaration, review round 1 fixes |
| f262ee7, d81bc63 | WP5 analysis foundation, review round 1 fixes |
| e8613dc, 7be8758 | WP6 backfill and run state, review round 1 fixes |
| c7ba8aa, c7bcdaa | WP7 Kiro UI, review round 1 fixes |
| 64a20e5 | WP8 preparation drafts (not approved, not executed) |
| 0985c3d | XR-1 hardening (review v2 minors, mutation survivors) |
| (next) | XR-1 documents, evidence and ledger |

## Module integration

| Link | Status |
| --- | --- |
| permission_gate to kiro_feed.acquire to adapters and backfill | Connected, tested with fakes |
| kiro_feed / kiro_html to kiro_dedupe | Connected in tests (D1..D22) |
| kiro_dedupe to kiro_division / kiro_scope / kiro_pinning | Connected in tests via `build_inventory` and `run_gate_scoped` |
| kiro_scope to kiro_analysis | Connected through bundle and scope tests (WP5) |
| kiro_analysis to kiro_view to site | Connected through `adp-kiro-view/v1` and the synthetic fixture |
| kiro_backfill to analysis | Via an injected `analyze` callback only |
| Any CLI, scheduler or workflow to the above | NOT CONNECTED (by design, WP8 is not executed) |

## Shared files changed (all additive)

`src/adp/registry.py`, `schemas/sources.schema.json`, `tests/adp/test_adp_extensibility.py` (allow-list of Kiro module names), `site/src/config/display-names.ts`, `docs/evidence/phase-2/ledger.json` (append only). `src/adp/gate.py`, `sources.json`, `data/`, `.github/` and `scripts/` are unchanged by this run.

## Verification state

Python 2398 passed, 1 skipped, 789 subtests passed. Strict guard tests 177 passed. Vitest 403 passed, build and `astro check` clean. These ran locally. CI has not run on the new commits. Latest main (e2aea21) is an ancestor of HEAD, so a merge is a fast-forward; no merged test run was needed or done.

The skip count went from 2 to 1 because `test_preview_artifact.py:155` is skipped when `site/node_modules` is missing, and it is present in this environment. The remaining skip is `test_adp_backfill_wp6_evidence.py:76` (input bundles not committed).
