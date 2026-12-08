# Instructions for the Kiro agent: analysis output (prompt_version agentic-analysis-prompt/v2)

You write `analysis-output/<update_id>.json` for one `analysis-input/<update_id>.json`. No script writes this text. The bundle lives in a temp directory outside git. Do not copy it into the repository and do not paste long upstream text anywhere.

1. Read the bundle. Use only `changelog_section.chunks[].lines[]` and `evidence_candidates`. Do not use Release Notes bodies, memory of the project, or other sites.
2. Copy `update_id`. Set `input_sha256` to the SHA-256 of the bundle JSON in canonical form (sorted keys, separators `,` and `:`, UTF-8, `ensure_ascii` false). `python3 -c` with `adp.util.canonical_json` and `sha256_text` computes it.
3. `model.name`: the real model name only if your environment shows it. Otherwise `UNKNOWN`. Do not guess. `produced_by` is `kiro-agent`, `ai_generated` true, `prompt_version` is `agentic-analysis-prompt/v2`.
4. `evidence`: for each line you rely on, `{ref_id, quote}` where `quote` is a verbatim fragment of that line, at most `quote_limit_chars` long. Keep negations and conditions inside the quote. Never quote a whole long line.
5. Each field is a list of `{kind, text{ja,en}, evidence_refs, basis}`.
   - FACT: the statement is stated by the quoted text. Needs evidence_refs.
   - INFERENCE: your reasoning beyond the text. Needs `basis` explaining it.
   - UNKNOWN: not determinable from the bundle. No evidence. Use it freely.
6. `coverage`: list every chunk of the bundle in `coverage.chunks` as `ANALYZED` or `UNANALYZED` (a reason is required for `UNANALYZED`). If more than one chunk is analyzed, analyze each chunk, then write one integration pass over all findings and set `coverage.integration` to `{performed: true, chunks: [...analyzed ids...], note}`. Do not skip a chunk silently. If `unanalyzed_ranges` is not empty, put that in `unknowns`.
7. `aws_developer_impact`: every item has a `classification`.
   - `DIRECT_IMPACT` (kind FACT): the official text itself describes an effect on AWS environments. At least one cited quote must mention AWS or Amazon.
   - `CONTEXTUAL_IMPACT` (kind INFERENCE): you can reasonably reason how a confirmed change applies to AWS development. It is an INFERENCE. It must carry `evidence_refs` that include at least one CHANGELOG line, `basis`, and `contextual` with all of: `reasoning`, `assumed_aws_context`, `applicability_conditions` (list), `unverified_items` (list). Each is ja and en.
   - `UNKNOWN` (kind UNKNOWN): there are not enough grounds. This is the right answer when the change has no sensible AWS connection.
   - Optional `perspectives` (any of `IAC`, `CLOUDFORMATION_CDK`, `CI_CD`, `HUMAN_GATE`, `PARALLEL_AGENTS`, `SECURITY`, `DEVELOPER_EXPERIENCE`, `TESTING`, `REPRODUCIBILITY`, `OPS_AUTOMATION`). Fill only those that the evidence supports. Fewer, grounded items are better than many weak ones.
   - Forbidden: wording that says you ran, tested, deployed or confirmed anything in an AWS environment ("verified in AWS", "AWS 環境で動作確認済み"). You did not. Name what is unverified in `unverified_items`.
   - Forbidden: attaching an AWS service to a change that has no connection to it. If you must stretch to make the link, use UNKNOWN.
8. `unknowns`: list what the chunks do not answer (all items UNKNOWN). Include any unanalyzed range.
9. Write ja and en as separate sentences of equal meaning. Do not copy long upstream text. Keep each text under 1000 characters.
10. If `changelog_section.found` is false, set `status` to `INSUFFICIENT_SOURCES`, leave every field except `unknowns` as an empty list, and explain in `unknowns`.
11. If validation rejects the file, fix the file. Do not change the validator or the bundle.
