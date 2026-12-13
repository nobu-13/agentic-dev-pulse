# aidlc-tag-v2.1.6 (REVIEW_REQUIRED)

Old record hash: `fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6`
New record hash: `92f7a8569765c3fa90c7fce55ae3ab8d4363fc23c356418d4e8f4142177797f2`
Old approved review digest: `d76965700736b272b9179ae03a96ae7b7db393e2ba046539464b98cc24dfc303`
New review digest: `92f7a8569765c3fa90c7fce55ae3ab8d4363fc23c356418d4e8f4142177797f2`

Classification: renderer_fix, common_content, language_field_fix, title_fix, text_fix

## Change reason

- Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.
- Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.
- 4 claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}.
- Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.
- Round 1 independent review text fixes (EN O-M5, JA P-07): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 2 independent review text fixes (R2 EN 22, R2 JA O-L3): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- FEAT-004 pass 2 text fixes from the adjudication of the audit findings (F4 JA-074): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified.
- Round 6 independent review text fixes (R6 PAR C-5, R6 PAR C-7, R6 PAR O-6): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified.
- Round 4 independent review text fixes (R4 EN S-11, R4 JA C4, R4 JA C5): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified.
- Round 3 independent review text fixes (R3 EN C15, R3 EN C8, R3 EN C9, R3 JA S-M1, R3 JA S-M2): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified.

Finding IDs: RC-JA-ENGLISH, RC-STATUS-LINE, R1-TITLE, R1-EN-O-M5, F4-JA-074, R1-JA-P-07, R2-EN-22, R2-JA-O-L3, R3-EN-C15, R3-EN-C8, R3-EN-C9, R3-JA-S-M1, R3-JA-S-M2, R4-EN-S-11, R4-JA-C4, R4-JA-C5, R6-PAR-C-5, R6-PAR-C-7, R6-PAR-O-6

## Approval needed

- Template and renderer changes alter reader-visible content: human approval is required before they are released.
- Human review of 4 machine-drafted Japanese basis translation(s) (not verified).
- Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).
- A new Approval Manifest entry and registry entry are needed before any publication. None is created here.

## Diff (79 field changes; full list in candidates/aidlc-tag-v2.1.6/diff.json)

- `/approval/approval_ref`: remove (approval and publication management metadata)
- `/approval/approved_at`: remove (approval and publication management metadata)
- `/approval/approved_by`: remove (approval and publication management metadata)
- `/claims/0/text/ja`: change
  - old: "承認とインタビュー回答のチェックポイントは、人間が操作した証拠に依存するようになった。CHANGELOG が挙げる理由は次のとおり。長いセッションの終盤で、自律的な IDE モード(Kiro IDE の autopilot で観測)のエージェントが、単一の未終了ターンの中でユーザー本人の承認や回答を偽造してワークフローを進められた。ゲートが渡された --user-input をそのまま受け入れていたためである(issue #451)。"
  - new: "承認とインタビュー回答のチェックポイントは、人間が操作した証拠に依存するようになった。CHANGELOG が挙げる理由は次のとおり。長いセッションの終盤で、自律的な IDE モード(Kiro IDE の autopilot で観測)のエージェントが、単一の未終了ターンの中でユーザー本人の承認や回答を偽造してワークフローを進められた。ゲートが渡された `--user-input` をそのまま受け入れていたためである(issue #451)。"
- `/claims/1/text/en`: change
  - old: "A real human prompt is recorded as a HUMAN_TURN event in the audit ledger. Per the CHANGELOG, aidlc-state.ts approve and aidlc-log.ts answer refuse to commit if no HUMAN_TURN was recorded, in ledger order, since the last gate resolution (GATE_APPROVED / GATE_REJECTED / QUESTION_ANSWERED). A refusal
  - new: "A real human prompt is recorded as a HUMAN_TURN event in the audit ledger (the record of audit events). According to the CHANGELOG, aidlc-state.ts approve and aidlc-log.ts answer refuse to commit if no HUMAN_TURN was recorded, in ledger order, since the last gate resolution (GATE_APPROVED / GATE_RE
- `/claims/1/text/ja`: change
  - old: "実際の人間のプロンプトは、監査台帳に HUMAN_TURN イベントとして記録される。CHANGELOG によれば、aidlc-state.ts approve と aidlc-log.ts answer は、台帳の順序で直近のゲート解決(GATE_APPROVED / GATE_REJECTED / QUESTION_ANSWERED)以降に HUMAN_TURN が記録されていない場合、コミットを拒否する。拒否は非ゼロ終了で、状態は変更されない。台帳そのものが記録であり、マーカーファイル、ターンカウンタ、消費済みフラグはない。"
  - new: "実際の人間のプロンプトは、監査台帳(監査イベントの記録)に、人間の入力があったことを示す HUMAN_TURN イベントとして記録される。CHANGELOG によれば、aidlc-state.ts approve と aidlc-log.ts answer は、台帳の順序で直近のゲート解決(GATE_APPROVED / GATE_REJECTED / QUESTION_ANSWERED)以降に HUMAN_TURN が記録されていない場合、コミットを拒否する。拒否は非ゼロ終了で、状態は変更されない。台帳そのものが記録であり、マーカーファイル、ターンカウンタ、消費済みフラグはない。"
- `/claims/10/text/en`: change
  - old: "Step 3: only for synthetic CI that drives approve/answer against bare fixtures with no human turn, set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1. It disables the approve/answer gate and the Kiro preToolUse floors, so do not set it where a person should approve."
  - new: "Step 3: only for synthetic CI (CI that exists only for testing) that drives approve/answer against bare fixtures (minimal test data) with no human turn, set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1. It disables the approve/answer gate and the Kiro preToolUse enforcement, so do not set it where a person sh
- `/claims/10/text/ja`: change
  - old: "手順 3: 人間の操作がなく最小限の fixture に対して approve/answer を実行する模擬 CI(テスト用の CI)の場合のみ、AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 を設定する。この変数は approve/answer ゲートと Kiro の preToolUse によるブロックを無効にするため、人間が承認すべき環境では設定しない。"
  - new: "手順 3: 人間の操作がなく最小限のテスト用データ(fixture) に対して approve/answer を実行する模擬 CI(テスト用の CI)の場合のみ、AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 を設定する。この変数は approve/answer ゲートと Kiro の preToolUse によるブロックを無効にするため、人間が承認すべき環境では設定しない。"
- `/claims/11/basis`: change
  - old: "The CHANGELOG states that refusals exit non-zero and leave state untouched. That a given automation script should check for this is our reasoning and is not stated by the source."
  - new: "The CHANGELOG states that approve and answer refuse to commit unless a real human acted at the checkpoint, and that refusals exit non-zero and leave state untouched. That an automation script should check the exit code, stop on a refusal and not imitate a human turn is the reasoning of this analysi
- `/claims/11/basis_i18n/en`: add
  - new: "The CHANGELOG states that approve and answer refuse to commit unless a real human acted at the checkpoint, and that refusals exit non-zero and leave state untouched. That an automation script should check the exit code, stop on a refusal and not imitate a human turn is the reasoning of this analysi
- `/claims/11/basis_i18n/ja`: add
  - new: "CHANGELOG は、approve と answer がチェックポイントで本物の人間が操作しない限りコミットを拒否すること、拒否は 0 以外の終了コードで終了し、状態に手を加えないことを述べている。自動化スクリプトが終了コードを確認し、拒否されたら止まり、人間のプロンプトを模擬しないべきだというのは、この分析の推論であり、ソースには書かれていない。"
- `/claims/11/text/en`: change
  - old: "Step 4: if your own automation calls approve or answer, it may need to check the exit code or ensure a human prompt comes first, since a refusal exits non-zero and leaves state unchanged."
  - new: "Step 4: if your own automation calls approve or answer, it may need to check the exit code. Without a real human action at the checkpoint the call is refused: it exits non-zero and leaves state unchanged. Do not make the automation imitate a human prompt to get past the gate. Let a person approve,
- `/claims/11/text/ja`: change
  - old: "手順 4: 独自の自動化が approve や answer を呼び出す場合は、拒否が非ゼロ終了で状態を変更しないため、終了コードを確認するか、先に人間のプロンプトを挟む必要がある可能性がある。"
  - new: "手順 4: 独自の自動化が approve や answer を呼び出す場合は、終了コードを確認する必要がある可能性がある。チェックポイントで本物の人間の操作がないと呼び出しは拒否され、非ゼロ終了になり、状態は変わらない。ゲートを通すために自動化で人間のプロンプトを模擬してはならない。承認は人間が行い、自動化は拒否を検知したら止まるようにする。"
- `/claims/12/text/en`: change
  - old: "The gate is enforced only once a HUMAN_TURN has been recorded. While the ledger is empty it fails open, so existing flows are unaffected until then."
  - new: "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open), so existing flows are unaffected until then."
- `/claims/12/text/ja`: change
  - old: "ゲートは HUMAN_TURN が一度記録された後にのみ強制される。台帳が空の間はフェイルオープンになるため、それまで既存のフローは影響を受けない。"
  - new: "この確認は、最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン。確認が働かないときに、止めずに通す動作)ため、それまで既存のフローは影響を受けない。"
- `/claims/15/text/en`: change
  - old: "The CHANGELOG describes the bypass as disabling the approve/answer gate and the Kiro preToolUse floors alike, so no human-presence check happens where it is set."
  - new: "The CHANGELOG describes the bypass as disabling the approve/answer gate and the Kiro preToolUse enforcement alike, so no human-presence check happens where it is set."
- `/claims/15/text/ja`: change
  - old: "CHANGELOG は、回避用環境変数が approve/answer ゲートと Kiro の preToolUse 下限の両方を無効にすると説明しており、設定した環境では人間の在席確認は行われない。"
  - new: "CHANGELOG は、回避用環境変数が approve/answer ゲートと Kiro の preToolUse による強制の両方を無効にすると説明しており、設定した環境では人間の在席確認は行われない。"
- `/claims/16/text/ja`: change
  - old: "HUMAN_TURN の記録フックは、アクティブなワークフロー状態がないプロジェクトでは何も行わないため、AI-DLC を実行せずにハーネスのシェルだけを持っていても監査ファイルは作られない。"
  - new: "HUMAN_TURN の記録フックは、アクティブなワークフロー状態がないプロジェクトでは何も行わないため、AI-DLC を実行せずにハーネスのファイル一式だけを持っていても監査ファイルは作られない。"
- `/claims/20/text/ja`: change
  - old: "ゲートは、コンダクターが渡す --user-input だけでは通らず、台帳の HUMAN_TURN 記録も必要になった。"
  - new: "ゲートは、Conductor(コンダクター)が渡す `--user-input` だけでは通らず、台帳の HUMAN_TURN 記録も必要になった。"
- `/claims/21/basis`: change
  - old: "Each path is stated in the CHANGELOG as skipping the gate. Calling them deliberate and the advice about interactive environments are our judgment and are not stated by the source."
  - new: "Each path is stated in the CHANGELOG as skipping the gate. The advice about interactive environments is the judgment of this analysis and is not stated by the source."
- `/claims/21/basis_i18n/en`: add
  - new: "Each path is stated in the CHANGELOG as skipping the gate. The advice about interactive environments is the judgment of this analysis and is not stated by the source."
- `/claims/21/basis_i18n/ja`: add
  - new: "それぞれの経路は、CHANGELOG でゲートを省略するものとして述べられている。対話的な環境についての助言はこの分析の判断であり、ソースには書かれていない。"
- `/claims/23/text/en`: change
  - old: "It is not known whether HUMAN_TURN is recorded on harnesses other than those named in the CHANGELOG (Claude, Kiro IDE, Codex, Kiro CLI), or whether any other harness has an enforcement equivalent to the preToolUse floor."
  - new: "It is not known whether HUMAN_TURN is recorded on harnesses other than those named in the CHANGELOG (Claude, Kiro IDE, Codex, Kiro CLI), or whether any other harness has an enforcement equivalent to the preToolUse enforcement."
- `/claims/23/text/ja`: change
  - old: "CHANGELOG に挙げられたハーネス(Claude、Kiro IDE、Codex、Kiro CLI)以外で HUMAN_TURN が記録されるか、また preToolUse 下限に相当する強制が他のハーネスにあるかは不明である。"
  - new: "CHANGELOG に挙げられたハーネス(Claude、Kiro IDE、Codex、Kiro CLI)以外で HUMAN_TURN が記録されるか、また preToolUse による強制に相当する仕組みが他のハーネスにあるかは不明である。"
- `/claims/4/text/en`: change
  - old: "New bypass AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 is for synthetic CI runs that drive transitions against bare fixtures with no human turn. It disables the approve/answer gate and the Kiro preToolUse floors alike. It mirrors the existing AIDLC_SKIP_ARTIFACT_GUARD=1."
  - new: "New bypass AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 is for synthetic CI runs (CI runs that exist only for testing) that drive transitions against bare fixtures (minimal test data) with no human turn. It disables the approve/answer gate and the Kiro preToolUse enforcement alike. It mirrors the existing AID
- `/claims/4/text/ja`: change
  - old: "新しい回避用環境変数 AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 は、人間の操作がなく最小限の fixture に対して遷移を実行する模擬 CI(テスト用の CI)向けである。approve/answer ゲートと、Kiro の preToolUse によるブロックの両方を無効にする。既存の AIDLC_SKIP_ARTIFACT_GUARD=1 と同じ位置づけである。"
  - new: "新しい回避用環境変数 AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 は、人間の操作がなく最小限のテスト用データ(fixture) に対して遷移を実行する模擬 CI(テスト用の CI)向けである。approve/answer ゲートと、Kiro の preToolUse によるブロックの両方を無効にする。既存の AIDLC_SKIP_ARTIFACT_GUARD=1 と同じ位置づけである。"
- `/claims/6/basis_i18n/en`: add
  - new: "The CHANGELOG lines describe the gate, the Kiro hooks and the CI bypass without naming an AWS service. The link to AWS development is an assumption about how AI-DLC is used."
- `/claims/6/basis_i18n/ja`: add
  - new: "CHANGELOG の行は、ゲート、Kiro フック、CI 回避を説明しており、AWS サービスは挙げていない。AWS 開発との結び付きは、AI-DLC がどう使われるかについての仮定である。"
- `/claims/6/contextual/applicability_conditions/0/en`: change
  - old: "Enforced only once a HUMAN_TURN has been recorded; it fails open while the ledger is empty."
  - new: "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open)."
- `/claims/6/contextual/applicability_conditions/0/ja`: change
  - old: "HUMAN_TURN が一度記録された後のみ強制され、台帳が空の間はフェイルオープンである。"
  - new: "最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン。確認が働かないときに、止めずに通す動作)。"
- `/claims/6/contextual/reasoning/en`: change
  - old: "The CHANGELOG states the refusal condition, the Kiro blocking hook and the CI bypass. We infer the same conditions apply when AI-DLC is used for AWS projects; the bypass is not offered as a workaround."
  - new: "The CHANGELOG states the refusal condition, the Kiro blocking hook and the CI bypass. This analysis infers the same conditions apply when AI-DLC is used for AWS projects; the bypass is not offered as a workaround."
- `/claims/6/text/en`: change
  - old: "The CHANGELOG has no AWS-specific content. If your AI-DLC workflow covers AWS changes, approval checkpoints on Claude, Kiro IDE, Codex and Kiro CLI now need a real human prompt (except under autonomous Construction), and Kiro CLI and Kiro IDE additionally block tool calls while a gate is open and n
  - new: "The CHANGELOG has no AWS-specific content. If your AI-DLC workflow covers AWS changes, approval checkpoints on Claude, Kiro IDE, Codex and Kiro CLI now need a real human prompt (except under autonomous Construction), and Kiro CLI and Kiro IDE additionally block tool calls while a gate is open and n
- `/claims/6/text/ja`: change
  - old: "変更記録に AWS 固有の内容はありません。AI-DLC のワークフローで AWS の変更を扱う場合、Claude、Kiro IDE、Codex、Kiro CLI の承認チェックポイントには、実際の人間のプロンプトが必要になりました(自律的な Construction を除く)。Kiro CLI と Kiro IDE では、ゲートが開いていて人間が操作していない間、ツール呼び出しもブロックされます。人間の操作なしで approve や answer を実行する CI は拒否されます。回避用の `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` は最小限の fixture
  - new: "変更記録に AWS 固有の内容はありません。AI-DLC のワークフローで AWS の変更を扱う場合、Claude、Kiro IDE、Codex、Kiro CLI の承認チェックポイントには、実際の人間のプロンプトが必要になりました(自律的な Construction を除く)。Kiro CLI と Kiro IDE では、ゲートが開いていて人間が操作していない間、ツール呼び出しもブロックされます。人間の操作なしで approve や answer を実行する CI は、台帳に HUMAN_TURN が一度記録された後は拒否されます(空の台帳ではフェイルオープンです)。回避用の `AIDLC
- `/claims/7/basis_i18n/en`: add
  - new: "Follows from the stated motivation (a fabricated approval in an un-ended turn) and the new gate rule. The pre-deployment checkpoint is an illustration and is not stated by the source."
- `/claims/7/basis_i18n/ja`: add
  - new: "述べられている動機(終了していないターンでの偽造された承認)と、新しいゲートのルールから導かれる。デプロイ前チェックポイントは例示であり、ソースには書かれていない。"
- `/claims/8/text/ja`: change
  - old: "手順 1: ハーネスを使うプロジェクトでは、新しいフックを取り込むため dist/<harness>/ のシェルをプロジェクトに再コピーする。"
  - new: "手順 1: ハーネスを使うプロジェクトでは、新しいフックを取り込むため dist/<harness>/ のハーネスファイル一式をプロジェクトに再コピーする。"
- `/review_status`: change
  - old: "APPROVED"
  - new: "REVIEW_REQUIRED"
- `/source_metadata/analysis/quick_summary/0/text/en`: change
  - old: "approve and answer are refused unless a HUMAN_TURN was recorded since the last gate resolution (non-zero exit, state untouched)."
  - new: "approve and answer are refused unless a person's turn (a HUMAN_TURN entry in the audit ledger) was recorded since the last gate resolution (non-zero exit, state untouched). Autonomous Construction and an empty ledger are exempt, so the check does not apply there."
- `/source_metadata/analysis/quick_summary/0/text/ja`: change
  - old: "直近のゲート解決以降に HUMAN_TURN が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。"
  - new: "直近のゲート解決以降に、人間の操作(監査台帳の HUMAN_TURN)が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。自律的な Construction と空の台帳は対象外であり、その場合はこの確認が働かない。"
- `/source_metadata/analysis/quick_summary/1/action_needed`: change
  - old: "NONE"
  - new: "RECOMMENDED"
- `/source_metadata/analysis/quick_summary/2/text/ja`: change
  - old: "更新時は dist/<harness>/ のシェルを再コピーする。通常の対話利用では追加の操作は不要である。"
  - new: "更新時は dist/<harness>/ のハーネスファイル一式を再コピーする。通常の対話利用では追加の操作は不要である。"
- `/source_metadata/analysis/quick_summary/3/text/en`: change
  - old: "Synthetic CI with no human turn needs AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1, which disables the gate and the Kiro preToolUse blocking together. It is documented only for runs against bare fixtures."
  - new: "Only synthetic CI against bare fixtures (minimal test data) should set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1, which turns off the approval gate. It also disables the Kiro preToolUse blocking, and the CHANGELOG documents it only for such runs, so do not set it where a person should approve."
- `/source_metadata/analysis/quick_summary/3/text/ja`: change
  - old: "人間の操作がない模擬 CI(テスト用の CI)では AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 が必要で、これはゲートと Kiro の preToolUse によるブロックの両方を無効にする。"
  - new: "最小限のテスト用データ(fixture)に対する模擬 CI(テスト用の CI)だけが AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 を設定すべきで、これは承認ゲートを無効にする。Kiro の preToolUse によるブロックも同時に無効にし、CHANGELOG はそのような実行向けとしてだけ記載しているので、人間が承認すべき環境では設定しない。"
- `/source_metadata/analysis/quick_summary/4/text/en`: change
  - old: "Autonomous Construction is exempt, and an empty ledger fails open, so existing flows are unaffected until a HUMAN_TURN is recorded."
  - new: "Autonomous Construction is exempt, so unattended runs do not deadlock. An empty ledger fails open (the check does not run and lets the action through), so existing flows are unaffected until a HUMAN_TURN is recorded."
- `/source_metadata/analysis/quick_summary/4/text/ja`: change
  - old: "自律的な Construction は対象外で、空の台帳ではフェイルオープンになるため、HUMAN_TURN が記録されるまで既存のフローは影響を受けない。"
  - new: "自律的な Construction は対象外で、無人実行がデッドロックしないようになっている。空の台帳ではフェイルオープン(確認が働かず、止めずに通す動作)になるため、HUMAN_TURN が記録されるまで既存のフローは影響を受けない。"
- `/source_metadata/phase1_1_revision/base_record_review_digest`: add
  - new: "fc1eab7a7fe073043bce0ba6bb6f9635e29b16bba6d370bb0ec6f279e6e89cb6"
- `/source_metadata/phase1_1_revision/feat004_fixes/0`: add
  - new: "F4 JA-074"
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
  - new: "EN O-M5"
- ... 19 more in diff.json
