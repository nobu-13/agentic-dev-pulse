# aidlc-release-v2.11.3 (REVIEW_REQUIRED)

Old record hash: `af773171f00a779034dafab6fa0e799a7e70e353f6138b0c16e285ff007775f2`
New record hash: `10cdb297af52244a29777e7bea24328c6199e737daf78d92d8a07f678d5f4410`
Old approved review digest: `4b77d322e9294e2f61af6d31a12d256bfd6f783f4652885cded787f8bac0c820`
New review digest: `10cdb297af52244a29777e7bea24328c6199e737daf78d92d8a07f678d5f4410`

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
- Human review of the round 1 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (24 field changes; full list in candidates/aidlc-release-v2.11.3/diff.json)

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
  - new: "independent-review-round-1"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.11.3: Main technical changes"
  - new: "AI-DLC v2.11.3: Native aidlc rebuilt with Bun 1.4.4 for CVE-2026-111497"
- `/title/ja`: change
  - old: "AI-DLC v2.11.3: 主な技術的変更"
  - new: "AI-DLC v2.11.3: CVE-2026-111497 対応でネイティブ aidlc を Bun 1.4.4 で再ビルド"
