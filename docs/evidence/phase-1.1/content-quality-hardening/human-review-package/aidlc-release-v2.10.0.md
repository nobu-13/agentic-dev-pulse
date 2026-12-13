# aidlc-release-v2.10.0 (REVIEW_REQUIRED)

Old record hash: `fa32982bb28ab01654882eb99be130e089e13e41613b962924774f02d7d2e4d0`
New record hash: `221a2504c3d63a526ab346768af55b11cc63628d8b70e53a7d0cb259248c9ed7`
Old approved review digest: `20bc38403f6f3ec1aacddfad11095f8d0dcfcad0589bb1ecb5588d9a741973f5`
New review digest: `221a2504c3d63a526ab346768af55b11cc63628d8b70e53a7d0cb259248c9ed7`

Classification: renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 6 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- 1 claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 23): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-165): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C13, R5 JA C-M5): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-14, R4 EN S-4): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C19, R3 EN C6, R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, RC-AWS-BADGE, R1-TITLE, F4-JA-165, R2-EN-23, R3-EN-C19, R3-EN-C6, R3-EN-C8, R4-EN-S-14, R4-EN-S-4, R5-EN-C13, R5-JA-C-M5

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 6 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- Human semantic review of 1 AWS impact class change(s) (heuristic, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (69 field changes; full list in candidates/aidlc-release-v2.10.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis`: change
  - old: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The changelog does not mention AWS workloads for this change."
  - new: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The CHANGELOG does not mention AWS workloads for this change."
- `/claims/10/basis_i18n/en`: add
  - new: "Derived from the stated coexistence of non-colliding harnesses and the list of supported harnesses. The CHANGELOG does not mention AWS workloads for this change."
- `/claims/10/basis_i18n/ja`: add
  - new: "衝突しないハーネスの共存が明記されていることと、対応ハーネスの一覧から導いたものである。この変更について、CHANGELOG は AWS ワークロードに言及していない。"
- `/claims/11/basis`: change
  - old: "The changelog says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the changelog does not state it for existing Bedrock setups."
  - new: "The CHANGELOG says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the CHANGELOG does not state it for existing Bedrock setups."
- `/claims/11/basis_i18n/en`: add
  - new: "The CHANGELOG says configuration keeps the current provider unless Bedrock is explicitly selected, and the upgrade step runs the config command in each project. The combination is reasoning and the CHANGELOG does not state it for existing Bedrock setups."
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、Bedrock が明示的に選択されない限り、設定は現在のプロバイダーを維持し、アップグレード手順では各プロジェクトで config コマンドを実行すると述べている。この組み合わせは推論であり、既存の Bedrock 環境について CHANGELOG は述べていない。"
- `/claims/11/contextual/reasoning/en`: change
  - old: "The upgrade steps run the config command in each project and the changelog says the current provider is kept. From this I infer that an existing Bedrock setup stays in place."
  - new: "The upgrade steps run the config command in each project and the CHANGELOG says the current provider is kept. From this the analysis infers that an existing Bedrock setup stays in place."
- `/claims/12/basis`: change
  - old: "Use case derived from the coexistence statement. The changelog gives no concrete scenario, so this is a suggestion."
  - new: "Use case derived from the coexistence statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/12/basis_i18n/en`: add
  - new: "Use case derived from the coexistence statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/12/basis_i18n/ja`: add
  - new: "ユースケースは共存の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/13/basis`: change
  - old: "Use case derived from the checkpoint and recovery statement. The changelog gives no concrete scenario, so this is a suggestion."
  - new: "Use case derived from the checkpoint and recovery statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/13/basis_i18n/en`: add
  - new: "Use case derived from the checkpoint and recovery statement. The CHANGELOG gives no concrete scenario, so this is a suggestion."
- `/claims/13/basis_i18n/ja`: add
  - new: "ユースケースはチェックポイントと復旧の記述から導いたものである。CHANGELOG は具体的なシナリオを示していないため、これは提案である。"
- `/claims/16/text/en`: change
  - old: "If you installed by manual copy, replace the complete `runtime/<harness>/` tree with the one from `aidlc-copy-runtime-2.10.0.tar.gz`. Replacing only some files is not part of the stated procedure."
  - new: "If you installed by manual copy, replace the complete `runtime/<harness>/` tree with the one from `aidlc-copy-runtime-2.10.0.tar.gz`. If you edited files in that tree by hand, keep a copy of them first: the CHANGELOG gives no backup instruction."
- `/claims/16/text/ja`: change
  - old: "手動コピーで導入した場合は、`aidlc-copy-runtime-2.10.0.tar.gz` の完全な `runtime/<harness>/` ツリーで置き換えます。一部のファイルだけの置き換えは、記載された手順に含まれません。"
  - new: "手動コピーで導入した場合は、`aidlc-copy-runtime-2.10.0.tar.gz` の完全な `runtime/<harness>/` ツリーで置き換えます。そのツリー内のファイルを手で編集している場合は、先にコピーを取っておいてください。CHANGELOG にはバックアップの指示は書かれていません。"
- `/claims/17/basis`: change
  - old: "The changelog says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the changelog, so the check and the removal are precautions derived from that statement, not source instructions."
  - new: "The CHANGELOG says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the CHANGELOG, so the check and the removal are precautions derived from that statement, not source instructions."
- `/claims/17/basis_i18n/en`: add
  - new: "The CHANGELOG says retired flags are consumed rather than becoming intent text and unknown positionals are rejected. Which local scripts pass them is not in the CHANGELOG, so the check and the removal are precautions derived from that statement, not source instructions."
- `/claims/17/basis_i18n/ja`: add
  - new: "CHANGELOG は、廃止されたフラグは消費され、意図テキストにはならず、未知の位置引数は拒否されると述べている。どのローカルスクリプトがそれらを渡しているかは CHANGELOG にないため、確認と削除はこの記述から導いた予防措置であり、ソースの指示ではない。"
- `/claims/18/basis`: change
  - old: "The changelog states the version output. Using it as an upgrade check is a suggestion, not a documented step."
  - new: "The CHANGELOG states the version output. Using it as an upgrade check is a suggestion, not a documented step."
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states the version output. Using it as an upgrade check is a suggestion, not a documented step."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG はバージョン出力を述べている。これをアップグレード確認に使うことは提案であり、文書化された手順ではない。"
- `/claims/19/text/en`: change
  - old: "The upgrade needs `aidlc update` followed by `aidlc config --yes` in each project. Manual-copy users complete the update only when they replace the whole runtime tree from the archive."
  - new: "The upgrade needs `aidlc update` followed by `aidlc config --yes` in each project. Manual-copy users must replace the complete runtime tree from the archive."
- `/claims/19/text/ja`: change
  - old: "アップグレードには、各プロジェクトでの `aidlc update` に続く `aidlc config --yes` が必要です。手動コピーの利用者は、アーカイブから完全なランタイムツリーを置き換えて初めて更新が完了します。"
  - new: "アップグレードには、各プロジェクトでの `aidlc update` に続く `aidlc config --yes` が必要です。手動コピーの利用者は、アーカイブから完全なランタイムツリーを置き換える必要があります。"
- `/claims/23/text/en`: change
  - old: "Intent creation now consumes the retired `--init` and `--force` flags instead of adding them to the intent text, and rejects unknown positional arguments; scripts that pass unknown positional arguments to intent creation must be updated."
  - new: "Intent creation now consumes the retired `--init` and `--force` flags instead of adding them to the intent text, and rejects unknown positional arguments."
- `/claims/23/text/ja`: change
  - old: "intent の作成は、廃止された `--init` と `--force` を intent テキストに入れず消費するようになり、未知の位置引数を拒否する。intent 作成に未知の位置引数を渡すスクリプトは更新が必要である。"
  - new: "intent の作成は、廃止された `--init` と `--force` を intent テキストに入れず消費するようになり、未知の位置引数を拒否する。"
- `/claims/24/text/ja`: change
  - old: "AIDA のプルリクエストレビューにセキュリティ証拠が含まれ、公開の検証は決定的になりました。"
  - new: "AIDA のプルリクエストレビューにセキュリティ証拠が含まれ、公開の検証は決定論的になりました。"
- `/claims/28/text/en`: change
  - old: "The changelog does not say what makes a checkpoint verified or which operations are enforced differently."
  - new: "The CHANGELOG does not say what makes a checkpoint verified or which operations are enforced differently."
- `/claims/29/text/en`: change
  - old: "The changelog does not say which changes `aidlc config --yes` makes to an existing configuration."
  - new: "The CHANGELOG does not say which changes `aidlc config --yes` makes to an existing configuration."
- `/claims/5/text/ja`: change
  - old: "AIDA のプルリクエストワークフローに、会話対応のマルチモデルレビュー、セキュリティ証拠、増分のレンズ範囲、指摘台帳、メンテナーコマンド、重大度に応じた次アクション、決定的な公開検証が加わりました。Issue 分析には、リポジトリラベルと運用者向け要約を伴う意図と方向性のレビューが加わりました。"
  - new: "AIDA のプルリクエストワークフローに、会話対応のマルチモデルレビュー、セキュリティ証拠、増分のレンズ範囲、指摘台帳、メンテナーコマンド、重大度に応じた次アクション、決定論的な公開検証が加わりました。Issue 分析には、リポジトリラベルと運用者向け要約を伴う意図と方向性のレビューが加わりました。"
- `/claims/7/text/ja`: change
  - old: "安定版リリースの公開では、タグ付けされたコミットに対する成功済みの別個の Full Suite 証拠アーティファクトが不要になりました。タグとソースの検証、決定的なパッケージング、静的チェック、ネイティブのスモークテスト、クロスプラットフォームビルド、ライフサイクルのインストールテスト、チェックサム、来歴証明、リリース候補の検証は引き続き必須です。"
  - new: "安定版リリースの公開では、タグ付けされたコミットに対する成功済みの別個の Full Suite 証拠アーティファクトが不要になりました。タグとソースの検証、決定論的なパッケージング、静的チェック、ネイティブのスモークテスト、クロスプラットフォームビルド、ライフサイクルのインストールテスト、チェックサム、来歴証明、リリース候補の検証は引き続き必須です。"
- `/claims/9/aws_impact_class`: add
  - new: "PRODUCT_AWS_DEPENDENCY"
- `/claims/9/text/en`: change
  - old: "Configuration keeps the current provider and switches to Amazon Bedrock only when it is explicitly selected, so updating alone does not move a project to Bedrock."
  - new: "Configuration keeps the current provider and switches to Amazon Bedrock only when it is explicitly selected."
- `/claims/9/text/ja`: change
  - old: "設定は現在のプロバイダーを維持し、Amazon Bedrock が明示的に選ばれた場合に限って切り替えます。そのため、更新しただけでプロジェクトが Bedrock に移ることはありません。"
  - new: "設定は現在のプロバイダーを維持し、Amazon Bedrock が明示的に選ばれた場合に限って切り替えます。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/3/text/en`: change
  - old: "Construction review happens at verified checkpoints and Bolts are scoped per intent."
  - new: "Construction review happens at verified checkpoints and Bolt branches, refs and worktrees are scoped by intent."
- `/source_metadata/analysis/quick_summary/3/text/ja`: change
  - old: "Construction のレビューは検証済みチェックポイントで行われ、Bolt は intent 単位で分離されます。"
  - new: "Construction のレビューは検証済みチェックポイントで行われ、Bolt のブランチ、ref、ワークツリーは intent 単位で分離されます。"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "The AIDA pull-request and issue workflows were extended."
  - new: "The AIDA pull-request and issue workflows (the CHANGELOG does not say what AIDA stands for) were extended."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "AIDA のプルリクエストと Issue のワークフローが拡張されました。"
  - new: "AIDA(CHANGELOG は正式名を示していません)のプルリクエストと Issue のワークフローが拡張されました。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fa32982bb28ab01654882eb99be130e089e13e41613b962924774f02d7d2e4d0"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-165"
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
  - new: "R2 EN 23"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C19"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 EN C6"
- ... 9 more in diff.json
