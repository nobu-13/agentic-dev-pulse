# Tasks: Phase 1 MVP (Agentic Dev Pulse)

**This file is the source of truth for progress.** Update the status column in the same commit that changes the work.

Status values: `COMPLETED`, `IN_PROGRESS`, `NOT_STARTED`, `BLOCKED` (technical blocker), `BLOCKED_ON_HUMAN` (needs a human decision or action). `IMPLEMENTED_PENDING_HUMAN_REVIEW` marks work that is finished by the agent but not approved by a human. No task is recorded as human-approved by an agent.

Verification values: `PASS`, `FAIL`, `NOT_EXECUTED`. Never mark PASS without running the command.

## Milestone status

| M | Name | Status |
|---|---|---|
| M1 | Requirements and Architecture | IMPLEMENTED_PENDING_HUMAN_REVIEW (not approved by a human) |
| M2 | Core Platform | IMPLEMENTED_PENDING_HUMAN_REVIEW (agent-verified by pytest; not approved by a human) |
| M3 | Kiro Package and first real-data run | IN_PROGRESS (T3.1, T3.3, T3.4, T3.5, T3.7 IMPLEMENTED_PENDING_HUMAN_REVIEW; T3.2, T3.6, T3.8 BLOCKED_ON_HUMAN) |
| M4 | Web Application | IN_PROGRESS (T4.1 to T4.5 IMPLEMENTED_PENDING_HUMAN_REVIEW; T4.6, T4.7 BLOCKED_ON_HUMAN) |
| M5 | AI-DLC Package | IN_PROGRESS (T5.1, T5.2 IMPLEMENTED_PENDING_HUMAN_REVIEW; T5.3, T5.4 BLOCKED_ON_HUMAN) |
| M6 | Automation and Community | IN_PROGRESS (T6.1 to T6.5, T6.8 IMPLEMENTED_PENDING_HUMAN_REVIEW, inert preparation only; T6.6, T6.7 BLOCKED_ON_HUMAN) |
| M7 | Public Beta and Operational Validation | BLOCKED_ON_HUMAN (outside this development mission) |

## M1: Requirements and Architecture

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T1.1 | Source eligibility and Source Registry design | none | IMPLEMENTED_PENDING_HUMAN_REVIEW | `docs/design/phase-1/m1/source-eligibility.md` exists with sources, permissions, invariants | Doc review (human) |
| T1.2 | Product and UI requirements, acceptance separation | T1.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW | `requirements.md` has PR, UI, OP, CP IDs and a three-stage completion table | Doc review (human) |
| T1.3 | Seven quality metrics with NOT_MEASURED rule | T1.2 | IMPLEMENTED_PENDING_HUMAN_REVIEW | `quality-metrics.md` defines numerator, denominator, method, location for 7 metrics; no targets | Doc review (human) |
| T1.4 | Architecture and data model | T1.1, T1.2 | IMPLEMENTED_PENDING_HUMAN_REVIEW | `architecture.md`, `data-model.md` cover the fields in `data-model.md` sections 1 to 5 | Doc review (human) |
| T1.5 | Kiro Specs | T1.2 to T1.4 | IMPLEMENTED_PENDING_HUMAN_REVIEW | This directory has `requirements.md`, `design.md`, `tasks.md` | `ls .kiro/specs/phase1-mvp` |
| T1.6 | Human review and approval of M1 | T1.1 to T1.5 | BLOCKED_ON_HUMAN | A human records approval. Open items H-1 to H-8 in `requirements.md` section 7 resolved or accepted | Human |

## M2: Core Platform (minimum needed for the M3 run)

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T2.1 | Baseline: existing suites pass | none | COMPLETED | 226 passed, 789 subtests passed on the baseline (FEAT-001) | `python3 -m pytest scripts/poc-04d/tests tests/poc-07c -q` PASS |
| T2.2 | Source Registry module, schema and invariants | T1.4 | COMPLETED | Loads `sources.json`; rejects `enabled` without ELIGIBLE and permission; rejects forbidden `basis` kinds; unverified permission means disabled; all initial sources `enabled=false` | pytest, including invalid fixtures (`python3 -m pytest tests/adp -q` PASS) |
| T2.3 | Adapters: GitHub REST, manual, synthetic feed | T2.2 | COMPLETED | GitHub adapter works through an injectable client (`gh api` in production); manual adapter marks `origin=MANUAL`; feed adapter is tested on synthetic data only and its Kiro sources stay disabled; requests outside `endpoints` rejected | pytest with fakes (`python3 -m pytest tests/adp -q` PASS) |
| T2.4 | Collection, normalization, Source Inventory, Completeness Gate | T2.3 | COMPLETED | Package states `COMPLETE`, `COLLECTION_PARTIAL`, `COLLECTION_FAILED`, `NOT_ENABLED`; raw text stays in a temp dir outside the repo | pytest (`python3 -m pytest tests/adp -q` PASS) |
| T2.5 | Change detection and `plan.json` | T2.4 | COMPLETED | Decisions NEW, CONTENT_UPDATE, UNCHANGED, PENDING, EXCLUDED; `NO_UPDATES` only when all required sources are healthy; a required-source failure is never `NO_UPDATES`; session limit; counts reconcile | pytest including abnormal cases (`python3 -m pytest tests/adp -q` PASS) |
| T2.6 | Update record v2 schema | T1.4 | COMPLETED | Fields in `data-model.md` section 2; v1 records still validate; `discussion.key == update_id` | pytest (`python3 -m pytest tests/adp -q` PASS) |
| T2.7 | Quality Gate extension | T2.5, T2.6 | COMPLETED | Checks: schema, completeness, coverage vs plan, FACT/INFERENCE evidence, per-stage permission, no raw text, ja/en parity, dedupe, quote limit; severity from config | pytest with BLOCK and REVIEW fixtures (`python3 -m pytest -q` PASS) |
| T2.8 | GitHub Delivery with dry run and read-back | T2.7 | COMPLETED | Remote with the 07C method set; dry-run; never writes `main`; pre-publication recheck and post-creation duplicate check; real remote used only through `gh api` and only when explicitly enabled | pytest against a simulated remote. A real PR is NOT_EXECUTED unless a human enables it (`python3 -m pytest -q` PASS against a simulated remote; real PR and real gh api writes NOT_EXECUTED) |
| T2.9 | Operational log and failure issue rendering | T2.5 | COMPLETED | Markdown output; redaction of secrets and local paths; no source text | pytest (`python3 -m pytest -q` PASS) |
| T2.10 | Metrics record schema | T1.3 | COMPLETED | `adp-metrics/v1` with `NOT_MEASURED` and reason codes; synthetic flag; no 0 for unmeasured | pytest (`python3 -m pytest -q` PASS) |

## M3: Kiro Package and first real-data integration

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T3.1 | Package configs for `aidlc` and `kiro` | T2.2 | IMPLEMENTED_PENDING_HUMAN_REVIEW | `packages/<id>/package.json` and `quality.json`; Kiro official sources disabled | `python3 -m pytest -q` PASS |
| T3.2 | Choose real-data target | T1.6 | BLOCKED_ON_HUMAN | Human decision H-2 recorded. Default used by the agent: AI-DLC (stable releases, metadata and git files only) | Human |
| T3.3 | Real-data AI-DLC run through `gh api` | T2.5, T2.7, T3.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW | Real GitHub metadata only; no Release Notes body; no raw text stored; AI analysis labelled by origin; synthetic content labelled | Run log; real vs synthetic recorded. Done 2026-12-08: `docs/design/phase-1/m3/aidlc-real-run.md`, `docs/evidence/phase-1/m3/aidlc-real-run/`. Real metadata, template text (no AI model), Gate REVIEW, delivery DRY RUN with `remote_writes=0` |
| T3.4 | Kiro Crew eligibility check document | T3.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW | Tags, release metadata, Apache-2.0 docs only; Kiro official site not enabled | Doc: `docs/design/phase-1/m3/kiro-crew-eligibility.md`. Crew sources stay disabled |
| T3.5 | Kiro package foundations | T3.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW | Kiro package loads with all sources disabled or Crew only; manual path works | pytest |
| T3.6 | Human review of a real-data PR | T3.3 | BLOCKED_ON_HUMAN | Review recorded; metric 2 sample taken | Human |
| T3.7 | Common platform review after real data | T3.3 | IMPLEMENTED_PENDING_HUMAN_REVIEW | List of fixes feeding back into M2 code | Doc and tests: section 3 of `aidlc-real-run.md`; `tests/adp/test_adp_aidlc.py` |
| T3.8 | Kiro official site enablement | T1.6 | BLOCKED_ON_HUMAN | Written permission or documented human decision (H-1) | Human |

## M4: Web Application

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T4.1 | Astro project with `en` default and `ja` | T1.4 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`site/`; npm ci, build, astro check PASS) | `npm ci`, `npm run build`, `npx astro check` pass | Commands PASS |
| T4.2 | Site data export from public records | T2.6 | IMPLEMENTED_PENDING_HUMAN_REVIEW (exporter `src/adp/sitedata.py`, a preview in the AI-DLC evidence, and the TypeScript reader/validator `site/src/lib/`) | `adp-site-data/v1`; removed records excluded; duplicate warning | pytest |
| T4.3 | Pages: list, detail, filters, About, Privacy, correction guidance | T4.1, T4.2 | IMPLEMENTED_PENDING_HUMAN_REVIEW (site tests PASS; browser mobile check NOT_EXECUTED, see `docs/evidence/phase-1/m4/README.md`) | UI-01 to UI-10, UI-13; unofficial and AI labels; last verified time; sample-data banner on synthetic data; no external requests; mobile-first | Site tests |
| T4.4 | GitHub Pages base path | T4.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW (base path test PASS; Pages not enabled) | Links work under a repository sub-path | Site tests |
| T4.5 | Empty and invalid data handling | T4.2 | IMPLEMENTED_PENDING_HUMAN_REVIEW (bad index fails build; bad items skipped with warning, `ADP_STRICT=1` fails) | Build fails on schema mismatch; empty list renders | Site tests |
| T4.6 | Enable Pages | T4.3 | BLOCKED_ON_HUMAN (the AI-DLC preview data in `docs/evidence/phase-1/m3/` is `REVIEW_REQUIRED` and `preview_not_published`. The deploy workflow now sets `ADP_REQUIRE_PUBLISHED=1` and needs the human-set variable `ADP_SITE_DATA_DIR`. The build fails on preview data, so deploy needs reviewed, human-approved site data) | A human enables Pages. Agents do not | Human |
| T4.7 | Trademark and name check | none | BLOCKED_ON_HUMAN | H-7 | Human |

## M5: AI-DLC Package

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T5.1 | AI-DLC adapter and package config on the common platform | T3.3 | IMPLEMENTED_PENDING_HUMAN_REVIEW (config and the common GitHub adapter only; the core changes are listed in `aidlc-real-run.md` section 3) | Extension needs config and adapter only, no core change (or the exceptions are listed) | pytest |
| T5.2 | Cross-package relations and `also_relevant_to` | T2.6 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`src/adp/relations.py`, `tests/adp/test_adp_relations.py`, `docs/design/phase-1/m5/reuse-review.md`; synthetic data only) | Owner package is canonical; ambiguous owner gives REVIEW | pytest |
| T5.3 | Enable AI-DLC sources | T5.1 | BLOCKED_ON_HUMAN | A human sets `enabled=true` through a reviewed PR | Human |
| T5.4 | Prerelease handling decision | T1.6 | BLOCKED_ON_HUMAN (the agent default `prerelease_policy=EXCLUDE_MVP` in `packages/aidlc/` is NOT an approved H-3 decision. It excludes 30 prerelease records from the real-run output. A human must confirm or change it before the first deploy) | H-3 | Human |

## M6: Automation and Community (inert preparation only)

| ID | Task | Depends on | Status | Acceptance criteria | Verification |
|---|---|---|---|---|---|
| T6.1 | Scheduled Task definitions (not registered) and runbook | T2.8, T3.3 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/scheduled-tasks/`, inert and not registered; `tests/adp/test_adp_automation.py`) | Explicit clone and SHA check; NO_UPDATES handling; credit logging step | Static test |
| T6.2 | Actions build and Pages deploy workflows gated by explicit human enable | T4.1 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`.github/workflows/`, deploy only by workflow_dispatch plus `vars.ADP_PAGES_DEPLOY_ENABLED`; static test) | Static test proves a merge alone cannot deploy | Static test |
| T6.3 | Discussions and giscus docs, community policy, correction Issue template | T4.3 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/discussions-giscus-setup.md`, `docs/community/policy.md`, `.github/ISSUE_TEMPLATE/`; `site/tests/community.test.ts`; giscus and Discussions not enabled) | giscus disabled placeholder only | Doc and site test |
| T6.4 | Ruleset recheck procedure | none | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/ruleset-recheck.md`; procedure only, not executed) | Procedure documented | Doc |
| T6.5 | Managed tests: NO_UPDATES, failure, partial failure, duplicate rerun | T2.5, T2.8 | IMPLEMENTED_PENDING_HUMAN_REVIEW (`tests/adp/test_adp_managed.py`, synthetic data) | Run with synthetic data, labelled `synthetic` | pytest |
| T6.6 | Register Scheduled Task | T6.4 | BLOCKED_ON_HUMAN | After the Ruleset recheck; agents do not register | Human |
| T6.7 | Enable Discussions and giscus | T6.3 | BLOCKED_ON_HUMAN | Human action | Human |
| T6.8 | Final report with VERIFIED, REPORTED, INFERENCE, UNKNOWN | all | IMPLEMENTED_PENDING_HUMAN_REVIEW | `docs/design/phase-1/final-report.md` | Doc |

## Review follow-up round 2 (semantic review 2026-12-08-144738)

- `load_published` picks the head of the supersedes chain per `update_id` and raises `ValueError` when the chain is not unique (fail closed). Tested with two hash directories.
- The CLI maps `DeliveryError` from remote reads to exit code 2 with a stderr message. No `run-summary.json` is written on that path, so the non-zero exit is the failure signal. Not changed: writing a failed summary, because the run has no collected state to summarize at that point.
- T4.6 human note: the deploy guard keys on `preview_not_published` in the index. The human must export the reviewed site data without that flag and point `ADP_SITE_DATA_DIR` at it. Pointing it at unreviewed data lacking the flag would pass the guard.

## Functional Completion (task-functional-completion)

Baseline measured 2026-12 before this work (FEAT-001): `python3 -m pytest -q` 521 passed, 789 subtests passed; site build 12 pages; `astro check` 0 errors, 0 warnings; vitest 60 passed. No task here is human-approved.

| WP | Content | Status | Class |
|---|---|---|---|
| WP1 | Align progress docs with implementation state | IMPLEMENTED_PENDING_HUMAN_REVIEW | IMPLEMENTED/TESTED (docs) |
| WP2 | GitHub pagination, scope tracking, remote published state, prerelease policy | IMPLEMENTED_PENDING_HUMAN_REVIEW (`adapters.py`, `remote_state.py`, `tests/adp/test_adp_pagination.py`, evidence `docs/evidence/phase-1/functional/wp2-pagination-remote-state.md`; pytest PASS, real read-only run PASS) | IMPLEMENTED/TESTED |
| WP3 | Agentic AI analysis by the Kiro agent (replace template as primary path) | IMPLEMENTED_PENDING_HUMAN_REVIEW (real run: AI-DLC v2.11.5 and v2.11.4 `AGENT_INFERENCE`, Gate REVIEW, evidence `docs/evidence/phase-1/functional/aidlc-agentic/`; Kiro Crew v0.14.3 analyzed but Gate BLOCK `NOT_ENABLED`, `kiro-crew-agentic/`; model name UNKNOWN, fact accuracy unconfirmed; `src/adp/agentic.py`, `analyze-prepare` / `analyze-ingest`, `schemas/agentic-analysis.schema.json`, Gate check `analysis.agentic`, `tests/adp/test_adp_agentic.py`, design `docs/design/phase-1/functional/agentic-analysis.md`; pytest PASS. The workflow is built. A real run is WP4 evidence) | IMPLEMENTED/TESTED (mechanics only; fact accuracy not measured) |
| WP4 | Publication boundary (deploy guard not reliant on `preview_not_published` alone) | IMPLEMENTED_PENDING_HUMAN_REVIEW (`src/adp/publish_check.py`, `python3 -m adp.cli publish-check`, positive published marker and human review marker, site `ADP_REQUIRE_PUBLISHED` checks them, `deploy-pages.yml` main-only with publish-check before build, `tests/adp/test_adp_publish_check.py`, `site/tests/build.test.ts`, `docs/ops/publication-boundary.md`; pytest and vitest PASS; real deployment NOT_EXECUTED) | IMPLEMENTED/TESTED |
| WP5 | Web UI completion | IMPLEMENTED_PENDING_HUMAN_REVIEW (agentic sections, FACT/INFERENCE/UNKNOWN labels with text, analyzed / not analyzed / template state badge and filter, AI label with model UNKNOWN and facts not human verified, related items, ja/en; `site/src/lib/analysis.ts`, `sitedata.py` `analysis_state`, `site/tests/agentic.test.ts`; built against FEAT-004 preview data, 12 pages; vitest, astro check, pytest PASS; viewport tests `site/tests/browser/viewports.playwright.mjs` NOT_EXECUTED, no Chromium installed) | IMPLEMENTED/TESTED |
| WP6 | Audit | NOT_STARTED (TECHNICAL_UNIMPLEMENTED as in the functional completion report; only the publication-boundary part was re-reviewed later, see Quality Integration WP6 below; no general audit exists) | TECHNICAL_UNIMPLEMENTED |
| WP7 | Dependency audit triage and lint | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/npm-audit-triage.md`, re-checked: usage path and impact scope added, no SemVer-compatible fix exists, nothing changed; browser viewport check NOT_EXECUTED, Chromium download failed, steps in `docs/ops/ui-browser-check.md`; 8 findings, all fixes SemVer-major, upgrades DEFERRED; lint DEFERRED, `ruff --select F,E9` passes) | IMPLEMENTED/TESTED (docs) |
| WP8 | Integration verification and final report | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/design/phase-1/functional/final-report.md`; pytest 598, vitest 81 at that report; later counts are in the Quality Integration section, build 12 pages, astro check 0 errors) | IMPLEMENTED/TESTED |
| T3.2, T3.6, T3.8, T4.6, T4.7, T5.3, T5.4, T6.6, T6.7, T1.6 | Human decisions and actions | BLOCKED_ON_HUMAN | BLOCKED_ON_HUMAN |

The T7.x ids (FEAT-001 to FEAT-007 in `.agents/tasks/task-functional-completion/`) map to the WPs above in order.

### Known gaps

- `aws_developer_impact` is UNKNOWN in the real AI-DLC agentic records (no AWS mention in the excerpts). Prompt v2 (Quality Integration WP1) adds CONTEXTUAL_IMPACT as an INFERENCE; the committed records under `functional/aidlc-agentic/` are still prompt v1. The prompt v2 re-analysis is in `quality-integration/aidlc-reanalysis/` (evidence only, not merged into `data/`).
- Resolved by WP2: pagination (Link following, page cap, scope recorded in the run summary) and the remote published-state load (`--repo` reads `main` through REST; without `--repo` the local `data/` directory is used).
- Resolved by WP4: the deploy guard requires positive published evidence from `data/site-data` (see `docs/ops/publication-boundary.md`). `data/site-data` does not exist yet, so a deploy fails closed.
- The `run` command still builds template records (`DETERMINISTIC_TEMPLATE`, `ai_generated` false). Agent-written records come from `analyze-prepare` / `analyze-ingest` (WP3, WP4 evidence). Their fact accuracy is unconfirmed until a human reviews them.
- Real-run result (T3.3): real GitHub metadata, template text, Gate REVIEW, delivery dry run with `remote_writes=0`. No real PR was created.
- Browser mobile check is NOT_EXECUTED (no browser available; viewport test file for 360/375/768/1440 is written but not run).

### npm audit inventory (site/, WP7; triaged in `docs/ops/npm-audit-triage.md`, nothing fixed)

8 vulnerabilities: astro (critical, direct), vitest (critical, direct), tinypool (critical, via vitest), @vitest/mocker (moderate, via vitest), sharp (high, via astro), zod and zod-to-ts (high, via astro), esbuild (low, via astro). `npm audit fix --force` would install astro 7 (breaking) and is not used.

## Quality Integration (task-quality-integration)

Baseline at c99231d (VERIFIED, FEAT-001): `python3 -m pytest -q` 601 passed, 789 subtests passed. Vitest baseline 84 passed per the plan (NOT re-measured here before changes; after changes 87 passed). Final counts are recorded in the final report against an exact tested SHA. No task here is human-approved.

| WP | Content | Status | Class |
|---|---|---|---|
| WP1 | AWS impact classification DIRECT_IMPACT / CONTEXTUAL_IMPACT / UNKNOWN (prompt v2) | IMPLEMENTED_PENDING_HUMAN_REVIEW (`src/adp/agentic.py` `_check_impact`, `schemas/agentic-analysis.schema.json`, `site/src/lib/analysis.ts`, `DetailPage.astro`, ja/en labels, `docs/ops/agentic-analysis-instructions.md`, design `docs/design/phase-1/functional/agentic-analysis.md` section 5; pytest and vitest PASS) | IMPLEMENTED/TESTED (mechanics only; quality of real analysis is WP3) |
| WP2 | Section-aware analysis input with budget and coverage record | IMPLEMENTED_PENDING_HUMAN_REVIEW (`build_chunks`, coverage in output and record, design `docs/design/phase-1/quality-integration/analysis-input.md`, retention review `docs/evidence/phase-1/quality-integration/input-retention-review.md`; pytest PASS) | IMPLEMENTED/TESTED |
| WP3 | Real re-analysis of AI-DLC v2.11.5 and v2.11.4 with prompt v2, verification pass, before/after comparison | IMPLEMENTED_PENDING_HUMAN_REVIEW (evidence `docs/evidence/phase-1/quality-integration/aidlc-reanalysis/`: `analysis-output/*.json`, `verification.md`, `comparison.md`; both ACCEPTED with 6 of 6 chunks analyzed and integration; v2.11.4 lines 211 to 246 unread by budget; 6 CONTEXTUAL_IMPACT items, no DIRECT_IMPACT; model UNKNOWN; verification is an AI cross-check by the same agent family, not independent-model; human fact check NOT_DONE) | IMPLEMENTED/TESTED (mechanics only; fact accuracy not measured) |
| WP5 | Scheduled Task integration with the agentic path (14-step flow, NO_UPDATES skip, session cap, no template fallback) | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/scheduled-tasks/{aidlc,kiro}.json`, `run-prompt.md`, `README.md`, new `adp.cli plan` / `pipeline.plan_only`, tests `tests/adp/test_adp_scheduled_task.py`, evidence `docs/evidence/phase-1/quality-integration/scheduled-task-dry-run.md`; status stays NOT_REGISTERED, enabled false; real scheduler run NOT_EXECUTED) | IMPLEMENTED/TESTED (synthetic only) |
| WP4 | Kiro product divisions (Crew only verified); package, division, source availability, collection state and review eligibility reported separately | IMPLEMENTED_PENDING_HUMAN_REVIEW (design `docs/design/phase-1/quality-integration/kiro-product-division.md`, `src/adp/division.py`, `packages/kiro/package.json` divisions, validation in `package.py`, reports from `pipeline.py` and `agentic.py`, tests `tests/adp/test_adp_division.py`; Gate unchanged; Crew OK never gives package COMPLETE; no human approval recorded) | IMPLEMENTED/TESTED (synthetic; real Crew collection NOT_EXECUTED beyond one read-only page) |
| WP6 | Publication boundary re-review | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/design/phase-1/quality-integration/publication-boundary-review.md`; marker binds `reviewed_content_sha256` and `reviewed_record_sha256`; marker file still does not prove human approval; commit `46aef42`) | IMPLEMENTED/TESTED |
| WP7 | Dependency triage re-check and UI browser check steps | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/npm-audit-triage.md`, `docs/ops/ui-browser-check.md`; browser check NOT_EXECUTED, Chromium download failed; nothing upgraded; commit `f1a2a0c`) | IMPLEMENTED/TESTED (docs) |
| WP8 | Final integration verification and final report | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/design/phase-1/quality-integration/final-report.md`; new check `tests/adp/test_adp_integration_evidence.py`; counts at the tested parent SHA named in that report: pytest 674 passed + 789 subtests, vitest 87, build 12 pages, astro check 0 errors; real scheduler run, real deploy, browser viewport test NOT_EXECUTED) | IMPLEMENTED/TESTED |

Mapping for this mission: WP1 and WP2 commit `13ad842`, WP3 `c9b5f62`, WP5 `576628e`, WP4 `7599a56`, WP6 `46aef42`, WP7 `f1a2a0c`, WP8 the report commits. The WP numbers here differ from the feature ids in `.agents/tasks/task-quality-integration/` and from the functional table above (its WP4 is the publication boundary, here WP4 is Kiro divisions).

Open from the retention review: committed `analysis-input` bundles under `docs/evidence/phase-1/functional/` hold about 10 KB of cut upstream lines per AI-DLC version. Option C (replace after WP3 with a manifest) is recommended and needs a decision. Nothing was deleted and no history was rewritten. [Update: option C was applied in the Pre-Acceptance Finalization WP1 below, as a new commit; a human has not approved it.]

Review follow-up (2026-12-09-221700): findings 1, 2 and 6 fixed or pinned by tests (`_claims_verification` sentence scope, `analyze-prepare --repo`, deploy order test; 6 new tests). Findings 3 (quote volume), 4 (retention) and 5 (Kiro divisions need sources before the scheduled task is registered) are human decisions, recorded in section 15 of the quality-integration final report. Nothing here is human-approved.

## Pre-Acceptance Finalization (task-pre-acceptance)

Limited finalization before the acceptance test (independent review 94/100, CONDITIONAL PASS). No large feature, no extra PoC. Final report: `docs/design/phase-1/pre-acceptance/final-report.md` (it names the tested SHA; counts there are the currently valid results, older counts in earlier reports stay as history). No task here is human-approved.

| WP | Content | Status | Class |
|---|---|---|---|
| WP1 | Quote volume standard (200 chars per quote, 1,500 per record, no unused or duplicate quotes, trace data kept; **a project standard, not a legal limit**) and retention option C (three old `analysis-input` bundles deleted in a new commit, replaced by `docs/evidence/phase-1/quality-integration/input-retention-manifest.json`; hash no longer recomputable; files stay in Git history; no rewrite, no force push) | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/design/phase-1/pre-acceptance/quote-policy.md`, `src/adp/agentic.py` `_check_quote_policy`, commits `081822e`, `9db23b5`; option C is applied by the agent, a human has not approved it) | IMPLEMENTED/TESTED |
| WP2 | Known defects: empty or unknown coverage accepted, remote failure missing from the run prompt, Scheduled Task target repository, dry-run data mixed with published data | IMPLEMENTED_PENDING_HUMAN_REVIEW (`_check_coverage`, `src/adp/scheduled.py` and `adp.cli scheduled-check`, `run-prompt.md` and definitions (`FAILED_REMOTE_STATE`, `FAILED_REPO_MISMATCH`), `local_dry_run` marker in site data and `publish-check` `LOCAL_DRY_RUN`; tests in `tests/adp/test_adp_pre_acceptance.py` and `test_adp_publish_check.py`; real remote and GitHub delivery re-checked by code and fake-client tests only, no new PoC) | IMPLEMENTED/TESTED |
| WP3 | Final AI-DLC v2.11.5 and v2.11.4 analysis; v2.11.4 lines 211 to 246 read; weak CONTEXTUAL items dropped; bilingual review table | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/evidence/phase-1/pre-acceptance/aidlc-final/`, review table `review-table.md`, both outputs ACCEPTED by `analyze-ingest`, Gate REVIEW; model UNKNOWN; same-agent reading, not independent; fact accuracy unconfirmed; human fact check NOT_DONE) | IMPLEMENTED/TESTED (mechanics only) |
| WP4 | Kiro package: division scheme kept (only Crew verified), Kiro Completeness Gate not weakened, Kiro Scheduled Task not registered, AI-DLC early operation possible but **not** the original two-package MVP completion or Public Beta start condition | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/ops/scheduled-tasks/README.md`, `docs/design/phase-1/quality-integration/kiro-product-division.md`; final human approval pending) | IMPLEMENTED/TESTED (docs, config tests) |
| WP5 | Acceptance preparation: local steps in `docs/ops/ui-browser-check.md`; npm audit re-triage with decision input in `docs/ops/npm-audit-triage.md` (8 findings, no major upgrade) | IMPLEMENTED_PENDING_HUMAN_REVIEW (browser viewport test NOT_EXECUTED, Chromium unavailable) | IMPLEMENTED/TESTED (docs) |
| WP6 | Final regression and reconciled reports | IMPLEMENTED_PENDING_HUMAN_REVIEW (`docs/design/phase-1/pre-acceptance/final-report.md`; older reports carry a pointer note) | IMPLEMENTED/TESTED |

Resolved here from earlier open items: quote volume (Quality final report 15 item 3) and retention option C (item 4) are implemented as above and still await a human decision to accept; `_check_coverage` empty or unknown status (noted as deferred) is fixed; v2.11.4 lines 211 to 246 are now read. Still open: Kiro daily failure noise (item 5, Kiro Scheduled Task stays unregistered), `adp-local-dry-run` markers are now in exported site data, the old `aidlc-reanalysis/` outputs keep their larger quote volume as history.

**Operation scope.** An AI-DLC early operation (only `aidlc.json` registered by a human after T6.4) does not satisfy the MVP completion condition (two packages implemented, real-data pass for each) or the Public Beta start condition in `docs/design/phase-1/m1/requirements.md` section 5. Final human approval stays pending and is not recorded.

## M7 (outside this mission)

Public Beta start and 14-day stability are human-gated. See `docs/design/phase-1/m1/requirements.md` section 5.

## Dependency summary

T1.x then T2.2 to T2.10, then M3 and M4 in parallel where inputs exist, then M5 and M6. Human tasks (T1.6, T3.2, T3.6, T3.8, T4.6, T4.7, T5.3, T5.4, T6.6, T6.7) do not block unrelated implementation tasks.

### Human Gates by decision timing

Status: IMPLEMENTED (this table exists). **Every row is NOT_APPROVED. `HUMAN_APPROVED` is not set for anything.** 「推奨判断」は既存の文書の推奨に従った **RECOMMENDATION (agent)** であり、決定ではない。Task ID は上の表から取った。Task ID がない項目は「—」とし項目名を書く。行の分類(A、B、C)は文書の前提条件の読み方による INFERENCE(例: Scheduled Task は PR #16 のマージ後でないと登録できない、`runbook` 1(a))。「人間が実施する操作」は人間が行うもので、agent は行わない(Scheduled Task の登録と実行、実 PR の配送、Pages・Discussions・giscus の有効化、Ruleset の変更、情報源の有効化を含む)。参照先のパスはすべてリポジトリのルートからの相対パス。最終報告 `docs/design/phase-1/final-content-refinement/final-report.md` section 12 からここへ戻れる。

分類: **A** PR #16 のマージ前に必要な判断 / **B** AI-DLC 先行運用の開始前に必要な判断 / **C** Public Beta 公開前に必要な判断。AI-DLC の先行運用だけでは MVP 開発完了も Public Beta 開始の条件も満たさない(`docs/ops/scheduled-tasks/README.md` の冒頭、`docs/design/phase-1/m1/requirements.md` section 5)。

#### A. PR #16 のマージ前に必要な判断

| 状態 | Task ID | 判断内容 | 推奨判断 (RECOMMENDATION, agent) | 判断理由 | 参照先 | 未承認の場合の影響 | 人間が実施する操作 |
|---|---|---|---|---|---|---|---|
| NOT_APPROVED | T4.3 の一部(ブラウザ表示の受入。「—」: 受入テストの項目名) | ブラウザでの受入確認(最新 HEAD、ja/en、クイックサマリー、根拠リンク、360/375/768/1440 px、giscus 無効表示) | 確認チェックリストをすべて実施し、結果を記録してからマージを判断する | agent は Linux の sandbox でブラウザを実行できず、表示と幅の確認は NOT_EXECUTED。この確認は人間にしかできない | `docs/ops/ui-browser-check.md`(「Acceptance check on your own machine」) | 表示の不具合や横スクロールが未確認のままマージされる。分析の内容の確認も始まらない | Mac の Terminal で同 doc の手順 2 から 6 を実行(`git rev-parse HEAD` を PR 本文の SHA と照合)。ブラウザで http://localhost:4321/ を開きチェックボックスを埋め、日付、ブラウザ、SHA と一緒に PR のコメントに書く |
| NOT_APPROVED | —(AI 分析の人間による事実確認) | AI-DLC v2.11.5 と v2.11.4 の分析の事実の正確さの確認 | 先に `review-table.md` の N-1、N-2、N-4 とクイックサマリーの 16 行を固定コミットの permalink で確認する。全 claim(121 件)の確認は公開前(C)の PR レビューで行う | 分析は agent が書き、確認は同じ agent と Crew(単一 agent、全 claim の 1 件ずつの確認ではない)のみ。事実の正確さは `UNCONFIRMED_PENDING_HUMAN_REVIEW` | `docs/evidence/phase-1/final-refinement/aidlc-final/review-table.md`、`docs/design/phase-1/final-content-refinement/final-report.md` section 10 と 11 | 公開用データに人間の確認の根拠がない。マージ自体は preview data のままなので公開はされない | `review-table.md` を開き、各行の permalink を GitHub で開いて引用または範囲と claim が一致するか読み、最後の列(人間の確認)に記入してコミットするか、PR コメントに結果を書く |
| NOT_APPROVED | —(追加参照の許可: 正確な 3 パスと最大 5 ファイル) | `packages/aidlc/package.json` の `supplement_paths`(`core/scopes/aidlc-infra.md`、`core/aidlc-common/stages/operation/environment-provisioning.md`、`core/tools/aidlc-doctor.ts`)と `supplement_max_files` = 5 を残すか戻すか | 3 パスと 5 を残す。`core/` 全体や `core/tools/` は許可せず、追加は 1 パスずつ指示を記録して行う | 利用者の明示の指示に基づく。doctor の `.ts` は凍結した適格性文書(M1)の文言の外で、MIT-0 の同じリポジトリのファイル。数は上限であって目標ではない | `docs/ops/agentic-analysis-instructions.md` section G、`docs/evidence/phase-1/final-refinement/aidlc-final/input-manifest.json`、`docs/design/phase-1/m1/source-eligibility.md` | 戻す場合は doctor を使った v2.11.5 と `core/` を使った v2.11.4 の分析を再生成する必要がある(作業が増える)。残したままでも承認の記録はない | 残す場合: PR で承認コメントを書く。戻す場合: `packages/aidlc/package.json` から該当パスを削除する変更を新しい PR で行い、分析の再生成を依頼する |
| NOT_APPROVED | —(引用基準) | 1 引用 200 文字、1 レコード 1,500 文字を自主基準として受け入れるか | 自主基準として受け入れる。法的に安全な上限ではなく、ライセンスの判断は別に人間が行う、と読んで受け入れる | 文字数は適切さを保証しない。必要な範囲に限り出典を示し全文の転載と翻訳を避ける方針と合わせて使う | `docs/design/phase-1/pre-acceptance/quote-policy.md`(冒頭の「project standard」の注記と、71 行目付近の Old inputs の項)、`src/adp/agentic.py` の `_check_quote_policy` | 基準を使い続けても人間の合意がないまま。変更する場合は検証コードとテストの変更が必要 | 受け入れる場合: PR に承認コメントを書く(この repository は承認記録を作らない)。数を変える場合は `quote-policy.md` と検証コードを新しい PR で変更する |
| NOT_APPROVED | —(Option C: 旧 `analysis-input` 3 ファイルの置換) | 旧入力 3 ファイルを manifest に置き換えた(agent が新しい commit で適用済み)ことを受け入れるか | 受け入れる(tasks.md が Option C を推奨)。履歴は書き換えず、ファイルは Git の履歴に残る。元に戻すなら `git revert` の新しい commit | 旧入力は 1 バージョンあたり約 10 KB の切り出した上流の行を含んでいた。hash は再計算できなくなる | `docs/design/phase-1/pre-acceptance/quote-policy.md`、`docs/evidence/phase-1/quality-integration/input-retention-review.md`、`input-retention-manifest.json` | 方針として維持されるが、正式な承認の記録はない。上流の行が履歴に残る状態も続く | 受け入れる場合: PR に承認コメント。拒否する場合: 旧入力を戻す新しい commit を依頼(履歴の書き換えは行わない) |
| NOT_APPROVED | —(npm audit の残存リスク) | 8 件の脆弱性(astro、vitest など、すべて SemVer-major の修正)を条件付きで受容するか | 条件付きの受容(7 条件)。astro 7 と vitest 5 への更新は別タスク。Public Beta 開始前までに再確認 | 公開物は静的 HTML と CSS で vitest を含まない。助言が示す機能(SSR、画像、MDX など)は使っていない(grep で確認、助言本文は未読の INFERENCE)。`build.yml` は PR のコードを実行するが secrets はない | `docs/ops/npm-audit-triage.md`(「Recommended acceptance conditions」) | 残存リスクの受容がないまま CI の PR 実行を続ける。条件 3(外部の初回の貢献者の承認設定)は現在値 UNKNOWN | GitHub の Settings → Actions → General で、初回または fork の貢献者の workflow 実行に承認を求める設定を確認する(画面の表記は UNKNOWN)。受容する場合は PR に条件を採用するコメント。`npm audit` の再実行は `cd site && npm audit --json` |
| NOT_APPROVED | —(撤回設計の確認) | 公開済み項目をすべて撤回する設計(`withdrawn_all` と `withdrawal` ブロック、`human_review` マーカー)を確認する | 設計を確認する。`NO_PUBLISHED_INDEX` と `EMPTY_INDEX` の拒否は維持し、実際の撤回の運用は人間が行う | 空の公開データは「撤回された」と「何もない」を区別できず、誤った情報が公開サイトに残る危険があるため | `docs/ops/publication-boundary.md`(「Withdrawing every published item」)、`docs/design/phase-1/content-quality-improvement/final-report.md`(撤回の設計、WP6)、`tests/adp/test_adp_withdrawal.py` | 撤回の手順が人間に確認されないまま公開運用に入る。実際のデプロイでの撤回は NOT_EXECUTED | 同 doc の手順を読み、`publish-check --previous-index` の使い方を確認する。確認したら PR にコメントを書く |
| NOT_APPROVED | T1.6(M1 の承認と H-1 から H-8) | M1 の文書の承認と、未決事項 H-1 から H-8 の解決または受容 | H の暫定の扱いを受け入れる: H-1 無効のまま、H-3 正式版のみ、H-5 `en`、H-6 公開しない、H-7 仮の名称で公式ロゴなし、H-8 夜間開発では行わない | T3.2、T3.8、T5.4 が T1.6 に依存する。暫定の扱いは M1 の文書にある | `docs/design/phase-1/m1/requirements.md` section 7、`.kiro/specs/phase1-mvp/tasks.md` の T1.6 行 | M1 が承認されず、T3.2、T3.8、T5.4 が進まない | 各 H の項目に対し、受け入れるか変更するかを PR のコメントか `requirements.md` の変更の PR で記録する |
| NOT_APPROVED | T3.2(実データ検証の対象、H-2) | 実データの対象を AI-DLC(正式版、メタデータと git ファイルのみ)とする | AI-DLC を先に実施(Option A: AI-DLC first)とする | AI-DLC は必要な情報源がすべて適格で、外部の許諾待ちがなく、Gate に触れない | `docs/design/phase-1/quality-integration/kiro-product-division.md`(Recommendation)、`.kiro/specs/phase1-mvp/tasks.md` T3.2 | 先行運用の対象が決まらない(agent の既定のまま) | PR に H-2 の決定をコメントで記録する。変更する場合は理由を書く |
| NOT_APPROVED | —(PR #16 のマージ) | Draft PR #16 をレビューしてマージするか | 上の A の各項目とブラウザ受入が済んでからマージする。マージは人間が Ruleset の下で行う | 先行運用の Scheduled Task は main のコードだけを使う(各回の clone で `HEAD` と `origin/main` を比較する)ため、マージが前提 | `docs/ops/scheduled-tasks/README.md`(runbook 1(a))、`docs/ops/publication-boundary.md` | 未マージのままでは Scheduled Task を登録できず、先行運用に進めない | GitHub で PR #16 を Ready for review にし、差分と上の A の結果を確認して、人間がマージする(agent はマージも承認もしない)。マージ前に最新 HEAD の SHA が PR 本文と一致することを確認 |

#### B. AI-DLC 先行運用の開始前に必要な判断

| 状態 | Task ID | 判断内容 | 推奨判断 (RECOMMENDATION, agent) | 判断理由 | 参照先 | 未承認の場合の影響 | 人間が実施する操作 |
|---|---|---|---|---|---|---|---|
| NOT_APPROVED | —(Kiro パッケージの段階的運用) | Kiro を 1 パッケージ・5 区分(IDE、CLI、Web、Crew、Powers)のまま、AI-DLC だけ先に運用する(A)、Kiro を段階的に足す(B)、両方が揃うまで待つ(C)のどれにするか | **A を今、B を準備、C を最終形**。`kiro.json` は登録しない。Kiro の Completeness Gate は弱めない | A だけが外部の回答待ちなしに必要な情報源がすべて適格。B は Crew が Kiro 全体と読まれる危険が最大で、先に 2 つの人間の判断が要る。C は MVP 完了の条件で、待つと全運用が遅れる | `docs/design/phase-1/quality-integration/kiro-product-division.md`(Recommendation、Options)、`docs/ops/scheduled-tasks/README.md` の冒頭 | 先行運用の範囲が決まらない。`kiro.json` を誤って登録すると毎日失敗する(各区分に情報源がないため) | PR に「A を採用、`kiro.json` は登録しない」とコメントする。B に進む場合は Kiro パッケージの定義(Crew スコープに再定義するか 5 区分すべて必須か)と Crew の rc の扱いを別途決める(C の行) |
| NOT_APPROVED | T5.4(プレリリースの扱い、H-3) | `prerelease_policy=EXCLUDE_MVP`(正式版のみ)を承認するか変更するか | 正式版のみ(`EXCLUDE_MVP`)を承認する | agent の既定で、H-3 の暫定の扱いと同じ。30 件のプレリリースを実データの出力から除く。最初のデプロイ前に確認が必要と tasks.md に書かれている | `.kiro/specs/phase1-mvp/tasks.md` T5.4、`packages/aidlc/package.json` の `prerelease_policy_note` | 先行運用でプレリリースの扱いが agent の既定のまま。変更が後から要ると既存の出力と整合しない | 承認する場合: PR にコメント。変更する場合: `packages/aidlc/package.json` の `prerelease_policy` を変更する PR(人間のレビュー付き)を出す |
| NOT_APPROVED | T5.3(AI-DLC の情報源の有効化) | `sources.json` の AI-DLC の情報源を有効化するか | PR #16 のマージ後に、REQUIRED の `aidlc-tags` と `aidlc-release-meta` だけを有効化するレビュー済み PR を出す。本分析が使った AUXILIARY の `aidlc-git-files` も有効にするかは runbook に記載がなく UNKNOWN(人間が判断)。`aidlc-release-notes` は有効化しない(本文は使わない) | 先行運用に必要なのは REQUIRED の 2 つ。有効化は人間が `enabled`、`enabled_at`、`enabled_by` を設定する(agent は設定しない) | `docs/ops/scheduled-tasks/README.md`(runbook 1(c))、`sources.json`、`docs/design/phase-1/m1/source-eligibility.md` | 情報源が無効のままでは Scheduled Task は `NOT_ENABLED` で終わる。現在 0 件が有効 | `sources.json` の該当エントリの `enabled` を `true`、`enabled_at`、`enabled_by`(自分の名前)を設定する PR を出し、人間がレビューしてマージする。他の情報源は触らない |
| NOT_APPROVED | —(Ruleset の再確認。手順は T6.4) | 最終 Ruleset で未承認のマージが拒否されることの再確認 | Scheduled Task の登録前と、デプロイ変数を有効にする前に、手順の全項目が PASS になるまで確認する | 本番設定の前に実施する条件(requirements section 5)。agent は設定を変更しない | `docs/ops/ruleset-recheck.md`、`docs/design/phase-1/m1/requirements.md` section 5 | 保護が不十分なまま自動の PR が main に影響する危険。T6.6 に進めない | `OWNER/REPO` を `nobu-13/agentic-dev-pulse` にして、同 doc の `gh api repos/OWNER/REPO/rulesets` など 8 項目を人間が実行し、結果を記録する。不足があれば GitHub の Settings → Rules → Rulesets で人間が直す |
| NOT_APPROVED | T6.6(Scheduled Task の登録) | AI-DLC の Scheduled Task を 1 つ登録するか | 上の条件(PR #16 のマージ、Ruleset 再確認、AI-DLC 情報源の有効化)が済んでから `aidlc.json` だけを登録し、`DELIVERY_MODE: DRY_RUN` のままにする。スケジュールは `0 21 * * *` UTC の提案を人間が最終決定する | 1 日 1 回以内。最初は何も GitHub に書かない dry run で結果を確認する | `docs/ops/scheduled-tasks/README.md`(runbook 1 と 2)、`docs/ops/scheduled-tasks/aidlc.json`、`run-prompt.md` | 自動の収集と分析が始まらない。Kiro Web の画面と項目名は UNKNOWN | Kiro Web で人間がタスクを作成し、`run-prompt.md` の `<PACKAGE>` と `<OWNER/NAME>` を置き換えて貼り付ける。結果は `plan-summary.json` などを読む |
| NOT_APPROVED | —(実 PR の配送) | 実際の PR を作る配送(`--execute`)を許可するか | 先行運用の最初は `DELIVERY_MODE: DRY_RUN` のままにする。実 PR は、dry run の結果を確認してから人間が `EXECUTE` に変える | 実 GitHub の PR の経路は一度も実行されていない。Kiro Web の agent がブランチと PR を作成できるかも UNKNOWN | `docs/ops/scheduled-tasks/README.md`(runbook 8、delivery step)、`docs/ops/publication-boundary.md` | dry run のままだと PR は作られず、人間は `delivery-result.json` の `DRY_RUN_OK` を読むだけになる | 許可する場合: タスクの `DELIVERY_MODE` を `EXECUTE` にし、タスクの環境に `ADP_ENABLE_REMOTE_WRITES=1` を設定する(人間のみ)。最初の PR は手動で確認する |

#### C. Public Beta 公開前に必要な判断

| 状態 | Task ID | 判断内容 | 推奨判断 (RECOMMENDATION, agent) | 判断理由 | 参照先 | 未承認の場合の影響 | 人間が実施する操作 |
|---|---|---|---|---|---|---|---|
| NOT_APPROVED | T3.6(実データの PR の人間によるレビュー) | 実データの PR の分析のレビューを記録し、指標 2 の標本を取る | 先行運用で最初の実 PR が出たら、全 claim の引用と permalink を確認してから記録する | agent と Crew の確認は人間の確認の代わりにならない。公開前に人間の確認が必要 | `docs/ops/scheduled-tasks/README.md`(runbook 6 と 7)、`docs/ops/publication-boundary.md`、`docs/design/phase-1/m1/quality-metrics.md` | 公開用の `human_review` マーカーの根拠がない。公開データにできない | PR のブランチで reviewer の編集(マーカーとダイジェスト)を人間が手で加え、`PYTHONPATH=src python3 -m adp.cli publish-check` が PASSED になるのを確認してからマージする |
| NOT_APPROVED | T3.8(Kiro 公式サイトの有効化、H-1)。あわせて「—」: Kiro パッケージの定義 | `kiro.dev` の公式サイトを情報源にするか。Kiro パッケージを Crew スコープに再定義するか、5 区分すべて必須のままにするか。Crew の rc の扱い | `kiro.dev` は書面の許諾または文書化した人間の判断があるまで有効にしない。B の段階運用に進む前に、パッケージの定義と rc の扱いを決める | 利用条件が CONDITIONAL で、機械取得が許されるか UNKNOWN。有効にしないと Kiro のパッケージは COMPLETE にならず、Kiro の記録はすべて Gate で BLOCK される | `docs/design/phase-1/m1/source-eligibility.md`、`docs/design/phase-1/quality-integration/kiro-product-division.md`(Not decided)、`docs/design/phase-1/m3/kiro-crew-eligibility.md` | 2 パッケージの条件(MVP 開発完了と Public Beta 開始)を満たせない。AI-DLC だけの運用は続く | AWS または Kiro の窓口に問い合わせるか、文書化した判断を PR で出す。有効化は `sources.json` の変更を人間がレビューして行う |
| NOT_APPROVED | T4.6(GitHub Pages の有効化) | GitHub Pages を有効にして公開するか | 公開しない。上の A、B、C の確認と実データの人間のレビューが済み、最初の公開用データが `main` にマージされた後に有効にする | デプロイは `ADP_REQUIRE_PUBLISHED=1` でプレビューを拒否し、`data/site-data` がない間は失敗するよう作ってある | `docs/ops/publication-boundary.md`、`docs/ops/scheduled-tasks/README.md`(runbook 9)、`.github/workflows/deploy-pages.yml`、`docs/ops/ruleset-recheck.md` | サイトは公開されない(意図どおり) | GitHub の Settings → Pages で人間が有効にし、Settings → Secrets and variables → Actions → Variables に `ADP_PAGES_DEPLOY_ENABLED=true` を設定し、Actions で `deploy-pages` を `main` から手動実行する。止めるには変数を削除する。注意: tasks.md の T4.6 の行は `ADP_SITE_DATA_DIR` と書いているが、現在の workflow は `ADP_SITE_DATA=../data/site-data` を使う(古い記述の可能性: INFERENCE)。runbook 9 と ruleset-recheck の「T4.7 前」は、T4.7(商標)ではなく T4.6 を指すと読める(INFERENCE) |
| NOT_APPROVED | T4.7(名称と商標の確認、H-7) | サイトの名称、ロゴ、商標の確認 | 仮の名称(リポジトリ名)を使い、公式ロゴは使わない。Public Beta 前に名称を確認する | 非公式を明示する方針。確認なしでは公開の条件を満たさない(requirements section 5) | `docs/design/phase-1/m1/requirements.md` section 7(H-7)と section 5 | Public Beta 開始の条件を満たさない | 名称の使用と非公式の明示を確認し、結果を PR に記録する。名称を変えるときは `site/` の設定を変更する PR を出す |
| NOT_APPROVED | T6.7(Discussions と giscus の有効化) | GitHub Discussions と giscus を有効にするか | 公開前まで無効のままにする。Public Beta の開始時に管理者アカウントでの投稿確認を済ませる | 現在 `giscus.enabled = false` で、外部スクリプトは読み込まない。有効にするには別の実装とテストの変更がいる | `docs/ops/discussions-giscus-setup.md`、`site/src/config/community.ts`、`docs/community/policy.md` | コメント欄は表示されない(無効の案内のみ)。Public Beta の条件の giscus の確認が満たせない | リポジトリの Settings → General → Features で Discussions を有効にし、カテゴリを作り、giscus のアプリを入れ、同 doc の手順 5 のとおり `site/src/config/community.ts` の値を設定し `enabled: true` にする変更とサイトテストの更新を PR で出す |
| NOT_APPROVED | M7(Public Beta の開始と最終承認。Task ID なし) | Public Beta を開始してよいか、14 日間の運用の安定性の確認を始めてよいか | 上の A、B、C の各項目が済み、実データの人間のレビューと日英の公開が済んでから判断する | MVP 開発完了は、正確性や運用の安定性を意味しない(requirements section 5) | `docs/design/phase-1/m1/requirements.md` section 5 | Public Beta は始まらない | 人間(運営)が条件の表を確認し、判断を記録する |

注: 上の表のどの行も承認されていない。agent は、Scheduled Task の登録と実行、実 PR の配送、Pages・Discussions・giscus の有効化、Ruleset の変更、情報源の有効化を行っていない。

## Review follow-up (semantic review 2026-12-08-144450)

- Re-run safety: the CLI loads `data/` (`--data-dir`) as `published` and, with `--repo`, reads open PR and orphan branch sets (read-only) for the plan and the Gate.
- Gate rejects v1 records (`schema.record`). A non-COMPLETE package with records is BLOCK (`completeness.failed`). Partial with no records stays REVIEW.
- `evidence_rate` is NOT_MEASURED. The old 100% was structural. The stored `metrics.json` in `docs/evidence/phase-1/m3/` was edited to NOT_MEASURED (`NOT_YET_RUN`) and a test checks it.
- `PrivateStore.cleanup` deletes only roots it created. Write calls that return 404 raise `REMOTE_WRITE_FAILED`. The c4 inference ignores negated "breaking" text.
- Not done: the `github-pages` environment branch rules are a repository setting. A human must verify them (add to the Ruleset recheck). `adp-local-dry-run` override markers are still absent from exported site data; the run summary records them.

## Operational Readiness (status; final report `docs/design/phase-1/operational-readiness/final-report.md`)

Status words stay apart: IMPLEMENTED (code or docs exist), VERIFIED (a check ran in this task), HUMAN_APPROVED (a human decided). **HUMAN_APPROVED is not set for anything below.**

| WP | Content | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP1 | `adp.cli deliver` (dry run default; `--execute` plus `ADP_ENABLE_REMOTE_WRITES=1`; refuses local dry-run and synthetic data for writes); `delivery_run.py`; `GhApiRemote.read_main_file` and blob `sha` on update of an existing file; `analyze-ingest --repo` reads remote main state like `analyze-prepare`; STEP 12 in `run-prompt.md`, `aidlc.json`, `kiro.json`, README | yes | fake remotes and fake runner only (`tests/adp/test_adp_delivery_run.py`); real GitHub write NOT_EXECUTED | no |
| WP2 | AI-DLC v2.11.5 and v2.11.4 re-read with context, pinned to upstream commit SHAs, 15 listed changes (10 corrected, 3 added, 2 removed) in `docs/evidence/phase-1/operational-readiness/aidlc-final/` | yes | pins and file hashes fetched and compared; validator ACCEPTED, Gate REVIEW; same-agent reading, not independent | no (human fact check NOT_DONE) |
| WP3 | Delivery PR carries record store, site-data detail and merged index; `publish-check` `RECORD_STORE_MISMATCH`; map and reviewer steps in `docs/ops/publication-boundary.md`; preview procedure in `docs/ops/ui-browser-check.md` | yes | preview build 12 pages, deploy-path refusal, static HTML check; browser layout NOT_EXECUTED | no |
| WP4 | Kiro product division operating policy: source table per division, options A (AI-DLC first), B (Kiro in stages), C (both ready), recommendation A now, B prepared, C end state; findings on package-specific names in common modules; `tests/adp/test_adp_extensibility.py` (4 tests). In `docs/design/phase-1/quality-integration/kiro-product-division.md` | yes | grep of `src/adp`, `schemas`, `site/src`; 4 new tests; kiro.dev not fetched; sources not enabled | no (recommendation only) |
| WP5 | Human runbook (13 situations) and new-package checklist in `docs/ops/scheduled-tasks/README.md`; npm audit re-check and recommended conditional risk acceptance in `docs/ops/npm-audit-triage.md`; quote standard and retention option C statements in `quote-policy.md` | yes | `npm audit` re-run: 8 findings unchanged; CLI names and flags read from `src/adp/cli.py`; the procedures themselves not executed | no (recommendation only) |

Tests at the last code change (`92e623a6c397ceedfe94ef7153f6c92e144fd9e5`): pytest 755 passed (789 subtests), vitest 87, `astro build` 12 pages, `astro check` 0 errors, `ruff --select F,E9` pass, `publish-check` REJECTED `NO_PUBLISHED_INDEX` (expected). Later commits are docs only.

Still not done and for a human: enabling real PR delivery, the reviewer-edit helper, source enabling, Scheduled Task registration (T6.6), Pages (T4.7), Discussions and giscus (T6.7), AI-DLC fact check, browser check, npm audit decision, option C and quote standard acceptance, Kiro package definition (H-1), final approval.

### Content Quality Improvement (run 3 of 3: final; status)

Triggered by the independent content review (single agent, not a blind review, no human approval): MINOR_REVISION_REQUIRED, P0 0, P1 5. Status words stay apart: IMPLEMENTED (code or docs exist), VERIFIED (a check ran in this task), HUMAN_APPROVED (a human decided). **HUMAN_APPROVED is not set for anything below.** Run 1 built the engine. Run 2 (WP1) regenerated the two AI-DLC analyses under prompt v3. Run 3 read the two `core/` files, reduced NOT_ANALYZED, re-scored and wrote the final report `docs/design/phase-1/content-quality-improvement/final-report.md`. The earlier analyses in `docs/evidence/phase-1/operational-readiness/aidlc-final/` are kept and marked superseded.

| WP | Content | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP2 | Prompt v3. `analyze-prepare --supplement PATH@<commit or release>[:START-END]` (at most 3 files at that time, since content quality run A a per-package `supplement_max_files`, default 3, ceiling 5; 20,000 chars each, 40,000 total; paths = registry endpoints plus package `supplement_path_prefixes` plus, since run 3, exact `supplement_paths` (two `core/` files only); read at the release commit). Output `references[]` (reference links with `range_sha256`, `REF_UNVERIFIED`), `unknown_reason` and `checked_sources`. Issues and PRs: NOT_ELIGIBLE, no slot | yes | fake clients (`tests/adp/test_adp_content_quality.py`); a real prepare of v2.11.5 and v2.11.4 with `--supplement README.md@release:1-30` ran read-only (bundle only, outside git) | no |
| WP4 | CHANGELOG read at the tag commit; evidence carries `source_commit_sha`, `blob_sha`, line range, permalink; non-git sources keep url, `retrieved_at`, content hash; `verify-refs` (read only); `quote-policy.md` updated; site shows reference links and the short commit | yes | `verify-refs` on the existing 26 references: 14 MATCH (v2.11.5), 12 LINE_SHIFTED by exactly 100 lines (v2.11.4); all 26 quotes verbatim at their own commits; none carry pinning fields. Report in `docs/evidence/phase-1/content-quality/` | no |
| WP5 | Validator and Gate checks for v3 records: pinning, UNKNOWN reasons, AWS-term guard for DIRECT_IMPACT (BLOCK); CHANGELOG change coverage, condition words, ja/en marker differences (REVIEW). Instructions with a semantic checklist and an optional Kiro Crew review procedure (docs/ops/agentic-analysis-instructions.md) | yes | unit tests with synthetic data. Mechanical checks do not show that an analysis is correct; semantic review stays with the agent, a human or an optional reviewer | no |
| WP6 | Reviewed withdrawal of every published item: `withdrawn_all` index with a `withdrawal` block and a digest-bound marker; `NO_PUBLISHED_INDEX` and malformed data still rejected; `publish-check --previous-index`; site shows the withdrawn empty state; boundary doc and runbook updated | yes | `tests/adp/test_adp_withdrawal.py`, vitest build tests; a real deployment NOT_EXECUTED | no |

| WP1 | AI-DLC v2.11.5 and v2.11.4 regenerated under prompt v3 by the Kiro agent (model name UNKNOWN), run 3 final: both full CHANGELOG sections read at each version's own commit, plus supplements (v2.11.5: 3 documentation ranges; v2.11.4: `core/scopes/aidlc-infra.md` and `core/aidlc-common/stages/operation/environment-provisioning.md` read in full, plus a guide range). Claims 99 and 124; quotes 11 (795 chars) and 21 (1,451 chars); reference links 56 and 101; item units 64 and 92 mapped (cited 57 and 84, MINOR 2 and 2, NOT_ANALYZED 5 and 6, each group with a reason; run 2 had 29 and 45); DIRECT_IMPACT 0 and 2, CONTEXTUAL_IMPACT 1 and 2; UNKNOWN 6 and 7 (v2.11.4 has no SOURCE_UNAVAILABLE left). `guard_policy: off` for `infra` and what Environment Provisioning applies are FACT as documented; the unattended behavior at the code plan approval, the account used to apply (v2.11.4) and the doctor `status` value set (v2.11.5) stay UNKNOWN. Bilingual review table with the Crew P1 mapping and `self-evaluation.md` in `docs/evidence/phase-1/content-quality/aidlc-final/`: **self-score 85 (v2.11.5) and 89 (v2.11.4) of 100, target 90 not reached; previous self-score (run 2) 83 and 83**; residual P0 0, P1 0 by my reading, P2 R1, R3, R5, R6, R7 | yes | `analyze-ingest` ACCEPTED both, Gate REVIEW (only `review.unknowns`), 0 quality flags, `verify-refs` 189 of 189 MATCH, `tests/adp/test_adp_content_quality_wp1.py` (17 tests); behavior is as documented, aidlc was NOT_EXECUTED; the check was made by the same agent, not independent; the Crew's own P1 list is not in the repo, so completeness against it is UNKNOWN | no |

Tests at the last code or test change (`3858798`; code change `2886847`): pytest 821 passed (789 subtests), vitest 90, `astro build` 12 pages (default data, and against `ADP_SITE_DATA=../docs/evidence/phase-1/content-quality/aidlc-final/site-data`), `astro check` 0 errors; `ADP_REQUIRE_PUBLISHED=1` with that preview still refuses (preview marker, no `human_review` marker). Later commits are docs only (`docs/ops/ui-browser-check.md` points at the new preview data and keeps the old note as history; this file; the final report and its pointer notes). Engine change in run 3: exact-path `supplement_paths` (commit `2886847`).

Open human decisions (none set; `HUMAN_APPROVED` is not set): (1) confirm or revert the exact-path allowlist for two `core/` files (`docs/ops/agentic-analysis-instructions.md` section G; the frozen M1 `source-eligibility.md` was not edited); (2) quote policy changes (four-way distinction, reference links without stored text, 1,500-character record budget; `quote-policy.md`); (3) the withdrawal design (`NO_PUBLISHED_INDEX` and `EMPTY_INDEX` rejected, reviewed `withdrawn_all` index with a `human_review` marker bound to `withdrawal_digest`); (4) human fact check of both analyses; optional blind review by another model; (5) Scheduled Task registration, real delivery, Pages, source enabling, final approval.

Final report (run 3): `docs/design/phase-1/content-quality-improvement/final-report.md`. Still for a human: the decisions above.

#### Final Content Refinement (run A: engine, config, instructions; run B: analyses and final report; status)

Status words stay apart: IMPLEMENTED (code or docs exist), VERIFIED (a check ran in this task), HUMAN_APPROVED (a human decided). **HUMAN_APPROVED is not set for anything here.** Run A did not touch either analysis; run B (below the run A table) rewrote both and wrote the final report `docs/design/phase-1/final-content-refinement/final-report.md`.

| WP | Content | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP4 | Exact path `core/tools/aidlc-doctor.ts` added to `supplement_paths` of `packages/aidlc/package.json` (not the `core/tools/` prefix, not `core/`); per-package `supplement_max_files` (default 3, aidlc 5, validator accepts 1 to 5, hard ceiling 5 in `adp.pinning`); 20,000 chars per file and 40,000 in total unchanged; range slice `PATH@release:START-END` applies the per-file cap to the slice | yes | fake-client tests in `tests/adp/test_adp_final_refinement.py` (exact path accepted, siblings refused, ceiling, config validation, synthetic default 3, range of a file over the cap); no real fetch of the doctor file in run A | no (allowlist and count stay an open human decision, `docs/ops/agentic-analysis-instructions.md` section G) |
| WP2 | Three-layer output on the existing schema: optional `quick_summary` (Layer 1, ids of existing items, `action_needed`), Layer 2 = existing `fields`, Layer 3 = existing evidence; site shows Layer 1 first with links to items; `analysis-size` helper (`adp.cli analysis-size`, `quality.analysis_size`): body characters per language, ratio to the CHANGELOG section, repetition heuristic, metric only (not read by the Gate or the validator) | yes | pytest and vitest (below); metric run on the committed outputs only to see it work | no |
| WP3 | Instructions: section H (three layers, skeleton, 50 to 70 percent indicator, writing rules, quote/reference/summary/consideration recap), optional `scope` (`CHANGED_IN_VERSION` or `EXISTING_CONTEXT`) on items and claims, semantic checklist items 7 to 11 and 13; none is a BLOCK | yes | schema and merge tests; whether future analyses follow the rules is a semantic question, NOT_MEASURED | no |

Tests at the last code or test change (`173993b`): pytest 848 passed (789 subtests), vitest 93, `astro build` 12 pages, `astro check` 0 errors. Later commits are docs only. Old committed analyses without `quick_summary` still validate against the output schema (tested).

Run B (the user's mission: limited correction of remaining technical statements, better information volume and priority, reflection into future analyses; **not** a pursuit of 90 points). Triggered by the Crew's second independent review (single agent, not a human approval): v2.11.5 75 to 86, v2.11.4 74 to 88, P0 0, P1 0, MINOR_REVISION_REQUIRED. The Crew's N-1 to N-9 list is not in the repository except N-1, N-2 and N-4; the text of N-3 and N-5 to N-9 is UNKNOWN.

| WP | Content | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP1 | Technical corrections. N-1: v2.11.4 no longer says plan approval applies to every `infra` run; the scope file `core/scopes/aidlc-infra.md` (L14, L27) lowers plan approval for undirected work, and whether an unattended run is undirected work stays UNKNOWN with reason and checked sources. N-2: v2.11.5 doctor JSON `status` (`failed` / `warning` / `ok`, exit 2 for `invalid-config`, `usage` errors) is FACT as implemented, from `core/tools/aidlc-doctor.ts` L584-L739 at `30d674e` (739 lines, 31,288 bytes, blob `afd7834e`); not executed. N-4: `guard_policy: off` for `infra` is `scope: EXISTING_CONTEXT`, since 2.11.0, confirmed from the CHANGELOG at `61fdb12` line 379 | yes | read of the pinned files; `verify-refs` MATCH 171 of 171 | no |
| WP2 | Both analyses rewritten as consolidated three-layer outputs: claims 99 to 53 (v2.11.5) and 124 to 68 (v2.11.4); body EN 118 to 76 percent and 121 to 83 percent of the CHANGELOG section, JA 74 to 50 and 78 to 56; repeated JA sentences 9 to 0; `quick_summary` 8 items each; NOT_ANALYZED 5 and 6 to 0 (MINOR 12 and 8 with reasons; the 8 is the `change_coverage` count, the ingest mapping that counts each unit once reads 6, corrected from 6 after the final content check); important-changes checklist in `review-table.md` with no unexplained drop; self-score 87 and 89 (previous 85 and 89), not adjusted toward 90 | yes | `analyze-ingest` ACCEPTED both, Gate REVIEW (`review.unknowns` only), 0 quality flags, same-agent check, not independent | no |
| WP3 | Instructions: two practical rules (an older `CHANGELOG.md` entry as a supplement cited by link, never by quote; code slices written as "as implemented in the code at the pinned commit") and consolidation notes | yes | `docs/ops/agentic-analysis-instructions.md` | no |

Tests at the last code or test change (`610bb5ec7a643f61ac368bce706c4b8f09172e27`; run B changed no code or site file): pytest 864 passed (789 subtests; 16 new in `tests/adp/test_adp_final_refinement_wp1.py`), vitest 93, `astro build` 12 pages (default data and against `ADP_SITE_DATA=../docs/evidence/phase-1/final-refinement/aidlc-final/site-data`), `astro check` 0 errors; `ADP_REQUIRE_PUBLISHED=1` with that preview still refuses; `sources.json` has 0 enabled sources; no `docs/evidence/phase-0` diff. Later commits are docs only. Evidence: `docs/evidence/phase-1/final-refinement/aidlc-final/` (the content quality directory stays as history with a "superseded by" pointer). Browser viewport check NOT_EXECUTED. Still open for a human: keeping the three-file exact-path allowlist (adds `core/tools/aidlc-doctor.ts`) and the supplement count of 5, the fact check of both analyses, and the earlier open decisions listed above.

Final report (run B): `docs/design/phase-1/final-content-refinement/final-report.md`.

#### Post-Crew follow-up (after the Crew final content check, READY_FOR_HUMAN_ACCEPTANCE, REPORTED; not human approval)

| WP | Content | IMPLEMENTED | VERIFIED | HUMAN_APPROVED |
|---|---|---|---|---|
| WP1 | Quick-summary item 3 of v2.11.4 now carries the Copilot `--deny-tool` note with its conditions, item 3 of v2.11.5 states exit 2 for `invalid-config`; v2.11.4 MINOR count corrected to 8 in the reports (see final report section 3 note). Bundles re-ingested, hashes recomputed, review table regenerated | yes (commit `a27907e`) | `analyze-ingest` ACCEPTED both, Gate REVIEW, `verify-refs` 171 of 171 MATCH | no |
| WP2 | Crew final check recorded as REPORTED in the final report (section 11) and the evidence README; N-5 to N-9 kept as post-publication improvement candidates (text UNKNOWN) | yes | n/a (records a report) | no |
| WP3 | `docs/ops/ui-browser-check.md` rewritten as an executable macOS procedure with a browser checklist | yes | build with `ADP_SITE_DATA`, preview and dev URL `http://localhost:4321/`, refusal and `publish-check` run in the Linux sandbox; macOS and browser steps NOT_EXECUTED | no |
| WP4 | "Human Gates by decision timing" (A before the PR #16 merge, B before AI-DLC early operation, C before Public Beta), above under Dependency summary | yes | n/a | no (every row NOT_APPROVED) |

