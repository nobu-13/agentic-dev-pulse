# aidlc-release-v2.11.5 (REVIEW_REQUIRED)

Old record hash: `4a4fe861dc6db92b91ac083215bb3d93ac867b0e98f7798c0b437bd47d951825`
New record hash: `d17ba1a9c0d2f51e0395e1a745b021d95b40889335e8ada1b3d0f5a0a3e46cf1`
Old approved review digest: `a9579523cd9ec1e4e50c4434a74a41a76963ac7aadf01c4ac7a1e41f3652d660`
New review digest: `d17ba1a9c0d2f51e0395e1a745b021d95b40889335e8ada1b3d0f5a0a3e46cf1`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA C-L1): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-11, R4 JA C2, R4 JA C7): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M6, R2-JA-C-L1, R3-EN-C8, R4-EN-S-11, R4-JA-C2, R4-JA-C7

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4 and 5 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (55 field changes; full list in candidates/aidlc-release-v2.11.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "AI-DLC 2.11.5 rolls up the user-visible changes merged since 2.11.4 and is labelled breaking for scripts. The themes are how answers to the plan question are handled, one-time approvals, protection of projects set up by a newer AI-DLC, Units Generation, the build, team work, and per-harness fixes."
  - new: "AI-DLC 2.11.5 rolls up the user-visible changes merged since 2.11.4 and is labeled breaking for scripts. The themes are how answers to the plan question are handled, one-time approvals, protection of projects set up by an AI-DLC newer than the computer's, Units Generation, the build, team work, and
- `/claims/0/text/ja`: change
  - old: "AI-DLC 2.11.5 は 2.11.4 以降にマージされたユーザー向け変更をまとめたリリースで、互換性の区分は「スクリプトにとって破壊的」です。主題は、プラン質問への返答の扱い、承認の一回化、新しい AI-DLC が設定したプロジェクトの保護、Unit 生成、ビルド、チーム作業、各ハーネスの修正です。"
  - new: "AI-DLC 2.11.5 は 2.11.4 以降にマージされたユーザー向け変更をまとめたリリースで、互換性の区分は「スクリプトにとって破壊的」です。主題は、プラン質問への返答の扱い、承認の一回化、このコンピューターより新しい AI-DLC で設定されたプロジェクトの保護、Unit 生成、ビルド、チーム作業、各ハーネスの修正です。"
- `/claims/17/text/ja`: change
  - old: "開発者は承認された全コードプランからビルドします。Claude Code、GitHub Copilot、opencode では、AI-DLC が起動時にプランとテスト手順を開発者へ渡し、エージェントが打ち直した起動メッセージには頼りません。他のハーネスでは、エージェントが渡すべき出力を持つコマンドが示されます。CHANGELOG は Claude Code の測定として、開発者が最初の書き込み前に両ファイルを全部読んだのは 6 回中 6 回、プランに対する自前のシェル行であなたに確認が出たのは 2 回(以前は 8 回)だったと報告しています。"
  - new: "開発者は承認された全コードプランからビルドします。Claude Code、GitHub Copilot、opencode では、AI-DLC が起動時にプランとテスト手順を開発者へ渡し、エージェントが打ち直した起動メッセージには頼りません。他のハーネスでは、エージェントが渡すべき出力を持つコマンドが示されます。CHANGELOG は Claude Code の測定として、開発者が最初の書き込み前に両ファイルを全部読んだのは 6 回中 6 回、プランに対する自前のシェル行で利用者に確認が出たのは 2 回(以前は 8 回)だったと報告しています。"
- `/claims/19/text/ja`: change
  - old: "Unit のチェックポイントでの「Approve it as it is」は、チェックが通らない Unit(カバレッジ閾値未満でテストは全部成功など)を 1 ステップで承認し、あなたの言葉と失敗した実行を記録して core のチェック `bun test --coverage test/` が通らなかったと伝えます。以前は承認が拒否され同じチェックが再実行されました。チームが strict でロックしたチェックは必須のまま(設定場所を一度示す)で、タイムアウト、中断、実行不能のチェックは見逃されません。"
  - new: "Unit のチェックポイントでの「Approve it as it is」は、チェックが通らない Unit(カバレッジ閾値未満でテストは全部成功など)を 1 ステップで承認し、利用者の言葉と失敗した実行を記録して core のチェック `bun test --coverage test/` が通らなかったと伝えます。以前は承認が拒否され同じチェックが再実行されました。チームが strict でロックしたチェックは必須のまま(設定場所を一度示す)で、タイムアウト、中断、実行不能のチェックは見逃されません。"
- `/claims/31/text/en`: change
  - old: "`aidlc config` can no longer move a project back to an older release. If the project was set up with a newer AI-DLC than the one installed, nothing is changed and a single line gives two ways forward (`Nothing changed: this project was set up with AI-DLC <its release>, and this computer is on <your
  - new: "`aidlc config` can no longer move a project back to an older release. If the project was set up with a newer AI-DLC than the one installed, nothing is changed and a single line gives two ways forward (`Nothing changed: this project was set up with AI-DLC <its release>, and this computer is on <your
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
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "This release is breaking for scripts: `aidlc config` (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync (exit 0) and the `aidlc doctor` `status` change. Do not fix a rejected `aidlc engine worktree purge` call
  - new: "This release is breaking for scripts: `aidlc config` in a project set up by an AI-DLC newer than this computer's (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync with no plugin installed (exit 0) and the `ai
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "スクリプトにとって破壊的なリリースです。`aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。拒否された `aidlc engine worktree purge` の呼び出しは、語を削除して通さないでください。絞り込みのない purge は、その slug の保存された試行を全て削除していました。"
  - new: "スクリプトにとって破壊的なリリースです。このコンピューターより新しい AI-DLC で設定されたプロジェクトでの `aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、プラグインが入っていないプロジェクトでの plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。`aidlc engine worktree purge` の呼び出しが拒否されたときは、余
- `/source_metadata/analysis/quick_summary/1/text/en`: change
  - old: "`aidlc config` no longer takes a project set up by a newer AI-DLC down to an older release, and offers the update instead."
  - new: "`aidlc config` no longer takes a project that was set up by an AI-DLC newer than this computer's down to an older release, and offers the update instead."
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "新しい AI-DLC が設定したプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。"
  - new: "このコンピューターより新しい AI-DLC で設定されたプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "4a4fe861dc6db92b91ac083215bb3d93ac867b0e98f7798c0b437bd47d951825"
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
  - new: "independent-review-round-5"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-M6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 JA C-L1"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 EN C8"
- `/source_metadata/phase1_1_revision/round4_fixes/0`: add
  - new: "R4 EN S-11"
- `/source_metadata/phase1_1_revision/round4_fixes/1`: add
  - new: "R4 JA C2"
- `/source_metadata/phase1_1_revision/round4_fixes/2`: add
  - new: "R4 JA C7"
- `/summary/en`: change
  - old: "AI-DLC 2.11.5 rolls up the user-visible changes since 2.11.4 and is breaking for scripts. `aidlc config` no longer takes a newer project down and stops with exit 5, and the exit codes or status of `aidlc unit pin`, `aidlc system workspace-sync`, `aidlc engine worktree`, plugin sync and `aidlc docto
  - new: "AI-DLC 2.11.5 rolls up the user-visible changes since 2.11.4 and is breaking for scripts. `aidlc config` no longer takes a project that was set up by an AI-DLC newer than this computer's down to an older release (it changes nothing and exits 5), and the exit codes or status of `aidlc unit pin`, `ai
- `/summary/ja`: change
  - old: "AI-DLC 2.11.5 は 2.11.4 以降のユーザー向け変更をまとめた、スクリプトにとって破壊的なリリースです。`aidlc config` は新しい AI-DLC のプロジェクトを引き下げず終了コード 5 で止まり、`aidlc unit pin`、`aidlc system workspace-sync`、`aidlc engine worktree`、plugin sync、`aidlc doctor` の終了コードや status が変わります。拒否された `aidlc engine worktree purge` の呼び出しは、解釈されない語を削除して通してはいけません。絞
  - new: "AI-DLC 2.11.5 は 2.11.4 以降のユーザー向け変更をまとめた、スクリプトにとって破壊的なリリースです。`aidlc config` は、このコンピューターより新しい AI-DLC で設定されたプロジェクトを古いリリースへ引き下げず、何も変更せずに終了コード 5 で止まり、`aidlc unit pin`、`aidlc system workspace-sync`、`aidlc engine worktree`、プラグインが入っていないプロジェクトでの plugin sync、`aidlc doctor` の終了コードや status が変わります。`aidlc engine
- `/title/en`: change
  - old: "AI-DLC v2.11.5: Main technical changes"
  - new: "AI-DLC v2.11.5: Breaking for scripts: config, unit pin, worktree and doctor"
- `/title/ja`: change
  - old: "AI-DLC v2.11.5: 主な技術的変更"
  - new: "AI-DLC v2.11.5: スクリプトに破壊的な変更(config、unit pin、worktree、doctor)"
