# aidlc-release-v2.11.1 (REVIEW_REQUIRED)

Old record hash: `477339f878de4002b8acf69a727caa26ef5aad93dc187e547f8d163d6cb9a150`
New record hash: `71d69248511cd80742ae5c39f4afc07d462abc5f18526b7329563137612ea496`
Old approved review digest: `9b498daf63a1134072b4e710439c6d35dc8530945fbca601e52b270f0426db51`
New review digest: `71d69248511cd80742ae5c39f4afc07d462abc5f18526b7329563137612ea496`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 EN-136, F4 EN-138, F4 JA-185, F4 JA-186, F4 JA-192): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 JA X-9, R6 PAR O-9): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C7): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-11, R4 JA C7, R4 JA C9): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C18, R3 EN C8, R3 JA S-L4): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, F4-EN-136, F4-EN-138, F4-JA-185, F4-JA-186, F4-JA-192, R3-EN-C18, R3-EN-C8, R3-JA-S-L4, R4-EN-S-11, R4-JA-C7, R4-JA-C9, R5-EN-C7, R6-JA-X-9, R6-PAR-O-9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (106 field changes; full list in candidates/aidlc-release-v2.11.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/11/text/en`: change
  - old: "Breaking for scripts (2): `aidlc plugin build` of a plugin that AI-DLC does not ship now names the host plugin by its manifest `name` and its catalogue by `aidlc.marketplace` (the plugin's name if omitted), no longer `aidlc-<name>` in `aidlc-plugins`. A script that installs the build output as `aid
  - new: "Breaking for scripts (2): `aidlc plugin build` of a plugin that AI-DLC does not ship now names the host plugin by its manifest `name` and its catalog by `aidlc.marketplace` (the plugin's name if omitted), no longer `aidlc-<name>` in `aidlc-plugins`. A script that installs the build output as `aidlc
- `/claims/11/text/ja`: change
  - old: "スクリプトに対する破壊的変更(2): AI-DLC が同梱しないプラグインに対する `aidlc plugin build` は、ホストプラグインを manifest の `name`、カタログを `aidlc.marketplace`(省略時はプラグイン名)で命名し、`aidlc-plugins` 内の `aidlc-<name>` ではなくなった。ビルド出力を `aidlc-<name>@aidlc-plugins` としてインストールするスクリプトは `<name>@<catalogue>` に変える必要がある。"
  - new: "スクリプトに対する破壊的変更(2): AI-DLC が同梱しないプラグインに対する `aidlc plugin build` は、ホストプラグインを manifest の `name`、カタログを `aidlc.marketplace`(省略時はプラグイン名)で命名し、`aidlc-plugins` 内の `aidlc-<name>` ではなくなった。ビルド出力を `aidlc-<name>@aidlc-plugins` としてインストールするスクリプトは `<name>@<catalog>` に変える必要がある。"
- `/claims/12/text/en`: change
  - old: "Breaking for scripts (3): a plugin's own folder (`dist/plugins/<name>/<harness>` in a checkout, `plugins/<name>/<harness>` in the copy runtime) no longer carries a `marketplace.json`. A script that runs `/plugin marketplace add` or `codex plugin marketplace add` on that path, as the 2.11.0 test-pro
  - new: "Breaking for scripts (3): a plugin's own folder (`dist/plugins/<name>/<harness>` in a checkout, `plugins/<name>/<harness>` in the copy runtime) no longer carries a `marketplace.json`. A script that runs `/plugin marketplace add` or `codex plugin marketplace add` on that path, as the 2.11.0 test-pro
- `/claims/16/text/en`: change
  - old: "`install.sh` and `aidlc uninstall` take an opt-in `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) for containers and CI jobs where root is the only user. Without it, and under `sudo`, root is still refused. A project's `.env` file no longer reaches the engine or the tools it starts, and the native engine
  - new: "`install.sh` and `aidlc uninstall` take an opt-in `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) for containers and CI jobs where root is the only user. Without it, and under `sudo`, root is still refused. A project's `.env` file no longer reaches the engine or the tools it starts, so a variable set only
- `/claims/16/text/ja`: change
  - old: "`install.sh` と `aidlc uninstall` に、root が唯一のユーザーであるコンテナや CI ジョブ向けの任意項目 `--allow-root`(または `AIDLC_ALLOW_ROOT=1`)が追加された。指定しない場合と `sudo` 下では root は引き続き拒否される。プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、ネイティブエンジンはプロジェクトの bunfig preload を実行しない。"
  - new: "`install.sh` と `aidlc uninstall` に、root が唯一のユーザーであるコンテナや CI ジョブ向けの任意項目 `--allow-root`(または `AIDLC_ALLOW_ROOT=1`)が追加された。指定しない場合と `sudo` 下では root は引き続き拒否される。プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、そのファイルにだけ設定した変数はこれらから使えなくなる。ネイティブエンジンはプロジェクトの bunfig preload を実行しない。"
- `/claims/2/text/ja`: change
  - old: "Guard Policy が off のとき、会話の圧縮がビルドの途中で起きても、記録済みのビルドステップ(書き込み、コマンド、ブリーフ、開発者への引き継ぎ)を引き継いで続行する。繰り返しレビューが完了しなかった Unit は、直前の準備完了レビューでゲートを開く(relaxed でも同様)。食い違う Guard Policy の行は一つに整理される。原文には、どちらが後かを記録から判別できない場合のみ当てはまる限定が付いており、その意味は unknowns に記す。"
  - new: "Guard Policy が off のとき、会話の圧縮がビルドの途中で起きても、記録済みのビルドステップ(書き込み、コマンド、ブリーフ、開発者への引き継ぎ)を引き継いで続行する。繰り返しレビューが完了しなかった Unit は、直前の準備完了レビューでゲートを開く(relaxed でも同様)。食い違う Guard Policy の行は一つに整理される。原文には、どちらが後かを記録から判別できない場合のみ当てはまる限定が付いており、その意味は「不明な点」の項に記す。"
- `/claims/24/text/en`: change
  - old: "Switchable checks: switching one off takes effect immediately and offers to switch it off everywhere. Switching one on again removes only your local override, says so, leaves the team's committed settings file alone, and names any setting that still holds it off. Missing hand-offs, late source chan
  - new: "Switchable checks: switching one off takes effect immediately and offers to switch it off everywhere. Switching one on again removes only your local override, says so, leaves the team's committed settings file alone, and names any setting that still holds it off. Missing hand-offs, late source chan
- `/claims/24/text/ja`: change
  - old: "切り替え可能なチェックの変更。off にすると即座に反映され、すべての場所で off にするかを尋ね、on に戻すと利用者自身のローカル上書きを消してそう伝え、チームがコミットした設定ファイルは変更せず、まだ off に保っている設定を示す。引き継ぎの欠落、遅れたソース変更、レビュー上限はエージェント自身のステップであり、利用者への質問ではない。Kiro CLI と Kiro IDE では、push や再帰削除は拒否ではなく先に確認を求める。"
  - new: "切り替え可能なチェックの変更。off にすると即座に反映され、すべての場所で off にするかを尋ね、on に戻すと利用者自身のローカル上書きを消してそう伝え、チームがコミットした設定ファイルは変更せず、まだ off に保っている設定を示す。引き継ぎの欠落、遅れたソース変更、レビュー上限はエージェント自身のステップであり、利用者への質問ではない。Kiro CLI と Kiro IDE では、push や再帰削除は拒否ではなく先に確認を求める。拒否より緩い扱いで、確認に応じると操作は実行される。"
- `/claims/31/text/ja`: change
  - old: "ガイド: Getting Started はすべての画面を撮影した 一回の実行例になり、日常利用、Core Concepts、CLI Commands のページは現在の出力に合わせて更新されました。インストールガイドは以前のバージョンに戻す方法を説明し、インストールページは Bun と Node.js が不要であると記載しています。"
  - new: "ガイド: Getting Started はすべての画面を撮影した一回の実行例になり、日常利用、Core Concepts、CLI Commands のページは現在の出力に合わせて更新されました。インストールガイドは以前のバージョンに戻す方法を説明し、インストールページは Bun と Node.js が不要であると記載しています。"
- `/claims/33/text/en`: change
  - old: "Where the AWS CLI is installed, Deployment Execution checks the AWS identity before it asks to deploy, and on failure asks one question with the error and the fix and does not deploy until the check passes. Behaviour in an AWS environment was not verified; this rests on the CHANGELOG description."
  - new: "Where the AWS CLI is installed, Deployment Execution checks the AWS identity before it asks to deploy, and on failure asks one question with the error and the fix and does not deploy until the check passes."
- `/claims/33/text/ja`: change
  - old: "AWS CLI がインストールされている環境では、Deployment Execution がデプロイを尋ねる前に AWS の identity を確認し、失敗時はエラーと対処を添えた質問を出して、チェックが通るまでデプロイしない。AWS 環境での動作は未確認で、この記述は CHANGELOG の説明に基づく。"
  - new: "AWS CLI がインストールされている環境では、Deployment Execution がデプロイを尋ねる前に AWS の認証情報の主体(identity)を確認し、失敗時はエラーと対処を添えた質問を出して、チェックが通るまでデプロイしない。"
- `/claims/34/basis_i18n/en`: add
  - new: "The CHANGELOG says root is refused unless the opt-in is given and names containers and CI jobs as the intended use. Which build image a team uses is not in the source."
- `/claims/34/basis_i18n/ja`: add
  - new: "CHANGELOG は、オプトインがない限り root は拒否され、想定される用途としてコンテナと CI ジョブを挙げていると述べている。チームがどのビルドイメージを使うかはソースにない。"
- `/claims/35/basis_i18n/en`: add
  - new: "The three Breaking for scripts bullets change exit codes, install names and the folder passed to marketplace add. Whether any AWS pipeline runs these commands is not stated in the source."
- `/claims/35/basis_i18n/ja`: add
  - new: "スクリプト向けの破壊的変更を示す 3 つの項目は、終了コード、インストール名、marketplace add に渡すフォルダーを変更する。AWS パイプラインがこれらのコマンドを実行しているかどうかは、ソースに書かれていない。"
- `/claims/35/contextual/reasoning/ja`: change
  - old: "スクリプトに対する三つの破壊的変更は、終了コード、インストール名、マーケットプレイスに追加するフォルダを変える。CI で `aidlc plugin build` を使うチームには影響し得るが、AWS のパイプラインがそれを使うかはソースにない。"
  - new: "スクリプトに対する3つの破壊的変更は、終了コード、インストール名、マーケットプレイスに追加するフォルダを変える。CI で `aidlc plugin build` を使うチームには影響し得るが、AWS のパイプラインがそれを使うかはソースにない。"
- `/claims/35/text/en`: change
  - old: "A CI/CD script that builds a plugin and installs it as `aidlc-<name>@aidlc-plugins` may break in three ways: a validation failure (exit 1), the install name, and the catalogue path."
  - new: "A CI/CD script that builds a plugin and installs it as `aidlc-<name>@aidlc-plugins` may be affected by up to three separate changes: a validation failure (exit 1), the install name, and the catalog path. Which of them applies depends on the script."
- `/claims/35/text/ja`: change
  - old: "プラグインをビルドして `aidlc-<name>@aidlc-plugins` としてインストールする CI/CD のスクリプトは、検証の失敗(終了コード 1)、インストール名、カタログのパスの三点で壊れる可能性がある。"
  - new: "プラグインをビルドして `aidlc-<name>@aidlc-plugins` としてインストールする CI/CD のスクリプトは、検証の失敗(終了コード 1)、インストール名、カタログのパスという最大3つの別々の変更の影響を受ける可能性がある。どれに当たるかはスクリプトによる。"
- `/claims/36/basis_i18n/en`: add
  - new: "Line 11 lists worktrees among the places where the approval question now opens, and line 34 describes side-by-side Unit builds. That teams use this pattern is not stated in the source."
- `/claims/36/basis_i18n/ja`: add
  - new: "CHANGELOG の 11 行目は、承認の質問が開くようになった場所に worktree を挙げており、CHANGELOG の 34 行目は Unit の並行ビルドを説明している。チームがこのパターンを使っているかどうかは、ソースに書かれていない。"
- `/claims/37/basis_i18n/en`: add
  - new: "The line says two teams' plugins install side by side. The multi-team distribution setting is an assumption about how teams use the feature."
- `/claims/37/basis_i18n/ja`: add
  - new: "この行は、2 つのチームのプラグインが並行してインストールされると述べている。複数チーム配布の設定は、チームがこの機能をどう使うかについての仮定である。"
- `/claims/37/text/en`: change
  - old: "Where several teams distribute their own plugins, each plugin shows under its author's name and catalogue, so one person can install plugins from two teams side by side."
  - new: "Where several teams distribute their own plugins, each plugin shows under its author's name and catalog, so one person can install plugins from two teams side by side."
- `/claims/38/basis_i18n/en`: add
  - new: "Derived from the harness-specific entries in the same release section."
- `/claims/38/basis_i18n/ja`: add
  - new: "同じリリースセクションにあるハーネス固有の項目から導いたものである。"
- `/claims/42/text/en`: change
  - old: "Only if you use AI-DLC plugins in Claude Code or Codex, add AI-DLC's plugin catalogue once from its new folder: `/plugin marketplace add <folder>` or `codex plugin marketplace add <folder>`. On a native install use the folder the installer prints and `aidlc doctor --verbose` names (`~/.local/share/
  - new: "Only if you use AI-DLC plugins in Claude Code or Codex, add AI-DLC's plugin catalog once from its new folder: `/plugin marketplace add <folder>` or `codex plugin marketplace add <folder>`. On a native install use the folder the installer prints and `aidlc doctor --verbose` names (`~/.local/share/ai
- `/claims/43/text/en`: change
  - old: "If you updated with 2.11.0's `aidlc update`, run `aidlc use 2.11.1` once to create the catalogue folder."
  - new: "If you updated with 2.11.0's `aidlc update`, run `aidlc use 2.11.1` once to create the catalog folder."
- `/claims/46/text/en`: change
  - old: "A script that installs the build output of a plugin AI-DLC does not ship changes `aidlc-<name>@aidlc-plugins` to `<name>@<catalogue>`."
  - new: "A script that installs the build output of a plugin AI-DLC does not ship changes `aidlc-<name>@aidlc-plugins` to `<name>@<catalog>`."
- `/claims/46/text/ja`: change
  - old: "AI-DLC が同梱しないプラグインのビルド出力をインストールするスクリプトは、`aidlc-<name>@aidlc-plugins` を `<name>@<catalogue>` に変える。"
  - new: "AI-DLC が同梱しないプラグインのビルド出力をインストールするスクリプトは、`aidlc-<name>@aidlc-plugins` を `<name>@<catalog>` に変える。"
- `/claims/48/text/en`: change
  - old: "In a container or CI job where root is the only user, pass `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) to `install.sh` or `aidlc uninstall`."
  - new: "In a container or CI job where root is the only user, pass `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) to `install.sh` or `aidlc uninstall`. Use it only there: AI-DLC refuses root by default and under `sudo`."
- `/claims/48/text/ja`: change
  - old: "root が唯一のユーザーであるコンテナや CI ジョブで `install.sh` または `aidlc uninstall` を実行する場合は、`--allow-root`(または `AIDLC_ALLOW_ROOT=1`)を付ける。"
  - new: "root が唯一のユーザーであるコンテナや CI ジョブで `install.sh` または `aidlc uninstall` を実行する場合は、`--allow-root`(または `AIDLC_ALLOW_ROOT=1`)を付ける。使うのはその場合だけにする。AI-DLC は既定で、また `sudo` の下で root を拒否する。"
- `/claims/5/text/en`: change
  - old: "A plugin someone else builds now shows in Claude Code and Codex under the names its author chose: the manifest `name`, in the catalogue given by the new optional `\"aidlc\": {\"marketplace\": \"<name>\"}` field (the plugin's own name if omitted), so plugins from two teams install side by side. AI-D
  - new: "A plugin someone else builds now shows in Claude Code and Codex under the names its author chose: the manifest `name`, in the catalog given by the new optional `\"aidlc\": {\"marketplace\": \"<name>\"}` field (the plugin's own name if omitted), so plugins from two teams install side by side. AI-DLC
- `/claims/50/text/en`: change
  - old: "The catalogue step applies only to people who use AI-DLC plugins in Claude Code or Codex. Removing the old `aidlc-<name>@aidlc-plugins` copy is needed only once the author of a plugin someone else built has rebuilt it and the person has installed it under its new name."
  - new: "The catalog step applies only to people who use AI-DLC plugins in Claude Code or Codex. Removing the old `aidlc-<name>@aidlc-plugins` copy is needed only once the author of a plugin someone else built has rebuilt it and the person has installed it under its new name."
- `/claims/51/text/ja`: change
  - old: "スクリプト向けの三つの破壊的変更は、影響する範囲が異なる。終了コード 1 の変更は、他のプラグインのステージやエージェントを参照しながらそのプラグインを `dependencies` に宣言していないプラグインが対象。名前の変更は、AI-DLC が同梱していないプラグインのビルド成果物をインストールする場合にのみ当てはまる。フォルダの変更は、プラグイン自身のフォルダに対して `marketplace add` を実行するスクリプトが対象で、2.11.0 の test-pro README はその使い方を示していた。AI-DLC 自身のプラグインの名前は `aidlc-<name>@aidlc
  - new: "スクリプト向けの3つの破壊的変更は、影響する範囲が異なる。終了コード 1 の変更は、他のプラグインのステージやエージェントを参照しながらそのプラグインを `dependencies` に宣言していないプラグインが対象。名前の変更は、AI-DLC が同梱していないプラグインのビルド成果物をインストールする場合にのみ当てはまる。フォルダの変更は、プラグイン自身のフォルダに対して `marketplace add` を実行するスクリプトが対象で、2.11.0 の test-pro README はその使い方を示していた。AI-DLC 自身のプラグインの名前は `aidlc-<name>@aidlc
- `/claims/52/text/ja`: change
  - old: "Code Generation の承認質問が開く対象は、プロジェクトの git から見えない場所にあるコード。レビューが見られない場所では `AI-DLC found no source changes under <where it looked>` を示して承認に進める。拒否が残るのは、承認に答える人がいない場合(自律 Construction、presence check off、無人実行)のみ。strict や relaxed では最初の報告が一度拒否され、次の報告で同じ質問が開く。"
  - new: "Code Generation の承認質問が開く対象は、プロジェクトの git から見えない場所にあるコード。レビューが見られない場所では `AI-DLC found no source changes under <where it looked>` を示して承認に進める。拒否が残るのは、承認に答える人がいない場合(自律 Construction、人の在席チェック(presence check)がオフの場合、無人実行)のみ。strict や relaxed では最初の報告が一度拒否され、次の報告で同じ質問が開く。"
- `/claims/54/text/ja`: change
  - old: "AWS identity のチェックは AWS CLI がインストールされている場合のみ行われる。"
  - new: "AWS の認証情報の主体(identity)のチェックは AWS CLI がインストールされている場合のみ行われる。"
- `/claims/56/text/ja`: change
  - old: "Kiro CLI の項目は Kiro 3.0 へのアップグレード後の AI-DLC に関するもの。`api.subagentTimeout`(既定値 3600 秒)を短くするのは、起動しないヘルパーがステージを 一時間止める場合に利用者自身が行う設定で、AI-DLC はこの値を設定しない。"
  - new: "Kiro CLI の項目は Kiro 3.0 へのアップグレード後の AI-DLC に関するもの。`api.subagentTimeout`(既定値 3600 秒)を短くするのは、起動しないヘルパーがステージを一時間止める場合に利用者自身が行う設定で、AI-DLC はこの値を設定しない。"
- `/claims/58/text/en`: change
  - old: "On Codex a folder replaced in place makes `codex plugin list` print `marketplace root does not contain a supported manifest` until you add the `plugins` folder (on a native install, the AI-DLC catalogue folder) once."
  - new: "On Codex a folder replaced in place makes `codex plugin list` print `marketplace root does not contain a supported manifest` until you add the `plugins` folder (on a native install, the AI-DLC catalog folder) once."
- `/claims/59/text/en`: change
  - old: "The release is classed breaking for scripts, and the affected scripts are those that validate, build or install plugins (the three changes are in specific_changes)."
  - new: "The release is classed breaking for scripts, and the affected scripts are those that validate, build or install plugins (the three changes are listed under \"Specific changes\")."
- `/claims/59/text/ja`: change
  - old: "このリリースの互換性区分は「スクリプトに対して破壊的」で、影響するのはプラグインを検証・ビルド・インストールするスクリプトに限られる(個別の三件は specific_changes を参照)。"
  - new: "このリリースの互換性区分は「スクリプトに対して破壊的」で、影響するのはプラグインを検証・ビルド・インストールするスクリプトである(個別の3件は「具体的な変更」を参照)。"
- `/claims/6/text/en`: change
  - old: "AI-DLC's own plugins share one `aidlc-plugins` catalogue that is added once. On a native install it lives in a folder that survives `aidlc update`, `aidlc use` and `aidlc rollback` (`~/.local/share/aidlc/plugins`, under `$XDG_DATA_HOME/aidlc/` when set, `%LOCALAPPDATA%\\aidlc\\plugins` on Windows),
  - new: "AI-DLC's own plugins share one `aidlc-plugins` catalog that is added once. On a native install it lives in a folder that survives `aidlc update`, `aidlc use` and `aidlc rollback` (`~/.local/share/aidlc/plugins`, under `$XDG_DATA_HOME/aidlc/` when set, `%LOCALAPPDATA%\\aidlc\\plugins` on Windows), s
- `/claims/62/text/en`: change
  - old: "A project's `.env` file no longer reaches the engine or the tools it starts, and the native engine never runs a project's bunfig preload."
  - new: "A project's `.env` file no longer reaches the engine or the tools it starts, so a variable set only in that file is no longer available to them, and the native engine never runs a project's bunfig preload."
- `/claims/62/text/ja`: change
  - old: "プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、ネイティブエンジンはプロジェクトの bunfig preload を実行しない。"
  - new: "プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、そのファイルにだけ設定した変数はこれらから使えなくなる。ネイティブエンジンはプロジェクトの bunfig preload を実行しない。"
- `/claims/64/text/en`: change
  - old: "On Kiro CLI and Kiro IDE a push or a recursive delete asks first instead of being refused, and on opencode the only ask is before a recursive delete or a push. AI-DLC's own commands stay pre-allowed on Kiro CLI, and MCP server calls ask before each call."
  - new: "On Kiro CLI and Kiro IDE a push or a recursive delete asks first instead of being refused. This is a looser rule than before: the operation was blocked, and now it runs if you confirm the prompt, so read what it will do before you answer. On opencode the only ask is before a recursive delete or a p
- `/claims/64/text/ja`: change
  - old: "Kiro CLI と Kiro IDE では push と再帰削除は拒否ではなく先に確認を求め、opencode でも確認は再帰削除と push の前だけになる。AI-DLC のコマンドは Kiro CLI で事前許可のまま、MCP サーバーの呼び出しは一回ごとに確認される。"
  - new: "Kiro CLI と Kiro IDE では、push と再帰削除は拒否されず、先に確認を求められるようになった。以前より緩い扱いで、以前は操作が止められていたが、今は確認に応じると実行されるため、答える前に操作の内容を確認すること。opencode で確認が出るのは、再帰削除と push の前だけである。AI-DLC のコマンドは Kiro CLI で事前許可のまま、MCP サーバーの呼び出しは一回ごとに確認される。"
- `/claims/65/basis_i18n/en`: add
  - new: "The line states that a crashed guard refuses nothing. That this is fail-open for every action, and that a team relies on it for enforcement, are inferences; the source does not describe the guard's design."
- `/claims/65/basis_i18n/ja`: add
  - new: "この行は、クラッシュしたガードは何も拒否しないと述べている。これがすべての操作で fail-open であること、チームが強制のためにそれに頼っていることは推論であり、ソースはガードの設計を説明していない。"
- `/claims/66/basis_i18n/en`: add
  - new: "The line says AI-DLC git calls use the person's git setup including hooks. That hooks execute during these calls is an inference from how git hooks work in general; the source does not say which calls trigger which hooks."
- `/claims/66/basis_i18n/ja`: add
  - new: "この行は、AI-DLC の git 呼び出しがフックを含む個人の git 設定を使うと述べている。これらの呼び出し中にフックが実行されるというのは、一般的な git フックの仕組みからの推論であり、どの呼び出しがどのフックを起動するかはソースに書かれていない。"
- `/claims/67/text/ja`: change
  - old: "AWS identity チェックが、どの認証情報(プロファイル、環境変数、ロール)をどのコマンドで確認するか、また AWS CLI のバージョン要件は、CHANGELOG からは分からない。"
  - new: "AWS の認証情報の主体(identity)チェックが、どの認証情報(プロファイル、環境変数、ロール)をどのコマンドで確認するか、また AWS CLI のバージョン要件は、CHANGELOG からは分からない。"
- `/claims/70/text/en`: change
  - old: "Results of running these changes in an AWS environment were not checked. This analysis rests only on the changelog text."
  - new: "Results of running these changes in an AWS environment were not checked. This analysis rests only on the CHANGELOG text."
- `/claims/72/checked_sources/0`: add
  - new: "changelog"
- `/claims/72/claim_id`: add
  - new: "aws-developer-impact-4"
- `/claims/72/classification`: add
  - new: "UNKNOWN"
- `/claims/72/kind`: add
  - new: "UNKNOWN"
- `/claims/72/text/en`: add
  - new: "Whether the AWS identity check before deployment behaves as described in an AWS environment was not verified. The description of that check rests on the CHANGELOG text only."
- `/claims/72/text/ja`: add
  - new: "デプロイ前の AWS の認証情報の主体(identity)の確認が、AWS 環境で説明どおりに動作するかは確認していない。この確認の説明は CHANGELOG の記述だけに基づく。"
- ... 46 more in diff.json
