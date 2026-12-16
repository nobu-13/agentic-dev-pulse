"""r7 batch 2: re-examined deferred findings. Each edit cites the finding it answers. New claims carry LINK references whose range hash is computed
from the pinned CHANGELOG (blob sha checked), never copied from an audit quote."""
from edits_lib import Rec


def _rec(recs, uid):
    return recs.setdefault(uid, Rec(uid))


def _next_ref(r):
    n = max(int(e["ref_id"][1:]) for e in r.data["evidence_references"] if e["ref_id"][0] == "r" and e["ref_id"][1:].isdigit())
    return "r%d" % (n + 1)


def _next_claim(r, section_key, prefix):
    n = len(r.analysis["sections"][section_key]) + 1
    while any(c["claim_id"] == "%s-%d" % (prefix, n) for c in r.data["claims"]):
        n += 1
    return "%s-%d" % (prefix, n)


def _fact(r, line_start, line_end, en, ja, section="specific_changes", prefix="specific-changes"):
    ref = _next_ref(r)
    r.link_ref(ref, line_start, line_end)
    cid = _next_claim(r, section, prefix)
    r.add_claim(section, cid, "FACT", "CHANGED_IN_VERSION", [ref], en, ja)
    return cid


def v100b(recs):
    r = _rec(recs, "aidlc-release-v1.0.0")
    # JA-032: duplicate and name-only inferences are removed; use-cases-1 becomes the unknown it really is
    r.remove_claim("applicability-2")
    r.remove_claim("constraints-2")
    r.set_kind("use-cases-1", "UNKNOWN")
    r.set_refs("use-cases-1", [])
    r.set_text("use-cases-1", "en", "The CHANGELOG states no use case for the traceability matrix tool or the Design Reviewer tool, so what they are used for cannot be determined from it.")
    r.set_text("use-cases-1", "ja", "CHANGELOG はトレーサビリティ行列ツールと Design Reviewer ツールの使い道を述べていないため、何に使うものかは CHANGELOG からは判断できません。")


def v2114b(recs):
    r = _rec(recs, "aidlc-release-v2.11.4")
    # EN-219: the L8 reference is listed once (the quote e5 and the link r2 point at the same line)
    r.set_refs("specific-changes-1", ["r31", "e5"])


def v2111(recs):
    r = _rec(recs, "aidlc-release-v2.11.1")
    # JA-193: CHANGELOG L44 had a MINOR disposition but no visible claim; the guide item is in the same register as the rest of the page
    _fact(r, 44, 44, "According to the CHANGELOG, `--help` on an `aidlc engine` subcommand now prints its flags instead of an error.",
          "CHANGELOG によると、`aidlc engine` のサブコマンドに `--help` を付けると、エラーではなく指定できるフラグが表示される。")
    r.set_text("specific-changes-32", "ja", "ガイド: Getting Started はすべての画面を撮影した一回の実行例になり、日常利用、Core Concepts、CLI Commands のページは現在の出力に合わせて更新された。"
               "インストールガイドは以前のバージョンに戻す方法を説明し、インストールページは Bun と Node.js が不要であると記載している。")


def v2113(recs):
    r = _rec(recs, "aidlc-release-v2.11.3")
    # JA-232: the summary names the known defect and asks for a check
    r.qs_set("Team Units now work end to end", action="RECOMMENDED",
             en="Team Units now work end to end with an agent on Claude Code and GitHub Copilot CLI. Known gaps remain open: for example the merge question can say a stage passed review cleanly when you approved it with a finding still open, so look at the open findings before you approve.",
             ja="チーム Unit は Claude Code と GitHub Copilot CLI でエージェントとエンドツーエンドで動作するようになりました。既知の不具合は未解決のままです。たとえばマージ質問が、未解決の指摘を残したまま承認したステージを「レビューをクリーンに通過」と表示することがあるため、承認する前に残っている指摘を確認してください。")
    # JA-238
    r.qs_set("exFAT drives, Windows argument passing",
             en="Your words (quote marks, `$`, backticks, apostrophes) are recorded as typed. AI-DLC no longer creates hard links (exFAT drives work), Windows passes your arguments exactly as typed, and keeping the current models counts as an answer.",
             ja="利用者の言葉（引用符、`$`、バッククォート、アポストロフィ）は入力どおりに記録されます。AI-DLC はハードリンクを作らなくなり（exFAT ドライブで動作します）、Windows では引数が入力どおりに渡され、現在のモデルを維持することが回答として扱われます。")
    # EN-151: which engine flag goes with which setup (CHANGELOG L75, reference r35 of specific-changes-34)
    r.qs_set("Kiro CLI start-up lines now name the engine",
             en="opencode 1 now needs 1.18.29 or newer and OpenCode 2 is supported. Kiro CLI start-up lines now name the engine: `kiro-cli --v3` for a project set up with `--harness kiro-ide`, and `kiro-cli --v2` for a project set up with `--harness kiro`.",
             ja="opencode 1 は 1.18.29 以降が必要になり、OpenCode 2 がサポートされます。Kiro CLI の起動案内はエンジンを明示するようになりました。`--harness kiro-ide` で設定したプロジェクトでは `kiro-cli --v3`、`--harness kiro` で設定したプロジェクトでは `kiro-cli --v2` です。")
    # JA-243: L57 and L59 now have visible claims
    _fact(r, 57, 57, "According to the CHANGELOG, `aidlc version` reports `2.11.3` on all seven harnesses.",
          "CHANGELOG によると、`aidlc version` は全 7 ハーネスで `2.11.3` を報告する。")
    _fact(r, 59, 59, "According to the CHANGELOG, `aidlc update --help` and the help of `use`, `uninstall`, `doctor` and `version` now name every option the command takes with a one-line meaning. `update --channel` says it takes one run's release from that channel, while `aidlc config --channel` sets the channel this machine follows.",
          "CHANGELOG によると、`aidlc update --help` と、`use`、`uninstall`、`doctor`、`version` のヘルプは、そのコマンドが取る全オプションを一行の説明つきで示すようになった。`update --channel` は、その channel の 1 回分のリリースを取ることを示し、`aidlc config --channel` はこのマシンが追う channel を設定する。")


def v2114(recs):
    r = _rec(recs, "aidlc-release-v2.11.4")
    # JA-250: the first line also says what a changed input does to the project (CHANGELOG L12, reference r3)
    r.qs_set("Kiro is now one harness",
             en="Kiro is now one harness: `--harness kiro` serves Kiro IDE and Kiro CLI on its v3 engine, and Kiro CLI (V2) is `--harness kiro-v2`. A refresh keeps the harness a project has, so only people and scripts that type `--harness kiro` for Kiro CLI (V2) change what they type. "
                "On a Kiro CLI (V2) project, `--harness kiro` asks whether to switch `.kiro` to Kiro in place and with `--yes` it switches (`aidlc/` and open work are kept, and `--harness kiro-v2` switches back).",
             ja="Kiro は 1 つのハーネスになり、`--harness kiro` は Kiro IDE と v3 エンジンの Kiro CLI を対象とし、Kiro CLI (V2) は `--harness kiro-v2` になる。リフレッシュはプロジェクトが持つハーネスを保つため、入力内容が変わるのは Kiro CLI (V2) のために `--harness kiro` を入力する人とスクリプトだけである。"
                "Kiro CLI (V2) のプロジェクトで `--harness kiro` を使うと、`.kiro` を Kiro へその場で切り替えるかを尋ね、`--yes` を付けると切り替わる(`aidlc/` と進行中の作業は保たれ、`--harness kiro-v2` で戻せる)。")
    # EN-218: the scripts bullet names the two further breaking items (L144, L145)
    r.qs_set("The release is breaking for scripts", claim_ids=["compatibility-1", "compatibility-6", "compatibility-7", "compatibility-8", "compatibility-9", "compatibility-12", "compatibility-10", "compatibility-11"],
             en="The release is breaking for scripts: `aidlc unit` commands and `aidlc system rollback`, `versions install` and `versions prune` print usage for `--help` or `-h` and reject unknown words and flags with exit 2, `add-repo` without `--url` clones nothing, batch `onboard` takes every path, `aidlc doctor --json` can say `\"status\": \"warning\"`, "
                "unattended runs now also hold a system package install the agent starts on finished or archived work, and the `infra` plan runs 15 stages instead of 13.",
             ja="このリリースはスクリプトにとって破壊的である。`aidlc unit` コマンドと `aidlc system rollback`、`versions install`、`versions prune` は、`--help` や `-h` では使い方を表示し、未知の単語やフラグは終了コード 2 で拒否する。`--url` なしの `add-repo` は何もクローンせず、複数パスの `onboard` は全パスを受け付け、`aidlc doctor --json` は `\"status\": \"warning\"` を返すことがある。"
                "無人実行では、完了またはアーカイブ済みの作業でエージェントが開始するシステムパッケージのインストールも保留され、`infra` プランは 13 ではなく 15 ステージを実行する。")
    # JA-248 / EN-157: the catch-all bullet says what the CHANGELOG does give
    r.qs_set("Besides the steps listed above", action="RECOMMENDED", claim_ids=["specific-changes-19", "specific-changes-42", "specific-changes-43", "constraints-5", "specific-changes-66", "specific-changes-67"],
             en="Besides the steps listed above, the release carries many fixes across all harnesses (gates, reviews, team Units, knowledge base, Windows, Cursor, Codex CLI). The CHANGELOG gives some conditions for them: an existing project's rule files are kept as they are, so edit them to take the new wording, and files added to the knowledge base before are read at the next `/aidlc knowledge sync`. Read the detailed items for the fixes that touch your harness.",
             ja="上記の手順のほかに、リリースには全ハーネスにわたる多数の修正 (ゲート、レビュー、チーム Unit、ナレッジベース、Windows、Cursor、Codex CLI) が含まれる。変更履歴はそれらについて条件を挙げている。既存プロジェクトのルールファイルはそのまま保たれるため、新しい文言を取り込むには編集が必要で、以前ナレッジベースに追加した文書は次の `/aidlc knowledge sync` で読まれる。使っているハーネスに関わる修正は、詳細項目を読んで確認すること。")
    # EN-154: what the CHANGELOG (L84, reference r70) says; "asks only" was stronger than the source
    r.set_text("use-cases-1", "en", "A team that keeps its documents (Word, Excel, PDF) in the knowledge base gets one first Inception question that shows what those documents already answer, each with its answer, the document and a short quote, to confirm or change. What no document says, or two disagree on, is still asked.")
    r.set_text("use-cases-1", "ja", "ドキュメント (Word、Excel、PDF) をナレッジベースに置いているチームは、それらがすでに答えている内容を、答え、文書、短い引用つきで示す最初の Inception の質問を 1 つ受け取り、確認または変更できる。どの文書も述べていない点や、文書同士が食い違う点は、引き続き尋ねられる。")
    # JA-259: the FACT keeps to the CHANGELOG's own words; the generalization is already the UNKNOWN
    r.set_text("constraints-1", "en", "The approval-card counts for Kiro (3 to 12 cards a run to none, 6 cards to 1) are figures from measured runs that the CHANGELOG mentions.")
    r.set_text("constraints-1", "ja", "Kiro の承認カード数 (1 回あたり 3 から 12 枚から 0 枚、6 枚から 1 枚) は、変更履歴が挙げる計測した実行の数値である。")
    # JA-258: L107, L118 now have visible claims (L113 is the printed version string only and stays a MINOR disposition)
    _fact(r, 107, 107, "According to the CHANGELOG, `/aidlc --status` in work built one Unit at a time now says where each Unit stands and what comes next (for example `Unit 2 of 6: u1 done, u2 at Functional Design, ...`), instead of `0/6`.",
          "CHANGELOG によると、Unit を 1 つずつ構築する作業での `/aidlc --status` は、`0/6` ではなく、各 Unit の状況と次に行うことを示すようになった(例: `Unit 2 of 6: u1 done, u2 at Functional Design, ...`)。")
    _fact(r, 118, 118, "According to the CHANGELOG, in a project set up for more than one harness, each harness's chat now gets its own steps (its hooks-off step, its way back, its clean-chat step), instead of the first setup's lines.",
          "CHANGELOG によると、複数のハーネス向けに設定したプロジェクトでは、各ハーネスのチャットが、最初の設定の案内ではなく、そのハーネス自身の手順(フックを切る手順、戻す手順、クリーンなチャットの手順)を出すようになった。")


def v2115(recs):
    r = _rec(recs, "aidlc-release-v2.11.5")
    # JA-273: L70 and L79
    _fact(r, 70, 70, "According to the CHANGELOG, `aidlc version` reports `2.11.5` on all seven harnesses.", "CHANGELOG によると、`aidlc version` は全 7 ハーネスで `2.11.5` を報告する。")
    _fact(r, 79, 79, "According to the CHANGELOG, the Codex CLI manual copy guide now has the copy step save a project's own `.codex/config.toml`, `hooks.json` and `rules/default.rules` in `.codex/before-aidlc/` before copying. The Kiro page says to move a copied project to a newer release with its setup command alone, which keeps its plugin choices and setup answers.",
          "CHANGELOG によると、Codex CLI の手動コピーのガイドは、コピーする前にプロジェクト自身の `.codex/config.toml`、`hooks.json`、`rules/default.rules` を `.codex/before-aidlc/` に保存する手順になった。Kiro のページは、コピー済みのプロジェクトを新しいリリースへ移すには setup コマンドだけでよく、plugin の選択と setup の回答は保たれると述べている。")
    # JA-277 / EN-163: r20 (L46) is about a working-alone checkpoint, not team conflicts
    r.set_refs("use-cases-1", ["r59"])
    # JA-281
    r.set_text("unknowns-1", "en", "The CHANGELOG does not say in which release each change landed.")
    r.set_text("unknowns-1", "ja", "各変更がどのリリースで入ったかは、CHANGELOG からは分かりません。")
    # JA-266: "the developer" is the agent role that writes the code
    r.replace("specific-changes-18", "ja", "開発者は承認された全コードプランからビルドします。", "コードを書く役割のエージェント(developer)は、承認された全コードプランからビルドします。")
    r.replace("specific-changes-18", "ja", "プランとテスト手順を開発者へ渡し", "プランとテスト手順を developer エージェントへ渡し")
    r.replace("specific-changes-18", "ja", "開発者が最初の書き込み前に", "developer エージェントが最初の書き込み前に")
    r.replace("specific-changes-47", "ja", "開発者には承認済みの全プラン", "developer エージェントには承認済みの全プラン")


def v2120(recs):
    r = _rec(recs, "aidlc-release-v2.12.0")
    # JA-298: what delete takes away, and that it stays in your copy until committed (CHANGELOG L28, reference r8)
    r.qs_set("`/aidlc intent delete <name>` removes work",
             en="`/aidlc intent delete <name>` removes work you set aside in one step: its folder, its place in your list of work and the code its Bolts (planned delivery slices) were building. `git checkout <commit> -- <folder>` and `/aidlc intent unarchive <name>` bring it back; work that git does not have is lost for good, and the tool asks once before deleting such work. The deletion is in your copy only until you commit and push it.",
             ja="`/aidlc intent delete <name>` は脇に置いた作業を 1 ステップで削除する。削除されるのは、その作業のフォルダー、作業一覧での位置、その Bolt(計画された提供単位)が作っていたコードである。`git checkout <commit> -- <folder>` と `/aidlc intent unarchive <name>` で戻せる。git にない作業は完全に失われ、そのような作業を削除する前には一度だけ確認が出る。削除は commit と push をするまで手元のコピーだけに反映される。")
    # JA-006: the first key point no longer opens with the sentence the summary already starts with
    r.qs_set("The release is breaking for scripts",
             en="Exit codes, file locations, command forms and State Version (the version number of a piece of work's state record) changed. Check scripts against the compatibility items before updating CI.",
             ja="終了コード、ファイルの場所、コマンドの形、State Version(作業の状態記録のバージョン番号)が変わった。CI を更新する前に、「互換性」の項に照らしてスクリプトを確認すること。")
    # JA-306: L88, L89, L102 now have visible claims
    _fact(r, 88, 88, "According to the CHANGELOG, `aidlc update --check`, config's download failures, plugin sync on a tool that keeps no plugin list, the new-work question beside work in progress, a missing rules file and a side-by-side build over uncommitted changes now say what happened in plain words (for example \"AI-DLC couldn't check for a newer version: it couldn't get the version list from <host>.\").",
          "CHANGELOG によると、`aidlc update --check`、config のダウンロード失敗、plugin 一覧を持たないツールでの plugin sync、進行中の作業の横で出す新しい作業の質問、ルールファイルの欠落、未コミットの変更の上での side-by-side ビルドは、何が起きたかを平易な言葉で伝えるようになった(例: 「AI-DLC couldn't check for a newer version: it couldn't get the version list from <host>.」)。")
    _fact(r, 89, 89, "According to the CHANGELOG, the guide gains an Interactive Composer page that builds the `/aidlc` start command from the scope, settings and stages you pick in the browser. The vision document guide says what to do when the vision and the technical environment disagree. The README and the guides recommend Claude Opus 5.5 where they name a model.",
          "CHANGELOG によると、ガイドに Interactive Composer のページが加わり、ブラウザーで選んだスコープ、設定、ステージから `/aidlc` の開始コマンドを組み立てられる。ビジョン文書のガイドは、ビジョンと技術環境が食い違うときの対処を説明する。README とガイドは、モデルを挙げる箇所で Claude Opus 5.5 を勧めている。")
    _fact(r, 102, 102, "According to the CHANGELOG, while other AI-DLC work holds the project, `intent create` now says once, after two seconds, \"AI-DLC is waiting to make changes in this project. Leave this command running.\" instead of printing nothing.",
          "CHANGELOG によると、他の AI-DLC の作業がプロジェクトを保持している間、`intent create` は何も表示しない代わりに、2 秒後に一度だけ「AI-DLC is waiting to make changes in this project. Leave this command running.」と表示する。")


def v2110(recs):
    r = _rec(recs, "aidlc-release-v2.11.0")
    # EN-031: the dangling "listed harnesses" (security-considerations-2, reference r10)
    r.qs_set("A tool that runs no AI-DLC hooks",
             en="A tool that runs no AI-DLC hooks now stops the first message with one step, and AI-DLC's own commands run without a permission prompt on Claude Code, Cursor, GitHub Copilot in VS Code, Kiro CLI and Kiro IDE (commands that change the machine's AI-DLC install still ask first).",
             ja="AI-DLC のフックを実行していないツールは最初のメッセージで1つの手順を示して停止し、AI-DLC 自身のコマンドは Claude Code、Cursor、VS Code の GitHub Copilot、Kiro CLI、Kiro IDE で権限プロンプトなしに実行される(マシンの AI-DLC インストールを変えるコマンドは、引き続き先に確認が出る)。")


def v2112(recs):
    r = _rec(recs, "aidlc-release-v2.11.2")
    # EN-142: the summary names the CI shared-settings step and the 2.11.1 caveat, so the links cover how-to-use-4 and how-to-use-6
    r.qs_set("Fixes for affected scripts", claim_ids=["how-to-use-1", "how-to-use-2", "how-to-use-3", "how-to-use-4", "how-to-use-5", "how-to-use-6"])
    # EN-045: bug-fix behaviours are not constraints; they move to the specific changes
    for old in ("constraints-4", "constraints-5"):
        new = _next_claim(r, "specific_changes", "specific-changes")
        r.move_claim(old, "constraints", "specific_changes")
        r.rename_claim(old, new)


def v290(recs):
    r = _rec(recs, "aidlc-release-v2.9.0")
    # JA-153: one idea per bullet, with full command names
    r.qs_set("Reviews created before 2.9.0", claim_ids=["applicability-4"],
             en="Reviews created before 2.9.0 report `unverifiable` until the next per-Unit review.",
             ja="2.9.0 より前に作られたレビューは、次の Unit 単位のレビューまで `unverifiable` と報告されます。")
    r.qs_add("New commands: `aidlc attest resolve` (maps a commit or diff range to reviewed Units) and `aidlc attest anchor` (records commit pointers in the audit trail), `/aidlc intent archive <name>` and `/aidlc intent unarchive <name>`, and `aidlc engine orchestrate wait`.",
             "新しいコマンド: `aidlc attest resolve`(コミットまたは差分範囲をレビュー済み Unit に対応付ける)、`aidlc attest anchor`(監査証跡にコミットポインターを記録する)、`/aidlc intent archive <name>` と `/aidlc intent unarchive <name>`、`aidlc engine orchestrate wait`。",
             ["specific-changes-10", "specific-changes-9", "specific-changes-8"], "NONE")


def v270(recs):
    r = _rec(recs, "aidlc-release-v2.7.0")
    # JA-125
    r.summary("ja", "2.6.124 から更新する場合に確実な手順は", "2.6.124 から更新する場合に必要な作業は")
    # EN-071: the headline and the action items agree on the starting release
    r.qs_set("2.7.0 is a roll-up of 2.6.x",
             en="2.7.0 is a roll-up of 2.6.x with no runtime change from 2.6.124. From 2.6.124, the steps that apply are replacing the whole `dist/<harness>/` tree in one operation while nothing else is running, and running `/aidlc plugin sync` for each installed plugin. The other items below depend on your starting release.",
             ja="2.7.0 は 2.6.x 系のロールアップで、2.6.124 からランタイム動作は変わらない。2.6.124 から更新する場合に当たる手順は、`dist/<harness>/` 全体を、他の操作が動いていない状態で一回の操作として入れ替えることと、導入済み各プラグインの `/aidlc plugin sync` である。以下の他の項目は、開始リリースによって当てはまるかどうかが変わる。")
    for key, en_p, ja_p in (("The lifecycle has 33 stages", "Depending on your starting release: ", "開始リリースによっては、"),
                            ("Custom or plugin stages that declare", "Depending on your starting release: ", "開始リリースによっては、"),
                            ("Unattended drivers that submit prompts", "Depending on your starting release: ", "開始リリースによっては、")):
        q = r.qs_item(key)
        r.qs_set(key, en=en_p + q["text"]["en"], ja=ja_p + q["text"]["ja"])


def v280(recs):
    r = _rec(recs, "aidlc-release-v2.8.0")
    # EN-170: the 2.7.1 note about the Plan Approval guard workaround (pinned CHANGELOG line 27 of the same file)
    ref = _next_ref(r)
    lines = r.link_ref(ref, 27, 27)
    assert "AIDLC_DISABLE_PLAN_APPROVAL_GUARD=1" in lines[0]
    c = r.claim("security-considerations-2")
    r.set_refs("security-considerations-2", c["evidence_refs"] + [ref])
    r.replace("security-considerations-2", "en", "behaves as before.", "behaves as before. The 2.7.1 section of the same pinned CHANGELOG says that `AIDLC_DISABLE_PLAN_APPROVAL_GUARD=1` and driving the workflow as team-owned are no longer needed as workarounds for the deadlock it describes, so anyone who set that variable may want to check that it is not still set.")
    r.set_text("security-considerations-2", "ja", c["text"]["ja"] + "同じ固定 CHANGELOG の 2.7.1 の節は、`AIDLC_DISABLE_PLAN_APPROVAL_GUARD=1` と、チーム所有としてワークフローを進めることは、そこで述べるデッドロックの回避策としてはもう不要だと述べている。この変数を設定した場合は、まだ設定が残っていないか確認するとよい。")


def v282(recs):
    r = _rec(recs, "aidlc-release-v2.8.2")
    # EN-171: a statement about the analysis method is not an unknown about the release (the method is stated in the analysis methodology section)
    r.remove_claim("unknowns-2")


def apply(recs):
    v100b(recs)
    v2114b(recs)
    v2111(recs)
    v2113(recs)
    v2114(recs)
    v2115(recs)
    v2120(recs)
    v2110(recs)
    v2112(recs)
    v290(recs)
    v270(recs)
    v280(recs)
    v282(recs)
