# aidlc-tag-v2.1.3 (REVIEW_REQUIRED)

Old record hash: `7278399a1b310fcda8f4fbb34cd567a6bbc7a0c6a21e6d37943a9801ff7814ce`
New record hash: `c8f8fd22c0fef0eedad0fa7082ec7e0b0f33a318d81e2b0cde678f0ab51fb23b`
Old approved review digest: `ad93cf183d7a1f925d764faffe901e98bcf4550832321e0c9ca6aff2e5b3e76c`
New review digest: `c8f8fd22c0fef0eedad0fa7082ec7e0b0f33a318d81e2b0cde678f0ab51fb23b`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 5 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA F-M5): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C9, R5 EN K1): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C3): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C10, R3 EN C8, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, R2-JA-F-M5, R3-EN-C10, R3-EN-C8, R3-JA-S-M1, R4-JA-C3, R5-EN-C9, R5-EN-K1

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 5 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (59 field changes; full list in candidates/aidlc-tag-v2.1.3/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "Per the CHANGELOG, the artifact guard (#366) makes `approve`, `advance`, `finalize` and `complete-workflow` look for on-disk evidence before they mark a stage `[x]`. A declared `produces[]` artifact must be present under the intent's record directory. A stage with `workspace_requires` (today only `
  - new: "According to the CHANGELOG, the artifact guard (#366) makes `approve`, `advance`, `finalize` and `complete-workflow` look for on-disk evidence before they mark a stage `[x]`. A declared `produces[]` artifact must be present under the intent's record directory. A stage with `workspace_requires` (tod
- `/claims/1/text/en`: change
  - old: "Per the CHANGELOG, a new command `bun .claude/tools/aidlc-orchestrate.ts park` parks the workflow at the current inter-stage boundary and emits a new `parked` directive. The Stop hook treats `parked` as a terminal allow, so a long workflow can pause and resume in a later session with `/aidlc --resu
  - new: "According to the CHANGELOG, a new command `bun .claude/tools/aidlc-orchestrate.ts park` parks the workflow at the current inter-stage boundary and emits a new `parked` directive. The Stop hook treats `parked` as a terminal allow, so a long workflow can pause and resume in a later session with `/aid
- `/claims/12/text/en`: change
  - old: "The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` for automated dry runs. Both skip the artifact guard, so use them only for such dry runs, not for a real run."
  - new: "The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` for automated dry runs. Both skip the artifact guard, so they are not for a real run."
- `/claims/12/text/ja`: change
  - old: "CHANGELOGは、自動ドライラン向けとして `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。どちらも成果物ガードを省略するため、使うのはそのドライランに限り、実際の実行では使わない。"
  - new: "CHANGELOGは、自動ドライラン向けとして `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。どちらも成果物ガードを省略するため、実際の実行には使わない。"
- `/claims/15/text/en`: change
  - old: "Per the CHANGELOG, the breaking change reaches CI and scripts that call the stage-completing subcommands (`approve`, `advance`, `finalize`, `complete-workflow`) for stages that declare `produces[]` artifacts. The extra source-work check applies only to stages with `workspace_requires`, which today 
  - new: "According to the CHANGELOG, the breaking change reaches CI and scripts that call the stage-completing subcommands (`approve`, `advance`, `finalize`, `complete-workflow`) for stages that declare `produces[]` artifacts. The extra source-work check applies only to stages with `workspace_requires`, whi
- `/claims/16/text/en`: change
  - old: "Per the CHANGELOG, the transcript-based carve-out works only when the harness delivers a transcript (Claude and Codex). Kiro delivers none, so there only the lower cap of 2 applies. In an autonomous Construction run the carve-out is disabled and the cap stays at 8."
  - new: "According to the CHANGELOG, the transcript-based carve-out works only when the harness delivers a transcript (Claude and Codex). Kiro delivers none, so there only the lower cap of 2 applies. In an autonomous Construction run the carve-out is disabled and the cap stays at 8."
- `/claims/17/text/en`: change
  - old: "Per the CHANGELOG, the artifact guard is skipped with `--test-run` or `AIDLC_SKIP_ARTIFACT_GUARD=1`, which it names for automated dry runs. No other bypass is named in this section."
  - new: "According to the CHANGELOG, the artifact guard is skipped with `--test-run` or `AIDLC_SKIP_ARTIFACT_GUARD=1`, which it names for automated dry runs. No other bypass is named in this section."
- `/claims/19/text/en`: change
  - old: "Per the CHANGELOG, this is a breaking change for CI and scripts: every `aidlc-state.ts` subcommand that completes a stage now refuses to mark it `[x]` when the stage's declared `produces[]` artifacts are absent. Upgrading requires re-copying the `dist/<harness>/` shell into the project."
  - new: "According to the CHANGELOG, this is a breaking change for CI and scripts: every `aidlc-state.ts` subcommand that completes a stage now refuses to mark it `[x]` when the stage's declared `produces[]` artifacts are absent. Upgrading requires re-copying the `dist/<harness>/` shell into the project."
- `/claims/19/text/ja`: change
  - old: "CHANGELOGによると、これはCI・スクリプトに対する破壊的変更である。ステージを完了させる `aidlc-state.ts` のすべてのサブコマンドは、そのステージの宣言済み `produces[]` 成果物が無い場合、ステージを `[x]` にしなくなった。アップグレードには `dist/<harness>/` シェルをプロジェクトへ再コピーする必要がある。"
  - new: "CHANGELOGによると、これはCI・スクリプトに対する破壊的変更である。ステージを完了させる `aidlc-state.ts` のすべてのサブコマンドは、そのステージの宣言済み `produces[]` 成果物が無い場合、ステージを `[x]` にしなくなった。アップグレードには `dist/<harness>/` のハーネスファイル一式をプロジェクトへ再コピーする必要がある。"
- `/claims/2/text/en`: change
  - old: "Per the CHANGELOG, the autonomy guard stops an autonomous Construction run (`Construction Autonomy Mode: autonomous`) from parking itself: both `aidlc-state.ts park` and the Stop hook's `parked` allow decline under autonomous mode, so an unattended swarm or Bolt run keeps moving (#365)."
  - new: "According to the CHANGELOG, the autonomy guard stops an autonomous Construction run (`Construction Autonomy Mode: autonomous`) from parking itself: both `aidlc-state.ts park` and the Stop hook's `parked` allow decline under autonomous mode, so an unattended swarm or Bolt run keeps moving (#365)."
- `/claims/20/text/en`: change
  - old: "Per the CHANGELOG, the default no-progress block cap of the Stop hook changes from 8 to 2 in an interactive run. Autonomous runs stay at 8."
  - new: "According to the CHANGELOG, the default no-progress block cap of the Stop hook changes from 8 to 2 in an interactive run. Autonomous runs stay at 8."
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG states the cap drop from 8 to 2. That a given setup relied on the old cap is an assumption, not stated by the source."
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、上限が 8 から 2 に下がったと述べている。特定の環境が古い上限に依存していたというのは仮定であり、ソースには書かれていない。"
- `/claims/22/basis_i18n/en`: add
  - new: "The source states only that the taxonomy grows from 67 to 69 events. The effect on downstream consumers is the author's reasoning."
- `/claims/22/basis_i18n/ja`: add
  - new: "ソースが述べているのは、分類体系が 67 から 69 のイベントに増えたことだけである。下流の利用側への影響はこの分析の推論である。"
- `/claims/23/basis_i18n/en`: add
  - new: "The source says the variable bypasses the guard. The risk of broad use in shared CI is the author's reasoning, not stated by the source."
- `/claims/23/basis_i18n/ja`: add
  - new: "ソースは、その変数がガードを回避すると述べている。共有 CI で広く使うことのリスクはこの分析の推論であり、ソースには書かれていない。"
- `/claims/3/text/en`: change
  - old: "Per the CHANGELOG, the conversational carve-out (#365) lets the Stop hook stop nudging a human who is only chatting mid-workflow. When the harness delivers a transcript (Claude and Codex pass `transcript_path`), the hook reads it. If the most recent human prompt was answered with no workflow-engine
  - new: "According to the CHANGELOG, the conversational carve-out (#365) lets the Stop hook stop nudging a human who is only chatting mid-workflow. When the harness delivers a transcript (Claude and Codex pass `transcript_path`), the hook reads it. If the most recent human prompt was answered with no workfl
- `/claims/4/text/en`: change
  - old: "Per the CHANGELOG, as a backstop on every harness (including Kiro, which delivers no transcript) the no-progress block cap now defaults to **2** in an interactive run, down from 8, so a chatting or pausing human is released after one nudge. An autonomous Construction run keeps the cap of 8."
  - new: "According to the CHANGELOG, as a backstop on every harness (including Kiro, which delivers no transcript) the no-progress block cap now defaults to **2** in an interactive run, down from 8, so a chatting or pausing human is released after one nudge. An autonomous Construction run keeps the cap of 8
- `/claims/5/text/en`: change
  - old: "Per the CHANGELOG, new audit events `WORKFLOW_PARKED` / `WORKFLOW_UNPARKED` and state subcommands `park` / `unpark` are added. The audit taxonomy grows from 67 to 69 events."
  - new: "According to the CHANGELOG, new audit events `WORKFLOW_PARKED` / `WORKFLOW_UNPARKED` and state subcommands `park` / `unpark` are added. The audit taxonomy grows from 67 to 69 events."
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG states the breaking change for CI and scripts. Whether any AWS pipeline runs these commands is an assumption."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI とスクリプトにとっての破壊的変更を述べている。AWS パイプラインがこれらのコマンドを実行しているかどうかは仮定である。"
- `/claims/8/basis_i18n/en`: add
  - new: "The CHANGELOG describes park as a pause and resume path for long workflows and names the enterprise-scope trap. Fit to a specific team's workflow is the author's reasoning."
- `/claims/8/basis_i18n/ja`: add
  - new: "CHANGELOG は、park を長いワークフローの一時停止と再開の経路として説明し、enterprise-scope の落とし穴を挙げている。特定のチームのワークフローへの適合は、この分析の推論である。"
- `/claims/9/text/ja`: change
  - old: "アップグレード時は、`dist/<harness>/` シェルをプロジェクトへ再コピーする。"
  - new: "アップグレード時は、`dist/<harness>/` のハーネスファイル一式をプロジェクトへ再コピーする。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "Breaking for CI and scripts: per the CHANGELOG, stage-completing subcommands now refuse to complete a stage without its declared `produces[]` artifacts. Re-copy `dist/<harness>/` when upgrading, and use `--test-run` or `AIDLC_SKIP_ARTIFACT_GUARD=1` only for dry runs."
  - new: "Breaking for CI and scripts: per the CHANGELOG, stage-completing subcommands now refuse to complete a stage without its declared `produces[]` artifacts. Re-copy `dist/<harness>/` when upgrading. The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` for automated dry runs. Both skip the
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "CI・スクリプトへの破壊的変更: CHANGELOGによると、ステージ完了系サブコマンドは宣言済み `produces[]` 成果物が無いとステージを完了させない。アップグレード時は `dist/<harness>/` を再コピーし、`--test-run` や `AIDLC_SKIP_ARTIFACT_GUARD=1` はドライランにだけ使う。"
  - new: "CI・スクリプトへの破壊的変更: CHANGELOGによると、ステージ完了系サブコマンドは宣言済み `produces[]` 成果物が無いとステージを完了させない。アップグレード時は `dist/<harness>/` を再コピーする。CHANGELOG は、自動ドライラン向けとして `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。どちらも成果物ガードを省略するため、実際の実行には使わない。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "In interactive runs the Stop hook cap drops from 8 to 2, and with a transcript a chat turn ends with zero nudges. Autonomous runs keep 8. Kiro has no transcript, so only the cap applies there."
  - new: "In interactive runs the Stop hook (which nudges the agent to keep working) now has a no-progress cap of 2, down from 8 (the CHANGELOG says a chatting or pausing human is released after one nudge), and when the harness delivers a transcript and the most recent human prompt was answered without calli
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "対話実行では Stop フックの上限が 8 から 2 に下がり、トランスクリプトがある場合は会話ターンが促しゼロで終わる。自律実行は 8 のまま。Kiroにはトランスクリプトが無いため、そこでは上限のみが適用される。"
  - new: "対話実行では、Stop フック(エージェントに作業の継続を促すフック)が進捗のないときの上限が 8 から 2 に下がり(CHANGELOG は、会話中または一時停止中の人間は1回の促しで解放されるとしている)、トランスクリプトがあり、直近の人間のプロンプトがワークフローエンジン(`aidlc-orchestrate` / `aidlc-state`)を呼ばずに応答された場合は、そのターンは一度も促されずに終われる。自律実行は 8 のまま。Kiroにはトランスクリプトが無いため、そこでは上限のみが適用される。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "7278399a1b310fcda8f4fbb34cd567a6bbc7a0c6a21e6d37943a9801ff7814ce"
- `/source_metadata/phase1_1_revision/human_approved`: add
  - new: false
- `/source_metadata/phase1_1_revision/is_new_analysis`: add
  - new: false
- `/source_metadata/phase1_1_revision/kind`: add
  - new: "REMEDIATION_CANDIDATE"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/0`: add
  - new: "claims[].basis_i18n.ja"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/1`: add
  - new: "title"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/2`: add
  - new: "summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/3`: add
  - new: "quick_summary"
- `/source_metadata/phase1_1_revision/machine_drafted_fields/4`: add
  - new: "claims[].text"
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_round`: add
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 JA F-M5"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C10"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 JA C3"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C9"
- `/source_metadata/phase1_1_revision/round5_fixes/1`: add
  - new: "R5 EN K1"
- `/summary/en`: change
  - old: "Per the CHANGELOG, v2.1.3 (a tag with no GitHub Release) closes the trap where an agent marks stages complete with no output. Stage-completing subcommands now refuse to complete a stage whose declared artifacts are absent, a breaking change for CI and scripts. It adds a `park` command, a guard that
  - new: "According to the CHANGELOG, v2.1.3 (a tag with no GitHub Release) stops an agent from marking a stage complete when it produced no output. Stage-completing subcommands now refuse to complete a stage whose declared artifacts are absent, a breaking change for CI and scripts. It adds a `park` command,
- `/summary/ja`: change
  - old: "CHANGELOGによると、v2.1.3(GitHub Releaseの無いタグ)は、エージェントが成果物なしにステージを完了扱いにする問題を塞ぐ。ステージ完了系サブコマンドは宣言済み成果物が無いと完了を拒否するようになり、CI・スクリプトには破壊的変更となる。あわせて、`park` コマンド、自律実行が park しないための保護、会話中の人間向けの Stop フックの例外と低い上限が加わる。"
  - new: "CHANGELOGによると、v2.1.3(GitHub Releaseの無いタグ)は、エージェントが成果物なしにステージを完了扱いにする問題を塞ぐ。ステージ完了系サブコマンドは宣言済み成果物が無いと完了を拒否するようになり、CI・スクリプトには破壊的変更となる。あわせて、`park` コマンド、自律実行が park しないための保護、会話しているだけの人を促し続けないよう、Stop フック(エージェントに作業の継続を促すフック)に会話用の例外と、促す回数の上限の引き下げが加わる。"
- `/title/en`: change
  - old: "AI-DLC v2.1.3: Main technical changes"
  - new: "AI-DLC v2.1.3: Stages cannot complete without declared artifacts"
- `/title/ja`: change
  - old: "AI-DLC v2.1.3: 主な技術的変更"
  - new: "AI-DLC v2.1.3: 宣言された成果物がないとステージを完了できない"
