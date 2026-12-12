# Response to independent review, round 3

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-en-r3.md` (official 47, candidate 67) and `independent-review-ja-r3.md` (official 13, candidate 57). Both verdicts are NEEDS_CHANGES. The two review files and the round 1 and round 2 files are unchanged. No new score is claimed: a new score needs a new independent session. No gate, threshold or scoring rule was relaxed. The target of 95 per language is not met by this response (see "What is still open").

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited. A finding that is only fixable by changing an approved record is answered with a REVIEW_REQUIRED candidate revision (status CANDIDATE) or with a written reason (JUSTIFIED).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch and need human approval before release (risk R6).
- New candidate text is machine drafted and not verified by a person. The fixes are listed in `scripts/_wp9/round3.py` (merged into `round1.py`). Each replacement restates a claim of the same record, says that the CHANGELOG does not define a term, or removes a sentence the source does not support. No evidence reference was added or changed. Two non-text changes: the v2.1.6 Kiro hook key point moves from NONE to RECOMMENDED, and v2.11.1 gains one UNKNOWN claim (`aws-developer-impact-4`) that carries a hedge that sat inside a FACT.
- Status words: FIXED_RENDERER (code or shared content, applies to official and candidate pages), CANDIDATE (REVIEW_REQUIRED revision, the official page is unchanged until a person approves it), JUSTIFIED (not fixed, reason given), CONFIRMED (the finding is real; cause and fix stated).

## Priority findings

### S-H1 / briefing item 1: v2.1.5 model IDs (HIGH, both builds)

CONFIRMED and FIXED_RENDERER. Cause: `inlineParts` in `site/src/lib/extract.ts` turned every `[text](target)` into its label, so `claude-opus-4-8[1m](ANTHROPIC_DEFAULT_OPUS_MODEL)` lost `(ANTHROPIC_DEFAULT_OPUS_MODEL)` and showed `claude-opus-4-81m` in the official build (the first `[1m]` was read as a link label, and the data text is the literal CHANGELOG text). Fix: only a target that looks like a link counts (`http(s)://`, `mailto:`, a path starting with `/`, `./` or `../`, an `#anchor`, or a document file name ending in `.md`, `.html`, `.json`, `.yml`, `.yaml` or `.txt`), and code spans are left as written. The data file is not changed. Regression test: `site/tests/extract.test.ts` uses the exact string `global.anthropic.claude-opus-4-8[1m](ANTHROPIC_DEFAULT_OPUS_MODEL)`, plus real-link and code-span cases. `round3-review.test.ts` checks the rendered v2.1.5 page in both languages. The only `](...)` sequences in the 34 site data files are these three model IDs, so no real link was affected either way.

### S-H2 / briefing item 2: "AWS impact: none" (HIGH, both builds)

CONFIRMED and FIXED_RENDERER. Cause: `awsImpactKey` returned "none" for a classified record with no direct and no contextual claim, even when claims were UNKNOWN (the source cannot say). Fix: the key set is now `direct`, `contextual`, `undetermined` (at least one UNKNOWN claim), `notStated` (classified, nothing in the three buckets), `stated`, `unknown` and `na`. "None" is gone. Wording: EN "Cannot determine from the source" and "Not stated by the source"; JA 一次情報から判断できない and 一次情報に記載なし. The same keys feed the article header, the cards and the package page. Affected pages: v1.0.0, v1.0.1, v2.1.1, v2.8.2 (official) and v0.1.7, v0.1.8 (candidate). Tests: `round3-review.test.ts` (unit and rendered, EN and JA), `round1-review.test.ts` (updated: a classified record with no claims in the buckets is `notStated`, not `none`).

## English review (official 19, candidate 19)

| # | Finding | Status | Response |
|---|---|---|---|
| Off 1 | AWS badge overstates on v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4 | CANDIDATE | Approved records keep `DIRECT_IMPACT`. Candidates carry the classes (round 1). Official pages change only after approval. |
| Off 2 | v2.8.1 Cursor guard warning | CANDIDATE | Candidate splits Copilot and Cursor (round 2). |
| Off 3 | Safety conditions missing in summaries (v2.11.0, v2.11.3) | CANDIDATE | Rounds 1 and 2. |
| Off 4 | 27 identical titles | CANDIDATE | Round 1 titles. |
| Off 5, 6, 7 | "those 2 harnesses", undefined wording, v2.12.0 label and "damaged" | CANDIDATE | Rounds 1 and 2. |
| Off 8 to 12 | Same as candidate 1 to 5 | see below | |
| Off 13 to 19 | Same as candidate 8 to 15 | see below | |
| Cand 1 | v2.8.0 coverage statement wrong (file also holds 2.7.2, 2.7.1, 2.7.0) | CANDIDATE | Now: "Only the 2.8.0 section of the pinned CHANGELOG was analyzed (the file also holds the 2.7.2, 2.7.1 and 2.7.0 sections, which were not analyzed)". JA parallel. The approved record keeps the old sentence. |
| Cand 2 | v0.1.0 and v0.1.1 conditional wording | FIXED_RENDERER | Text now follows the recorded reason code. `NO_CHANGELOG_FILE` (v0.1.0, v0.1.1): "There is no CHANGELOG file at this version's tag". `NO_CHANGELOG_SECTION` (v0.1.2 to v0.1.6): no section at the tag. For both codes the recorded reason says a later CHANGELOG has a section for the version, which is not analyzed under the one-commit-per-version policy, so "a later CHANGELOG may describe it" (which understated what the data knows) is replaced by that statement. EN and JA. Data files unchanged. |
| Cand 3 | "Related updates" shows the three newest | FIXED_RENDERER | `relatedItems` (`site/src/lib/analysis.ts`) now returns items of the same package only, nearest version first (distance between positions in the package's numeric version order; at equal distance the older release, then the smaller update id; items without a version last). Never crosses packages, never includes the item, independent of input order. Tests: unit (order, numeric compare 2.11.5 vs 2.2.0, input order, no version, unknown id) and rendered pages. |
| Cand 4 | "Collection not confirmed" for sources whose data is published; Crew "4 sources" lists three | FIXED_RENDERER | The collection row is derived from published data (`publishedBySource` in `packages.ts`): a source is "Data published: N updates" when published records cite it in `source_references`, or (metadata-only records, which carry none) when the record's `source_type` names it. Otherwise "No published data from this source". Permission is never shown as collection. Division tiles say "4 sources, 3 permitted", which reconciles the count (`kiro-crew-release-notes` has permission UNCONFIRMED). Tests: unit and rendered (`aidlc-release-meta` published, `aidlc-pages` none, Kiro "4 sources, 3 permitted" and no "Data published"). |
| Cand 5 | v2.11.2 inference bundles four conditions; "answer keep current" unquoted | CANDIDATE | The inference text keeps one idea. The Stop hook rule and the exit-4 condition move into the claim's applicability conditions, one each. `"keep current"` is quoted in EN and 「keep current」 in JA (claim text, key point). No condition was added or dropped. |
| Cand 6 | v2.10.0 title carries a parenthetical | CANDIDATE | Title no longer has it. The quick summary item that first uses AIDA says the CHANGELOG does not expand it (also Cand 19). |
| Cand 7 | v2.12.0 (51 items) and v2.11.x FACTs join three to six changes | JUSTIFIED | Splitting a FACT changes claim ids, counts and the evidence binding of each part. Each part would need its own evidence reference, which means re-reading the cited lines per sentence and a new revision with a human check. That is a re-analysis decision, not a wording fix. Not done. Remains risk R23. The text itself is faithful sentence by sentence, as the reviewer says. |
| Cand 8 | Attribution and spelling inconsistent | CANDIDATE (partly JUSTIFIED) | Fixed: "Per the CHANGELOG" becomes "According to the CHANGELOG," in all candidate fact lines; `changelog` after an article or "checked/pinned" becomes `CHANGELOG`; Behaviour, summarise, recognised, honour become American; "our interpretation/suggestion/reasoning/judgment" becomes "the ... of this analysis"; "From this I infer" becomes "From this the analysis infers". Not done: removing the attribution prefix from the lines that have none, and adding it to the rest. The prefix is the in-text marker that a FACT restates the source (R27). |
| Cand 9 | Dangling "Calling them deliberate" (v2.1.6) | CANDIDATE | Basis now refers only to the advice about interactive environments. |
| Cand 10 | v2.1.3 `--test-run` advice stated as a FACT | CANDIDATE | The FACT now says only that both skip the artifact guard and that the CHANGELOG names them for automated dry runs. The advice "use them only for such dry runs" is removed from the FACT and from the quick summary. The v2.1.4 removal is not added to the v2.1.3 page: that is another record's content. |
| Cand 11 | v2.2.0 jargon and cross-reference | CANDIDATE | "autonomy-guarded and fail-open" is quoted as the CHANGELOG's wording and the text says the CHANGELOG does not explain the two terms. "described under security considerations" becomes "described in the Security section". |
| Cand 12 | Privacy notice lists items as if exhaustive | FIXED_RENDERER | Checked the code: `ALLOWED_PARAMS` is a list that tests check the parameter builders against. There is no runtime filter that drops other keys. So the notice does not claim a runtime guarantee. It now says: the page views and link clicks that the site itself reports carry these items and no others (the builders in `analytics.ts` write exactly these keys, tests assert the subset), and the Google tag can also record standard events that depend on the property settings (for example enhanced measurement), which this page cannot show and the project has not verified, and which are not in the list. EN and JA. The intro no longer says the same thing twice. |
| Cand 13 | Methodology passive voice and repeated AI-agent sentence | FIXED_RENDERER | "The text was then edited in a limited way. The record does not say who made the edits." The first note sentence no longer repeats that an AI agent wrote the text; it names the tool and says the project is not affiliated with Kiro or AWS (also JA S-L9). |
| Cand 14 | Disabled Discussions button | FIXED_RENDERER | No disabled button. The page says that no GitHub Discussions link is set up for this update yet. The link appears as before when a URL exists. |
| Cand 15 | v2.1.6 Kiro hook key point labelled "No action needed" | CANDIDATE | RECOMMENDED. |
| Cand 16 | v2.7.0 "the certain steps" | CANDIDATE | "the steps that apply". |
| Cand 17 | v2.11.4 "No AWS impact stated" next to a Terraform/CDK FACT | FIXED_RENDERER | The label of class `NOT_STATED` is now "No AWS service named" (JA AWS のサービスの記載なし), with help text that the source names no AWS service and states no AWS effect for this item. It no longer reads as a statement of absence. The class itself is unchanged. |
| Cand 18 | v2.11.1 hedge inside a FACT | CANDIDATE | The sentence leaves the FACT. A new UNKNOWN claim `aws-developer-impact-4` says the behavior in an AWS environment was not verified and that the description rests on the CHANGELOG text only. |
| Cand 19 | AIDA bare in the quick summary | CANDIDATE | See Cand 6. |

The "official" items of the English review that equal a candidate item are answered by the same row. Official pages keep the old approved text until a person approves the candidate revision (R5).

## Japanese review

| ID | Finding | Status | Response |
|---|---|---|---|
| S-H1, S-H2 | v2.1.5 model ID, "AWS への影響: なし" | FIXED_RENDERER | See "Priority findings". |
| S-M1 | 「シェル」 undefined, two meanings | CANDIDATE | The CHANGELOG's "shell" (the harness file set under `dist/<harness>/`) is written ハーネスファイル一式 in 12 candidate records (patterns: `dist/<harness>/` シェル, 古いシェル, 新しいシェルは, ワークスペースシェル, .claude シェル, シェルの再コピー, ハーネスのシェルだけ). The ordinary shell (command line, シェルコマンド) is left. Official pages keep 「シェル」 until approval. The package glossary is not extended: the official glossary has no row for it (R22). |
| S-M2 | Undefined terms | CANDIDATE (partly JUSTIFIED) | Glossed at first use in the pages the reviewer named, each with a statement of what the CHANGELOG does or does not define: フェイルオープン (v2.1.6), fixture as テスト用データ(fixture) (v2.1.6), 台帳 and HUMAN_TURN (v2.1.6), ウェーブ (v2.8.2, "CHANGELOG は定義していない"), センサー (v2.11.0), AIDA (v2.10.0, "CHANGELOG は正式名を示していません"), State Version (round 2). Not done: a glossary row for these. The official glossary has none, and an invented definition is not allowed (R22). Other pages the reviewer did not read may have the same kind of term. |
| S-L1 | `how_to_use` in text (v2.1.5) | CANDIDATE | 「使い方」 (EN: "How to use" items). |
| S-L2 | Metadata-only "technical analysis" shows three groups "未分析です" | FIXED_RENDERER | One sentence ("Not analyzed") replaces the three numbered groups on metadata-only pages. |
| S-L3 | Metadata-only related updates | FIXED_RENDERER | Same fix as EN Cand 3: v0.1.x pages now list neighbouring v0.1.x and early tags, never v2.12.0. |
| S-L4 | Register mix, hiragana counters, stray spaces | CANDIDATE (register JUSTIFIED) | Spaces between two Japanese characters are removed in every candidate string (official 43, candidate 29 occurrences before). ひとつ, ふたつ, みっつ become 1つ, 2つ, 3つ. The です・ます and である mix needs a Japanese reader (R25). |
| S-L5 | Privacy intro contradicts the analytics section | FIXED_RENDERER | The intro no longer mentions Google collection. It points to the Analytics section, which says whether analytics is active. The repeated 「ただし」 is gone. |
| S-L6 | "3 件の変更(直接 0 / 文脈 2), 不明 1" | FIXED_RENDERER | The total includes Unknown, and the parentheses now list all three: 直接 / 文脈 / 不明. EN the same. |
| S-L7 | English leftovers | FIXED_RENDERER and JUSTIFIED | `NOT_MEASURED` is now 未測定 (EN "Not measured"). The kind chips show 事実(FACT), 推論(INFERENCE), 不明(UNKNOWN) so a count no longer reads "FACT0". "update id" is explained on the Corrections page (EN and JA). JUSTIFIED: quoted input examples such as "approve it anyway" are the literal strings a reader must write or say; translating them would misstate the input. "keep current" is now quoted. |
| S-L8 | v2.11.3 list items without a predicate | CANDIDATE | The unattended-run and opencode items end with 破壊的です in the key point. |
| S-L9 | Authorship line vs "not affiliated with Kiro" | FIXED_RENDERER | The note says the writing agent is a tool the project uses and that the project is not affiliated with Kiro or AWS. |
| S-L10 | `content_revision` of approved records still `human_approved: false`, `REVIEW_REQUIRED` (27 records) | JUSTIFIED | Not changeable: it is inside an approved record. The flag describes the limited-edit revision made before approval, not the approval. The approval binds `reviewed_content_sha256` and `reviewed_record_sha256` of the current record (verified by the reviewer). Whether the old flag should be updated is a human decision when the next revision is approved. Recorded as risk R31. |
| S-L11 | Glossary is a machine translation; "Harness" definition may not match use | JUSTIFIED | The glossary text is a verbatim official quote with a labelled machine translation. Changing the official quote is not allowed, and the Japanese needs a reviewer. Already labelled; R22. |
| O-H1 | Official AWS badge "直接の影響あり" contradicts text | CANDIDATE | Candidates carry the six classes (round 1). Official pages change after approval. |
| O-M1 to O-M9, O-L1, O-L2 | Official-only findings (English basis lines, `intent delete` label, 壊れた, 下限, Cursor, v2.11.0, v2.11.3, v2.11.5, titles, このカット, quiescent) | CANDIDATE | Each is already fixed in the candidates (rounds 1 and 2). The reviewer confirms it for the candidate build. They cannot be fixed in the official build without editing approved records. |
| C-L1 | Titles ending 「スクリプトに破壊的」 | CANDIDATE | v2.11.4, v2.11.5 and v2.12.0 end with 破壊的な変更. |
| C-L2 | v2.10.0 title note | CANDIDATE | See EN Cand 6. |
| C-L3 | Home total drops from 59 to 54 without a reason | FIXED_RENDERER | The total text says that claims about upstream CI/CD only, a product dependency or no named AWS service fall in none of the three groups and are not counted. EN and JA. |
| C-L4 | Status badges run together | FIXED_RENDERER | A space separates adjacent badges. |

## What the renderer fixes touch outside the findings

- `site/src/lib/i18n.ts`, `i18n-ui.ts`: new strings only (EN and JA); `unknownExtra` is removed.
- `site/tests/overview.test.ts`, `build.test.ts`, `round2-review.test.ts`, `round1-review.test.ts`, `package.test.ts`: expectations follow the new wording. No check was loosened. `package.test.ts` now requires `data-collection` to be `published` or `none` and forbids the old text; `round2-review.test.ts` keeps the privacy intro check against its new text.

## Browser acceptance (candidate review build, real Chrome, 7 widths)

Rerun with `site/tests/browser/phase11-acceptance.playwright.mjs`, Chrome 151.0.7922.10 headless, Playwright from `/projects/sandbox/_pw`. 581 page loads per build. Results: `ui/phase11-acceptance/*-r3.json`. Candidate review, official, and official with a dummy measurement ID: 0 overflow, 0 console errors, 0 wrong HTTP status, 0 tap targets under 44 px, 7 JA residue lines (one quoted UI label). The consent banner covers a control in the first viewport on 429 of 581 loads (was 457; unchanged by design, human decision). See `browser-acceptance.md` (Round 3).

## What is still open

- The official build stays at the review scores until a person approves the candidates (R5). The renderer fixes need approval too (R6).
- Neither language reaches 95 in this response and none is claimed. A new independent session must re-score the round 3 state.
- JUSTIFIED: EN Cand 7 (claim splitting), the attribution prefix (R27), JA register (R25), glossary rows for terms the official glossary lacks (R22), S-L7 quoted input examples, S-L10 and S-L11 (R31).
- All round 3 candidate text is machine drafted.
