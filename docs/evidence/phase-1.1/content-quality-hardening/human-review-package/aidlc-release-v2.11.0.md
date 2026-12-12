# aidlc-release-v2.11.0 (REVIEW_REQUIRED)

Old record hash: `e12f4fd5bde41e5df32e95f59abf16f22969c4565a50f0ec4afe029e3e5e0743`
New record hash: `6be7266e14c33e8325866dd477b5dec7e7d3b0eec063114770308d5e9bc9dd39`
Old approved review digest: `a687257fc7a9458911c7133ebdb307b483b4311a816f24e97f249e98f6c6a4c8`
New review digest: `6be7266e14c33e8325866dd477b5dec7e7d3b0eec063114770308d5e9bc9dd39`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 10 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L5, JA P-06): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 6 independent review text fixes (R6 EN 11, R6 EN 6, R6 JA X-9, R6 PAR O-3, R6 PAR O-4): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 JA C-M1): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-1): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-L4, R3 JA S-M2): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L5, R1-JA-P-06, R3-JA-S-L4, R3-JA-S-M2, R4-EN-S-1, R5-JA-C-M1, R6-EN-11, R6-EN-6, R6-JA-X-9, R6-PAR-O-3, R6-PAR-O-4

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 10 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (98 field changes; full list in candidates/aidlc-release-v2.11.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/text/ja`: change
  - old: "新しいセッションでの単独の `/aidlc` は、進行中の作業を続行し、Resume / Redo / Jump / Start Fresh のメニューは出ない。新しいクローンでは、コミット済みの作業を示して 一度の回答で再開できる。次のものは直ちに実行され、それぞれ元に戻す方法を示す 一行が付く: `/aidlc --skip <stage>`、`--add <stage>`、スコープ変更、チャットで述べた Construction の設定(\"turn checkpoints off\"、\"build one unit at a time\")、一時停止中の作業に対して入力した設定。新
  - new: "新しいセッションでの単独の `/aidlc` は、進行中の作業を続行し、Resume / Redo / Jump / Start Fresh のメニューは出ない。新しいクローンでは、コミット済みの作業を示して一度の回答で再開できる。次のものは直ちに実行され、それぞれ元に戻す方法を示す一行が付く: `/aidlc --skip <stage>`、`--add <stage>`、スコープ変更、チャットで述べた Construction の設定(\"turn checkpoints off\"、\"build one unit at a time\")、一時停止中の作業に対して入力した設定。新しい
- `/claims/13/text/ja`: change
  - old: "Kiro では、`kiro-ide` インストールが ひとつの `.kiro/` ツリーから Kiro IDE 1.x と Kiro CLI の v3 エンジンの両方に対応するようになり、`aidlc config --harness kiro-ide`(または `--harness kiro`)で Kiro プロジェクトを ふたつのインストール間でその場で切り替えられる。Kiro CLI では、setup がセッションモデルを尋ね、プリセットの effort と共に個人の Kiro 設定に保存し、ネイティブインストールでも `/aidlc --doctor`、`--version`、`--
  - new: "Kiro では、`kiro-ide` インストールが1つの `.kiro/` ツリーから Kiro IDE 1.x と Kiro CLI の v3 エンジンの両方に対応するようになり、`aidlc config --harness kiro-ide`(または `--harness kiro`)で Kiro プロジェクトを2つのインストール間でその場で切り替えられる。Kiro CLI では、setup がセッションモデルを尋ね、プリセットの effort と共に個人の Kiro 設定に保存し、ネイティブインストールでも `/aidlc --doctor`、`--version`、`--help
- `/claims/15/text/ja`: change
  - old: "GitHub Copilot では、VS Code で AI-DLC 自身のコマンドが Allow のクリックなしで実行され、すべてのステップが VS Code の 20,000 文字のターミナル結果に収まり、Windows プロジェクトは VS Code の ふた通りのドライブレター表記をまたいで続行でき、承認後にチャットが先へ進み、ステージランナーは利用者が入力したときだけ起動する。Cursor は利用者のプロンプトを破棄せず、チャットがどの作業にあるかを一度伝え、プロジェクトが git リポジトリの外にあることを知らせ、バックグラウンドエージェントをフォアグラウンドのワークフローから切
  - new: "GitHub Copilot では、VS Code で AI-DLC 自身のコマンドが Allow のクリックなしで実行され、すべてのステップが VS Code の 20,000 文字のターミナル結果に収まり、Windows プロジェクトは VS Code のふた通りのドライブレター表記をまたいで続行でき、承認後にチャットが先へ進み、ステージランナーは利用者が入力したときだけ起動する。Cursor は利用者のプロンプトを破棄せず、チャットがどの作業にあるかを一度伝え、プロジェクトが git リポジトリの外にあることを知らせ、バックグラウンドエージェントをフォアグラウンドのワークフローから切り
- `/claims/16/text/ja`: change
  - old: "長い実行で運ぶ量が減った。Claude Code、Codex CLI、Kiro CLI、Kiro IDE、opencode では、ステップはチャットがすでに保持しているルールを再送せずに指し示し、各ハーネスは自身のツール指示だけを同梱し、Code Generation は生成ファイルごとに助言的な linter と型チェックのセンサーを実行しなくなった(型チェックは Build and Test では引き続き実行される)。レビューの拒否も減った。エンジンが各ステージの所見リストを保持するため、決定済みの所見は言い換えられたり再度尋ねられたりせず、空のプレースホルダー行や紛れ込んだ `##` 
  - new: "長い実行で運ぶ量が減った。Claude Code、Codex CLI、Kiro CLI、Kiro IDE、opencode では、ステップはチャットがすでに保持しているルールを再送せずに指し示し、各ハーネスは自身のツール指示だけを同梱し、Code Generation は生成ファイルごとに助言的な linter と型チェックのセンサー(自動で実行されるチェックを指す語。CHANGELOG は定義していない)を実行しなくなった(型チェックは Build and Test では引き続き実行される)。レビューの拒否も減った。エンジンが各ステージの所見リストを保持するため、決定済みの所見は言い換えら
- `/claims/18/basis_i18n/en`: add
  - new: "The CHANGELOG states that infra was strict and the default is now off, and that a team memory with Mode: strict wins. Linking the infra scope to AWS infrastructure work is an assumption."
- `/claims/18/basis_i18n/ja`: add
  - new: "CHANGELOG は、infra が strict だったがデフォルトが off になったこと、Mode: strict を持つチームメモリが優先されることを述べている。infra スコープを AWS インフラ作業に結び付けるのは仮定である。"
- `/claims/19/basis_i18n/en`: add
  - new: "The CHANGELOG states the minimum Kiro versions for the kiro-ide install. That a team uses Kiro for AWS development is an assumption."
- `/claims/19/basis_i18n/ja`: add
  - new: "CHANGELOG は kiro-ide のインストールに必要な Kiro の最小バージョンを述べている。チームが AWS 開発に Kiro を使っているというのは仮定である。"
- `/claims/20/basis_i18n/en`: add
  - new: "The CHANGELOG marks these three changes as breaking for scripts. Whether any AWS pipeline calls these commands is not stated and is assumed here."
- `/claims/20/basis_i18n/ja`: add
  - new: "CHANGELOG は、これら 3 つの変更をスクリプトにとって破壊的変更としている。AWS パイプラインがこれらのコマンドを呼び出しているかどうかは書かれておらず、ここでは仮定している。"
- `/claims/20/contextual/reasoning/ja`: change
  - old: "みっつの項目がスクリプトに対する破壊的変更とされているため、これらを直接呼び出すパイプラインには変更が必要になる。"
  - new: "3つの項目がスクリプトに対する破壊的変更とされているため、これらを直接呼び出すパイプラインには変更が必要になる。"
- `/claims/22/basis_i18n/en`: add
  - new: "The CHANGELOG states the resume, answer-from-any-chat and finished-Unit behaviors. Which teams benefit most is a consideration and not a statement of the source."
- `/claims/22/basis_i18n/ja`: add
  - new: "CHANGELOG は、再開、任意のチャットからの回答、完了した Unit の動作を述べている。どのチームが最も恩恵を受けるかは検討事項であり、ソースの記述ではない。"
- `/claims/28/text/ja`: change
  - old: "ツールが AI-DLC のフックを実行していない場合は、最初のメッセージが示すそのツール固有の ひとつの手順に従う。"
  - new: "ツールが AI-DLC のフックを実行していない場合は、最初のメッセージが示すそのツール固有の1つの手順に従う。"
- `/claims/29/text/ja`: change
  - old: "`enterprise` 以外でサポートエージェントを ひとつの作業に戻すには、`/aidlc --collaborators on` を入力する。"
  - new: "`enterprise` 以外でサポートエージェントを1つの作業に戻すには、`/aidlc --collaborators on` を入力する。"
- `/claims/30/text/ja`: change
  - old: "Kiro プロジェクトを ふたつのインストール間で切り替えるには、`aidlc config --harness kiro-ide`(または `--harness kiro`)を実行する。"
  - new: "Kiro プロジェクトを2つのインストール間で切り替えるには、`aidlc config --harness kiro-ide`(または `--harness kiro`)を実行する。"
- `/claims/34/basis`: change
  - old: "The CHANGELOG states the retirement, the failure and the pointer to next. Changing scripts before updating is the integration agent's recommendation, and which scripts use the call is not stated."
  - new: "The CHANGELOG states the retirement, the failure and the pointer to next. Changing scripts before updating is a recommendation of this analysis, and which scripts use the call is not stated."
- `/claims/34/basis_i18n/en`: add
  - new: "The CHANGELOG states the retirement, the failure and the pointer to next. Changing scripts before updating is a recommendation of this analysis, and which scripts use the call is not stated."
- `/claims/34/basis_i18n/ja`: add
  - new: "CHANGELOG は廃止、失敗、next への案内を述べている。更新前にスクリプトを変更することはこの分析による推奨であり、どのスクリプトがその呼び出しを使っているかは書かれていない。"
- `/claims/35/basis_i18n/en`: add
  - new: "The CHANGELOG states that composed plans write no scope file and that the save command writes one. Which scripts depend on the old behavior is not stated."
- `/claims/35/basis_i18n/ja`: add
  - new: "CHANGELOG は、composed プランがスコープファイルを書かず、save コマンドが書くと述べている。どのスクリプトが古い動作に依存しているかは書かれていない。"
- `/claims/36/basis_i18n/en`: add
  - new: "The CHANGELOG states that a non-interactive run stops unless it passes -Yes and that the variable is no longer read. Which automation is affected is not stated."
- `/claims/36/basis_i18n/ja`: add
  - new: "CHANGELOG は、非対話実行は -Yes を渡さない限り停止し、その変数はもう読まれないと述べている。どの自動化が影響を受けるかは書かれていない。"
- `/claims/37/basis_i18n/en`: add
  - new: "The CHANGELOG states the version string the command reports. Using it as an update check is a consideration and not a statement of the source."
- `/claims/37/basis_i18n/ja`: add
  - new: "CHANGELOG はコマンドが報告するバージョン文字列を述べている。これを更新確認に使うことは検討事項であり、ソースの記述ではない。"
- `/claims/38/basis_i18n/en`: add
  - new: "The CHANGELOG says a team memory holding Mode: strict still wins over the new default. Using it as a way to keep the earlier behavior is a reading of that statement, not a documented procedure."
- `/claims/38/basis_i18n/ja`: add
  - new: "CHANGELOG は、Mode: strict を持つチームメモリが新しいデフォルトより優先されると述べている。これを以前の動作を保つ方法として使うのは、その記述の解釈であり、文書化された手順ではない。"
- `/claims/4/text/ja`: change
  - old: "Construction は完了した作業を保持する。完了した Unit は、スコープ変更、Unit 単位とステージ単位の切り替え、チェックポイントのオン/オフ、ジャンプ、ひとつの Unit のステップのやり直しをまたいでも完了のままで、ジャンプで戻った場合は利用者が指定した部分だけがやり直される。承認済みの Unit は新しいクローンでも承認済みのままで、中断したビルドは止まった位置から再開する。未完了のレビューに対しても `Approved. The <Stage> review did not finish.` と答えれば承認できる(条件は適用条件の項目を参照)。Unit を ひとつずつ
  - new: "Construction は完了した作業を保持する。完了した Unit は、スコープ変更、Unit 単位とステージ単位の切り替え、チェックポイントのオン/オフ、ジャンプ、1つの Unit のステップのやり直しをまたいでも完了のままで、ジャンプで戻った場合は利用者が指定した部分だけがやり直される。承認済みの Unit は新しいクローンでも承認済みのままで、中断したビルドは止まった位置から再開する。未完了のレビューに対しても `Approved. The <Stage> review did not finish.` と答えれば承認できる(条件は「対象となる人」の項にある。strict ロック下
- `/claims/44/text/ja`: change
  - old: "オプションなしの `aidlc update` が古いリリースを決してインストールしないという規則が現れるのは、安定版のマシンが新しいプレビューを実行している場合で、何も変更されず、先へ進む 2 通りの方法(`aidlc update --channel stable` または `aidlc config --channel preview`)が示される。"
  - new: "`--channel` なしの `aidlc update` が古いリリースを決してインストールしないという規則が現れるのは、安定版のマシンが新しいプレビューを実行している場合で、何も変更されず、先へ進む 2 通りの方法(`aidlc update --channel stable` または `aidlc config --channel preview`)が示される。"
- `/claims/45/text/ja`: change
  - old: "チームメモリが Guard Policy を strict に固定している場合、未完了のレビューに対する承認はできない。Unit ごとのステージ承認を ひとつの質問でまとめる動作は、Unit を ひとつずつ構築し Unit チェックポイントをオフにしている場合にのみ適用される。"
  - new: "チームメモリが Guard Policy を strict に固定している場合、未完了のレビューに対する承認はできない。Unit ごとのステージ承認を1つの質問でまとめる動作は、Unit を1つずつ構築し Unit チェックポイントをオフにしている場合にのみ適用される。"
- `/claims/5/text/ja`: change
  - old: "ツールが AI-DLC のフック(hooks)を実行していない場合、最初のメッセージで停止し、承認が記録されないまま進むのではなく、そのツール固有の ひとつの手順が示される。Codex では `/hooks` を入力してすべて信頼し、VS Code ではフォルダーで Chat: Use Hooks をオンにし、Kiro CLI では `/agent` を入力して aidlc を選び、Kiro IDE ではフォルダーを信頼してウィンドウを再読み込みする。setup と doctor も同じ手順を示し、Copilot のチャットはフックが一度も実行されていないことを伝える。エージェントはファイル
  - new: "ツールが AI-DLC のフック(hooks)を実行していない場合、最初のメッセージで停止し、承認が記録されないまま進むのではなく、そのツール固有の1つの手順が示される。Codex では `/hooks` を入力してすべて信頼し、VS Code ではフォルダーで Chat: Use Hooks をオンにし、Kiro CLI では `/agent` を入力して aidlc を選び、Kiro IDE ではフォルダーを信頼してウィンドウを再読み込みする。setup と doctor も同じ手順を示し、Copilot のチャットはフックが一度も実行されていないことを伝える。エージェントはファイル作業
- `/claims/52/basis`: change
  - old: "Inferred from the stated change of default from strict to off and from the statement that a team memory with Mode: strict still wins. The CHANGELOG does not say what Guard Policy off skips in practice."
  - new: "Inferred from the stated change of default from strict to off and from the statement that a team memory with Mode: strict still wins. The CHANGELOG does not list what Guard Policy off skips. The Guard Policy entry of the official glossary (quoted on this site's package page) says the setting decide
- `/claims/52/basis_i18n/en`: add
  - new: "Inferred from the stated change of default from strict to off and from the statement that a team memory with Mode: strict still wins. The CHANGELOG does not list what Guard Policy off skips. The Guard Policy entry of the official glossary (quoted on this site's package page) says the setting decide
- `/claims/52/basis_i18n/ja`: add
  - new: "strict から off へのデフォルト変更と、Mode: strict を持つチームメモリが引き続き優先されるという記述から推測したものである。Guard Policy off が何を省略するかは CHANGELOG に列挙されていない。公式用語集の Guard Policy の項(このサイトのパッケージページに引用)は、この設定が、ガードをどこまで効かせないでおくか(入力が変わったときに承認をやり直すか、どのフェンスが有効なままか)を決めるとしている。"
- `/claims/56/text/en`: change
  - old: "The CHANGELOG does not say which guard behaviors Guard Policy `off` turns off or how it interacts with scope-specific sensors. It states only the change of default values."
  - new: "The CHANGELOG does not say which guard behaviors Guard Policy `off` turns off or how it interacts with scope-specific sensors. It states only the change of default values. The Guard Policy entry of the official glossary (quoted on this site's package page) says the setting decides whether a changed
- `/claims/56/text/ja`: change
  - old: "CHANGELOG は、Guard Policy `off` がどのガード動作を無効にするか、またスコープ固有のセンサーとどう相互作用するかを述べていない。述べているのは既定値の変更だけである。"
  - new: "CHANGELOG は、Guard Policy `off` がどのガード動作を無効にするか、またスコープ固有のセンサーとどう相互作用するかを述べていない。述べているのは既定値の変更だけである。公式用語集の Guard Policy の項(このサイトのパッケージページに引用)は、この設定が、入力が変わったときに承認をやり直すか、どのフェンスが有効なままかを決めるとしている。"
- `/claims/60/claim_id`: add
  - new: "security-considerations-5"
- `/claims/60/evidence_refs/0`: add
  - new: "r13"
- `/claims/60/kind`: add
  - new: "FACT"
- `/claims/60/scope`: add
  - new: "CHANGED_IN_VERSION"
- `/claims/60/text/en`: add
  - new: "At a terminal, `aidlc uninstall` and `aidlc system versions prune` now say what they remove and proceed with no `[y/N]` question. Without a terminal they still need `--yes`."
- `/claims/60/text/ja`: add
  - new: "端末では、`aidlc uninstall` と `aidlc system versions prune` は、削除対象を示したうえで `[y/N]` の質問なしに進むようになった。端末がない場合は、引き続き `--yes` が必要である。"
- `/claims/61/claim_id`: add
  - new: "security-considerations-6"
- `/claims/61/evidence_refs/0`: add
  - new: "r22"
- `/claims/61/evidence_refs/1`: add
  - new: "e25"
- `/claims/61/kind`: add
  - new: "FACT"
- `/claims/61/scope`: add
  - new: "CHANGED_IN_VERSION"
- `/claims/61/text/en`: add
  - new: "On Windows, `install.ps1` in a \"Run as administrator\" window under UAC now warns and asks instead of refusing. A non-interactive run there stops unless it passes `-Yes`, and `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read."
- `/claims/61/text/ja`: add
  - new: "Windows では、UAC 下の「管理者として実行」ウィンドウでの `install.ps1` は、拒否する代わりに警告して確認するようになった。そこでの非対話実行は `-Yes` を渡さない限り停止し、`AIDLC_ALLOW_ADMIN_INSTALL` は読み取られなくなった。"
- `/claims/7/text/ja`: change
  - old: "リフレッシュはチーム自身のファイルを保持する。`.claude/settings.json` ではプロジェクトの hooks、permissions、`statusLine` が残り、Codex のリフレッシュは `.codex/config.toml` の AI-DLC のキーだけを変更し、`opencode.json` には AI-DLC のエントリだけが追加される。`.gitignore` の AI-DLC 部分はチームのルールの後ろに置かれる ひとつの `# AI-DLC: local working files` ブロックになり、Windows の改行コードのクローンで confi
  - new: "リフレッシュはチーム自身のファイルを保持する。`.claude/settings.json` ではプロジェクトの hooks、permissions、`statusLine` が残り、Codex のリフレッシュは `.codex/config.toml` の AI-DLC のキーだけを変更し、`opencode.json` には AI-DLC のエントリだけが追加される。`.gitignore` の AI-DLC 部分はチームのルールの後ろに置かれる1つの `# AI-DLC: local working files` ブロックになり、Windows の改行コードのクローンで config 
- `/claims/8/text/ja`: change
  - old: "オプションなしの `aidlc update` は、実行中のものより古いリリースを決してインストールしない。`gh` がインストールされていても更新確認は速いままである。端末上では、`aidlc uninstall` と `aidlc system versions prune` は削除対象を示したうえで `[y/N]` の質問なしに進む。Windows では、拡張子のない `bin\\aidlc` ランチャーにより Git Bash が `aidlc` を見つけられ、2.10.0 に戻したマシンは再び先のバージョンへ切り替えられる。停止したコマンドが残したロックは PID が再利用されてい
  - new: "`--channel` なしの `aidlc update` は、実行中のものより古いリリースを決してインストールしない。`gh` がインストールされていても更新確認は速いままである。端末上では、`aidlc uninstall` と `aidlc system versions prune` は削除対象を示したうえで `[y/N]` の質問なしに進む。Windows では、拡張子のない `bin\\aidlc` ランチャーにより Git Bash が `aidlc` を見つけられ、2.10.0 に戻したマシンは再び先のバージョンへ切り替えられる。停止したコマンドが残したロックは PID が
- `/claims/9/text/ja`: change
  - old: "返信は、すべての質問(ステージゲート、要約確認、Unit チェックポイント、ガード質問)で利用者自身の言葉として読まれる。\"approved\"、数字、\"looks fine but rename the handler\" はそれぞれ言葉どおりに処理され、記録される回答は利用者が書いた内容を保つ。質問はどのチャットからでも答えられ、Claude Code や Codex の質問ボックスでの選択はそのまま保持され(ひとつのボックスで複数の質問に答えられる)、すでに保持された返信は再度尋ねられず、\"How would you like to answer them?\" は作業ごとに一度
  - new: "返信は、すべての質問(ステージゲート、要約確認、Unit チェックポイント、ガード質問)で利用者自身の言葉として読まれる。\"approved\"、数字、\"looks fine but rename the handler\" はそれぞれ言葉どおりに処理され、記録される回答は利用者が書いた内容を保つ。質問はどのチャットからでも答えられ、Claude Code や Codex の質問ボックスでの選択はそのまま保持され(1つのボックスで複数の質問に答えられる)、すでに保持された返信は再度尋ねられず、\"How would you like to answer them?\" は作業ごとに一度だ
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "Three changes break scripts: `--reapprove` is retired, a composed plan writes no scope file, and `install.ps1` on Windows under UAC changed together with `-Yes` and `AIDLC_ALLOW_ADMIN_INSTALL`."
  - new: "Three changes break scripts: `--reapprove` is retired, a composed plan writes no scope file, and `install.ps1` on Windows under UAC now warns and asks, so a non-interactive run needs `-Yes`, and `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "スクリプトを壊す変更が みっつある。`--reapprove` の廃止、構成プランがスコープファイルを書き出さなくなったこと、UAC 下の Windows `install.ps1` の変更(`-Yes` と `AIDLC_ALLOW_ADMIN_INSTALL` を含む)である。"
  - new: "スクリプトを壊す変更が3つある。`--reapprove` の廃止、構成プランがスコープファイルを書き出さなくなったこと、UAC 下の Windows `install.ps1` が警告して確認する方式に変わったこと(非対話実行には `-Yes` が必要で、`AIDLC_ALLOW_ADMIN_INSTALL` は読み取られなくなった)である。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off."
  - new: "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off. The earlier default for `security-patch` and `infra` was `strict`, so they now start with a weaker guard unless team mem
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。"
  - new: "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。以前の既定は `security-patch` と `infra` が `strict` だったため、これらはチームメモリに `Mode: strict` がない限り、弱いガードで始まる。`Mode: strict` がある場合は、引き続きそちらが優先される。"
- ... 38 more in diff.json
