# aidlc-release-v2.11.5 (REVIEW_REQUIRED)

Old record hash: `4a4fe861dc6db92b91ac083215bb3d93ac867b0e98f7798c0b437bd47d951825`
New record hash: `2b67dedf281c09c7e6bd8ca05590ba45ffced74ff09b7cc5dbd154558d00ef20`
Old approved review digest: `a9579523cd9ec1e4e50c4434a74a41a76963ac7aadf01c4ac7a1e41f3652d660`
New review digest: `2b67dedf281c09c7e6bd8ca05590ba45ffced74ff09b7cc5dbd154558d00ef20`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 7 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M6): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 JA C-L1): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C8): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M6, R2-JA-C-L1, R3-EN-C8

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 7 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2 and 3 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (42 field changes; full list in candidates/aidlc-release-v2.11.5/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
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
- `/claims/67/basis_i18n/en`: add
  - new: "The cited lines describe team Unit behavior (pin conflict check, team board, claim file reading) and a Unit checkpoint for work done alone; the limit to team projects is a reading of those lines, not a sentence of the CHANGELOG."
- `/claims/67/basis_i18n/ja`: add
  - new: "参照された行は、チームの Unit の動作(pin 競合チェック、チームボード、claim ファイルの読み取り)と、単独で行った作業の Unit チェックポイントを説明している。チームプロジェクトに限定するのはそれらの行の解釈であり、CHANGELOG の文ではない。"
- `/claims/80/basis_i18n/en`: add
  - new: "Derived from the CHANGELOG statement that status can read warning where it read ok while ok and the exit code are unchanged; how any given CI job evaluates status is not in the source."
- `/claims/80/basis_i18n/ja`: add
  - new: "ok と終了コードは変わらないまま、ok だった箇所でステータスが warning と表示されることがあるという CHANGELOG の記述から導いたものである。個々の CI ジョブがステータスをどう評価するかはソースにない。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "This release is breaking for scripts: `aidlc config` (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync (exit 0) and the `aidlc doctor` `status` change. Do not fix a rejected `aidlc engine worktree purge` call
  - new: "This release is breaking for scripts: `aidlc config` (exit 5), `aidlc unit pin` (exit 1), `aidlc system workspace-sync` and `aidlc engine worktree` (exit 1 for an unsupported word), plugin sync (exit 0) and the `aidlc doctor` `status` change. If `aidlc engine worktree purge` rejects a call, do not 
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "スクリプトにとって破壊的なリリースです。`aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。拒否された `aidlc engine worktree purge` の呼び出しは、語を削除して通さないでください。絞り込みのない purge は、その slug の保存された試行を全て削除していました。"
  - new: "スクリプトにとって破壊的なリリースです。`aidlc config`(終了コード 5)、`aidlc unit pin`(終了コード 1)、`aidlc system workspace-sync` と `aidlc engine worktree`(未対応の語で終了コード 1)、plugin sync(終了コード 0)、`aidlc doctor` の `status` が変わります。`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通さないでください。エラーメッセージが示すフラグ名を付けて値を渡してください。2.11.5 より前は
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
  - new: "independent-review-round-3"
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
- `/summary/en`: change
  - old: "AI-DLC 2.11.5 rolls up the user-visible changes since 2.11.4 and is breaking for scripts. `aidlc config` no longer takes a newer project down and stops with exit 5, and the exit codes or status of `aidlc unit pin`, `aidlc system workspace-sync`, `aidlc engine worktree`, plugin sync and `aidlc docto
  - new: "AI-DLC 2.11.5 rolls up the user-visible changes since 2.11.4 and is breaking for scripts. `aidlc config` no longer takes a newer project down and stops with exit 5, and the exit codes or status of `aidlc unit pin`, `aidlc system workspace-sync`, `aidlc engine worktree`, plugin sync and `aidlc docto
- `/summary/ja`: change
  - old: "AI-DLC 2.11.5 は 2.11.4 以降のユーザー向け変更をまとめた、スクリプトにとって破壊的なリリースです。`aidlc config` は新しい AI-DLC のプロジェクトを引き下げず終了コード 5 で止まり、`aidlc unit pin`、`aidlc system workspace-sync`、`aidlc engine worktree`、plugin sync、`aidlc doctor` の終了コードや status が変わります。拒否された `aidlc engine worktree purge` の呼び出しは、解釈されない語を削除して通してはいけません。絞
  - new: "AI-DLC 2.11.5 は 2.11.4 以降のユーザー向け変更をまとめた、スクリプトにとって破壊的なリリースです。`aidlc config` は新しい AI-DLC のプロジェクトを引き下げず終了コード 5 で止まり、`aidlc unit pin`、`aidlc system workspace-sync`、`aidlc engine worktree`、plugin sync、`aidlc doctor` の終了コードや status が変わります。`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通してはいけません。エラ
- `/title/en`: change
  - old: "AI-DLC v2.11.5: Main technical changes"
  - new: "AI-DLC v2.11.5: Breaking for scripts: config, unit pin, worktree and doctor"
- `/title/ja`: change
  - old: "AI-DLC v2.11.5: 主な技術的変更"
  - new: "AI-DLC v2.11.5: スクリプトに破壊的な変更(config、unit pin、worktree、doctor)"
