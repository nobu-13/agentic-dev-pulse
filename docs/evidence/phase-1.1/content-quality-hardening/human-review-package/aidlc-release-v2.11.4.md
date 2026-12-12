# aidlc-release-v2.11.4 (REVIEW_REQUIRED)

Old record hash: `9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b`
New record hash: `dc912a68e038beaa3485ec709a4b2570eb4fa9e23469953eebb88784fb0da39b`
Old approved review digest: `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b`
New review digest: `dc912a68e038beaa3485ec709a4b2570eb4fa9e23469953eebb88784fb0da39b`

Classification: renderer_fix, common_content, language_field_fix, claim_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 1 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 1 machine-drafted Japanese basis translation(s) (not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (16 field changes; full list in candidates/aidlc-release-v2.11.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/68/aws_impact_class`: add
  - new: "AWS_DEVELOPER_CONTEXT"
- `/claims/69/basis_i18n/en`: add
  - new: "The changelog states the stage count change and the code plan approval for the `infra` plan and names CDK output; it does not describe AWS-specific pipelines, so applying it to an AWS pipeline is the analyst's inference."
- `/claims/69/basis_i18n/ja`: add
  - new: "CHANGELOG は `infra` プランのステージ数の変更とコードプランの承認を述べ、CDK 出力を挙げている。AWS 固有のパイプラインには言及していないため、AWS パイプラインに当てはめるのは分析者の推論である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b"
- `/source_metadata/phase1_1_revision/heuristic_fields/0`: add
  - new: "claims[].aws_impact_class"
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
