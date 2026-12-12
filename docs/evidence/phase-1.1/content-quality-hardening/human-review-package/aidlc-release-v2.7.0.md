# aidlc-release-v2.7.0 (REVIEW_REQUIRED)

Old record hash: `2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee`
New record hash: `37c4788ac9e4943054d0a98c86ac635dbece61fb8adab09bba8ee26b7a840966`
Old approved review digest: `d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0`
New review digest: `37c4788ac9e4943054d0a98c86ac635dbece61fb8adab09bba8ee26b7a840966`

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

## Diff (16 field changes; full list in candidates/aidlc-release-v2.7.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "The changelog states the unattended-driver and exit 1 rules in general terms for AI-DLC. Applying them to CI or scheduled jobs for AWS applications is the Integration agent's reasoning from both agents' similar inferences, not a statement of the source."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、無人ドライバーと exit 1 のルールを AI-DLC 全般について述べている。これを AWS アプリケーションの CI や定期ジョブに当てはめるのは、両エージェントの似た推論に基づく統合エージェントの推論であり、ソースの記述ではない。"
- `/claims/12/basis_i18n/en`: add
  - new: "The changelog states that team-owned Units can converge through a pinned human-gated merge. The team-split scenario is a reading of that statement shared by both agents."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、チームが所有する Unit が、pin された人手ゲート付きのマージを通じて収束できると述べている。チームを分割するシナリオは、両エージェントが共有するこの記述の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee"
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
