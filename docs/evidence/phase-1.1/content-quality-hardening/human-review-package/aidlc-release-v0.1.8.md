# aidlc-release-v0.1.8 (REVIEW_REQUIRED)

Old record hash: `5ecf481fcbe9f075b4e63dbed2f595212a2ff56ed6c2c58a94384c5c10b7686a`
New record hash: `00a397721fe7fd3d870f1fd27802d73cf1cf1bd058f24528a74db07a7e06275a`
Old approved review digest: `68237148faab992dac11746fc2718ad26f5c3f65a3a0079c0af4fc65fd9e3b23`
New review digest: `00a397721fe7fd3d870f1fd27802d73cf1cf1bd058f24528a74db07a7e06275a`

Classification: renderer_fix, common_content, language_field_fix, claim_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (22 field changes; full list in candidates/aidlc-release-v0.1.8/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/basis_i18n/en`: add
  - new: "The entry says manual steps are dropped (#109); what a user must do is not stated, so this is a suggested check."
- `/claims/11/basis_i18n/ja`: add
  - new: "この項目は手動手順が削除されたと述べている(#109)。ユーザーが何をすべきかは書かれていないため、これは推奨される確認である。"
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
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
