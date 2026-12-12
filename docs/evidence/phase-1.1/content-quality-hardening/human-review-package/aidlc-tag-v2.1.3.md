# aidlc-tag-v2.1.3 (REVIEW_REQUIRED)

Old record hash: `7278399a1b310fcda8f4fbb34cd567a6bbc7a0c6a21e6d37943a9801ff7814ce`
New record hash: `954b3f3c3f2ee5e57e0c2da8f714b484ebbee42c35314a4773c30b681bc624f5`
Old approved review digest: `ad93cf183d7a1f925d764faffe901e98bcf4550832321e0c9ca6aff2e5b3e76c`
New review digest: `954b3f3c3f2ee5e57e0c2da8f714b484ebbee42c35314a4773c30b681bc624f5`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 5 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA F-M5): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, R2-JA-F-M5

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 5 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (36 field changes; full list in candidates/aidlc-tag-v2.1.3/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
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
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG states the breaking change for CI and scripts. Whether any AWS pipeline runs these commands is an assumption."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI とスクリプトにとっての破壊的変更を述べている。AWS パイプラインがこれらのコマンドを実行しているかどうかは仮定である。"
- `/claims/8/basis_i18n/en`: add
  - new: "The CHANGELOG describes park as a pause and resume path for long workflows and names the enterprise-scope trap. Fit to a specific team's workflow is the author's reasoning."
- `/claims/8/basis_i18n/ja`: add
  - new: "CHANGELOG は、park を長いワークフローの一時停止と再開の経路として説明し、enterprise-scope の落とし穴を挙げている。特定のチームのワークフローへの適合は、この分析の推論である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "In interactive runs the Stop hook cap drops from 8 to 2, and with a transcript a chat turn ends with zero nudges. Autonomous runs keep 8. Kiro has no transcript, so only the cap applies there."
  - new: "In interactive runs the Stop hook (which nudges the agent to keep working) now allows at most 2 nudges when no progress is made, down from 8, and when the harness delivers a transcript a chat turn ends with no nudge. Autonomous runs keep 8. Kiro has no transcript, so only the cap applies there."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "対話実行では Stop フックの上限が 8 から 2 に下がり、トランスクリプトがある場合は会話ターンが促しゼロで終わる。自律実行は 8 のまま。Kiroにはトランスクリプトが無いため、そこでは上限のみが適用される。"
  - new: "対話実行では、Stop フック(エージェントに作業の継続を促すフック)が進捗のないときに促せる回数の上限が 8 から 2 に下がり、トランスクリプトがある場合は会話のターンが一度も促されずに終わる。自律実行は 8 のまま。Kiroにはトランスクリプトが無いため、そこでは上限のみが適用される。"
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
  - new: "independent-review-round-2"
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
- `/summary/en`: change
  - old: "Per the CHANGELOG, v2.1.3 (a tag with no GitHub Release) closes the trap where an agent marks stages complete with no output. Stage-completing subcommands now refuse to complete a stage whose declared artifacts are absent, a breaking change for CI and scripts. It adds a `park` command, a guard that
  - new: "Per the CHANGELOG, v2.1.3 (a tag with no GitHub Release) stops an agent from marking a stage complete when it produced no output. Stage-completing subcommands now refuse to complete a stage whose declared artifacts are absent, a breaking change for CI and scripts. It adds a `park` command, a guard 
- `/summary/ja`: change
  - old: "CHANGELOGによると、v2.1.3(GitHub Releaseの無いタグ)は、エージェントが成果物なしにステージを完了扱いにする問題を塞ぐ。ステージ完了系サブコマンドは宣言済み成果物が無いと完了を拒否するようになり、CI・スクリプトには破壊的変更となる。あわせて、`park` コマンド、自律実行が park しないための保護、会話中の人間向けの Stop フックの例外と低い上限が加わる。"
  - new: "CHANGELOGによると、v2.1.3(GitHub Releaseの無いタグ)は、エージェントが成果物なしにステージを完了扱いにする問題を塞ぐ。ステージ完了系サブコマンドは宣言済み成果物が無いと完了を拒否するようになり、CI・スクリプトには破壊的変更となる。あわせて、`park` コマンド、自律実行が park しないための保護、会話しているだけの人を促し続けないよう、Stop フック(エージェントに作業の継続を促すフック)に会話用の例外と、促す回数の上限の引き下げが加わる。"
- `/title/en`: change
  - old: "AI-DLC v2.1.3: Main technical changes"
  - new: "AI-DLC v2.1.3: Stages cannot complete without declared artifacts"
- `/title/ja`: change
  - old: "AI-DLC v2.1.3: 主な技術的変更"
  - new: "AI-DLC v2.1.3: 宣言された成果物がないとステージを完了できない"
