# Bilingual and semantic report (WP5)

Status: the English-in-Japanese residue is measured and its common causes are fixed. Translation accuracy is NOT established by anything here.

## What can and cannot be claimed

- `scripts/phase1_1_lang_residue.py` finds English prose (at least 4 Latin words, no Japanese character, URLs and inline code removed, all-capitalised title runs ignored) where Japanese is expected. A clean result means no unmarked English prose remains. It does not mean the Japanese text is a faithful translation. Command, number and exit code parity checks (`ENJA_*`) and the semantic checklist (`docs/ops/agentic-analysis-instructions.md` section S.5) are separate, and the second needs a reader.
- The audit figure "276 English sentences in JA pages" is not reproduced. The report is not on disk and its counting method is unknown. The scan below finds 192 on the same kind of pages (Japanese pages of the official build, `ADP_REQUIRE_PUBLISHED=1`), which is the same order of magnitude and the same three themes. The two numbers are not the same measurement.

## Before (commit e2aea21 behaviour, scan of the official build, 83 pages, 35 JA update pages)

| Count | Root cause | Field | Where |
| --- | --- | --- | --- |
| 95 | SCHEMA_LACKS_JA_FIELD | `claim.basis` (plain string, no ja field) | inference basis line on update pages |
| 81 | RENDERER (free English string shown as is) | `labels.analysis.note` (3 sentences x 27 analyzed records) | methodology paragraph |
| 16 | SCHEMA_LACKS_JA_FIELD | `package.json` `repository_note`, division `note`, and `sources.json` condition texts | package pages |
| **192** | | | |

The localized `{en, ja}` pairs of all 34 approved records contain no English prose in `ja` and no empty `ja` (0 hits; pinned by `test_R_approved_site_data_has_no_untranslated_pairs`).

## Root causes and the common fix

1. Single-language fields. `claim.basis`, the analysis note, package notes and source conditions have no Japanese field, so the Japanese page printed English. The approved data cannot be edited, so the fix is in the renderer and the schema:
   - new optional `basis_i18n` (`{en, ja}`) on a claim in `update-record-v2` and `agentic-analysis` schemas, read by `site/src/lib/localize.ts`;
   - fixed translation for the three fixed sentences of the analysis note (exact match; unknown sentences stay English);
   - optional `repository_note_ja` and `note_ja` in `packages/*/package.json`, Japanese text for the five known source conditions in `localize.ts`;
   - when no Japanese text exists, the English text is shown inside an element with `lang="en"` followed by the visible label "(英語の原文)". It is never presented as a translation.
2. No gate rule. `adp.quality.language_field_findings` now blocks a missing ja or en, a ja equal to the English prose, a ja that is English prose, and a `basis` without `basis_i18n.ja` (see WP8 in `docs/ops/agentic-analysis-instructions.md` section S).

## After (same scan on the rebuilt official site)

| Count | Meaning |
| --- | --- |
| 0 | unmarked English prose on JA pages |
| 215 | English shown on purpose with `lang="en"` and a visible label (95 basis strings and their nested fragments, package and condition texts without a Japanese version; counts nested elements, so it is larger than the before figure) |

The marked fallback is a stopgap for existing records. The 95 existing `basis` strings still need Japanese text written by an agent run, which would be a new analysis and is outside this feature.

The existing approved records fail the new `MISSING_LANGUAGE_FIELD` rule for `basis` (120 findings across the records, which includes basis on UNKNOWN claims). They are not rewritten. The rule is not wired into the Publication Gate (see below).

## Gate wiring decision

`CONTENT_RULES` is part of the pinned generator contract fingerprint (`generator_contracts.py`) and the Gate derives check ids from it. The new rules therefore live in `quality.PHASE11_RULES` with `phase11_findings`, callable and tested, but not part of `content_findings`. Wiring them into the Gate needs a new contract generation and gate version. That is deliberately not done here, because a silent change would alter the verdict of already approved records. No existing rule or threshold was relaxed.

## Not covered (needs a reader)

Mistranslation, lost negation or certainty, condition carry-over, and jargon definitions in the Japanese text. The glossary Japanese is labelled "TRANSLATION_OF_OFFICIAL_UNREVIEWED".

## Round 1 update (independent Japanese review)

The independent Japanese reviewer found 120 English basis strings on 27 official pages (P-01). The candidates carry the 120 Japanese drafts; a rendered test on the candidate review build now confirms the Japanese pages show them with no English-fallback marker. The official pages keep the marked English fallback because approved records cannot change.

Fixed in the candidates (machine drafted, not verified): the voice of the drafts (筆者, 私たち, 分析者, AI の become この分析の), internal process words (両エージェント, 統合エージェント, 統合時の解釈), bare line numbers (now "CHANGELOG の"), 下限 for enforcement floor, このカット, and the v2.12.0 summary wording for damaged release files. Fixed in the renderer: "Github Tag", raw enum values, approval wording on REVIEW_REQUIRED pages, privacy text on forms.

Not fixed and why: see `independent-review-response-r1.md` (register unification, Unit naming, undefined English labels, long claims). The Japanese text remains unreviewed by a person.

## Round 2 update (independent Japanese review, second round)

The reviewer found English basis lines only on the official pages (120, already covered by the candidates) and no unmarked English in the candidate build. New in this round:

- Renderer: the methodology note is now plain Japanese (it leaked 入力バンドル and an internal revision name); metadata-only pages say precisely why there is no analysis (タグに固定した CHANGELOG にこのバージョンの節がない); the Kiro package says 未掲載 instead of 利用不可; the Privacy first paragraph no longer contradicts the analytics section; evidence names show the line the link opens; the "Last verified" format matches the home page.
- Shared content: the glossary gains Claim, Board, Fence, Lead's project, Space and Walking skeleton (machine translated from the verbatim official text, labelled unreviewed), and the Guard Policy translation no longer says ガードがどこまで引くか or 柵.
- Candidates (machine drafted, not verified): 壊れた to 欠けている、または変更された in the v2.12.0 key point; v2.1.1, v2.1.3, v2.1.7 jargon explained; v2.8.1 separates Copilot and Cursor; v2.11.3 states the collector condition; `intent delete` is labelled RECOMMENDED; 引用された行 becomes 参照された行.
- Not fixed: register (です・ます vs である) and spacing between Japanese and Latin text (needs a Japanese reader), and terms without an official glossary row. See `independent-review-response-r2.md`.

The Japanese text remains unreviewed by a person.

## Round 3 update (independent Japanese review, third round)

The reviewer scored the official build 13 and the candidate build 57 (CRITICAL 0 in both). Two HIGH findings were common to both builds and are renderer defects: the v2.1.5 model IDs lost their `[1m]` suffix and variable names to Markdown link stripping, and "AWS への影響: なし" was shown where the text says it cannot be determined. Both are fixed in code (`independent-review-response-r3.md`) and tested.

- Renderer: the status line says 一次情報から判断できない or 一次情報に記載なし, never なし; related updates come from the same package by version adjacency; the metadata-only analysis section is one line; the privacy intro no longer contradicts the analytics section; the change counts list 直接 / 文脈 / 不明; `NOT_MEASURED` is 未測定; kind chips read 事実(FACT) and so on; badges are separated; the authorship note no longer reads as an affiliation with Kiro.
- Candidates (machine drafted, not verified): the CHANGELOG's "shell" is ハーネスファイル一式 in 12 records; フェイルオープン, fixture, 台帳, HUMAN_TURN, ウェーブ, センサー and AIDA are glossed at first use, with a statement when the CHANGELOG does not define them; `how_to_use` is 「使い方」; spaces between Japanese characters and hiragana counters are normalized; titles no longer end without a noun.
- Not fixed: register (です・ます vs である), quoted input examples, glossary rows without an official source, the `content_revision` flag inside approved records. See `independent-review-response-r3.md`.

The Japanese text remains unreviewed by a person. No score is claimed.

## Round 4 update (independent Japanese review, fourth round)

The reviewer scored the official build 37 and the candidate build 78 (CRITICAL 0 in both; candidate MEDIUM 4, LOW 6). Details and per-finding status: `independent-review-response-r4.md`.

- Renderer (official and candidate pages): the metadata-only pages attribute the "a later CHANGELOG has a section" statement to the pipeline's recorded reason and explain who recorded it and what one commit per version means (JA C1, C10; the v0.1.5 reason is true only for the v0.1.6 tag commit); every analyzed article states the CHANGELOG lines that were read; a collapsed box lists the glossary terms the article uses with the official quote and the words the glossary does not define (JA C4); the home card repeats no sentence (JA LOW 2); the Kiro package note is full sentences (JA C8).
- Candidates (machine drafted, not verified): v2.11.5 says "a project set up by an AI-DLC newer than this computer's" and gives plugin sync its condition (C2); v2.1.3 states the condition of the conversational exception (C3); v2.1.6 separates the two conditions joined by 「ため」 and states the HUMAN_TURN condition in the AWS section (C5); v2.12.0 says the repair removes files added in runtime (C6); コンダクター is written Conductor(コンダクター) at first use; フィクスチャ, あなた and 三つ are unified; `identity` and the repository named in v0.1.7 and v2.3.0 are explained (C7, C9).
- Not fixed: register (です・ます vs である), glossary rows with an official source for pin, park, land, publish and similar words, splitting FACT claims. See `independent-review-response-r4.md`.

The Japanese text remains unreviewed by a person. No score is claimed.

## Round 5 update (independent Japanese review, fifth round)

The reviewer scored the official build 25 and the candidate build 66 (CRITICAL 0 and HIGH 0 in the candidate; MEDIUM 6, LOW 10). Details and per-finding status: `independent-review-response-r5.md`.

- Shared content and renderer (official and candidate pages): the glossary no longer quotes the Phase definition as the definition of Construction (Construction is UNVERIFIED_DEFINITION, Phase has its own entry, Harness is the complete first sentence; JA C-M3); the key point "Details" links and the visible text no longer show internal claim ids, which also explains the unexplained "10" in v0.1.7 (JA C-L5); long claims of several sentences show one sentence per line (JA C-M4); the home note no longer says 掲載中 in a preview (JA C-L8).
- Candidates (machine drafted, not verified): v2.11.0 summary, key point and Security state the removed `[y/N]` confirmation and the Windows administrator change (C-M1); v2.12.0 says what to do with repos.json (C-M2); 決定的 is 決定論的 in every text (C-M5); the v2.2.0 "NEW starvation" is quoted, read and marked as undefined by the CHANGELOG (C-M6); v2.8.1 names Copilot and Cursor (C-L1); v1.0.0 「選択式の質問の選択肢」 (C-L3); v2.2.0 「このタグのバージョン」 (C-L6); v2.7.0 has an UNKNOWN for `AIDLC_UNATTENDED=1` (C-L7); v2.6.18 express is a check, not "no action needed" (C-L10).
- Verified, no change: v0.1.0 and v0.1.1 say that no CHANGELOG file exists (C-L4); the v2.9.0 and v2.10.0 AWS sections state the Bedrock and aws-mcp facts (C-L9).
- Not fixed: register (です・ます vs である), splitting FACT claims into one change each. See `independent-review-response-r5.md`.

The Japanese text remains unreviewed by a person. No score is claimed.

## Round 6 update (independent parity review, Session C, and the two language reviews)

Session C compared all 34 pages in both languages in both builds: 1319 claims (official) and 1324 claims (candidate) are paired one to one, with 0 differences in section, FACT/INFERENCE/UNKNOWN kind, action level, evidence reference and line, chip count and impact count. The differences it found were in what the page selects and shows around the claims. Details and per-finding status: `independent-review-response-r6.md`.

What changed:

- Selection is shared. Which key points appear, whether a lead appears, and which term cards and "not defined" terms appear are decided on the English text and rendered in both languages (`site/src/lib/extract.ts`, `DetailPage.astro`). `round6-review.test.ts` checks all 34 articles in the official data build and the candidate build: same number of key points, same lead presence, same term cards, same note. Candidate key points are ranked by action (REQUIRED first).
- Glossary: the Japanese text of Gate no longer adds a sentence that the verified quote lacks, and the identifiers and paths of Intent, Scope, Copy Channel, Conductor and Unit are in the Japanese text. Each entry marks a cut quote with `[...]`. Headings are the official term names.
- Candidates: the `--channel` limit of the plain update rule (v2.11.0) and the "only for runs against bare fixtures" limit of the v2.1.6 bypass are in both languages, in the key point too. The glosses that only Japanese had (fails open, audit ledger, bare fixtures, synthetic CI) are in English at the same places. The v2.11.0 "three changes" list is the CHANGELOG's three in both languages. References to sections use the page's section labels in Japanese.

What the numbers mean: 0 differences in the 1319 and 1324 claim pairs says that the claim lists agree. It does not say that a Japanese sentence says the same thing as its English sentence in every detail. The reviewer read v2.1.6, v2.2.0, v2.7.0 and v2.8.1 side by side in full and the others in part, and a mismatch of a command, flag, variable, version, exit code or action level was found only in v2.11.0 (`--channel`, fixed in the candidate). Source fidelity (whether either language matches the CHANGELOG) was outside Session C's scope.

The Japanese text remains unreviewed by a person. No score is claimed.
