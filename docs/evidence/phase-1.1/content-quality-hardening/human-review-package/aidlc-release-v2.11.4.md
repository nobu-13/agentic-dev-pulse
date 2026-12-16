# aidlc-release-v2.11.4 (REVIEW_REQUIRED)

Old record hash: `9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b`
New record hash: `df796ea21986b698e58a6f2becb997e15add1f3efe3345ba97539ce80508da2b`
Old approved review digest: `5bb6283d84665f821c6c688cfe6e3311ea55b09d4f4db566046f9827a861977b`
New review digest: `df796ea21986b698e58a6f2becb997e15add1f3efe3345ba97539ce80508da2b`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 1 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 27): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 EN-052): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 EN 13, R6 JA X-4, R6 PAR O-3): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8, R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, F4-EN-052, R2-EN-27, R3-EN-C8, R3-JA-S-L4, R6-EN-13, R6-JA-X-4, R6-PAR-O-3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 1 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (51 field changes; full list in candidates/aidlc-release-v2.11.4/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/122/text/en`: change
  - old: "Whether the Kiro approval-card reductions hold in your project is not stated: the changelog gives figures from measured runs without the method."
  - new: "Whether the Kiro approval-card reductions hold in your project is not stated: the CHANGELOG gives figures from measured runs without the method."
- `/claims/123/text/en`: change
  - old: "Whether the Terraform or CDK that the `infra` plan writes is accepted by a given AWS account, region or organization policy cannot be determined from the changelog. The changelog also does not say whether that Terraform or CDK targets AWS or how Environment Provisioning applies it."
  - new: "Whether the Terraform or CDK that the `infra` plan writes is accepted by a given AWS account, region or organization policy cannot be determined from the CHANGELOG. The CHANGELOG also does not say whether that Terraform or CDK targets AWS or how Environment Provisioning applies it."
- `/claims/123/text/ja`: change
  - old: "`infra` プランが書く Terraform や CDK が特定の AWS アカウント、リージョン、組織ポリシーで受け入れられるかは、変更履歴からは判断できない。 変更履歴は、その Terraform や CDK が AWS を対象とするか、Environment Provisioning がどのように適用するかも述べていない。"
  - new: "`infra` プランが書く Terraform や CDK が特定の AWS アカウント、リージョン、組織ポリシーで受け入れられるかは、変更履歴からは判断できない。変更履歴は、その Terraform や CDK が AWS を対象とするか、Environment Provisioning がどのように適用するかも述べていない。"
- `/claims/124/text/en`: change
  - old: "The changelog does not list every word or option each `aidlc unit` verb rejects, so the full set of newly refused calls cannot be derived from it. This analysis read the changelog only and ran nothing."
  - new: "The CHANGELOG does not list every word or option each `aidlc unit` verb rejects, so the full set of newly refused calls cannot be derived from it. This analysis read the CHANGELOG only and ran nothing."
- `/claims/125/text/en`: change
  - old: "The changelog does not say how a third-party plugin other than test-pro behaves after this release beyond the listed plugin fixes."
  - new: "The CHANGELOG does not say how a third-party plugin other than test-pro behaves after this release beyond the listed plugin fixes."
- `/claims/41/text/ja`: change
  - old: "Inception はナレッジベース内のチームのドキュメントを読み、それらが既に答えている質問を、回答、ドキュメント、短い引用を添えた 1 つの最初の質問にまとめ、確認または変更できるようにする。どのドキュメントも述べていない点や、2 つのドキュメントが食い違う点は引き続き質問され、作業開始時に指定したドキュメントはその作業用に保存される。各ステージがエージェントに渡すルールファイルはテンプレートのコメントを省き、新しいプロジェクトのルールファイルはチームのプラクティスがフレームワークの既定を置き換えると記す。 新しいプロジェクトのルールファイルは、`classic` にカバレッジの下限を設
  - new: "Inception はナレッジベース内のチームのドキュメントを読み、それらが既に答えている質問を、回答、ドキュメント、短い引用を添えた 1 つの最初の質問にまとめ、確認または変更できるようにする。どのドキュメントも述べていない点や、2 つのドキュメントが食い違う点は引き続き質問され、作業開始時に指定したドキュメントはその作業用に保存される。各ステージがエージェントに渡すルールファイルはテンプレートのコメントを省き、新しいプロジェクトのルールファイルはチームのプラクティスがフレームワークの既定を置き換えると記す。新しいプロジェクトのルールファイルは、`classic` にカバレッジの下限を設け
- `/claims/68/aws_impact_class`: add
  - new: "NOT_STATED"
- `/claims/69/basis`: change
  - old: "The changelog states the stage count change and the code plan approval for the `infra` plan and names CDK output; it does not describe AWS-specific pipelines, so applying it to an AWS pipeline is the analyst's inference."
  - new: "The CHANGELOG states the stage count change and the code plan approval for the `infra` plan and names CDK output; it does not describe AWS-specific pipelines, so applying it to an AWS pipeline is the analyst's inference."
- `/claims/69/basis_i18n/en`: add
  - new: "The CHANGELOG states the stage count change and the code plan approval for the `infra` plan and names CDK output; it does not describe AWS-specific pipelines, so applying it to an AWS pipeline is the analyst's inference."
- `/claims/69/basis_i18n/ja`: add
  - new: "CHANGELOG は `infra` プランのステージ数の変更とコードプランの承認を述べ、CDK 出力を挙げている。AWS 固有のパイプラインには言及していないため、AWS パイプラインに当てはめるのはこの分析の推論である。"
- `/claims/69/contextual/reasoning/en`: change
  - old: "The changelog says the `infra` plan grows from 13 to 15 stages and Code Generation brings a code plan approval. In a setup that generates infrastructure code for AWS with this plan, that gate sits inside the automation."
  - new: "The CHANGELOG says the `infra` plan grows from 13 to 15 stages and Code Generation brings a code plan approval. In a setup that generates infrastructure code for AWS with this plan, that gate sits inside the automation."
- `/claims/69/text/en`: change
  - old: "A CI job or script that drives AI-DLC's `infra` plan for AWS infrastructure code will see 15 stages instead of 13 and an extra code plan approval before IaC is written, so an unattended job may stop at that gate."
  - new: "A CI job or script that runs AI-DLC's `infra` plan unattended will see 15 stages instead of 13 and a code plan approval before any Terraform or CDK is written, so the job may stop at that approval. This concerns an AWS pipeline only if the Terraform or CDK it generates targets AWS, which the CHANGE
- `/claims/69/text/ja`: change
  - old: "AWS のインフラコードのために AI-DLC の `infra` プランを動かす CI ジョブやスクリプトは、13 ステージではなく 15 ステージと、IaC が書かれる前の追加の code plan の承認に遭遇するため、無人ジョブはそのゲートで止まる可能性がある。"
  - new: "AI-DLC の `infra` プランを無人で動かす CI ジョブやスクリプトは、13 ステージではなく 15 ステージと、Terraform や CDK が書かれる前の code plan の承認に遭遇するため、ジョブはその承認で止まる可能性がある。AWS のパイプラインに関係するのは、生成される Terraform や CDK が AWS を対象とする場合だけで、それは CHANGELOG に書かれていない。"
- `/claims/70/text/en`: change
  - old: "The changelog section names no AWS service change beyond the `infra` plan, so no further AWS impact can be stated from it."
  - new: "The CHANGELOG section names no AWS service change beyond the `infra` plan, so no further AWS impact can be stated from it."
- `/claims/99/text/en`: change
  - old: "The approval-card counts for Kiro (3 to 12 cards a run to none, 6 cards to 1) come from measured runs the changelog mentions, so they describe those runs and do not promise the same counts in your project."
  - new: "The approval-card counts for Kiro (3 to 12 cards a run to none, 6 cards to 1) come from measured runs the CHANGELOG mentions, so they describe those runs and do not promise the same counts in your project."
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "Kiro は 1 つのハーネスになった。`--harness kiro` は Kiro IDE と v3 エンジンの Kiro CLI を対象とし、Kiro CLI (V2) は `--harness kiro-v2` になる。リフレッシュはプロジェクトが持つハーネスを保つため、入力内容が変わるのは Kiro CLI (V2) のために `--harness kiro` を入力する人とスクリプトだけである。"
  - new: "Kiro は 1 つのハーネスになり、`--harness kiro` は Kiro IDE と v3 エンジンの Kiro CLI を対象とし、Kiro CLI (V2) は `--harness kiro-v2` になる。リフレッシュはプロジェクトが持つハーネスを保つため、入力内容が変わるのは Kiro CLI (V2) のために `--harness kiro` を入力する人とスクリプトだけである。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "On Copilot CLI, AI-DLC's commands run through `.aidlc/bin/aidlc-engine`: a `copilot -p` job needs `--allow-tool`, and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them."
  - new: "On Copilot CLI, AI-DLC's commands run through `.aidlc/bin/aidlc-engine`: a `copilot -p` job that allows only `shell(bun)` or `shell(aidlc)` needs `--allow-tool='shell(.aidlc/bin/aidlc-engine)'`, and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them (add `--deny-tool='shell(.aidlc/bin/ai
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "Copilot CLI では AI-DLC のコマンドが `.aidlc/bin/aidlc-engine` を通じて実行される。`copilot -p` ジョブには `--allow-tool` が必要で、`shell(bun)` や `shell(aidlc)` の deny はもはやそれらを止めない。"
  - new: "Copilot CLI では AI-DLC のコマンドが `.aidlc/bin/aidlc-engine` を通じて実行される。`shell(bun)` または `shell(aidlc)` だけを許可する `copilot -p` ジョブには `--allow-tool='shell(.aidlc/bin/aidlc-engine)'` が必要で、`shell(bun)` や `shell(aidlc)` の deny はもはやそれらを止めない(止めるには `--deny-tool='shell(.aidlc/bin/aidlc-engine)'` を追加する)。"
- `/source_metadata/analysis/quick_summary/5/text/en`: change
  - old: "Besides the steps listed above, the release carries many fixes across all harnesses (gates, reviews, team Units, knowledge base, Windows, Cursor, Codex CLI). The changelog lists no separate step for them."
  - new: "Besides the steps listed above, the release carries many fixes across all harnesses (gates, reviews, team Units, knowledge base, Windows, Cursor, Codex CLI). The CHANGELOG lists no separate step for them."
- `/source_metadata/analysis/quick_summary/6/text/en`: change
  - old: "For AWS infrastructure code, an unattended CI job on the `infra` plan may stop at the new code plan approval."
  - new: "An unattended CI job on the `infra` plan may stop at the new code plan approval. Whether this concerns an AWS pipeline depends on what the generated Terraform or CDK targets."
- `/source_metadata/analysis/quick_summary/6/text/ja`: change
  - old: "AWS のインフラコードでは、`infra` プランの無人 CI ジョブが新しい code plan の承認で止まる可能性がある。"
  - new: "`infra` プランの無人 CI ジョブは、新しい code plan の承認で止まる可能性がある。AWS のパイプラインに関係するかどうかは、生成される Terraform や CDK が何を対象とするかによる。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "9e40554eff8f2d611d51fa6f5eb238a5b14d4b4f7667faf3839003b2f8928c5b"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 EN-052"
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
  - new: "R2 EN 27"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 EN 13"
- `/source_metadata/phase1_1_revision/round6_fixes/1`: add
  - new: "R6 JA X-4"
- `/source_metadata/phase1_1_revision/round6_fixes/2`: add
  - new: "R6 PAR O-3"
- `/summary/en`: change
  - old: "AI-DLC 2.11.4 merges Kiro into one harness (`--harness kiro`, with Kiro CLI (V2) as `--harness kiro-v2`) and is marked breaking for scripts: `aidlc unit` commands and the three system commands `aidlc system rollback`, `aidlc system versions install` and `aidlc system versions prune` print their usa
  - new: "AI-DLC 2.11.4 merges Kiro into one harness (`--harness kiro`, with Kiro CLI (V2) as `--harness kiro-v2`) and is marked breaking for scripts: `aidlc unit` commands and the three system commands `aidlc system rollback`, `aidlc system versions install` and `aidlc system versions prune` print their usa
- `/summary/ja`: change
  - old: "AI-DLC 2.11.4 は Kiro を 1 つのハーネス (`--harness kiro`、Kiro CLI (V2) は `--harness kiro-v2`) に統合し、スクリプトにとって破壊的と明記されている。`aidlc unit` コマンドと、3 つの system コマンド(`aidlc system rollback`、`aidlc system versions install`、`aidlc system versions prune`)は、`--help` や `-h` では使い方を表示し、未知の単語とフラグは実行せずに終了コード 2 で拒否する。Copilot
  - new: "AI-DLC 2.11.4 は Kiro を 1 つのハーネス (`--harness kiro`、Kiro CLI (V2) は `--harness kiro-v2`) に統合し、スクリプトにとって破壊的と明記されている。`aidlc unit` コマンドと、3 つの system コマンド(`aidlc system rollback`、`aidlc system versions install`、`aidlc system versions prune`)は、`--help` や `-h` では使い方を表示し、未知の単語とフラグは実行せずに終了コード 2 で拒否する。Copilot
- `/title/en`: change
  - old: "AI-DLC v2.11.4: Main technical changes"
  - new: "AI-DLC v2.11.4: Kiro merged into one harness, breaking for scripts"
- `/title/ja`: change
  - old: "AI-DLC v2.11.4: 主な技術的変更"
  - new: "AI-DLC v2.11.4: Kiro を 1 つのハーネスに統合、スクリプトに破壊的な変更"
