# aidlc-tag-v2.2.0 (REVIEW_REQUIRED)

Old record hash: `fc2718d30c84c512f30b5eea491d6c8886cf632c5a51f558ecc85fa637a8d76e`
New record hash: `eec9f011e7ba1ebffac7adfb1bbacca60110bf44bafbd8e656ff644f34824a21`
Old approved review digest: `67f4ae66a187433f3c2f7162a4f7804a1246310e1011b4cdb02c6775b1bb2e51`
New review digest: `eec9f011e7ba1ebffac7adfb1bbacca60110bf44bafbd8e656ff644f34824a21`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 8 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 8 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (28 field changes; full list in candidates/aidlc-tag-v2.2.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/12/basis_i18n/en`: add
  - new: "The CHANGELOG states the grant is unscoped and wider than the CLI sandbox. Applying that to AWS workspaces is the AI's reasoning; the source names no AWS service."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。これを AWS ワークスペースに当てはめるのは AI の推論であり、ソースは AWS サービスを挙げていない。"
- `/claims/13/basis_i18n/en`: add
  - new: "The CHANGELOG describes the composer, the per-SKIP rationale, the approval gate and the scan-report option. The lines contain no AWS-specific term, so the link to AWS work is the AI's inference."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG は、composer、SKIP ごとの理由、承認ゲート、スキャンレポートのオプションを説明している。これらの行には AWS 固有の語はなく、AWS 作業との結び付きは AI の推論である。"
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG says the confirm names the matched scope; checking it against your intent is a recommended practice and is not stated by the source."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、確認がマッチしたスコープを示すと述べている。それを自分の意図と照らし合わせることは推奨される実践であり、ソースには書かれていない。"
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG says the composer proposes the grid with a per-SKIP rationale and authors it after approval; reading the rationale before approving is a recommended practice, not a stated requirement."
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、composer が SKIP ごとの理由を付けたグリッドを提案し、承認後に作成すると述べている。承認前に理由を読むことは推奨される実践であり、記載された要件ではない。"
- `/claims/23/basis_i18n/en`: add
  - new: "The CHANGELOG says a maintainer compile still drops a composed grid entry and that the composer is told never to run it. The advice to maintainers is the AI's reading, not a statement of the source."
- `/claims/23/basis_i18n/ja`: add
  - new: "CHANGELOG は、メンテナーによるコンパイルが composed グリッドのエントリを引き続き削除すること、composer はそれを実行しないよう指示されていることを述べている。メンテナーへの助言は AI の解釈であり、ソースの記述ではない。"
- `/claims/33/basis_i18n/en`: add
  - new: "The CHANGELOG states that the old default confirm is gone and that routing changed. Whether any user procedure depends on it is not stated, so the consequence is the AI's consideration."
- `/claims/33/basis_i18n/ja`: add
  - new: "CHANGELOG は、以前のデフォルト確認がなくなり、ルーティングが変わったと述べている。ユーザーの手順がそれに依存しているかどうかは書かれていないため、その結果は AI の検討事項である。"
- `/claims/35/basis_i18n/en`: add
  - new: "The CHANGELOG states the new event and the count. Whether any consumer hard-codes the list is not in the sources, so this is the AI's consideration."
- `/claims/35/basis_i18n/ja`: add
  - new: "CHANGELOG は、新しいイベントとその数を述べている。その一覧をハードコードしている利用側があるかどうかはソースにないため、これは AI の検討事項である。"
- `/claims/39/basis_i18n/en`: add
  - new: "The CHANGELOG says the grant is unscoped and wider than the CLI sandbox. The recommendation to review is the AI's consideration, not a statement of the source."
- `/claims/39/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。確認を勧めることは AI の検討事項であり、ソースの記述ではない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fc2718d30c84c512f30b5eea491d6c8886cf632c5a51f558ecc85fa637a8d76e"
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
