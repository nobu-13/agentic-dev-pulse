# Phase 1.1 Content Quality and Production Hardening: implementation plan

Branch: `feat/phase1.1-content-quality-hardening` (from main `e2aea21`).

## WP0 baseline facts (recorded 2026-12-12)

| Fact | Value | Source |
| --- | --- | --- |
| main HEAD | `e2aea21`, merge of PR #16 | `git log` |
| PR #16 | merged 2026-12-12T02:51:00Z | GitHub REST |
| PR #18 | open, `feat/phase2-kiro-information-pipeline`, head `bb2325c`, 47 changed files (docs plus a `build.yml` change). Read only for this program | GitHub REST |
| Scheduled-task PRs | none (PR list holds #1..#18 only, none from a scheduled task) | GitHub REST |
| Ruleset | one active ruleset `main-human-gate` (id 28970322). Not touched. Branch protection endpoint returns 404 (no classic protection) | GitHub REST (read only) |
| Published items | 34 in `data/site-data/index.json`: 27 ANALYZED, 7 NOT_ANALYZED (metadata-only) | index.json |
| Approvals | `docs/approvals/registry.json` holds 1 approval (`phase1-aidlc-34`). Not edited | registry |
| sources.json | 17 sources. Enabled: `aidlc-git-files`, `aidlc-tags`, `aidlc-release-meta`. `aidlc-release-notes` is CONDITIONAL / DEFER / UNCONFIRMED / disabled. All kiro sources disabled | sources.json |
| CI | `build` runs on pull_request and push. Latest main runs: build success, deploy-pages success (2026-12-12T03:14:14Z) | GitHub REST |
| Pages URL | https://nobu-13.github.io/agentic-dev-pulse/ | GitHub REST |
| Preview workflow | `.github/workflows/deploy-preview-pages.yml`, `workflow_dispatch` only, requires input `DEPLOY-PREVIEW-SYNTHETIC`. Not run by agents | workflow file |

## WP0 baseline results

| Check | Result |
| --- | --- |
| `python3 -m pytest -q` | 1794 passed, 2 skipped, 789 subtests passed |
| `cd site && npm ci && npm run build` | success |
| `npx astro check` | 0 errors, 0 warnings, 0 hints |
| `npm test` (Vitest) | 26 files, 381 tests passed |

Environment note: Astro telemetry needs a writable HOME; run with `ASTRO_TELEMETRY_DISABLED=1`. No real browser run yet (NOT_EXECUTED).

## Work packages

WP0 baseline, WP1 to WP13 as assigned by the program owner. This file only fixes WP0 and WP2 content; later WPs append their scope here when started. Titles of WP1 and WP3 to WP13 are not in this repo and are not invented here.

Dependency graph (declared): WP0 -> WP2 -> every other WP. Later WPs depend on the unified findings table for traceability. Where a WP changes published data it depends on the approval constraints below.

## Acceptance (program level)

- Publication Gate and scoring thresholds are never relaxed.
- Baseline commands above stay green after every WP.
- Every remediation traces to a finding ID in `unified-findings.json` or is labelled as not derived from a finding.
- No content is invented for audit findings whose reports are unavailable.

## Agent roles

- Orchestrator: pushes, opens PRs, owns GitHub state.
- Implementer (this agent type): one feature at a time, local commits only.
- Reviewer: independent re-check of findings adjudication (assigned by orchestrator).

## File ownership

| Area | Owner WP | Rule |
| --- | --- | --- |
| `docs/design/phase-1.1/**`, `docs/evidence/phase-1.1/**` | all WPs, append only | new files only |
| `scripts/phase1_1_findings.py`, `tests/adp/test_phase1_1_findings.py` | WP2 | |
| `site/src/**` | content and analytics WPs | candidate edits, with tests |
| `data/site-data/**`, `data/updates/**` | none | approved, never edited |
| `docs/approvals/registry.json`, prior `docs/evidence/phase-1/**` | none | never edited |
| Rulesets, Variables, Scheduled Task, PR #18 | none | out of bounds |

## Absolute restrictions

No push, no PR #18 changes, no HUMAN_APPROVED, no edits to approved records, prior evidence or the approval registry, no changes to Rulesets, Variables or the Scheduled Task.
