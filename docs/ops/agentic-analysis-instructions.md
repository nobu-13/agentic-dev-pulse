# Instructions for the Kiro agent: analysis output (prompt_version agentic-analysis-prompt/v1)

You write `analysis-output/<update_id>.json` for one `analysis-input/<update_id>.json`. No script writes this text.

1. Read the bundle. Use only `evidence_candidates`. Do not use Release Notes bodies, memory of the project, or other sites.
2. Copy `update_id`. Set `input_sha256` to the SHA-256 of the bundle JSON in canonical form (sorted keys, separators `,` and `:`, UTF-8, `ensure_ascii` false). `python3 -c` with `adp.util.canonical_json` and `sha256_text` computes it.
3. `model.name`: the real model name only if your environment shows it. Otherwise `UNKNOWN`. Do not guess. `produced_by` is `kiro-agent`, `ai_generated` true.
4. `evidence`: for each excerpt you rely on, `{ref_id, quote}` where `quote` is copied verbatim from that excerpt.
5. Each field is a list of `{kind, text{ja,en}, evidence_refs, basis}`.
   - FACT: the statement is stated by the quoted text. Needs evidence_refs.
   - INFERENCE: your reasoning beyond the text. Needs `basis` explaining it.
   - UNKNOWN: not determinable from the bundle. No evidence. Use it freely.
6. `aws_developer_impact`: only FACT or INFERENCE with evidence. If the excerpts do not show an AWS developer relation, write one UNKNOWN item.
7. `unknowns`: list what the excerpts do not answer (all items UNKNOWN). Include truncation of the section if `changelog_section.truncated` is true.
8. Write ja and en as separate sentences of equal meaning. Do not copy long upstream text. Keep each text under 1000 characters.
9. If `changelog_section.found` is false, set `status` to `INSUFFICIENT_SOURCES`, leave every field except `unknowns` as an empty list, and explain in `unknowns`.
10. If validation rejects the file, fix the file. Do not change the validator or the bundle.
