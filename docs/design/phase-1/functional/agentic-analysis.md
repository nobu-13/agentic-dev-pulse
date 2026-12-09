# Agentic analysis workflow (WP3)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Updated by Quality Integration FEAT-001 (prompt v2): sections 3 and 4 below describe v1 input; the v2 input is in `docs/design/phase-1/quality-integration/analysis-input.md` and the v2 AWS impact rules are in section 5. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED.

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

## 5. AWS developer impact classification (prompt v2)

`aws_developer_impact` used to end in UNKNOWN whenever the official text did not mention AWS. Prompt v2 separates three cases. The validator (`adp.agentic._check_impact`) enforces them. Python never writes the text.

| Classification | Kind | Rule |
|---|---|---|
| DIRECT_IMPACT | FACT | A cited quote mentions AWS or Amazon. |
| CONTEXTUAL_IMPACT | INFERENCE | Cites evidence including at least one CHANGELOG line (not only release metadata). Requires `basis` and `contextual` with `reasoning`, `assumed_aws_context`, `applicability_conditions`, `unverified_items` (ja and en, lists non-empty). |
| UNKNOWN | UNKNOWN | No evidence cited. Stays valid and expected when there is no honest connection. |

- Wording that claims a check in an AWS environment is rejected in en and ja. A negated mention ("not verified in AWS", "AWS 環境では動作確認していません") is allowed. This is a pattern check (INFERENCE: it catches common phrasings, not every paraphrase). The human review remains the control.
- Forced linkage is limited by structure: CONTEXTUAL_IMPACT without an official CHANGELOG line, or DIRECT_IMPACT without an AWS quote, is rejected. Whether a connection is sensible is a judgment that only review can confirm.
- `perspectives` is optional: IAC, CLOUDFORMATION_CDK, CI_CD, HUMAN_GATE, PARALLEL_AGENTS, SECURITY, DEVELOPER_EXPERIENCE, TESTING, REPRODUCIBILITY, OPS_AUTOMATION.
- Records keep `classification`, `perspectives` and `contextual` on the claim (covered by the analysis digest). The site shows the classification and, for CONTEXTUAL_IMPACT, an INFERENCE notice and the five items, in ja and en.
- Prompt v1 outputs (committed evidence) have no classification. The validator requires it only for bundles prepared with prompt v2.

## 6. Prompt v3 (content quality improvement, run 1)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Sections 3 to 5 describe v1 and v2. Prompt v3 adds the following; the rules for the agent are in `docs/ops/agentic-analysis-instructions.md`, the quote rules in `docs/design/phase-1/pre-acceptance/quote-policy.md`.

| Topic | Change | Where |
|---|---|---|
| Primary sources | The CHANGELOG is read at the release's tag commit (`?ref=<sha>`). `analyze-prepare --supplement PATH@<commit or release>[:START-END]` adds at most the package's `supplement_max_files` files (default 3, hard ceiling 5, AI-DLC 5; 20,000 characters each, 40,000 in total; as of content quality run A, earlier text said 3) of the same eligible repository, read at the same commit. Allowed paths: the registry endpoints of the git-files source plus the package's `supplement_path_prefixes` (AI-DLC: `docs/`) and exact `supplement_paths` (AI-DLC: three files, `docs/ops/agentic-analysis-instructions.md` section G). Issues and pull requests are NOT_ELIGIBLE (`aidlc-third-party`, EXCLUDED) and no slot reads them | `pinning.py`, `agentic.prepare` |
| Bundle | `provenance` (tag, tag commit, `pin_status`), `source_catalog` (labels `release-metadata`, `changelog`, `s1`..), `supplements[]`, `unit_id` on every CHANGELOG line | `agentic.build_analysis_input` |
| Output | `references[]` (reference links with `range_sha256`), `change_coverage[]`, `unknown_reason` and `checked_sources` on UNKNOWN items | `schemas/agentic-analysis.schema.json` |
| Validation (errors) | `REF_UNVERIFIED`, UNKNOWN reason rules, unmapped CHANGELOG units, DIRECT_IMPACT AWS-term guard, model prompt version equals the bundle's | `agentic.validate_analysis_output`, `quality.py` |
| Flags (REVIEW) | condition words without an applicability item, ja/en hedging, negation, condition and "unknown" marker differences, a hedged FACT | `agentic.quality_flags`, Gate `quality.*` |
| Record | evidence references carry commit, blob, path, line range, permalink; `source_metadata` carries `provenance`, `source_labels`, `change_coverage`, `quality_flags`; `analysis.rules_prompt_version` stamps the rule set | `agentic.build_record_from_output` |
| Gate (v3 records only) | `evidence.pinning`, `analysis.unknown_reason`, `analysis.aws_impact` (BLOCK, locked); `quality.change_coverage`, `quality.conditions`, `quality.certainty_parity` (REVIEW, configurable) | `gate._strict_quality` |

The data model for "who is affected, under which condition, what to check, what to do, exceptions" reuses `specific_changes`, `applicability`, `constraints`, `compatibility` and `how_to_use`; no field and no UI component was added for it. Reference links are shown by the existing detail page (link plus short commit, no quotation). Honest limit: all of the above is mechanical. It does not establish that an analysis is right or complete (see the semantic checklist in the instructions).
