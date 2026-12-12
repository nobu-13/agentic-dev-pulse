# aidlc-release-v2.7.0 (REVIEW_REQUIRED)

Old record hash: `2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee`
New record hash: `c27ca0b21266e4a123b9a9da6518085390ebbc6e99c58dd3a2b0e3def9e7efce`
Old approved review digest: `d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0`
New review digest: `c27ca0b21266e4a123b9a9da6518085390ebbc6e99c58dd3a2b0e3def9e7efce`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L4): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (27 field changes; full list in candidates/aidlc-release-v2.7.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "The changelog states the unattended-driver and exit 1 rules in general terms for AI-DLC. Applying them to CI or scheduled jobs for AWS applications is the Integration agent's reasoning from both agents' similar inferences, not a statement of the source."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、無人ドライバーと exit 1 のルールを AI-DLC 全般について述べている。これを AWS アプリケーションの CI や定期ジョブに当てはめるのは、この分析による推論であり、ソースの記述ではない。"
- `/claims/12/basis_i18n/en`: add
  - new: "The changelog states that team-owned Units can converge through a pinned human-gated merge. The team-split scenario is a reading of that statement shared by both agents."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、チームが所有する Unit が、pin された人手ゲート付きのマージを通じて収束できると述べている。チームを分割するシナリオは、この記述についてのこの分析の解釈である。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "2.7.0 is a roll-up of 2.6.x with no runtime change from 2.6.124. Updating means replacing the whole `dist/<harness>/` tree and running `/aidlc plugin sync` for each installed plugin."
  - new: "2.7.0 is a roll-up of 2.6.x with no runtime change from 2.6.124. Updating means replacing the whole `dist/<harness>/` tree in one operation while nothing else is running, and running `/aidlc plugin sync` for each installed plugin."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "2.7.0 は 2.6.x 系のロールアップで、2.6.124 からランタイム動作は変わらない。更新は `dist/<harness>/` 全体の入れ替えと、導入済み各プラグインの `/aidlc plugin sync` で行う。"
  - new: "2.7.0 は 2.6.x 系のロールアップで、2.6.124 からランタイム動作は変わらない。更新は `dist/<harness>/` 全体を、他の操作が動いていない状態で一回の操作として入れ替えることと、導入済み各プラグインの `/aidlc plugin sync` で行う。"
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
  - new: "EN O-L4"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "EN O-L1 title"
- `/title/en`: change
  - old: "AI-DLC v2.7.0: Main technical changes"
  - new: "AI-DLC v2.7.0: Roll-up of 2.6.x, no runtime change from 2.6.124"
- `/title/ja`: change
  - old: "AI-DLC v2.7.0: 主な技術的変更"
  - new: "AI-DLC v2.7.0: 2.6.x のロールアップ、2.6.124 からランタイム変更なし"
