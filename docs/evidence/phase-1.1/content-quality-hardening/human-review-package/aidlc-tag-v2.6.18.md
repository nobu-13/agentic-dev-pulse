# aidlc-tag-v2.6.18 (REVIEW_REQUIRED)

Old record hash: `62d62b960278206bd86749a987be4f82966b691c5f583416572afad1dc3d35f3`
New record hash: `b3b05c96fb50311bc31b51a6e3eeecbad7b561e1cea7edec986532e0117161b9`
Old approved review digest: `63b694d3ad4d093d665aa402d797a7234effe8438f69a664828f4f86147dfa0a`
New review digest: `b3b05c96fb50311bc31b51a6e3eeecbad7b561e1cea7edec986532e0117161b9`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C3): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-JA-S-M1, R5-EN-C3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (35 field changes; full list in candidates/aidlc-tag-v2.6.18/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis_i18n/en`: add
  - new: "Express is described as a lightweight route with reviewers, Unit DAGs, skeleton ceremony and swarm dispatch disabled. Its suitability for smaller changes, and the fit of other scopes for work needing more control, is reasoning by the analysis and is not stated in the CHANGELOG."
- `/claims/10/basis_i18n/ja`: add
  - new: "Express は、レビュアー、Unit DAG、skeleton ceremony、swarm dispatch を無効にした軽量なルートとして説明されている。より小さな変更への適合性と、より多くの統制を要する作業に他のスコープが適することは、分析による推論であり、CHANGELOG には書かれていない。"
- `/claims/11/text/ja`: change
  - old: "更新するときは、`dist/<harness>/` のシェルを最新の状態にする。"
  - new: "更新するときは、`dist/<harness>/` のハーネスファイル一式を最新の状態にする。"
- `/claims/13/basis_i18n/en`: add
  - new: "The CHANGELOG states that only the env var and the classic fallback control the implicit default and that explicit --scope is unaffected. The checklist of callers and the advice to pass an explicit scope are reasoning by the analysis, not a procedure in the CHANGELOG."
- `/claims/13/basis_i18n/ja`: add
  - new: "CHANGELOG は、暗黙のデフォルトを制御するのは環境変数と classic フォールバックだけであり、明示的な --scope は影響を受けないと述べている。呼び出し元のチェックリストと、明示的なスコープを渡す助言は分析による推論であり、CHANGELOG の手順ではない。"
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG lists reviewers among the items disabled in Express. The governance implication for teams that rely on reviewer checks is reasoning by the analysis."
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、Express で無効になる項目にレビュアーを挙げている。レビュアーによるチェックに頼るチームにとっての統制上の意味は、分析による推論である。"
- `/claims/8/basis_i18n/en`: add
  - new: "The CHANGELOG states the default change and its controls, and an Express deploy/observability step. Its effect on AWS projects is reasoning by the analysis. The CHANGELOG lines do not mention an AWS service for this change."
- `/claims/8/basis_i18n/ja`: add
  - new: "CHANGELOG は、デフォルトの変更とその制御手段、および Express のデプロイと可観測性のステップを述べている。AWS プロジェクトへの影響は分析による推論である。この変更について、CHANGELOG の行は AWS サービスに言及していない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "実行中のワークフローは保存済みのスコープを保ち、移行は不要。更新時は `dist/<harness>/` のシェルを最新にする。"
  - new: "実行中のワークフローは保存済みのスコープを保ち、移行は不要。更新時は `dist/<harness>/` のハーネスファイル一式を最新にする。"
- `/source_metadata/analysis/quick_summary/4/action_needed`: change
  - old: "NONE"
  - new: "RECOMMENDED"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "The new `express` scope is a lightweight route with reviewers, Unit DAGs, skeleton ceremony and swarm dispatch disabled, and it uses stage-level artifacts."
  - new: "The new `express` scope is a lightweight route. In it, reviewers, Unit DAGs, skeleton ceremony and swarm dispatch are disabled, and it uses stage-level artifacts."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "新しい `express` スコープは軽量な経路で、レビュアー、Unit DAG、skeleton ceremony、swarm dispatch は無効、成果物はステージ単位になる。"
  - new: "新しい `express` スコープは軽量な経路である。この経路では、レビュアー、Unit DAG、skeleton ceremony、swarm dispatch は無効になり、成果物はステージ単位になる。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "62d62b960278206bd86749a987be4f82966b691c5f583416572afad1dc3d35f3"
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
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C3"
- `/title/en`: change
  - old: "AI-DLC v2.6.18: Main technical changes"
  - new: "AI-DLC v2.6.18: Classic becomes the implicit default scope"
- `/title/ja`: change
  - old: "AI-DLC v2.6.18: 主な技術的変更"
  - new: "AI-DLC v2.6.18: Classic が暗黙の既定スコープになる"
