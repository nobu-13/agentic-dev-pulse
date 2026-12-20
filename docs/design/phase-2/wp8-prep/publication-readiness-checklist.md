# WP8 Publication Readiness Checklist

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

Grounding: `src/adp/kiro_scope.py` (scope declaration, evaluation, publication contract), `src/adp/kiro_view.py` (view builder), `docs/ops/publication-boundary.md`, `docs/ops/publication-runbook.md`.

## 1. Current state

`kiro_view.build_view` raises `REAL_VIEW_NOT_SUPPORTED` unless `synthetic=True`. Synthetic views carry `data_origin` SYNTHETIC and are never written under `data/`. No real Kiro information has been collected or published. Real publication is a human decision.

## 2. Checklist (all unchecked)

### Permission

- [ ] PUBLISH is `PERMITTED` by the gate for each source in the view, with valid evidence.
- [ ] REDISTRIBUTE is `NOT_APPLICABLE` with its three conditions recorded, or `PERMITTED`. Quotes at most 200 characters, no raw bodies, no full translation, a link back.
- [ ] A summary that quotes or closely follows source text is treated as possible derivative use, and covered by the PUBLISH basis.

### Scope and completeness

- [ ] A scope declaration passes `validate_declaration` and is approved by a human (`approve`), state `PARTIAL_SCOPE_DECLARED`.
- [ ] The page shows the sentence "This list is not a complete record of Kiro changes." (`NOT_COMPLETE_SENTENCE`).
- [ ] Unsupported items carry one of `NO_SOURCE`, `TERMS_UNCONFIRMED`, `CLASS_UNKNOWN`, `NOT_YET_BUILT`.
- [ ] Coverage report matches the declaration (`verify_coverage_report`, `report_matches_plan`).
- [ ] `completeness` is `NOT_ASSERTED`.

### Data and quality

- [ ] The scoped quality gate (`run_gate_scoped`) passes with no non-waivable failure.
- [ ] View validates against `schemas/kiro-view.schema.json`. Items exist only with a valid declared scope (`ITEMS_WITHOUT_VALID_DECLARED_SCOPE` otherwise).
- [ ] No Phase 0 or Phase 1 evidence, and no AI-DLC data, changed (`git diff` against main).
- [ ] Real code change allowing a non-synthetic view is reviewed separately.

### Site

- [ ] Site build, `astro check` and site tests pass.
- [ ] Japanese and English text reviewed by a human.
- [ ] Deploy is a human action. Nothing here deploys.

## 3. Decision

Publication decision, date and approver are recorded by the human. Left blank.
