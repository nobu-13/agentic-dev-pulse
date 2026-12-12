# Response to independent review, round 4

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-ja-r4.md` (official 37, candidate 78) and `independent-review-en-r4.md` (official 27, candidate 67). Both verdicts are NEEDS_CHANGES. The review files and the files of rounds 1 to 3 are unchanged. No new score is claimed: a new score needs a new independent session. No gate, threshold or scoring rule was relaxed. The target of 95 per language is not met by this response (see "What is still open").

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited. A finding that is only fixable by changing an approved record is answered with a REVIEW_REQUIRED candidate revision (status CANDIDATE) or with a written reason (JUSTIFIED).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch and need human approval before release (risk R6).
- New candidate text is machine drafted and not verified by a person. The fixes are in `scripts/_wp9/round4.py` (merged into `round1.py`): 45 literal replacements, 12 regex rules, 3 action label changes and 1 added evidence reference. 17 of the 27 changed candidates carry round 4 fixes (`phase1_1_revision.round4_fixes`). No evidence reference was added to the evidence list. One existing reference (`r5` of v2.7.0, line 11 of the pinned CHANGELOG, which already says autonomous mode skips the remaining stage gates) is also cited by the Security claim that now states it.
- Status words: FIXED_RENDERER (code or shared content, applies to official and candidate pages), CANDIDATE (REVIEW_REQUIRED revision, the official page is unchanged until a person approves it), JUSTIFIED (not fixed, reason given), CONFIRMED (the finding is real; cause and fix stated), VERIFIED_OK (checked against the source; the finding does not hold as stated, with the source facts).

## Priority findings from the briefing

### C1 / EN S-9: "a later CHANGELOG has a section" for v0.1.5

Checked against the official CHANGELOGs (fetched by commit SHA from `raw.githubusercontent.com`). The reviewers are right that no pinned CHANGELOG of v0.1.7 or later and not `main` has `## [0.1.5]`. The recorded reason is still true: the CHANGELOG at the tag commit of v0.1.6 (`4e3f7a06930a`) has `## [0.1.5] - 2026-02-24` on line 4. The tag commit of v0.1.5 itself (`c86b663f3b5f`) does not (its top section is 0.1.4). The six other metadata-only versions have their sections in the CHANGELOGs pinned at v0.1.7 and later. Details: `correction-candidate-v0.1.5-reason.md`.

FIXED_RENDERER. The round 3 wording asserted the statement for all seven pages. The page now attributes it ("The analysis pipeline recorded a reason for this update: a CHANGELOG at a later commit has a section for this version"), says what the policy is ("the analysis reads only the CHANGELOG at the commit the tag points to (one commit per version)") and does not say which commit. That is accurate for every record. This also answers EN S-9 (who recorded the reason, what "one commit per version" means) and JA C10. The data text is an approved record and is not edited. The correction candidate (name the first commit with the section) is REVIEW_REQUIRED and not applied.

### JA C2: v2.11.5 "newer AI-DLC project"

CONFIRMED, CANDIDATE. The summary, the first two key points and the theme sentence now say "a project set up by an AI-DLC newer than this computer's" (JA: このコンピューターより新しい AI-DLC で設定されたプロジェクト). `aidlc config` (exit 5) and plugin sync (exit 0) now carry their conditions ("in a project set up by ...", "with no plugin installed").

### JA C3: v2.1.3 conversational exception

CONFIRMED, CANDIDATE. The key point now says the turn can end with no nudge when the harness delivers a transcript and the most recent human prompt was answered without calling the workflow engine (`aidlc-orchestrate` or `aidlc-state`).

### JA C4: undefined terms (pin, park, land, publish, Stop hook, swarm, ledger, Conductor)

CONFIRMED, FIXED_RENDERER and CANDIDATE. Each analyzed article now has a collapsed "Terms used in this article" box (EN and JA). It lists the terms of the article text that the package glossary defines (Harness, Bolt, Conductor, Guard Policy, Unit and so on), each with the verbatim official quote, its source link and, in Japanese, the label that the translation is unreviewed. It also lists the words that the article uses and that the glossary does not define (pin, park, land, publish, wave, swarm, ledger, shard, Stop hook, preToolUse, unit-major) with the sentence "Not defined in the AI-DLC glossary. This article uses them as the CHANGELOG does". The sentence is a statement about the glossary, which was checked (18 entries, none of these words). No definition was invented, and no glossary row was added. The candidate text writes Conductor(コンダクター) at the first use of コンダクター so the glossary heading matches (v2.1.6, v2.1.7, v2.2.0). The glossary says a definition may differ in older releases (`valid_for_older_versions: UNVERIFIED`); the box says so too. Still open: a human-approved definition of these words with an official source (R22, R33).

### EN S-1, S-2: v2.7.0

CONFIRMED, CANDIDATE. "both agents" and "Integration agent" came from the `basis` lines of two claims (a pipeline phrase, not a shared template). v2.11.0 had "the integration agent's recommendation". All three now say "this analysis" (the Japanese lines already did). A test forbids these words in every candidate. The Security section states, as the Specific changes already did, that in autonomous mode the remaining stage gates are skipped under the final-batch contract (JA: 自律モードは、最終バッチ契約のもとで残りのステージゲートを省略する). The claim also cites `r5`, the existing line that says it.

### EN S-3: v2.8.2 re-confirmation condition

CONFIRMED, CANDIDATE. Summary, key point and the Compatibility claim now say the re-confirmation applies to "a summary receipt recorded before the fix, over a body that already contained the newly excluded divider" (JA the same).

### EN S-4: v2.10.0 "updating alone does not move a project to Bedrock"

CONFIRMED, CANDIDATE. The CHANGELOG supports "keeps the current provider and switches to Amazon Bedrock only when explicitly selected", not the consequence. The FACT keeps the first half. The consequence is removed rather than downgraded: the INFERENCE already in the record (`aws-developer-impact-3`, "unlikely to change the provider unintentionally, but this should be checked") carries it with its hedge. The approved record keeps the old sentence; the candidate is the fix. JA the same.

### EN S-5: analyzed CHANGELOG section on every article

FIXED_RENDERER. A generic line in the Technical Analysis card, derived from the record's own `source_metadata` (`changelog_coverage.analyzed_range`, `section_range`, `provenance.tag_commit_sha`): "Source coverage: this analysis read lines 4 to 14 of the CHANGELOG pinned at commit 215afe1 (the section for v2.8.1 is lines 4 to 15). The rest of the file was not analyzed." It says "Part of that section was not analyzed" when the record lists an unanalyzed range (none today). It is shown for all 27 analyzed records in both languages, official included, and not for the seven metadata-only records. The v2.8.0 sentence in the record stays (candidate, round 3). A v2.10.0 reader sees that only the 2.10.0 section was read, not 2.9.x.

### EN S-6: home card "3 changes"

FIXED_RENDERER. The label is now "3 AWS impact claims (0 Direct / 2 Contextual / 1 Unknown)" (JA: AWS 影響の主張 3 件(直接 0 / 文脈 2 / 不明 1)). The number was never the number of changes.

## English review (official 27, candidate 67)

| ID | Finding | Status | Response |
|---|---|---|---|
| S-1 | Pipeline wording in v2.7.0 | CANDIDATE | See above. Also v2.11.0. |
| S-2 | v2.7.0 Security omits the autonomous-mode gate skip | CANDIDATE | See above. |
| S-3 | v2.8.2 dropped condition | CANDIDATE | See above. |
| S-4 | v2.10.0 FACT overreach | CANDIDATE | See above. |
| S-5 | Source coverage uneven | FIXED_RENDERER | See above. |
| S-6 | "3 changes" label | FIXED_RENDERER | See above. |
| S-7 | Action labels do not match content | CANDIDATE | v2.8.0: the install item (`install.sh --version 2.8.0` and so on) is the upgrade step, so it is REQUIRED like the v2.8.1 install item. The item that applies only when upgrading from before 2.7.2 is RECOMMENDED (a check, and conditional by its own text). v2.2.0: the maintainer `compile` item is RECOMMENDED, because the How-to step tells maintainers not to run it. Labels are judgments, not facts. |
| S-8 | Very long sentences (v2.12.0 "Who this applies to" about 170 words; v2.11.x items 150 words) | FIXED_RENDERER (display) and JUSTIFIED (record) | An item of 300 characters or more with at least three semicolon-separated parts is shown as a lead line and a list of the cases (`splitClauses`, `data-claim-clauses`). Semicolons inside code spans, parentheses and quotes do not split. The words are unchanged, so no claim id, evidence binding or count changes. Items with long sentences and no semicolons are unchanged. Splitting a FACT in the record is still a re-analysis decision (R32). |
| S-9 | Metadata-only explanation opaque | FIXED_RENDERER | See C1. |
| S-10 | Undefined jargon (Bolt, conductor, wave, shard, preToolUse, Guard Policy, unit-major; "wave-stage" in the v2.8.2 title) | FIXED_RENDERER and CANDIDATE | Terms box (see C4). The v2.8.2 title is "Summary, review-findings and unit-command fixes". Terms with no official definition are labeled as such, not defined. |
| S-11 | Spelling and term drift | CANDIDATE | catalogue to catalog, labelled to labeled, recognise to recognize, "We infer" to "This analysis infers" in candidate text. The commands' own word `marketplace` is kept where the text quotes a command. Evidence excerpts are not touched. |
| S-12 | Kiro package page wording | FIXED_RENDERER | `packages/kiro/package.json` note rewritten as full sentences with one subject each ("This site is an unofficial tracker."; the repeated "only Kiro source" and "only candidate sources" no longer say the same thing twice). The source label "Terms" is "Terms of use at" (the value is the site). The page says "synthetic data" everywhere (EN and JA). The home package row says "No updates listed" instead of repeating "Not published yet" next to the same pill. |
| S-13 | Methodology box leaves it unclear what produced the text | FIXED_RENDERER | The first note sentence is "An AI agent that runs in Kiro, a tool this project uses, wrote the text. The record does not name the AI model. The project is not affiliated with Kiro or AWS." The model line says "Not named in the record". |
| S-14 | Advice written as FACT | CANDIDATE | v2.8.2 how-to claim no longer says a procedure "needs to use" the other command; the key point states what happens ("gets this refusal"), and the label stays a check. v2.10.0 Compatibility no longer says scripts "must be updated". The advice stays in the INFERENCE items. |
| S-15 | Raw markdown in v2.11.4 | VERIFIED_OK | The line `- **Integration branch**: <name>` is inside a code span in every place it is written, and the built page renders it in `<code>` (checked in the official and the candidate build). It is the literal line a reader has to write in `team.md`. The reviewer's text export dropped the code styling. Not changed. |
| O-1 | AWS badge contradicts text (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4) | CANDIDATE | Approved records keep `DIRECT_IMPACT`. The candidates carry the classes (round 1). The official pages change after approval. |
| O-2 | v2.8.1 wrong direction for Cursor | CANDIDATE | Candidate splits Copilot and Cursor (round 2). |
| O-3 | v2.12.0 data-loss item labeled "No action needed" | CANDIDATE | Checked in the data: the release-file repair item is REQUIRED in the approved record already. The item that carries NONE there is the `/aidlc intent delete` item (it removes the work folder and the code its Bolts were building). The candidate has RECOMMENDED for it (round 2). The candidate summary now also says that the repair removes files you added inside the runtime folder (JA C6). |
| O-4 | v2.11.3 CVE action incomplete | CANDIDATE | Fixed in the candidate (round 2). The reviewer confirms it for the candidate. |
| O-5 | v2.1.6 refusal labeled "No action needed" | CANDIDATE | Candidate: RECOMMENDED (round 2 and 3). |
| O-6 | v2.11.5 purge warning ambiguous | CANDIDATE | "Before 2.11.5" is in the candidate (round 2). |
| O-7 | Identical titles | CANDIDATE | Candidate titles (round 1). |
| O-8 | Pipeline voice and slang | CANDIDATE | "our ...", "From this I infer", "dead" hooks, "floors" are fixed in the candidates (rounds 2 and 3). |
| O-9 | Small wording | CANDIDATE | Fixed in the candidates (round 3). The v2.12.0 quick summary glosses State Version in the candidate. |

## Japanese review (official 37, candidate 78)

| ID | Finding | Status | Response |
|---|---|---|---|
| O1 | 27 identical titles | CANDIDATE | Candidate titles (round 1). The reviewer confirms. |
| O2 | English text in the basis lines (120 lines) | CANDIDATE | Candidates have the Japanese drafts (`basis_i18n.ja`, round 1). Official pages keep the marked English until approval. |
| O3 | AWS badge contradicts text (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4); home "Direct 9" | CANDIDATE | Same as EN O-1. Home total in the candidate is 4 / 30 / 21 = 55. |
| O4 | v2.12.0 file-removing repair labeled "No action needed" | CANDIDATE | Same as EN O-3: the label is on the `intent delete` item in the approved record. The candidate fixes it, and the candidate summary and key point state the removal inside the runtime folder. |
| O5 | 「シェル」 mistranslation | CANDIDATE | Fixed in candidates (round 3, ハーネスファイル一式). |
| O6 | 「壊れた」 for "missing or changed" | CANDIDATE | Fixed in candidates (round 2). |
| O7 | v2.1.6 key point loses its condition and gets "No action needed" | CANDIDATE | Fixed in candidates (rounds 1 to 3). |
| O8 | v0.1.5 unsupported claim | FIXED_RENDERER | See C1. |
| O9 | Undefined terms | FIXED_RENDERER and CANDIDATE | See C4. |
| LOW 1 | `fixture`, `floor` | CANDIDATE | The candidate has テスト用データ(fixture); the remaining `フィクスチャ` (v2.1.4) is now テスト用データ(fixture) too. "coverage floor" is the CHANGELOG's term and stays 下限. |
| LOW 2 | Same sentence twice on the home card (v2.12.0) | FIXED_RENDERER | Key points that repeat the lead (character bigram overlap of 0.6 or more) are dropped on the home featured card and the article header (`withoutRepeats`). |
| LOW 3 | Kiro "information source limits" read as fragments | FIXED_RENDERER | See S-12; the JA note is rewritten as full sentences. |
| C1 | v0.1.5 | FIXED_RENDERER | See above. |
| C2 | v2.11.5 | CANDIDATE | See above. |
| C3 | v2.1.3 | CANDIDATE | See above. |
| C4 | Terms | FIXED_RENDERER and CANDIDATE | See above. |
| C5 | v2.1.6 joins two conditions with 「ため」; the AWS section lacks the HUMAN_TURN condition | CANDIDATE | The key point says the autonomous exemption exists "so unattended runs do not deadlock" and, as a separate sentence, that an empty ledger fails open (EN and JA). The AWS section says CI is refused "once a HUMAN_TURN has been recorded in the ledger (an empty ledger fails open)". |
| C6 | v2.12.0 intro omits the removal of files added in runtime | CANDIDATE | EN and JA summary say it. |
| C7 | Term and register drift | CANDIDATE (partly JUSTIFIED) | フィクスチャ to テスト用データ(fixture), あなた to 利用者, 三つ to 3つ. Kiro page 合成データ only. JUSTIFIED: です・ます and である mixed in machine drafts needs a Japanese reader (R25). |
| C8 | Kiro limits fragments; home duplicate | FIXED_RENDERER | See S-12 and LOW 2. |
| C9 | "このリポジトリ自身の" and "AWS の identity" | CANDIDATE | v0.1.7 and v2.3.0 name the repository (上流リポジトリ(awslabs/aidlc-workflows)); `identity` is AWS の認証情報の主体(identity) (the CHANGELOG's term stays in parentheses). |
| C10 | 「記録された理由によれば」 | FIXED_RENDERER | See C1. |

## Renderer changes (all pages, including official)

- `site/src/lib/analysis.ts`: metadata-only wording; `changelogCoverage`; `articleTerms`. `types.ts`: `source_metadata` on the detail record.
- `site/src/lib/extract.ts`: `splitClauses`, `withoutRepeats`. `ClaimItem.astro`, `DetailPage.astro`, `OverviewPage.astro`, `global.css`.
- `site/src/lib/i18n-ui.ts`, `i18n.ts`, `localize.ts`: new strings (EN and JA), the home card label, "Terms of use at", "synthetic data", the model line, the first methodology note sentence.
- `packages/kiro/package.json`: `repository_note` and `repository_note_ja` rewritten as full sentences. This is shared package content, not an approved record.

Tests: `site/tests/round4-review.test.ts` (17 tests: units for the coverage line, terms, splitting and repeats; rendered candidate build for coverage on every analyzed article in both languages, the v0.1.5 wording, the home label, the Kiro page, the terms box, the split item, the methodology note and the candidate fixes), `tests/adp/test_wp9_candidates.py` (11 new round 4 tests; the review round is `independent-review-round-4`), `site/tests/agentic.test.ts` (model line), `site/tests/round2-review.test.ts` (metadata-only wording). No check was loosened. The two changed expectations follow new wording.

## What is still open

- The official build stays at the review scores until a person approves the candidates (R5). The renderer fixes need approval too (R6).
- Neither language reaches 95 in this response and none is claimed. A new independent session must re-score the round 4 state.
- JUSTIFIED: splitting FACT claims in the record (R32), JA register (R25), glossary rows with an official source for pin, park, land, publish, wave, swarm, ledger, shard (R22, R33), the attribution prefix (R27), S-15 (already code), quoted input examples, S-L10 and S-L11 of round 3 (R31).
- Correction candidate for the v0.1.5 recorded reason: `correction-candidate-v0.1.5-reason.md` (REVIEW_REQUIRED, not applied).
- All round 4 candidate text is machine drafted.
