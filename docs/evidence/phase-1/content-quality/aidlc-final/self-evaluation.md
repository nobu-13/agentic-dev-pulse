# 自己評価と前後比較 / Self-evaluation and before/after (content quality, run 2)

Labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN. **This is a self-evaluation by the agent that wrote the analyses. It is not an independent review, not a pass of the Kiro Crew re-review, and not human approval (`HUMAN_APPROVED` is not set).** Scores use the same 100-point scale as the Kiro Crew review (v2.11.5 was 75, v2.11.4 was 74 there).

## 1. 自己採点 / Self-scores

| 基準 / Criterion | 配点 / Max | v2.11.5 | v2.11.4 | 理由 / Reason (honest) |
|---|---|---|---|---|
| 技術的事実の正確性 / Technical accuracy | 30 | 27 | 27 | Every claim was written after reading the full CHANGELOG lines and the fetched documentation ranges; conditions (only, unless, when, since, exit codes, flags) are kept. Not run, so "as documented" only; same-agent check; the guide and CHANGELOG disagree on the `infra` stage count (12 of 30, 15 / 33, 13 to 15) and this is recorded, not resolved. |
| 根拠の明確性と追跡可能性 / Evidence clarity and traceability | 20 | 18 | 18 | All 118 references (v2.11.5: 11 quotes + 32 links; v2.11.4: 18 quotes + 57 links) carry commit, blob, path, lines and a permalink; `verify-refs` MATCH 118 of 118 (VERIFIED). Deduction: single-line links of long lines make the reader find the sentence inside the line. |
| 技術的考察の妥当性 / Soundness of the technical reasoning | 15 | 12 | 12 | Inferences are few, labelled and carry a basis (the `ok: true` with exit 5 point; unattended `infra` jobs meeting a code plan approval; plugin users versus authors). Deduction: some inferences could not be tested against the unavailable core files. |
| AWS開発者への実用性 / Practicality for AWS developers | 15 | 11 | 12 | Each version has an action checklist with one action per item and its source lines. AWS relevance is kept small on purpose: v2.11.5 has 0 DIRECT and 1 CONTEXTUAL; v2.11.4 has 1 DIRECT (the documented `infra` use for CDK/CloudFormation) and 1 CONTEXTUAL. Deduction: what Environment Provisioning does to an AWS account is UNKNOWN. |
| 重要な変更の網羅性 / Coverage of important changes | 10 | 7 | 6 | All breaking-for-scripts items and the Kiro, infra, plugin and compatibility items are covered. 29 of 64 (v2.11.5) and 45 of 92 (v2.11.4) item units are NOT_ANALYZED (interactive workflow, team-work and harness-specific fixes), each group with a reason. This is the weakest criterion. |
| 日英対応と読みやすさ / ja-en parity and readability | 5 | 4 | 4 | ja and en are separate sentences with the same hedges, negations and conditions; the mechanical parity flags are 0 (VERIFIED, `quality_flags` empty). Sentences are long and dense. |
| 引用の適切性 / Quote appropriateness | 5 | 4 | 4 | v2.11.5: 11 quotes, 795 characters; v2.11.4: 18 quotes, 1,394 characters (limit 1,500). Quotes are short and kept for facts that carry the key condition; conditions and exceptions use reference links. One quote per source line is a record rule, so some lines carry a quote for one fact and a link for the rest. |
| **合計 / Total** | 100 | **83** | **83** | **Target of 90 or more was not reached for either version.** |

Residual items behind the missing points (my own P2 and P3 classification; P0 0, P1 0 by my reading, which a reviewer may see differently):

| ID | Version | Class | Item |
|---|---|---|---|
| R1 | both | P2 | NOT_ANALYZED groups (team work, interactive gates, harness-specific fixes) are listed with reasons but not analyzed. A reader who works on those areas must read the CHANGELOG lines. |
| R2 | 2.11.4 | P2 | `core/scopes/aidlc-infra.md` and `core/aidlc-common/stages/operation/environment-provisioning.md` could not be read (outside the eligible path allowlist). `guard_policy: off` for `infra` and the AWS-side effect of Environment Provisioning rest on the guide and the CHANGELOG. Widening the allowlist is a human decision. |
| R3 | 2.11.4 | P2 | Unattended behavior at the `infra` code plan approval is UNKNOWN; only a trial run or the unavailable stage files could settle it. |
| R4 | 2.11.4 | P2 | The scopes guide contradicts itself on the `infra` stage count; not reconciled. |
| R5 | 2.11.5 | P2 | `status` value set of the doctor JSON and the exit code after answering the `aidlc config` update offer are UNKNOWN. |
| R6 | both | P3 | Long single-sentence claims; several claims join 3 to 4 related facts (kept together so that conditions stay next to the fact). |
| R7 | both | P3 | No claim was executed (as documented, never "verified by running"); same-agent reading is not independent verification. |

## 2. 前後比較 / Before and after

"Before" is the prompt v2 analysis in `../../operational-readiness/aidlc-final/` (stays in git, superseded for review). "After" is this directory.

| Measure | v2.11.5 before | v2.11.5 after | v2.11.4 before | v2.11.4 after |
|---|---|---|---|---|
| Specific-change claims | 8 | 24 | 4 | 21 |
| All claims (FACT / INFERENCE / UNKNOWN) | 27 (17 / 4 / 6) | 75 (64 / 5 / 6) | 24 (15 / 4 / 5) | 86 (71 / 7 / 8) |
| Quotes (characters) | 14 (1,246) | 11 (795) | 12 (1,453) | 18 (1,394) |
| Reference links with verified range hash | 0 | 32 | 0 | 57 |
| Commit pinning fields on references | none (26 old references had none) | all 43 | none | all 75; own-commit line numbers (before: 100 too high) |
| UNKNOWN with accepted reason | 6, no reason field | 6: 4 NOT_DETERMINABLE, 2 OUT_OF_SCOPE | 5, no reason field | 8: 4 NOT_DETERMINABLE, 2 SOURCE_UNAVAILABLE, 2 OUT_OF_SCOPE |
| DIRECT / CONTEXTUAL impact | 0 / 2 | 0 / 1 (plus 1 UNKNOWN classification) | 0 / 2 | 1 / 1 (plus 2 UNKNOWN classifications) |
| Item units of the section | not counted | 64: 33 cited, 2 MINOR, 29 NOT_ANALYZED | not counted | 92: 45 cited, 2 MINOR, 45 NOT_ANALYZED |
| Supplementary primary sources | none | 3 documentation ranges | none | 3 documentation ranges (+ 2 `core/` files recorded SOURCE_UNAVAILABLE) |

Claims corrected, added, removed (compared with the earlier analysis):

| Kind | v2.11.5 | v2.11.4 |
|---|---|---|
| Corrected | exit 5 now has its flags and exceptions; `unit pin` adds the git 2.38 limit and the "push main first" case; `workspace-sync` states the old behavior (a real sync) and the unchanged flags; doctor now states both warning conditions (untracked setup files; Kiro model not in the list) and that `ok` and the exit code are unchanged; plugin step is the author's step; the exit-5 pitfall `ok: true` | `kiro` / `kiro-v2` split into rename, migration (ask, `--yes`, exit 2, `project uses kiro-v2; refusing kiro`) and stored ids; `infra` now says what each stage does (Code Generation writes, Build and Test applies nothing, Environment Provisioning applies) with the guide as second source; unattended hold is limited to installs nobody asked for, on finished or archived work, that no approved plan names |
| Added | Kiro model-list behavior, `config models --quiet/--json`, Always allow narrowing, newer-record offer by install type, read-command rule, pinned-project check, gates, mockups and traceability, developer start, HTML knowledge pages, printed commands | Kiro prerequisites, Guard Policy `off` scope and limits, plan approval default, Integration branch rule, `aidlc unit` argument checks and `pin` JSON, Copilot allow/deny and the deny that no longer stops commands, Windows installer step, plugin rebuild targets and the authoring guide, knowledge-base formats, `system` and `add-repo` changes, Terraform/HCL/Bicep as existing code, older-work resume, issue report and git user name |
| Removed or reduced | "CI jobs can behave differently" is now one CONTEXTUAL item with stated assumptions and unverified items; the generic "measured figures not reproduced" UNKNOWN is now one OUT_OF_SCOPE item that also says nothing was run | the generic "no AWS service named" UNKNOWN is now two specific classifications; the "Terraform or CDK may not target AWS" UNKNOWN is replaced by the documented CDK/CloudFormation use and the SOURCE_UNAVAILABLE item |

UNKNOWNs resolved or re-justified:

| UNKNOWN before | Now |
|---|---|
| v2.11.5 "exceptions of `aidlc config`" and "pinned, copied, package-manager installs and unattended runs" (blamed the quote budget) | Resolved to FACT with reference links (specific-changes-2 and applicability-1 for the exceptions; specific-changes-4 and applicability-6 for the install types). |
| v2.11.4 "other script-breaking items (rollback, versions, add-repo, knowledge onboard, Windows step, integration branch)" | Resolved to FACT (specific-changes-10 to -13 and -16, and the checklist). |
| v2.11.4 "whether the generated Terraform or CDK targets AWS" | Re-justified: the guide names CDK/CloudFormation (DIRECT_IMPACT, FACT) and the Environment Provisioning effect on an AWS account is UNKNOWN with `SOURCE_UNAVAILABLE`. |
| "Effects on any specific AWS service not described" | Re-justified as a classification UNKNOWN with `NOT_DETERMINABLE_FROM_PRIMARY_SOURCES` and the checked sources. |

## 3. Crew findings

| Crew item | State |
|---|---|
| P0 (0) | none known |
| P1 (5), content items listed in the mission | Each of the 12 (v2.11.4) and 9 (v2.11.5) listed items is mapped to claim ids, or to an UNKNOWN with reason and checked sources, in `review-table.md` under "Crew P1 mapping". The Crew's own P1 list is not in the repository, so completeness against it is UNKNOWN. |
| Quote and line hash mismatch (0) | v2.11.4 line numbers (100 too high) are fixed by regenerating under the version's own commit; `verify-refs` MATCH 118 of 118. |
| Technical depth, coverage, AWS practicality | Improved as in the tables above; coverage and Environment Provisioning remain the weak points (R1, R2). |
| Single-agent, no blind other-model review, no human approval | Unchanged. Not claimed to be fixed. |
