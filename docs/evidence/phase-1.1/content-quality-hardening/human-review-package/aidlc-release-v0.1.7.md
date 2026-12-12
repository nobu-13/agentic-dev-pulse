# aidlc-release-v0.1.7 (REVIEW_REQUIRED)

Old record hash: `e835f5def162f723771039415ecfe28c82e50bc2e54b623673366238cab842ba`
New record hash: `199b703b415e4b3573397fc726b639fb02dc97b9e0f8918339879489ef120418`
Old approved review digest: `64cf5ed2e585f57b9c38a0998fe6a39bb8ea1abe80ccaf6cbc86378774381290`
New review digest: `199b703b415e4b3573397fc726b639fb02dc97b9e0f8918339879489ef120418`

Classification: renderer_fix, common_content, language_field_fix, claim_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 6 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 6 machine-drafted Japanese basis translation(s) (not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (26 field changes; full list in candidates/aidlc-release-v0.1.7/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/13/aws_impact_class`: add
  - new: "UPSTREAM_REPO_CI_CD"
- `/claims/15/basis_i18n/en`: add
  - new: "The lines state that a local CodeBuild guide and --local-run-dir support were added. They do not describe what the option does, so a local check before opening a PR is a consideration, not a stated use."
- `/claims/15/basis_i18n/ja`: add
  - new: "これらの行には、ローカルの CodeBuild ガイドと --local-run-dir のサポートが追加されたと書かれている。このオプションが何をするかは書かれていないため、PR を開く前のローカル確認は、記載された用途ではなく検討事項である。"
- `/claims/16/basis_i18n/en`: add
  - new: "The CHANGELOG states the removal. Whether any process reads the artifact is not stated."
- `/claims/16/basis_i18n/ja`: add
  - new: "CHANGELOG は削除を述べている。このアーティファクトを読むプロセスがあるかどうかは書かれていない。"
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG states the removal of the limit. Whether downstream settings depend on it is not stated."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は上限の削除を述べている。下流の設定がそれに依存しているかどうかは書かれていない。"
- `/claims/18/basis_i18n/en`: add
  - new: "The option is named in the line. Its behavior is not described."
- `/claims/18/basis_i18n/ja`: add
  - new: "このオプションは行の中で名前が挙げられている。その動作は説明されていない。"
- `/claims/20/basis_i18n/en`: add
  - new: "The CHANGELOG states the auto-label change. The advice to check it is derived, and no run was observed."
- `/claims/20/basis_i18n/ja`: add
  - new: "CHANGELOG は自動ラベルの変更を述べている。確認を勧める助言は導かれたものであり、実行は観察されていない。"
- `/claims/24/basis_i18n/en`: add
  - new: "Removals can affect consumers. The CHANGELOG entries only state the removals and give no migration or compatibility note."
- `/claims/24/basis_i18n/ja`: add
  - new: "削除は利用側に影響しうる。CHANGELOG の項目は削除を述べているだけで、移行や互換性についての記載はない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "e835f5def162f723771039415ecfe28c82e50bc2e54b623673366238cab842ba"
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
