# WP5: Japanese and English consistency

Status: AI check. No human Japanese or English review was done. A mechanical comparison plus an AI reading of the flagged and the changed claims; it judges technical meaning, not literal translation.

## Checks

- Every title, summary, quick-summary item and claim has non-empty `en` and `ja` text (VERIFIED, `adp.quality` parity flags are empty for the candidate).
- `kind` (FACT / INFERENCE / UNKNOWN), `scope`, `classification` (DIRECT_IMPACT / CONTEXTUAL_IMPACT / UNKNOWN) and `evidence_refs` are stored once per claim, so they cannot differ between languages (VERIFIED by structure).
- Code spans, versions, numbers and exit codes compared between `en` and `ja` of each item (mechanical).
- Negation and condition words (`not`, `no longer`, `only`, `unless`, `or later`, `older`) compared by a rough word list (mechanical, noisy). Items with a mismatch of the heuristic were read by the agent.

## Results (original analyses)

| version | items compared | code span set differences | number differences (after word/digit normalisation) | negation or condition heuristic hits |
|---|---|---|---|---|
| v2.11.5 | 63 | 1 | 0 | 6 |
| v2.11.4 | 78 | 0 | 0 | 6 |

- Code span differences are placeholder translations such as `<the project's release>` and `<プロジェクトのリリース>`. No difference in a command, flag, exit code or version.
- Number differences are digits in Japanese against spelled-out words in English (`one` and `1つ`, `zero` and `0`). No difference in an exit code or a version number.
- Items flagged by a looser first run of the same heuristic (for example v2.11.4 `specific-changes-11` and `-12`, v2.11.5 `specific-changes-17`, `how-to-use-4` and `how-to-use-5`) were read in both languages by the agent (the items of the final run were not all read again): negation (`no longer`), the conditions (`only`, `unless`) and the numbers (3 to 12 cards, 8,000 characters, 200,000 characters) carry the same meaning. No meaning mismatch was found.

## Fixes made in the candidate that touch both languages

- v2.11.5 `specific-changes-2`: EN and JA were edited together to the same new meaning (see WP7 diff).
- v2.11.5 `compatibility-2`: EN and JA were edited together to the same new meaning (see WP7 diff).
- v2.11.5 `applicability-1`: EN and JA were edited together to the same new meaning (see WP7 diff).
- v2.11.4 `specific-changes-10`: EN and JA were edited together to the same new meaning (see WP7 diff).
- v2.11.4 `how-to-use-2`: EN and JA were edited together to the same new meaning (see WP7 diff).
- v2.11.4 `security-considerations-2`: EN and JA were edited together to the same new meaning (see WP7 diff).

## Weak AWS links (WP5 rule: remove or UNKNOWN)

- v2.11.5 `aws-developer-impact-2` (`CONTEXTUAL_IMPACT`, INFERENCE) removed. It said it was an assumption that an AWS pipeline runs these commands and that no source mentions AWS. The quick-summary item that pointed at it is now an UNKNOWN item that points at `aws-developer-impact-1`. The English and Japanese texts of the new item were written together.
- v2.11.4 `aws-developer-impact-2` (`CONTEXTUAL_IMPACT`, INFERENCE) kept. Its AWS link comes from the scope file and the guide (`CDK/CloudFormation updates`, `Terraform or CDK`), it names the assumption and the two open readings, and it carries the unverified items. Still an inference; a human may prefer to downgrade it.
- v2.11.4 `aws-developer-impact-1` (`DIRECT_IMPACT`, FACT, EXISTING_CONTEXT) kept: it cites a quote with `AWS environments` and the guide with `CDK/CloudFormation`.
- v2.11.4 `aws-developer-impact-3` and v2.11.5 `aws-developer-impact-1` are UNKNOWN with `checked_sources`. Kept.

## Limits

- The agent that wrote the analyses and the agent that checked them are of the same kind. A Japanese reader has not checked the Japanese.
- Heuristics can miss a meaning shift in a sentence with no flagged word. The `AI_TOKEN_CHECK` tier of claims was compared only mechanically for language parity.
