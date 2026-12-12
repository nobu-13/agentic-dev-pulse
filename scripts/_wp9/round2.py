"""Phase 1.1 independent review round 2: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py. Each entry is a literal replacement of a sentence the round 2 reviewers flagged. The replacement restates claims of the
same record (and, where it explains a term, the CHANGELOG sentence the record already cites). Machine drafted, NOT human verified. A reader must approve.
Finding ids start with "R2 " so the manifest can tell the rounds apart. Round 1 code merges these lists (see the end of round1.py).
"""

# (update id, old, new, finding). Applied to every displayed string of the record. Each `old` must occur (a stale fix stops the build).
TEXT_FIXES_R2 = [
    # v2.1.1: compile and stage-graph.json (JA M-F5, EN 15 jargon)
    ("aidlc-tag-v2.1.1", "Compile now auto-seeds a stage that has no stage-graph.json row.",
     "The compile step now adds a stage automatically when its file has no row in stage-graph.json (the list of stages the runtime runs).", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.1", "compile は stage-graph.json に行のないステージを自動採番するようになった。",
     "compile(ステージ一覧を作り直す手順)は、stage-graph.json(実行時が参照するステージの一覧)に行のないステージを、自動で追加するようになった。", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.1", "compile now auto-seeds a new stage, and", "the compile step (which rebuilds the stage list) now adds a new stage automatically, and", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.1", "compile が新規ステージを自動採番し、", "compile(ステージ一覧を作り直す手順)が新規ステージを自動で追加し、", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.1", "Doctor and session start now warn about uncompiled stage files.",
     "Doctor and session start now warn about stage files that are missing from the compiled stage list.", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.1", "doctor とセッション開始が未コンパイルのステージファイルを警告するようになった。",
     "doctor とセッション開始が、コンパイル済みのステージ一覧にないステージファイルを警告するようになった。", "R2 JA F-M5"),
    # v2.1.3: Stop hook exception and cap (JA F-M5)
    ("aidlc-tag-v2.1.3", "and a Stop hook carve-out and lower cap for chatting humans.",
     "and a change to the Stop hook (the hook that nudges the agent to keep working) so that a person who is only chatting is not nudged: it has an exception for chat turns and a lower limit on repeated nudges.", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.3", "会話中の人間向けの Stop フックの例外と低い上限が加わる。",
     "会話しているだけの人を促し続けないよう、Stop フック(エージェントに作業の継続を促すフック)に会話用の例外と、促す回数の上限の引き下げが加わる。", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.3", "In interactive runs the Stop hook cap drops from 8 to 2, and with a transcript a chat turn ends with zero nudges.",
     "In interactive runs the Stop hook (which nudges the agent to keep working) now allows at most 2 nudges when no progress is made, down from 8, and when the harness delivers a transcript a chat turn ends with no nudge.", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.3", "対話実行では Stop フックの上限が 8 から 2 に下がり、トランスクリプトがある場合は会話ターンが促しゼロで終わる。",
     "対話実行では、Stop フック(エージェントに作業の継続を促すフック)が進捗のないときに促せる回数の上限が 8 から 2 に下がり、トランスクリプトがある場合は会話のターンが一度も促されずに終わる。", "R2 JA F-M5"),
    # v2.1.7: dangling consume, consumes, consumes_absent, (if exists) (JA F-M5)
    ("aidlc-tag-v2.1.7", "closes dangling-consume gaps for lean (incremental) scopes that skip upstream producer stages.",
     "fixes a gap in lean (incremental) scopes that skip an earlier stage: later stages still expected the skipped stage's output as an input (the CHANGELOG calls this a dangling consume).", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "上流の生成ステージを省略する軽量(増分)スコープで起きていた「宙に浮く consume」を解消する。",
     "上流の生成ステージを省略する軽量(増分)スコープで、後のステージが、省略されたステージの出力を入力として求め続けていた問題(CHANGELOG は dangling consume と呼ぶ)を解消する。", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "stage bodies read inputs `(if exists)` with fallbacks",
     "stage instructions read each input only if it exists (marked `(if exists)`) and name a fallback", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "ステージ本文は入力を `(if exists)` とフォールバック付きで読む",
     "ステージ本文は各入力を、存在する場合にだけ(`(if exists)` と表記)読み、フォールバックを定める", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "The run-stage directive separates existing inputs from missing required ones.",
     "The run-stage directive now lists the inputs that exist under `consumes` and the missing required ones under a new field, `consumes_absent`.", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "run-stage ディレクティブは存在する入力と欠落した必須入力を分ける。",
     "run-stage ディレクティブは、存在する入力を `consumes` に、欠落した必須入力を新しい `consumes_absent` フィールドに分けて並べる。", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "9 stage bodies now read inputs `(if exists)` with a named fallback,",
     "9 stage instructions now read each input only if it exists (marked `(if exists)`) and name a fallback,", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "9 つのステージ本文が入力を `(if exists)` と明示的なフォールバックで読み、",
     "9 つのステージ本文が、各入力を存在する場合にだけ(`(if exists)` と表記)読み、明示的なフォールバックを定め、", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "A new dangling required consume", "A new required consume with no producer (a dangling consume)", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "a new dangling required consume", "a new required consume with no producer (a dangling consume)", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "新たに必須の consume が宙に浮くと、", "新たに必須の consume が生成元のないまま残ると、", "R2 JA F-M5"),
    ("aidlc-tag-v2.1.7", "新たに必須の consume を宙に浮かせると", "新たに必須の consume を生成元のないまま残すと", "R2 JA F-M5"),
    # v2.1.6: empty ledger wording (EN 22), floor jargon (JA O-L3)
    ("aidlc-tag-v2.1.6", "Enforced only once a HUMAN_TURN has been recorded; it fails open while the ledger is empty.",
     "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open).", "R2 EN 22"),
    ("aidlc-tag-v2.1.6", "The gate is enforced only once a HUMAN_TURN has been recorded. While the ledger is empty it fails open, so existing flows are unaffected until then.",
     "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused (the check fails open), so existing flows are unaffected until then.", "R2 EN 22"),
    ("aidlc-tag-v2.1.6", "HUMAN_TURN が一度記録された後のみ強制され、台帳が空の間はフェイルオープンである。",
     "最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン)。", "R2 EN 22"),
    ("aidlc-tag-v2.1.6", "ゲートは HUMAN_TURN が一度記録された後にのみ強制される。台帳が空の間はフェイルオープンになるため、",
     "この確認は、最初の HUMAN_TURN が記録された後にだけ適用される。台帳が空の間は何も拒否されない(フェイルオープン)ため、", "R2 EN 22"),
    ("aidlc-tag-v2.1.6", "the Kiro preToolUse floors", "the Kiro preToolUse enforcement", "R2 JA O-L3"),
    ("aidlc-tag-v2.1.6", "the preToolUse floor", "the preToolUse enforcement", "R2 JA O-L3"),
    ("aidlc-tag-v2.1.6", "による強制(enforcement floor)", "による強制", "R2 JA O-L3"),
    # v2.8.1: Copilot and Cursor are different failures (EN 19), residual "dead" (EN 32)
    ("aidlc-release-v2.8.1",
     "In 2.8.0 on Copilot and Cursor none of the hooks worked, so the guard hook may not have performed the checks you expected. It is worth reviewing the control state for the period in which you ran 2.8.0.",
     "In 2.8.0 on Copilot, the hooks failed on every event, so the guard hook may not have performed the checks you expected. On Cursor, the `failClosed` `preToolUse` hook returned no output and so blocked every tool call, which is a different failure: tool calls were stopped rather than let through unchecked. It is worth reviewing the control state for the period in which you ran 2.8.0.",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1",
     "2.8.0 のCopilotとCursorではフックが全て動かなかったため、guardフックが期待した確認を行っていなかった可能性があります。",
     "2.8.0 のCopilotでは、フックが全イベントで失敗していたため、guardフックが期待した確認を行っていなかった可能性があります。Cursorでは、`failClosed` な `preToolUse` フックが何も出力せず、全ツール呼び出しをブロックしていました。これはCopilotとは別の不具合で、ツール呼び出しは確認なしに通ったのではなく、止められていました。",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1",
     "If you used native GitHub Copilot or Cursor hooks on 2.8.0, the guard hook may not have run; consider reviewing the control state for that period.",
     "If you used native GitHub Copilot hooks on 2.8.0, the guard hook may not have run, so consider reviewing the control state for that period. On Cursor the failure was different: the `failClosed` hook blocked every tool call.",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1",
     "2.8.0 のネイティブ版で GitHub Copilot または Cursor のフックを使っていた場合、guard フックが動いていなかった可能性があるため、その期間の統制状況の確認を検討してください。",
     "2.8.0 のネイティブ版で GitHub Copilot のフックを使っていた場合、guard フックが動いていなかった可能性があるため、その期間の統制状況の確認を検討してください。Cursor では不具合の内容が異なり、`failClosed` フックが全ツール呼び出しをブロックしていました。",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1",
     "It does not say what happened to individual tool calls, so what was or was not checked in that period is an inference.",
     "For Cursor it says the failClosed hook blocked every tool call. For Copilot it does not say what happened to individual tool calls, so what was or was not checked in that period is an inference.",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1",
     "個々のツール呼び出しがどうなったかは書かれていないため、その期間に何が確認され何が確認されなかったかは推論である。",
     "Cursor については failClosed フックが全ツール呼び出しをブロックしたと書かれている。Copilot については個々のツール呼び出しがどうなったかは書かれていないため、その期間に何が確認され何が確認されなかったかは推論である。",
     "R2 EN 19"),
    ("aidlc-release-v2.8.1", "and the dead GitHub Copilot and Cursor hooks", "and the GitHub Copilot and Cursor hooks that did not work", "R2 EN 32"),
    ("aidlc-release-v2.8.1", "hooks were dead in 2.8.0 and now run", "hooks did not work in 2.8.0 and now run", "R2 EN 32"),
    ("aidlc-release-v2.8.1", "says every native Copilot and Cursor hook was dead and lists guard", "says no native Copilot or Cursor hook worked and lists guard", "R2 EN 32"),
    # v2.9.0: wrong antecedent and fragment (EN 25)
    ("aidlc-release-v2.9.0", "On those 2 harnesses no provider answer is asked", "On Kiro CLI and Kiro IDE no provider answer is asked", "R2 EN 25"),
    ("aidlc-release-v2.9.0", "Other harnesses choose Amazon Bedrock or `unchanged`.",
     "On the other harnesses you choose Amazon Bedrock or `unchanged` (keep the current provider).", "R2 EN 25"),
    ("aidlc-release-v2.9.0", "while the other harnesses choose Amazon Bedrock or `unchanged`",
     "while on the other harnesses you choose Amazon Bedrock or `unchanged` (keep the current provider)", "R2 EN 25"),
    # v2.10.0: AIDA is not expanded by the source (EN 23)
    ("aidlc-release-v2.10.0", "extended AIDA review,", "an extended AIDA review (the CHANGELOG does not say what AIDA stands for),", "R2 EN 23"),
    ("aidlc-release-v2.10.0", "AIDA レビューの拡張、", "AIDA レビューの拡張(CHANGELOG は AIDA の正式名を示していない)、", "R2 EN 23"),
    # v2.11.3: collector condition, CISA, copy channel, list grammar (JA F-L7, EN 28, 29)
    ("aidlc-release-v2.11.3", ", and move a plain HTTP metrics collector to HTTPS.",
     ". If your team sends metrics to a plain HTTP collector (`AIDLC_METRICS_ENDPOINT`), move it to HTTPS. By default AI-DLC hands the affected decoder only its own HTTPS release downloads. CISA lists the bug as exploited in the wild. On the copy channel, update your own Bun to 1.4.4 or newer.",
     "R2 JA F-L7"),
    ("aidlc-release-v2.11.3", "で移行し、平文 HTTP のメトリクスコレクターは HTTPS へ移します。",
     "で移行します。チームが平文 HTTP のコレクター(`AIDLC_METRICS_ENDPOINT`)へメトリクスを送っている場合は、HTTPS へ移します。既定では、AI-DLC が影響を受けるデコーダーに渡すのは、HTTPS 経由の自身のリリースダウンロードだけです。CISA はこの不具合が悪用されていると挙げています。コピーチャネルでは、あなた自身の Bun を 1.4.4 以降へ更新します。",
     "R2 JA F-L7"),
    ("aidlc-release-v2.11.3", "; unattended runs whose agent installs system packages; and `aidlc config runtime --check` for opencode",
     "; in unattended runs where the agent installs system packages for itself; and when `aidlc config runtime --check` runs for opencode", "R2 EN 29"),
    ("aidlc-release-v2.11.3", "エージェントが system package をインストールする無人実行。1.18.29 より古い opencode 1 での opencode 用 `aidlc config runtime --check`。",
     "エージェントが system package を自らインストールする無人実行。1.18.29 より古い opencode 1 に対して opencode 用の `aidlc config runtime --check` を実行する場合。", "R2 EN 29"),
    # v2.11.4: the deny remedy belongs in the key point (EN 27)
    ("aidlc-release-v2.11.4", "and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them.",
     "and a deny on `shell(bun)` or `shell(aidlc)` no longer stops them (add `--deny-tool='shell(.aidlc/bin/aidlc-engine)'` to keep them denied).", "R2 EN 27"),
    ("aidlc-release-v2.11.4", "`shell(aidlc)` の deny はもはやそれらを止めない。",
     "`shell(aidlc)` の deny はもはやそれらを止めない(止めるには `--deny-tool='shell(.aidlc/bin/aidlc-engine)'` を追加する)。", "R2 EN 27"),
    # v2.12.0: "damaged" and "broken" are not what the CHANGELOG says (JA O-M4, F-L3); State Version (EN 24)
    ("aidlc-release-v2.12.0", "Damaged or modified release files are put back", "Missing or changed release files are put back", "R2 JA F-L3"),
    ("aidlc-release-v2.12.0", "puts damaged release files back", "puts missing or changed release files back", "R2 JA F-L3"),
    ("aidlc-release-v2.12.0", "壊れた、または変更されたリリースのファイルは、", "欠けている、または変更されたリリースのファイルは、", "R2 JA F-L3"),
    ("aidlc-release-v2.12.0", "command forms and State Version changed.",
     "command forms and State Version (the version number of a piece of work's state record) changed.", "R2 EN 24"),
    ("aidlc-release-v2.12.0", "State Version が変わった。", "State Version(作業の状態記録のバージョン番号)が変わった。", "R2 EN 24"),
]

# Applied to every record: (old, new, finding).
GLOBAL_FIXES_R2 = [
    # The basis says "quoted lines" for a reference that the page shows as a link without a quotation (JA C-L1).
    ("引用された行は", "参照された行は", "R2 JA C-L1"),
]

# (update id, index of the Quick Summary item, new action_needed, finding). The item text starts with the given prefix (a safety check against drift).
ACTION_FIXES_R2 = [
    # `intent delete` loses work git does not hold, so "No action needed" is wrong (JA F-M2).
    ("aidlc-release-v2.12.0", "`/aidlc intent delete <name>`", "RECOMMENDED", "R2 JA F-M2"),
]
