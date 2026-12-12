# aidlc-release-v1.0.1 (REVIEW_REQUIRED)

Old record hash: `ab316680e02463f3d82f898c52243ffcded6d1ca49dc019653dda1de177382d6`
New record hash: `5a8f9dac4a434d1ba23b873939033140d302c6496082c237b1c3d29eb1b1cd5d`
Old approved review digest: `90d673b3ae1d75d0dc2174258bdb5096a9a7458295dd04586b03afe3d3251feb`
New review digest: `5a8f9dac4a434d1ba23b873939033140d302c6496082c237b1c3d29eb1b1cd5d`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 1 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C4): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R5-EN-C4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 1 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (29 field changes; full list in candidates/aidlc-release-v1.0.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/5/basis_i18n/en`: add
  - new: "The entry adds Codex to a setup index, so a reader choosing Codex as a platform is the likely audience. The line itself does not name any audience."
- `/claims/5/basis_i18n/ja`: add
  - new: "この項目はセットアップ索引に Codex を追加している。そのため、プラットフォームとして Codex を選ぶ読者が想定される対象である。行自体は対象読者を挙げていない。"
- `/claims/6/basis`: add
  - new: "Two short lines that name no breaking change do not show that nothing breaks. The compatibility section of this page says compatibility cannot be determined from the sources."
- `/claims/6/basis_i18n/en`: add
  - new: "Two short lines that name no breaking change do not show that nothing breaks. The compatibility section of this page says compatibility cannot be determined from the sources."
- `/claims/6/basis_i18n/ja`: add
  - new: "破壊的変更を挙げていない短い 2 行だけでは、何も壊れないことは示せません。このページの互換性の項は、互換性が情報源から判断できないとしています。"
- `/claims/6/kind`: change
  - old: "FACT"
  - new: "INFERENCE"
- `/claims/6/text/en`: change
  - old: "Neither of the 2 lines describes a change that breaks existing use. Both are written as additions."
  - new: "Neither of the 2 lines describes a change that breaks existing use; both are written as additions. This is a reading of what the two lines say, not a statement that nothing breaks."
- `/claims/6/text/ja`: change
  - old: "この 2 件の行には、既存の利用を壊す変更であるという記述はありません。どちらも追加として書かれています。"
  - new: "この 2 件の行には、既存の利用を壊す変更であるという記述はなく、どちらも追加として書かれています。これは 2 件の記述の読み取りであり、何も壊れないという記述ではありません。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "ab316680e02463f3d82f898c52243ffcded6d1ca49dc019653dda1de177382d6"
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
  - new: "R5 EN C4"
- `/title/en`: change
  - old: "AI-DLC v1.0.1: Main technical changes"
  - new: "AI-DLC v1.0.1: AIDLC Code Reviewer tool added"
- `/title/ja`: change
  - old: "AI-DLC v1.0.1: 主な技術的変更"
  - new: "AI-DLC v1.0.1: AIDLC Code Reviewer ツールを追加"
