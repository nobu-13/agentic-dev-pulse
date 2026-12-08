# Agentic analysis workflow (WP3)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Responsibility split

| Python (`src/adp/agentic.py`, deterministic) | Kiro agent (the coding agent in the session) |
|---|---|
| Collect from eligible sources, plan, pick candidates | Reads `analysis-input/<update_id>.json` |
| Build the input bundle: metadata plus quote-limited excerpt lines of the target version's CHANGELOG section | Reasons over the excerpts and writes `analysis-output/<update_id>.json` (ja and en) |
| Define the output schema (`schemas/agentic-analysis.schema.json`) | Marks each statement FACT, INFERENCE or UNKNOWN, quotes evidence verbatim |
| Validate the output, merge it into an `adp-update-record/v2` record, run the Gate, dry-run delivery, write the site data preview | Records the model name, or `UNKNOWN` when the environment does not expose it |
| Never calls a model. Never writes analysis text. | Never edits records, the plan or the Gate result |

The deterministic template (`analysis.py`, origin `DETERMINISTIC_TEMPLATE`, `ai_generated` false) stays as an explicit fallback. It is never labelled AI analysis.

## 2. Flow

1. `python3 -m adp.cli analyze-prepare --package aidlc --out DIR --local-enable` reads eligible sources through `gh api` GET (the registry stays unchanged, enablement is in memory).
2. Python plans, keeps the selected candidates (default: the latest stable release), and marks other candidates `PENDING NOT_SELECTED_FOR_AGENTIC_ANALYSIS`.
3. Python writes `DIR/analysis-input/<update_id>.json` and `DIR/plan.json`.
4. The agent reads a bundle and the instructions in `docs/ops/agentic-analysis-instructions.md`.
5. The agent writes `DIR/analysis-output/<update_id>.json` with `input_sha256` equal to the SHA-256 of the canonical bundle JSON.
6. `analyze-ingest` validates each output. A rejected or missing output yields no record and is listed in `ingest-summary.json`. The validator is not relaxed to make an output pass. The agent fixes the output and the rejection stays on record.
7. Python builds the record (`source_metadata.analysis.origin = AGENT_INFERENCE`, `ai_generated` true, `accuracy` NOT_MEASURED, `fact_accuracy` UNCONFIRMED_PENDING_HUMAN_REVIEW) with a digest of the agent text.
8. The Gate runs (`analysis.agentic` is a locked BLOCK check), then the delivery dry run and the preview site data (`preview_not_published` true).
9. A human reviews facts. Nothing here records approval.

## 3. Input and output

Input bundle (`adp-agentic-input/v1`): `candidate`, `plan_decision`, `quote_limit_chars` (minimum of `quality.json` and source policy), `allowed_source_ids`, `release_notes_body_used: false`, `changelog_section` (found, counts, truncated), `evidence_candidates` (`e1` name, `e2` status and date, `e3`.. one excerpt per non-blank CHANGELOG section line, cut to the quote limit, at most 60 lines), and `record_seed` (title, source references with hashes, collection block). The whole file is never stored.

Output (`adp-agentic-analysis/v1`): `status` (ANALYZED or INSUFFICIENT_SOURCES), `model {name, produced_by "kiro-agent", ai_generated true, prompt_version}`, `summary`, `evidence [{ref_id, quote}]`, `fields` (specific_changes, aws_developer_impact, use_cases, how_to_use, applicability, constraints, compatibility, security_considerations, unknowns), `sources`.

## 4. Validation rules

- Schema, `update_id` and `input_sha256` match the bundle.
- Every quote is a verbatim substring of the bundle excerpt for its `ref_id`, within the quote limit.
- FACT needs `evidence_refs` that resolve to `evidence`. INFERENCE needs `basis`. UNKNOWN cites no evidence. `unknowns` items are all UNKNOWN.
- `aws_developer_impact` items of kind FACT or INFERENCE need evidence, otherwise the item must be UNKNOWN. A FACT that mentions AWS or Amazon must cite a quote that mentions it.
- ja and en both present, different, and ja contains Japanese characters.
- `sources` are a subset of the allowed eligible sources. Release Notes bodies, third-party and official-site sources are rejected.
- Missing CHANGELOG section means status INSUFFICIENT_SOURCES: only `unknowns` may have items, no technical analysis.

## 5. Limits (INFERENCE)

Validation proves grounding and shape. It does not prove that a FACT statement is correct or complete. Fact accuracy stays UNCONFIRMED until a human checks the checklist.
