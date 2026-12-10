# Dual-agent analysis: architecture

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Requirements: `requirements.md`. Code: `src/adp/dual.py`, `schemas/dual-integration.schema.json`, CLI in `src/adp/cli.py`. Agent instructions: `docs/ops/agentic-analysis-instructions.md`, sections I to L.

## Old and new flow

```
Old (baseline, still supported)
  Collection -> Bundle -> Agent -> Validation -> Quality Gate -> Delivery -> Human Gate -> Publication

New
  Collection -> Immutable Bundle -+-> Agent A -+-> Integration -> Validation -> Quality Gate -> Delivery -> Human Gate -> Publication
                                 +-> Agent B -+
```

Python does the deterministic steps. The agents (separate runs started by the orchestrator, not by Python) do the analysis and the comparison.

## Work directory

The `--out` directory of `analyze-prepare` (temp, outside git).

| Path | Written by | Read by |
|---|---|---|
| `analysis-input/<id>.json` | `analyze-prepare` | A, B, Integration, Python |
| `dual-run-manifest.json` | `dual-prepare`, `dual-register-run` | Python, orchestrator |
| `analysis-output-a/<id>.json` | Agent A only | Python, Integration |
| `analysis-output-b/<id>.json` | Agent B only | Python, Integration |
| `integration-input/<id>.json` | `dual-integration-prepare` | Integration |
| `integration-output/<id>.json` | Integration only (`adp-dual-integration/v1`, embeds the final analysis) | Python |
| `dual-final/<id>.json` | `dual-ingest` (extracted `final_output`) | normal ingest |
| `run/`, `gate-result.json`, `ingest-summary.json`, `site-data/` | normal ingest | Gate, delivery |

What each run reads and writes:

| Run | Reads | Writes | Must not read |
|---|---|---|---|
| Agent A | `analysis-input/<id>.json`, the instructions | `analysis-output-a/<id>.json` | `analysis-output-b/`, `integration-*`, the manifest outputs |
| Agent B | `analysis-input/<id>.json`, the instructions | `analysis-output-b/<id>.json` | `analysis-output-a/`, `integration-*`, the manifest outputs |
| Integration | `integration-input/<id>.json` (bundle, A, B, hashes, requirements, checklist) and the official sources named in the bundle | `integration-output/<id>.json` | nothing else |

## Run manifest

`dual-run-manifest.json` (`adp-dual-run/v1`): `dual_run_id`; per update `input_sha256`, `target_version`, `fixed_commit`, `package`, `pin_status`; per role (`A`, `B`, `INTEGRATION`) `run_id`, `status` (PLANNED, COMPLETED, FAILED), `session_ref`, `registered_at`, `failure`, and `outputs[<id>]` with `output_sha256` and `model_name`. `output_sha256` is the SHA-256 of the canonical JSON of the output (sorted keys, compact separators, UTF-8). A model name is the one the agent wrote in `model.name`, `UNKNOWN` when it wrote that. Python never fills it in.

Commands (all local, no model, no network except `dual-ingest` reading the remote state like `analyze-ingest`):

1. `analyze-prepare --out D` (existing).
2. `dual-prepare --out D` creates the directories and the manifest. A second call over an existing manifest is refused.
3. The orchestrator runs Agent A and Agent B as separate runs, then `dual-register-run --out D --role A|B --status COMPLETED --session-ref REF` (or `--status FAILED --failure TEXT`). Registering freezes the output hashes.
4. `dual-integration-prepare --out D` builds `integration-input/` only when both are COMPLETED and valid. Otherwise it reports REFUSED and builds nothing.
5. The orchestrator runs the Integration agent, then `dual-register-run --role INTEGRATION ...`.
6. `dual-ingest --package P --out D [--repo R]` verifies everything, extracts `dual-final/`, and runs the normal ingest (validation, record, Quality Gate, delivery dry run, site preview). Exit 1 if any update was refused, even if another was accepted.
7. `deliver` (existing) refuses dual artifacts that are not fully verified.

## Deterministic checks

| Check | Rejection |
|---|---|
| Bundle hash equals the manifest hash | `input hash mismatch` |
| Run status COMPLETED, output present and parseable | missing, FAILED, truncated JSON (mid-analysis failure) |
| Output is valid under the existing analysis schema and `validate_analysis_output` (quotes verbatim, evidence ids, references, coverage, AWS impact, allowed sources) | invalid evidence, unlicensed source |
| `run.role` and `run.run_id` match the manifest; the other agent's run id does not appear | wrong run, cross reading marker |
| Output hash equals the hash frozen at registration | changed after the run ended |
| A and B same `update_id` and `input_sha256` | different target versions |
| A and B not identical (ignoring `run` and `model`), and not identical in all claim text | duplicate copy |
| URL-like strings are https, well formed and on a host named by the bundle's structured URL fields (verbatim quotes are skipped) | invalid external URL |
| Integration hashes (`input_sha256`, `a_output_sha256`, `b_output_sha256`, `integration_input_sha256`) | integration hash mismatch |
| Every A and B claim has exactly one comparison entry; entry shape fits its class | uncovered or double claim |
| Kept FACT: `reverified_refs` include one of its own evidence refs, also on AGREEMENT | not re-verified |
| FACT that is promoted, or rests on lines neither agent cited, has a `new_facts` entry with reason, refs and `official_source_verified` | unverified new FACT |
| UNSUPPORTED is dropped; unresolved items reach the final output only as UNKNOWN; unresolved SEVERE blocks | severe contradiction |
| Rationale has no majority or vote wording | vote-based resolution |
| All checklist items answered, none NO; ja/en issues resolved | incomplete integration |
| The final analysis passes `validate_analysis_output` | invalid final output |

The vote wording check and the new-FACT detection are heuristics. The schema enums (method and basis values) are the structural rule.

## Validator-feedback revision

An agent output can fail a deterministic check (for example source labels or wording rules) after the run was registered. The same
agent may then fix its own output and be re-registered with `dual-register-run --role A|B|INTEGRATION --status COMPLETED --revision
--reason TEXT --session-ref REF`. Rules:

- Only a COMPLETED run can be revised. Without `--revision`, re-registration is still refused.
- A or B: refused once any `integration-input/*.json` exists. INTEGRATION: refused once the final output was ingested (`ingest-summary.json` or `dual-final/*.json` exists).
- The previous registration (session_ref, registered_at, output hashes) is appended to `runs.<role>.revisions` and never overwritten.
- The new session_ref must be non-empty and differ from every earlier label of that run and from the labels of the other roles.
- The revised outputs must keep the update's `input_sha256` and the run block (role, run_id), and A and B outputs must pass `check_agent_output` again.
- A copy of the other agent's output is still rejected at integration-prepare and ingest.
- The final record's `dual_analysis.revisions` and the delivery guard summary carry the revision count per run. This is a validator-feedback revision by the same agent, not an independent re-analysis.

## What cannot be guaranteed

| Item | Why | What the project does |
|---|---|---|
| Context isolation | Python cannot observe whether two runs shared a conversation or memory | Separate directories, a bundle-only input, hash freeze, `session_ref` label. Stated as instruction and attestation, not as isolation |
| Cross reading | A run with file access could open the other directory | Manifest hash freeze detects later edits, and the run-id marker check detects a copied id. It does not detect reading |
| Model independence | The platform may use one model for all runs; a name may not be visible | Recorded as UNKNOWN or as written. Not required. Never guessed |
| Semantic truth | Comparison is written by an agent | Structural and grounding checks only; `fact_accuracy` stays `UNCONFIRMED_PENDING_HUMAN_REVIEW` |
| Independence from names | File names, run ids and session refs are labels anyone can set | Documented as not proof. Delivery needs three non-empty distinct `session_ref` values, which shows only that the operator declared three runs |
| Partial copying | A can be paraphrased into B | Only identical output and identical text are rejected. `claim_text_overlap_ab` is recorded, and `high_text_overlap_review` is set to true at an overlap of 0.8 or more so the reviewer checks the pair. It is a flag, not a refusal |

## Records and delivery

`dual-ingest` adds `source_metadata.dual_analysis` to each accepted record: status `INTEGRATED_VALIDATED`, run ids, output hashes, model names, comparison class counts, unresolved non-severe item ids, new FACT count, A/B text overlap, the independence block (process `ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED`, others `NOT_GUARANTEED`), and `intermediates_published: false`. It holds no A, B or comparison text. The analysis digest and the Gate checks are the existing ones.

Delivery (`delivery_run.record_problems` -> `dual.delivery_problems`): in a directory with a dual manifest only records with a verified dual block are delivered, and the evidence is re-verified at delivery time. `dual-ingest` refuses every update (no record, `failed_dual` true, exit 1) when the run is not attested (a run not COMPLETED, an empty or repeated `session_ref`). `deliver --expect-dual` (set in both Scheduled Task definitions) additionally refuses any record without a verified dual block, so removing the manifest cannot turn a single-agent output into a deliverable record. Reason codes: `DUAL_EVIDENCE_REQUIRED`, `DUAL_MANIFEST_MISSING`, `DUAL_NOT_VERIFIED`, `DUAL_EVIDENCE_UNREADABLE`, `DUAL_INDEPENDENCE_NOT_ATTESTED`, `DUAL_VERIFICATION_FAILED`, `DUAL_SUMMARY_MISMATCH`. The Publication Gate and the Human Gate are unchanged. `HUMAN_APPROVED` is never set.
