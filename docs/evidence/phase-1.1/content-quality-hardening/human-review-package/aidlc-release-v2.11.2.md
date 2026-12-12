# aidlc-release-v2.11.2 (REVIEW_REQUIRED)

Old record hash: `1d542d2fe61dcafcf5f42d554fc2af43d607cbf3f3aec488e6173b45a4cd3493`
New record hash: `69ce3a71273914def8eef5920064335d1077d6e18bfd94262bea5dc213e45cc4`
Old approved review digest: `dd7425cc4850bc74bee154ad43d94c2c81eec544fd16d53af408a73233424bd5`
New review digest: `69ce3a71273914def8eef5920064335d1077d6e18bfd94262bea5dc213e45cc4`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C5, R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R3-EN-C5, R3-JA-S-L4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (46 field changes; full list in candidates/aidlc-release-v2.11.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/17/text/ja`: change
  - old: "承認前の学習ステップは、そのステージでエージェントを修正した場合にのみ、保存する価値のある修正ごとに 1 回尋ねます（`You asked me to <your change>. Keep that for next time?`、選択肢は このプロジェクトで Yes、チームで Yes、No）。修正がなければ要約からそのまま Approve か Request Changes に進み、保存しなかったものがプロジェクトメモリに書かれることはありません。"
  - new: "承認前の学習ステップは、そのステージでエージェントを修正した場合にのみ、保存する価値のある修正ごとに 1 回尋ねます（`You asked me to <your change>. Keep that for next time?`、選択肢はこのプロジェクトで Yes、チームで Yes、No）。修正がなければ要約からそのまま Approve か Request Changes に進み、保存しなかったものがプロジェクトメモリに書かれることはありません。"
- `/claims/22/text/ja`: change
  - old: "「<Stage> can't go ahead as things stand」という行き止まりの質問が大幅に減りました。要約確認が有効になった時点で開いていたゲートでの Approve は通り、レビューなしで実行されるステージではエージェント自身がゲートを開き、再試行しても完全なレビューが書かれなかったレビューは未完了として記録され作業が進みます。strict では、それ自身のフォルダの `.aidlc-source-paths.json` で除外したテストキャッシュが、Unit のないプランの承認をブロックしなくなりました。 ビルダーが質問を飛ばした並列の Functional Desi
  - new: "「<Stage> can't go ahead as things stand」という行き止まりの質問が大幅に減りました。要約確認が有効になった時点で開いていたゲートでの Approve は通り、レビューなしで実行されるステージではエージェント自身がゲートを開き、再試行しても完全なレビューが書かれなかったレビューは未完了として記録され作業が進みます。strict では、それ自身のフォルダの `.aidlc-source-paths.json` で除外したテストキャッシュが、Unit のないプランの承認をブロックしなくなりました。ビルダーが質問を飛ばした並列の Functional Desig
- `/claims/27/text/ja`: change
  - old: "ゲートでのチェック: 助言的チェックはレビュー前に完成した文書に対して実行されるため、エージェントが自分のミスを直し、トレーサビリティチェックは Requirements Analysis が書いたとおりに要件 ID を読みます。ブロッキングチェックで Fix findings を選ぶとエージェントが文書を直して再レビューを受け、Override はあなたのゲートを開き、実行できなかったチェック（スクリプトのクラッシュや `tsconfig.json` のない型チェック）は 1 回伝えられ、合格ではなく実行不能と記録されます。 実際の欠落がないのにトレーサビリティの指摘を出すゲートは大幅に減
  - new: "ゲートでのチェック: 助言的チェックはレビュー前に完成した文書に対して実行されるため、エージェントが自分のミスを直し、トレーサビリティチェックは Requirements Analysis が書いたとおりに要件 ID を読みます。ブロッキングチェックで Fix findings を選ぶとエージェントが文書を直して再レビューを受け、Override はあなたのゲートを開き、実行できなかったチェック（スクリプトのクラッシュや `tsconfig.json` のない型チェック）は 1 回伝えられ、合格ではなく実行不能と記録されます。実際の欠落がないのにトレーサビリティの指摘を出すゲートは大幅に減り
- `/claims/28/text/ja`: change
  - old: "プランの切り替えは続行します。ステージ実行中のスコープ切り替えは同じターンで続行し、「switch this to the express plan」は `--scope` と同様にその場で切り替わります。承認と切り替えを兼ねた返信は同じターンで承認を記録し、スキップして後で戻すよう頼んだステージはプランに戻り、スキップは取り消しがいつまで有効か（「until the work moves past it」）を伝えます。 追加またはスキップしたばかりのステージを取り消すとプランは元の状態に戻り、「Continue automatically」では自分の `/aidlc --skip` や `
  - new: "プランの切り替えは続行します。ステージ実行中のスコープ切り替えは同じターンで続行し、「switch this to the express plan」は `--scope` と同様にその場で切り替わります。承認と切り替えを兼ねた返信は同じターンで承認を記録し、スキップして後で戻すよう頼んだステージはプランに戻り、スキップは取り消しがいつまで有効か（「until the work moves past it」）を伝えます。追加またはスキップしたばかりのステージを取り消すとプランは元の状態に戻り、「Continue automatically」では自分の `/aidlc --skip` や `-
- `/claims/53/text/en`: change
  - old: "A CI job that took Bedrock settings from the committed project must now set that environment in the shared `settings.json` itself and answer keep current, and a script that read the profile from `harness.json` reads `aidlc config providers --show --json` instead. The CHANGELOG names these as affect
  - new: "A CI job that took Bedrock settings from the committed project must now set that environment in the shared `settings.json` itself and answer \"keep current\", and a script that read the profile from `harness.json` reads `aidlc config providers --show --json` instead. The CHANGELOG names these as af
- `/claims/53/text/ja`: change
  - old: "コミット済みプロジェクトから Bedrock 設定を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、keep current と答える必要があり、`harness.json` からプロファイルを読んでいたスクリプトは代わりに `aidlc config providers --show --json` を読みます。CHANGELOG は、Claude Code の Amazon Bedrock 設定をコミット済みプロジェクトから取るスクリプトや CI ジョブが影響を受けると述べています。"
  - new: "コミット済みプロジェクトから Bedrock 設定を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、「keep current」と答える必要があり、`harness.json` からプロファイルを読んでいたスクリプトは代わりに `aidlc config providers --show --json` を読みます。CHANGELOG は、Claude Code の Amazon Bedrock 設定をコミット済みプロジェクトから取るスクリプトや CI ジョブが影響を受けると述べています。"
- `/claims/54/basis_i18n/en`: add
  - new: "The CHANGELOG states the script changes for any script or CI job without naming a CI product. Applying them to AWS pipelines is a reasoning step; no AWS environment was used."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI 製品名を挙げずに、あらゆるスクリプトや CI ジョブ向けのスクリプト変更を述べている。これを AWS パイプラインに当てはめるのは推論の段階であり、AWS 環境は使用していない。"
- `/claims/54/contextual/applicability_conditions/1/en`: change
  - old: "The copied-project refresh behavior matters only on a machine that also has a native aidlc."
  - new: "Exit 4: a copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, exits 4 when run without a terminal."
- `/claims/54/contextual/applicability_conditions/1/ja`: change
  - old: "コピー済みプロジェクトの更新の挙動は、ネイティブ aidlc があるマシンにのみ関係します。"
  - new: "終了コード 4: コピー済みプロジェクト自身の `config` を `--from` なしで、`.aidlc-version` で pin していないプロジェクトで、ネイティブの `aidlc` もあり `AIDLC_RUNTIME_ROOT` 未設定のマシンから端末なしで実行すると、終了コード 4 になります。"
- `/claims/54/contextual/applicability_conditions/2/en`: change
  - old: "The job does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction."
  - new: "The job does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction. Such a run is treated as a person driving, so when the agent stops the turn ends and the Stop hook no longer carries the work on."
- `/claims/54/contextual/applicability_conditions/2/ja`: change
  - old: "ジョブが `AIDLC_UNATTENDED=1` を設定しておらず、自律的な Construction でもない場合です。"
  - new: "ジョブが `AIDLC_UNATTENDED=1` を設定しておらず、自律的な Construction でもない場合です。この実行は人が操作しているものとして扱われ、エージェントが止まるとターンが終わり、AI-DLC の Stop hook が作業を引き継いで続けることはなくなります。"
- `/claims/54/text/en`: change
  - old: "Any CI runner, including an AWS-hosted one, that drives AI-DLC without a terminal could fall under the same script changes. A run that does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction is treated as a person driving, so when the agent stops the turn ends and the Stop hook no l
  - new: "Any CI runner, including an AWS-hosted one, that drives AI-DLC without a terminal could fall under the same script changes. The separate conditions are listed below. The CHANGELOG names no AWS service."
- `/claims/54/text/ja`: change
  - old: "AWS 上のものを含め、端末なしで AI-DLC を動かす CI ランナーには、同じスクリプト変更が当てはまる可能性があります。`AIDLC_UNATTENDED=1` を設定せず、自律的な Construction でもない実行は、人が操作しているものとして扱われ、エージェントが止まるとターンが終わり、AI-DLC の Stop hook が作業を引き継いで続けることはなくなります。コピー済みプロジェクト自身の `config` を `--from` なしで、`.aidlc-version` で pin していないプロジェクトで、ネイティブの `aidlc` もある `AIDLC_RUNT
  - new: "AWS 上のものを含め、端末なしで AI-DLC を動かす CI ランナーには、同じスクリプト変更が当てはまる可能性があります。個別の条件は下に挙げます。変更記録は AWS のサービスに言及していません。"
- `/claims/56/basis_i18n/en`: add
  - new: "The CHANGELOG lists each harness fix separately and does not say that approval behavior is now the same across tools; the cross-tool reading is the author's inference and no tool was run. That some per-tool differences remain follows from the fixes being listed per harness."
- `/claims/56/basis_i18n/ja`: add
  - new: "CHANGELOG はハーネスごとの修正を個別に列挙しており、承認の動作がツール間で同じになったとは述べていない。ツール間で同じとする読み方はこの分析の推論であり、どのツールも実行していない。ツールごとの差異が残るという点は、修正がハーネスごとに列挙されていることから導かれる。"
- `/claims/57/basis_i18n/en`: add
  - new: "Follows from the stated change that the Bedrock answer goes to the git-ignored `.claude/settings.local.json` and that a teammate never inherits the profile. Nothing was run."
- `/claims/57/basis_i18n/ja`: add
  - new: "Bedrock の回答が git 管理対象外の `.claude/settings.local.json` に書かれ、チームメンバーがそのプロファイルを継承しないという記述から導かれる。何も実行していない。"
- `/claims/58/basis_i18n/en`: add
  - new: "Combines the entry that Reverse Engineering now reaches its gate in many-repository workspaces with the entry that add-repo works at any stage. The combination is the integration reading; no workspace was run."
- `/claims/58/basis_i18n/ja`: add
  - new: "Reverse Engineering が多数のリポジトリを持つワークスペースでもゲートに到達するようになった項目と、add-repo がどの段階でも動作する項目を組み合わせたものである。この組み合わせはこの分析の解釈であり、ワークスペースは実行していない。"
- `/claims/62/text/en`: change
  - old: "If a CI job took Bedrock from the committed settings, set that environment in the shared `settings.json` itself and answer keep current."
  - new: "If a CI job took Bedrock from the committed settings, set that environment in the shared `settings.json` itself and answer \"keep current\"."
- `/claims/62/text/ja`: change
  - old: "コミット済み設定から Bedrock を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、keep current と答えます。"
  - new: "コミット済み設定から Bedrock を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、「keep current」と答えます。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "Fixes for affected scripts: add `--download` or `--from`, set `AIDLC_UNATTENDED=1`, read the profile with `aidlc config providers --show --json`, and, in a CI job that took Bedrock from the committed settings, set that environment in the shared `settings.json` itself and answer keep current. A proj
  - new: "Fixes for affected scripts: add `--download` or `--from`, set `AIDLC_UNATTENDED=1`, read the profile with `aidlc config providers --show --json`, and, in a CI job that took Bedrock from the committed settings, set that environment in the shared `settings.json` itself and answer \"keep current\". A 
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "影響を受けるスクリプトの対応は、`--download` または `--from` を付ける、`AIDLC_UNATTENDED=1` を設定する、`aidlc config providers --show --json` でプロファイルを読む、コミット済みの設定から Bedrock を取っていた CI ジョブでは、その環境を共有の `settings.json` 自体に設定して keep current と答える、です。2.11.1 で設定したプロジェクトでは、設定した人が `aidlc config providers` をもう一度答えるまで、値は共有の設定に残ります。"
  - new: "影響を受けるスクリプトの対応は、`--download` または `--from` を付ける、`AIDLC_UNATTENDED=1` を設定する、`aidlc config providers --show --json` でプロファイルを読む、コミット済みの設定から Bedrock を取っていた CI ジョブでは、その環境を共有の `settings.json` 自体に設定して「keep current」と答える、です。2.11.1 で設定したプロジェクトでは、設定した人が `aidlc config providers` をもう一度答えるまで、値は共有の設定に残ります。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "1d542d2fe61dcafcf5f42d554fc2af43d607cbf3f3aec488e6173b45a4cd3493"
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
  - new: "independent-review-round-3"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C5"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-L4"
- `/title/en`: change
  - old: "AI-DLC v2.11.2: Main technical changes"
  - new: "AI-DLC v2.11.2: Script-breaking changes in config, unattended turns and Bedrock settings"
- `/title/ja`: change
  - old: "AI-DLC v2.11.2: 主な技術的変更"
  - new: "AI-DLC v2.11.2: config、無人実行のターン、Bedrock 設定でスクリプトを壊す変更"
