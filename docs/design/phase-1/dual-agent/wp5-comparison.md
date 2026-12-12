# WP5: real dual-agent run on AI-DLC v2.11.5 and v2.11.4, compared with the single-agent r2 baseline

Labels: VERIFIED (computed from committed files by `scripts/dual_wp5_metrics.py`), REPORTED (stated by the orchestrator or by an AI run, not platform-verified), INFERENCE (my reading, no tool proof), UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

**This is not human fact checking.** Every semantic judgment below comes from AI runs (the Integration run, the earlier r2 AI verification) or from my own spot check. The model names of all runs are UNKNOWN, so whether they belong to the same model family is also UNKNOWN. Nothing here sets `HUMAN_APPROVED`, nothing is published, `data/site-data/` is not written, and two articles say nothing about product-wide accuracy. This document does not presume that two agents are more accurate than one.

Evidence: `docs/evidence/phase-1/dual-agent/wp5/` (A and B outputs, integration input and output, `dual-final/`, manifest, ingest and gate summaries, prompts, timing stamps, `metrics.json`). Recompute with
`python3 scripts/dual_wp5_metrics.py --work docs/evidence/phase-1/dual-agent/wp5 --r2 docs/evidence/phase-1/technical-evidence-audit-r2/aidlc-candidate-r2/analysis-output --out /tmp/m.json` (`tests/adp/test_adp_dual_wp5.py` checks that it reproduces `metrics.json`).
Dual run id `dual-0624857991f1`. Both updates were accepted by dual-ingest (0 refused). Gate verdict REVIEW, reason codes `quality.certainty_parity`, `quality.conditions`, `review.unknowns`. Delivery dry run wrote nothing.

## 1. How the run was done and what independence was observed

| Item | Status | Detail |
|---|---|---|
| Agent A, Agent B, Integration as separate sub-agent runs | REPORTED | Started by the orchestrator through its coder-subagent tool, each given only its role prompt (`prompts/`). Not platform-verified. |
| B did not see A's output | REPORTED | A's output was moved out of the work dir while B ran and restored afterwards. No technical isolation. |
| A and B did not receive r2 output | REPORTED | The prompts name no r2 path. The comparison with r2 was made only after integration, in this document. |
| Technical isolation | NOT_EXECUTED | None. The manifest records `independence.process = ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED`, `agent`, `context` and `model` = `NOT_GUARANTEED`. |
| Model names | UNKNOWN | The platform did not show them. Recorded as `UNKNOWN` in the manifest. |
| Leaks and side channels | REPORTED | B reported reading `src/adp/agentic.py` `_claims_verification` (validator source) while fixing wording. A reported a scratch file in `/tmp`. B saw a `/tmp` listing with a file named `access_token` and did not open it. All three agents share one machine and file system. |
| Shared context | VERIFIED | A and B had the same bundle (`analysis-input/`), the same prompt text (A and B prompts have identical size, 2554 bytes) and the same validator. Errors that come from the bundle or the prompt are shared, so agreement between A and B does not show correctness. |

Process independence only. Agreement of A and B is weak evidence of correctness because they share bundle, prompt, tools and probably model.

## 2. Metrics

Numbers per version are 11.5 / 11.4 where two are given. Totals add the two versions.

| # | Metric | Numerator / denominator | Method | Result | Status |
|---|---|---|---|---|---|
| 1 | Agent A FACT count | 47 (11.5), 50 (11.4) of 54 / 57 claims | count `kind == FACT` in A output | 97 FACT | VERIFIED |
| 2 | Agent B FACT count | 43 (11.5), 46 (11.4) of 50 / 53 claims | same on B output | 89 FACT | VERIFIED |
| 3a | Claim agreement, strict | AGREEMENT items / comparison items: 17/53 (32.1%), 19/46 (41.3%); total 36/99 (36.4%) | Integration `comparison[].classification`; the judgment is semantic | 36.4% | REPORTED (AI judgment; counts VERIFIED) |
| 3b | Claim agreement incl. partial | (AGREEMENT + PARTIAL_AGREEMENT) / items: 33/53 (62.3%), 31/46 (67.4%); total 64/99 (64.6%) | same | 64.6% | REPORTED |
| 3c | Independent check of 3a/3b | none | No second semantic comparison was made | n/a | NOT_MEASURED |
| 4 | A_ONLY / B_ONLY | 11.5: 10 / 9; 11.4: 9 / 6; total 19 / 15 of 99 items | classification counts | A_ONLY 19, B_ONLY 15 | REPORTED |
| 5 | Contradictions | 0 of 99 items | classification count (no CONTRADICTION class used) | 0 | REPORTED |
| 6 | Unsupported | 1 of 99 items (11.5), resolution DROPPED_UNSUPPORTED | classification count | 1 dropped | REPORTED |
| 7 | Integration-time corrections and exclusions | Final claims whose text equals neither A's nor B's claim: 13 of 67 (11.5), 20 of 65 (11.4). Text identical to A: 42 / 28. Identical to B: 10 / 15. New facts added by Integration: 2 / 6. Dropped: 1 / 0 | compare final text with the A and B claims named in each comparison item | 33 of 132 final claims rewritten or merged (25.0%); 8 new; 1 dropped | VERIFIED (counts); whether each edit is right is NOT_MEASURED |
| 8 | Detection of important changes | No ground-truth list of key changes exists | Proxy only: claims that mention an exit code, 11.5: A 13, B 11, final 14, r2 14; 11.4: A 10, B 8, final 10, r2 7. Final 11.5 summary names the "breaking for scripts" label (VERIFIED by reading) | recall NOT_MEASURED | NOT_MEASURED (proxy VERIFIED, weak) |
| 9 | Evidence attachment rate | FACT claims with at least one `evidence_refs` entry that resolves to an evidence or reference entry: final 53/53 and 51/51; A 47/47, 50/50; B 43/43, 46/46; r2 45/45, 56/56 | structural check on files | 100% everywhere | VERIFIED |
| 10 | Semantic support of Evidence | spot check, see section 4: 12 of 12 claims supported by the cited CHANGELOG line, 1 of 12 whose cited quote does not contain the support (the support is in the same line) | my reading of 12 final FACT claims | not a rate for the population | INFERENCE (sample 12 of 104); full population NOT_MEASURED |
| 11 | JA/EN consistency | (a) Integration reports `ja_en_consistency.checked = true`, `issues = []` for both. (b) Mechanical proxy, same code spans and numbers in ja and en: final 58/67 (86.6%) and 54/65 (83.1%); A 50/54, 52/57; B 37/50, 43/53; r2 38/52, 49/68 | (a) integration output (b) regex on backticks and digits | (a) REPORTED; (b) VERIFIED proxy; semantic ja/en agreement NOT_MEASURED | see left |
| 12 | Execution time | A 445 s, B 440 s, A revision 68 s, B revision 64 s, Integration 812 s; sum 1,829 s (30.5 min). Bundle prepare to ingest about 07:30 to 08:04, about 34 min | orchestrator stamps in `timing/` (`I-start` was overwritten at 07:50:12, so the Integration duration is an approximation) | each run covers both versions | REPORTED |
| 13 | Kiro credit consumption | none | the platform did not report credits | n/a | NOT_MEASURED |
| 14 | Information volume of the final article | final / r2: ja+en text characters 27,465 / 32,917 (11.5), 26,269 / 48,169 (11.4); file bytes 83,531 / 83,274 and 90,079 / 122,907; claims 67 / 52 and 65 / 68; FACT 53 / 45 and 51 / 56; evidence entries 45 / 6 and 44 / 10; units left NOT_ANALYZED 13 / 0 and 42 / 0 | counts from files | see section 3 | VERIFIED |
| 15 | Items for human review | final 11.5: 4 UNKNOWN + 10 INFERENCE + 4 NOT_ANALYZED groups (13 units) = 18 items. Final 11.4: 5 UNKNOWN + 9 INFERENCE + 13 NOT_ANALYZED groups (42 units) = 27 items. Gate: 20 quality flags per version (`CONDITION_WITHOUT_APPLICABILITY` 7 / 12, `NEGATION_PARITY` 4 / 4, `CONDITION_PARITY` 4 / 1, `CERTAINTY_PARITY` 3 / 3, others 2 / 0). r2: 5 UNKNOWN + 2 INFERENCE (11.5), 4 UNKNOWN + 8 INFERENCE (11.4), 0 NOT_ANALYZED | counts from files and `ingest-summary.json` | dual needs more human attention than r2 | VERIFIED (counts) |

Notes on the table:

- Rows 3 to 6 come from one AI integration run that compared the two outputs and also edited the final text. It both judged and merged, so no one checked its judgment. The `comparison` items cover every A and B claim (A 57/57 and 54/54, B 53/53 and 50/50 appear in at least one item, VERIFIED).
- Resolution basis is `OFFICIAL_SOURCE_REVERIFIED` for 98 of 99 items, which the Integration run reports it did by re-reading the cited lines. Not independently checked, except in the sample below.
- In 11.4 six new facts are reported but only 2 final claims lie outside every comparison item, so some new facts were merged into existing items. The counts of row 7 therefore overlap and should not be summed with row 4.
- Rows 9 and 11 prove structure, not meaning. The validator already enforces row 9, so 100% is expected and carries little information.

## 3. Comparison with the single-agent r2 baseline

r2 is not a plain single-agent output. It is the result of an author pass, an AI audit and manual correction rounds (`docs/design/phase-1/technical-evidence-audit-r2/`). The dual final is an uncorrected first integration. The two are therefore not like for like, and the comparison favors r2 on edit effort.

| Aspect | r2 (single agent plus corrections) | Dual final | Reading |
|---|---|---|---|
| FACT claims | 45 (11.5), 56 (11.4) | 53, 51 | 11.5 more, 11.4 fewer |
| Evidence entries | 6, 10 | 45, 44 | Dual cites many short quotes; r2 cites line ranges through references. Quotes use up the per-record quote budget (see section 5). |
| CHANGELOG lines cited by FACT claims | 52 and 86 | 45 and 44 | VERIFIED. Final 11.5 shares 42 lines with r2, has 3 of its own, misses 10. Final 11.4 shares 44, has 0 of its own, misses 42. A proxy for shared facts: the same line is not the same claim. |
| Units left NOT_ANALYZED | 0 (r2 lists all units as MINOR) | 13, 42 | Dual says openly what it did not analyze. r2 marks everything MINOR, which is a coarser but complete-looking disposition. Which is better for a reader is a judgment I do not make. |
| Exit-code claims | 14, 7 | 14, 10 | Equal in 11.5, more in 11.4 (proxy). |
| Text volume (ja+en chars) | 32,917, 48,169 | 27,465, 26,269 | Dual 11.4 is about 45% shorter. |
| Gate | REVIEW with `review.unknowns` only, but run on twin records, not on the candidate file (`gate-run/twin-comparison.json`) | REVIEW with 3 codes, 20 flags per version, run on the real final | Not comparable. r2 was hand-corrected to 0 mechanical parity flags after its audit. |
| Claims needing correction | 17 of 56 reviewed FACT claims (30.4%) were PARTIALLY_SUPPORTED before correction (`semantic-verification.json`; 36 claims from 11.4, 20 from 11.5; AI verification by an agent of the author's family) | Not measured on the population. Spot check: 0 of 12 unsupported (INFERENCE). | Different methods, different samples, different times. No rate comparison is valid. |
| Shared vs new facts | n/a | A and B share 32 of the CHANGELOG lines they cite in 11.5 (A cites 37, B 39) and 31 in 11.4 (A 36, B 36) (VERIFIED proxy). Integration added 8 facts that neither agent analyzed (REPORTED); I checked 1 of them. | |

Quality gain: **not confirmed**. The dual method found 0 contradictions, dropped 1 unsupported claim, and added 8 facts that both agents had skipped, and I found no error in my 12-claim sample. But there is no measurement of how many errors r2 or the dual final contain, so I cannot say that the dual final is more accurate than r2. Where the final differs from r2 it is mostly in coverage choices and wording, not in found errors.

## 4. Spot check of final FACT claims (INFERENCE, not a human fact check)

Method: for each version I took every 9th FACT claim in field order (positions 0, 9, 18, ...), 6 per version, 12 of 104 final FACT claims. For each I read the claim text (en) and the cited CHANGELOG line text in the bundle (`analysis-input/`), and compared meaning, conditions and numbers. I did not check ja, did not open upstream files, and did not run any `aidlc` command (NOT_EXECUTED). I am an AI agent, so this is AI verification with unknown family relation to the authors. The sample is small and not random in a statistical sense.

Claims: 11.5 `applicability-1`, `compatibility-4`, `security-considerations-3`, `specific-changes-8`, `specific-changes-17`, `specific-changes-26`; 11.4 `applicability-1`, `compatibility-4`, `constraints-3`, `how-to-use-10`, `specific-changes-6`, `specific-changes-15`.

Result: all 12 claim texts are supported by the cited line (conditions kept, no overstated scope found). Two weaknesses of the evidence, not of the claims:

- `11.5 security-considerations-3`: the cited quote of `e68` ("harness question sets up Kiro") is from another sentence of the same line. The supporting sentence about the narrowed Always allow rule is later in that line (the line is about 1,700 characters). A reader who sees only the quote would not find the support. `specific-changes-8` cites the same `e68` for a point it does not support (its first citation `e77` does).
- `11.4 how-to-use-10`: "Step 10" is an ordering of two cited lines, an inference by the author about sequence, kept labeled FACT.

One of the 8 Integration new facts (`11.5 specific-changes-26`, line `e33`) was in the sample and is supported. Result: 12/12 supported, 1 of 12 with a quote that does not show the support. Confidence interval: none, sample too small.

## 5. Causes and observations

1. **Agents skipped the validator.** A and B first failed deterministic validation (source labels and AWS verification wording) because they had not run it. Each was revised by its own agent from its own validator errors (manifest `runs.<role>.revisions`, kind `VALIDATOR_FEEDBACK_REVISION`). This cost 68 s and 64 s of run time plus orchestration, and B read validator source to fix wording, which weakens independence from the checker (not from A). Proposal: put the check command in the role prompt as a required last step and make the registration step refuse an output that has never passed it.
2. **Quote budget.** `RECORD_QUOTE_BUDGET` is 1,500 characters per record and quotes may be at most 200 characters. A used 1,490 of 1,500 on 11.4, final 11.5 used 1,461. A budget this tight cannot hold many quotes, so the agents left units NOT_ANALYZED (A 18 and 46, B 25 and 56, final 13 and 42 units). r2 gets by with 205 and 497 quote characters because it cites line ranges. Proposal: let claims cite reference ranges as the primary support and spend quotes only where a range is too broad, or raise the budget for large releases (a design decision for the owner, not changed here).
3. **Weak quote choice.** The sampled `e68` quote does not show the support. Proposal: add a deterministic check that the quote shares terms with the claim text, or a prompt rule that the quote must contain the words that carry the claim.
4. **Revision loop and engine change.** The engine was revised between B's fix and Integration (see git log) and `I-start` was overwritten, so timing is approximate. Proposal: write each stamp once, append only.
5. **Integration is a single point of judgment.** One AI run classified 99 items, rewrote about a quarter of the claims and decided what to drop, without a second reader. The final output still raised 20 parity and condition flags per version that the Gate sends to human review; Integration's own checklist answered YES to 9 of 10 and NOT_APPLICABLE to 1. Proposal: run the deterministic parity checks on A, B and the integration draft before Integration finishes, so the integration agent can fix them.
6. **Cost.** Wall time was about 34 minutes for two versions. No comparable time or credit figure exists for r2 (NOT_MEASURED), and Kiro credits are NOT_MEASURED for this run, so cost per accepted claim cannot be stated. The dual method used 5 agent invocations (A, B, two revisions, Integration) where a single-agent run uses 1 (VERIFIED by count), and its output still needs more human review items.

## 6. Recommendation on the per-run maximum analysis count

Keep the current `max_updates_per_session` and do not raise it for dual runs. Reasons: credits are NOT_MEASURED, a two-version dual run took about 34 minutes with 5 agent invocations, the final output needs more human review items than r2, and no quality gain was confirmed. Re-evaluate after one run with measured credits and after a human fact check of the final claims. No configuration was changed.

## 7. Limits

- All counts are from two articles of one product. Nothing generalizes.
- Rows 3 to 6 and 11(a) are AI judgments made by the same run that produced the final text.
- My 12-claim sample cannot detect an error rate below roughly 20%.
- Process independence is attested, not verified. Agents shared a machine, a validator and probably a model.
- Human fact checking: NOT_DONE. The dual final stays REVIEW and unapproved.
