# aidlc-tag-v2.2.0 (REVIEW_REQUIRED)

Old record hash: `fc2718d30c84c512f30b5eea491d6c8886cf632c5a51f558ecc85fa637a8d76e`
New record hash: `0523f2ba3c9645365a01fbbacd5b1a72b1d452052d5875f920fb4f680b2c403c`
Old approved review digest: `67f4ae66a187433f3c2f7162a4f7804a1246310e1011b4cdb02c6775b1bb2e51`
New review digest: `0523f2ba3c9645365a01fbbacd5b1a72b1d452052d5875f920fb4f680b2c403c`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 8 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, R1-JA-P-07

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 8 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (42 field changes; full list in candidates/aidlc-tag-v2.2.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/12/basis_i18n/en`: add
  - new: "The CHANGELOG states the grant is unscoped and wider than the CLI sandbox. Applying that to AWS workspaces is the AI's reasoning; the source names no AWS service."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。これを AWS ワークスペースに当てはめるのは この分析の推論であり、ソースは AWS サービスを挙げていない。"
- `/claims/13/basis_i18n/en`: add
  - new: "The CHANGELOG describes the composer, the per-SKIP rationale, the approval gate and the scan-report option. The lines contain no AWS-specific term, so the link to AWS work is the AI's inference."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG は、composer、SKIP ごとの理由、承認ゲート、スキャンレポートのオプションを説明している。これらの行には AWS 固有の語はなく、AWS 作業との結び付きは この分析の推論である。"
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
  - new: "CHANGELOG は、メンテナーによるコンパイルが composed グリッドのエントリを引き続き削除すること、composer はそれを実行しないよう指示されていることを述べている。メンテナーへの助言は この分析の解釈であり、ソースの記述ではない。"
- `/claims/30/text/en`: change
  - old: "This cut does NOT declare GA. The roadmap's 2.2.0 and 2.3.0 assignments swap: adaptive workflows ships now as 2.2.0, while reviewer-as-verifier moves to 2.3.0 and carries the Full GA declaration."
  - new: "This release does NOT declare general availability (GA). The roadmap's 2.2.0 and 2.3.0 assignments swap: adaptive workflows ships now as 2.2.0, while reviewer-as-verifier moves to 2.3.0 and carries the Full GA declaration."
- `/claims/30/text/ja`: change
  - old: "このカットは GA を宣言しない。ロードマップの 2.2.0 と 2.3.0 の割り当ては入れ替わり、adaptive workflows が 2.2.0 として今回出荷され、reviewer-as-verifier は 2.3.0 に移って Full GA 宣言を伴う。"
  - new: "このリリースは GA(一般提供)を宣言しない。ロードマップの 2.2.0 と 2.3.0 の割り当ては入れ替わり、adaptive workflows が 2.2.0 として今回出荷され、reviewer-as-verifier は 2.3.0 に移って Full GA 宣言を伴う。"
- `/claims/33/basis_i18n/en`: add
  - new: "The CHANGELOG states that the old default confirm is gone and that routing changed. Whether any user procedure depends on it is not stated, so the consequence is the AI's consideration."
- `/claims/33/basis_i18n/ja`: add
  - new: "CHANGELOG は、以前のデフォルト確認がなくなり、ルーティングが変わったと述べている。ユーザーの手順がそれに依存しているかどうかは書かれていないため、その結果は この分析の検討事項である。"
- `/claims/35/basis_i18n/en`: add
  - new: "The CHANGELOG states the new event and the count. Whether any consumer hard-codes the list is not in the sources, so this is the AI's consideration."
- `/claims/35/basis_i18n/ja`: add
  - new: "CHANGELOG は、新しいイベントとその数を述べている。その一覧をハードコードしている利用側があるかどうかはソースにないため、これは この分析の検討事項である。"
- `/claims/39/basis_i18n/en`: add
  - new: "The CHANGELOG says the grant is unscoped and wider than the CLI sandbox. The recommendation to review is the AI's consideration, not a statement of the source."
- `/claims/39/basis_i18n/ja`: add
  - new: "CHANGELOG は、その権限付与にスコープがなく、CLI サンドボックスより広いと述べている。確認を勧めることは この分析の検討事項であり、ソースの記述ではない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "A maintainer `compile` still drops composed grid entries, and this cut does NOT declare GA, which moves to 2.3.0."
  - new: "A maintainer `compile` still drops composed grid entries, and this release does NOT declare general availability (GA), which moves to 2.3.0."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "メンテナーの `compile` は合成グリッドのエントリを今も削除し、このカットは GA を宣言しない。GA は 2.3.0 に移る。"
  - new: "メンテナーの `compile` は合成グリッドのエントリを今も削除し、このリリースは GA(一般提供)を宣言しない。GA は 2.3.0 に移る。"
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
  - new: "EN O-L6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-07"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.2.0: Main technical changes"
  - new: "AI-DLC v2.2.0: Adaptive Workflows composer added"
- `/title/ja`: change
  - old: "AI-DLC v2.2.0: 主な技術的変更"
  - new: "AI-DLC v2.2.0: Adaptive Workflows のコンポーザーを追加"
