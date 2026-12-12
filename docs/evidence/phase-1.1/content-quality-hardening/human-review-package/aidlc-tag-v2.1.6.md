# aidlc-tag-v2.1.6 (REVIEW_REQUIRED)

Old record hash: `fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6`
New record hash: `9508da658539d3cf1bbf0ecc4658d745c87d24ed6fbd924db801658448c9a8ac`
Old approved review digest: `d76965700736b272b9179ae03a96ae7b7db393e2ba046539464b98cc24dfc303`
New review digest: `9508da658539d3cf1bbf0ecc4658d745c87d24ed6fbd924db801658448c9a8ac`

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

## Diff (20 field changes; full list in candidates/aidlc-tag-v2.1.6/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/basis_i18n/en`: add
  - new: "The CHANGELOG states that refusals exit non-zero and leave state untouched. That a given automation script should check for this is our reasoning and is not stated by the source."
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、拒否は 0 以外の終了コードで終了し、状態に手を加えないと述べている。特定の自動化スクリプトがこれを確認すべきというのは私たちの推論であり、ソースには書かれていない。"
- `/claims/21/basis_i18n/en`: add
  - new: "Each path is stated in the CHANGELOG as skipping the gate. Calling them deliberate and the advice about interactive environments are our judgment and are not stated by the source."
- `/claims/21/basis_i18n/ja`: add
  - new: "それぞれの経路は、CHANGELOG でゲートを省略するものとして述べられている。それらを意図的と呼ぶことや、対話的な環境についての助言は私たちの判断であり、ソースには書かれていない。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG lines describe the gate, the Kiro hooks and the CI bypass without naming an AWS service. The link to AWS development is an assumption about how AI-DLC is used."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG の行は、ゲート、Kiro フック、CI 回避を説明しており、AWS サービスは挙げていない。AWS 開発との結び付きは、AI-DLC がどう使われるかについての仮定である。"
- `/claims/7/basis_i18n/en`: add
  - new: "Follows from the stated motivation (a fabricated approval in an un-ended turn) and the new gate rule. The pre-deployment checkpoint is an illustration and is not stated by the source."
- `/claims/7/basis_i18n/ja`: add
  - new: "述べられている動機(終了していないターンでの偽造された承認)と、新しいゲートのルールから導かれる。デプロイ前チェックポイントは例示であり、ソースには書かれていない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6"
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
