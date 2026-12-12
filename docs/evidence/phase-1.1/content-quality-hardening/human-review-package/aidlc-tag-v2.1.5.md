# aidlc-tag-v2.1.5 (REVIEW_REQUIRED)

Old record hash: `592fc7672c1e1aeeeb1c0484aab6e1198152897f1da2506dce73632f131ec5c7`
New record hash: `2d43ffc7132f5a63905dbf5753e0ab2e8311596285d8959f977b5cead7c46ee3`
Old approved review digest: `c6facafc54a265500cbe494ce41a216a5db57eba74f835ea8889dff0e47ca4d3`
New review digest: `2d43ffc7132f5a63905dbf5753e0ab2e8311596285d8959f977b5cead7c46ee3`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (24 field changes; full list in candidates/aidlc-tag-v2.1.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/3/basis_i18n/en`: add
  - new: "The CHANGELOG says the 1M window needs Bedrock model access and that the pins now carry [1m]. What happens to an account without that access, and any cost or quota effect, is not stated, so the consequence is an inference."
- `/claims/3/basis_i18n/ja`: add
  - new: "CHANGELOG は、1M ウィンドウには Bedrock のモデルアクセスが必要で、pin に [1m] が付いたと述べている。そのアクセスを持たないアカウントで何が起こるか、またコストやクォータへの影響は書かれていないため、その結果は推論である。"
- `/claims/9/basis_i18n/en`: add
  - new: "The CHANGELOG names re-copying the shell or editing the pins by hand as the two upgrade routes. It does not say what happens to a project that does neither, so this is a reading of that note."
- `/claims/9/basis_i18n/ja`: add
  - new: "CHANGELOG は、アップグレードの 2 つの経路として、シェルの再コピーか、pin の手動編集を挙げている。どちらも行わないプロジェクトがどうなるかは書かれていないため、これはその注記の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "592fc7672c1e1aeeeb1c0484aab6e1198152897f1da2506dce73632f131ec5c7"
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
  - old: "AI-DLC v2.1.5: Main technical changes"
  - new: "AI-DLC v2.1.5: [1m] suffix added to Bedrock model pins"
- `/title/ja`: change
  - old: "AI-DLC v2.1.5: 主な技術的変更"
  - new: "AI-DLC v2.1.5: Bedrock モデル固定に [1m] を追加"
