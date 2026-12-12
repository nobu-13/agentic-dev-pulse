# aidlc-release-v2.8.1 (REVIEW_REQUIRED)

Old record hash: `c7fab8211c3753c12c9dbbf621298ffe03a7d213d4c1e36eabc26b8eabbf7edc`
New record hash: `f712b3b714ede611d82b60a95063a43bb6c2c2ea2f22feb6f37f0354d2e5b6a2`
Old approved review digest: `879b8f11ec71364c6804bf4e8287ca870f08cabc6da7ef4556c4829bf3f03a50`
New review digest: `f712b3b714ede611d82b60a95063a43bb6c2c2ea2f22feb6f37f0354d2e5b6a2`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 3 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-L6, JA P-08): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 19, R2 EN 32): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 6 independent review text fixes (R6 PAR O-9): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 5 independent review text fixes (R5 JA C-L1): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 JA S-L4, R3 JA S-M1): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-L6, R1-JA-P-08, R2-EN-19, R2-EN-32, R3-JA-S-L4, R3-JA-S-M1, R5-JA-C-L1, R6-PAR-O-9

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 3 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (53 field changes; full list in candidates/aidlc-release-v2.8.1/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/en`: change
  - old: "According to the CHANGELOG, every native GitHub Copilot and Cursor hook was dead in the 2.8.0 native install, because the 2.8.0 packager mapped those adapters onto the one-argument core-hook route. 2.8.1 fixes this."
  - new: "According to the CHANGELOG, no native GitHub Copilot or Cursor hook worked in the 2.8.0 native install, because the 2.8.0 packager mapped those adapters onto the one-argument core-hook route. 2.8.1 fixes this."
- `/claims/0/text/ja`: change
  - old: "CHANGELOGによると、 2.8.0 のネイティブインストールでは、 2.8.0 のパッケージャがCopilotとCursorのアダプターを 単一引数のコアフック経路に割り当てたため、ネイティブのGitHub CopilotとCursorのフックが全て動作しませんでした。 2.8.1 でこれを修正しています。"
  - new: "CHANGELOGによると、2.8.0 のネイティブインストールでは、2.8.0 のパッケージャがCopilotとCursorのアダプターを単一引数のコアフック経路に割り当てたため、ネイティブのGitHub CopilotとCursorのフックが全て動作しませんでした。2.8.1 でこれを修正しています。"
- `/claims/13/text/ja`: change
  - old: "`aidlc doctor` が示す対処は `aidlc config` です。ワークスペースシェルを `dist/<harness>/` からコピーする案内は出なくなりました。"
  - new: "`aidlc doctor` が示す対処は `aidlc config` です。ワークスペースのハーネスファイル一式を `dist/<harness>/` からコピーする案内は出なくなりました。"
- `/claims/14/text/ja`: change
  - old: "対象は 2.8.0 のネイティブインストールを使う利用者です。特にGitHub CopilotまたはCursorのフックを使う場合は、 2.8.0 ではフックが動作しなかったため影響が大きくなります。また、最新版のインストールで `aidlc update` が失敗した場合も対象です。"
  - new: "対象は 2.8.0 のネイティブインストールを使う利用者です。特にGitHub CopilotまたはCursorのフックを使う場合は、2.8.0 ではフックが動作しなかったため影響が大きくなります。また、最新版のインストールで `aidlc update` が失敗した場合も対象です。"
- `/claims/20/text/ja`: change
  - old: "Cursorの `failClosed` フックは、許可されたツールでも出力が無いために全ツール呼び出しをブロックしていました。 2.8.1 では許可JSONを返すため、許可されたツールは通ります。"
  - new: "Cursorの `failClosed` フックは、許可されたツールでも出力が無いために全ツール呼び出しをブロックしていました。2.8.1 では許可JSONを返すため、許可されたツールは通ります。"
- `/claims/21/basis`: change
  - old: "The CHANGELOG says every native Copilot and Cursor hook was dead and lists guard among the delegated Copilot hooks. It does not say what happened to individual tool calls, so what was or was not checked in that period is an inference."
  - new: "The CHANGELOG says no native Copilot or Cursor hook worked and lists guard among the delegated Copilot hooks. For Cursor it says the failClosed hook blocked every tool call. For Copilot it does not say what happened to individual tool calls, so what was or was not checked in that period is an infer
- `/claims/21/basis_i18n/en`: add
  - new: "The CHANGELOG says no native Copilot or Cursor hook worked and lists guard among the delegated Copilot hooks. For Cursor it says the failClosed hook blocked every tool call. For Copilot it does not say what happened to individual tool calls, so what was or was not checked in that period is an infer
- `/claims/21/basis_i18n/ja`: add
  - new: "CHANGELOG は、ネイティブの Copilot と Cursor のフックがすべて動作しておらず、委任された Copilot フックに guard が含まれると述べている。Cursor については failClosed フックが全ツール呼び出しをブロックしたと書かれている。Copilot については個々のツール呼び出しがどうなったかは書かれていないため、その期間に何が確認され何が確認されなかったかは推論である。"
- `/claims/21/text/en`: change
  - old: "In 2.8.0 on Copilot and Cursor the hooks were all dead, so the guard hook may not have performed the checks you expected. It is worth reviewing the control state for the period in which you ran 2.8.0."
  - new: "In 2.8.0 on Copilot, the hooks failed on every event, so the guard hook may not have performed the checks you expected. On Cursor, the `failClosed` `preToolUse` hook returned no output and so blocked every tool call, which is a different failure: tool calls were stopped rather than let through unch
- `/claims/21/text/ja`: change
  - old: "2.8.0 のCopilotとCursorではフックが全て動かなかったため、guardフックが期待した確認を行っていなかった可能性があります。 2.8.0 を使っていた期間の統制状況を確認する価値があります。"
  - new: "2.8.0 のCopilotでは、フックが全イベントで失敗していたため、guardフックが期待した確認を行っていなかった可能性があります。Cursorでは、`failClosed` な `preToolUse` フックが何も出力せず、全ツール呼び出しをブロックしていました。これはCopilotとは別の不具合で、ツール呼び出しは確認なしに通ったのではなく、止められていました。2.8.0 を使っていた期間の統制状況を確認する価値があります。"
- `/claims/25/text/ja`: change
  - old: "これらの修正が実際に動作するかどうかは、この分析では実行も確認もしていません。ここに書いた動作は、CHANGELOGの記述に基づくものです。"
  - new: "これらの修正が実際に動作するかどうかは、この分析では実行も確認もしていません。ここに書いた動作は、CHANGELOGの記述だけに基づくものです。"
- `/claims/6/text/ja`: change
  - old: "CHANGELOGによると、`aidlc doctor` は、ワークスペースシェルを `dist/<harness>/` からコピーするよう案内しなくなりました。READMEからは、ネイティブ資産が提供されるまでソースチェックアウトからインストールするよう勧める、 2.8.0 以前の注記が削除されました。"
  - new: "CHANGELOGによると、`aidlc doctor` は、ワークスペースのハーネスファイル一式を `dist/<harness>/` からコピーするよう案内しなくなりました。READMEからは、ネイティブ資産が提供されるまでソースチェックアウトからインストールするよう勧める、2.8.0 以前の注記が削除されました。"
- `/claims/7/basis_i18n/en`: add
  - new: "The CHANGELOG describes the umask-dependent exit 4 failure of aidlc update and its fix. It does not mention AWS or any pipeline. That a team runs aidlc update from AWS-related automation is an assumption made here."
- `/claims/7/basis_i18n/ja`: add
  - new: "CHANGELOG は、umask に依存する aidlc update の exit 4 失敗とその修正を説明している。AWS やパイプラインには言及していない。チームが AWS 関連の自動化から aidlc update を実行しているというのは、ここでの仮定である。"
- `/claims/9/basis`: change
  - old: "The CHANGELOG says the native Copilot and Cursor hooks were dead in 2.8.0 and now run, and it names the delegated Copilot hooks. That these hooks provide the controls a team relies on is inferred from the hook names."
  - new: "The CHANGELOG says the native Copilot and Cursor hooks did not work in 2.8.0 and now run, and it names the delegated Copilot hooks. That these hooks provide the controls a team relies on is inferred from the hook names."
- `/claims/9/basis_i18n/en`: add
  - new: "The CHANGELOG says the native Copilot and Cursor hooks did not work in 2.8.0 and now run, and it names the delegated Copilot hooks. That these hooks provide the controls a team relies on is inferred from the hook names."
- `/claims/9/basis_i18n/ja`: add
  - new: "CHANGELOG は、2.8.0 ではネイティブの Copilot と Cursor のフックが動作しておらず、現在は動作すると述べ、委任された Copilot フックを挙げている。これらのフックがチームの頼るコントロールを提供しているというのは、フック名からの推論である。"
- `/claims/9/text/ja`: change
  - old: "GitHub CopilotまたはCursorでAI-DLCのフック(audit、sensor、guard、state、Stop)に頼るチームは、 2.8.0 では機能していなかった統制を 2.8.1 で使えるようになると考えられます。"
  - new: "GitHub CopilotまたはCursorでAI-DLCのフック(audit、sensor、guard、state、Stop)に頼るチームは、2.8.0 では機能していなかった統制を 2.8.1 で使えるようになると考えられます。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "According to the CHANGELOG, native GitHub Copilot and Cursor hooks were all dead in 2.8.0. 2.8.1 fixes them, and Cursor now gets an allow JSON for allowed tools."
  - new: "According to the CHANGELOG, native GitHub Copilot and Cursor hooks did not work in 2.8.0. 2.8.1 fixes them, and Cursor now gets an allow JSON for allowed tools."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "CHANGELOGによると、ネイティブのGitHub CopilotとCursorのフックは 2.8.0 では全て動作しませんでした。 2.8.1 で修正され、Cursorの許可ツールには許可JSONが返ります。"
  - new: "CHANGELOGによると、ネイティブのGitHub CopilotとCursorのフックは 2.8.0 では全て動作しませんでした。2.8.1 で修正され、Cursorの許可ツールには許可JSONが返ります。"
- `/source_metadata/analysis/quick_summary/1/text/ja`: change
  - old: "`aidlc update`、または `install.sh`/`install.ps1` でバージョン 2.8.1 を指定して更新します。 2.8.0 で設定したCopilot/Cursorのプロジェクトは、バイナリ更新だけで動作します。"
  - new: "`aidlc update`、または `install.sh`/`install.ps1` でバージョン 2.8.1 を指定して更新します。2.8.0 で設定したCopilot/Cursorのプロジェクトは、バイナリ更新だけで動作します。"
- `/source_metadata/analysis/quick_summary/5/text/en`: change
  - old: "If you used native GitHub Copilot or Cursor hooks on 2.8.0, the guard hook may not have run; consider reviewing the control state for that period."
  - new: "If you used native GitHub Copilot hooks on 2.8.0, the guard hook may not have run, so consider reviewing the control state for that period. On Cursor the failure was different: the `failClosed` hook blocked every tool call."
- `/source_metadata/analysis/quick_summary/5/text/ja`: change
  - old: "2.8.0 のネイティブ版で GitHub Copilot または Cursor のフックを使っていた場合、guard フックが動いていなかった可能性があるため、その期間の統制状況の確認を検討してください。"
  - new: "2.8.0 のネイティブ版で GitHub Copilot のフックを使っていた場合、guard フックが動いていなかった可能性があるため、その期間の統制状況の確認を検討してください。Cursor では不具合の内容が異なり、`failClosed` フックが全ツール呼び出しをブロックしていました。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "c7fab8211c3753c12c9dbbf621298ffe03a7d213d4c1e36eabc26b8eabbf7edc"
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
  - new: "independent-review-round-6"
- `/source_metadata/phase1_1_revision/review_status`: add
  - new: "REVIEW_REQUIRED"
- `/source_metadata/phase1_1_revision/revision`: add
  - new: "phase-1.1/WP9"
- `/source_metadata/phase1_1_revision/round1_fixes/0`: add
  - new: "EN O-L6"
- `/source_metadata/phase1_1_revision/round1_fixes/1`: add
  - new: "JA P-08"
- `/source_metadata/phase1_1_revision/round1_fixes/2`: add
  - new: "EN O-L1 title"
- `/source_metadata/phase1_1_revision/round2_fixes/0`: add
  - new: "R2 EN 19"
- `/source_metadata/phase1_1_revision/round2_fixes/1`: add
  - new: "R2 EN 32"
- `/source_metadata/phase1_1_revision/round3_fixes/0`: add
  - new: "R3 JA S-L4"
- `/source_metadata/phase1_1_revision/round3_fixes/1`: add
  - new: "R3 JA S-M1"
- `/source_metadata/phase1_1_revision/round5_fixes/0`: add
  - new: "R5 JA C-L1"
- `/source_metadata/phase1_1_revision/round6_fixes/0`: add
  - new: "R6 PAR O-9"
- `/summary/en`: change
  - old: "2.8.1 is a fix release for defects found in the 2.8.0 native install. According to the CHANGELOG, it repairs Enter-to-accept-default in `aidlc config`, the umask-dependent `aidlc update` failure (exit 4), and the dead GitHub Copilot and Cursor hooks. Projects configured by 2.8.0 work once the binar
  - new: "2.8.1 is a fix release for defects found in the 2.8.0 native install. According to the CHANGELOG, it repairs Enter-to-accept-default in `aidlc config`, the umask-dependent `aidlc update` failure (exit 4), and the GitHub Copilot and Cursor hooks that did not work. Copilot and Cursor projects configu
- `/summary/ja`: change
  - old: "2.8.1 は、 2.8.0 のネイティブインストールで見つかった不具合の修正リリースです。CHANGELOGによると、`aidlc config` のEnter既定値受け入れ、umask依存の `aidlc update` の失敗(終了コード 4)、動作しなかったGitHub CopilotとCursorのフックが直りました。 2.8.0 で設定したプロジェクトは、バイナリを更新すれば動作します。"
  - new: "2.8.1 は、2.8.0 のネイティブインストールで見つかった不具合の修正リリースです。CHANGELOGによると、`aidlc config` のEnter既定値受け入れ、umask依存の `aidlc update` の失敗(終了コード 4)、動作しなかったGitHub CopilotとCursorのフックが直りました。2.8.0 で設定した Copilot と Cursor のプロジェクトは、バイナリを更新すれば動作します。"
- `/title/en`: change
  - old: "AI-DLC v2.8.1: Main technical changes"
  - new: "AI-DLC v2.8.1: Fixes for Copilot and Cursor hooks and umask update failure"
- `/title/ja`: change
  - old: "AI-DLC v2.8.1: 主な技術的変更"
  - new: "AI-DLC v2.8.1: Copilot と Cursor のフックと umask 起因の update 失敗を修正"
