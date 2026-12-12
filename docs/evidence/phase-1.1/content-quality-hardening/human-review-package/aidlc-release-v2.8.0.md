# aidlc-release-v2.8.0 (REVIEW_REQUIRED)

Old record hash: `8985de878105e006c090ee7f77db177f81bd844718b7ec90027f55f8951d8e32`
New record hash: `d3e20bb6ff035832318ee55ab1e110a6a7275229c34d8cf0732d57104400b128`
Old approved review digest: `488d63fb87661d4290e60691572af3890918f159125c120d9b60d90fde8c46c6`
New review digest: `d3e20bb6ff035832318ee55ab1e110a6a7275229c34d8cf0732d57104400b128`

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

## Diff (18 field changes; full list in candidates/aidlc-release-v2.8.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG states only the hook behavior. It does not call the fix a security change or describe who the approver is, so the recommendation to check is a reasoned consideration, not a source statement."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG はフックの動作のみを述べている。この修正をセキュリティ変更と呼んでおらず、承認者が誰かも説明していないため、確認の推奨は推論に基づく検討事項であり、ソースの記述ではない。"
- `/claims/4/basis_i18n/en`: add
  - new: "The CHANGELOG lines name no AWS service. They state that the only breaking item for CI and scripts is the new version and asset name. Whether a given AWS pipeline pins either is not stated, so this is a reasoned consideration and not a source statement."
- `/claims/4/basis_i18n/ja`: add
  - new: "CHANGELOG の行は AWS サービスを挙げていない。CI とスクリプトにとって唯一の破壊的項目は、新しいバージョン名とアセット名であると述べている。特定の AWS パイプラインがそのどちらかを固定しているかは書かれていないため、これはソースの記述ではなく、推論に基づく検討事項である。"
- `/claims/5/basis_i18n/en`: add
  - new: "The CHANGELOG states that runtime behavior is unchanged from 2.7.2 and that 2.7.2 records need no migration, so the move is a version alignment. It describes no usage scenarios, and team preferences are not in the source."
- `/claims/5/basis_i18n/ja`: add
  - new: "CHANGELOG は、ランタイムの動作は 2.7.2 から変わらず、2.7.2 の記録に移行は不要であると述べている。そのため、この移行はバージョンを揃えるものである。使用シナリオは説明されておらず、チームの好みはソースにない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "8985de878105e006c090ee7f77db177f81bd844718b7ec90027f55f8951d8e32"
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
