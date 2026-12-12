# aidlc-release-v2.11.1 (REVIEW_REQUIRED)

Old record hash: `477339f878de4002b8acf69a727caa26ef5aad93dc187e547f8d163d6cb9a150`
New record hash: `4c4c26f8637fbaf351ec0411984127ca10ccd6e746660fa468e018e34061bc26`
Old approved review digest: `9b498daf63a1134072b4e710439c6d35dc8530945fbca601e52b270f0426db51`
New review digest: `4c4c26f8637fbaf351ec0411984127ca10ccd6e746660fa468e018e34061bc26`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (34 field changes; full list in candidates/aidlc-release-v2.11.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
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
- `/claims/65/basis_i18n/en`: add
  - new: "The line states that a crashed guard refuses nothing. That this is fail-open for every action, and that a team relies on it for enforcement, are inferences; the source does not describe the guard's design."
- `/claims/65/basis_i18n/ja`: add
  - new: "この行は、クラッシュしたガードは何も拒否しないと述べている。これがすべての操作で fail-open であること、チームが強制のためにそれに頼っていることは推論であり、ソースはガードの設計を説明していない。"
- `/claims/66/basis_i18n/en`: add
  - new: "The line says AI-DLC git calls use the person's git setup including hooks. That hooks execute during these calls is an inference from how git hooks work in general; the source does not say which calls trigger which hooks."
- `/claims/66/basis_i18n/ja`: add
  - new: "この行は、AI-DLC の git 呼び出しがフックを含む個人の git 設定を使うと述べている。これらの呼び出し中にフックが実行されるというのは、一般的な git フックの仕組みからの推論であり、どの呼び出しがどのフックを起動するかはソースに書かれていない。"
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
  - new: "independent-review-round-2"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.11.1: Main technical changes"
  - new: "AI-DLC v2.11.1: Breaking changes for plugin validate, build and install scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.11.1: 主な技術的変更"
  - new: "AI-DLC v2.11.1: プラグインの検証、ビルド、インストールのスクリプトに破壊的変更"
