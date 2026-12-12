# aidlc-release-v2.12.0 (REVIEW_REQUIRED)

Old record hash: `60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff`
New record hash: `5e31cea1c87192f0d8f54e7f6691b15f498b177b36831061c033880e3cf26d96`
Old approved review digest: `5f73615dcdd57eb51713240b08a91a27d357eb850dfc5b139c3477cab263c07f`
New review digest: `5e31cea1c87192f0d8f54e7f6691b15f498b177b36831061c033880e3cf26d96`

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

## Diff (20 field changes; full list in candidates/aidlc-release-v2.12.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/51/basis_i18n/en`: add
  - new: "The cited lines describe tool behavior for scripts and team work. They apply to AWS development only if AI-DLC runs in an AWS project's repositories or pipelines, which is an assumption."
- `/claims/51/basis_i18n/ja`: add
  - new: "引用された行は、スクリプトとチーム作業向けのツールの動作を説明している。これらが AWS 開発に当てはまるのは、AI-DLC が AWS プロジェクトのリポジトリやパイプラインで動いている場合に限られ、それは仮定である。"
- `/claims/52/basis_i18n/en`: add
  - new: "The cited line says a variable set only in `.env` no longer reaches AI-DLC or programs it starts on a copy install; whether any AWS tool is started that way is not stated."
- `/claims/52/basis_i18n/ja`: add
  - new: "引用された行は、`.env` だけに設定された変数が、コピーインストールでは AI-DLC やそれが起動するプログラムに届かなくなったと述べている。そのように起動される AWS ツールがあるかどうかは書かれていない。"
- `/claims/54/basis_i18n/en`: add
  - new: "Restates the described flow of lines 18 to 22 as a typical use. The CHANGELOG does not name a concrete team setup, so this is an inference."
- `/claims/54/basis_i18n/ja`: add
  - new: "18 行目から 22 行目に書かれた流れを、典型的な使い方として言い直したものである。CHANGELOG は具体的なチーム構成を挙げていないため、これは推論である。"
- `/claims/55/basis_i18n/en`: add
  - new: "The Script compatibility section lists the changes by script-visible effect. Using it as a migration checklist is the analyst's reading, not a statement in the source."
- `/claims/55/basis_i18n/ja`: add
  - new: "Script compatibility セクションは、スクリプトから見える影響ごとに変更を列挙している。これを移行チェックリストとして使うのは分析者の解釈であり、ソースの記述ではない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff"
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
