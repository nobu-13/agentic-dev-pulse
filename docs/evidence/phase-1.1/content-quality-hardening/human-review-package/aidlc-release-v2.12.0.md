# aidlc-release-v2.12.0 (REVIEW_REQUIRED)

Old record hash: `60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff`
New record hash: `1423a2454f4ac6e625154a89b4c740cc0a6b94a04965b9af312d1cde99429dfd`
Old approved review digest: `5f73615dcdd57eb51713240b08a91a27d357eb850dfc5b139c3477cab263c07f`
New review digest: `1423a2454f4ac6e625154a89b4c740cc0a6b94a04965b9af312d1cde99429dfd`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M4, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 24, R2 JA C-L1, R2 JA F-L3, R2 JA F-M2): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-287, F4 JA-288, F4 JA-299, F4 JA-303): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 JA X-9): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 EN C10, R5 JA C-M2, R5 JA C-M4): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 JA C6, R4 JA C7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M4, F4-JA-287, F4-JA-288, F4-JA-299, F4-JA-303, R1-JA-P-07, R2-EN-24, R2-JA-C-L1, R2-JA-F-L3, R2-JA-F-M2, R3-EN-C8, R4-JA-C6, R4-JA-C7, R5-EN-C10, R5-JA-C-M2, R5-JA-C-M4, R6-JA-X-9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (84 field changes; full list in candidates/aidlc-release-v2.12.0/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/10/text/ja`: change
  - old: "エージェントが打ち直さずに引き渡した返信は、「That question is no longer available; please describe the work again」と言われる代わりに、あなたの依頼としてそのまま渡る。2,000文字を超える質問への回答も全文が渡る。"
  - new: "エージェントが打ち直さずに引き渡した返信は、「That question is no longer available; please describe the work again」と言われる代わりに、利用者の依頼としてそのまま渡る。2,000文字を超える質問への回答も全文が渡る。"
- `/claims/12/text/ja`: change
  - old: "以降のステージでも推奨回答を使うよう自分の言葉でエージェントに伝えると、「Use your recommendations」として一度記録され、以降の各ステージに適用される。各ステージでは、何が選ばれたか、どう変更するかが1行で示される。承認、チェックポイント、モードの質問、あなたのものとして残る質問（学習の質問、ゲートでブロックに設定したチェック）は引き続きあなたの返信が必要で、同僚の選択があなたの代わりに答えることはない。自分で答えたいと再び伝えた場合も同様に記録され、次のステージで質問される。"
  - new: "以降のステージでも推奨回答を使うよう自分の言葉でエージェントに伝えると、「Use your recommendations」として一度記録され、以降の各ステージに適用される。各ステージでは、何が選ばれたか、どう変更するかが1行で示される。承認、チェックポイント、モードの質問、利用者のものとして残る質問（学習の質問、ゲートでブロックに設定したチェック）は引き続き利用者の返信が必要で、同僚の選択が利用者の代わりに答えることはない。自分で答えたいと再び伝えた場合も同様に記録され、次のステージで質問される。"
- `/claims/15/text/ja`: change
  - old: "後続ステージが通常使うドキュメントを持つステージをスキップすると、後続のどのステージが既存の内容で進むかが表示され、スキップ自体は実行される。walking skeleton が有効で Unit をステージごとに構築している場合、進行中のステージより先へのスキップ要求は、拒否されずに（元に戻せることを示す行つきで）実行される。Unit のステップが進められないときは、「Restart the stage」の代わりに「Do this step again for the Unit」が提示される。「Restart the stage」はすべての Unit について間のステージをスキップし、それを
  - new: "後続ステージが通常使うドキュメントを持つステージをスキップすると、後続のどのステージが既存の内容で進むかが表示され、スキップ自体は実行される。walking skeleton が有効で Unit をステージごとに構築している場合、進行中のステージより先へのスキップ要求は、拒否されずに（元に戻せることを示す行つきで）実行される。Unit のステップが進められないときは、「Restart the stage」の代わりに「Do this step again for the Unit」が提示される。「Restart the stage」はすべての Unit について間のステージをスキップし、それを
- `/claims/18/text/en`: change
  - old: "Units built side by side now carry on on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch
  - new: "Units built side by side now work on a teammate's clone or a second computer. A batch approved and landed elsewhere reads as it does on the building machine (also after git prunes the reviewed commit, and on Windows or a git that keeps no executable bit). Code Generation closes once every batch is
- `/claims/19/text/ja`: change
  - old: "Unit の landing はあなた自身の作業を避けて行われる。自分でステージしたファイルはすべての landing から除外されステージされたまま残り、停止した landing の復旧手順がそれらを削除することもなくなった。Git の無視対象ファイルは Unit のコミットに含まれない。衝突が Unit 側に解決されてあなたの変更が失われる場合、メッセージにその旨と `git show`、`git revert` が示される。あなたの変更を残した後の landing ではあなたのファイルが名指しされ、手動で解決した landing の後にバッチの質問がファイルを繰り返さなくなった。"
  - new: "Unit の landing は利用者自身の作業を避けて行われる。自分でステージしたファイルはすべての landing から除外されステージされたまま残り、停止した landing の復旧手順がそれらを削除することもなくなった。Git の無視対象ファイルは Unit のコミットに含まれない。衝突が Unit 側に解決されて利用者の変更が失われる場合、メッセージにその旨と `git show`、`git revert` が示される。利用者の変更を残した後の landing では利用者のファイルが名指しされ、手動で解決した landing の後にバッチの質問がファイルを繰り返さなくなった。"
- `/claims/2/text/en`: change
  - old: "When a Unit's last stage is approved, AI-DLC offers a push (`aidlc unit push`). It commits only the files that Unit's Code Generation wrote, using your own git (hooks, signing, identity), on a branch named after the Unit in each repository, and puts AI-DLC's notes on the work in a commit of their o
  - new: "When a Unit's last stage is approved, AI-DLC offers a push (`aidlc unit push`). It commits only the files that Unit's Code Generation wrote, using your own git (hooks, signing, identity), on a branch named after the Unit in each repository, and puts AI-DLC's notes on the work in a commit of their o
- `/claims/2/text/ja`: change
  - old: "Unit の最終ステージが承認されると、AI-DLC は push を提案する（`aidlc unit push`）。その Unit の Code Generation が書いたファイルだけを、自分の git（フック、署名、ID）で、各リポジトリの Unit 名のブランチにコミットし、AI-DLC の作業メモは別のコミットにする。マージはいつもの方法で行い、AI-DLC がプルリクエストを開くことはない。オプション: `--merge-main`（main が Unit 自身のファイルを変更したときに一度提案される）、`--replace`（先に push したブランチを置き換える）、`--
  - new: "Unit の最終ステージが承認されると、AI-DLC は push を提案する（`aidlc unit push`）。その Unit の Code Generation が書いたファイルだけを、自分の git（フック、署名、ID）で、各リポジトリの Unit 名のブランチにコミットし、AI-DLC の作業メモは別のコミットにする。マージはいつもの方法で行い、AI-DLC がプルリクエストを開くことはない。オプション: `--merge-main`（main を取り込む。main が Unit 自身のファイルを変更したときに一度提案される）、`--replace`（先に push したブランチ
- `/claims/20/text/ja`: change
  - old: "strict では、自分の pre-commit フックやフィルタが landing 結果を（何ファイルでも）変更したバッチは、Approve と Request Changes の両方が提示され、landing された状態のまま承認できる（以前は Request Changes のみだった）。以前の検証コマンドで確認された landing 済みバッチは、新しいコマンドで確認し直すために差し戻せ、Build and Test のループバック後は再実行される各 Unit があなたが承認したコマンドで確認される。開始時のプロジェクト状態のメモが壊れていて変更がない場合でも、Code Genera
  - new: "strict では、自分の pre-commit フックやフィルタが landing 結果を（何ファイルでも）変更したバッチは、Approve と Request Changes の両方が提示され、landing された状態のまま承認できる（以前は Request Changes のみだった）。以前の検証コマンドで確認された landing 済みバッチは、新しいコマンドで確認し直すために差し戻せ、Build and Test のループバック後は再実行される各 Unit が利用者が承認したコマンドで確認される。開始時のプロジェクト状態のメモが壊れていて変更がない場合でも、Code Genera
- `/claims/24/text/en`: change
  - old: "When a Unit or walking skeleton checkpoint's check ran to completion and failed, the agent stops saying the checkpoint cannot be approved, and \"approve it as it is\" is accepted, unless your team locked Guard Policy to strict."
  - new: "When a Unit or walking skeleton checkpoint's check ran to completion and failed, the agent stops saying the checkpoint cannot be approved, and \"approve it as it is\" is accepted when you give that answer. The approval stays your decision. If your team locked Guard Policy to strict, that answer is
- `/claims/24/text/ja`: change
  - old: "Unit または walking skeleton のチェックポイントで、チェックが最後まで実行されて不合格だった場合、エージェントは承認できないとは言わなくなり、「そのまま承認する」が通る。ただしチームが Guard Policy を strict に固定している場合を除く。"
  - new: "Unit または walking skeleton のチェックポイントで、チェックが最後まで実行されて不合格だった場合、エージェントは承認できないとは言わなくなり、利用者が「そのまま承認する」と答えれば承認が通る。承認は利用者自身の判断のままである。チームが Guard Policy を strict に固定している場合は、この答えは通らない。"
- `/claims/46/text/ja`: change
  - old: "Claude Code: 対話型 CLI では、前に進める操作の行がその呼び出しの直下に表示される。Continue automatically の下で手動解決された Unit の landing は、AI-DLC の言葉で、次のゲートの質問ボックスの下かターンの終わりに一度だけ表示される。Claude Code の質問タイムアウトが有効な場合、自動で閉じた質問ボックスは何も回答せず、あなたが返信するまで承認は記録されず計画も始まらない（以前は回答として扱われていた）。`/aidlc team-board` は Claude Code に許可を求められずに実行でき、以前に設定されたプロジェク
  - new: "Claude Code: 対話型 CLI では、前に進める操作の行がその呼び出しの直下に表示される。Continue automatically の下で手動解決された Unit の landing は、AI-DLC の言葉で、次のゲートの質問ボックスの下かターンの終わりに一度だけ表示される。Claude Code の質問タイムアウトが有効な場合、自動で閉じた質問ボックスは何も回答せず、利用者が返信するまで承認は記録されず計画も始まらない（以前は回答として扱われていた）。`/aidlc team-board` は Claude Code に許可を求められずに実行でき、以前に設定されたプロジェク
- `/claims/49/text/ja`: change
  - old: "Kiro: Kiro CLI の V2 エンジンでは、AI-DLC は他のハーネスと同様に、エージェントの打ち直しではなく、あなたが入力した行から依頼を読む。`@(` または `@{` を含む回答は回答ファイル経由で渡るため、Kiro が承認を求めなくなった。更新は、Kiro CLI が v3 エンジン用に変換したコピーが未変更であれば、このリリースのエージェントファイルでそれを置き換える（Kiro CLI 3.6.1 でも同様）。Kiro レコードの下に Kiro CLI (V2) のファイルがある `.kiro` では、config は切り替えを求めずに Kiro のランタイムフォルダ向
  - new: "Kiro: Kiro CLI の V2 エンジンでは、AI-DLC は他のハーネスと同様に、エージェントの打ち直しではなく、利用者が入力した行から依頼を読む。`@(` または `@{` を含む回答は回答ファイル経由で渡るため、Kiro が承認を求めなくなった。更新は、Kiro CLI が v3 エンジン用に変換したコピーが未変更であれば、このリリースのエージェントファイルでそれを置き換える（Kiro CLI 3.6.1 でも同様）。Kiro レコードの下に Kiro CLI (V2) のファイルがある `.kiro` では、config は切り替えを求めずに Kiro のランタイムフォルダ向
- `/claims/51/basis_i18n/en`: add
  - new: "The cited lines describe tool behavior for scripts and team work. They apply to AWS development only if AI-DLC runs in an AWS project's repositories or pipelines, which is an assumption."
- `/claims/51/basis_i18n/ja`: add
  - new: "参照された行は、スクリプトとチーム作業向けのツールの動作を説明している。これらが AWS 開発に当てはまるのは、AI-DLC が AWS プロジェクトのリポジトリやパイプラインで動いている場合に限られ、それは仮定である。"
- `/claims/52/basis_i18n/en`: add
  - new: "The cited line says a variable set only in `.env` no longer reaches AI-DLC or programs it starts on a copy install; whether any AWS tool is started that way is not stated."
- `/claims/52/basis_i18n/ja`: add
  - new: "参照された行は、`.env` だけに設定された変数が、コピーインストールでは AI-DLC やそれが起動するプログラムに届かなくなったと述べている。そのように起動される AWS ツールがあるかどうかは書かれていない。"
- `/claims/52/contextual/unverified_items/1/en`: change
  - old: "The changelog does not say whether AWS-related variable names are among the dropped names."
  - new: "The CHANGELOG does not say whether AWS-related variable names are among the dropped names."
- `/claims/53/text/en`: change
  - old: "The bundle text does not describe an effect on a specific AWS service or AWS tooling."
  - new: "The CHANGELOG text does not describe an effect on a specific AWS service or AWS tooling."
- `/claims/53/text/ja`: change
  - old: "バンドルのテキストには、特定の AWS サービスや AWS ツールへの影響の記述がない。"
  - new: "CHANGELOG の本文には、特定の AWS サービスや AWS ツールへの影響の記述がない。"
- `/claims/54/basis_i18n/en`: add
  - new: "Restates the described flow of lines 18 to 22 as a typical use. The CHANGELOG does not name a concrete team setup, so this is an inference."
- `/claims/54/basis_i18n/ja`: add
  - new: "CHANGELOG の 18 行目から 22 行目に書かれた流れを、典型的な使い方として言い直したものである。CHANGELOG は具体的なチーム構成を挙げていないため、これは推論である。"
- `/claims/55/basis_i18n/en`: add
  - new: "The Script compatibility section lists the changes by script-visible effect. Using it as a migration checklist is the analyst's reading, not a statement in the source."
- `/claims/55/basis_i18n/ja`: add
  - new: "Script compatibility セクションは、スクリプトから見える影響ごとに変更を列挙している。これを移行チェックリストとして使うのはこの分析の解釈であり、ソースの記述ではない。"
- `/claims/59/text/ja`: change
  - old: "`aidlc update`、`aidlc use`、`aidlc config --pin`、`aidlc system versions install`、`aidlc uninstall`、インストーラー、`aidlc system workspace-sync`、`aidlc unit claim`、`aidlc unit share`、`aidlc engine space create`、`aidlc engine plugin sync`、`aidlc doctor` の終了コードを確認するスクリプトを、compatibility の項目に示した新旧のコードに照らして見直す。"
  - new: "`aidlc update`、`aidlc use`、`aidlc config --pin`、`aidlc system versions install`、`aidlc uninstall`、インストーラー、`aidlc system workspace-sync`、`aidlc unit claim`、`aidlc unit share`、`aidlc engine space create`、`aidlc engine plugin sync`、`aidlc doctor` の終了コードを確認するスクリプトを、「互換性」の項に示した新旧のコードに照らして見直す。"
- `/claims/6/text/en`: change
  - old: "After \"Several teams or people\", one approval at the end of each Unit is recorded only when you ask for it. `/aidlc --status` in a team workspace shows whether `aidlc/` is checked in, what your last pull brought from others, and what of yours is not committed or not pushed. A teammate who opens s
  - new: "After \"Several teams or people\", the option \"Approve once at the end of each Unit\" (one approval at the end of each Unit) is recorded only when you choose it, on the board or by saying it with your pick. Before, the agent could record it before you were asked, and the record said you chose it.
- `/claims/6/text/ja`: change
  - old: "「Several teams or people」を選んだ後、各 Unit の最後の承認は、あなたが求めたときだけ記録される。チームのワークスペースでの `/aidlc --status` は、`aidlc/` がチェックイン済みか、直近の pull で他者から取り込んだ内容、未コミットまたは未 push の自分の変更を表示する。自分の clone で単独作業を開いた同僚には、作業全体をそこで続けるか、空いている Unit を引き受けるか、見守るかが尋ねられ、Unit を引き受けると作業は次のリードのステップでチーム作業に切り替わる。"
  - new: "「Several teams or people」を選んだ後、各 Unit の最後に 1 回だけ承認する方式(ボードの「Approve once at the end of each Unit」)は、利用者が自分で選んだときだけ記録される。選ぶ方法は、ボードで選ぶか、選択と一緒に伝えるかである。以前は、利用者に尋ねる前にエージェントがこの方式を記録でき、その記録には利用者が選んだと残っていた。チームのワークスペースでの `/aidlc --status` は、`aidlc/` がチェックイン済みか、直近の pull で他者から取り込んだ内容、未コミットまたは未 push の自分の変更を表示す
- `/claims/65/text/en`: change
  - old: "Do not name new work or a new space `delete`, and do not name a space with no letter or digit or, on Windows, a device name. A script that works out a folder name should expect each accented letter to become its base letter (`calculo-de-dividendos`)."
  - new: "Do not name new work or a new space `delete`, and do not name a space with no letter or digit that AI-DLC can keep or, on Windows, a device name. A script that works out a folder name should expect each accented letter to become its base letter (`calculo-de-dividendos`)."
- `/claims/65/text/ja`: change
  - old: "新しい作業やスペースに `delete` という名前を付けない。文字も数字も含まない名前のスペースや、Windows ではデバイス名のスペースも作らない。フォルダ名を求めるスクリプトは、アクセント付き文字が基底の文字になること（`calculo-de-dividendos`）を前提にする。"
  - new: "新しい作業やスペースに `delete` という名前を付けない。AI-DLC が名前に残せる文字や数字が 1 つもない名前のスペースや、Windows ではデバイス名のスペースも作らない。フォルダ名を求めるスクリプトは、アクセント付き文字が基底の文字になること（`calculo-de-dividendos`）を前提にする。"
- `/claims/66/text/en`: change
  - old: "Scripts are affected if they open 2.12 team work from a computer or CI job still on 2.11; run `aidlc unit claim` or `aidlc unit share`, or look for `claim/` branches, in new team work on a remote; assume a project's AI-DLC files change only when `aidlc config` runs; read the root `repos.json`, or s
  - new: "Scripts are affected if they open 2.12 team work from a computer or CI job still on 2.11; run `aidlc unit claim` or `aidlc unit share`, or look for `claim/` branches, in new team work on a remote; assume a project's AI-DLC files change only when `aidlc config` runs; read the root `repos.json`, or s
- `/claims/66/text/ja`: change
  - old: "次のようなスクリプトは影響を受ける。2.11 のままのコンピュータや CI ジョブから 2.12 のチーム作業を開く、リモート上の新しいチーム作業で `aidlc unit claim` や `aidlc unit share` を実行する、または `claim/` ブランチを探す、プロジェクトの AI-DLC ファイルが `aidlc config` 実行時にだけ変わると想定する、プロジェクトルートの `repos.json` を読む、または `url` のないリポジトリを持つ `repos.json` を同期する、`aidlc/` 直下の AI-DLC 自身のファイルを読む、`aidlc
  - new: "次のようなスクリプトは影響を受ける。2.11 のままのコンピュータや CI ジョブから 2.12 のチーム作業を開く；リモート上の新しいチーム作業で `aidlc unit claim` や `aidlc unit share` を実行する、または `claim/` ブランチを探す；プロジェクトの AI-DLC ファイルが `aidlc config` 実行時にだけ変わると想定する；プロジェクトルートの `repos.json` を読む、または `url` のないリポジトリを持つ `repos.json` を同期する；`aidlc/` 直下の AI-DLC 自身のファイルを読む；`aidlc
- `/claims/98/text/en`: change
  - old: "The checked changelog does not say how the State Version 9 record differs from the one 2.11 reads."
  - new: "The checked CHANGELOG does not say how the State Version 9 record differs from the one 2.11 reads."
- `/claims/99/checked_sources/0`: add
  - new: "changelog"
- `/claims/99/claim_id`: add
  - new: "unknowns-4"
- `/claims/99/kind`: add
  - new: "UNKNOWN"
- `/claims/99/text/en`: add
  - new: "The CHANGELOG refuses a space name with no letter or digit that AI-DLC can keep, and says an accented letter becomes its base letter. It does not say whether a name made only of letters without a Latin base letter, for example Japanese, has a letter AI-DLC can keep. Check this before a script creat
- `/claims/99/text/ja`: add
  - new: "CHANGELOG は、AI-DLC が残せる文字や数字が 1 つもない space 名を拒否し、アクセント付き文字は基底の文字になると述べている。日本語のように、ラテン文字の基底がない文字だけの名前に、AI-DLC が残せる文字があるかどうかは書かれていない。スクリプトでそのような space を作る前に確認すること。"
- `/claims/99/unknown_reason`: add
  - new: "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "The release is breaking for scripts: exit codes, file locations, command forms and State Version changed. Check scripts against the compatibility items before updating CI."
  - new: "The release is breaking for scripts: exit codes, file locations, command forms and State Version (the version number of a piece of work's state record) changed. Check scripts against the compatibility items before updating CI."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "このリリースはスクリプトに対して破壊的である。終了コード、ファイルの場所、コマンドの形、State Version が変わった。CI を更新する前に、compatibility の項目に照らしてスクリプトを確認すること。"
  - new: "このリリースはスクリプトに対して破壊的である。終了コード、ファイルの場所、コマンドの形、State Version(作業の状態記録のバージョン番号)が変わった。CI を更新する前に、「互換性」の項に照らしてスクリプトを確認すること。"
- `/source_metadata/analysis/quick_summary/2/text/en`: change
  - old: "A repo in `repos.json` with no `url` is no longer cloned and `workspace-sync` exits 2; add a `url` and read `aidlc/repos.json`."
  - new: "A repo in `repos.json` with no `url` is no longer cloned and `workspace-sync` exits 2; add a `url` to each repo that needs cloning (in `aidlc/repos.local.json` for your own copy), and change scripts that read `./repos.json` to read `aidlc/repos.json`."
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "`repos.json` で `url` のないリポジトリは clone されなくなり、`workspace-sync` は終了コード 2 で終わる。`url` を追加し、`aidlc/repos.json` を読むこと。"
  - new: "`repos.json` で `url` のないリポジトリは clone されなくなり、`workspace-sync` は終了コード 2 で終わる。clone が必要な各リポジトリに `url` を追加し(自分のコピーだけなら `aidlc/repos.local.json`)、`./repos.json` を読むスクリプトは `aidlc/repos.json` を読むように変更すること。"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "Damaged or modified release files are put back on install, update, switch or pin, and those commands exit 0 where they exited 4, except when the active `aidlc` program itself is gone (these commands still exit 4 before they run, and only the installers put it back) or, on Windows, when a file is in
  - new: "Missing or changed release files are put back on install, update, switch or pin, and those commands exit 0 where they exited 4, except when the active `aidlc` program itself is gone (these commands still exit 4 before they run, and only the installers put it back) or, on Windows, when a file is in
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "壊れた、または変更されたリリースのファイルは、インストール、更新、切り替え、pin のときに元に戻され、これらのコマンドは以前の終了コード 4 の代わりに 0 で終わる。ただし、有効な `aidlc` プログラム自体が無い場合は、これらのコマンドは実行前に引き続き終了コード 4 で停止し、元に戻せるのはインストーラーだけである。Windows でファイルが使用中の場合は、何も変更されず終了コードは 1 になる。ランタイムフォルダが無いときの `aidlc update` は以前は終了コード 1 だった。修復は `runtime` をリリースが出荷したとおりに戻すため、その中に自分で追加したフ
  - new: "欠けている、または変更されたリリースのファイルは、インストール、更新、切り替え、pin のときに元に戻され、これらのコマンドは以前の終了コード 4 の代わりに 0 で終わる。ただし、有効な `aidlc` プログラム自体が無い場合は、これらのコマンドは実行前に引き続き終了コード 4 で停止し、元に戻せるのはインストーラーだけである。Windows でファイルが使用中の場合は、何も変更されず終了コードは 1 になる。ランタイムフォルダが無いときの `aidlc update` は以前は終了コード 1 だった。修復は `runtime` をリリースが出荷したとおりに戻すため、その中に自分で追加し
- `/source_metadata/analysis/quick_summary/6/action_needed`: change
  - old: "NONE"
  - new: "RECOMMENDED"
- `/source_metadata/analysis/sections/unknowns/3`: add
  - new: "unknowns-4"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "60f446495d3960f0dd6b49b039c795fcef0834b0d77f55fbea218223b02392ff"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-287"
- `/source_metadata/phase1_1_revision/feat004_fixes/1`: add
  - new: "F4 JA-288"
- `/source_metadata/phase1_1_revision/feat004_fixes/2`: add
  - new: "F4 JA-299"
- `/source_metadata/phase1_1_revision/feat004_fixes/3`: add
  - new: "F4 JA-303"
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
- ... 24 more in diff.json
