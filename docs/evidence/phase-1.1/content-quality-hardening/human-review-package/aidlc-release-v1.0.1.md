# aidlc-release-v1.0.1 (REVIEW_REQUIRED)

Old record hash: `ab316680e02463f3d82f898c52243ffcded6d1ca49dc019653dda1de177382d6`
New record hash: `f03d4837328538279c3c14cd8686ffdc2c72c8be77397f003f1fa0ac4b5ca57f`
Old approved review digest: `90d673b3ae1d75d0dc2174258bdb5096a9a7458295dd04586b03afe3d3251feb`
New review digest: `f03d4837328538279c3c14cd8686ffdc2c72c8be77397f003f1fa0ac4b5ca57f`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 1 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 1 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (14 field changes; full list in candidates/aidlc-release-v1.0.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/5/basis_i18n/en`: add
  - new: "The entry adds Codex to a setup index, so a reader choosing Codex as a platform is the likely audience. The line itself does not name any audience."
- `/claims/5/basis_i18n/ja`: add
  - new: "この項目はセットアップ索引に Codex を追加している。そのため、プラットフォームとして Codex を選ぶ読者が想定される対象である。行自体は対象読者を挙げていない。"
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
- `/source_metadata/phase1_1_revision/reanalysis_run`: add
  - new: false
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
