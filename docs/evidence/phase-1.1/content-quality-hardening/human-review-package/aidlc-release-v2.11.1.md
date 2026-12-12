# aidlc-release-v2.11.1 (REVIEW_REQUIRED)

Old record hash: `477339f878de4002b8acf69a727caa26ef5aad93dc187e547f8d163d6cb9a150`
New record hash: `ba152d075b2747db484dc7316bdbd08ac85291bcaa21db5bb4757a63c67fa79a`
Old approved review digest: `9b498daf63a1134072b4e710439c6d35dc8530945fbca601e52b270f0426db51`
New review digest: `ba152d075b2747db484dc7316bdbd08ac85291bcaa21db5bb4757a63c67fa79a`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C18, R3 EN C8, R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-EN-C18, R3-EN-C8, R3-JA-S-L4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (49 field changes; full list in candidates/aidlc-release-v2.11.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/31/text/ja`: change
  - old: "ガイド: Getting Started はすべての画面を撮影した 一回の実行例になり、日常利用、Core Concepts、CLI Commands のページは現在の出力に合わせて更新されました。インストールガイドは以前のバージョンに戻す方法を説明し、インストールページは Bun と Node.js が不要であると記載しています。"
  - new: "ガイド: Getting Started はすべての画面を撮影した一回の実行例になり、日常利用、Core Concepts、CLI Commands のページは現在の出力に合わせて更新されました。インストールガイドは以前のバージョンに戻す方法を説明し、インストールページは Bun と Node.js が不要であると記載しています。"
- `/claims/33/text/en`: change
  - old: "Where the AWS CLI is installed, Deployment Execution checks the AWS identity before it asks to deploy, and on failure asks one question with the error and the fix and does not deploy until the check passes. Behaviour in an AWS environment was not verified; this rests on the CHANGELOG description."
  - new: "Where the AWS CLI is installed, Deployment Execution checks the AWS identity before it asks to deploy, and on failure asks one question with the error and the fix and does not deploy until the check passes."
- `/claims/33/text/ja`: change
  - old: "AWS CLI がインストールされている環境では、Deployment Execution がデプロイを尋ねる前に AWS の identity を確認し、失敗時はエラーと対処を添えた質問を出して、チェックが通るまでデプロイしない。AWS 環境での動作は未確認で、この記述は CHANGELOG の説明に基づく。"
  - new: "AWS CLI がインストールされている環境では、Deployment Execution がデプロイを尋ねる前に AWS の identity を確認し、失敗時はエラーと対処を添えた質問を出して、チェックが通るまでデプロイしない。"
- `/claims/34/basis_i18n/en`: add
  - new: "The CHANGELOG says root is refused unless the opt-in is given and names containers and CI jobs as the intended use. Which build image a team uses is not in the source."
- `/claims/34/basis_i18n/ja`: add
  - new: "CHANGELOG は、オプトインがない限り root は拒否され、想定される用途としてコンテナと CI ジョブを挙げていると述べている。チームがどのビルドイメージを使うかはソースにない。"
- `/claims/35/basis_i18n/en`: add
  - new: "The three Breaking for scripts bullets change exit codes, install names and the folder passed to marketplace add. Whether any AWS pipeline runs these commands is not stated in the source."
- `/claims/35/basis_i18n/ja`: add
  - new: "スクリプト向けの破壊的変更を示す 3 つの項目は、終了コード、インストール名、marketplace add に渡すフォルダーを変更する。AWS パイプラインがこれらのコマンドを実行しているかどうかは、ソースに書かれていない。"
- `/claims/36/basis_i18n/en`: add
  - new: "Line 11 lists worktrees among the places where the approval question now opens, and line 34 describes side-by-side Unit builds. That teams use this pattern is not stated in the source."
- `/claims/36/basis_i18n/ja`: add
  - new: "CHANGELOG の 11 行目は、承認の質問が開くようになった場所に worktree を挙げており、CHANGELOG の 34 行目は Unit の並行ビルドを説明している。チームがこのパターンを使っているかどうかは、ソースに書かれていない。"
- `/claims/37/basis_i18n/en`: add
  - new: "The line says two teams' plugins install side by side. The multi-team distribution setting is an assumption about how teams use the feature."
- `/claims/37/basis_i18n/ja`: add
  - new: "この行は、2 つのチームのプラグインが並行してインストールされると述べている。複数チーム配布の設定は、チームがこの機能をどう使うかについての仮定である。"
- `/claims/38/basis_i18n/en`: add
  - new: "Derived from the harness-specific entries in the same release section."
- `/claims/38/basis_i18n/ja`: add
  - new: "同じリリースセクションにあるハーネス固有の項目から導いたものである。"
- `/claims/56/text/ja`: change
  - old: "Kiro CLI の項目は Kiro 3.0 へのアップグレード後の AI-DLC に関するもの。`api.subagentTimeout`(既定値 3600 秒)を短くするのは、起動しないヘルパーがステージを 一時間止める場合に利用者自身が行う設定で、AI-DLC はこの値を設定しない。"
  - new: "Kiro CLI の項目は Kiro 3.0 へのアップグレード後の AI-DLC に関するもの。`api.subagentTimeout`(既定値 3600 秒)を短くするのは、起動しないヘルパーがステージを一時間止める場合に利用者自身が行う設定で、AI-DLC はこの値を設定しない。"
- `/claims/65/basis_i18n/en`: add
  - new: "The line states that a crashed guard refuses nothing. That this is fail-open for every action, and that a team relies on it for enforcement, are inferences; the source does not describe the guard's design."
- `/claims/65/basis_i18n/ja`: add
  - new: "この行は、クラッシュしたガードは何も拒否しないと述べている。これがすべての操作で fail-open であること、チームが強制のためにそれに頼っていることは推論であり、ソースはガードの設計を説明していない。"
- `/claims/66/basis_i18n/en`: add
  - new: "The line says AI-DLC git calls use the person's git setup including hooks. That hooks execute during these calls is an inference from how git hooks work in general; the source does not say which calls trigger which hooks."
- `/claims/66/basis_i18n/ja`: add
  - new: "この行は、AI-DLC の git 呼び出しがフックを含む個人の git 設定を使うと述べている。これらの呼び出し中にフックが実行されるというのは、一般的な git フックの仕組みからの推論であり、どの呼び出しがどのフックを起動するかはソースに書かれていない。"
- `/claims/70/text/en`: change
  - old: "Results of running these changes in an AWS environment were not checked. This analysis rests only on the changelog text."
  - new: "Results of running these changes in an AWS environment were not checked. This analysis rests only on the CHANGELOG text."
- `/claims/72/checked_sources/0`: add
  - new: "changelog"
- `/claims/72/claim_id`: add
  - new: "aws-developer-impact-4"
- `/claims/72/classification`: add
  - new: "UNKNOWN"
- `/claims/72/kind`: add
  - new: "UNKNOWN"
- `/claims/72/text/en`: add
  - new: "Whether the AWS identity check before deployment behaves as described in an AWS environment was not verified. The description of that check rests on the CHANGELOG text only."
- `/claims/72/text/ja`: add
  - new: "デプロイ前の AWS identity の確認が、AWS 環境で説明どおりに動作するかは確認していない。この確認の説明は CHANGELOG の記述だけに基づく。"
- `/claims/72/unknown_reason`: add
  - new: "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "477339f878de4002b8acf69a727caa26ef5aad93dc187e547f8d163d6cb9a150"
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
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C18"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 JA S-L4"
- `/title/en`: change
  - old: "AI-DLC v2.11.1: Main technical changes"
  - new: "AI-DLC v2.11.1: Breaking changes for plugin validate, build and install scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.11.1: 主な技術的変更"
  - new: "AI-DLC v2.11.1: プラグインの検証、ビルド、インストールのスクリプトに破壊的変更"
