# aidlc-tag-v2.3.0 (REVIEW_REQUIRED)

Old record hash: `8b39c00b7c1daad400e3a271484813f0c0d76643acefa87e8977e8a97b8ecfab`
New record hash: `7dde71536ffc569c55353b3f2caf04d2f45e182d319f79ef5445c79b220320ec`
Old approved review digest: `8299d1b744603b0380b44a5238b4a31678440a2830d80afd360ee87d30725704`
New review digest: `7dde71536ffc569c55353b3f2caf04d2f45e182d319f79ef5445c79b220320ec`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (20 field changes; full list in candidates/aidlc-tag-v2.3.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "The CHANGELOG states that the hook skips with exit 0 when bun is absent. That the plugin is then not merged, and that this may go unnoticed, follows from the skip and is not stated."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、bun がない場合、フックが exit 0 でスキップすると述べている。その場合にプラグインがマージされず、それに気付かない可能性があることは、このスキップから導かれるが、書かれてはいない。"
- `/claims/20/basis_i18n/en`: add
  - new: "Inferred from the stated splicing of prose fragments into stage bodies together with the absence of an AIDLC trust layer. The CHANGELOG gives no review guidance."
- `/claims/20/basis_i18n/ja`: add
  - new: "ステージ本体に文章の断片が差し込まれることと、AIDLC の信頼レイヤーがないことから推論したものである。CHANGELOG はレビューの指針を示していない。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG lists kiro and kiro-ide among the emitted projections, says core stays byte-identical without an active plugin, and describes a byte-parity --check for dist/plugins/. It names no AWS service, so the link to AWS work is the analyst's inference."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG は、出力されるプロジェクションに kiro と kiro-ide が含まれること、アクティブなプラグインがなければ core はバイト単位で同一のままであること、dist/plugins/ に対するバイト一致の --check を述べている。AWS サービスは挙げていないため、AWS 作業との結び付きは分析者の推論である。"
- `/claims/7/basis_i18n/en`: add
  - new: "Inferred from the described seam (new stages plus additive contributions to core stages) and from the test-pro reference plugin. The CHANGELOG line does not state use cases or that test-pro is meant as an authoring example."
- `/claims/7/basis_i18n/ja`: add
  - new: "説明されている接合部(新しいステージと、core ステージへの追加的な寄与)と、test-pro リファレンスプラグインから推論したものである。CHANGELOG の行は、ユースケースや、test-pro が作成例を意図していることを述べていない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "8b39c00b7c1daad400e3a271484813f0c0d76643acefa87e8977e8a97b8ecfab"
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
