# aidlc-release-v1.0.0 (REVIEW_REQUIRED)

Old record hash: `28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901`
New record hash: `7d1fb8b3f594e1e2485272ed0616262480ef5279eba7bb33fb9b1cef5302f94d`
Old approved review digest: `66afc6882bf0ef89e861ec3798e14e1fd96a89242ecdbbb6334aa806ac9ea763`
New review digest: `7d1fb8b3f594e1e2485272ed0616262480ef5279eba7bb33fb9b1cef5302f94d`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-026): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 EN 13): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 JA C-L3): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, F4-JA-026, R5-JA-C-L3, R6-EN-13

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (48 field changes; full list in candidates/aidlc-release-v1.0.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/text/en`: change
  - old: "The CHANGELOG names no AWS service. What the resiliency extension (#265) covers, and whether it relates to AWS workloads, cannot be determined from it."
  - new: "The CHANGELOG names no AWS service. What the resiliency extension (#265) covers, and whether it relates to AWS workloads, cannot be determined from it. The CHANGELOG is the only source read here. Other files of the repository at that commit were not read, so this does not mean that no AWS connectio
- `/claims/11/text/ja`: change
  - old: "CHANGELOG は AWS のサービスに言及していません。レジリエンス拡張(#265)が何を扱うか、AWS 上のワークロードに関係するかは、CHANGELOG からは判断できません。"
  - new: "CHANGELOG は AWS のサービスに言及していません。レジリエンス拡張(#265)が何を扱うか、AWS 上のワークロードに関係するかは、CHANGELOG からは判断できません。ここで読んだ情報源は CHANGELOG だけで、同じ時点のリポジトリの他のファイルは読んでいないため、そこに AWS との関連がないという意味ではありません。"
- `/claims/12/text/en`: change
  - old: "The CHANGELOG gives no statement or clear grounds linking any listed change to AWS development."
  - new: "The CHANGELOG gives no statement or clear grounds linking any listed change to AWS development. Files other than the CHANGELOG were not read."
- `/claims/12/text/ja`: change
  - old: "CHANGELOG には、記載されたどの変更についても、AWS 開発との関連を示す記述はありません。"
  - new: "CHANGELOG には、記載されたどの変更についても、AWS 開発との関連を示す記述はありません。CHANGELOG 以外のファイルは読んでいません。"
- `/claims/13/basis_i18n/en`: add
  - new: "Inferred from the tool names only. The CHANGELOG lines do not describe the behavior of the tools."
- `/claims/13/basis_i18n/ja`: add
  - new: "ツール名のみから推測したものである。CHANGELOG の行はツールの動作を説明していない。"
- `/claims/15/basis_i18n/en`: add
  - new: "A bug-fix entry changes how these stages are reconciled. The CHANGELOG does not describe the exact new behavior, so this check is a precaution and not a documented requirement."
- `/claims/15/basis_i18n/ja`: add
  - new: "バグ修正の項目が、これらのステージの突き合わせ方法を変更している。CHANGELOG は新しい動作の詳細を説明していないため、この確認は文書化された要件ではなく予防措置である。"
- `/claims/16/basis_i18n/en`: add
  - new: "A narrower loading scope could change what a customized setup reads. The CHANGELOG does not say whether any such setup is affected."
- `/claims/16/basis_i18n/ja`: add
  - new: "読み込み範囲が狭くなると、カスタマイズされた環境が読むものが変わる可能性がある。そのような環境が影響を受けるかどうかは CHANGELOG に書かれていない。"
- `/claims/17/basis_i18n/en`: add
  - new: "A display format change can affect text-based consumers. The CHANGELOG does not say whether any consumer exists."
- `/claims/17/basis_i18n/ja`: add
  - new: "表示形式の変更は、テキストベースの利用側に影響しうる。そのような利用側があるかどうかは CHANGELOG に書かれていない。"
- `/claims/17/text/ja`: change
  - old: "複数選択式の選択肢の表示に依存する自動処理がある場合は、空行区切りへの変更を確認してください。"
  - new: "選択式の質問の選択肢の表示に依存する自動処理がある場合は、空行区切りへの変更を確認してください。"
- `/claims/19/basis_i18n/en`: add
  - new: "The CHANGELOG lines name the features but do not state who is affected. The audience is read from the feature names."
- `/claims/19/basis_i18n/ja`: add
  - new: "CHANGELOG の行は機能名を挙げているが、誰が影響を受けるかは述べていない。対象読者は機能名から読み取ったものである。"
- `/claims/21/basis_i18n/en`: add
  - new: "The entry names the alpha version. Whether v2 later becomes stable is not stated in the CHANGELOG."
- `/claims/21/basis_i18n/ja`: add
  - new: "この項目はアルファ版に言及している。v2 が後に安定版になるかどうかは CHANGELOG に書かれていない。"
- `/claims/22/basis_i18n/en`: add
  - new: "Both lines describe workflow behavior changes, but the CHANGELOG does not state the effect on existing users."
- `/claims/22/basis_i18n/ja`: add
  - new: "どちらの行もワークフローの動作変更を説明しているが、既存ユーザーへの影響は CHANGELOG に書かれていない。"
- `/claims/5/text/en`: change
  - old: "A bug-fix entry in the CHANGELOG says the Units Planning ghost stage was reconciled with the canonical Units Generation stage (#156)."
  - new: "A bug-fix entry in the CHANGELOG says the Units Planning ghost stage (the CHANGELOG does not define the term) was reconciled with the canonical Units Generation stage (#156)."
- `/claims/5/text/ja`: change
  - old: "CHANGELOG の修正項目に、Units Planning の「ゴーストステージ」を正規の Units Generation と整合させたことが記載されています (#156)。"
  - new: "CHANGELOG の修正項目に、Units Planning の「ゴーストステージ」(CHANGELOG はこの語を定義していない)を正規の Units Generation と整合させたことが記載されています (#156)。"
- `/claims/7/text/ja`: change
  - old: "CHANGELOG の修正項目に、複数選択式の選択肢を空行で区切るようにしたことが記載されています (#246, #278)。"
  - new: "CHANGELOG の修正項目に、選択式の質問の選択肢を空行で区切るようにしたことが記載されています (#246, #278)。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/6/text/ja`: change
  - old: "CHANGELOG は AWS のサービスに言及しておらず、レジリエンス拡張が AWS 上のワークロードに関係するかは判断できません。"
  - new: "CHANGELOG は AWS のサービスに言及しておらず、レジリエンス拡張が AWS 上のワークロードに関係するかは判断できません(CHANGELOG 以外のファイルは読んでいません)。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "28279caf6891e2a1f2d88d1ab0f2904d476b386caf7646f4200ec9aeb6183901"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-026"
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
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 JA C-L3"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 EN 13"
- `/summary/en`: change
  - old: "The AI-DLC v1.0.0 CHANGELOG lists added support for AIDLC v2 alpha and Codex OpenAI, a resiliency extension, a traceability matrix tool and a Design Reviewer tool, and infrastructure-failure flags in trend reports. It also lists a fix that reconciles the Units Planning ghost stage with the canonica
  - new: "The AI-DLC v1.0.0 CHANGELOG lists added support for AIDLC v2 alpha and Codex OpenAI, a resiliency extension, a traceability matrix tool and a Design Reviewer tool, and infrastructure-failure flags in trend reports. It also lists a fix that reconciles the Units Planning ghost stage (the CHANGELOG do
- `/summary/ja`: change
  - old: "AI-DLC v1.0.0 の CHANGELOG は、AIDLC v2 alpha と Codex OpenAI への対応、レジリエンス拡張、トレーサビリティ行列ツールと Design Reviewer ツール、トレンドレポートのインフラ障害検出の追加を挙げています。あわせて Units Planning の「ゴーストステージ」を正規の Units Generation と整合させる修正、ユニット単位の成果物読み込みの限定、選択肢の空行区切り、セキュリティスキャナ関連の修正が含まれます。破壊的変更や移行手順の記載はなく、互換性への影響は CHANGELOG からは判断できません。"
  - new: "AI-DLC v1.0.0 の CHANGELOG は、AIDLC v2 alpha と Codex OpenAI への対応、レジリエンス拡張、トレーサビリティ行列ツールと Design Reviewer ツール、トレンドレポートのインフラ障害検出の追加を挙げています。あわせて Units Planning の「ゴーストステージ」(CHANGELOG はこの語を定義していない)を正規の Units Generation と整合させる修正、ユニット単位の成果物読み込みの限定、選択肢の空行区切り、セキュリティスキャナ関連の修正が含まれます。破壊的変更や移行手順の記載はなく、互換性への影響は CH
- `/title/en`: change
  - old: "AI-DLC v1.0.0: Main technical changes"
  - new: "AI-DLC v1.0.0: AIDLC v2 alpha, Codex OpenAI support, new tools"
- `/title/ja`: change
  - old: "AI-DLC v1.0.0: 主な技術的変更"
  - new: "AI-DLC v1.0.0: AIDLC v2 alpha、Codex OpenAI 対応、新しいツール"
