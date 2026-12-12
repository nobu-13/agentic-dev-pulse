"""Phase 1.1 independent review round 6: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py to round5.py. Each entry is a literal replacement of a sentence the round 6 reviewers flagged. The replacement restates claims of the
same record or the CHANGELOG sentence the record already cites. Machine drafted, NOT human verified. A reader must approve. Finding ids start with "R6 " so the
manifest can tell the rounds apart. Round 1 code merges these lists (see the end of round1.py).
"""
import re

_EN, _JA, _PAR = "R6 EN ", "R6 JA ", "R6 PAR "

# (update id, old, new, finding). Applied in this order to every displayed string of the record, after the round 1 to 5 fixes.
TEXT_FIXES_R6 = [
    # EN 6 / PAR: "Three changes break scripts" must list the three that the CHANGELOG names (--reapprove retired, composed plan writes no scope file, install.ps1 under UAC)
    ("aidlc-release-v2.11.0",
     "Three changes break scripts. At a terminal, `aidlc uninstall` and `aidlc system versions prune` no longer ask `[y/N]` before they remove anything, and on Windows `install.ps1` in a \"Run as administrator\" window under UAC now warns and asks instead of refusing. Outside `enterprise`,",
     "Three changes break scripts: `--reapprove` is retired, a composed plan writes no scope file, and on Windows `install.ps1` in a \"Run as administrator\" window under UAC now warns and asks instead of refusing. Separately, at a terminal, `aidlc uninstall` and `aidlc system versions prune` no longer ask `[y/N]` before they remove anything. Outside `enterprise`,", _EN + "6"),
    ("aidlc-release-v2.11.0",
     "スクリプトを壊す変更が3つある。端末では、`aidlc uninstall` と `aidlc system versions prune` は削除の前に `[y/N]` の確認をしなくなり、Windows の `install.ps1` は UAC 下の「管理者として実行」ウィンドウで、拒否する代わりに警告して確認するようになった。`enterprise` 以外では、",
     "スクリプトを壊す変更が3つある。`--reapprove` の廃止、構成プランがスコープファイルを書き出さなくなったこと、Windows の `install.ps1` が UAC 下の「管理者として実行」ウィンドウで、拒否する代わりに警告して確認するようになったことである。これとは別に、端末では `aidlc uninstall` と `aidlc system versions prune` は削除の前に `[y/N]` の確認をしなくなった。`enterprise` 以外では、", _EN + "6"),
    # PAR O-4: Japanese dropped the `--channel` limit of the plain update rule
    ("aidlc-release-v2.11.0", "オプションなしの `aidlc update` は、実行中のものより古い", "`--channel` なしの `aidlc update` は、実行中のものより古い", _PAR + "O-4"),
    ("aidlc-release-v2.11.0", "オプションなしの `aidlc update` が古いリリースを", "`--channel` なしの `aidlc update` が古いリリースを", _PAR + "O-4"),
    # JA X-9: the page names its sections by their labels, not by field names
    ("aidlc-release-v2.11.0", "(条件は適用条件の項目を参照)", "(条件は「対象となる人」の項にある。strict ロック下では、未完了のレビューを承認できない)", _JA + "X-9"),
    ("aidlc-release-v2.11.1", "その意味は unknowns に記す。", "その意味は「不明な点」の項に記す。", _JA + "X-9"),
    ("aidlc-release-v2.11.2", "（条件は applicability 参照）", "（条件は「対象となる人」の項を参照）", _JA + "X-9"),
    ("aidlc-release-v2.11.3", "applicability と compatibility に記載します", "「対象となる人」と「互換性」の項に記載します", _JA + "X-9"),
    ("aidlc-release-v2.11.3", "constraints に記載します", "「制約」の項に記載します", _JA + "X-9"),
    ("aidlc-release-v2.12.0", "compatibility の項目に示した", "「互換性」の項に示した", _JA + "X-9"),
    ("aidlc-release-v2.12.0", "compatibility の項目に照らして", "「互換性」の項に照らして", _JA + "X-9"),
    ("aidlc-release-v2.9.0", "(未確定事項を参照)", "(「不明な点」の項を参照)", _JA + "X-9"),
    # EN 11: what Guard Policy `off` skips. The glossary on this site defines the setting; the CHANGELOG does not list the behaviors.
    ("aidlc-release-v2.11.0", "The CHANGELOG does not say what Guard Policy off skips in practice.",
     "The CHANGELOG does not list what Guard Policy off skips. The Guard Policy entry of the official glossary (quoted on this site's package page) says the setting decides how far the guards stand aside: whether a changed input reopens its approval, and which fences hold.", _EN + "11"),
    ("aidlc-release-v2.11.0", "Guard Policy off が実際に何を省略するかは CHANGELOG に書かれていない。",
     "Guard Policy off が何を省略するかは CHANGELOG に列挙されていない。公式用語集の Guard Policy の項(このサイトのパッケージページに引用)は、この設定が、ガードをどこまで効かせないでおくか(入力が変わったときに承認をやり直すか、どのフェンスが有効なままか)を決めるとしている。", _EN + "11"),
    ("aidlc-release-v2.11.0", "It states only the change of default values.",
     "It states only the change of default values. The Guard Policy entry of the official glossary (quoted on this site's package page) says the setting decides whether a changed input reopens its approval and which fences hold.", _EN + "11"),
    ("aidlc-release-v2.11.0", "述べているのは既定値の変更だけである。",
     "述べているのは既定値の変更だけである。公式用語集の Guard Policy の項(このサイトのパッケージページに引用)は、この設定が、入力が変わったときに承認をやり直すか、どのフェンスが有効なままかを決めるとしている。", _EN + "11"),
    # PAR: the Japanese key point is one sentence, like the English one, so the first sentence (the key point) carries the content and not only a heading
    ("aidlc-release-v2.11.0", "変更が3つある。`--reapprove` の廃止", "変更が3つある：`--reapprove` の廃止", _PAR + "O-3"),
    ("aidlc-release-v2.11.2", "スクリプトにとって破壊的です。`--from` なしのコピー済みプロジェクトの `config` は 2.11.1 では終了コード 0 でしたが、終了コード 4 になることがあります。`AIDLC_UNATTENDED=1` のない実行は、",
     "スクリプトにとって破壊的です：`--from` なしのコピー済みプロジェクトの `config` は 2.11.1 では終了コード 0 でしたが、終了コード 4 になることがあり、また `AIDLC_UNATTENDED=1` のない実行は、", _PAR + "O-3"),
    ("aidlc-release-v2.9.0", "スクリプトにとって破壊的変更です。`change-control` ルートは", "スクリプトにとって破壊的変更です：`change-control` ルートは", _PAR + "O-3"),
    ("aidlc-release-v2.11.4", "Kiro は 1 つのハーネスになった。`--harness kiro` は", "Kiro は 1 つのハーネスになり、`--harness kiro` は", _PAR + "O-3"),
    # PAR O-9 / C-7: Japanese wording that was stronger or weaker than the English, and a code span that only the English had
    ("aidlc-release-v2.11.1", "スクリプトに限られる(個別の", "スクリプトである(個別の", _PAR + "O-9"),
    ("aidlc-release-v2.7.0", "`allowManagedHooksOnly` は管理者のポリシー変更でしか解決できない。", "`allowManagedHooksOnly` の解決には管理者のポリシー変更が必要である。", _PAR + "O-9"),
    ("aidlc-release-v2.8.1", "ここに書いた動作は、CHANGELOGの記述に基づくものです。", "ここに書いた動作は、CHANGELOGの記述だけに基づくものです。", _PAR + "O-9"),
    ("aidlc-tag-v2.1.6", "渡された --user-input をそのまま", "渡された `--user-input` をそのまま", _PAR + "C-7"),
    ("aidlc-tag-v2.1.6", "が渡す --user-input だけ", "が渡す `--user-input` だけ", _PAR + "C-7"),
    # EN 3: dropped possessive apostrophes in v2.11.5
    ("aidlc-release-v2.11.5", "before, the plan own defaults applied", "before, the plan's own defaults applied", _EN + "3"),
    ("aidlc-release-v2.11.5", "the dropped request plan question is not handed", "the dropped request's plan question is not handed", _EN + "3"),
    ("aidlc-release-v2.11.5", "not from the agent retyping of it", "not from the agent's retyping of it", _EN + "3"),
    ("aidlc-release-v2.11.5", "now shows every listed stage open findings before you answer", "now shows every listed stage's open findings before you answer", _EN + "3"),
    ("aidlc-release-v2.11.5", "lists the open findings of the Unit earlier stages", "lists the open findings of the Unit's earlier stages", _EN + "3"),
    ("aidlc-release-v2.11.5", "keeps every landed Unit work", "keeps every landed Unit's work", _EN + "3"),
    ("aidlc-release-v2.11.5", "has the team and the project own rules", "has the team's and the project's own rules", _EN + "3"),
    ("aidlc-release-v2.11.5", "in a teammate clone", "in a teammate's clone", _EN + "3"),
    ("aidlc-release-v2.11.5", "in each other diffs", "in each other's diffs", _EN + "3"),
    ("aidlc-release-v2.11.5", "with the files and the owner next step", "with the files and the owner's next step", _EN + "3"),
    # JA X-3 / EN: advice of the analysis is an INFERENCE, not a FACT. The summary says so; the key point states the CHANGELOG fact; a separate INFERENCE key point carries the advice.
    ("aidlc-release-v2.11.5",
     "If `aidlc engine worktree purge` rejects a call, do not drop the extra word to make it run. Pass the value with the flag name that the error message lists, because before 2.11.5 a purge without its filter deleted every parked attempt for that slug.",
     "Before 2.11.5 a `purge` without its filter deleted every parked attempt for that slug, so this analysis advises, as an inference (see How to use), that a rejected `aidlc engine worktree purge` call be fixed by passing the value with the flag name that the error message lists, not by dropping the extra word.", _JA + "X-3"),
    ("aidlc-release-v2.11.5",
     "`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通してはいけません。エラーメッセージが示すフラグ名を付けて値を渡してください。2.11.5 より前は、絞り込みのない purge が、その slug の保存された試行を全て削除していたためです。",
     "2.11.5 より前は、絞り込みのない `purge` が、その slug の保存された試行を全て削除していました。そのためこの分析は、拒否された `aidlc engine worktree purge` の呼び出しは、余分な語を削除して通すのではなく、エラーメッセージが示すフラグ名を付けて値を渡して直すよう勧めています(これは推論です。「使い方」を参照)。", _JA + "X-3"),
    ("aidlc-release-v2.11.5",
     " If `aidlc engine worktree purge` rejects a call, do not drop the extra word to make it run. Pass the value with the flag name that the error message lists. Before 2.11.5, a purge without its filter deleted every parked attempt for that slug.",
     " Before 2.11.5, a `purge` without its filter deleted every parked attempt for that slug.", _JA + "X-3"),
    ("aidlc-release-v2.11.5",
     "`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通さないでください。エラーメッセージが示すフラグ名を付けて値を渡してください。2.11.5 より前は、絞り込みのない purge が、その slug の保存された試行を全て削除していました。",
     "2.11.5 より前は、絞り込みのない `purge` が、その slug の保存された試行を全て削除していました。", _JA + "X-3"),
    # JA X-4: the Copilot key point names its condition
    ("aidlc-release-v2.11.4", "a `copilot -p` job needs `--allow-tool`, and a deny on",
     "a `copilot -p` job that allows only `shell(bun)` or `shell(aidlc)` needs `--allow-tool='shell(.aidlc/bin/aidlc-engine)'`, and a deny on", _JA + "X-4"),
    ("aidlc-release-v2.11.4", "`copilot -p` ジョブには `--allow-tool` が必要で、",
     "`shell(bun)` または `shell(aidlc)` だけを許可する `copilot -p` ジョブには `--allow-tool='shell(.aidlc/bin/aidlc-engine)'` が必要で、", _JA + "X-4"),
    # EN 13: "affected scripts and PCs listed in the analysis" points at nothing named on the page
    ("aidlc-release-v2.11.4", "Action is required for the affected scripts and PCs listed in the analysis.",
     "Scripts and machines that match the conditions in the \"Who this applies to\" section need action.", _EN + "13"),
    ("aidlc-release-v2.11.4", "影響を受けるスクリプトと PC には、この分析が挙げる対応が必要である。",
     "「対象となる人」の項の条件に当てはまるスクリプトとコンピューターには、対応が必要である。", _EN + "13"),
    # EN 12 / PAR O-6: the v2.1.6 bypass is not a requirement. The key point names the limit in its own first sentence, in both languages.
    ("aidlc-tag-v2.1.6",
     "Synthetic CI with no human turn needs AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1, which disables the gate and the Kiro preToolUse blocking together. It is documented only for runs against bare fixtures.",
     "Only synthetic CI against bare fixtures should set AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1, which turns off the approval gate. It also disables the Kiro preToolUse blocking, and the CHANGELOG documents it only for such runs, so do not set it where a person should approve.", _PAR + "O-6"),
    ("aidlc-tag-v2.1.6",
     "人間の操作がない模擬 CI(テスト用の CI)では AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 が必要で、これはゲートと Kiro の preToolUse によるブロックの両方を無効にする。",
     "最小限のテスト用データ(fixture)に対する模擬 CI(テスト用の CI)だけが AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1 を設定すべきで、これは承認ゲートを無効にする。Kiro の preToolUse によるブロックも同時に無効にし、CHANGELOG はそのような実行向けとしてだけ記載しているので、人間が承認すべき環境では設定しない。", _PAR + "O-6"),
    # PAR C-5: glosses that only the Japanese text had are now in the English text too (same places)
    ("aidlc-tag-v2.1.6", "An empty ledger fails open, so", "An empty ledger fails open (the check does not run and lets the action through), so", _PAR + "C-5"),
    ("aidlc-tag-v2.1.6", "recorded as a HUMAN_TURN event in the audit ledger.", "recorded as a HUMAN_TURN event in the audit ledger (the record of audit events).", _PAR + "C-5"),
    ("aidlc-tag-v2.1.6", "synthetic CI runs that drive transitions against bare fixtures with no human turn.", "synthetic CI runs (CI runs that exist only for testing) that drive transitions against bare fixtures with no human turn.", _PAR + "C-5"),
    ("aidlc-tag-v2.1.6", "only for synthetic CI that drives approve/answer against bare fixtures", "only for synthetic CI (CI that exists only for testing) that drives approve/answer against bare fixtures", _PAR + "C-5"),
    ("aidlc-tag-v2.1.4", "bare fixtures", "bare fixtures (minimal test data)", _PAR + "C-5"),
    ("aidlc-tag-v2.1.4", "bare fixtures (minimal test data) (it skips the artifact guard", "bare fixtures (minimal test data; it skips the artifact guard", _PAR + "C-5"),
    ("aidlc-tag-v2.1.6", "bare fixtures", "bare fixtures (minimal test data)", _PAR + "C-5"),
    # EN 13: terms of the CHANGELOG that the page used without saying that the CHANGELOG does not define them
    ("aidlc-release-v1.0.0", "the Units Planning ghost stage", "the Units Planning ghost stage (the CHANGELOG does not define the term)", _EN + "13"),
    ("aidlc-release-v1.0.0", "Units Planning の「ゴーストステージ」", "Units Planning の「ゴーストステージ」(CHANGELOG はこの語を定義していない)", _EN + "13"),
    ("aidlc-release-v2.9.0", "an 18-stage v1 flow that ends at Build and Test.", "an 18-stage flow that the CHANGELOG calls the v1 flow and that ends at Build and Test (the list of the 18 stages is not in the analyzed section).", _EN + "13"),
    ("aidlc-release-v2.9.0", "Build and Test までの 18 ステージの v1 フローを使います。", "Build and Test までの 18 ステージの、CHANGELOG が v1 フローと呼ぶ流れを使います(18 ステージの一覧は分析した節にはありません)。", _EN + "13"),
    # JA X-11: the v0.1.8 summary says whose CI it is
    ("aidlc-release-v0.1.8", "The CodeBuild action was updated and a trigger was added, and forks skip CodeBuild.",
     "The CodeBuild action was updated and a trigger was added, and forks skip CodeBuild. These are changes to the upstream repository's own workflows, and the CHANGELOG does not say they affect a user's environment.", _JA + "X-11"),
    ("aidlc-release-v0.1.8", "CodeBuild のアクションが更新されてトリガーが追加され、フォークでは CodeBuild がスキップされます。",
     "CodeBuild のアクションが更新されてトリガーが追加され、フォークでは CodeBuild がスキップされます。これらは上流リポジトリ自身のワークフローの変更で、利用者の環境に影響するとは CHANGELOG に書かれていません。", _JA + "X-11"),
    # JA X-8: quoted screen messages get a plain-language reading
    ("aidlc-release-v2.11.5", "「Copy the file, delete the original, give the copy the original's name, then re-run.」",
     "「Copy the file, delete the original, give the copy the original's name, then re-run.」(元のファイルをコピーし、元のファイルを削除し、コピーに元の名前を付けてから、再実行する、という意味)", _JA + "X-8"),
    ("aidlc-release-v2.11.2", "`refreshing .claude needs the <version> release files` を出して",
     "`refreshing .claude needs the <version> release files`(.claude の更新には <version> のリリースファイルが必要、という意味)を出して", _JA + "X-8"),
]

# (regex, replacement, finding). Applied to every displayed string of every record.
REGEX_FIXES_R6 = [
    # "According to the CHANGELOG, claude Code: ..." and "gitHub Copilot": the prefix lower-cased the first letter of a product name
    (re.compile(r"(According to the CHANGELOG, )claude Code"), r"\1Claude Code", _EN + "casing"),
    (re.compile(r"(According to the CHANGELOG, )gitHub Copilot"), r"\1GitHub Copilot", _EN + "casing"),
]

ACTION_FIXES_R6 = []

# (update id, claim id, {field: new value}, finding). Advice drawn by the analysis is an INFERENCE with a basis, not a FACT.
_ADV = _JA + "X-3"
CLAIM_EDITS_R6 = [
    ("aidlc-release-v2.11.5", "how-to-use-4", {
        "kind": "INFERENCE",
        "basis": "The CHANGELOG says `aidlc unit pin` is refused with the conflicting files and the owner's next step, and \"push main first\" when main holds a landing that is not pushed yet. The order merge main, resolve the files, publish again, pin again is this analysis's reading, not a quoted instruction.",
        "basis_i18n": {"en": "The CHANGELOG says `aidlc unit pin` is refused with the conflicting files and the owner's next step, and \"push main first\" when main holds a landing that is not pushed yet. The order merge main, resolve the files, publish again, pin again is this analysis's reading, not a quoted instruction.",
                       "ja": "CHANGELOG は、`aidlc unit pin` が衝突するファイルと所有者の次の手順付きで拒否されること、main に未 push の着地がある場合は「push main first」と案内されることを述べている。main をマージし、ファイルを解決し、再度公開してから pin し直す、という順序は、この分析の読み取りであり、引用した指示ではない。"},
    }, _ADV),
    ("aidlc-release-v2.11.5", "how-to-use-5", {
        "kind": "INFERENCE",
        "basis": "The CHANGELOG says a flag or word that `aidlc system workspace-sync` does not accept is rejected by name, and that such calls used to start a real sync. That a script which must change nothing should stop making the call is this analysis's advice, not a CHANGELOG statement.",
        "basis_i18n": {"en": "The CHANGELOG says a flag or word that `aidlc system workspace-sync` does not accept is rejected by name, and that such calls used to start a real sync. That a script which must change nothing should stop making the call is this analysis's advice, not a CHANGELOG statement.",
                       "ja": "CHANGELOG は、`aidlc system workspace-sync` が受け付けないフラグや語は名指しで拒否されること、以前はそのような呼び出しが実際の同期を始めていたことを述べている。何も変更したくないスクリプトは呼び出し自体をやめるべきだ、というのはこの分析の助言であり、CHANGELOG の記述ではない。"},
    }, _ADV),
    ("aidlc-release-v2.11.5", "how-to-use-6", {
        "kind": "INFERENCE",
        "basis": "The CHANGELOG says `aidlc engine worktree purge`, `restore`, `list` and `info` now refuse a word they do not read, and that a purge used to delete every parked attempt for that slug. The advice not to drop the word to make a call pass, and to check the call before running it, is this analysis's reading, not a CHANGELOG instruction.",
        "basis_i18n": {"en": "The CHANGELOG says `aidlc engine worktree purge`, `restore`, `list` and `info` now refuse a word they do not read, and that a purge used to delete every parked attempt for that slug. The advice not to drop the word to make a call pass, and to check the call before running it, is this analysis's reading, not a CHANGELOG instruction.",
                       "ja": "CHANGELOG は、`aidlc engine worktree purge`、`restore`、`list`、`info` が解釈できない語を拒否するようになったこと、以前は purge がその slug の保存された試行を全て削除していたことを述べている。語を削除して呼び出しを通さないこと、実行前に呼び出しを確認することという助言は、この分析の読み取りであり、CHANGELOG の指示ではない。"},
    }, _ADV),
]

# (update id, claim, finding). None in round 6.
ADD_CLAIMS_R6 = []

# (update id, Quick Summary item, finding). Appended after the existing items.
ADD_QS_R6 = [
    ("aidlc-release-v2.11.5", {
        "action_needed": "REQUIRED", "kind": "INFERENCE", "claim_ids": ["how-to-use-4", "how-to-use-5", "how-to-use-6"],
        "text": {"en": "This analysis advises three things, as inferences from the CHANGELOG (see the basis in How to use): pass the value of a rejected `aidlc engine worktree` call with the flag name that the error message lists instead of dropping the word, stop a `workspace-sync` call that must change nothing, and after a `unit pin` conflict merge main, publish again and pin again.",
                 "ja": "この分析は、CHANGELOG からの推論として次の 3 点を勧める(根拠は「使い方」を参照)。拒否された `aidlc engine worktree` の呼び出しは、語を削除せず、エラーメッセージが示すフラグ名を付けて値を渡すこと。何も変更したくない `workspace-sync` の呼び出しはやめること。`unit pin` が衝突したら、main をマージし、再度公開してから pin し直すこと。"},
    }, _ADV),
    ("aidlc-release-v2.11.3", {
        "action_needed": "NONE", "kind": "FACT", "claim_ids": ["specific-changes-4", "security-considerations-3"],
        "text": {"en": "On Claude Code in the Claude desktop app, a message that another Claude session sends into your chat no longer counts as your reply, so its \"Approve\" or \"Request Changes\" cannot answer your gate.",
                 "ja": "Claude desktop アプリ上の Claude Code では、別の Claude セッションが利用者のチャットへ送ったメッセージは利用者の返信として扱われなくなり、その「Approve」や「Request Changes」で利用者のゲートに答えることはできない。"},
    }, _JA + "X-10"),
]

# (update id, English prefix of the Quick Summary item, new claim_ids, finding). A FACT key point must not cite a claim that is now an INFERENCE.
QS_IDS_R6 = [
    ("aidlc-release-v2.11.5", "This release is breaking for scripts:",
     ["applicability-1", "compatibility-1", "compatibility-2", "compatibility-3", "compatibility-4", "compatibility-5", "compatibility-6", "specific-changes-25"], _JA + "X-3"),
]
