# aidlc-release-v0.1.7 (REVIEW_REQUIRED)

Old record hash: `e835f5def162f723771039415ecfe28c82e50bc2e54b623673366238cab842ba`
New record hash: `f71755c6cff6c5e53ca55fd7a29d6a867c0dd7ac228a81988dd5e440a1bffef1`
Old approved review digest: `64cf5ed2e585f57b9c38a0998fe6a39bb8ea1abe80ccaf6cbc86378774381290`
New review digest: `f71755c6cff6c5e53ca55fd7a29d6a867c0dd7ac228a81988dd5e440a1bffef1`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 6 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-014): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C9): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, F4-JA-014, R3-EN-C8, R4-JA-C9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 6 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (42 field changes; full list in candidates/aidlc-release-v0.1.7/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/13/aws_impact_class`: add
  - new: "UPSTREAM_REPO_CI_CD"
- `/claims/13/text/en`: change
  - old: "The changes target this repository's own CodeBuild workflow: runs are gated by label and paths, the release PR triggers it by writing aidlc-rules/VERSION, and artifact settings changed (the retention-days limit and report-bundle). This concerns people who run or maintain that CodeBuild evaluation.
  - new: "The changes target the upstream repository's (awslabs/aidlc-workflows) own CodeBuild workflow: runs are gated by label and paths, the release PR triggers it by writing aidlc-rules/VERSION, and artifact settings changed (the retention-days limit and report-bundle). The CHANGELOG states no effect on
- `/claims/13/text/ja`: change
  - old: "変更の対象はこのリポジトリ自身の CodeBuild ワークフローである。実行はラベルとパスで制限され、リリース PR の aidlc-rules/VERSION 書き込みで起動され、成果物の設定(retention-days 上限と report-bundle)が変わった。この CodeBuild 評価を実行または保守する人に関係する。CHANGELOG はクラウド環境のアカウントやリソースへの影響を述べていない。"
  - new: "変更の対象は上流リポジトリ(awslabs/aidlc-workflows)自身の CodeBuild ワークフローである。実行はラベルとパスで制限され、リリース PR の aidlc-rules/VERSION 書き込みで起動され、成果物の設定(retention-days 上限と report-bundle)が変わった。CHANGELOG はクラウド環境のアカウントやリソースへの影響を述べていない。"
- `/claims/15/basis_i18n/en`: add
  - new: "The lines state that a local CodeBuild guide and --local-run-dir support were added. They do not describe what the option does, so a local check before opening a PR is a consideration, not a stated use."
- `/claims/15/basis_i18n/ja`: add
  - new: "これらの行には、CodeBuild をローカルで実行するための開発者ガイドと --local-run-dir のサポートが追加されたと書かれている。このオプションが何をするかは書かれていないため、PR を開く前のローカル確認は、記載された用途ではなく検討事項である。"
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
- `/claims/8/text/en`: change
  - old: "The release flow now starts from the changelog, and build artifacts are attached to draft releases (#125)."
  - new: "The release flow now starts from the CHANGELOG, and build artifacts are attached to draft releases (#125)."
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "e835f5def162f723771039415ecfe28c82e50bc2e54b623673366238cab842ba"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-014"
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
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 JA C9"
- `/summary/en`: change
  - old: "v0.1.7 mostly changes this repository's own CodeBuild workflow and release automation: when CodeBuild runs (the codebuild label and aidlc-rules paths), how artifacts are handled, local runs, and the evaluation and trend reporting features, plus bumps of evaluator script dependencies. No CHANGELOG i
  - new: "v0.1.7 mostly changes the upstream repository's (awslabs/aidlc-workflows) own CodeBuild workflow and release automation: when CodeBuild runs (the codebuild label and aidlc-rules paths), how artifacts are handled, local runs, and the evaluation and trend reporting features, plus bumps of evaluator s
- `/summary/ja`: change
  - old: "v0.1.7 は主にこのリポジトリ自身の CodeBuild ワークフローとリリース自動化の変更である。実行条件(codebuild ラベルと aidlc-rules のパス)、成果物の扱い、ローカル実行、評価・トレンドレポート機能が変わり、評価スクリプトの依存関係が更新された。CHANGELOG のどの項目も破壊的変更とは記していないが、それは影響がないことの保証ではない。"
  - new: "v0.1.7 は主に上流リポジトリ(awslabs/aidlc-workflows)自身の CodeBuild ワークフローとリリース自動化の変更である。実行条件(codebuild ラベルと aidlc-rules のパス)、成果物の扱い、ローカル実行、評価・トレンドレポート機能が変わり、評価スクリプトの依存関係が更新された。CHANGELOG のどの項目も破壊的変更とは記していないが、それは影響がないことの保証ではない。"
- `/title/en`: change
  - old: "AI-DLC v0.1.7: Main technical changes"
  - new: "AI-DLC v0.1.7: CodeBuild runs gated by label and rules paths"
- `/title/ja`: change
  - old: "AI-DLC v0.1.7: 主な技術的変更"
  - new: "AI-DLC v0.1.7: CodeBuild の実行をラベルとルールのパスで制限"
