# Response to independent review, round 6

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-ja-r6.md` (Session A, official 39, candidate 74), `independent-review-en-r6.md` (Session B, official 73, candidate 83) and `cross-language-parity.md` (Session C, no numeric score). All three verdicts are NEEDS_CHANGES. The review files and the files of rounds 1 to 5 are unchanged. No new score is claimed: a new score needs a new independent session, and the post-r6 scores are NOT_EXECUTED. The target of 95 per language is not met and this response does not claim it. No gate, threshold or scoring rule was relaxed.

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited (`git diff e2aea21 -- data docs/approvals docs/evidence/phase-0 docs/evidence/phase-1` is empty). A finding that is only fixable by changing an approved record is answered with a REVIEW_REQUIRED candidate revision (status CANDIDATE) or with a written reason (JUSTIFIED). The official build cannot change without human approval, so every official-build finding that the candidate already fixes stays open on the official page until a person approves the candidate (risk R5).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch and need human approval before release (risk R6).
- New candidate text is machine drafted and not verified by a person. The fixes are in `scripts/_wp9/round6.py` (merged into `round1.py`): 60 literal replacements (English and Japanese lines counted separately), 2 regex rules, 3 claim edits (FACT to INFERENCE, v2.11.5), 2 added key points (v2.11.3, v2.11.5) and 1 key point claim-id edit (v2.11.5). 14 of the 27 changed candidates carry round 6 fixes (`phase1_1_revision.round6_fixes`). No evidence reference was added to any evidence list. Every added sentence restates a claim of the same record, the glossary text on this site, or says what the pinned CHANGELOG does not say.
- Status words: FIXED_RENDERER (code or shared content, applies to official and candidate pages), CANDIDATE (REVIEW_REQUIRED revision), JUSTIFIED (not fixed, reason given), CONFIRMED (the finding is real; cause and fix stated), OFFICIAL_ONLY (the finding exists in approved records and the candidate already fixes it; no further change possible without approval).

## What was caused by what

Session C found that English and Japanese pages choose different key points above the fold, different term cards and a different "not defined" note. The cause is one design flaw: the renderer matched words and applied the 160-character limit on each language's own text. The fix is in code (`site/src/lib/extract.ts`, `DetailPage.astro`, `OverviewPage.astro`, `PackageDetailPage.astro`):

- Which key points appear is decided once, on the English text. Both languages then render the same items. A Japanese sentence is never cut and is never the reason an item is dropped.
- Items are ranked by their own action label (REQUIRED, then RECOMMENDED, then the rest). The chosen items keep their original order. A REQUIRED item may have a first sentence up to 100 characters longer than the limit, so a required action is not left below the fold only for its length. Before, an English reader of v2.11.1 saw no REQUIRED item above the fold.
- The lead (present or not, number of sentences) and the "repeats the lead" filter are decided on the English text too, so a lead no longer exists in one language only (parity O-7, O-11).
- Term cards and the "not defined in the glossary" note are detected on the English text for both languages (parity O-5, C-4).
- A parity test builds both the official data and the candidate review data and compares all 34 articles in both builds: same number of key points, same lead presence, same term cards, same note (`site/tests/round6-review.test.ts`). The candidate and the official build both pass (34 of 34).

This is a renderer change. It alters the page of every official article too (for example the v2.11.1 key points). It needs human approval like the other renderer changes.

## Session A (Japanese), official and candidate

| Finding | Status | What was done or why not |
|---|---|---|
| O-1 HIGH English reasons in 27 Japanese pages | OFFICIAL_ONLY | Candidate has 0 such lines (checked by the reviewer). The approved records carry English `basis` without `basis_i18n.ja`; fixing the official page needs a new approved revision. Candidate approval is the path (R5) |
| O-2 HIGH AWS badge contradicts text (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4) | OFFICIAL_ONLY | Candidate reclassifies (round 1 and later). The claim-level class legend is now also shown on the article itself: each article lists the AWS tags it uses with their meaning (`data-impact-class-legend`, FIXED_RENDERER). This covers X-13 |
| O-3 MEDIUM identical titles | OFFICIAL_ONLY | Candidate has reader titles (round 1) |
| O-4 MEDIUM internal key names (`how_to_use`, `specific_changes`) | OFFICIAL_ONLY | Candidate fixed in rounds 2 and 5. The two remaining Japanese references by field name (`unknowns`, `constraints`, `applicability`, `compatibility`) are replaced by the section labels (see X-9) |
| O-5 MEDIUM "shell" translated as シェル | OFFICIAL_ONLY | Candidate uses ハーネスファイル一式 |
| O-6 MEDIUM v2.11.5 conditions dropped in the summary | OFFICIAL_ONLY | Candidate has both conditions |
| X-1 MEDIUM Gate Japanese longer than the verified quote | FIXED_RENDERER (shared content) | `packages/aidlc/glossary.json`: the Japanese Gate text now translates only the verified first sentence. The same pass restores identifiers and paths that the Japanese text had dropped for Intent (fields and record directory), Scope (the 11 scope names), Copy Channel (Bun-shaped and the two Kiro runtime paths), Conductor (Engine, the three actions) and Unit (the WHAT), and Walking skeleton says "human-authorized" as 人間が許可した. `glossary_version` 2026-12-12.4 |
| X-2 MEDIUM glossary headings differ from official names | FIXED_RENDERER | The heading is the official term name (Approval gate, Native channel, Copy channel, Unit of work). The name used in this site's articles is shown under the entry ("called Gate in this site's articles"), on the package page and in the article term box. An article-level lookup by `data-glossary-term` and `data-article-term` still uses the site's name |
| X-3 MEDIUM v2.11.5 advice shown as FACT | CANDIDATE | `how-to-use-4`, `how-to-use-5` and `how-to-use-6` are INFERENCE with a basis in both languages. The FACT key point and the summary state only what the CHANGELOG says (a purge without its filter deleted every parked attempt) and say that the advice is an inference. A new INFERENCE key point carries the three pieces of advice. The FACT key point no longer cites a claim that is now an INFERENCE |
| X-4 MEDIUM v2.11.4 `copilot -p` condition missing in the key point | CANDIDATE | The key point now says a `copilot -p` job that allows only `shell(bun)` or `shell(aidlc)` needs `--allow-tool='shell(.aidlc/bin/aidlc-engine)'`, in both languages. The `--deny-tool` text from round 4 stays |
| X-5 LOW terms without a gloss (Record dir, Engine, swarm, shard, sensor, CodeKB and others) | JUSTIFIED | The CHANGELOG uses these words without defining them and the official glossary has no entry. A gloss written here would be the project's own definition, not a quote. Engine and Record dir stay as quoted in the glossary text (they are the official words). Defining them is a human-approved glossary decision (R22, R33) |
| X-6 LOW cut glossary quotes not shown as cut | FIXED_RENDERER | Each entry has `quote_scope`: ENTRY (the whole official entry) or OPENING (only the opening sentence or sentences). Checked against `docs/guide/glossary.md` at each entry's source commit: 7 ENTRY (Scope, Phase, Board, Claim, Lead's project, Space, Walking skeleton) and 11 OPENING. An OPENING quote shows `[...]` and the page note explains it. The Python validator requires the field (`src/adp/glossary.py`). AI-DLC (README sentence) is OPENING |
| X-7 LOW register and Unit naming, spacing | JUSTIFIED | The です・ます and である split comes from separately machine-drafted records. Rewriting every claim to one register is a rewrite of 27 candidates and has to be read by a Japanese reader (R25, R40). Not changed |
| X-8 LOW quoted screen messages without a reading | CANDIDATE (partly) | Plain-language readings added for the two named messages (v2.11.5 hard-link message, v2.11.2 `refreshing .claude ...`). Other quoted messages stay quotes by design |
| X-9 LOW references to section names that the page does not show | CANDIDATE | `applicability`, `compatibility`, `constraints`, `unknowns`, 適用条件の項目, 未確定事項 are replaced by the page's section labels (対象となる人, 互換性, 制約, 不明な点) in v2.11.0, v2.11.1, v2.11.2, v2.11.3, v2.12.0 and v2.9.0. The v2.11.0 reference now states the strict-lock condition in place |
| X-10 LOW v2.11.3 key points miss the approval-spoofing fix | CANDIDATE | New FACT key point (action NONE) for the Claude desktop app message that no longer counts as your reply, citing the two existing claims |
| X-11 LOW v0.1.8 does not say whose CI it is | CANDIDATE | The summary key point says these are changes to the upstream repository's own workflows and that the CHANGELOG does not say they affect a user's environment |
| X-12 LOW v0.1.5 check date after the last verification | FIXED_RENDERER | The sentence says that the later-section check is a separate check from the last verification time on the page. The dates themselves are correct (2026-12-12 project check, 2026-12-11 pipeline retrieval) |
| X-13 LOW fourth AWS tag not in the legend | FIXED_RENDERER | See O-2: the article lists every AWS tag it uses, with its meaning |

## Session B (English), official and candidate

| Finding | Status | What was done or why not |
|---|---|---|
| 1 HIGH official AWS badge contradicts text (v0.1.7, v0.1.8, v2.11.4) | OFFICIAL_ONLY | Same as JA O-2 |
| 2 MEDIUM generic official titles | OFFICIAL_ONLY | Candidate has reader titles |
| 3 MEDIUM dropped possessive apostrophes in v2.11.5 | CANDIDATE | Ten phrases restored (the plan's own defaults, the dropped request's plan question, the agent's retyping, every listed stage's open findings, the Unit's earlier stages, every landed Unit's work, the team's and the project's own rules, a teammate's clone, each other's diffs, the owner's next step) |
| 4 MEDIUM glossary quotes relabelled and silently shortened | FIXED_RENDERER | See JA X-2 and X-6: official names as headings, `[...]` after every opening-only quote, and the note on the page says what the mark means |
| 5 MEDIUM "Data published: 27 updates" on a preview package page | FIXED_RENDERER | The source line follows the review state of the updates it counts. All pending: "Drafts pending human review: N updates (not published)". Some pending: "Data: N updates, K of them drafts pending human review (not published)". None pending: unchanged wording. A note says the counts of different sources overlap, because an update can use several sources. The official build is unchanged ("Data published"). `data-collection` takes the values published, pending, mixed, none |
| 6 MEDIUM v2.11.0 "Three changes break scripts" lists a different pair | CANDIDATE | The summary now names the three that the CHANGELOG names (`--reapprove` retired, a composed plan writes no scope file, `install.ps1` under UAC) in both languages. The `[y/N]` confirmation change is stated as a separate change |
| 7 MEDIUM undefined and internal terms (State Version, "bundle text") | OFFICIAL_ONLY | Candidate has the State Version gloss and no "bundle" (rounds 2 and 5) |
| 8 LOW "Per the CHANGELOG:" 65 times in v2.11.3 | OFFICIAL_ONLY | Candidate uses "According to the CHANGELOG,". The same pass fixes the lower-cased product names that the prefix produced ("claude Code", "gitHub Copilot", regex rule) |
| 9 LOW spelling mix | OFFICIAL_ONLY | Candidate unified (round 3) |
| 10 LOW About page overstates dates | FIXED_RENDERER | The About page (both languages) says the publication date is shown when the source gives one and that a tag-only entry shows "Not recorded" |
| 11 LOW Guard Policy off "not stated" vs the glossary | CANDIDATE | The v2.11.0 basis and unknown item say that the CHANGELOG does not list what `off` skips, and quote the site glossary (the setting decides whether a changed input reopens its approval and which fences hold) |
| 12 LOW v2.1.6 bypass phrased as a requirement | CANDIDATE | The key point now begins "Only synthetic CI against bare fixtures should set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1", says it turns off the approval gate, and adds that it also disables the Kiro blocking and is documented only for such runs, so it is not set where a person should approve. The first sentence is 140 characters, under the key-point limit, so the limit is in the key point itself (test `test_r6_v216_key_point_names_the_bypass_limit_in_both_languages`). Same fix covers parity O-6 |
| 13 LOW ghost stage, v1 flow, "affected scripts and PCs listed in the analysis" | CANDIDATE | v1.0.0 says the CHANGELOG does not define "ghost stage". v2.9.0 says the CHANGELOG calls it the v1 flow and the list of the 18 stages is not in the analyzed section. v2.11.4 now points at the "Who this applies to" section |

## Session C (cross-language parity)

| Finding | Status | What was done or why not |
|---|---|---|
| O-1 English reasons in 27 Japanese pages (MEDIUM) | OFFICIAL_ONLY | See JA O-1 |
| O-2 hiragana numerals in v2.11.0 | OFFICIAL_ONLY | Candidate has none. The v2.11.0 JA summary now says 3つ with a full-width colon list |
| O-3 key points differ in 19 articles | FIXED_RENDERER | See above. The key point of a few candidates was also rewritten so that the Japanese first sentence carries the same content as the English one (v2.11.0, v2.11.2, v2.9.0, v2.11.4: one sentence joined with a colon or comma instead of a heading sentence followed by the content). Candidate key points checked: REQUIRED items now appear above the fold in both languages |
| O-4 `--channel` dropped in the plain update rule | CANDIDATE | Both Japanese places say `--channel` なしの `aidlc update` |
| O-5 term cards and "not defined" notes differ | FIXED_RENDERER | Canonical detection on the English text. Tested on both builds |
| O-6 v2.1.6 Japanese key point drops the bypass limit | CANDIDATE | See EN 12. The Japanese first sentence names fixture test data and the limit |
| O-7 lead sentence only in Japanese (4 articles) | FIXED_RENDERER | Lead presence decided on the English text |
| O-8 Japanese glossary entries shorter, identifiers dropped | FIXED_RENDERER (shared content) | See JA X-1. The "公式の文章を日本語に訳したものです" note stays: the entries are now translations of the quote, which is what the note says |
| O-9 minor wording differences | CANDIDATE (partly) | Fixed: v2.11.1 "限られる" to である, v2.7.0 "でしか解決できない" to a requirement of an administrator policy change, v2.8.1 "only" restored, `--user-input` code span. Not fixed: the v2.11.1 key point that shows the error string in a code span where English says "1 MiB" (both are accurate readings of the same line), the paraphrased v2.12.0 refusal message, lower-casing of two user-typed phrases (JUSTIFIED: no change of meaning, and rewriting the quoted phrases needs a Japanese reader) |
| O-10 SUGGESTION internal ids and raw markdown, both languages | JUSTIFIED | Ids and field names were removed in rounds 2 and 5; the v2.11.3 and v2.11.4 `- **Integration branch**: <name>` line is already a code span in the record (the page shows it in code style); the v2.7.0 basis wording was changed in round 4 |
| O-11 home featured card differs | FIXED_RENDERER | Same selection for both languages |
| C-1 key points still differ in 20 articles | FIXED_RENDERER | As O-3 |
| C-2, C-3, C-4 | as O-4, O-6, O-5 | |
| C-5 Japanese-only glosses | CANDIDATE | The English text now has the same glosses at the same places: "fails open (the check does not run and lets the action through)", "audit ledger (the record of audit events)", "bare fixtures (minimal test data)", "synthetic CI (CI that exists only for testing)". The Conductor transliteration (コンダクター) has no English counterpart and stays as it is: it is a reading aid, not a definition |
| C-6 glossary unchanged in the candidate | FIXED_RENDERER | See O-8 |
| C-7 `--user-input` and `/aidlc` code span formatting | CANDIDATE (partly) | `--user-input` is a code span in Japanese now. The `/aidlc` code span in the Japanese v2.12.0 text is harmless and left |

## Defects found while fixing

1. The first layout of the glossary headings put the article name into the term cell of the two-column list (`.kv`). The grid sized the term column to its longest content and squeezed the definition and the "Official source" link to 12 px wide. The real-browser run caught it (104 pages, 656 tap target hits at once). The article name now sits under the definition. The rerun shows 0 hits.
2. The round 3 test expected `data-collection="published"` on the candidate package page. That page now says drafts, so the test expects `pending` or `mixed` and rejects `published`.

## What is still open

- Official-build findings (JA O-1 to O-6, EN 1, 2, 7, 8, 9, parity O-1, O-2): fixed in candidates only. They stay on the official page until a person approves the candidates.
- JA X-5, X-7: JUSTIFIED above (definitions need an official source; one register needs a Japanese reader).
- Machine-drafted text (R3, R26, R38, R40) is not read by a person.
- Both language scores are NOT_EXECUTED after round 6. The reviewers' last scores for the candidate build were JA 74 and EN 83 (round 6). The target of 95 is not met.

## Verification

- `python3 -m pytest -q`: 1931 passed, 1 skipped, 789 subtests passed (the committed tree; `test_past_evidence_is_byte_identical_to_the_baseline_commit` needs committed evidence).
- Vitest: 35 files, 538 tests passed (new: `round6-review.test.ts`, 13 tests that build both the official data and the candidate review data; 4 new tests in `extract.test.ts`). `astro check`: 94 files, 0 errors, 0 warnings, 0 hints.
- Official build (`ADP_REQUIRE_PUBLISHED=1`, official data, public site URL): 83 pages. Candidate review build: 83 pages, review build ok, never published.
- Real browser (Chrome 151.0.7922.10 headless, 7 widths, EN and JA, 581 page loads per build, three builds): 0 overflow, 0 console errors, 0 HTTP errors, 0 tap targets under 44 px, 7 JA residue hits (the quoted UI label). Banner build: 453 pages where the banner covers a control in the first viewport (unchanged by design, a human decision). See `browser-acceptance.md`.
- `git diff --check e2aea21` (range check): clean after a later fix. The first claim of clean covered only the working tree, not the range. `git diff e2aea21 -- data docs/approvals docs/evidence/phase-0 docs/evidence/phase-1`: empty.
