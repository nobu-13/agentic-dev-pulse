# aidlc-release-v2.8.2 (REVIEW_REQUIRED)

Old record hash: `4c4f5ddb78b38946d42bf791154971b33a021ad4d596ea1647b4ddde511891fa`
New record hash: `90f90b8dce395627db20d3d8d1a6027732cc47e67e5bf9bfe6a8114db4585973`
Old approved review digest: `15de75c713d1fb958f07672419deb3e4e6be027a5357d5fd2070fe343172799f`
New review digest: `90f90b8dce395627db20d3d8d1a6027732cc47e67e5bf9bfe6a8114db4585973`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8, R3 JA S-M2): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-EN-C8, R3-JA-S-M2

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (31 field changes; full list in candidates/aidlc-release-v2.8.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/1/text/ja`: change
  - old: "CHANGELOG によると、`aidlc-state.ts unit start|pause|resume` は、エンジンがそのステージをウェーブとして扱う間は実行を拒否する。状態と監査記録は変更されず、拒否時には `unit complete --wave` の使用が案内される。"
  - new: "CHANGELOG によると、`aidlc-state.ts unit start|pause|resume` は、エンジンがそのステージをウェーブ(複数の Unit をまとめて扱う単位。CHANGELOG は定義していない)として扱う間は実行を拒否する。状態と監査記録は変更されず、拒否時には `unit complete --wave` の使用が案内される。"
- `/claims/12/basis`: change
  - old: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is our interpretation."
  - new: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is the interpretation of this analysis."
- `/claims/12/basis_i18n/en`: add
  - new: "Line 6 says a receipt may need one fresh confirmation after upgrading. Reading that as a single step to expect is the interpretation of this analysis."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG の 6 行目は、アップグレード後に receipt が新たに 1 回の確認を必要とする場合があると述べている。これを期待すべき 1 つの手順として読むのは、この分析の解釈である。"
- `/claims/13/basis`: change
  - old: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is our suggestion, not a step in the CHANGELOG."
  - new: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is the suggestion of this analysis, not a step in the CHANGELOG."
- `/claims/13/basis_i18n/en`: add
  - new: "Line 10 states that the version command reports 2.8.2. Using it as a post-upgrade check is the suggestion of this analysis, not a step in the CHANGELOG."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG の 10 行目は、version コマンドが 2.8.2 を報告すると述べている。これをアップグレード後の確認に使うのはこの分析の提案であり、CHANGELOG の手順ではない。"
- `/claims/8/basis_i18n/en`: add
  - new: "The CHANGELOG names no use case. This is a reading of the divider entry (line 11) and the unit refusal entry (line 14)."
- `/claims/8/basis_i18n/ja`: add
  - new: "CHANGELOG はユースケースを挙げていない。これは、divider の項目(CHANGELOG の 11 行目)と unit refusal の項目(CHANGELOG の 14 行目)の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "4c4f5ddb78b38946d42bf791154971b33a021ad4d596ea1647b4ddde511891fa"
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
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-M2"
- `/title/en`: change
  - old: "AI-DLC v2.8.2: Main technical changes"
  - new: "AI-DLC v2.8.2: Summary, review-findings and wave-stage fixes"
- `/title/ja`: change
  - old: "AI-DLC v2.8.2: 主な技術的変更"
  - new: "AI-DLC v2.8.2: 要約、レビュー所見、ウェーブステージの修正"
