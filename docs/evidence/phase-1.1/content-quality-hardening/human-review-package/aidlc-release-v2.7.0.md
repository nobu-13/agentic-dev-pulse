# aidlc-release-v2.7.0 (REVIEW_REQUIRED)

Old record hash: `2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee`
New record hash: `5b264384c3f2e8c5f9f18335a39ea1424e3f6985755a13959f2e4245f0a430bb`
Old approved review digest: `d9e57391f8038b8c3f3c87252434c63804a0dbe686eb1e38d3b6609c3f33b0a0`
New review digest: `5b264384c3f2e8c5f9f18335a39ea1424e3f6985755a13959f2e4245f0a430bb`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 2 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L4): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-112, F4 JA-117, F4 JA-121): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 PAR O-9): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 JA C-L7, R5 JA C-M5): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-1, R4 EN S-2): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C16, R3 EN C8, R3 JA S-L4, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L4, F4-JA-112, F4-JA-117, F4-JA-121, R3-EN-C16, R3-EN-C8, R3-JA-S-L4, R3-JA-S-M1, R4-EN-S-1, R4-EN-S-2, R5-JA-C-L7, R5-JA-C-M5, R6-PAR-O-9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 2 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (87 field changes; full list in candidates/aidlc-release-v2.7.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "2.7.0 consolidates the 2.6.x release cycle into a new minor baseline, and runtime behavior does not change from 2.6.124."
  - new: "2.7.0 consolidates the 2.6.x release cycle into a new minor baseline, and runtime behavior does not change from 2.6.124. The items below summarize the whole 2.6.x cycle: they are a new change only for an install from before 2.6.124."
- `/claims/0/text/ja`: change
  - old: "2.7.0 は 2.6.x 系を新しいマイナー基準版にまとめたリリースで、2.6.124 からランタイム動作は変わらない。"
  - new: "2.7.0 は 2.6.x 系を新しいマイナー基準版にまとめたリリースで、2.6.124 からランタイム動作は変わらない。以下の項目は 2.6.x 系全体の内容で、2.6.124 より前のリリースから更新する場合にだけ新しい変更になる。"
- `/claims/1/text/en`: change
  - old: "The lifecycle now has 33 stages. Application Design became Domain Design, Contract Design was added, and the Domain, Functional and Infrastructure Design outputs were consolidated. Consumers of the retired artifact names use `components.md`, `contract-summary.md`, `entities.md`, `rules.md`, `functi
  - new: "The lifecycle now has 33 stages. Application Design became Domain Design, Contract Design was added, and the Domain, Functional and Infrastructure Design outputs were consolidated. Consumers of the retired artifact names use `components.md`, `contract-summary.md`, `entities.md`, `rules.md`, `functi
- `/claims/1/text/ja`: change
  - old: "ライフサイクルは 33 ステージになった。Application Design は Domain Design に改名され、Contract Design が追加され、Domain、Functional、Infrastructure の各 Design 成果物は統合された。旧成果物名の利用者は `components.md`、`contract-summary.md`、`entities.md`、`rules.md`、`functional-spec.md`、`infrastructure-specification.md` を使う。"
  - new: "ライフサイクルは 33 ステージになった。Application Design は Domain Design に改名され、Contract Design が追加され、Domain、Functional、Infrastructure の各 Design 成果物は統合された。旧成果物名の利用者は `components.md`、`contract-summary.md`、`entities.md`、`rules.md`、`functional-spec.md`、`infrastructure-specification.md` を使う。CHANGELOG は 2.6.124 からランタイム動作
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
- `/claims/2/text/en`: change
  - old: "Classic and Express are now first-class scopes, and Classic is the implicit default."
  - new: "Classic and Express are now first-class scopes, and Classic is the implicit default. The CHANGELOG says runtime behavior does not change from 2.6.124, so the default is not new for an install already on 2.6.124; it changes for an install from an earlier release."
- `/claims/2/text/ja`: change
  - old: "Classic と Express が正式なスコープになり、Classic が暗黙の既定になった。"
  - new: "Classic と Express が正式なスコープになり、Classic が暗黙の既定になった。CHANGELOG は 2.6.124 からランタイム動作は変わらないと述べているため、すでに 2.6.124 の環境では既定は変わらない。それより前のリリースから更新する場合に既定が変わる。"
- `/claims/21/text/en`: change
  - old: "For any unattended driver that submits prompts without a person present, set `AIDLC_UNATTENDED=1`."
  - new: "For any unattended driver that submits prompts without a person present, set `AIDLC_UNATTENDED=1`. Set it only for a driver that really runs without a person present. What it does is described only in an older section of the CHANGELOG, which says it withholds human-presence authority (see the unkno
- `/claims/21/text/ja`: change
  - old: "人が付かずにプロンプトを送るドライバーでは `AIDLC_UNATTENDED=1` を設定する。"
  - new: "人が付かずにプロンプトを送るドライバーでは `AIDLC_UNATTENDED=1` を設定する。人が付かずに本当に動くドライバーにだけ設定すること。この変数の働きは CHANGELOG の古い節にだけ書かれており、人間の在席の権限を与えないとされている(未確定事項を参照)。"
- `/claims/28/text/en`: change
  - old: "Environments that relied on the previous full-lifecycle default and do not set `AWS_AIDLC_DEFAULT_SCOPE` are affected by the change of the default to Classic."
  - new: "Environments that relied on the previous full-lifecycle default and do not set `AWS_AIDLC_DEFAULT_SCOPE` are affected by the change of the default to Classic, when they update from a release before 2.6.124. An install already on 2.6.124 is not affected."
- `/claims/28/text/ja`: change
  - old: "以前のフルライフサイクルの既定に頼っていて、`AWS_AIDLC_DEFAULT_SCOPE` を設定していない環境は、既定が Classic に変わる影響を受ける。"
  - new: "以前のフルライフサイクルの既定に頼っていて、`AWS_AIDLC_DEFAULT_SCOPE` を設定していない環境は、2.6.124 より前のリリースから更新する場合に、既定が Classic に変わる影響を受ける。すでに 2.6.124 の環境は影響を受けない。"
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
- `/claims/39/text/en`: change
  - old: "The default scope is now Classic. Setting `AWS_AIDLC_DEFAULT_SCOPE=feature` retains the previous full-lifecycle default."
  - new: "The default scope is now Classic. Setting `AWS_AIDLC_DEFAULT_SCOPE=feature` retains the previous full-lifecycle default. This matters when updating from a release before 2.6.124."
- `/claims/39/text/ja`: change
  - old: "既定スコープは Classic になった。`AWS_AIDLC_DEFAULT_SCOPE=feature` を設定すると、以前のフルライフサイクルの既定を保てる。"
  - new: "既定スコープは Classic になった。`AWS_AIDLC_DEFAULT_SCOPE=feature` を設定すると、以前のフルライフサイクルの既定を保てる。これは 2.6.124 より前のリリースから更新する場合に関係する。"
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
- `/claims/46/basis`: add
  - new: "The CHANGELOG says to replace the complete tree in one operation. It does not say what happens to files a user edited in it and gives no backup instruction. The caution is the reasoning of this analysis."
- `/claims/46/basis_i18n/en`: add
  - new: "The CHANGELOG says to replace the complete tree in one operation. It does not say what happens to files a user edited in it and gives no backup instruction. The caution is the reasoning of this analysis."
- `/claims/46/basis_i18n/ja`: add
  - new: "CHANGELOG は、ツリー全体を一回の操作で置き換えるよう述べている。利用者が編集したファイルがどうなるかは書かれておらず、バックアップの指示もない。この注意はこの分析の推論である。"
- `/claims/46/claim_id`: add
  - new: "how-to-use-13"
- `/claims/46/evidence_refs/0`: add
  - new: "r1"
- `/claims/46/kind`: add
  - new: "INFERENCE"
- `/claims/46/text/en`: add
  - new: "Replacing the complete `dist/<harness>/` tree can overwrite files you changed inside it. If you edited files there, keep a copy first."
- `/claims/46/text/ja`: add
  - new: "`dist/<harness>/` ツリー全体を置き換えると、その中で自分が変更したファイルが上書きされる可能性がある。そこでファイルを編集している場合は、先にコピーを取っておく。"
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
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "The lifecycle has 33 stages and the retired artifact names are no longer used. Consumers must move to the new names, and a merge-copy upgrade must remove the stale runner."
  - new: "The lifecycle has 33 stages and the retired artifact names are no longer used. Consumers must move to the new names, and a merge-copy upgrade must remove the stale runner. This is new only for an install from before 2.6.124."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "ライフサイクルは 33 ステージになり、旧成果物名は廃止された。利用側は新しい名前へ移行し、マージコピーで更新した場合は古いランナーを削除する。"
  - new: "ライフサイクルは 33 ステージになり、旧成果物名は廃止された。利用側は新しい名前へ移行し、マージコピーで更新した場合は古いランナーを削除する。これは 2.6.124 より前のリリースから更新する場合にだけ新しい変更になる。"
- `/source_metadata/analysis/sections/how_to_use/12`: add
  - new: "how-to-use-13"
- `/source_metadata/analysis/sections/unknowns/2`: add
  - new: "unknowns-3"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "2d6af02cd96e216c401f5fe71a4c9c453f5ed6908d51129d22959936ad0e85ee"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-112"
- `/source_metadata/phase1_1_revision/feat004_fixes/1`: add
  - new: "F4 JA-117"
- ... 27 more in diff.json
