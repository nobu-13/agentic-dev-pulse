# Response to independent review, round 1

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-en.md` (official 48, candidate 45) and `independent-review-ja.md` (official 58, candidate 49). Both verdicts are NEEDS_CHANGES. The two review files are unchanged. Scores are not recomputed here: a new score needs a new independent session, and nothing below claims one. No gate, threshold or scoring rule was relaxed.

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited. A finding that is only fixable by changing an approved record is answered with a new REVIEW_REQUIRED candidate revision (status CANDIDATE) or, where that is not possible, with a written reason (status JUSTIFIED).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch only and need human approval before release (risk R6).
- All new candidate text (titles, sentence replacements, Japanese drafts) is machine drafted and not verified by a person. Each replacement restates a claim of the same record. The list is `scripts/_wp9/round1.py`. No evidence was added or changed.
- Status words: FIXED_RENDERER (code, applies to official and candidate pages), CANDIDATE (new REVIEW_REQUIRED revision, official page unchanged until a person approves it), JUSTIFIED (not fixed, reason given), PARTIAL.

## Verification of the fixes

- `site/tests/round1-review.test.ts` (13 tests) exports the candidate review data with `scripts/phase1_1_review_build.py --data-only`, runs a real `astro build` on it and checks rendered HTML (badge, counts, approval wording, Japanese basis, titles, glossary link, metadata-only labels, FACT legend, source type). It also unit-tests the badge and count derivation.
- `tests/adp/test_wp9_candidates.py` has four round 1 tests (titles, AWS classes, no internal process words or em dashes, v2.11.0 Guard Policy sentence). The older "no new facts" test now allows exactly the documented literal replacements and nothing else.
- Full results are in `regression-results.md` (section "Round 1").

## English review

| ID | Finding | Status | Response |
|---|---|---|---|
| O-H1 | v0.1.7, v0.1.8 badge says Direct, text says no effect | CANDIDATE + FIXED_RENDERER | The approved records keep `classification: DIRECT_IMPACT`, so the official pages cannot change. Candidates set `aws_impact_class: UPSTREAM_REPO_CI_CD`. The page badge and the three counts now derive from `aws_impact_class` when present (`impactBucket` in `site/src/lib/updates.ts`, backward compatible: without the field the old rule applies). Rendered candidate: badge not "Direct impact stated", direct count 0. |
| O-H2 | v2.11.4 badged Direct, source names no AWS service | CANDIDATE | The WP9 heuristic proposed AWS_DEVELOPER_CONTEXT, which the English review (C-H2) and the Japanese review (C-05) both rejected for a FACT claim. The candidate now uses NOT_STATED ("No AWS impact stated"), which matches the source (Terraform or CDK, no AWS service). The omission that Environment Provisioning applies changes to real infrastructure is JUSTIFIED: adding it is new analysis content that needs a source re-read by a person. |
| O-H3 | FACT legend promises a quote, 745 of 906 FACT claims have a link only | FIXED_RENDERER + JUSTIFIED | The legend (EN and JA, `kindHelp`) no longer promises a quote: it says to open the evidence for the pinned source lines, with a quoted excerpt where one is recorded. This applies to official pages too. Adding quotes to 745 claims is JUSTIFIED as not done: a quote copies CHANGELOG text into the repository, which the source-license check (WP4, source coverage report) must clear first, and it changes approved evidence. Remains risk R21. |
| O-M1 | Bedrock mention shown as Direct (v2.9.0, v2.10.0) | CANDIDATE + FIXED_RENDERER | Same mechanism as O-H1. The candidates carry PRODUCT_AWS_DEPENDENCY. v2.1.5 is deliberately left Direct (see C-07 below). |
| O-M2 | "Unknown claims" differs between card and article | FIXED_RENDERER | The card and sidebar count is now labeled "Unknown impact claims" (JA: 影響が不明の主張) and the sidebar adds a separate row "Unknown items (all sections)" with the count of UNKNOWN claims. Both numbers are shown and named. Applies to official pages. |
| O-M3 | Undefined AI-DLC jargon, glossary not linked | PARTIAL | Each analyzed article now links to the package glossary (`data-glossary-hint`). Defining HUMAN_TURN, ledger, engine, receipt, wave and the others is JUSTIFIED as not done: glossary entries must be VERIFIED_OFFICIAL with an official source URL (`parseGlossary`), and writing definitions without that source would invent facts. Needs a human to approve entries. Remains risk R22. |
| O-M4 | Dense phrasing in v2.11.x and v2.12.0 | PARTIAL | The grammar slip "carry on on" is fixed in the v2.12.0 candidate. Splitting 6 to 8 sentence claims and rephrasing them is JUSTIFIED as not done: it is a rewrite of claim text across many claims, which is re-analysis, and a rewrite without a reader can drop a safety condition. The reviewers confirmed the conditions are present today. |
| O-M5 | v2.1.6 card lacks conditions, action labels | PARTIAL | The candidate Quick Summary item now names the person's turn (HUMAN_TURN entry in the audit ledger) and states that autonomous Construction and an empty ledger are exempt. The action labels ("No action needed" on the hook claim) are JUSTIFIED as unchanged: the label is a judgment about what a reader must do and needs a person. |
| O-M6 | v2.11.5 purge warning ambiguous | CANDIDATE | Quick Summary and summary (EN and JA) now say to pass the value with the flag name the error message lists, and that before 2.11.5 a purge without its filter deleted every parked attempt for that slug. |
| O-M7 | Kiro package page internal wording | FIXED_RENDERER + shared content | "Verified in phase 1" is now "Collection tested", "Covered" is "Source mapped", the raw token NOT_COVERED is shown as "Not covered", "(H-1)" and "sources.json" are gone from the Kiro repository note, and the Crew note says collection was tested on synthetic data only and no Kiro update is published (`packages/kiro/package.json`, EN and JA). |
| O-L1 | 27 identical titles | CANDIDATE | Each analyzed candidate gets "AI-DLC vX: main change" (EN and JA) restated from its first Quick Summary item or summary. A test asserts 27 distinct titles and that the approved titles are untouched. The official titles stay until a person approves the candidates. |
| O-L2 | Metadata-only pages print NOT_APPLICABLE and "Unknown items are always shown" | FIXED_RENDERER | Accuracy shows "Not applicable (no analysis)", the AWS fields show "Not assessed", the approval row says "Approved for publication (release metadata only)", and the "unknown items are always shown" line appears only on analyzed pages. |
| O-L3 | Privacy says "no forms" | FIXED_RENDERER | EN and JA text now says no sign-up or contact forms, and names the search and filter boxes as the only forms, which run in the browser. |
| O-L4 | v2.7.0 omits "in one operation" | CANDIDATE | Quick Summary (EN, JA) now says the whole tree is replaced in one operation while nothing else is running. |
| O-L5 | v2.11.0 bullet hides that the variable is no longer read | CANDIDATE | Bullet rewritten: warns and asks, needs `-Yes`, `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read. |
| O-L6 | Idioms: closes the trap, hooks were all dead, this cut, this bundle | CANDIDATE | Replaced in v2.1.3, v2.8.1, v2.2.0 (also JA) and v2.8.0. GA is spelled out in v2.2.0. |
| O-L7 | v2.8.0 Quick Summary UNKNOWN does not match the Unknowns group | JUSTIFIED | Aligning them means choosing which unknown the summary should carry, which is analysis. Remains risk R23. |
| O-S1 | GA4 Enhanced Measurement may send outbound click and search events | JUSTIFIED (already covered) | Already a checked precondition: `docs/ops/analytics.md` (Human setup) and step 7 of `publication-runbook.md` require Outbound clicks and Site search off before `PUBLIC_GA_MEASUREMENT_ID` is set, verified in DebugView. GA admin is out of scope for agents. |
| C-H1 | Candidate page badge still Direct | FIXED_RENDERER | See O-H1. Verified by a rendered candidate test. |
| C-H2 | v2.11.4 label contradicts FACT kind | CANDIDATE | See O-H2. |
| C-H3 | FACT legend and quote coverage | FIXED_RENDERER + JUSTIFIED | See O-H3. |
| C-M1 | v2.9.0, v2.10.0 page badge | FIXED_RENDERER | See O-M1. |
| C-M2 | No English wording fix in candidates | CANDIDATE | Round 1 adds the English fixes listed above. |
| C-L1 | Six-value claim label vs three-value page badge not explained | JUSTIFIED | Each claim label has its own help line on the page, and the badge text names the three buckets. A page-level explanation is a design change for human approval. Remains risk R24. |

## Japanese review

| ID | Finding | Status | Response |
|---|---|---|---|
| P-01 | 120 English basis strings on 27 official pages | CANDIDATE | Official `basis` is English only and cannot change. The 120 Japanese drafts already existed. This round adds a rendered check: on the candidate build the Japanese pages show the Japanese basis with no English-fallback marker (`round1-review.test.ts`). The official pages keep the marked English fallback until the candidates are approved. |
| P-02 | AWS badges Direct on v0.1.7, v0.1.8, v2.9.0, v2.10.0 contradict text | CANDIDATE + FIXED_RENDERER | See O-H1 and O-M1. |
| P-03 | Metadata-only approval and "unavailable" ambiguous | FIXED_RENDERER | See O-L2. "Not available" is replaced by "Not assessed" (JA: 評価していません) on metadata-only pages. |
| P-04 | Undefined jargon | PARTIAL | See O-M3. The glossary link is added. Terms are not defined without an official source. |
| P-05 | Overlong claims | JUSTIFIED | See O-M4. |
| P-06 | v2.11.0 summary omits the Guard Policy default change | CANDIDATE | Summary and Quick Summary (EN and JA) now say the earlier `strict` default of `security-patch` and `infra` is lowered and that `Mode: strict` in team memory still wins. Both come from claims 0 and 52 of the same record. |
| P-07 | Mistranslations (enforcement floor, this cut, broken release files) | CANDIDATE | "preToolUse 下限" is now "preToolUse による強制(enforcement floor)"; "このカット" is "このリリース"; "壊れたリリースのファイル" is "欠けている、または変更されたリリースのファイル". |
| P-08 | Notation (Github Tag, spaces, register, Unit naming, repeated card sentence) | PARTIAL | FIXED_RENDERER: "Github Tag" becomes "Git tag" (`github_tag` added to `TYPE_NAMES`). CANDIDATE: stray spaces before ひとつ, ふたつ, みっつ and after punctuation in v2.8.1 removed. JUSTIFIED not done: です・ます versus だ・である across articles, Unit/ユニット naming and the repeated top and card sentence. Unifying them re-translates many articles and needs a Japanese reader to confirm. Remains risk R25. |
| P-09 | Raw enum values (NOT_APPLICABLE, github_release, NOT_COVERED) | FIXED_RENDERER | Accuracy, source type (`typeDisplayName` in sidebar and source details) and the division note token are readable now. |
| P-10 | Link-only evidence | JUSTIFIED | See O-H3. The legend now states it. |
| C-01 | Page badge still old | FIXED_RENDERER | See O-H1. |
| C-02 | "Approved" wording on REVIEW_REQUIRED pages | FIXED_RENDERER | `DetailPage.astro` chooses the wording by `review_status`. Pending pages say a person has not yet approved this revision (header line, methodology card). Approved pages keep the old wording. Rendered candidate test and the updated `agentic.test.ts` (its preview record is REVIEW_REQUIRED and previously asserted the old, wrong sentence). |
| C-03 | Internal process words in Japanese drafts | CANDIDATE | 両エージェント, 統合エージェント, 統合時の解釈 replaced in `ja_part1.py` and `ja_part2.py`. A test fails if they return. |
| C-04 | Mixed narrator (筆者, 私たち, 分析者, AI の) | CANDIDATE | All now read "この分析の". |
| C-05 | v2.11.4 label vs FACT | CANDIDATE | See O-H2. |
| C-06 | Bare line numbers, undefined English labels | PARTIAL | "CHANGELOG の" is added before bare line numbers in the drafts. The labels divider, unit refusal, advisory edge, receipt, skeleton ceremony and swarm dispatch are product terms. Translating or defining them needs verified sources, so JUSTIFIED as not done (risk R22). |
| C-07 | v2.1.5 class vs Bedrock model access | CANDIDATE | The claim says the 1M window requires Bedrock model access for the reader's account. The class proposal is withdrawn and the approved Direct classification stays. The page badge for v2.1.5 stays "Direct impact stated" (tested). |

## What is still open after this round

Risks R3, R4, R5, R6 and R13 stay as they were. New risks R21 to R25 are in `remaining-risks.md`. No independent session has re-scored the result, so no score is claimed.
