# aidlc-release-v2.12.0 (REVIEW_REQUIRED)

Old record hash: `60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff`
New record hash: `c5bffd42c05b7abae22e946f80345442c31545ac683b732c7aec9129c1c8ce70`
Old approved review digest: `5f73615dcdd57eb51713240b08a91a27d357eb850dfc5b139c3477cab263c07f`
New review digest: `c5bffd42c05b7abae22e946f80345442c31545ac683b732c7aec9129c1c8ce70`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M4, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 24, R2 JA C-L1, R2 JA F-L3, R2 JA F-M2): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M4, R1-JA-P-07, R2-EN-24, R2-JA-C-L1, R2-JA-F-L3, R2-JA-F-M2, R3-EN-C8

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (45 field changes; full list in candidates/aidlc-release-v2.12.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/18/text/en`: change
  - old: "Units built side by side now carry on on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch
  - new: "Units built side by side now work on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch is 
- `/claims/51/basis_i18n/en`: add
  - new: "The cited lines describe tool behavior for scripts and team work. They apply to AWS development only if AI-DLC runs in an AWS project's repositories or pipelines, which is an assumption."
- `/claims/51/basis_i18n/ja`: add
  - new: "参照された行は、スクリプトとチーム作業向けのツールの動作を説明している。これらが AWS 開発に当てはまるのは、AI-DLC が AWS プロジェクトのリポジトリやパイプラインで動いている場合に限られ、それは仮定である。"
- `/claims/52/basis_i18n/en`: add
  - new: "The cited line says a variable set only in `.env` no longer reaches AI-DLC or programs it starts on a copy install; whether any AWS tool is started that way is not stated."
- `/claims/52/basis_i18n/ja`: add
  - new: "参照された行は、`.env` だけに設定された変数が、コピーインストールでは AI-DLC やそれが起動するプログラムに届かなくなったと述べている。そのように起動される AWS ツールがあるかどうかは書かれていない。"
- `/claims/52/contextual/unverified_items/1/en`: change
  - old: "The changelog does not say whether AWS-related variable names are among the dropped names."
  - new: "The CHANGELOG does not say whether AWS-related variable names are among the dropped names."
- `/claims/54/basis_i18n/en`: add
  - new: "Restates the described flow of lines 18 to 22 as a typical use. The CHANGELOG does not name a concrete team setup, so this is an inference."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG の 18 行目から 22 行目に書かれた流れを、典型的な使い方として言い直したものである。CHANGELOG は具体的なチーム構成を挙げていないため、これは推論である。"
- `/claims/55/basis_i18n/en`: add
  - new: "The Script compatibility section lists the changes by script-visible effect. Using it as a migration checklist is the analyst's reading, not a statement in the source."
- `/claims/55/basis_i18n/ja`: add
  - new: "Script compatibility セクションは、スクリプトから見える影響ごとに変更を列挙している。これを移行チェックリストとして使うのはこの分析の解釈であり、ソースの記述ではない。"
- `/claims/98/text/en`: change
  - old: "The checked changelog does not say how the State Version 9 record differs from the one 2.11 reads."
  - new: "The checked CHANGELOG does not say how the State Version 9 record differs from the one 2.11 reads."
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "The release is breaking for scripts: exit codes, file locations, command forms and State Version changed. Check scripts against the compatibility items before updating CI."
  - new: "The release is breaking for scripts: exit codes, file locations, command forms and State Version (the version number of a piece of work's state record) changed. Check scripts against the compatibility items before updating CI."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "このリリースはスクリプトに対して破壊的である。終了コード、ファイルの場所、コマンドの形、State Version が変わった。CI を更新する前に、compatibility の項目に照らしてスクリプトを確認すること。"
  - new: "このリリースはスクリプトに対して破壊的である。終了コード、ファイルの場所、コマンドの形、State Version(作業の状態記録のバージョン番号)が変わった。CI を更新する前に、compatibility の項目に照らしてスクリプトを確認すること。"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "Damaged or modified release files are put back on install, update, switch or pin, and those commands exit 0 where they exited 4, except when the active `aidlc` program itself is gone (these commands still exit 4 before they run, and only the installers put it back) or, on Windows, when a file is in
  - new: "Missing or changed release files are put back on install, update, switch or pin, and those commands exit 0 where they exited 4, except when the active `aidlc` program itself is gone (these commands still exit 4 before they run, and only the installers put it back) or, on Windows, when a file is in 
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "壊れた、または変更されたリリースのファイルは、インストール、更新、切り替え、pin のときに元に戻され、これらのコマンドは以前の終了コード 4 の代わりに 0 で終わる。ただし、有効な `aidlc` プログラム自体が無い場合は、これらのコマンドは実行前に引き続き終了コード 4 で停止し、元に戻せるのはインストーラーだけである。Windows でファイルが使用中の場合は、何も変更されず終了コードは 1 になる。ランタイムフォルダが無いときの `aidlc update` は以前は終了コード 1 だった。修復は `runtime` をリリースが出荷したとおりに戻すため、その中に自分で追加したフ
  - new: "欠けている、または変更されたリリースのファイルは、インストール、更新、切り替え、pin のときに元に戻され、これらのコマンドは以前の終了コード 4 の代わりに 0 で終わる。ただし、有効な `aidlc` プログラム自体が無い場合は、これらのコマンドは実行前に引き続き終了コード 4 で停止し、元に戻せるのはインストーラーだけである。Windows でファイルが使用中の場合は、何も変更されず終了コードは 1 になる。ランタイムフォルダが無いときの `aidlc update` は以前は終了コード 1 だった。修復は `runtime` をリリースが出荷したとおりに戻すため、その中に自分で追加し
- `/source_metadata/analysis/quick_summary/6/action_needed`: change
  - old: "NONE"
  - new: "RECOMMENDED"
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
  - new: "independent-review-round-3"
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
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 24"
- `/source_metadata/phase1_1_revision/round2_fixes/1`: add
  - new: "R2 JA C-L1"
- `/source_metadata/phase1_1_revision/round2_fixes/2`: add
  - new: "R2 JA F-L3"
- `/source_metadata/phase1_1_revision/round2_fixes/3`: add
  - new: "R2 JA F-M2"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C8"
- `/summary/en`: change
  - old: "AI-DLC 2.12.0 is breaking for scripts. It lets teams build the Units of one plan across repositories (2.12 or newer needed by everyone who takes or opens such work), refreshes projects on the first chat start after `aidlc update`, puts damaged release files back with exit 0 where commands exited 4 
  - new: "AI-DLC 2.12.0 is breaking for scripts. It lets teams build the Units of one plan across repositories (2.12 or newer needed by everyone who takes or opens such work), refreshes projects on the first chat start after `aidlc update`, puts missing or changed release files back with exit 0 where command
- `/summary/ja`: change
  - old: "AI-DLC 2.12.0 はスクリプトに対して破壊的である。1つの計画の Unit をリポジトリをまたいでチームが構築できるようにし（そのような作業を引き受ける、または開く全員に 2.12 以降が必要）、`aidlc update` 後の最初のチャット開始時にプロジェクトを更新し、壊れたリリースのファイルを元に戻して以前は終了コード 4 だったコマンドを 0 で終わらせ（有効な `aidlc` プログラム自体が無い場合と、Windows でファイルが使用中の場合を除く）、`url` のないリポジトリの clone をやめ、コピーインストール自身の AI-DLC コマンドがプロジェクトの `
  - new: "AI-DLC 2.12.0 はスクリプトに対して破壊的である。1つの計画の Unit をリポジトリをまたいでチームが構築できるようにし（そのような作業を引き受ける、または開く全員に 2.12 以降が必要）、`aidlc update` 後の最初のチャット開始時にプロジェクトを更新し、欠けている、または変更されたリリースのファイルを元に戻して以前は終了コード 4 だったコマンドを 0 で終わらせ（有効な `aidlc` プログラム自体が無い場合と、Windows でファイルが使用中の場合を除く）、`url` のないリポジトリの clone をやめ、コピーインストール自身の AI-DLC コマン
- `/title/en`: change
  - old: "AI-DLC v2.12.0: Main technical changes"
  - new: "AI-DLC v2.12.0: Cross-repository team Units, breaking for scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.12.0: 主な技術的変更"
  - new: "AI-DLC v2.12.0: リポジトリをまたぐチームの Unit、スクリプトに破壊的な変更"
