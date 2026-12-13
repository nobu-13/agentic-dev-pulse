# aidlc-release-v2.9.0 (REVIEW_REQUIRED)

Old record hash: `33ea98d7a9a59036146d67c7a5c6af6ea953ec0c06ae302dbd9aba1b3a70e698`
New record hash: `5aba835bd6ea1af99a6e46088a194d72d35d86b952ec33282ccd4c9f9440bc43`
Old approved review digest: `bacc26cf4dfec7dbe92544aceb12ba6874523c0836359d279b3d74cb812233ef`
New review digest: `5aba835bd6ea1af99a6e46088a194d72d35d86b952ec33282ccd4c9f9440bc43`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 5 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 25): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-150): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 EN 13, R6 JA X-9, R6 PAR O-3): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C12, R5 JA C-M5): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, F4-JA-150, R2-EN-25, R3-JA-S-L4, R5-EN-C12, R5-JA-C-M5, R6-EN-13, R6-JA-X-9, R6-PAR-O-3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 5 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (55 field changes; full list in candidates/aidlc-release-v2.9.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/14/text/ja`: change
  - old: "リポジトリのメンテナーは、同一リポジトリの PR に対して敵対的 AI プルリクエストレビューのワークフローを実行できます。プロンプトインジェクション、セキュリティ、プロジェクト整合のレビューパスと、決定的な公開検証を備えます。"
  - new: "リポジトリのメンテナーは、同一リポジトリの PR に対して敵対的 AI プルリクエストレビューのワークフローを実行できます。プロンプトインジェクション、セキュリティ、プロジェクト整合のレビューパスと、決定論的な公開検証を備えます。"
- `/claims/15/aws_impact_class`: add
  - new: "PRODUCT_AWS_DEPENDENCY"
- `/claims/15/text/en`: change
  - old: "Amazon Bedrock is named as a provider choice on the harnesses other than Kiro CLI and Kiro IDE. On those 2 harnesses no provider answer is asked, and the `aws-mcp` region in `.kiro/settings/mcp.json` is kept as the project has it across refreshes."
  - new: "Amazon Bedrock is named as a provider choice on the harnesses other than Kiro CLI and Kiro IDE. On Kiro CLI and Kiro IDE no provider answer is asked, and the `aws-mcp` region in `.kiro/settings/mcp.json` is kept as the project has it across refreshes."
- `/claims/16/basis_i18n/en`: add
  - new: "The CHANGELOG says new Classic intents run 18 stages through Build and Test and that the `workshop` scope is needed for the earlier graph with CI Pipeline and Operation stages. Whether a given AWS team depends on those stages is an assumption about its setup."
- `/claims/16/basis_i18n/ja`: add
  - new: "CHANGELOG は、新しい Classic の intent は Build and Test までの 18 ステージを実行し、CI Pipeline と Operation のステージを含む以前のグラフには `workshop` スコープが必要だと述べている。特定の AWS チームがそれらのステージに依存しているかどうかは、そのチームの環境についての仮定である。"
- `/claims/16/text/en`: change
  - old: "Teams that relied on the CI Pipeline and Operation stages of the default Classic flow for AWS delivery may be affected, because new Classic intents no longer include them. The `workshop` scope gives the previous graph."
  - new: "Teams that relied on the CI Pipeline and Operation stages of the default Classic flow (including for AWS delivery) may be affected, because new Classic intents no longer include them. The `workshop` scope gives the previous graph."
- `/claims/16/text/ja`: change
  - old: "AWS 向けのデリバリーで Classic 標準フローの CI Pipeline と Operation ステージを使っていたチームは、新規の Classic intent がそれらを含まなくなるため、影響を受ける可能性があります。従来のグラフには `workshop` scope を使います。"
  - new: "Classic 標準フローの CI Pipeline と Operation ステージを(AWS 向けのデリバリーを含め)使っていたチームは、新規の Classic intent がそれらを含まなくなるため、影響を受ける可能性があります。従来のグラフには `workshop` scope を使います。"
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG says the route is removed and unknown flags now fail. It does not say whether any AWS automation calls them."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は、そのルートが削除され、未知のフラグは失敗するようになったと述べている。AWS の自動化がそれらを呼び出しているかどうかは書かれていない。"
- `/claims/17/text/en`: change
  - old: "Scripts that automate AWS deployment or operations and call `aidlc-utility.ts change-control` may stop working after the update. Unknown `config-change` flags also fail."
  - new: "Scripts that call `aidlc-utility.ts change-control`, including scripts that automate AWS deployment or operations, may stop working after the update. Unknown `config-change` flags also fail."
- `/claims/17/text/ja`: change
  - old: "AWS のデプロイや運用を自動化し、`aidlc-utility.ts change-control` を呼ぶスクリプトは、更新後に動かなくなる可能性があります。未知の `config-change` フラグも失敗します。"
  - new: "`aidlc-utility.ts change-control` を呼ぶスクリプトは(AWS のデプロイや運用を自動化するものを含め)、更新後に動かなくなる可能性があります。未知の `config-change` フラグも失敗します。"
- `/claims/18/basis_i18n/en`: add
  - new: "Derived from the stated behavior of mapping a commit or range to reviewed Units and recording commit pointers in the audit trail."
- `/claims/18/basis_i18n/ja`: add
  - new: "コミットや範囲をレビュー済みの Unit に対応付け、監査証跡にコミットポインターを記録するという記述から導いたものである。"
- `/claims/19/basis_i18n/en`: add
  - new: "Derived from the statement that archiving retires an unfinished intent without deleting its record or audit trail."
- `/claims/19/basis_i18n/ja`: add
  - new: "アーカイブが、記録や監査証跡を削除せずに未完了の intent を退役させるという記述から導いたものである。"
- `/claims/2/text/en`: change
  - old: "New Classic intents use an 18-stage v1 flow that ends at Build and Test. The defaults are 1 approval per stage, 1 advisory review pass where configured, sensors and learnings enabled, and summary confirmation disabled."
  - new: "New Classic intents use an 18-stage flow that the CHANGELOG calls the v1 flow and that ends at Build and Test (the list of the 18 stages is not in the analyzed section). The defaults are 1 approval per stage, 1 advisory review pass where configured, sensors and learnings enabled, and summary confir
- `/claims/2/text/ja`: change
  - old: "新規の Classic intent は Build and Test までの 18 ステージの v1 フローを使います。既定値は、ステージごとに承認 1 回、設定されている場合は助言的レビュー 1 回、sensors と learnings は有効、summary confirmation は無効です。"
  - new: "新規の Classic intent は Build and Test までの 18 ステージの、CHANGELOG が v1 フローと呼ぶ流れを使います(18 ステージの一覧は分析した節にはありません)。既定値は、ステージごとに承認 1 回、設定されている場合は助言的レビュー 1 回、sensors と learnings は有効、summary confirmation は無効です。"
- `/claims/20/basis_i18n/en`: add
  - new: "Derived from the description of a bounded read-only wait for collaborators, artifacts or reviews."
- `/claims/20/basis_i18n/ja`: add
  - new: "共同作業者、アーティファクト、レビューを対象とした、範囲を限定した読み取り専用の待機についての説明から導いたものである。"
- `/claims/24/text/ja`: change
  - old: "スクリプトや CI ジョブに、削除された `aidlc-utility.ts change-control` ルートの呼び出しがないか確認します。CHANGELOG は `aidlc engine config set` が change-control 設定を他の設定とまとめて適用すると述べていますが、これがそのルートの代替だとは述べていません(未確定事項を参照)。"
  - new: "スクリプトや CI ジョブに、削除された `aidlc-utility.ts change-control` ルートの呼び出しがないか確認します。CHANGELOG は `aidlc engine config set` が change-control 設定を他の設定とまとめて適用すると述べていますが、これがそのルートの代替だとは述べていません(「不明な点」の項を参照)。"
- `/claims/29/text/en`: change
  - old: "New Classic intents get the new 18-stage defaults. Existing in-flight Classic intents keep their recorded stage graph, and the new ceremony defaults apply immediately where the CHANGELOG notes it."
  - new: "New Classic intents get the new 18-stage defaults. Existing in-flight Classic intents keep their recorded stage graph, and the CHANGELOG says the new ceremony defaults apply immediately \"where noted below\" without listing where, so this analysis does not say which ones."
- `/claims/29/text/ja`: change
  - old: "新規の Classic intent には新しい 18 ステージの既定値が適用されます。進行中の既存 Classic intent は記録済みのステージグラフを保ち、新しい ceremony の既定値は CHANGELOG が記す箇所で直ちに適用されます。"
  - new: "新規の Classic intent には新しい 18 ステージの既定値が適用されます。進行中の既存 Classic intent は記録済みのステージグラフを保ち、新しい ceremony の既定値は、CHANGELOG が「以下に記した箇所」で直ちに適用されるとしていますが、箇所の一覧はなく、この分析もどれかは特定していません。"
- `/claims/3/text/ja`: change
  - old: "ceremony は scope が持ち、intent ごとに `--sensors`、`--learnings`、`--summary-confirmation` で変更できます。`aidlc engine config set` は depth、testing、review、change-control、ceremony の各設定を 単一のトランザクションとして適用します。"
  - new: "ceremony は scope が持ち、intent ごとに `--sensors`、`--learnings`、`--summary-confirmation` で変更できます。`aidlc engine config set` は depth、testing、review、change-control、ceremony の各設定を単一のトランザクションとして適用します。"
- `/claims/31/text/en`: change
  - old: "Provider handling differs by harness: Kiro CLI and Kiro IDE ask nothing, while the other harnesses choose Amazon Bedrock or `unchanged`."
  - new: "Provider handling differs by harness: Kiro CLI and Kiro IDE ask nothing, while on the other harnesses you choose Amazon Bedrock or `unchanged` (keep the current provider)."
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "スクリプトにとって破壊的変更です。`change-control` ルートは削除され、未知の `config-change` フラグは失敗します。"
  - new: "スクリプトにとって破壊的変更です：`change-control` ルートは削除され、未知の `config-change` フラグは失敗します。"
- `/source_metadata/analysis/quick_summary/3/text/en`: change
  - old: "Kiro CLI and Kiro IDE ask no provider question and refuse provider flags. Other harnesses choose Amazon Bedrock or `unchanged`."
  - new: "Kiro CLI and Kiro IDE ask no provider question and refuse provider flags. On the other harnesses you choose Amazon Bedrock or `unchanged` (keep the current provider)."
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "33ea98d7a9a59036146d67c7a5c6af6ea953ec0c06ae302dbd9aba1b3a70e698"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-150"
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
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 25"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 EN C12"
- `/source_metadata/phase1_1_revision/round5_fixes/1`: add
  - new: "R5 JA C-M5"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 EN 13"
- `/source_metadata/phase1_1_revision/round6_fixes/1`: add
  - new: "R6 JA X-9"
- `/source_metadata/phase1_1_revision/round6_fixes/2`: add
  - new: "R6 PAR O-3"
- `/title/en`: change
  - old: "AI-DLC v2.9.0: Main technical changes"
  - new: "AI-DLC v2.9.0: 18-stage default for new Classic intents, change-control route removed"
- `/title/ja`: change
  - old: "AI-DLC v2.9.0: 主な技術的変更"
  - new: "AI-DLC v2.9.0: 新しい Classic の既定は 18 ステージ、change-control ルートを削除"
