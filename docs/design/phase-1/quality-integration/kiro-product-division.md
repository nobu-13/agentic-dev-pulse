# Kiro product divisions inside the kiro package (WP4)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. No human approval is recorded. Labels: VERIFIED (observed in this repository or a test run), INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Decision (first candidate)

Kiro Crew is a division of the single `kiro` package, not a separate package. Divisions: `ide`, `cli`, `web`, `crew`, `powers`. Only `crew` is verified in this phase. The other four are declared, required for the package, and have no source mapped, so they report `NOT_COVERED`.

Why a division and not a package: the product Kiro is one subject for readers and Crew is one of its parts. A second package would let "Crew COMPLETE" be read as "Kiro COMPLETE" and would split one product page. The risk of the division design is the same misreading inside one package, so the package state is derived separately and can only be lowered (section 4).

Alternative not chosen: a `kiro-crew` package. It is simpler for the existing Gate but hides the missing divisions. It stays available if a human later prefers it. This is not decided here.

## 2. Requirements

| ID | Requirement |
|---|---|
| R1 | Package scope is stated apart from division scope. `whole_product_coverage` stays `false`. |
| R2 | Each division declares `required_for_package` and `verified_in_phase1`. |
| R3 | Source availability (enabled, disabled, none mapped) is reported per division. |
| R4 | Each division has its own collection state, computed with the unchanged `collection.completeness` over the division's sources only. A division with no source is `NOT_COVERED`. |
| R5 | The package collection state is computed over all sources, then lowered to `COLLECTION_PARTIAL` if it is `COMPLETE` while any required division is not `COMPLETE`. It is never raised. |
| R6 | Review eligibility is a per update flag, separate from every state above. It is not a publish permission and not an approval. |
| R7 | The Completeness Gate (`collection.completeness`, `plan.verify_plan`, `gate.run_gate`) is not relaxed. Records with a non-COMPLETE package state are still BLOCKed. |
| R8 | No `kiro.dev` source is enabled. A verified division may not contain a `kiro.dev` source. |
| R9 | No human approval is recorded by this feature. |

## 3. Acceptance criteria

| ID | Criterion | Test (`tests/adp/test_adp_division.py`) |
|---|---|---|
| A1 | Crew sources OK: crew division COMPLETE, package not COMPLETE. | `test_crew_ok_division_complete_but_kiro_package_not_complete` |
| A2 | All sources OK but a required division is not covered: package is `COLLECTION_PARTIAL`. | `test_all_sources_ok_but_required_division_not_covered_downgrades_to_partial` |
| A3 | Package is COMPLETE only when every required division is COMPLETE. | `test_package_complete_only_when_every_required_division_is_complete` |
| A4 | A division can be COMPLETE while the package is not. | `test_division_complete_is_independent_of_package_failure` |
| A5 | A disabled required division source shows in division availability, division state and package state. | `test_disabled_required_division_source_is_reflected_in_division_and_package` |
| A6 | A failed package state is not raised by the division layer. | `test_apply_never_upgrades_a_failed_state` |
| A7 | A Crew update is review eligible while `publishable` is false, and the Gate still BLOCKs its record. | `test_plan_only_crew_updates_reviewable_but_not_publishable`, `test_gate_still_blocks_records_while_package_not_complete` |
| A8 | Packages without `divisions` behave as before. | `test_package_without_divisions_is_unchanged`, the existing suite |
| A9 | Bad division config is rejected (shared source, unknown division, unassigned source, official site source in a verified division, no required division). | `test_division_validation_rejects_bad_config` |
| A10 | `sources.json` stays all `enabled=false`; Crew is enabled in memory only. | `test_real_registry_unchanged_and_kiro_dev_stays_disabled` |

## 4. Design

Config (`packages/kiro/package.json`):

- `divisions.<id>`: `required_for_package`, `verified_in_phase1`, `source_ids`, `note`.
- `package_wide_source_ids`: sources that no single division owns (the `kiro.dev` feeds, docs, and the generic GitHub sources). They count in the package state through the unchanged completeness rule and belong to no division.
- Every source id is in exactly one division or in `package_wide_source_ids` (validated in `package.validate_package` through `division.validate_divisions`).

Code (`src/adp/division.py`):

- `evaluate(cfg, collection, reg)` returns an `adp-division-report/v1` object: package scope, package wide sources, per division {scope, sources, `source_availability`, `collection_state`, `review_eligible`}, `base_package_state`, `package_state`, `blocking_divisions`, `package_complete`.
- `apply(cfg, collection, reg)` sets `collection.state` to the report's package state. This is the only mutation and it only lowers `COMPLETE` to `COLLECTION_PARTIAL`.
- `update_review(report, plan)` gives per NEW or CONTENT_UPDATE update: `divisions`, `review_eligible`, `publishable` (true only if the package is COMPLETE and the update is eligible).
- Called from `pipeline.plan_only`, `pipeline.run_package` and `agentic.prepare` right after collection. Reports are in `plan-summary.json`, `run-summary.json` (+ `division-report.json`) and `prepare-summary.json`.

Independence of the six items:

| Item | Source of truth |
|---|---|
| Package scope | `package.json` (`whole_product_coverage`, `required_divisions`) |
| Division scope | `divisions.<id>.required_for_package / verified_in_phase1` |
| Source availability | outcome status of the division's sources (DISABLED or not) |
| Division collection state | `collection.completeness` over the division's outcomes, or `NOT_COVERED` |
| Package collection state | `collection.completeness` over all outcomes, then lowered by missing required divisions |
| Review eligibility | division COMPLETE and verified, per update |

Why the Gate is unchanged: it recomputes completeness from `plan.json`. The lowered package state flows into `plan.json`, so the Gate sees `COLLECTION_PARTIAL` and BLOCKs records through its existing `completeness.failed` check. Nothing in `gate.py`, `plan.py` or `collection.py` was edited.

## 5. Current state (VERIFIED)

- Real registry, no local enable: `kiro` package state `NOT_ENABLED` (all 17 sources disabled).
- Real registry, Crew sources enabled in memory with `--local-enable --max-pages 1` (read only `gh api` GET, nothing written to `sources.json`): package state `NOT_ENABLED`, crew `COLLECTION_PARTIAL` (page cap 1 is not exhaustive, so not COMPLETE), `ide/cli/web/powers` `NOT_COVERED`, `package_complete` false. This was run once on the check date and the content is REPORTED data, not stored.
- Synthetic data: crew COMPLETE with review_eligible true, package not COMPLETE (A1).

## 6. Not decided (UNKNOWN)

- Whether `kiro.dev` sources may ever be enabled (H-1). Until then the package cannot reach COMPLETE and no Kiro record can pass the Gate.
- Which sources would cover `ide`, `cli`, `web`, `powers`, and whether all five stay required. A human decides the package definition.
- Whether a Crew only publication path (reviewed outside the Gate) is wanted. Not built. `review_eligible` only marks what a human could review.
- Real-world Crew collection beyond the one page read above: NOT_EXECUTED.

## Pre-acceptance confirmation (unchanged decision)

The division scheme above is kept as is. IDE, CLI, Web, Crew and Powers stay divisions inside the single `kiro` package, and only Crew is verified. The Completeness Gate for the whole Kiro package is not weakened: a healthy Crew division never makes the `kiro` package COMPLETE (`test_crew_ok_division_complete_but_kiro_package_not_complete`). The Kiro Scheduled Task is not registered (`docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED`, `enabled` false). No human approval is recorded here.
