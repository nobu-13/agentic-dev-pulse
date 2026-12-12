# aidlc-release-v2.11.3 (REVIEW_REQUIRED)

Old record hash: `af773171f00a779034dafab6fa0e799a7e70e353f6138b0c16e285ff007775f2`
New record hash: `468dc4cd35b1dbb605ef6f1fd3794d03c3a791770f8d9b4c00fd8502780745f8`
Old approved review digest: `4b77d322e9294e2f61af6d31a12d256bfd6f783f4652885cded787f8bac0c820`
New review digest: `468dc4cd35b1dbb605ef6f1fd3794d03c3a791770f8d9b4c00fd8502780745f8`

Classification: renderer_fix, common_content, language_field_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (16 field changes; full list in candidates/aidlc-release-v2.11.3/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/40/basis_i18n/en`: add
  - new: "The CHANGELOG states the behavior for unattended runs and CI jobs in general and names no AWS service. Whether a given AWS pipeline depends on it is an assumption about that pipeline."
- `/claims/40/basis_i18n/ja`: add
  - new: "CHANGELOG は、無人実行や CI ジョブ全般の動作を述べており、AWS サービスは挙げていない。特定の AWS パイプラインがそれに依存しているかどうかは、そのパイプラインについての仮定である。"
- `/claims/41/basis_i18n/en`: add
  - new: "The collector condition is stated in the CHANGELOG for any plain HTTP collector. That the collector runs on AWS is an assumption of this analysis."
- `/claims/41/basis_i18n/ja`: add
  - new: "CHANGELOG は、プレーンな HTTP コレクター全般についてコレクターの条件を述べている。そのコレクターが AWS 上で動くというのは、この分析の仮定である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "af773171f00a779034dafab6fa0e799a7e70e353f6138b0c16e285ff007775f2"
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
