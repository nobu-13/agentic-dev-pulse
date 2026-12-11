# WP5 limited validation: complexity-aware analysis (one large CHANGELOG section)

Scope: one representative large section, `v2.11.4` (CHANGELOG section of 37,717 characters, 107 non-blank lines, 92 change units, fixed commit `61fdb122428d86b56b7e8d598787095f2c97d3e1`). It is one of the sections above 20,000 characters that the Claude review linked to a lower average score (78.8 points for five articles; causality is not shown). **No full re-analysis was run and no external LLM API was called.** The bundle is the committed `docs/evidence/phase-1/dual-agent/wp5/analysis-input/aidlc-release-v2.11.4.json`; the existing analysis is the FEAT-003 revised candidate `candidates/v2.11.4/record.json`. No raw CHANGELOG text is stored here.

## What was and was not executed

| Part | Status |
|---|---|
| Complexity assessment of the bundle (`adp.agentic.assess_complexity`) | EXECUTED (deterministic) |
| Change-unit worksheet of the bundle (`adp.agentic.change_unit_worksheet`) | EXECUTED (deterministic) |
| Comparison of the existing analysis against the worksheet units | EXECUTED (deterministic, read only) |
| A unit-split Agent A, Agent B and Integration run with agents | NOT_EXECUTED. It needs agent runs; a full re-analysis is out of scope and the Dual-Agent flow would need three sub-agent sessions. |
| Any quality comparison of agent output produced by the new method | NOT_EXECUTED, so no claim is made that the new method scores higher |

The comparison below therefore shows what the unit worksheet would require of an analysis and how the existing analysis fares against it. It is not evidence that the new method improves quality.

## Assessment of the section

`mode` UNIT_SPLIT, reasons SIZE (37,717 >= 20,000), COUNT (92 >= 60) and RISK (breaking, deleted, drop, removed, rollback wording and more than 10,000 characters). The worksheet has 15 units (CHANGELOG heading blocks, split only at bullet boundaries, each at most about 6,000 characters plus one whole bullet). 14 units have condition words, 6 units carry high-risk wording. Every one of the 107 lines sits in exactly one unit; nothing was cut by character count (`unanalyzed_ranges` is empty).

## Comparison

| Criterion | Existing analysis (revised v2.11.4) | New method (unit worksheet) |
|---|---|---|
| Coverage of important changes | 15 of 15 units have at least one claim whose CHANGELOG evidence lines overlap the unit. `change_coverage`: 89 of 92 units cited, 3 MINOR, 0 unmapped, 0 NOT_ANALYZED. | The worksheet makes the 15 units explicit and `unit_worksheet_problems` refuses a missing unit. Agent output: NOT_EXECUTED. |
| Applicability condition retention | 14 units carry condition words; only 2 of them are cited by an applicability claim. The existing Gate heuristic `quality.conditions` lists 71 claims that cite a condition-bearing line without an applicability item on the same unit (a word-level heuristic, many are expected to be false alarms). | Each unit must record applicability and exception conditions (or an empty list), and `unit_worksheet_problems` refuses a condition-bearing unit with neither. `lost_condition_problems` checks that code tokens of the recorded conditions reach the final text. Agent output: NOT_EXECUTED. |
| Evidence consistency | 10 QUOTE excerpts match the cited official lines (0 mismatches over the 116 quotes of all candidates); 0 BLOCK content findings. | Each unit row keeps the fixed commit and exactly its own evidence refs; the check refuses a different commit or ref set. |
| Dangerous recommendations | 1 candidate (`DANGEROUS_RECOMMENDATION`, how-to-use-11: it explains that removing a flag makes a dry run real; the sentence is a warning in meaning, so this one is a likely false alarm that a reader must confirm). | A unit with high-risk wording cannot be MINOR, so its required action is always written down. Agent output: NOT_EXECUTED. |
| EN/JA consistency | 1 `ENJA_SEMANTIC_CANDIDATE`, 0 `ENJA_CODE_TOKEN_SWAP`. | Same content checks apply to the merged output. Agent output: NOT_EXECUTED. |
| Execution time | The recovery run of the dual method took about 34 minutes for two versions with 5 agent invocations (`docs/design/phase-1/dual-agent/wp5-comparison.md`, a different measurement for a different pair of versions). The time of this version alone is NOT_MEASURED. | Deterministic part: 0.005 seconds (assessment and worksheet). Agent time of a unit-split run: NOT_EXECUTED. The unit approach does not reduce the number of roles; each role works through 15 units instead of one bundle, so more agent time per role is expected, but that is a hypothesis. |
| Credit consumption | NOT_MEASURED (the platform shows no credits for the earlier run). | NOT_MEASURED. |

## Reading of the result

- The threshold of 20,000 characters selects this section (and v2.11.5 with 28,988 characters, which also matches SIZE, COUNT and RISK). Whether per-unit analysis raises the score of such articles is **not shown**: the causality claimed by the Claude review is unproven, and this validation did not run the method.
- The method adds structure that a reviewer can check: fixed commit, evidence refs, condition and exception fields per unit, and a merge check. It adds no configuration item and no orchestration code; the three existing roles run as before, and the worksheet travels in the integration input (`complexity` and `change_units`, present only when mode is UNIT_SPLIT; a normal bundle has an unchanged integration input).
- Next step if the method is to be kept: one unit-split dual run of one large section with measured time and credits, compared with the existing analysis by a human reviewer. Until then the 20,000 threshold stays provisional.
