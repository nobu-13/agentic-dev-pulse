# aidlc-tag-v2.1.2 (REVIEW_REQUIRED)

Old record hash: `4b084cd7951142f75ced995746b2a961c7bdfaed9b1a81a00afa47f1e3e4629f`
New record hash: `a12897968edf6d64fffee556b5d690eed2907639e21bea75c7bedf927474f6e3`
Old approved review digest: `9040444be67fe9365f2ef45d9797ce6b21c9457570993534f3267279f433ed6a`
New review digest: `a12897968edf6d64fffee556b5d690eed2907639e21bea75c7bedf927474f6e3`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (18 field changes; full list in candidates/aidlc-tag-v2.1.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/15/basis_i18n/en`: add
  - new: "Reasoned from the new early-approval error and the new optional directive field. The CHANGELOG does not say whether any external automation or parser exists."
- `/claims/15/basis_i18n/ja`: add
  - new: "新しい早期承認エラーと、新しい任意のディレクティブフィールドから推論したものである。外部の自動化やパーサーが存在するかどうかは、CHANGELOG に書かれていない。"
- `/claims/5/basis_i18n/en`: add
  - new: "The CHANGELOG lists infrastructure-design among the stages that now iterate over every unit. It does not mention AWS, so the AWS link is an assumption."
- `/claims/5/basis_i18n/ja`: add
  - new: "CHANGELOG は、infrastructure-design を、すべての unit を順に処理するようになったステージの 1 つとして挙げている。AWS には言及していないため、AWS との結び付きは仮定である。"
- `/claims/7/basis_i18n/en`: add
  - new: "Derived from the fix for issue #368, where only the first unit received artifacts."
- `/claims/7/basis_i18n/ja`: add
  - new: "最初の unit だけがアーティファクトを受け取っていた issue #368 の修正から導いたものである。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "4b084cd7951142f75ced995746b2a961c7bdfaed9b1a81a00afa47f1e3e4629f"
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
