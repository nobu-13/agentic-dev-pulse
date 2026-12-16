# aidlc-release-v2.11.5 (REVIEW_REQUIRED)

Old record hash: `4a4fe861dc6db92b91ac083215bb3d93ac867b0e98f7798c0b437bd47d951825`
New record hash: `50596e88b6cbe0213757948d6fbdfd54d7a9a8410d2e3d566630b2c5b42e1d25`
Old approved review digest: `a9579523cd9ec1e4e50c4434a74a41a76963ac7aadf01c4ac7a1e41f3652d660`
New review digest: `50596e88b6cbe0213757948d6fbdfd54d7a9a8410d2e3d566630b2c5b42e1d25`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA C-L1): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-268, F4 JA-276): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 EN 3, R6 JA X-3, R6 JA X-8): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-11, R4 JA C2, R4 JA C7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M6, F4-JA-268, F4-JA-276, R2-JA-C-L1, R3-EN-C8, R4-EN-S-11, R4-JA-C2, R4-JA-C7, R6-EN-3, R6-JA-X-3, R6-JA-X-8

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (93 field changes; full list in candidates/aidlc-release-v2.11.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "AI-DLC 2.11.5 rolls up the user-visible changes merged since 2.11.4 and is labelled breaking for scripts. The themes are how answers to the plan question are handled, one-time approvals, protection of projects set up by a newer AI-DLC, Units Generation, the build, team work, and per-harness fixes."
  - new: "AI-DLC 2.11.5 rolls up the user-visible changes merged since 2.11.4 and is labeled breaking for scripts. The themes are how answers to the plan question are handled, one-time approvals, protection of projects set up by an AI-DLC newer than the computer's, Units Generation, the build, team work, and
- `/claims/0/text/ja`: change
  - old: "AI-DLC 2.11.5 は 2.11.4 以降にマージされたユーザー向け変更をまとめたリリースで、互換性の区分は「スクリプトにとって破壊的」です。主題は、プラン質問への返答の扱い、承認の一回化、新しい AI-DLC が設定したプロジェクトの保護、Unit 生成、ビルド、チーム作業、各ハーネスの修正です。"
  - new: "AI-DLC 2.11.5 は 2.11.4 以降にマージされたユーザー向け変更をまとめたリリースで、互換性の区分は「スクリプトにとって破壊的」です。主題は、プラン質問への返答の扱い、承認の一回化、このコンピューターより新しい AI-DLC で設定されたプロジェクトの保護、Unit 生成、ビルド、チーム作業、各ハーネスの修正です。"
- `/claims/1/text/en`: change
  - old: "A reply to the plan question now starts the request it asked about, in any form. On Claude Code a plan name typed alone (`bugfix`, also in a new chat) starts the recorded request on that plan. On every harness a reply in your own words (`/aidlc go ahead` and similar) starts the work with the depth,
  - new: "A reply to the plan question now starts the request it asked about, in any form. On Claude Code a plan name typed alone (`bugfix`, also in a new chat) starts the recorded request on that plan. On every harness a reply in your own words (`/aidlc go ahead` and similar) starts the work with the depth,
- `/claims/17/text/ja`: change
  - old: "開発者は承認された全コードプランからビルドします。Claude Code、GitHub Copilot、opencode では、AI-DLC が起動時にプランとテスト手順を開発者へ渡し、エージェントが打ち直した起動メッセージには頼りません。他のハーネスでは、エージェントが渡すべき出力を持つコマンドが示されます。CHANGELOG は Claude Code の測定として、開発者が最初の書き込み前に両ファイルを全部読んだのは 6 回中 6 回、プランに対する自前のシェル行であなたに確認が出たのは 2 回(以前は 8 回)だったと報告しています。"
  - new: "開発者は承認された全コードプランからビルドします。Claude Code、GitHub Copilot、opencode では、AI-DLC が起動時にプランとテスト手順を開発者へ渡し、エージェントが打ち直した起動メッセージには頼りません。他のハーネスでは、エージェントが渡すべき出力を持つコマンドが示されます。CHANGELOG は Claude Code の測定として、開発者が最初の書き込み前に両ファイルを全部読んだのは 6 回中 6 回、プランに対する自前のシェル行で利用者に確認が出たのは 2 回(以前は 8 回)だったと報告しています。"
- `/claims/18/text/en`: change
  - old: "Working alone, a Unit checkpoint now lists the open findings of the Unit earlier stages (Functional Design, NFR Requirements, NFR Design, Infrastructure Design) ahead of Code Generation review, and Approve records exactly the findings it showed. Before, it said no findings were open and the record
  - new: "Working alone, a Unit checkpoint now lists the open findings of the Unit's earlier stages (Functional Design, NFR Requirements, NFR Design, Infrastructure Design) ahead of Code Generation review, and Approve records exactly the findings it showed. Before, it said no findings were open and the recor
- `/claims/19/text/ja`: change
  - old: "Unit のチェックポイントでの「Approve it as it is」は、チェックが通らない Unit(カバレッジ閾値未満でテストは全部成功など)を 1 ステップで承認し、あなたの言葉と失敗した実行を記録して core のチェック `bun test --coverage test/` が通らなかったと伝えます。以前は承認が拒否され同じチェックが再実行されました。チームが strict でロックしたチェックは必須のまま(設定場所を一度示す)で、タイムアウト、中断、実行不能のチェックは見逃されません。"
  - new: "Unit のチェックポイントでの「Approve it as it is」は、チェックが通らない Unit(カバレッジ閾値未満でテストは全部成功など)を 1 ステップで承認し、利用者の言葉と失敗した実行を記録して core のチェック `bun test --coverage test/` が通らなかったと伝えます。以前は承認が拒否され同じチェックが再実行されました。チームが strict でロックしたチェックは必須のまま(設定場所を一度示す)で、タイムアウト、中断、実行不能のチェックは見逃されません。"
- `/claims/25/text/en`: change
  - old: "`/aidlc unit pin` now tries the Unit merge with main before the merge question. A Unit whose code conflicts with one that landed since it published is refused there, with the files and the owner next step (`Unit \"alpha\" source conflicts: src/shared.ts. Nothing was pinned.`), and \"push main first
  - new: "`/aidlc unit pin` now tries the Unit merge with main before the merge question. A Unit whose code conflicts with one that landed since it published is refused there, with the files and the owner's next step (`Unit \"alpha\" source conflicts: src/shared.ts. Nothing was pinned.`), and \"push main fir
- `/claims/27/text/en`: change
  - old: "Team Unit pin and redo handling changed. Pin takes a Unit whose stages main had sent back before the claim and the clone sent back once more, instead of `Pinned candidate evidence is incomplete: UNIT_COMPLETED receipts.`; a step skipped on main for every Unit before any claim stays skipped for the
  - new: "Team Unit pin and redo handling changed. Pin takes a Unit whose stages main had sent back before the claim and the clone sent back once more, instead of `Pinned candidate evidence is incomplete: UNIT_COMPLETED receipts.`; a step skipped on main for every Unit before any claim stays skipped for the
- `/claims/30/text/en`: change
  - old: "On Claude Code and GitHub Copilot, the first chat in a teammate clone now has the team and the project own rules (`team.md` and `project.md`: a saved conversation language, a scope override) before its first step, so a bare `/aidlc` no longer opens in English for a team that saved another language.
  - new: "On Claude Code and GitHub Copilot, the first chat in a teammate's clone now has the team's and the project's own rules (`team.md` and `project.md`: a saved conversation language, a scope override) before its first step, so a bare `/aidlc` no longer opens in English for a team that saved another lan
- `/claims/31/text/en`: change
  - old: "`aidlc config` can no longer move a project back to an older release. If the project was set up with a newer AI-DLC than the one installed, nothing is changed and a single line gives two ways forward (`Nothing changed: this project was set up with AI-DLC <its release>, and this computer is on <your
  - new: "`aidlc config` can no longer move a project back to an older release. If the project was set up with a newer AI-DLC than the one installed, nothing is changed and a single line gives two ways forward (`Nothing changed: this project was set up with AI-DLC <its release>, and this computer is on <your
- `/claims/37/text/en`: change
  - old: "In a project pinned with `aidlc config --pin`, the pinned release is now checked in full once per session instead of on every command and hook call, so each call after the first waits about half as long (the CHANGELOG reports measurements of 0.49 s to 0.23 s on Linux and 0.88 s to 0.53 s on Windows
  - new: "In a project pinned with `aidlc config --pin`, the pinned release is now checked in full once per session instead of on every command and hook call, so each call after the first waits about half as long (the CHANGELOG reports measurements of 0.49 s to 0.23 s on Linux and 0.88 s to 0.53 s on Windows
- `/claims/4/text/en`: change
  - old: "A plan question you left behind, by rewording the request or starting another one, stops counting as waiting once the newer request has started work. A plan name in a new chat starts the latest request, and the dropped request plan question is not handed to your next reply or request. The question
  - new: "A plan question you left behind, by rewording the request or starting another one, stops counting as waiting once the newer request has started work. A plan name in a new chat starts the latest request, and the dropped request's plan question is not handed to your next reply or request. The questio
- `/claims/42/text/en`: change
  - old: "Codex CLI: if a turn launched a helper (a scan or review) and ended without waiting, AI-DLC now resumes with \"AI-DLC is carrying on with <stage>.\" and no longer idles until you type \"continue\". The trust step in setup quotes what Codex CLI asks at start (\"start Codex in the project folder and
  - new: "Codex CLI: if a turn launched a helper (a scan or review) and ended without waiting, AI-DLC now resumes with \"AI-DLC is carrying on with <stage>.\" and no longer idles until you type \"continue\". The trust step in setup quotes what Codex CLI asks at start (\"start Codex in the project folder and
- `/claims/42/text/ja`: change
  - old: "Codex CLI: ヘルパー(スキャンやレビュー)を起動して待たずにターンを終えた場合、「AI-DLC is carrying on with <stage>.」で続行され、「continue」と入力するまで作業が止まることがなくなりました。セットアップの信頼ステップは Codex CLI が起動時に尋ねる質問(「start Codex in the project folder and choose Trust all and continue when it asks about hooks」)を示し、信頼対象のない `/hooks` ステップは出ません。`apply_patch` ヒ
  - new: "Codex CLI: ヘルパー(スキャンやレビュー)を起動して待たずにターンを終えた場合、「AI-DLC is carrying on with <stage>.」で続行され、「continue」と入力するまで作業が止まることがなくなりました。セットアップの信頼ステップは Codex CLI が起動時に尋ねる質問(「start Codex in the project folder and choose Trust all and continue when it asks about hooks」)を示し、信頼対象のない `/hooks` ステップは出ません。Trust all はプロジェ
- `/claims/47/text/ja`: change
  - old: "Windows: ロック待ちのコマンドやフックは、ロックが解放された時点でそのまま続行します。以前は `<folder>\\.aidlc-transaction.lock cannot be read.` と、既に存在しないフォルダの削除手順が出ました。ハードリンクされたファイルの読み取り拒否は、どのシェルでも読める言葉(「Copy the file, delete the original, give the copy the original's name, then re-run.」)で回避方法を示し、`cp ... && mv ...` 行ではなくなります。doctor のコミット手
  - new: "Windows: ロック待ちのコマンドやフックは、ロックが解放された時点でそのまま続行します。以前は `<folder>\\.aidlc-transaction.lock cannot be read.` と、既に存在しないフォルダの削除手順が出ました。ハードリンクされたファイルの読み取り拒否は、どのシェルでも読める言葉(「Copy the file, delete the original, give the copy the original's name, then re-run.」(元のファイルをコピーし、元のファイルを削除し、コピーに元の名前を付けてから、再実行する、という意味))
- `/claims/48/basis_i18n/en`: add
  - new: "Kiro is named in the CHANGELOG line; the link to AWS development rests on the assumption that the team develops on AWS and uses Kiro as its harness."
- `/claims/48/basis_i18n/ja`: add
  - new: "CHANGELOG の行には Kiro が挙げられている。AWS 開発との結び付きは、チームが AWS 上で開発し、ハーネスとして Kiro を使っているという仮定に基づく。"
- `/claims/50/basis`: change
  - old: "The changelog states the new exit code and status behavior for scripts but names no AWS service. That a pipeline calls these commands is an assumption about the reader's setup."
  - new: "The CHANGELOG states the new exit code and status behavior for scripts but names no AWS service. That a pipeline calls these commands is an assumption about the reader's setup."
- `/claims/50/basis_i18n/en`: add
  - new: "The CHANGELOG states the new exit code and status behavior for scripts but names no AWS service. That a pipeline calls these commands is an assumption about the reader's setup."
- `/claims/50/basis_i18n/ja`: add
  - new: "CHANGELOG は、スクリプト向けの新しい終了コードとステータスの動作を述べているが、AWS サービスは挙げていない。パイプラインがこれらのコマンドを呼び出しているというのは、読者の環境についての仮定である。"
- `/claims/51/basis_i18n/en`: add
  - new: "Inference from the stated before and after behavior of unit pin and the checkpoint; no measurement of team outcomes is in the source."
- `/claims/51/basis_i18n/ja`: add
  - new: "unit pin とチェックポイントについて述べられた変更前後の動作からの推論である。チームの成果についての測定はソースにない。"
- `/claims/54/basis_i18n/en`: add
  - new: "Advice derived from the stated exit 5 and the action-needed status; the CHANGELOG does not tell script authors how to treat that code, so this is a reading of what the status means."
- `/claims/54/basis_i18n/ja`: add
  - new: "述べられている exit 5 と action-needed ステータスから導いた助言である。CHANGELOG はスクリプト作成者にそのコードの扱い方を示していないため、これはステータスの意味の解釈である。"
- `/claims/55/basis`: add
  - new: "The CHANGELOG says `aidlc unit pin` is refused with the conflicting files and the owner's next step, and \"push main first\" when main holds a landing that is not pushed yet. The order merge main, resolve the files, publish again, pin again is this analysis's reading, not a quoted instruction."
- `/claims/55/basis_i18n/en`: add
  - new: "The CHANGELOG says `aidlc unit pin` is refused with the conflicting files and the owner's next step, and \"push main first\" when main holds a landing that is not pushed yet. The order merge main, resolve the files, publish again, pin again is this analysis's reading, not a quoted instruction."
- `/claims/55/basis_i18n/ja`: add
  - new: "CHANGELOG は、`aidlc unit pin` が衝突するファイルと所有者の次の手順付きで拒否されること、main に未 push の着地がある場合は「push main first」と案内されることを述べている。main をマージし、ファイルを解決し、再度公開してから pin し直す、という順序は、この分析の読み取りであり、引用した指示ではない。"
- `/claims/55/kind`: change
  - old: "FACT"
  - new: "INFERENCE"
- `/claims/56/basis`: add
  - new: "The CHANGELOG says a flag or word that `aidlc system workspace-sync` does not accept is rejected by name, and that such calls used to start a real sync. That a script which must change nothing should stop making the call is this analysis's advice, not a CHANGELOG statement."
- `/claims/56/basis_i18n/en`: add
  - new: "The CHANGELOG says a flag or word that `aidlc system workspace-sync` does not accept is rejected by name, and that such calls used to start a real sync. That a script which must change nothing should stop making the call is this analysis's advice, not a CHANGELOG statement."
- `/claims/56/basis_i18n/ja`: add
  - new: "CHANGELOG は、`aidlc system workspace-sync` が受け付けないフラグや語は名指しで拒否されること、以前はそのような呼び出しが実際の同期を始めていたことを述べている。何も変更したくないスクリプトは呼び出し自体をやめるべきだ、というのはこの分析の助言であり、CHANGELOG の記述ではない。"
- `/claims/56/kind`: change
  - old: "FACT"
  - new: "INFERENCE"
- `/claims/57/basis`: add
  - new: "The CHANGELOG says `aidlc engine worktree purge`, `restore`, `list` and `info` now refuse a word they do not read, and that a purge used to delete every parked attempt for that slug. The advice not to drop the word to make a call pass, and to check the call before running it, is this analysis's rea
- `/claims/57/basis_i18n/en`: add
  - new: "The CHANGELOG says `aidlc engine worktree purge`, `restore`, `list` and `info` now refuse a word they do not read, and that a purge used to delete every parked attempt for that slug. The advice not to drop the word to make a call pass, and to check the call before running it, is this analysis's rea
- `/claims/57/basis_i18n/ja`: add
  - new: "CHANGELOG は、`aidlc engine worktree purge`、`restore`、`list`、`info` が解釈できない語を拒否するようになったこと、以前は purge がその slug の保存された試行を全て削除していたことを述べている。語を削除して呼び出しを通さないこと、実行前に呼び出しを確認することという助言は、この分析の読み取りであり、CHANGELOG の指示ではない。"
- `/claims/57/kind`: change
  - old: "FACT"
  - new: "INFERENCE"
- `/claims/59/basis_i18n/en`: add
  - new: "Advice derived from the statement that ok and the exit code are unchanged while status can read warning; the CHANGELOG does not prescribe how a script should decide."
- `/claims/59/basis_i18n/ja`: add
  - new: "ok と終了コードは変わらず、ステータスが warning と表示されることがあるという記述から導いた助言である。CHANGELOG はスクリプトがどう判断すべきかを定めていない。"
- `/claims/6/text/ja`: change
  - old: "エージェントが「任せる」として記録する選択には、その質問以降のあなたの返答が必要になりました。見せていない質問に答えたという記録は残りません(opencode では Reverse Engineering の Approve が Requirements Analysis に進み、あなた名義で「Guide me」が記録されることがありました)。質問の後の「Up to you」や最初の依頼の「pick the defaults」は従来どおり有効で、再質問されません。"
  - new: "エージェントが「任せる」として記録する選択には、その質問以降の利用者の返答が必要になりました。見せていない質問に答えたという記録は残りません(opencode では Reverse Engineering の Approve が Requirements Analysis に進み、利用者名義で「Guide me」が記録されることがありました)。質問の後の「Up to you」や最初の依頼の「pick the defaults」は従来どおり有効で、再質問されません。"
- `/claims/67/basis_i18n/en`: add
  - new: "The cited lines describe team Unit behavior (pin conflict check, team board, claim file reading) and a Unit checkpoint for work done alone; the limit to team projects is a reading of those lines, not a sentence of the CHANGELOG."
- `/claims/67/basis_i18n/ja`: add
  - new: "参照された行は、チームの Unit の動作(pin 競合チェック、チームボード、claim ファイルの読み取り)と、単独で行った作業の Unit チェックポイントを説明している。チームプロジェクトに限定するのはそれらの行の解釈であり、CHANGELOG の文ではない。"
- `/claims/7/text/en`: change
  - old: "On Claude Code, Codex CLI and Kiro (Kiro IDE, and Kiro CLI on its v3 engine), AI-DLC now reads your request from the line you typed, not from the agent retyping of it, including Claude Code shortcuts such as `/aidlc-bugfix`. On Claude Code and Codex CLI the plan question quotes it as typed."
  - new: "On Claude Code, Codex CLI and Kiro (Kiro IDE, and Kiro CLI on its v3 engine), AI-DLC now reads your request from the line you typed, not from the agent's retyping of it, including Claude Code shortcuts such as `/aidlc-bugfix`. On Claude Code and Codex CLI the plan question quotes it as typed."
- `/claims/7/text/ja`: change
  - old: "Claude Code、Codex CLI、Kiro(Kiro IDE と v3 エンジンの Kiro CLI)では、AI-DLC はエージェントが打ち直した文ではなく、あなたが入力した行から依頼を読みます。Claude Code のショートカット(`/aidlc-bugfix` など)も対象です。Claude Code と Codex CLI ではプラン質問が入力どおりに引用されます。"
  - new: "Claude Code、Codex CLI、Kiro(Kiro IDE と v3 エンジンの Kiro CLI)では、AI-DLC はエージェントが打ち直した文ではなく、利用者が入力した行から依頼を読みます。Claude Code のショートカット(`/aidlc-bugfix` など)も対象です。Claude Code と Codex CLI ではプラン質問が入力どおりに引用されます。"
- `/claims/8/text/ja`: change
  - old: "承認は一度で済みます。レビュー済みゲートでの「R-01 と R-02 を提案どおり直して進めて」は、修正後にそのゲートを承認し、2 回目の承認を求めません。strict の Guard Policy では、変更後にレビューされた文書への承認が通り、あなたが出していない Request Changes が記録されることも再質問もありません。チーム Unit のゲートでの Approve が `report --result approved for unit ... requires --user-input with the human's reply.` で止まることもなくなりました。"
  - new: "承認は一度で済みます。レビュー済みゲートでの「R-01 と R-02 を提案どおり直して進めて」は、修正後にそのゲートを承認し、2 回目の承認を求めません。strict の Guard Policy では、変更後にレビューされた文書への承認が通り、利用者が出していない Request Changes が記録されることも再質問もありません。チーム Unit のゲートでの Approve が `report --result approved for unit ... requires --user-input with the human's reply.` で止まることもなくなりました。"
- `/claims/80/basis_i18n/en`: add
  - new: "Derived from the CHANGELOG statement that status can read warning where it read ok while ok and the exit code are unchanged; how any given CI job evaluates status is not in the source."
- `/claims/80/basis_i18n/ja`: add
  - new: "ok と終了コードは変わらないまま、ok だった箇所でステータスが warning と表示されることがあるという CHANGELOG の記述から導いたものである。個々の CI ジョブがステータスをどう評価するかはソースにない。"
- `/claims/9/text/en`: change
  - old: "One question for several stages (Construction Unit by Unit, Unit checkpoints off) now shows every listed stage open findings before you answer; before, it showed the first stage and said none were open. \"Approve, and fix the rate limit point in NFR Requirements\" approves every listed stage and re
  - new: "One question for several stages (Construction Unit by Unit, Unit checkpoints off) now shows every listed stage's open findings before you answer; before, it showed the first stage and said none were open. \"Approve, and fix the rate limit point in NFR Requirements\" approves every listed stage and
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/claim_ids/7`: change
  - old: "how-to-use-6"
  - new: "specific-changes-25"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "This release is breaking for scripts: `aidlc config` (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync (exit 0) and the `aidlc doctor` `status` change. Do not fix a rejected `aidlc engine worktree purge` call
  - new: "This release is breaking for scripts: `aidlc config` in a project set up by an AI-DLC newer than this computer's (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync with no plugin installed (exit 0) and the `ai
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "スクリプトにとって破壊的なリリースです。`aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。拒否された `aidlc engine worktree purge` の呼び出しは、語を削除して通さないでください。絞り込みのない purge は、その slug の保存された試行を全て削除していました。"
  - new: "スクリプトにとって破壊的なリリースです。このコンピューターより新しい AI-DLC で設定されたプロジェクトでの `aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、プラグインが入っていないプロジェクトでの plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。2.11.5 より前は、絞り込みのない `purge` が、その slug の保存された試行
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "`aidlc config` no longer takes a project set up by a newer AI-DLC down to an older release, and offers the update instead."
  - new: "`aidlc config` no longer takes a project that was set up by an AI-DLC newer than this computer's down to an older release, and offers the update instead."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "新しい AI-DLC が設定したプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。"
  - new: "このコンピューターより新しい AI-DLC で設定されたプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。"
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "プラン質問への返答とモード設定の扱いが修正され、自分の言葉の返答でも入力した depth、レビュー水準、Guard Policy で作業が始まります。strict ロック下でも低い設定が通りません。"
  - new: "プラン質問への返答と、依頼と一緒に入力した設定(depth、レビュー水準、Guard Policy)の扱いが修正され、自分の言葉の返答でも入力した depth、レビュー水準、Guard Policy で作業が始まります。strict ロック下でも低い設定が通りません。"
- `/source_metadata/analysis/quick_summary/7/action_needed`: add
  - new: "REQUIRED"
- `/source_metadata/analysis/quick_summary/7/claim_ids/0`: add
  - new: "how-to-use-4"
- `/source_metadata/analysis/quick_summary/7/claim_ids/1`: add
  - new: "how-to-use-5"
- ... 33 more in diff.json
