# Dual-agent analysis: requirements

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Why: the technical evidence audit round 2 re-read 56 FACT claims against the pinned sources and found 17 only partly supported (absence claims, dropped exceptions, ambiguous references). The mechanical checks (verbatim quotes, hashes, coverage) had passed for all of them. A second, separate reading of the same sources, followed by a claim-level comparison, is meant to catch more of these. It does not make an analysis correct and it does not replace the Human Gate.

## Flow

Deterministic Collection -> Immutable Analysis Input Bundle -> Analysis Agent A / Analysis Agent B -> Analysis Integration -> Deterministic Validation -> Quality Gate -> GitHub Delivery -> Human Gate -> Publication.

The single-agent flow (`analyze-prepare`, one agent, `analyze-ingest`) stays as the baseline and is unchanged.

## Requirements

| ID | Requirement | Where it is met |
|---|---|---|
| R1 | A and B receive the same bundle, the same input hash, the same fixed commit and the same requirements | `analysis-input/<id>.json` is read by both; `dual-run-manifest.json` freezes `input_sha256`, `fixed_commit`, `target_version` |
| R2 | Neither agent sees the other's output; separate output directories; no integration before both are done | `analysis-output-a/`, `analysis-output-b/`; `register_run` refuses Integration before A and B are COMPLETED; output cross-reference check. Isolation itself is an instruction (see architecture.md) |
| R3 | A and B write the existing analysis schema | `schemas/agentic-analysis.schema.json` plus the optional `run` block; `validate_analysis_output` |
| R4 | Model name only if the platform shows it, else UNKNOWN; UNKNOWN is not a failure | manifest `model_name` is copied from the output; nothing is guessed |
| R5 | If one agent fails the run does not finish normally with the single result | `verify_agents` returns an error for any missing, failed or invalid side; `dual-ingest` exits 1 |
| R6 | Integration receives bundle, A, B, both hashes, requirements, Semantic Checklist | `integration-input/<id>.json` |
| R7 | Claim classes AGREEMENT, PARTIAL_AGREEMENT, A_ONLY, B_ONLY, CONTRADICTION, UNSUPPORTED, UNRESOLVED; no exact-string-only matching; no majority-vote fact finding | `schemas/dual-integration.schema.json` (`method` is `SEMANTIC_COMPARISON` only, `resolution.basis` has no vote value); rationale wording check |
| R8 | Re-verify against official sources even when both agree; a new FACT needs official-source verification and a recorded reason | `reverified_refs` per kept FACT; `new_facts` entries; promoted or newly sourced FACTs are detected |
| R9 | Finalize FACT, INFERENCE, UNKNOWN; check ja/en consistency; produce the final analysis in the existing record format | `final_output` is a normal analysis output, merged by `build_record_from_output` |
| R10 | Comparison intermediates are never published | Only `dual_analysis` (run ids, hashes, counts) enters the record; A, B and comparison text stay in the temp work directory |
| R11 | Python does the deterministic work only | `src/adp/dual.py` calls no model and writes no analysis text |
| R12 | Keep Quality Gate, Publication Gate and Human Gate; unverified dual artifacts are not delivered | `dual_ingest` runs the normal ingest and Gate; `delivery_run.record_problems` calls `dual.delivery_problems` |
| R13 | Forbidden: external LLM APIs, AWS resources, API keys, guessed model names, Publication Gate loosening, HUMAN_APPROVED, past evidence edits, enabling sources, `data/site-data/` registration | none is done; tests assert `HUMAN_APPROVED` never appears |

## Independence: what is required and what is not

| Level | Meaning | Required | Status here |
|---|---|---|---|
| Process | A and B are separate runs; neither run's input contains the other's output | Yes | ATTESTED by the operator through a distinct `session_ref` per run. Not technically verified |
| Context | No shared conversation or memory | No | NOT_GUARANTEED. Python cannot see it. If the platform cannot separate contexts, say so in the run notes |
| Agent | Different agent definitions | No | NOT_GUARANTEED |
| Model | Different models | No | NOT_GUARANTEED. Two runs may use the same model; the name is UNKNOWN unless the platform shows it |

Statements that must never be made: "A and B were fully isolated" on the basis of an instruction not to cross-read; "A and B were independent" on the basis of different file names, run ids or session labels; "A and B used different models" without a platform-visible name. One agent that writes two analyses is not a dual run.

## Abnormal cases (each has a test in `tests/adp/test_adp_dual.py`)

A output missing; B output missing; input hash mismatch (in an output, and a bundle changed after `dual-prepare`); different target versions; invalid evidence; invalid or non-bundle external URL; integration result missing; integration hash mismatch (`a_output_sha256`, `b_output_sha256`, `input_sha256`, `integration_input_sha256`); unresolved SEVERE contradiction; unlicensed source mixed in; mid-analysis failure (truncated file, FAILED run); copy of one output as A and B; output changed after the run was registered; single `session_ref` for two runs.

## Not covered

Whether the integration's comparison is semantically right. Whether A and B were really separate runs. Whether the final claims are true. These stay with the Integration agent's re-verification, the human review and the Human Gate.
