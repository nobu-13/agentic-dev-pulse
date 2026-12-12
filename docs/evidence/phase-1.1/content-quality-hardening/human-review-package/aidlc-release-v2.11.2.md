# aidlc-release-v2.11.2 (REVIEW_REQUIRED)

Old record hash: `1d542d2fe61dcafcf5f42d554fc2af43d607cbf3f3aec488e6173b45a4cd3493`
New record hash: `0167643d1c238eae07cf1ba28888d9729f95136992acede02d4217e16b0f0bd5`
Old approved review digest: `dd7425cc4850bc74bee154ad43d94c2c81eec544fd16d53af408a73233424bd5`
New review digest: `0167643d1c238eae07cf1ba28888d9729f95136992acede02d4217e16b0f0bd5`

Classification: renderer_fix, common_content, language_field_fix, title_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (28 field changes; full list in candidates/aidlc-release-v2.11.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/54/basis_i18n/en`: add
  - new: "The CHANGELOG states the script changes for any script or CI job without naming a CI product. Applying them to AWS pipelines is a reasoning step; no AWS environment was used."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI 製品名を挙げずに、あらゆるスクリプトや CI ジョブ向けのスクリプト変更を述べている。これを AWS パイプラインに当てはめるのは推論の段階であり、AWS 環境は使用していない。"
- `/claims/56/basis_i18n/en`: add
  - new: "The CHANGELOG lists each harness fix separately and does not say that approval behavior is now the same across tools; the cross-tool reading is the author's inference and no tool was run. That some per-tool differences remain follows from the fixes being listed per harness."
- `/claims/56/basis_i18n/ja`: add
  - new: "CHANGELOG はハーネスごとの修正を個別に列挙しており、承認の動作がツール間で同じになったとは述べていない。ツール間で同じとする読み方はこの分析の推論であり、どのツールも実行していない。ツールごとの差異が残るという点は、修正がハーネスごとに列挙されていることから導かれる。"
- `/claims/57/basis_i18n/en`: add
  - new: "Follows from the stated change that the Bedrock answer goes to the git-ignored `.claude/settings.local.json` and that a teammate never inherits the profile. Nothing was run."
- `/claims/57/basis_i18n/ja`: add
  - new: "Bedrock の回答が git 管理対象外の `.claude/settings.local.json` に書かれ、チームメンバーがそのプロファイルを継承しないという記述から導かれる。何も実行していない。"
- `/claims/58/basis_i18n/en`: add
  - new: "Combines the entry that Reverse Engineering now reaches its gate in many-repository workspaces with the entry that add-repo works at any stage. The combination is the integration reading; no workspace was run."
- `/claims/58/basis_i18n/ja`: add
  - new: "Reverse Engineering が多数のリポジトリを持つワークスペースでもゲートに到達するようになった項目と、add-repo がどの段階でも動作する項目を組み合わせたものである。この組み合わせはこの分析の解釈であり、ワークスペースは実行していない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "1d542d2fe61dcafcf5f42d554fc2af43d607cbf3f3aec488e6173b45a4cd3493"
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
  - old: "AI-DLC v2.11.2: Main technical changes"
  - new: "AI-DLC v2.11.2: Script-breaking changes in config, unattended turns and Bedrock settings"
- `/title/ja`: change
  - old: "AI-DLC v2.11.2: 主な技術的変更"
  - new: "AI-DLC v2.11.2: config、無人実行のターン、Bedrock 設定でスクリプトを壊す変更"
