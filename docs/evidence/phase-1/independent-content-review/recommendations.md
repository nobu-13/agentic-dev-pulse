# Recommendations (proposals only; nothing here was implemented)

This review changes no article, record, Agent Prompt, Quality Gate, Publication Gate, Source Registry or UI. The items
below are for the human decision on fixes. References C1 to C10 point to `common-findings.md`.

## R1. Article fixes before any publication (fix type 1)

Priority order:

1. **Blocking (NOT_RECOMMENDED until fixed):**
   - v2.11.5-F01 (CRITICAL): replace "remove the `30`" with "pass the value with its flag name, as the refusal message lists"; never suggest the bare `purge`.
   - v2.12.0-F01 (HIGH): rewrite the en text of `compatibility-8` to match L125 (claim records under `refs/aidlc/claims/...`, plans under `refs/aidlc/plans/...`, `aidlc unit claim` exits 1 in the lead's project); remove the duplicate of `compatibility-10`.
   - v2.1.4-F01 (HIGH): remove `AIDLC_SKIP_ARTIFACT_GUARD=1` as an alternative to auto-approval and the CodeBuild/CodePipeline examples; state that automation must drive gates normally (L7, L9).
2. **Mandatory findings (53 in total, in 24 candidates, including the 3 above):** listed per version in `findings.json` (`mandatory: true`) and in each `versions/<version>.md`.
3. **Titles:** replace the 27 version-only titles; reviewer suggestions are in `review-results.json` and the version files. Product spelling "AI-DLC" needs a human decision (R4).
4. **Metadata-only v0.1.2 to v0.1.6:** reword the not-analyzable reason to "no section for this version at its tagged commit".

After any fix the Record Hash and Review Digest change, so the affected version review in this folder becomes stale.
A re-check of the changed claims (not a full re-review) is enough if the fix list is followed.

## R2. Agent Prompt changes (fix type 2)

| ID | Change | Addresses |
|---|---|---|
| P1 | A Quick Summary item or action must keep every condition and exception of the claims it cites (who, which harness, which install channel, pinned or not, terminal or unattended), or point to the claim ("in some setups, see ..."). | C1, C8 |
| P2 | An action must come from the CHANGELOG. If the agent derives one, label it INFERENCE and state its risk. Never advise removing an argument of a destructive command or setting a SKIP/bypass variable unless the CHANGELOG says so. | C2 |
| P3 | AWS Developer Impact: if the section names no AWS service, write one UNKNOWN and, at most, a conditional inference that names no AWS product. Never call a third-party tool an AWS product. | C3 |
| P4 | Title: "AI-DLC vX.Y.Z: <main change>", limited to what the section says; add "(tag only)" where it applies. | C4 |
| P5 | ja writer: translate the meaning; use the term list (synthetic CI 「テスト用の自動実行 CI」, settlement of a swarm 「確定」 (not 「決済」), build 「ビルド」, breaking change 「破壊的変更」 or 「既存スクリプトとの互換性に影響する変更」); keep tense (a fixed bug is past). | C5 |
| P6 | Write ja and en of a claim from the same source line and check both name the same commands, paths and exit codes. | C6 |
| P7 | No process words in reader text (bundle, sources checked, field names, "this check has not been run"). | C7 |
| P8 | The QS must cite every claim with action REQUIRED, or not say that nothing else needs action. For a roll-up release, say from which version the reader is affected. | C8 |
| P9 | For large sections (20,000 characters or more), split the article work by CHANGELOG sub-heading and run the condition check per chunk. | C1 |

## R3. Deterministic checks for the Quality Gate (fix type 3)

Each check was exercised informally by this review's scripts (`tooling/`), except where noted.

| ID | Check | Result here | Mode |
|---|---|---|---|
| G1 | ja/en code-span and number overlap per claim; fail below a threshold (for example Jaccard of code spans at most 0.34 with 2 or more differing spans). | 1 hit in 1,147 claims, a true HIGH (v2.12.0 `compatibility-8`) | fail |
| G2 | Two claims of one article with near-identical text in one language and different text in the other. | would catch the same case | warn |
| G3 | AWS product names in INFERENCE or FACT text that do not occur in the cited section. | 10 hits (CodeBuild, CodePipeline), all in findings | warn, human review |
| G4 | Action text with risk words (`SKIP_`, bypass, `--force`, purge, delete, remove) when the cited line does not contain the same advice. | would flag v2.11.5 how-to-use-6 and v2.1.4 aws-developer-impact-1 (NOT_EXECUTED as a script) | mandatory human review |
| G5 | Title is version-only, or product spelled differently from the release `name`. | 27 of 27 | fail |
| G6 | Process word list in reader text. | 7 kinds in 14 versions | fail (after removing false positives such as a legitimate "bundle" in product text) |
| G7 | Condition words recorded on a cited line (`condition_words`) missing from a QS or action that cites the claim. | 55% missing over all FACTs (too noisy as a gate) | warn only |
| G8 | Every claim with action REQUIRED is cited by a QS item; a QS that states completeness is checked against it. | NOT_EXECUTED | warn |
| G9 | Evidence of type QUOTE must have text found in the cited source; a pipeline label must use another type. | 7 `e2` references | fail |
| G10 | Glossary check for known mistranslations in ja (同期的な CI, 決済, 建築 for build). | 3 known terms | warn |

## R4. Decisions that need a human (fix type 4)

1. Whether derived (not stated) recommended actions are allowed in articles at all (C2).
2. Product spelling in titles and text: "AI-DLC" (CHANGELOG and release names) or "AIDLC" (C4).
3. Whether v0.1.2 to v0.1.6 may be analyzed from a later commit's CHANGELOG, or stay Metadata-only with reworded reasons (C9).
4. Whether a Japanese-speaking reviewer reads at least the Quick Summary and actions before approval (C5).
5. Whether the source URL of Tag-only items should be the tag tree URL instead of `/releases/tag/` (C9).
6. The open items from the review package remain open: a named source enablement approver, and display of Tag-only and Metadata-only entries.

## R5. Order of work (proposal)

1. Fix the 3 blocking articles and re-check them.
2. Decide R4.1 to R4.3, then apply mandatory fixes to the 16 REVISION_REQUIRED analyzed articles and the 5 REVISION_REQUIRED Metadata-only sheets.
3. Add G1, G5, G6 and G9 (cheap, clear) before the next scheduled run; G3, G4, G7, G8, G10 as warnings.
4. Then human fact check and approval, starting with the 10 RECOMMENDED candidates.
