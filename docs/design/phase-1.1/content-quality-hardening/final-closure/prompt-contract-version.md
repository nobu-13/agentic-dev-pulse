# WP4: Prompt contract version after Phase 1.1

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. The real Scheduled Task settings in Kiro Web were not read or changed. No evidence of an old version was edited and no approved revision was regenerated.

Base: `origin/main` `e2aea21` (merge base). Phase 2 guidance read with `git show 2b78fb6:docs/design/phase-2/integration-readiness/prompt-contract-migration.md` (read only).

## 1. What changed since v3 (VERIFIED by `git diff e2aea21 HEAD`)

| Item | Change | Semantic? |
| --- | --- | --- |
| `docs/ops/agentic-analysis-instructions.md` | +37 lines, 0 removed: section S appended (S.1 deterministic checks, S.2 Agent A/B rules: `basis_i18n` with every `basis`, keep conditions and exceptions in both languages, no command the source does not show, narrow `aws_impact_class`, glossary-only terms; S.3 Integration rules; S.4 reader view; S.5 reader checklist). sha256 `f3717b57...` to `d6e3fee3...` | yes: new obligations for the agents |
| `docs/ops/scheduled-tasks/run-prompt.md` | 1 note replaced (3 of 17 sources enabled), 1 note added (run scope, no re-analysis of the 34). No step edited. sha256 `46d6077b...` to `cc1ca518...` | no change of steps, caps or failure codes |
| `schemas/agentic-analysis.schema.json` | 2 optional claim properties (`aws_impact_class`, `basis_i18n`). sha256 `933745ee...` to `58f730e2...` | additive; old outputs still validate |
| `PROMPT_VERSION` (`src/adp/agentic.py`) | unchanged `agentic-analysis-prompt/v3` | |
| `src/adp/agentic.py` merge | keeps `basis_i18n` from the agent output (it was dropped before) | generator fix, no new rule |
| Generator contracts (`generator_contracts.py`) | integration generations and bundle generation unchanged (fingerprints recomputed equal, `test_adp_generator_contracts.py` passes) | no |
| Input Manifest (`input_manifest.py`) | unchanged since `e2aea21` | no |
| Quality Gate (`gate.py`) | unchanged; Phase 1.1 rules run in the new Candidate Gate (WP3) | stricter for candidates |

Conclusion: the semantic contract changed. In principle that is v4.

## 2. Compatibility check of a wire bump to `agentic-analysis-prompt/v4`

| Place | What the identifier does there | Effect of a bump | Label |
| --- | --- | --- | --- |
| `adp.agentic` (`strict = bundle["prompt_version"] == PROMPT_VERSION`, lines 532, 676, 845, 868, 887, 965) and `adp.dual` line 362 | selects the strict validation rules | every stored v3 bundle, run state and resume would take the looser legacy path; that is the old-prompt bypass WP3 closes | VERIFIED (code) |
| `adp.quality.STRICT_PROMPT` and `is_strict_record` | selects the Gate's strict checks | v3 records would skip `evidence.pinning`, `analysis.unknown_reason`, `analysis.aws_impact` and the content review | VERIFIED (code) |
| `generator_contracts.integration_fingerprint` and `input_manifest.generator_info` | part of the pinned fingerprints of `integration-gen-2` and `bundle-gen-1` | `CONTRACT_REGISTRY_STALE`; new generation entries needed; committed manifests under `evidence/runs` keep naming the old ones | VERIFIED (code) |
| Phase 2 `tests/adp/test_adp_wp5_analysis.py` (PROMPT_VERSION, golden bundle and record hashes) | pin | fails; Phase 2 guidance says the bump is a human decision | VERIFIED (doc) |
| Records of the 34 approved articles (`rules_prompt_version` v3) | stamp | unchanged either way; they are not regenerated | VERIFIED |

Decision (this work): **the wire identifier stays `agentic-analysis-prompt/v3`; the semantic change is registered as a new prompt contract generation.** A bump to v4 needs, in one reviewed change: strict mode for v3 and v4 together (not equality to the current value), new integration and bundle generation entries, a Phase 2 pin update after Phase 1.1 acceptance, and run state migration rules (`docs/ops/scheduled-run-state.md`). That is a HUMAN DECISION on the integration plan and is not done here.

## 3. Registered prompt contract generations (`GC.PROMPT_CONTRACTS`)

| Generation | Status | Wire id | Files pinned (sha256) | Publication contract | Applies to |
| --- | --- | --- | --- | --- | --- |
| `prompt-contract-v3` | LEGACY | v3 | instructions `f3717b57...`, run prompt `46d6077b...`, schema `933745ee...` (commit `e2aea21`) | contract 1 | the 34 approved records and all evidence produced before Phase 1.1 |
| `prompt-contract-v3-s` | CURRENT | v3 | instructions `d6e3fee3...`, run prompt `cc1ca518...`, schema `58f730e2...` | contract 2 | every new candidate and every correction candidate |

`GC.current_prompt_contract()` raises `PROMPT_CONTRACT_STALE` when any of the three files changes without a new entry, or when `PROMPT_VERSION` or `STRICT_PROMPT` differs from the CURRENT entry. Tests: `test_prompt_contract_current_entry_matches_the_files_and_the_wire_identifier`, `test_prompt_contract_detects_a_changed_instruction_text`, `test_legacy_prompt_contract_is_the_base_commit_and_is_not_rewritten` (the v3 hashes equal `git show e2aea21`).

## 4. Version application contract

1. **New candidate** (plan decision NEW): built from a bundle stamped with the current `PROMPT_VERSION`; judged by the latest Quality Gate plus the Candidate Gate (publication-contract/2). A record whose `rules_prompt_version` or `prompt_version` is not the current one BLOCKs (`candidate.prompt_version`). No legacy exemption.
2. **Correction candidate** (CONTENT_UPDATE of an approved article): the same as a new candidate, plus `phase11.evidence_mutated` against the approved base read from main at the Draft PR step; an unreadable base BLOCKs. The approval of the base revision does not carry over: the candidate needs a new human approval and a new registry entry.
3. **Approved revision** (in `data/`): judged at publish time by the contract of its registered approval (contract 1 only for the 34 revisions of the approval with manifest `196c3197...`, see `quality-gate-enforcement.md` section 4). It is never regenerated or re-stamped.
4. **Historical reproduction** (`backfill_gate_rerun.py`, `integrated_wp7_verify.py`, generation-time verification of LEGACY generator entries): uses the gate and generator of that time. Its output is evidence of the old version and is not rewritten.
5. A **template record** (DETERMINISTIC_TEMPLATE) has no prompt version; it is never delivered (run-prompt rule) and is judged by `analysis.agentic`.

## 5. Scheduled Task compatibility (VERIFIED, no setting changed)

- `docs/ops/scheduled-tasks/aidlc.json` sha256 `2821a058...` and `kiro.json` `e16d429f...` are unchanged (`test_scheduled_task_definitions_are_unchanged`).
- The run prompt steps are unchanged. Step 12 (`dual-ingest`) already stops on exit 1; with a BLOCK verdict `dual-ingest` exits 1 (`src/adp/cli.py` line 710), so a BLOCK candidate ends as FAILED_VALIDATION and never reaches step 14. Step 14 (`deliver`) runs the Candidate Gate again and refuses with REFUSED_GATE.
- Persisted run state stores `gate_version` of the Quality Gate (`adp.run_state`, line 180), which is unchanged (`adp-gate/2`); no state migration is needed. The gate result gains one key (`candidate_gate`).
- Suites: `test_adp_scheduled_task.py`, `test_adp_run_state.py`, `test_adp_prompt_injection.py`, `test_adp_generator_contracts.py`: 119 passed.
- Real Kiro Web Scheduled Task runs: NOT_EXECUTED. If a human pasted an older run prompt into the real task, its text may differ (unverified, unchanged from `scheduled-task-compatibility.md`).

## 6. What a reviewer decides

- Accept the v3-s registration, or require the wire bump to v4 with the steps in section 2.
- The Phase 2 pin update after acceptance follows the Phase 2 migration document; `gate.py` stays unchanged, `analysis.py` and `agentic.py` differ from the Phase 2 blob pins and need the semantic review that document asks for.
