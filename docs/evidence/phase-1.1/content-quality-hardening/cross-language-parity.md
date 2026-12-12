# Cross-language parity review (Session C)

Status: COMPLETED (independent session C, read-only analysis)

## Reviewer record

- Reviewer: Session C, Japanese/English semantic parity audit, run after Sessions A and B round 6 were fixed.
- Date: 2026-12-12
- Session separation: this session was started separately from the implementer and from Sessions A and B. That is a process separation. It is not technical isolation (shared repository host, shared tooling, same operator environment). Whether this reviewer is the same model as the implementer, or the same as the A/B reviewers: UNKNOWN. The record does not say, and nothing in this session can verify it.
- Inputs not read before forming findings: `docs/design/phase-1.1/**`, `final-report.md`, `remaining-risks.md`, `*response*.md`. These were never read.
- A/B round 6 results (`independent-review-ja-r6.md`, `independent-review-en-r6.md`) were read only after the findings below were formed, and only to note overlaps (section "Overlaps with A/B round 6").
- Repository files edited: none, except this output file. All builds ran in copies outside the repository.
- Repo state: branch `feat/phase1.1-content-quality-hardening`, HEAD `f6ba5b5`, plus two untracked r6 review files.

## Method

Two builds were made from a copy of the repository (`/projects/sandbox/_c1_repo`):

1. Official build: `cd site && ASTRO_TELEMETRY_DISABLED=1 ADP_REQUIRE_PUBLISHED=1 npm run build` (83 pages, 34 English and 34 Japanese article pages).
2. Candidate review build: `python3 scripts/phase1_1_review_build.py --keep --out <dir outside repo>` (34 review items, same 83-page layout).

For all 34 articles, `/updates/<id>/` was compared with `/ja/updates/<id>/` in both builds. Common pages compared: overview, `/updates/` list, `/packages/aidlc/`, `/packages/kiro/` (code spans only), about, privacy, corrections, 404.

Deterministic checks (own scripts, outside the repo, parsing the rendered `<main>` HTML):

- Claim alignment: every claim `<li data-kind>` paired by order; compared section, FACT/INFERENCE/UNKNOWN kind, action level (`data-action`), AWS impact class attributes, evidence reference ids and line refs.
- Label counts per section (chips for FACT/INFERENCE/UNKNOWN), status block values (direct, contextual, unknown impact claim counts, unknown items).
- Code spans per claim (commands, flags, env vars, paths), digits and versions per claim, exit codes, quoted strings, raw markdown artifacts.
- Hedging and restriction words (only, never, unless, may, must) per claim pair, as a screen for dropped qualifiers.
- Glossary term cards, "not defined" term notes, the visible key points, the lead sentence, English fallback spans in Japanese pages.
- Glossary entries on the package page (identifier tokens per term).

Semantic comparison: full side by side reading of v2.1.6, v2.2.0, v2.7.0 and v2.8.1 (all 32 to 52 claims each, all sections). Partial reading: v2.11.0 (quick summary, how to use, applicability, security, impact, compatibility), v2.11.1 (quick summary, security, compatibility), v2.11.3 (quick summary, applicability, security, impact), v2.12.0 (quick summary, applicability, security, compatibility), v2.11.5 impact. Candidate build: changed claims of v2.1.6 and v2.8.1 read in both languages; v2.11.1, v2.11.2, v2.11.4, v2.12.0 and v2.2.0 key points read.

## Headline numbers

| Check | Official build | Candidate build |
|---|---|---|
| Articles paired | 34 of 34 | 34 of 34 |
| Claims paired | 1319 vs 1319 | 1324 vs 1324 |
| Claim count, section, kind, action level mismatches | 0 | 0 |
| Evidence ref and source line mismatches | 0 | 0 |
| Chip counts, impact claim counts, unknown counts mismatches | 0 | 0 |
| Claim-level code span mismatches (real) | 2 (F-04, F-06) | 2 (F-04, F-06) |
| English text in Japanese pages ("(英語の原文)") | 120 spans in 27 articles | 0 |
| Hiragana numerals with stray spaces in Japanese text | 18 (all v2.11.0) | 0 |
| Article term cards present in English only | 19 | 16 |
| "Not defined" term notes that differ | 17 articles | 17 articles |
| Visible key points differ between languages | 19 articles | 20 articles |

The claim-level digit comparison raised 51 (official) and 59 (candidate) differences. All were checked: the Japanese side uses a digit where English spells a number as a word ("three", "a second"), or the reverse, with no change of value. None changed a number, version or exit code. Page-level token counts differ by small amounts because the Japanese page carries different headings and unit words; the claim-level check is the reliable one.

## Findings: official build

### O-1 MEDIUM (confirmed): reasons for INFERENCE claims are English only in 27 Japanese articles

120 Japanese claims show the "根拠の説明" (basis) text in English, followed by "(英語の原文)". The label is honest, but a Japanese reader cannot read why a claim is only an inference or what the source does and does not say. Distribution by section: use cases 29, how to use 33, compatibility 13, applicability 5, impact 30, security 10. Security-section instances include v2.1.6 (bypass advice), v2.2.0 (review the Kiro IDE grant), v2.8.1 (guard hook may not have run on Copilot), v2.11.0 (weaker default guard), v2.11.1 (Cursor "crashed guard refuses nothing" fail-open, and git hooks running in untrusted repositories). Counts by version: v2.1.6 4, v2.2.0 8, v2.7.0 2, v2.8.1 3, v2.11.0 10, v2.11.1 7, v2.11.2 4, v2.11.3 2, v2.11.4 1, v2.11.5 7, v2.12.0 4. The English page does not have the gap, and the gap is not covered by it.
Fix: translate the basis text (the candidate build does this; see C-section).

### O-2 MEDIUM (confirmed): Japanese v2.11.0 uses hiragana numerals with stray spaces

18 places such as "スクリプトを壊す変更が みっつある", "ひとつの手順", "ふたつのインストール", "ひとつずつ". The same article elsewhere uses "1 つ", "2 通り". Meaning is intact. Reader-facing style defect only in v2.11.0. Not present in the candidate build.

### O-3 MEDIUM (confirmed): above-the-fold key points differ between languages in 19 articles

The page shows up to three "key points" from `keyPoints()` in `site/src/lib/extract.ts`: the first sentence of each FACT item, kept only if it is at most 160 characters, and then filtered by a bigram overlap test against the lead. The 160 character limit is applied per language, so English and Japanese pick different claims. Examples:

- v2.11.1: English shows `--allow-root`, the AWS identity check, and the `--channel preview` download limit. Japanese shows the update steps (REQUIRED), the three breaking plugin changes (REQUIRED) and the Claude Code/Codex catalogue folder step (REQUIRED). An English reader sees no REQUIRED action above the fold.
- v2.11.2: English shows reply wording, gates, and many repositories. Japanese shows "breaking for scripts" first, then the Bedrock `settings.local.json` change that CI jobs must adapt to. English above the fold does not say the release is breaking.
- v2.11.4: English shows the Kiro harness change, the `Integration branch` line, and "many fixes". Japanese shows the Kiro change, "このリリースはスクリプトにとって破壊的である", and the Copilot CLI path. Same asymmetry.
- v2.2.0: English shows the unscoped Kiro IDE tool grant (a security statement) above the fold. Japanese shows the Adaptive Workflows change instead; the grant is only in the collapsed list.
- v2.12.0 and the home page card: English picks `/aidlc intent delete <name>` (action NONE). Japanese picks the cross-repository requirement (REQUIRED) and the `repos.json` exit 2 change.

All the claims exist in both full lists (parity there is exact). Impact is on what each reader sees first. Fix: choose points by claim index (action level first), not by per-language length.

### O-4 MEDIUM (confirmed): Japanese v2.11.0 drops `--channel` in the "plain update" rule

English: "a plain `aidlc update` (without `--channel`) never installs an older release". Japanese: "オプションなしの `aidlc update` が古いリリースを決してインストールしない". "Without options" is broader than "without `--channel`" and would also cover `aidlc update --version <id>`, which is described elsewhere in the same release as a way to move to a specific release. The `--channel` code span is missing from that Japanese claim. Same text in the candidate build (see C-2).

### O-5 MEDIUM (confirmed): article term cards and "not defined" notes differ

Term cards are matched against each language's own text, so terms that the Japanese text writes in Japanese are not matched. 14 articles differ: English-only cards 19 (for example Native Install in v2.8.1, v2.11.0 to v2.12.0; Copy Channel, Gate, Intent, Conductor, Walking skeleton, Lead's project) and Japanese-only cards 2 (Unit in v2.9.0, Scope in v2.1.2). The "not defined in the glossary" note lists fewer terms in Japanese in 17 articles (22 terms, such as `pin`, `park`, `land`, `wave`, `Stop hook`, `publish`, `swarm`). Example v2.8.1: English lists "Harness, Native Install" and "pin, preToolUse"; Japanese lists "Harness" and "preToolUse". The package page glossary does carry them, but this article-level help is missing in Japanese.

### O-6 MEDIUM (confirmed): Japanese summary of v2.1.6 key point 4 drops the bypass limit

English: "Synthetic CI with no human turn needs `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1`, which disables the gate and the Kiro preToolUse blocking together. It is documented only for runs against bare fixtures." The Japanese key point has everything except the last sentence. The restriction appears in Japanese in the detailed items and the impact item, but the quick summary line reads as a recommendation for any CI without a human turn. The English sentence also reads as a requirement with no caution in the same line (A/B r6 raised this for English). Same in the candidate build.

### O-7 LOW (confirmed): Japanese lead sentence exists where English has none (4 articles)

v0.1.7, v0.1.8, v2.11.4, v2.2.0 show a `qs-lead` paragraph only in Japanese. The extra lead repeats the full summary and in v2.11.4 adds "スクリプトにとって破壊的と明記されている" that English readers do not see above the fold.

### O-8 LOW (confirmed): Japanese glossary entries

Compared 18 package glossary entries. Japanese entries are shorter and, in several, drop identifiers: Scope drops the list of 11 scope names (enterprise, feature, mvp, poc, bugfix, refactor, infra, security-patch, classic, workshop, express); Intent drops `{uuid, slug, dirName, scope, repos, status}` and the record directory path `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/`; Copy Channel drops "Bun-shaped" and the two Kiro runtime paths `runtime/kiro-ide/` (Kiro) and `runtime/kiro/` (Kiro CLI (V2)), which matter for a manual copy on Kiro. Gate in Japanese adds a sentence that English lacks ("人間の承認が必要なゲートは、利用者の実際の回答を待つ"). Walking skeleton says "人間が承認した" where English says "human-authorized". Every entry carries "公式の文章を日本語に訳したものです", which overstates a condensed rendering. Same in the candidate build.

### O-9 LOW (confirmed): minor wording differences

- v2.11.1 compatibility: Japanese "影響するのは...スクリプトに限られる" adds "limited to"; English says "the affected scripts are those".
- v2.7.0 compatibility: Japanese "allowManagedHooksOnly は管理者のポリシー変更でしか解決できない" ("can only be resolved by") is stronger than English "requires an administrator policy change".
- v2.8.1 unknown item: Japanese drops "only" from "rests on the CHANGELOG text only".
- v2.11.1 key point: Japanese shows the error string `exceeds the 1048576 byte download limit` in a code span where English says "1 MiB download limit".
- v2.12.0 compatibility: the refusal message that English quotes is paraphrased in Japanese (it keeps `/aidlc`).
- v2.12.0 key point: Japanese says "compatibility の項目" (untranslated label). v2.11.3: "露出の条件は constraints に記載します".
- User-typed phrases kept in English in 「」 but lower-cased: "switch the checks off for this work" (English: "Switch the checks off...").

### O-10 SUGGESTION (confirmed, both languages): reader-facing internal ids and raw markdown

Both languages show internal ids as references: "see applicability-4" (v2.2.0), "specific_changes" (v2.11.1 compatibility), "constraints". Both languages show the literal line `- **Integration branch**: <name>` outside a code span in v2.11.3 and v2.11.4 (key point, specific changes, how to use, compatibility). The v2.7.0 basis text uses internal pipeline wording ("the Integration agent", "both agents"). Not a parity issue; both languages share it.

### O-11 LOW (confirmed): home page featured card differs

Official English card: headline, "breaking for scripts", `repos.json` exit 2, `intent delete`. Japanese: headline, cross-repository team Units, `repos.json` exit 2. Same cause as O-3. The English card carries a no-action item and omits the REQUIRED cross-repository requirement.

## Findings: candidate build

The candidate build removes O-1 (0 English fallback spans; all 120 basis texts are Japanese and match the English meaning in the changed claims read for v2.1.6 and v2.8.1) and O-2. It does not change O-3 to O-8. New or changed in the candidate:

### C-1 MEDIUM (confirmed): key points still differ (O-3, O-7, O-11 persist)

20 articles. v2.11.1 English shows two points (both NONE or RECOMMENDED), Japanese three (all REQUIRED). v2.12.0 English shows "breaking for scripts" and `intent delete`; Japanese shows cross-repository Units and `repos.json` exit 2. v2.2.0 English still has the unscoped grant above the fold, Japanese does not.

### C-2 MEDIUM (confirmed): `--channel` gap persists (O-4)

v2.11.0 applicability item 49: Japanese "オプションなしの aidlc update".

### C-3 MEDIUM (confirmed): v2.1.6 key point 4 still lacks the bypass limit in Japanese (O-6)

### C-4 MEDIUM (confirmed): term cards and "not defined" notes (O-5)

12 articles differ in term cards (16 English-only, 3 Japanese-only; v2.8.2 shows `Unit` in Japanese and no card in English). 17 articles differ in "not defined" notes (23 terms English-only).

### C-5 LOW (confirmed): Japanese-only explanatory glosses

The candidate adds glosses in Japanese that English lacks: "フェイルオープン(確認が働かず、止めずに通す動作)", "監査台帳(監査イベントの記録)", "テスト用データ(fixture)", "Conductor(コンダクター)". English readers get "fails open" and "ledger" without explanation in the same places. A stray space appears before a particle in "(fixture) に". Parity in the other direction, not wrong.

### C-6 LOW (confirmed): glossary (O-8) is unchanged in the candidate build. The candidate renders "shell" as "ハーネスファイル一式" in Japanese consistently in the articles read.

### C-7 LOW (confirmed): `--user-input` and `/aidlc` code span formatting

v2.1.6 security item: `--user-input` is a code span in English and plain text in Japanese (official and candidate). v2.12.0 compatibility: Japanese adds `/aidlc` as a code span. Format only.

## Safety versions: statement-level result

For each of these, the safety statements, commands, options, exit codes, versions, exceptions and action levels were compared claim by claim in both builds (full read for v2.1.6, v2.2.0, v2.7.0, v2.8.1; partial for the others as listed in Method).

- v2.1.6: HUMAN_TURN gate, refusal with non-zero exit and unchanged state, exemption for autonomous Construction, fail-open on an empty ledger, Kiro preToolUse blocking with exit code 2, bypass `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` and the existing `AIDLC_SKIP_ARTIFACT_GUARD=1`, and all four UNKNOWN items match. Gap: O-6, O-1 (basis).
- v2.2.0: unscoped Kiro IDE grant of read, write, shell to 5 agents, composer sandbox write paths (2), Stop hook allowance (autonomy-guarded, fail-open), recompose rejection list, exit code UNKNOWN items, the re-copy step (REQUIRED) match. Gap: O-3 (above the fold), O-1.
- v2.7.0: 33 stages, retired artifact names (six files), `AWS_AIDLC_DEFAULT_SCOPE=feature`, `review_artifact:`, `birthDescription` to `creationDescription`, `AIDLC_UNATTENDED=1`, plugin exit code 1, Codex trust command, Claude Code `disableAllHooks` and `allowManagedHooksOnly`, 2.6.1 archive rule match. Gap: O-9 (one stronger Japanese phrase), O-1.
- v2.8.1: Copilot/Cursor hook failure, Cursor allow JSON, `aidlc update` exit 4 with umask 077, `aidlc config` Enter default (exit code 2 before), Ctrl-D, 4 UNKNOWN items match. Gap: O-5 (Native Install card and `pin` note), O-1 (3 basis texts), O-9. In the candidate, the security INFERENCE is rewritten in both languages to separate Copilot from Cursor and the two match.
- v2.11.0: reapprove retirement, scope save, `install.ps1` UAC change with `-Yes` and `AIDLC_ALLOW_ADMIN_INSTALL`, Bun 1.3.8, Kiro IDE 1.1.70 and Kiro CLI 2.24.1 and 2.6, Guard Policy default change and `Mode: strict`, `--download` verification, 4 UNKNOWN items match. Gap: O-2, O-4, O-1.
- v2.11.1: `--allow-root`, `AIDLC_ALLOW_ROOT=1`, sudo still refused, Cursor fail-open INFERENCE, git hooks INFERENCE, AWS identity check match. Gap: O-3, O-1 (the two security INFERENCEs).
- v2.11.3: Bun 1.4.4, CVE-2026-111497, CISA wording, `AIDLC_METRICS_ENDPOINT` condition, HTTPS move, system package hold under `AIDLC_UNATTENDED=1`, exclusions ("not run when you ask in a message of its own or an approved plan names it"), opencode 1.18.29, three breaking cases "only" match. Gap: O-9 (untranslated "constraints").
- v2.12.0: exit codes 0, 1, 2, 3, 4 for repair, `workspace-sync`, `unit claim`, `unit share`, `space create`, `plugin sync`, `doctor`, State Version 9, `.env` and `bunfig.toml` handling, the full list of dropped environment names (GIT_*, SSH_ASKPASS, BUN_*, NODE_*, SSL_CERT_*, OPENSSL_CONF, NPM_CONFIG_*, LD_*, DYLD_*, BASH_ENV, EDITOR, VISUAL, PLUGIN_ROOT, USER_PROMPT, HOME, MSYSTEM, SHLVL), `--ca-bundle`, device names, harness minimum versions (Codex CLI 0.166.0, opencode 2.3) match. Gap: O-3, O-5 (`Lead's project`, `--home` card is English only), O-1.

No mismatch of a command, flag, environment variable, version, exit code or action level was found in any claim of any of the 34 articles in either build, other than O-4 (`--channel`) and the key-point selection (O-3). Statement-level omissions found: O-6 only.

## Common pages

- About, privacy, corrections: same statements, no differences in numbers, links or commitments.
- 404: one bilingual page (English and Japanese lines), `lang="en"` on the page root. Not a parity defect.
- `/updates/` list: all 34 summaries paired by code spans; no differences.
- `/packages/aidlc/`: same 18 glossary terms in both languages; O-8. Latest-update card has the same selection gap as the home page (O-11).
- `/packages/kiro/`: no code span differences.
- Home page: O-11. Counts ("27 of 34") match.

## Overlaps with A/B round 6 (read after the above)

- A-JA r6 reports the same 120 English basis rows in 27 articles (O-1) and the Gate sentence (O-8).
- B-EN r6 reports the v2.1.6 bypass phrased as a requirement (O-6, English side) and shortened glossary quotes (O-8).
- Not found in A/B r6 (new here): O-2 (hiragana numerals), O-3 and O-7 and O-11 (key point selection), O-4 (`--channel`), O-5 (term cards), the Scope/Intent/Copy Channel identifier loss in O-8, the Japanese side of O-6, C-5.

## Disagreements with the implementer

None recorded. The implementer's documents were not read.

## Score and finding verdicts

- Score after: NOT_EXECUTED (this review does not assign the numeric score; no scoring rubric was provided in the task).
- Per-finding verdict: all findings above are CONFIRMED by reading the rendered page or by the deterministic check named in the finding. None is marked VERIFIED_FIXED. O-1 and O-2 are FIXED in the candidate build only (the official build still has them); the other findings are unchanged in the candidate.

## Not checked

- Full side by side reading of the remaining 22 articles (v0.1.x metadata-only pages were compared by script and a read of v0.1.5; v0.1.7 to v2.10.0, v2.8.0, v2.8.2, v2.9.0, v2.1.1 to v2.1.5, v2.1.7, v2.3.0, v2.6.18 were checked only by the deterministic checks and the hedge/qualifier screen).
- For v2.11.0, v2.11.1, v2.11.3, v2.12.0: specific-changes sections were not read in full (about 40 percent of v2.12.0 items and most of v2.11.4 and v2.11.5 specific changes were only checked by code span, number, exit code and qualifier screens).
- Whether the English or Japanese text is faithful to the CHANGELOG at the pinned commits (source fidelity). This review compares the two languages with each other only. A shared error in both languages cannot be found this way.
- Candidate JA claims that changed relative to the official build, other than v2.1.6, v2.8.1 and the key points listed above, were screened by script (0 label, action, count, evidence mismatches) but not all read.
- Rendering in a browser, screen readers, language-switch links, `hreflang`, link targets (hrefs were compared as sets; they match after removing the `/ja` prefix).
- Evidence quote text (English by design in both languages).
- Search/filter UI strings, `/packages/kiro/` prose beyond code spans, `data` JSON files, and CI behavior.

## Japanese summary (日本語サマリー)

公式ビルドと候補ビルドの両方で、34 件すべての記事について英語版と日本語版を比較した。主張(claim)は公式 1319 件、候補 1324 件で、件数、セクション、FACT/INFERENCE/UNKNOWN のラベル、対応レベル、根拠の行参照はすべて一致した。コマンド、フラグ、環境変数、バージョン、終了コードの食い違いは、v2.11.0 の `--channel`(日本語が「オプションなし」と広く書いている)を除いて見つからなかった。

公式ビルドの主な問題は次のとおり。(1) 27 記事の日本語ページで、推論の理由(根拠の説明)が 120 か所、英語のまま出ている。セキュリティ項目 10 か所を含む(MEDIUM)。(2) v2.11.0 の日本語に「みっつ」「ひとつ」など、空白付きのひらがな数詞が 18 か所ある(MEDIUM)。(3) ページ上部の重要ポイント(最大 3 件)が、言語ごとの 160 文字制限で別々に選ばれるため、19 記事で英語と日本語の表示が違う。たとえば v2.11.1 の英語では、対応が必要(REQUIRED)な項目が上部に出ない。v2.11.2 と v2.11.4 の英語では「スクリプトにとって破壊的」が上部に出ない。v2.2.0 の日本語では Kiro IDE の範囲指定のないツール付与が上部に出ない(MEDIUM)。(4) 記事ごとの用語カードと「用語集に定義がない用語」の一覧が、17 記事で英日不一致(MEDIUM)。(5) v2.1.6 の要点 4 で、回避用環境変数が「最小限のテスト用データに対する模擬 CI 向けとしてだけ記載」という限定が日本語の要点から抜けている(MEDIUM)。(6) 用語集(パッケージページ)の日本語は短縮されており、Scope の 11 種の名前、Intent のフィールド名とパス、Copy Channel の Kiro 用パスが抜け、Gate には英語にない 1 文がある(LOW)。

候補ビルドは、英語のままの根拠 120 か所とひらがな数詞を解消し、v2.1.6 と v2.8.1 のセキュリティ項目の日英対応も良好だった。一方、上記(3)から(6)と `--channel` の問題は候補でも残っている。CRITICAL と HIGH はない。MEDIUM が残るため、判定は NEEDS_CHANGES とする。

セッションの分離は手順上のものであり、技術的な隔離ではない。このレビュアーが実装者や A/B と同じモデルかどうかは UNKNOWN である。

**Verdict**: NEEDS_CHANGES
