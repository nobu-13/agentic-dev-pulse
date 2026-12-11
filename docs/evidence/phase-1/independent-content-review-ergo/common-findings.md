# Common findings and root causes — Amazon Ergo

## 1. Individual-article corrections

- **v2.12.0 / compatibility-8 (HIGH)**: EN is the first-chat catch-up statement from L127, but the cited refs r62/e93 are L125 (Unit claim refs) and the JA is the L125 claim-flow text. This is both an evidence-binding error and an EN/JA contradiction in a breaking-for-scripts item. It is local to this claim, but the same generation pipeline makes it a systemic risk.
- **v2.11.5 / aws-developer-impact-1 (MEDIUM)**: JA adds an AWS product relationship for Kiro that the source and EN do not contain. Remove it and keep the impact conditional on teams using Kiro for AWS work.
- **v2.11.2 / use-cases-1 (MEDIUM)**: cross-tool parity is stated too strongly ("can rely on the same approval behavior") from per-harness bug-fix entries. Keep it as a possibility.
- **v2.1.6 / four JA claims (MEDIUM)**: "synthetic CI" became "synchronous CI" (同期的な CI), changing the condition for a security-relevant bypass.
- **v0.1.7 / aws-developer-impact-1 (LOW)**: an applicability inference is presented as FACT.

Other LOW findings are local wording/terminology issues (for example settlement → 決済 in v2.6.18 and build → 建築 in v2.11.1).

## 2. Agent Prompt improvements needed

1. **Semantic evidence binding**: for every claim, identify the exact source sentence(s) that entail it before assigning `evidence_refs`. Do not copy an adjacent claim's refs. This would prevent the v2.12.0 class of error.
2. **Bilingual generation parity**: generate JA and EN from a shared claim specification, then diff commands, numbers, paths, conditions, certainty and claim kind. A second pass should answer: "Could a JA reader and an EN reader take different technical actions?"
3. **No invented AWS relevance**: the AWS section must say UNKNOWN unless the source names an AWS service or the statement is explicitly conditional. Do not add product-ownership facts not in the source.
4. **Inference discipline**: INFERENCE items must use possibility wording ("may", "could") and must not turn a set of fixes into a parity guarantee. Applicability inferences must not be labeled FACT.
5. **Terminology glossary**: `synthetic CI` = 合成/模擬 CI (not 同期), `settlement` = 決着/確定 (not 決済), `build` = ビルド (not 建築), `bare fixture` = 最小限の fixture (not 空). Keep this glossary in the JA prompt and in deterministic checks.
6. **Edited prose, not raw extraction**: remove repeated "Per the CHANGELOG" / "According to the CHANGELOG" preambles. Prefer concise technical statements and keep attribution in the Evidence section.
7. **Informative titles**: a version number plus release channel alone does not help readers. Generate a title from the highest-impact source-supported changes.
8. **Coverage review**: retain `change_coverage` for minor units, but explicitly explain why each omitted unit is non-decision-relevant; no blanket "minor" labels.

## 3. Problems preventable by deterministic validation

- Claim/evidence token parity: every command, flag, path, exit code and number in a FACT should appear in its cited source line(s). v2.12.0 compatibility-8 would fail because `aidlc config`/`aidlc update` are absent from L125 while the JA/Unit-ref terms are present.
- EN/JA parity of backtick spans and numbers (the scan performed here found only compatibility-8 as a major mismatch).
- JA glossary lint for known bad mappings (同期的, 決済, 建築, 空のフィクスチャ).
- Release classification and tag/commit/published-at checks against the API.
- Detection of duplicate EN claims with different evidence/JA (compatibility-8 vs compatibility-10).
- Version-only title check.
- Every FACT has at least one evidence ref (already true) plus an entailment review flag before publication.

## 4. Problems requiring human judgment

- Whether a paraphrase is genuinely entailed, and whether a condition/exception was lost.
- Whether an inference is useful or over-strong for the intended developer decision.
- Whether a minor CHANGELOG unit is truly non-decision-relevant.
- Which correction is right for v2.12.0 compatibility-8 (claim-flow EN vs catch-up JA/evidence), and whether the corrected article may be published.
- Final approval of Japanese terminology and of AWS relevance statements.

## 5. Why Quality Gate did not catch these

The record itself states that Python validated structure and quote grounding only. Structural validity, exact excerpt existence, coverage counts and gate success do not prove semantic entailment, correct claim-to-line binding, bilingual parity, calibrated inference, or reader usefulness. A release can pass all current gates and still contain v2.12.0 compatibility-8. The Quality Gate must therefore add semantic and cross-language checks, while final acceptance remains a human decision.
