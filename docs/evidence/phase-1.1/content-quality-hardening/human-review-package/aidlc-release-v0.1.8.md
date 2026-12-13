# aidlc-release-v0.1.8 (REVIEW_REQUIRED)

Old record hash: `5ecf481fcbe9f075b4e63dbed2f595212a2ff56ed6c2c58a94384c5c10b7686a`
New record hash: `f75b180c4a4accb503e268c34b15e32a6ceebae932ce39b1e485f75f24ff40a4`
Old approved review digest: `68237148faab992dac11746fc2718ad26f5c3f65a3a0079c0af4fc65fd9e3b23`
New review digest: `f75b180c4a4accb503e268c34b15e32a6ceebae932ce39b1e485f75f24ff40a4`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 6 independent review text fixes (R6 JA X-11): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C12): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, R5-EN-C12, R6-JA-X-11

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (35 field changes; full list in candidates/aidlc-release-v0.1.8/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/basis_i18n/en`: add
  - new: "The entry says manual steps are dropped (#109); what a user must do is not stated, so this is a suggested check."
- `/claims/11/basis_i18n/ja`: add
  - new: "この項目は、エージェント駆動のセットアップで手動手順をなくすと述べている(#109)。ユーザーが何をすべきかは書かれていないため、これは提案される確認である。"
- `/claims/12/basis_i18n/en`: add
  - new: "The entry says prompts are presented in the user's conversation language (#177); the check is a suggestion derived from it, not a documented step."
- `/claims/12/basis_i18n/ja`: add
  - new: "この項目は、プロンプトがユーザーの会話言語で表示されると述べている(#177)。この確認はそこから導かれた提案であり、文書化された手順ではない。"
- `/claims/14/basis_i18n/en`: add
  - new: "Inferred from the entries naming workflows, tag creation and PR comments; no source line states the affected group."
- `/claims/14/basis_i18n/ja`: add
  - new: "ワークフロー、タグ作成、PR コメントを挙げた項目から推測したものである。影響を受けるグループを述べているソース行はない。"
- `/claims/16/basis_i18n/en`: add
  - new: "Absence of breaking-change or migration wording in the 0.1.8 CHANGELOG section; a one-line-per-entry changelog may omit such detail."
- `/claims/16/basis_i18n/ja`: add
  - new: "0.1.8 の CHANGELOG セクションに破壊的変更や移行に関する記載がないことに基づく。1 項目 1 行の CHANGELOG はそのような詳細を省くことがある。"
- `/claims/8/aws_impact_class`: add
  - new: "UPSTREAM_REPO_CI_CD"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "The CodeBuild action was updated and a trigger was added, and forks skip CodeBuild."
  - new: "The CodeBuild action was updated and a trigger was added, and forks skip CodeBuild. These are changes to the upstream repository's own workflows, and the CHANGELOG does not say they affect a user's environment."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "CodeBuild のアクションが更新されてトリガーが追加され、フォークでは CodeBuild がスキップされます。"
  - new: "CodeBuild のアクションが更新されてトリガーが追加され、フォークでは CodeBuild がスキップされます。これらは上流リポジトリ自身のワークフローの変更で、利用者の環境に影響するとは CHANGELOG に書かれていません。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "5ecf481fcbe9f075b4e63dbed2f595212a2ff56ed6c2c58a94384c5c10b7686a"
- `/source_metadata/phase1_1_revision/heuristic_fields/0`: add
  - new: "claims[].aws_impact_class"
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
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C12"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 JA X-11"
- `/summary/en`: change
  - old: "The v0.1.8 CHANGELOG mainly lists agent-driven setup, extension opt-in prompts in the user's conversation language, a security scanners workflow, a trend report PR comment, a CodeBuild update with forks skipping CodeBuild, and a restored PR head branch detection with a changed tag creation process.
  - new: "The v0.1.8 CHANGELOG mainly lists agent-driven setup, extension opt-in prompts in the user's conversation language, a security scanners workflow, a trend report PR comment, a CodeBuild update with forks skipping CodeBuild, the restored detection of the PR head branch, and a changed tag creation pro
- `/title/en`: change
  - old: "AI-DLC v0.1.8: Main technical changes"
  - new: "AI-DLC v0.1.8: Agent-driven setup added"
- `/title/ja`: change
  - old: "AI-DLC v0.1.8: 主な技術的変更"
  - new: "AI-DLC v0.1.8: エージェント駆動のセットアップを追加"
