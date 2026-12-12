# aidlc-release-v2.7.0 (REVIEW_REQUIRED)

Old record hash: `2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee`
New record hash: `9f13f495a42da8e6b4d04cd0fc184d8543c573c81959a9835256aa8317a28893`
Old approved review digest: `d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0`
New review digest: `9f13f495a42da8e6b4d04cd0fc184d8543c573c81959a9835256aa8317a28893`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L4): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 6 independent review text fixes (R6 PAR O-9): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 JA C-L7, R5 JA C-M5): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-1, R4 EN S-2): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C16, R3 EN C8, R3 JA S-L4, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L4, R3-EN-C16, R3-EN-C8, R3-JA-S-L4, R3-JA-S-M1, R4-EN-S-1, R4-EN-S-2, R5-JA-C-L7, R5-JA-C-M5, R6-PAR-O-9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (61 field changes; full list in candidates/aidlc-release-v2.7.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/basis`: change
  - old: "The changelog states the unattended-driver and exit 1 rules in general terms for AI-DLC. Applying them to CI or scheduled jobs for AWS applications is the Integration agent's reasoning from both agents' similar inferences, not a statement of the source."
  - new: "The CHANGELOG states the unattended-driver and exit 1 rules in general terms for AI-DLC. Applying them to CI or scheduled jobs for AWS applications is the reasoning of this analysis, not a statement of the source."
- `/claims/10/basis_i18n/en`: add
  - new: "The CHANGELOG states the unattended-driver and exit 1 rules in general terms for AI-DLC. Applying them to CI or scheduled jobs for AWS applications is the reasoning of this analysis, not a statement of the source."
- `/claims/10/basis_i18n/ja`: add
  - new: "CHANGELOG は、無人ドライバーと exit 1 のルールを AI-DLC 全般について述べている。これを AWS アプリケーションの CI や定期ジョブに当てはめるのは、この分析による推論であり、ソースの記述ではない。"
- `/claims/10/contextual/reasoning/en`: change
  - old: "The changelog sets general conditions for unattended drivers and automation. A setup that invokes AI-DLC from CI or a scheduled job for an AWS application could fall under those conditions."
  - new: "The CHANGELOG sets general conditions for unattended drivers and automation. A setup that invokes AI-DLC from CI or a scheduled job for an AWS application could fall under those conditions."
- `/claims/10/contextual/unverified_items/0/en`: change
  - old: "Whether `AIDLC_UNATTENDED=1` and exit code 1 work as the changelog describes on a specific CI service is unconfirmed."
  - new: "Whether `AIDLC_UNATTENDED=1` and exit code 1 work as the CHANGELOG describes on a specific CI service is unconfirmed."
- `/claims/11/text/en`: change
  - old: "The changelog describes no AWS-service-specific change. The effect of the merged Infrastructure Design outputs on AWS-specific artifacts such as CloudFormation or CDK output cannot be determined."
  - new: "The CHANGELOG describes no AWS-service-specific change. The effect of the merged Infrastructure Design outputs on AWS-specific artifacts such as CloudFormation or CDK output cannot be determined."
- `/claims/12/basis`: change
  - old: "The changelog states that team-owned Units can converge through a pinned human-gated merge. The team-split scenario is a reading of that statement shared by both agents."
  - new: "The CHANGELOG states that team-owned Units can converge through a pinned human-gated merge. The team-split scenario is the interpretation of this analysis."
- `/claims/12/basis_i18n/en`: add
  - new: "The CHANGELOG states that team-owned Units can converge through a pinned human-gated merge. The team-split scenario is the interpretation of this analysis."
- `/claims/12/basis_i18n/ja`: add
  - new: "CHANGELOG は、チームが所有する Unit が、pin された人手ゲート付きのマージを通じて収束できると述べている。チームを分割するシナリオは、この記述についてのこの分析の解釈である。"
- `/claims/13/text/ja`: change
  - old: "2.6.1 より前に作成されたワークフローがある場合は、古いシェルを置き換える前に、それらをすべて完了してアーカイブする。"
  - new: "2.6.1 より前に作成されたワークフローがある場合は、古いハーネスファイル一式を置き換える前に、それらをすべて完了してアーカイブする。"
- `/claims/14/text/ja`: change
  - old: "`dist/<harness>/` ツリー全体を、他の操作が動いていない状態で 一回の操作として置き換える。"
  - new: "`dist/<harness>/` ツリー全体を、他の操作が動いていない状態で一回の操作として置き換える。"
- `/claims/3/text/ja`: change
  - old: "人手ゲート、計画承認、レビュー凍結、ソースに紐づくレビュアー受領証は、決定的な権限チェックで扱われる。構造化質問のガイダンスは、それだけで意味が通る質問文と、現在のワークフローに記録済みの回答の再利用を求める。`reviewer:` を宣言するカスタムまたはプラグインのステージは、`produces[]` の必須 Markdown 出力を一つ指す `review_artifact:` を追加する必要がある。Unit ごとのステージでは、その対象が該当するすべての Unit 種別を覆う必要がある。"
  - new: "人手ゲート、計画承認、レビュー凍結、ソースに紐づくレビュアー受領証は、決定論的な権限チェックで扱われる。構造化質問のガイダンスは、それだけで意味が通る質問文と、現在のワークフローに記録済みの回答の再利用を求める。`reviewer:` を宣言するカスタムまたはプラグインのステージは、`produces[]` の必須 Markdown 出力を一つ指す `review_artifact:` を追加する必要がある。Unit ごとのステージでは、その対象が該当するすべての Unit 種別を覆う必要がある。"
- `/claims/33/text/en`: change
  - old: "If a workflow created before 2.6.1 remains, the changelog says the new shell rejects that stale state before `--new-intent` can create fresh work."
  - new: "If a workflow created before 2.6.1 remains, the CHANGELOG says the new shell rejects that stale state before `--new-intent` can create fresh work."
- `/claims/33/text/ja`: change
  - old: "2.6.1 より前に作成されたワークフローが残っている場合、変更履歴によると新しいシェルは `--new-intent` が新規作業を作る前にその古い状態を拒否する。"
  - new: "2.6.1 より前に作成されたワークフローが残っている場合、変更履歴によると新しいハーネスファイル一式は `--new-intent` が新規作業を作る前にその古い状態を拒否する。"
- `/claims/35/text/ja`: change
  - old: "Claude Code が `disableAllHooks` 設定を報告した場合は、編集可能なレイヤーで削除または上書きする必要がある。`allowManagedHooksOnly` は管理者のポリシー変更でしか解決できない。"
  - new: "Claude Code が `disableAllHooks` 設定を報告した場合は、編集可能なレイヤーで削除または上書きする必要がある。`allowManagedHooksOnly` の解決には管理者のポリシー変更が必要である。"
- `/claims/41/evidence_refs/2`: add
  - new: "r5"
- `/claims/41/text/en`: change
  - old: "Human gates, plan approval, review freezes and reviewer receipts use deterministic authority checks, and human-presence checks and delegated-agent attribution are stronger across the harnesses. Codex and Claude Code need explicit hook trust or approval steps."
  - new: "Human gates, plan approval, review freezes and reviewer receipts use deterministic authority checks, and human-presence checks and delegated-agent attribution are stronger across the harnesses. Codex and Claude Code need explicit hook trust or approval steps. In autonomous mode the remaining stage 
- `/claims/41/text/ja`: change
  - old: "人手ゲート、計画承認、レビュー凍結、レビュアー受領証は決定的な権限チェックを使い、各ハーネスで人の在席チェックと委任エージェントの帰属が強化された。Codex と Claude Code では、明示的なフックの信頼または承認の手順が必要になる。"
  - new: "人手ゲート、計画承認、レビュー凍結、レビュアー受領証は決定論的な権限チェックを使い、各ハーネスで人の在席チェックと委任エージェントの帰属が強化された。Codex と Claude Code では、明示的なフックの信頼または承認の手順が必要になる。自律モードは、最終バッチ契約のもとで残りのステージゲートを省略する。"
- `/claims/43/text/en`: change
  - old: "The exact rules of the deterministic authority checks, the Testing Posture options and fallback content, and the details of the final-batch contract cannot be determined from this section of the changelog."
  - new: "The exact rules of the deterministic authority checks, the Testing Posture options and fallback content, and the details of the final-batch contract cannot be determined from this section of the CHANGELOG."
- `/claims/43/text/ja`: change
  - old: "決定的な権限チェックの具体的な規則、Testing Posture の選択肢と代替の内容、最終バッチ契約の詳細は、変更履歴のこの節からは判断できない。"
  - new: "決定論的な権限チェックの具体的な規則、Testing Posture の選択肢と代替の内容、最終バッチ契約の詳細は、変更履歴のこの節からは判断できない。"
- `/claims/45/checked_sources/0`: add
  - new: "changelog"
- `/claims/45/claim_id`: add
  - new: "unknowns-3"
- `/claims/45/kind`: add
  - new: "UNKNOWN"
- `/claims/45/text/en`: add
  - new: "The analyzed 2.7.0 section names `AIDLC_UNATTENDED=1` but does not say what it does. An older section of the same pinned CHANGELOG (lines 167 to 170) says it withholds human-presence authority, so scheduled prompts cannot satisfy approval and interview gates. This analysis did not read that section
- `/claims/45/text/ja`: add
  - new: "分析した 2.7.0 のセクションは `AIDLC_UNATTENDED=1` を挙げているが、その働きは書いていない。同じ固定 CHANGELOG の古いセクション(167〜170 行目)には、人間の在席の権限を与えないため、定期実行のプロンプトが承認やインタビューのゲートを満たせなくなると書かれている。この分析はそのセクションを読んでいない。"
- `/claims/45/unknown_reason`: add
  - new: "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "2.7.0 is a roll-up of 2.6.x with no runtime change from 2.6.124. Updating means replacing the whole `dist/<harness>/` tree and running `/aidlc plugin sync` for each installed plugin."
  - new: "2.7.0 is a roll-up of 2.6.x with no runtime change from 2.6.124. Updating means replacing the whole `dist/<harness>/` tree in one operation while nothing else is running, and running `/aidlc plugin sync` for each installed plugin."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "2.7.0 は 2.6.x 系のロールアップで、2.6.124 からランタイム動作は変わらない。更新は `dist/<harness>/` 全体の入れ替えと、導入済み各プラグインの `/aidlc plugin sync` で行う。"
  - new: "2.7.0 は 2.6.x 系のロールアップで、2.6.124 からランタイム動作は変わらない。更新は `dist/<harness>/` 全体を、他の操作が動いていない状態で一回の操作として入れ替えることと、導入済み各プラグインの `/aidlc plugin sync` で行う。"
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "2.6.124 より前から更新する場合、途中の Upgrade、Breaking、移行の注記をすべて適用する。2.6.1 より前のワークフローは、古いシェルを置き換える前に完了してアーカイブする。"
  - new: "2.6.124 より前から更新する場合、途中の Upgrade、Breaking、移行の注記をすべて適用する。2.6.1 より前のワークフローは、古いハーネスファイル一式を置き換える前に完了してアーカイブする。"
- `/source_metadata/analysis/sections/unknowns/2`: add
  - new: "unknowns-3"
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
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L4"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C16"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round3_fixes/2`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round3_fixes/3`: add
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 EN S-1"
- `/source_metadata/phase1_1_revision/round4_fixes/1`: add
  - new: "R4 EN S-2"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 JA C-L7"
- `/source_metadata/phase1_1_revision/round5_fixes/1`: add
  - new: "R5 JA C-M5"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 PAR O-9"
- `/summary/en`: change
  - old: "AI-DLC 2.7.0 consolidates the 2.6.x cycle into a new minor baseline with no runtime change from 2.6.124. From 2.6.124 the certain steps are replacing the `dist/<harness>/` tree and running `/aidlc plugin sync` for each installed plugin. The notes below summarise the whole 2.6.x cycle: from an older
  - new: "AI-DLC 2.7.0 consolidates the 2.6.x cycle into a new minor baseline with no runtime change from 2.6.124. From 2.6.124 the steps that apply are replacing the `dist/<harness>/` tree and running `/aidlc plugin sync` for each installed plugin. The notes below summarize the whole 2.6.x cycle: from an ol
- `/title/en`: change
  - old: "AI-DLC v2.7.0: Main technical changes"
  - new: "AI-DLC v2.7.0: Roll-up of 2.6.x, no runtime change from 2.6.124"
- ... 1 more in diff.json
