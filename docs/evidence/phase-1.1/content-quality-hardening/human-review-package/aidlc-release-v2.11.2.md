# aidlc-release-v2.11.2 (REVIEW_REQUIRED)

Old record hash: `1d542d2fe61dcafcf5f42d554fc2af43d607cbf3f3aec488e6173b45a4cd3493`
New record hash: `f0abb689fe4d3e23ea3a16659142b93ba16a6bdbe16a175a1d1acff8d75f7ece`
Old approved review digest: `dd7425cc4850bc74bee154ad43d94c2c81eec544fd16d53af408a73233424bd5`
New review digest: `f0abb689fe4d3e23ea3a16659142b93ba16a6bdbe16a175a1d1acff8d75f7ece`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-195, F4 JA-196, F4 JA-201, F4 JA-206, F4 JA-213): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 JA X-8, R6 JA X-9, R6 PAR O-3): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C5, R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, F4-JA-195, F4-JA-196, F4-JA-201, F4-JA-206, F4-JA-213, R3-EN-C5, R3-JA-S-L4, R4-JA-C7, R6-JA-X-8, R6-JA-X-9, R6-PAR-O-3

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (91 field changes; full list in candidates/aidlc-release-v2.11.2/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/ja`: change
  - old: "`--from` なしで実行したコピー済みプロジェクト自身の `config` は、ネイティブ `aidlc` インストールのリリースからはもう更新しません（条件は applicability 参照）。端末なしで実行すると `refreshing .claude needs the <version> release files` を出して終了コード 4 で終わります。2.11.1 では終了コード 0 でした。"
  - new: "`--from` なしで実行したコピー済みプロジェクト自身の `config` は、ネイティブ `aidlc` インストールのリリースからはもう更新しません（条件は「対象となる人」の項を参照）。端末なしで実行すると `refreshing .claude needs the <version> release files`(.claude の更新には <version> のリリースファイルが必要、という意味)を出して終了コード 4 で終わります。2.11.1 では終了コード 0 でした。"
- `/claims/10/text/ja`: change
  - old: "チャットから自分の設定ファイルでチェックを無効化・再有効化すると、あなたの言葉での平易な 1 行が返ります。別の設定ファイルがまだチェックを無効にしている場合は、再有効化のどの方法でも、そのファイルと解除コマンドが示されます。チャットからあなたの名前で無効化されたチェックは、どのツールでも 1 回通知されます。"
  - new: "チャットから自分の設定ファイルでチェックを無効化・再有効化すると、利用者の言葉での平易な 1 行が返ります。別の設定ファイルがまだチェックを無効にしている場合は、再有効化のどの方法でも、そのファイルと解除コマンドが示されます。チャットから利用者の名前で無効化されたチェックは、どのツールでも 1 回通知されます。"
- `/claims/11/text/ja`: change
  - old: "ステージの承認質問や AI-DLC 自身の質問では、返信が表示された選択肢に対して自由な言い回しで解釈され、記録には選択とあなたの言葉がそのまま残ります。入力した `3`、「finished」、ブロッキングチェックでの「fix them first」は理解され、コードプラン質問での Request Changes の `2` は何を変えるかを 1 回尋ね、番号付き質問での 1 文字の返信は 1 回確認されます（`Did you mean Approve or Request Changes?`）。"
  - new: "ステージの承認質問や AI-DLC 自身の質問では、返信が表示された選択肢に対して自由な言い回しで解釈され、記録には選択と利用者の言葉がそのまま残ります。入力した `3`、「finished」、ブロッキングチェックでの「fix them first」は理解され、コードプラン質問での Request Changes の `2` は何を変えるかを 1 回尋ね、番号付き質問での 1 文字の返信は 1 回確認されます（`Did you mean Approve or Request Changes?`）。"
- `/claims/13/text/ja`: change
  - old: "進行中の作業の横で入力した新しい言葉は、どこに属するかを明確に尋ねられます。単独の「yes」は別作業を始めず 3 つの選択肢のどれかを尋ね、「Separate new piece of work」は開始するプランの規模を示すか次にプランを選ぶよう促し、別プラン名だけの入力（`/aidlc workshop`）も解釈され、そのプランでの新規作業か今の作業の移行か不明なときは 1 回質問されます。 Other の回答には、述べた内容に応じたプランの再構成が提案され、何かが動く前にあなたへ示されます。"
  - new: "進行中の作業の横で入力した新しい言葉は、どこに属するかを明確に尋ねられます。単独の「yes」は別作業を始めず 3 つの選択肢のどれかを尋ね、「Separate new piece of work」は開始するプランの規模を示すか次にプランを選ぶよう促し、別プラン名だけの入力（`/aidlc workshop`）も解釈され、そのプランでの新規作業か今の作業の移行か不明なときは 1 回質問されます。 Other の回答には、述べた内容に応じたプランの再構成が提案され、何かが動く前に利用者へ示されます。"
- `/claims/16/text/ja`: change
  - old: "要約確認は、表示された要約に対するあなたの返信でのみ有効になります。エージェントは要約を表示してターンを終えるため、先に入力した「approve」や同じターンで記録された「Looks correct」はあなたの名前で確認したことにはなりません。返信の後に質問ファイルが書かれた場合は 1 回だけ再確認を求められることがあり、ループはしません。"
  - new: "要約確認は、表示された要約に対する利用者の返信でのみ有効になります。エージェントは要約を表示してターンを終えるため、先に入力した「approve」や同じターンで記録された「Looks correct」は利用者の名前で確認したことにはなりません。返信の後に質問ファイルが書かれた場合は 1 回だけ再確認を求められることがあり、ループはしません。"
- `/claims/17/text/ja`: change
  - old: "承認前の学習ステップは、そのステージでエージェントを修正した場合にのみ、保存する価値のある修正ごとに 1 回尋ねます（`You asked me to <your change>. Keep that for next time?`、選択肢は このプロジェクトで Yes、チームで Yes、No）。修正がなければ要約からそのまま Approve か Request Changes に進み、保存しなかったものがプロジェクトメモリに書かれることはありません。"
  - new: "承認前の学習ステップは、そのステージでエージェントを修正した場合にのみ、保存する価値のある修正ごとに 1 回尋ねます（`You asked me to <your change>. Keep that for next time?`、選択肢はこのプロジェクトで Yes、チームで Yes、No）。修正がなければ要約からそのまま Approve か Request Changes に進み、保存しなかったものがプロジェクトメモリに書かれることはありません。"
- `/claims/19/text/ja`: change
  - old: "記録には、あなたが決定時に述べた内容が残ります。開始した作業はあなたの言葉と間隔のまま記録され、各回答、要約確認、承認にはそれに対して与えた返信が保持されます。あなたのメッセージだけがあなたのものとして数えられ、Claude Code ヘルパーの引き渡し、Copilot による AI-DLC の Stop 通知のエコー、opencode のエディタで開いているファイルの通知、失敗または停止した Kiro ワークフローは、もうあなたの返信とは見なされません。 `$` を含む選択肢は書かれたとおりに記録され、AI-DLC 自身の復旧で作り直された Unit は、あなたの要求ではなく再実行として記
  - new: "記録には、利用者が決定時に述べた内容が残ります。開始した作業は利用者の言葉と間隔のまま記録され、各回答、要約確認、承認にはそれに対して与えた返信が保持されます。利用者のメッセージだけが利用者のものとして数えられ、Claude Code ヘルパーの引き渡し、Copilot による AI-DLC の Stop 通知のエコー、opencode のエディタで開いているファイルの通知、失敗または停止した Kiro ワークフローは、もう利用者の返信とは見なされません。 `$` を含む選択肢は書かれたとおりに記録され、AI-DLC 自身の復旧で作り直された Unit は、利用者の要求ではなく再実行として記
- `/claims/2/text/en`: change
  - old: "On Claude Code, an Amazon Bedrock answer given in `aidlc config` is now written to the git-ignored `.claude/settings.local.json`. `.claude/tools/data/harness.json` no longer holds the AWS profile, so a teammate does not inherit it and gets one warning that names `aidlc config providers`."
  - new: "On Claude Code, an Amazon Bedrock answer given in `aidlc config` is now written to the git-ignored `.claude/settings.local.json`. `.claude/tools/data/harness.json` no longer holds the AWS profile, so a teammate never inherits it, and a teammate's clone gets one warning that names `aidlc config prov
- `/claims/2/text/ja`: change
  - old: "Claude Code では、`aidlc config` で答えた Amazon Bedrock の設定が git 管理外の `.claude/settings.local.json` に書かれるようになりました。`.claude/tools/data/harness.json` は AWS プロファイルを保持しなくなり、チームメイトが引き継ぐことはなく、`aidlc config providers` を示す警告が 1 回出ます。"
  - new: "Claude Code では、`aidlc config` で答えた Amazon Bedrock の設定が git 管理外の `.claude/settings.local.json` に書かれるようになりました。`.claude/tools/data/harness.json` は AWS プロファイルを保持しなくなり、チームメイトが引き継ぐことはなく、チームメイトのクローンでは `aidlc config providers` を示す警告が 1 回出ます。"
- `/claims/22/text/ja`: change
  - old: "「<Stage> can't go ahead as things stand」という行き止まりの質問が大幅に減りました。要約確認が有効になった時点で開いていたゲートでの Approve は通り、レビューなしで実行されるステージではエージェント自身がゲートを開き、再試行しても完全なレビューが書かれなかったレビューは未完了として記録され作業が進みます。strict では、それ自身のフォルダの `.aidlc-source-paths.json` で除外したテストキャッシュが、Unit のないプランの承認をブロックしなくなりました。 ビルダーが質問を飛ばした並列の Functional Desi
  - new: "「<Stage> can't go ahead as things stand」という行き止まりの質問が大幅に減りました。要約確認が有効になった時点で開いていたゲートでの Approve は通り、レビューなしで実行されるステージではエージェント自身がゲートを開き、再試行しても完全なレビューが書かれなかったレビューは未完了として記録され作業が進みます。strict では、それ自身のフォルダの `.aidlc-source-paths.json` で除外したテストキャッシュが、Unit のないプランの承認をブロックしなくなりました。ビルダーが質問を飛ばした並列の Functional Desig
- `/claims/24/text/ja`: change
  - old: "承認前のレビュー要約は、レビューで見つかった内容を 1 回だけ述べます。記録には誰が決めたかが残ります。修正のために変更された指摘は `Changed after review`（Guard Policy が off または relaxed の場合。strict では変更されたファイルが再レビューされます）、あなたに示されなかった指摘（「Continue automatically」で承認された Unit や Unit 承認後に挙がった指摘）は `Approved autonomously`、「approve, but make sure R-03 gets handled」は `Fix r
  - new: "承認前のレビュー要約は、レビューで見つかった内容を 1 回だけ述べます。記録には誰が決めたかが残ります。修正のために変更された指摘は `Changed after review`（Guard Policy が off または relaxed の場合。strict では変更されたファイルが再レビューされます）、利用者に示されなかった指摘（「Continue automatically」で承認された Unit や Unit 承認後に挙がった指摘）は `Approved autonomously`、「approve, but make sure R-03 gets handled」は `Fix r
- `/claims/27/text/ja`: change
  - old: "ゲートでのチェック: 助言的チェックはレビュー前に完成した文書に対して実行されるため、エージェントが自分のミスを直し、トレーサビリティチェックは Requirements Analysis が書いたとおりに要件 ID を読みます。ブロッキングチェックで Fix findings を選ぶとエージェントが文書を直して再レビューを受け、Override はあなたのゲートを開き、実行できなかったチェック（スクリプトのクラッシュや `tsconfig.json` のない型チェック）は 1 回伝えられ、合格ではなく実行不能と記録されます。 実際の欠落がないのにトレーサビリティの指摘を出すゲートは大幅に減
  - new: "ゲートでのチェック: 助言的チェックはレビュー前に完成した文書に対して実行されるため、エージェントが自分のミスを直し、トレーサビリティチェックは Requirements Analysis が書いたとおりに要件 ID を読みます。ブロッキングチェックで Fix findings を選ぶとエージェントが文書を直して再レビューを受け、Override は利用者のゲートを開き、実行できなかったチェック（スクリプトのクラッシュや `tsconfig.json` のない型チェック）は 1 回伝えられ、合格ではなく実行不能と記録されます。実際の欠落がないのにトレーサビリティの指摘を出すゲートは大幅に減り
- `/claims/28/text/ja`: change
  - old: "プランの切り替えは続行します。ステージ実行中のスコープ切り替えは同じターンで続行し、「switch this to the express plan」は `--scope` と同様にその場で切り替わります。承認と切り替えを兼ねた返信は同じターンで承認を記録し、スキップして後で戻すよう頼んだステージはプランに戻り、スキップは取り消しがいつまで有効か（「until the work moves past it」）を伝えます。 追加またはスキップしたばかりのステージを取り消すとプランは元の状態に戻り、「Continue automatically」では自分の `/aidlc --skip` や `
  - new: "プランの切り替えは続行します。ステージ実行中のスコープ切り替えは同じターンで続行し、「switch this to the express plan」は `--scope` と同様にその場で切り替わります。承認と切り替えを兼ねた返信は同じターンで承認を記録し、スキップして後で戻すよう頼んだステージはプランに戻り、スキップは取り消しがいつまで有効か（「until the work moves past it」）を伝えます。追加またはスキップしたばかりのステージを取り消すとプランは元の状態に戻り、「Continue automatically」では自分の `/aidlc --skip` や `-
- `/claims/33/text/ja`: change
  - old: "開始と再開: リクエスト付きでスキップまたは追加したステージ（`/aidlc --skip requirements-analysis <request>`）はプランに残ります。作業のないプロジェクトでの単独の `/aidlc` はエラーではなく「Tell me what to build and I'll start it.」と表示し、`/aidlc --resume` はクローン内に未完了の作業が 1 つだけなら尋ねずに再開します。git の競合が AI-DLC の記録に残る pull では、あなたの側で続行し、相手側を取るための git コマンドを示します。"
  - new: "開始と再開: リクエスト付きでスキップまたは追加したステージ（`/aidlc --skip requirements-analysis <request>`）はプランに残ります。作業のないプロジェクトでの単独の `/aidlc` はエラーではなく「Tell me what to build and I'll start it.」と表示し、`/aidlc --resume` はクローン内に未完了の作業が 1 つだけなら尋ねずに再開します。git の競合が AI-DLC の記録に残る pull では、利用者の側で続行し、相手側を取るための git コマンドを示します。"
- `/claims/35/text/ja`: change
  - old: "Unit: Unit のステップの Redo は、他の Unit の完了済み作業を保ったまま最初からやり直し、そのプランは 1 回あなたに戻されます。Unit を 1 つずつ構築しているときの `/aidlc --skip functional-design` は、以降のすべての Unit でそれをスキップし、作業にない Unit を指すジャンプや redo はどの Unit かを尋ねます。"
  - new: "Unit: Unit のステップの Redo は、他の Unit の完了済み作業を保ったまま最初からやり直し、そのプランは 1 回利用者に戻されます。Unit を 1 つずつ構築しているときの `/aidlc --skip functional-design` は、以降のすべての Unit でそれをスキップし、作業にない Unit を指すジャンプや redo はどの Unit かを尋ねます。"
- `/claims/37/text/ja`: change
  - old: "あなたのファイルはあなたのもの: README、LICENSE、docs、設定がすでにある新規プロジェクトフォルダでは、依頼があるかビルドに必要でない限りそれらに触れないよう Code Generation に指示されます。承認質問(または各 Unit のチェックポイント)は、作業前からあったファイルのうちビルドが変更または削除したものを(既存のコードでは、コードでないファイルだけ)、git にコピーがある場合は元に戻す git コマンド付きで示し、委任されたエージェントの指示は、スタッシュ、リセット、チェックアウトでの上書き、作業ツリーのクリーンを禁じます。"
  - new: "利用者のファイルは利用者のもの: README、LICENSE、docs、設定がすでにある新規プロジェクトフォルダでは、依頼があるかビルドに必要でない限りそれらに触れないよう Code Generation に指示されます。承認質問(または各 Unit のチェックポイント)は、作業前からあったファイルのうちビルドが変更または削除したものを(既存のコードでは、コードでないファイルだけ)、git にコピーがある場合は元に戻す git コマンド付きで示し、委任されたエージェントの指示は、スタッシュ、リセット、チェックアウトでの上書き、作業ツリーのクリーンを禁じます。"
- `/claims/39/text/ja`: change
  - old: "Code Generation より前にエージェントがあなたのファイルを編集した場合、あなたの選択後の最初のステップか次の承認で、元に戻す方法（例: `git checkout HEAD -- src/app.js`）とともに 1 回示され、ファイルが新規である、または変更を取り消せないことも伝えられます。何もブロックされません。"
  - new: "Code Generation より前にエージェントが利用者のファイルを編集した場合、利用者の選択後の最初のステップか次の承認で、元に戻す方法（例: `git checkout HEAD -- src/app.js`）とともに 1 回示され、ファイルが新規である、または変更を取り消せないことも伝えられます。何もブロックされません。"
- `/claims/42/text/ja`: change
  - old: "`/aidlc intent add-repo <name> [--url <address>]` は任意のステージで作業にリポジトリを追加し、まだない場合はあなた自身の git と認証情報でクローンします。strict で Units Generation がすでに承認されている場合は、その Unit が引き続き有効かを 1 回尋ねます。`/aidlc intent set-repos <name,...>` は対象集合を絞り込み、`aidlc system workspace-sync` はクローンアドレス内の認証情報を `***` で表示します。"
  - new: "`/aidlc intent add-repo <name> [--url <address>]` は任意のステージで作業にリポジトリを追加し、まだない場合は利用者自身の git と認証情報でクローンします。strict で Units Generation がすでに承認されている場合は、その Unit が引き続き有効かを 1 回尋ねます。`/aidlc intent set-repos <name,...>` は対象集合を絞り込み、`aidlc system workspace-sync` はクローンアドレス内の認証情報を `***` で表示します。"
- `/claims/45/text/en`: change
  - old: "Codex CLI: on models with Codex's second question box, AI-DLC asks in the box that stays open until you answer. On Windows, hooks trusted with Trust all count as trusted, so setup stops asking. A `config.toml` that cannot be read gets its own repair line, and on Linux and macOS a trust entry left o
  - new: "Codex CLI: on models with Codex's second question box, AI-DLC asks in the box that stays open until you answer. On Windows, hooks trusted with Trust all count as trusted, so setup stops asking. A `config.toml` that cannot be read gets its own repair line, and on Linux and macOS a project's trust en
- `/claims/45/text/ja`: change
  - old: "Codex CLI: Codex の 2 つ目の質問ボックスを持つモデルでは、AI-DLC は回答するまで開いたままのボックスで質問します。Windows では Trust all で信頼されたフックが信頼済みとして扱われ、セットアップが質問しなくなります。読めない `config.toml` には専用の修復行が表示され、Linux と macOS では古いフックバージョンのまま残った信頼エントリに通常の信頼ステップが適用されます。"
  - new: "Codex CLI: Codex の 2 つ目の質問ボックスを持つモデルでは、AI-DLC は回答するまで開いたままのボックスで質問します。Windows では Trust all で信頼されたフックが信頼済みとして扱われ、セットアップが質問しなくなります。読めない `config.toml` には専用の修復行が表示され、Linux と macOS では、プロジェクトの信頼エントリが古いフックバージョンのまま残っていて、別のプロジェクトの信頼エントリが最新のあいだは信頼済みと読まれていた場合に、通常の信頼ステップが適用されます。"
- `/claims/5/text/ja`: change
  - old: "コアのステージを自スコープに追加したプラグインを削除すると、出荷時のステージが戻り、次の `aidlc config` が通ります。プラグインの削除や更新、リフレッシュでは、プラグイン自身の行の隣にあなたが書いたステージ行が残り、`plugin select --harness-dir <dir>` は指定したインストールを変更します。"
  - new: "コアのステージを自スコープに追加したプラグインを削除すると、出荷時のステージが戻り、次の `aidlc config` が通ります。プラグインの削除や更新、リフレッシュでは、プラグイン自身の行の隣に利用者が書いたステージ行が残り、`plugin select --harness-dir <dir>` は指定したインストールを変更します。"
- `/claims/50/text/ja`: change
  - old: "Windows: AI が起動したまま残した開発サーバーは AI が停止し、あなたが残したものは各ステップを約 10 秒待たせて停止方法を 1 行示します。プロジェクトフォルダが AI-DLC の記録に対して深すぎる場合（75 文字以上）、`aidlc config` と doctor が 1 回伝え、短いフォルダ名と、無効な側に応じて Windows の長いパスまたは `git config --global core.longpaths true` を示します。バイトオーダーマーク付きで書かれたファイルは書かれたとおりに読まれます。"
  - new: "Windows: AI が起動したまま残した開発サーバーは AI が停止し、利用者が残したものは各ステップを約 10 秒待たせて停止方法を 1 行示します。プロジェクトフォルダが AI-DLC の記録に対して深すぎる場合（75 文字以上）、`aidlc config` と doctor が 1 回伝え、短いフォルダ名と、無効な側に応じて Windows の長いパスまたは `git config --global core.longpaths true` を示します。バイトオーダーマーク付きで書かれたファイルは書かれたとおりに読まれます。"
- `/claims/51/text/ja`: change
  - old: "2.11.2 のエントリは、2.11.1 以降にマージされたユーザーに見える変更（あなたの言葉での返信の解釈、行き止まりのゲートの減少、続行するプラン切り替えとジャンプ、多数リポジトリの Reverse Engineering、並列構築、`aidlc config --yes`、ハーネスごとの修正）をまとめ、「Compatibility: breaking for scripts」と表示されています。"
  - new: "2.11.2 のエントリは、2.11.1 以降にマージされたユーザーに見える変更（利用者の言葉での返信の解釈、行き止まりのゲートの減少、続行するプラン切り替えとジャンプ、多数リポジトリの Reverse Engineering、並列構築、`aidlc config --yes`、ハーネスごとの修正）をまとめ、「Compatibility: breaking for scripts」と表示されています。"
- `/claims/53/text/en`: change
  - old: "A CI job that took Bedrock settings from the committed project must now set that environment in the shared `settings.json` itself and answer keep current, and a script that read the profile from `harness.json` reads `aidlc config providers --show --json` instead. The CHANGELOG names these as affect
  - new: "A CI job that took Bedrock settings from the committed project must now set the same Bedrock environment settings in the shared `settings.json` itself and answer \"keep current\" (the CHANGELOG line does not say which prompt this answers), and a script that read the profile from `harness.json` read
- `/claims/53/text/ja`: change
  - old: "コミット済みプロジェクトから Bedrock 設定を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、keep current と答える必要があり、`harness.json` からプロファイルを読んでいたスクリプトは代わりに `aidlc config providers --show --json` を読みます。CHANGELOG は、Claude Code の Amazon Bedrock 設定をコミット済みプロジェクトから取るスクリプトや CI ジョブが影響を受けると述べています。"
  - new: "コミット済みプロジェクトから Bedrock 設定を取っていた CI ジョブは、同じ Bedrock の環境設定を共有の `settings.json` 自体に書き、「keep current」(現在の設定を維持)と答える(どの質問への答えかは CHANGELOG の行に書かれていない)必要があり、`harness.json` からプロファイルを読んでいたスクリプトは代わりに `aidlc config providers --show --json` を読みます。CHANGELOG は、Claude Code の Amazon Bedrock 設定をコミット済みプロジェクトから取るスクリプ
- `/claims/54/basis_i18n/en`: add
  - new: "The CHANGELOG states the script changes for any script or CI job without naming a CI product. Applying them to AWS pipelines is a reasoning step; no AWS environment was used."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI 製品名を挙げずに、あらゆるスクリプトや CI ジョブ向けのスクリプト変更を述べている。これを AWS パイプラインに当てはめるのは推論の段階であり、AWS 環境は使用していない。"
- `/claims/54/contextual/applicability_conditions/1/en`: change
  - old: "The copied-project refresh behavior matters only on a machine that also has a native aidlc."
  - new: "Exit 4: a copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, exits 4 when run without a terminal. It does not say whether other runs exit 4."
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
  - new: "Any CI runner, including an AWS-hosted one, that drives AI-DLC without a terminal could fall under the same script changes. The separate conditions are listed below. The two script changes behind this inference (the exit 4 of a copied project's `config` and the missing `AIDLC_UNATTENDED=1`) name no
- `/claims/54/text/ja`: change
  - old: "AWS 上のものを含め、端末なしで AI-DLC を動かす CI ランナーには、同じスクリプト変更が当てはまる可能性があります。`AIDLC_UNATTENDED=1` を設定せず、自律的な Construction でもない実行は、人が操作しているものとして扱われ、エージェントが止まるとターンが終わり、AI-DLC の Stop hook が作業を引き継いで続けることはなくなります。コピー済みプロジェクト自身の `config` を `--from` なしで、`.aidlc-version` で pin していないプロジェクトで、ネイティブの `aidlc` もある `AIDLC_RUNT
  - new: "AWS 上のものを含め、端末なしで AI-DLC を動かす CI ランナーには、同じスクリプト変更が当てはまる可能性があります。個別の条件は下に挙げます。この推論の元になる 2 件のスクリプト変更(コピー済みプロジェクトの `config` が終了コード 4 になること、`AIDLC_UNATTENDED=1` が必要になること)は AWS のサービスに言及していません。上の Bedrock の変更は言及しています。"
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
  - new: "If a CI job took Bedrock from the committed settings, set the same Bedrock environment settings in the shared `settings.json` itself and answer \"keep current\" (the CHANGELOG line does not say which prompt this answers)."
- `/claims/62/text/ja`: change
  - old: "コミット済み設定から Bedrock を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、keep current と答えます。"
  - new: "コミット済み設定から Bedrock を取っていた CI ジョブは、その環境を共有の `settings.json` 自体に設定し、「keep current」と答えます。"
- `/claims/69/text/ja`: change
  - old: "git にコピーがある場合に、ビルドが変更したファイルを戻すには、承認質問が示す git コマンドを使います。Code Generation より前にエージェントが編集したファイルは、選択後の最初のステップか次の承認で、戻し方とともに示されます(例: `git checkout HEAD -- src/app.js`)。このコマンドはファイルを最後にコミットした状態に戻し、そのファイルの未コミットの編集は破棄されます。ファイルにあなたの未コミットの変更があった場合、その変更は元に戻せず、ステップにもそう示されます。"
  - new: "git にコピーがある場合に、ビルドが変更したファイルを戻すには、承認質問が示す git コマンドを使います。Code Generation より前にエージェントが編集したファイルは、選択後の最初のステップか次の承認で、戻し方とともに示されます(例: `git checkout HEAD -- src/app.js`)。このコマンドはファイルを最後にコミットした状態に戻し、そのファイルの未コミットの編集は破棄されます。ファイルに利用者の未コミットの変更があった場合、その変更は元に戻せず、ステップにもそう示されます。"
- `/claims/72/text/en`: change
  - old: "The exit 4 applies only to a copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, when run without a terminal."
  - new: "The CHANGELOG states the exit 4 for a copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, when run without a terminal. It does not say whether other runs exit 4."
- `/claims/72/text/ja`: change
  - old: "終了コード 4 になるのは、`--from` なしのコピー済みプロジェクト自身の `config` を、`.aidlc-version` のピンがないプロジェクトで、ネイティブ `aidlc` があり `AIDLC_RUNTIME_ROOT` が未設定のマシンで、端末なしで実行した場合に限られます。"
  - new: "CHANGELOG が終了コード 4 を述べているのは、`--from` なしのコピー済みプロジェクト自身の `config` を、`.aidlc-version` のピンがないプロジェクトで、ネイティブ `aidlc` があり `AIDLC_RUNTIME_ROOT` が未設定のマシンで、端末なしで実行した場合です。他の実行が終了コード 4 になるかどうかは書かれていません。"
- `/claims/79/text/ja`: change
  - old: "キー、トークン、パスワードのマスクは形式によるものだけです。「my password is hunter2」のような平文はそのまま保存され、あなたのメッセージからエージェントが書く文書はマスクされず、このリリースより前に書かれた記録は書き換えられません。"
  - new: "キー、トークン、パスワードのマスクは形式によるものだけです。「my password is hunter2」のような平文はそのまま保存され、利用者のメッセージからエージェントが書く文書はマスクされず、このリリースより前に書かれた記録は書き換えられません。"
- `/claims/89/text/ja`: change
  - old: "あなたに示されなかったゲートについて、そのチャットにあなたの返信がないまま報告された承認は記録されず、質問があなたに届きます。誤ったレビュアーが署名したレビューはエージェントを差し戻し、別のヘルパーがレビュアーの代わりに書いたレビューは、Cursor CLI を除くすべてのツールであなたに伝えられます。"
  - new: "利用者に示されなかったゲートについて、そのチャットに利用者の返信がないまま報告された承認は記録されず、質問が利用者に届きます。誤ったレビュアーが署名したレビューはエージェントを差し戻し、別のヘルパーがレビュアーの代わりに書いたレビューは、Cursor CLI を除くすべてのツールで利用者に伝えられます。"
- `/claims/93/basis`: add
  - new: "The CHANGELOG says the CI job sets that environment in the shared `settings.json` itself. It does not say what the environment contains or warn about secrets. The caution is the reasoning of this analysis, because a committed file is visible to everyone who can read the repository."
- `/claims/93/basis_i18n/en`: add
  - new: "The CHANGELOG says the CI job sets that environment in the shared `settings.json` itself. It does not say what the environment contains or warn about secrets. The caution is the reasoning of this analysis, because a committed file is visible to everyone who can read the repository."
- `/claims/93/basis_i18n/ja`: add
  - new: "CHANGELOG は、CI ジョブがその環境設定を共有の `settings.json` 自体に書くと述べている。環境設定の中身も、秘密情報への注意も書かれていない。この注意は、コミットされたファイルがリポジトリを読める全員に見えることからの、この分析の推論である。"
- `/claims/93/claim_id`: add
  - new: "how-to-use-13"
- `/claims/93/evidence_refs/0`: add
  - new: "r89"
- `/claims/93/kind`: add
  - new: "INFERENCE"
- `/claims/93/text/en`: add
  - new: "Do not put access keys or other secrets into the shared, committed `settings.json` when you move a CI job's Bedrock environment there. Provide them to the job the way your CI provides secrets."
- `/claims/93/text/ja`: add
  - new: "CI ジョブの Bedrock 環境設定をコミットされる共有の `settings.json` に移すときは、アクセスキーなどの秘密情報をそこに書かない。秘密情報は、利用中の CI が秘密情報を渡す方法でジョブに渡す。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "スクリプトにとって破壊的です。`--from` なしのコピー済みプロジェクトの `config` は 2.11.1 では終了コード 0 でしたが、終了コード 4 になることがあります。`AIDLC_UNATTENDED=1` のない実行は、エージェントが止まるとターンが終わります。"
  - new: "スクリプトにとって破壊的です：`--from` なしのコピー済みプロジェクトの `config` は 2.11.1 では終了コード 0 でしたが、終了コード 4 になることがあり、また `AIDLC_UNATTENDED=1` のない実行は、エージェントが止まるとターンが終わります。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "Fixes for affected scripts: add `--download` or `--from`, set `AIDLC_UNATTENDED=1`, read the profile with `aidlc config providers --show --json`, and, in a CI job that took Bedrock from the committed settings, set that environment in the shared `settings.json` itself and answer keep current. A proj
  - new: "Fixes for affected scripts: add `--download` or `--from`, set `AIDLC_UNATTENDED=1`, read the profile with `aidlc config providers --show --json`, and, in a CI job that took Bedrock from the committed settings, set the same Bedrock environment settings in the shared `settings.json` itself and answer
- ... 31 more in diff.json
