# aidlc-tag-v2.1.1 (REVIEW_REQUIRED)

Old record hash: `c8726fd220999bc0d3650ba05db15f7fa3d57e4bc72d96f8bb37abbb2b652802`
New record hash: `1c884e0098b7c45b70bceab6baf733664936cbe5e7e79ac07b0b94dd6eca9583`
Old approved review digest: `1c74c4a14ea979b981bac23053dbde300cca28186e55101c72ae83dc0bf6ff66`
New review digest: `1c884e0098b7c45b70bceab6baf733664936cbe5e7e79ac07b0b94dd6eca9583`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (26 field changes; full list in candidates/aidlc-tag-v2.1.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "The CHANGELOG says the number and name of a seeded stage are assigned automatically. Reviewing the regenerated JSON afterwards is a reasonable precaution that the CHANGELOG does not state."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、シードされたステージの番号と名前は自動で割り当てられると述べている。その後に再生成された JSON を確認するのは妥当な予防措置だが、CHANGELOG には書かれていない。"
- `/claims/11/basis_i18n/en`: add
  - new: "Deduced from the stated unchanged exit code: a check that looks only at the doctor exit code cannot see an advisory row. The CHANGELOG does not mention CI use."
- `/claims/11/basis_i18n/ja`: add
  - new: "終了コードが変わらないという記述から導いたものである。doctor の終了コードだけを見るチェックは、advisory の行を検出できない。CHANGELOG は CI での使用に言及していない。"
- `/claims/5/basis_i18n/en`: add
  - new: "Reasoned from the described fix for custom stages. The example of an internal approval or verification step is an illustration, not stated in the CHANGELOG, and nothing was executed."
- `/claims/5/basis_i18n/ja`: add
  - new: "カスタムステージに対する修正の説明から推論したものである。内部の承認や検証ステップという例は説明のための例示であり、CHANGELOG には書かれておらず、何も実行していない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "c8726fd220999bc0d3650ba05db15f7fa3d57e4bc72d96f8bb37abbb2b652802"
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
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.1.1: Main technical changes"
  - new: "AI-DLC v2.1.1: Custom stages no longer silently skipped"
- `/title/ja`: change
  - old: "AI-DLC v2.1.1: 主な技術的変更"
  - new: "AI-DLC v2.1.1: カスタムステージが無言でスキップされなくなった"
