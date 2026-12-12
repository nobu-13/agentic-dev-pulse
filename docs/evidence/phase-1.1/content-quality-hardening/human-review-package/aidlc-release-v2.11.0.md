# aidlc-release-v2.11.0 (REVIEW_REQUIRED)

Old record hash: `e12f4fd5bde41e5df32e95f59abf16f22969c4565a50f0ec4afe029e3e5e0743`
New record hash: `72dcc8a72d2008a57401abeba55b9a7e9a0ebaac4fd6b212f34916dc33632e37`
Old approved review digest: `a687257fc7a9458911c7133ebdb307b483b4311a816f24e97f249e98f6c6a4c8`
New review digest: `72dcc8a72d2008a57401abeba55b9a7e9a0ebaac4fd6b212f34916dc33632e37`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 10 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L5, JA P-06, JA P-08): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L5, R1-JA-P-06, R1-JA-P-08

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 10 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1 and round 2 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (58 field changes; full list in candidates/aidlc-release-v2.11.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/13/text/ja`: change
  - old: "Kiro では、`kiro-ide` インストールが ひとつの `.kiro/` ツリーから Kiro IDE 1.x と Kiro CLI の v3 エンジンの両方に対応するようになり、`aidlc config --harness kiro-ide`(または `--harness kiro`)で Kiro プロジェクトを ふたつのインストール間でその場で切り替えられる。Kiro CLI では、setup がセッションモデルを尋ね、プリセットの effort と共に個人の Kiro 設定に保存し、ネイティブインストールでも `/aidlc --doctor`、`--version`、`--
  - new: "Kiro では、`kiro-ide` インストールがひとつの `.kiro/` ツリーから Kiro IDE 1.x と Kiro CLI の v3 エンジンの両方に対応するようになり、`aidlc config --harness kiro-ide`(または `--harness kiro`)で Kiro プロジェクトをふたつのインストール間でその場で切り替えられる。Kiro CLI では、setup がセッションモデルを尋ね、プリセットの effort と共に個人の Kiro 設定に保存し、ネイティブインストールでも `/aidlc --doctor`、`--version`、`--he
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
- `/claims/22/basis_i18n/en`: add
  - new: "The CHANGELOG states the resume, answer-from-any-chat and finished-Unit behaviors. Which teams benefit most is a consideration and not a statement of the source."
- `/claims/22/basis_i18n/ja`: add
  - new: "CHANGELOG は、再開、任意のチャットからの回答、完了した Unit の動作を述べている。どのチームが最も恩恵を受けるかは検討事項であり、ソースの記述ではない。"
- `/claims/28/text/ja`: change
  - old: "ツールが AI-DLC のフックを実行していない場合は、最初のメッセージが示すそのツール固有の ひとつの手順に従う。"
  - new: "ツールが AI-DLC のフックを実行していない場合は、最初のメッセージが示すそのツール固有のひとつの手順に従う。"
- `/claims/29/text/ja`: change
  - old: "`enterprise` 以外でサポートエージェントを ひとつの作業に戻すには、`/aidlc --collaborators on` を入力する。"
  - new: "`enterprise` 以外でサポートエージェントをひとつの作業に戻すには、`/aidlc --collaborators on` を入力する。"
- `/claims/30/text/ja`: change
  - old: "Kiro プロジェクトを ふたつのインストール間で切り替えるには、`aidlc config --harness kiro-ide`(または `--harness kiro`)を実行する。"
  - new: "Kiro プロジェクトをふたつのインストール間で切り替えるには、`aidlc config --harness kiro-ide`(または `--harness kiro`)を実行する。"
- `/claims/34/basis_i18n/en`: add
  - new: "The CHANGELOG states the retirement, the failure and the pointer to next. Changing scripts before updating is the integration agent's recommendation, and which scripts use the call is not stated."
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
  - new: "Construction は完了した作業を保持する。完了した Unit は、スコープ変更、Unit 単位とステージ単位の切り替え、チェックポイントのオン/オフ、ジャンプ、ひとつの Unit のステップのやり直しをまたいでも完了のままで、ジャンプで戻った場合は利用者が指定した部分だけがやり直される。承認済みの Unit は新しいクローンでも承認済みのままで、中断したビルドは止まった位置から再開する。未完了のレビューに対しても `Approved. The <Stage> review did not finish.` と答えれば承認できる(条件は適用条件の項目を参照)。Unit をひとつずつ構
- `/claims/45/text/ja`: change
  - old: "チームメモリが Guard Policy を strict に固定している場合、未完了のレビューに対する承認はできない。Unit ごとのステージ承認を ひとつの質問でまとめる動作は、Unit を ひとつずつ構築し Unit チェックポイントをオフにしている場合にのみ適用される。"
  - new: "チームメモリが Guard Policy を strict に固定している場合、未完了のレビューに対する承認はできない。Unit ごとのステージ承認をひとつの質問でまとめる動作は、Unit をひとつずつ構築し Unit チェックポイントをオフにしている場合にのみ適用される。"
- `/claims/5/text/ja`: change
  - old: "ツールが AI-DLC のフック(hooks)を実行していない場合、最初のメッセージで停止し、承認が記録されないまま進むのではなく、そのツール固有の ひとつの手順が示される。Codex では `/hooks` を入力してすべて信頼し、VS Code ではフォルダーで Chat: Use Hooks をオンにし、Kiro CLI では `/agent` を入力して aidlc を選び、Kiro IDE ではフォルダーを信頼してウィンドウを再読み込みする。setup と doctor も同じ手順を示し、Copilot のチャットはフックが一度も実行されていないことを伝える。エージェントはファイル
  - new: "ツールが AI-DLC のフック(hooks)を実行していない場合、最初のメッセージで停止し、承認が記録されないまま進むのではなく、そのツール固有のひとつの手順が示される。Codex では `/hooks` を入力してすべて信頼し、VS Code ではフォルダーで Chat: Use Hooks をオンにし、Kiro CLI では `/agent` を入力して aidlc を選び、Kiro IDE ではフォルダーを信頼してウィンドウを再読み込みする。setup と doctor も同じ手順を示し、Copilot のチャットはフックが一度も実行されていないことを伝える。エージェントはファイル作
- `/claims/52/basis_i18n/en`: add
  - new: "Inferred from the stated change of default from strict to off and from the statement that a team memory with Mode: strict still wins. The CHANGELOG does not say what Guard Policy off skips in practice."
- `/claims/52/basis_i18n/ja`: add
  - new: "strict から off へのデフォルト変更と、Mode: strict を持つチームメモリが引き続き優先されるという記述から推測したものである。Guard Policy off が実際に何を省略するかは CHANGELOG に書かれていない。"
- `/claims/7/text/ja`: change
  - old: "リフレッシュはチーム自身のファイルを保持する。`.claude/settings.json` ではプロジェクトの hooks、permissions、`statusLine` が残り、Codex のリフレッシュは `.codex/config.toml` の AI-DLC のキーだけを変更し、`opencode.json` には AI-DLC のエントリだけが追加される。`.gitignore` の AI-DLC 部分はチームのルールの後ろに置かれる ひとつの `# AI-DLC: local working files` ブロックになり、Windows の改行コードのクローンで confi
  - new: "リフレッシュはチーム自身のファイルを保持する。`.claude/settings.json` ではプロジェクトの hooks、permissions、`statusLine` が残り、Codex のリフレッシュは `.codex/config.toml` の AI-DLC のキーだけを変更し、`opencode.json` には AI-DLC のエントリだけが追加される。`.gitignore` の AI-DLC 部分はチームのルールの後ろに置かれるひとつの `# AI-DLC: local working files` ブロックになり、Windows の改行コードのクローンで config
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "Three changes break scripts: `--reapprove` is retired, a composed plan writes no scope file, and `install.ps1` on Windows under UAC changed together with `-Yes` and `AIDLC_ALLOW_ADMIN_INSTALL`."
  - new: "Three changes break scripts: `--reapprove` is retired, a composed plan writes no scope file, and `install.ps1` on Windows under UAC now warns and asks, so a non-interactive run needs `-Yes`, and `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "スクリプトを壊す変更が みっつある。`--reapprove` の廃止、構成プランがスコープファイルを書き出さなくなったこと、UAC 下の Windows `install.ps1` の変更(`-Yes` と `AIDLC_ALLOW_ADMIN_INSTALL` を含む)である。"
  - new: "スクリプトを壊す変更がみっつある。`--reapprove` の廃止、構成プランがスコープファイルを書き出さなくなったこと、UAC 下の Windows `install.ps1` が警告して確認する方式に変わったこと(非対話実行には `-Yes` が必要で、`AIDLC_ALLOW_ADMIN_INSTALL` は読み取られなくなった)である。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off."
  - new: "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off. The earlier default for `security-patch` and `infra` was `strict`, so they now start with a weaker guard unless team mem
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。"
  - new: "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。以前の既定は `security-patch` と `infra` が `strict` だったため、これらはチームメモリに `Mode: strict` がない限り、弱いガードで始まる。`Mode: strict` がある場合は、引き続きそちらが優先される。"
- `/source_metadata/analysis/quick_summary/6/text/ja`: change
  - old: "AI-DLC のフックを実行していないツールは最初のメッセージで ひとつの手順を示して停止し、AI-DLC 自身のコマンドは挙げられたハーネスで権限プロンプトなしに実行される。"
  - new: "AI-DLC のフックを実行していないツールは最初のメッセージでひとつの手順を示して停止し、AI-DLC 自身のコマンドは挙げられたハーネスで権限プロンプトなしに実行される。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "e12f4fd5bde41e5df32e95f59abf16f22969c4565a50f0ec4afe029e3e5e0743"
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
  - new: "independent-review-round-2"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L5"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-06"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "JA P-08"
- `/source_metadata/phase1_1_revision/round1_fixes/3`: add
  - new: "EN O-L1 title"
- `/summary/en`: change
  - old: "AI-DLC 2.11.0 rolls up user-facing changes since 2.10.0. The behavior below is as the CHANGELOG describes it and was not run. Update with `aidlc update` and `aidlc config --yes`. Three changes break scripts. Outside `enterprise`, new work starts with Guard Policy `off` and the lead agent only."
  - new: "AI-DLC 2.11.0 rolls up user-facing changes since 2.10.0. The behavior below is as the CHANGELOG describes it and was not run. Update with `aidlc update` and `aidlc config --yes`. Three changes break scripts. Outside `enterprise`, new work starts with Guard Policy `off` and the lead agent only. This
- `/summary/ja`: change
  - old: "AI-DLC 2.11.0 は 2.10.0 以降の利用者向け変更をまとめたリリースである。以下の動作は CHANGELOG の記述どおりであり、実行して確認したものではない。`aidlc update` と `aidlc config --yes` で更新する。スクリプトを壊す変更が みっつある。`enterprise` 以外では、新規作業は Guard Policy `off` とリードエージェントのみで始まる。"
  - new: "AI-DLC 2.11.0 は 2.10.0 以降の利用者向け変更をまとめたリリースである。以下の動作は CHANGELOG の記述どおりであり、実行して確認したものではない。`aidlc update` と `aidlc config --yes` で更新する。スクリプトを壊す変更がみっつある。`enterprise` 以外では、新規作業は Guard Policy `off` とリードエージェントのみで始まる。これは `security-patch` と `infra` の以前の既定 `strict` を下げる変更である。"
- `/title/en`: change
  - old: "AI-DLC v2.11.0: Main technical changes"
  - new: "AI-DLC v2.11.0: Three script-breaking changes, Guard Policy off outside enterprise"
- `/title/ja`: change
  - old: "AI-DLC v2.11.0: 主な技術的変更"
  - new: "AI-DLC v2.11.0: スクリプトを壊す変更 3 件、enterprise 以外で Guard Policy は off"
