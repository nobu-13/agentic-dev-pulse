# aidlc-release-v2.12.0 (REVIEW_REQUIRED)

Old record hash: `60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff`
New record hash: `8d8b969944dff2e0f1232817b1f18b59a9048798da68f66ba2210dd5fa0d798d`
Old approved review digest: `5f73615dcdd57eb51713240b08a91a27d357eb850dfc5b139c3477cab263c07f`
New review digest: `8d8b969944dff2e0f1232817b1f18b59a9048798da68f66ba2210dd5fa0d798d`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M4, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M4, R1-JA-P-07

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (32 field changes; full list in candidates/aidlc-release-v2.12.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/18/text/en`: change
  - old: "Units built side by side now carry on on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch
  - new: "Units built side by side now work on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch is 
- `/claims/51/basis_i18n/en`: add
  - new: "The cited lines describe tool behavior for scripts and team work. They apply to AWS development only if AI-DLC runs in an AWS project's repositories or pipelines, which is an assumption."
- `/claims/51/basis_i18n/ja`: add
  - new: "引用された行は、スクリプトとチーム作業向けのツールの動作を説明している。これらが AWS 開発に当てはまるのは、AI-DLC が AWS プロジェクトのリポジトリやパイプラインで動いている場合に限られ、それは仮定である。"
- `/claims/52/basis_i18n/en`: add
  - new: "The cited line says a variable set only in `.env` no longer reaches AI-DLC or programs it starts on a copy install; whether any AWS tool is started that way is not stated."
- `/claims/52/basis_i18n/ja`: add
  - new: "引用された行は、`.env` だけに設定された変数が、コピーインストールでは AI-DLC やそれが起動するプログラムに届かなくなったと述べている。そのように起動される AWS ツールがあるかどうかは書かれていない。"
- `/claims/54/basis_i18n/en`: add
  - new: "Restates the described flow of lines 18 to 22 as a typical use. The CHANGELOG does not name a concrete team setup, so this is an inference."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG の 18 行目から 22 行目に書かれた流れを、典型的な使い方として言い直したものである。CHANGELOG は具体的なチーム構成を挙げていないため、これは推論である。"
- `/claims/55/basis_i18n/en`: add
  - new: "The Script compatibility section lists the changes by script-visible effect. Using it as a migration checklist is the analyst's reading, not a statement in the source."
- `/claims/55/basis_i18n/ja`: add
  - new: "Script compatibility セクションは、スクリプトから見える影響ごとに変更を列挙している。これを移行チェックリストとして使うのはこの分析の解釈であり、ソースの記述ではない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff"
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
  - new: "independent-review-round-1"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-M4"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-07"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "EN O-L1 title"
- `/summary/ja`: change
  - old: "AI-DLC 2.12.0 はスクリプトに対して破壊的である。1つの計画の Unit をリポジトリをまたいでチームが構築できるようにし（そのような作業を引き受ける、または開く全員に 2.12 以降が必要）、`aidlc update` 後の最初のチャット開始時にプロジェクトを更新し、壊れたリリースのファイルを元に戻して以前は終了コード 4 だったコマンドを 0 で終わらせ（有効な `aidlc` プログラム自体が無い場合と、Windows でファイルが使用中の場合を除く）、`url` のないリポジトリの clone をやめ、コピーインストール自身の AI-DLC コマンドがプロジェクトの `
  - new: "AI-DLC 2.12.0 はスクリプトに対して破壊的である。1つの計画の Unit をリポジトリをまたいでチームが構築できるようにし（そのような作業を引き受ける、または開く全員に 2.12 以降が必要）、`aidlc update` 後の最初のチャット開始時にプロジェクトを更新し、欠けている、または変更されたリリースのファイルを元に戻して以前は終了コード 4 だったコマンドを 0 で終わらせ（有効な `aidlc` プログラム自体が無い場合と、Windows でファイルが使用中の場合を除く）、`url` のないリポジトリの clone をやめ、コピーインストール自身の AI-DLC コマン
- `/title/en`: change
  - old: "AI-DLC v2.12.0: Main technical changes"
  - new: "AI-DLC v2.12.0: Cross-repository team Units, breaking for scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.12.0: 主な技術的変更"
  - new: "AI-DLC v2.12.0: リポジトリをまたぐチームの Unit、スクリプトに破壊的"
