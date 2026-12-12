# 自己評価と前後比較 / Self-evaluation and before/after (content quality, run 3)

> **Superseded by** `../../final-refinement/aidlc-final/` (final content refinement, run B) for review. This directory stays as history; its numbers are the run 3 numbers.

Labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **This is a self-evaluation by the agent that wrote the analyses. It is not an independent review, not a pass of the Kiro Crew re-review, and not human approval (`HUMAN_APPROVED` is not set).** Scores use the same 100-point scale as the Kiro Crew review (v2.11.5 was 75, v2.11.4 was 74 there). The Crew's own P1 list is not in the repository, so completeness against it is UNKNOWN.

## 1. 自己採点 / Self-scores

"前回" is the run 2 self-score (83 and 83), kept for comparison. "今回" is run 3.

| 基準 / Criterion | 配点 / Max | v2.11.5 今回 | v2.11.4 今回 | 前回 v2.11.5 | 前回 v2.11.4 | 理由 / Reason (honest) |
|---|---|---|---|---|---|---|
| 技術的事実の正確性 / Technical accuracy | 30 | 27 | 28 | 27 | 27 | v2.11.4: the two `core/` files were read in full, so `guard_policy: off`, `plan_approval: on` and what Environment Provisioning applies are FACT from the primary file, and the stage-count mismatch is reconciled (my count of the guide's stage matrix is 15 = 3 Initialization + 12, VERIFIED by a script over the fetched file; that "12 of 30" leaves Initialization out is INFERENCE). Both: many new claims are grouped summaries of one long CHANGELOG line each, written by the same agent, so a distorted detail is more likely than before; nothing was run (as documented only). No point is added for v2.11.5. |
| 根拠の明確性と追跡可能性 / Evidence clarity and traceability | 20 | 18 | 18 | 18 | 18 | 189 references (v2.11.5: 11 quotes + 56 links; v2.11.4: 21 quotes + 101 links), all with commit, blob, path, lines and permalink; `verify-refs` MATCH 189 of 189 (VERIFIED, read-only GET, including the two `core/` files). Deduction unchanged: single-line links of long lines make the reader find the sentence inside the line, and a grouped claim cites 3 to 6 such lines. |
| 技術的考察の妥当性 / Soundness of the technical reasoning | 15 | 12 | 13 | 12 | 12 | v2.11.4 gains one INFERENCE with a stated basis and unverified items (the stage's own approval comes after the apply step in the stage file; the only earlier human gate named in the two files is the IaC's Plan Approval) and an honest UNKNOWN for the unattended case after reading the files. Deduction: step order in a document is not proof of run order, and the Deployment Pipeline stage that `environment-provisioning` requires was not read. v2.11.5 unchanged. |
| AWS開発者への実用性 / Practicality for AWS developers | 15 | 12 | 14 | 11 | 12 | v2.11.4: the documented effect of `infra` on AWS environments is now stated (applies the IaC to target AWS environments, does not author it, stops and names a gap, the stage's VPC, secrets and cross-account questions, its outputs), with a checklist action. v2.11.5: CI-relevant items added (tool caches kept out of git, very large lint results); v2.11.4 gains the 30-minute verification limit and the test-output size item for side-by-side builds. Deduction: which account, credentials or tool the apply uses and what an unattended run does at the code plan approval are UNKNOWN; v2.11.5 has no AWS-named change. |
| 重要な変更の網羅性 / Coverage of important changes | 10 | 8 | 8 | 7 | 6 | NOT_ANALYZED fell from 29 to 5 units (v2.11.5) and from 45 to 6 (v2.11.4), each remaining group with a reason; installs, updates, migration, harness and CI items are now covered. Deduction: conversions are grouped summaries with links, not one analyzed claim per line, and completeness against the Crew's P1 list is UNKNOWN. |
| 日英対応と読みやすさ / ja-en parity and readability | 5 | 4 | 4 | 4 | 4 | `quality_flags` is empty for both (VERIFIED, mechanical heuristics only). Several grouped claims are long (close to 1,000 characters per language) and dense. |
| 引用の適切性 / Quote appropriateness | 5 | 4 | 4 | 4 | 4 | v2.11.5: 11 quotes, 795 characters; v2.11.4: 21 quotes, 1,451 characters (limit 1,500; 6 of the 21 are new short quotes from the core files). New claims use reference links, not quotes. v2.11.4 sits close to the record budget. |
| **合計 / Total** | 100 | **85** | **89** | **83** | **83** | **Target of 90 or more was not reached for either version** (previous self-score 83 and 83 is kept above). |

Residual items behind the missing points (my own P2 and P3 classification; P0 0, P1 0 by my reading, which a reviewer may see differently):

| ID | Version | Class | State | Item |
|---|---|---|---|---|
| R1 | both | P2 | reduced, open | NOT_ANALYZED is now v2.11.5 5 units (u40, u43, u47, u65, u67: display wording and two single-harness details) and v2.11.4 6 units (u85, u42, u45, u53, u54, u55: setup wording, skeleton and notes folder, team-main details), each with a reason. The converted groups are summaries with links. |
| R2 | v2.11.4 | P2 | **closed** | The two `core/` files were read in full at `61fdb12` (blobs `26e15a74...` 2,290 bytes and `9bb970fb...` 3,152 bytes). `guard_policy: off` for `infra` is FACT. Not executed. |
| R3 | v2.11.4 | P2 | open (UNKNOWN, reason accepted) | What an unattended run does at the `infra` code plan approval is not stated in the CHANGELOG, the two core files or the guide range. Determined: `plan_approval: on`, "human presence stays up". Only a trial run could settle it (NOT_EXECUTED). |
| R4 | v2.11.4 | P2 | closed as INFERENCE | The mismatch is reconciled by counting the guide's stage matrix (15 with Initialization, 12 without). The guide does not say so itself. |
| R5 | v2.11.5 | P2 | open (UNKNOWN, reason accepted) | The full value set of the doctor JSON `status` and the exit code of `aidlc config` after answering the update offer are not in the fetched ranges. The doctor exit code (0 for clean and warnings-only, 1 for a failed check) is stated and given as FACT. I also read `18-install-and-lifecycle.md` L1836-L1873 (JSON fields `ok, code, status, message, data`, exit-code table with 5 = "check completed and action is required") outside the bundle; it lists no `status` values and is not cited. |
| R6 | v2.11.4 | P2 | new | The 3-file supplement cap forced the two `core/` files and the scopes guide to replace `13-customization.md` and `10-authoring-a-plugin.md`. Claims that rested on those two were rewritten from the scope file or dropped ("every shipped scope except `enterprise` ships `off`", "plan approval is on for every scope except express and poc, only you turn it off", `PLAN_APPROVAL_SKIPPED`, "a lowered fence does not mean the edited content was approved", the authoring-guide reason for the plugin rebuild). The plugin author and user split now rests on the CHANGELOG alone (INFERENCE). |
| R7 | v2.11.4 | P2 | new, human decision | The exact-path allowlist for two `core/` files rests on the user's explicit instruction and the repository's MIT-0 license; whether to keep or widen it is a human decision (not set). |
| R8 | both | P3 | open | Long grouped claims may over-compress a line (up to six lines per claim); same-agent reading. |
| R9 | both | P3 | open | No claim was executed (as documented, never "verified by running"); same-agent reading is not independent verification. |

## 2. 前後比較 / Before and after

"Run 1 input" is the prompt v2 analysis in `../../operational-readiness/aidlc-final/` (stays in git). "Run 2" is the previous version of this directory (stays in git history). "Run 3" is this directory.

| Measure | v2.11.5 prompt v2 | v2.11.5 run 2 | v2.11.5 run 3 | v2.11.4 prompt v2 | v2.11.4 run 2 | v2.11.4 run 3 |
|---|---|---|---|---|---|---|
| All claims (FACT / INFERENCE / UNKNOWN) | 27 (17 / 4 / 6) | 75 (64 / 5 / 6) | 99 (88 / 5 / 6) | 24 (15 / 4 / 5) | 86 (71 / 7 / 8) | 124 (107 / 10 / 7) |
| Quotes (characters) | 14 (1,246) | 11 (795) | 11 (795) | 12 (1,453) | 18 (1,394) | 21 (1,451) |
| Reference links with verified range hash | 0 | 32 | 56 | 0 | 57 | 101 |
| `verify-refs` MATCH | n/a | 43 of 43 | 67 of 67 | n/a | 75 of 75 | 122 of 122 |
| Item units: cited / MINOR / NOT_ANALYZED (of 64 and 92) | not counted | 33 / 2 / 29 | **57 / 2 / 5** | not counted | 45 / 2 / 45 | **84 / 2 / 6** |
| DIRECT / CONTEXTUAL impact | 0 / 2 | 0 / 1 | 0 / 1 | 0 / 2 | 1 / 1 | 2 / 2 |
| UNKNOWN reasons | no field | 4 NOT_DETERMINABLE, 2 OUT_OF_SCOPE | same | no field | 4 NOT_DETERMINABLE, 2 SOURCE_UNAVAILABLE, 2 OUT_OF_SCOPE | 5 NOT_DETERMINABLE, 2 OUT_OF_SCOPE, **0 SOURCE_UNAVAILABLE** |
| Supplementary primary sources | none | 3 documentation ranges | same | none | 3 documentation ranges (+ 2 `core/` files refused) | 2 `core/` files (whole) + 1 guide range |
| Self-score (100) | 75 (Crew) | 83 | **85** | 74 (Crew) | 83 | **89** |

UNKNOWNs and residuals resolved or changed in run 3:

| Before (run 2) | Now (run 3) |
|---|---|
| v2.11.4 UNKNOWN, `SOURCE_UNAVAILABLE`: whether `core/scopes/aidlc-infra.md` declares `guard_policy: off` | FACT: the file declares `guard_policy: off`, `plan_approval: on`, `summary_confirmation: on`, `skeleton: on`, `sensors: on`, `collaborators: off` (specific-changes, applicability, constraints). |
| v2.11.4 UNKNOWN, `SOURCE_UNAVAILABLE`: relation of Environment Provisioning to an AWS environment | FACT, DIRECT_IMPACT: the stage provisions target AWS environments with the IaC Code Generation wrote and does not author it; its questions and outputs are listed. Residual UNKNOWN (`NOT_DETERMINABLE`): account, credentials, tool, unattended apply. New INFERENCE: the stage approval is asked after the apply step. |
| v2.11.4 constraint: stage counts "12 of 30" and "15 / 33" not reconciled | INFERENCE with basis: 15 = Initialization (3) + 12; "12 of 30" leaves Initialization out; CHANGELOG 13 to 15 = plus Code Generation and Build and Test. |
| v2.11.4 UNKNOWN: unattended behavior at the infra code plan approval | Kept as UNKNOWN with `NOT_DETERMINABLE`, now with the two core files and the guide among the checked sources. |
| v2.11.5 UNKNOWN: doctor `status` values and the exit code after the update offer | Kept as UNKNOWN; text now says the doctor exit code is stated (0 / 1) and what the fetched ranges do not list. |
| NOT_ANALYZED 29 and 45 units | 5 and 6 units; the rest are claims with reference links (installs and updates, migration of rule files, harness items for Claude Code, Codex CLI, Cursor, Windows, team work, code plan question, Guard Policy strict, CI-relevant checks and limits). |

## 3. Crew findings

| Crew item | State |
|---|---|
| P0 (0) | none known |
| P1 (5), content items listed in the mission | Each listed item is mapped to claim ids, or to an UNKNOWN with reason and checked sources, in `review-table.md` under "Crew P1 mapping" (the infra rows now point at the core-file claims; one row was added for the stage-count mismatch). The Crew's own P1 list is not in the repository, so completeness against it is UNKNOWN. |
| Quote and line hash mismatch (0) | `verify-refs` MATCH 189 of 189. |
| Technical depth, coverage, AWS practicality | Improved as in the tables above. Remaining weak points: grouped summaries (R1, R8), the unattended and account questions (R3), the v2.11.5 `status` values (R5). |
| Single-agent, no blind other-model review, no human approval | Unchanged. Not claimed to be fixed. |
