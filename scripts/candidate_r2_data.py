"""Data for scripts/phase1_candidate_r2.py: the semantic verdicts and the text edits of candidate revision r2.

Every verdict below was made by an AI agent that read the claim text and the cited lines of the pinned upstream files
(aidlc-git-files, aidlc-tags, aidlc-release-meta). It is AI verification, not human fact checking. Release Notes body text was not used.
A claim that is not in SEM_NOT_SUPPORTED got the verdict SUPPORTED: meaning, conditions, negations, exceptions and exit codes
matched the cited lines. No aidlc command was run (NOT_EXECUTED).
"""

# The six claims fixed in the earlier revision (r1). They are re-checked against their edited text.
RECHECK = (("11.5", "specific-changes-2"), ("11.5", "compatibility-2"), ("11.5", "applicability-1"),
           ("11.4", "specific-changes-10"), ("11.4", "how-to-use-2"), ("11.4", "security-considerations-2"))

# (version, claim_id) -> (class, issue). Everything else in the reviewed set is SUPPORTED.
SEM_NOT_SUPPORTED = {
    ("11.5", "how-to-use-7"): ("PARTIALLY_SUPPORTED",
        "CITATION_GAP: 'the one step' comes from CHANGELOG line 10, which is not cited. The cited line 12 only says the plugin gets the shorter start once it is built and installed again."),
    ("11.5", "applicability-6"): ("PARTIALLY_SUPPORTED",
        "'Kiro users who set a model for a single agent' is not in the cited lines (line 91 names an agent model missing from Kiro CLI's model list). 'Only' ignores other Kiro items on line 91. 'People who only use such a plugin install the rebuilt version' is not stated (line 12 says built again and installed again)."),
    ("11.5", "applicability-8"): ("PARTIALLY_SUPPORTED", "UNSUPPORTED_ADDITION: '(CI included)' is not in the cited lines 29 to 32."),
    ("11.5", "applicability-11"): ("PARTIALLY_SUPPORTED",
        "ABSENCE_CLAIM: 'A person working alone is not named by these items' is not stated. Line 46, cited by applicability-10, is addressed to a person 'working alone'."),
    ("11.5", "applicability-13"): ("PARTIALLY_SUPPORTED",
        "AMBIGUOUS_REFERENT: 'that harness' has no referent. The cited lines cover Claude Code (66, 88), Codex CLI (89), GitHub Copilot (66, 90), opencode (92) and Windows (93)."),
    ("11.5", "constraints-1"): ("PARTIALLY_SUPPORTED",
        "STRONGER_THAN_SOURCE: kiro.md says doctor says so 'with --verbose'. The claim says 'only with --verbose'."),
    ("11.4", "specific-changes-10"): ("PARTIALLY_SUPPORTED",
        "MISREAD_EXCEPTION: the clause 'except enterprise, where security-patch and infra were strict' misreads line 379, which says security-patch and infra were strict before the change. 'Has been the default since 2.11.0' was not checked for 2.11.1 to 2.11.4."),
    ("11.4", "specific-changes-12"): ("PARTIALLY_SUPPORTED",
        "OVERGENERAL_NUMBER: the claim says approval cards fell 'from 3 to 12 a run to zero'. Line 26 measures that for the helpers' knowledge-folder listings only, and gives the git checks at Code Generation as 6 cards to 1."),
    ("11.4", "specific-changes-13"): ("PARTIALLY_SUPPORTED",
        "CONDITION_DROPPED: line 37 says the newer request is used when it is typed again 'in a new chat' while the plan question waits. The claim drops 'in a new chat'."),
    ("11.4", "specific-changes-25"): ("PARTIALLY_SUPPORTED",
        "SCOPE_WIDENED: line 131 says 'on Copilot CLI on Linux and macOS'. The claim says GitHub Copilot."),
    ("11.4", "applicability-2"): ("PARTIALLY_SUPPORTED",
        "UNSUPPORTED_ADDITION: 'only to Kiro IDE' and 'where Approve for me is on' are not in the cited lines (line 31, not cited, only mentions Approve for me in a guide description)."),
    ("11.4", "applicability-4"): ("PARTIALLY_SUPPORTED", "ABSENCE_CLAIM: 'a person working alone is not named by these items' is not stated in the cited lines."),
    ("11.4", "applicability-9"): ("PARTIALLY_SUPPORTED",
        "OVERGENERAL_NEGATION: 'Other Windows PCs are not named' holds only for the one-line installer need. Line 133 names Windows-wide fixes (accented profile name, line endings, uninstall)."),
    ("11.4", "applicability-10"): ("PARTIALLY_SUPPORTED",
        "NEGATION_CONTRADICTED_IN_PART: 'other plugins are not named' holds for the rebuild step only. Line 124 says a plugin can add commands and house rules, with no restriction."),
    ("11.4", "applicability-11"): ("PARTIALLY_SUPPORTED",
        "AMBIGUOUS_REFERENT: 'that harness' has no referent; the claim covers three harnesses."),
    ("11.4", "applicability-13"): ("PARTIALLY_SUPPORTED", "UNSUPPORTED_ADDITION: '(CI included)' is not in the cited lines."),
    ("11.4", "applicability-16"): ("PARTIALLY_SUPPORTED",
        "NOT_STATED: 'people who upgrade from 2.11.3' is not stated. Line 8 compares 2.11.4 with 'up to 2.11.3', and people on earlier releases also upgrade."),
}

# Short notes for SUPPORTED verdicts that needed a closer look (aspects that were checked).
SEM_NOTES = {
    ("11.5", "specific-changes-2"): "Four named cases (copied install, pinned project, package-manager install, unattended run) and the 'asked once' condition match line 72.",
    ("11.5", "compatibility-2"): "Code of aidlc-doctor.ts L584-597 and L703-723 matches: code 2 / 1 / 0, ok only when code is 0, status from the counts, usage errors exit 2, JSON only with --json. Workflow findings add warnings only, never failures. Not executed.",
    ("11.5", "applicability-1"): "'at a terminal on a native install' matches line 71 after the r1 edit.",
    ("11.5", "applicability-2"): "'git older than 2.38 keeps the check at land' (line 98) is reflected as 'with git 2.38 or later'.",
    ("11.5", "how-to-use-3"): "Exit 1 for a bare word on worktree verbs and for unsupported words to workspace-sync (lines 99, 100); --help exits 0.",
    ("11.5", "how-to-use-6"): "'type 5, or --harness kiro-v2' and the models --check step match line 91 and kiro.md L661-672. The terminal and 2.24.1 condition applies to the Enter default, not to typing 5.",
    ("11.4", "how-to-use-2"): "Line 12: a refresh keeps the project's harness; --harness kiro --yes on a V2 project switches it. 'Must' is the claim's own strengthening of 'name the one the project has'.",
    ("11.4", "security-considerations-2"): "Line 144 'is held in unattended runs too'; line 116 'versions prune --help deleted the retained releases'; line 94 sessions folder. Matches after the r1 edit.",
    ("11.4", "applicability-6"): "Interactive (line 92) and unattended (line 144) cases both match.",
    ("11.4", "specific-changes-23"): "Both Windows PC kinds, the error strings and the 'after it' list match lines 18 and 133.",
    ("11.4", "specific-changes-11"): "Doctor status/quiet/exit-code statement and the runners --check exit 1 match lines 108 and 146.",
}

# Claims whose English or Japanese text is replaced in r2. ("full", en, ja) replaces both; ("sub", [(lang, old, new)]) replaces a part.
# Group "SEM" = semantic fix (WP1), "VERB" = verbatim rewrite (WP2).
EDITS = {}


def _e(version, cid, group, en, ja):
    EDITS[(version, cid)] = {"group": group, "mode": "full", "en": en, "ja": ja}


def _s(version, cid, group, subs):
    EDITS[(version, cid)] = {"group": group, "mode": "sub", "subs": subs}


# ----------------------------------------------------------------------------------------------- v2.11.5, semantic (WP1)
_e("11.5", "how-to-use-7", "SEM",
   "Plugin authors whose plugin brings its own agents for Kiro: build it again with `aidlc plugin build kiro` and install it again. The CHANGELOG says the plugin's Kiro agents get this release's shorter start once that is done.",
   "Kiro 用に独自のエージェントを持つプラグインの作者は、`aidlc plugin build kiro` で再ビルドして再インストールします。CHANGELOG によれば、そのプラグインの Kiro 用エージェントは、それを行うとこのリリースの短い起動を得ます。")
_e("11.5", "applicability-6", "SEM",
   "People who press Enter at the harness question at a terminal where Kiro CLI 2.24.1 or later is found (`--yes`, `--harness` and a project already set up keep what they picked before), and Kiro users with an agent model that is not in Kiro CLI's model list. Authors of plugins with their own Kiro agents rebuild and reinstall them.",
   "Kiro CLI 2.24.1 以降が見つかる端末で、ハーネスの質問に Enter で答える人(`--yes`、`--harness`、設定済みのプロジェクトは、以前の選択のままです)、および、エージェントのモデルが Kiro CLI のモデル一覧にない Kiro の利用者。Kiro 用に独自のエージェントを持つプラグインの作者は、再ビルドして再インストールします。")
_e("11.5", "applicability-8", "SEM",
   "People who answer the code plan question, projects with several repositories, and runs where tool caches that `.gitignore` keeps out of git, or very large lint results, occur. The read-command rule applies only while a code plan waits.",
   "コードプランの質問に答える人、複数のリポジトリを持つプロジェクト、`.gitignore` が git の対象外にしているツールのキャッシュや、非常に大きな lint 結果が出る実行。読み取りコマンドの規則は、コードプランが承認待ちの間だけ適用されます。")
_e("11.5", "applicability-11", "SEM", "Teams that use team-owned Units.", "チームが所有する Unit を使うチーム。")
_e("11.5", "applicability-13", "SEM",
   "People on Claude Code, GitHub Copilot, Codex CLI or opencode (each for the item about its own harness), and people on Windows. The `apply_patch` item (Codex CLI) applies when the Markdown holds one of the named patterns.",
   "Claude Code、GitHub Copilot、Codex CLI、opencode を使う人(それぞれのハーネスの項目について)、および Windows を使う人。`apply_patch` の項目(Codex CLI)は、Markdown に挙げたパターンのいずれかがある場合に当てはまります。")
_s("11.5", "constraints-1", "SEM", [
    ("en", "and doctor says so only with `--verbose`.", "and doctor says so with `--verbose`."),
    ("ja", "doctor は `--verbose` のときだけそう述べます。", "doctor は `--verbose` を付けたときにそう述べます。")])

# ----------------------------------------------------------------------------------------------- v2.11.4, semantic (WP1)
_e("11.4", "specific-changes-10", "SEM",
   "Existing behavior, not new in 2.11.4: the `infra` scope file at this commit declares `guard_policy: off`, `plan_approval: on`, `summary_confirmation: on`, `sensors: on` and `collaborators: off`. The 2.11.0 entry in the CHANGELOG at this commit (line 379) changed the default Guard Policy to `off` on every shipped scope except `enterprise`; before that, `security-patch` and `infra` were `strict`.",
   "2.11.4 で新しくなったものではありません。既存の動作です。このコミットの `infra` スコープのファイルは、`guard_policy: off`、`plan_approval: on`、`summary_confirmation: on`、`sensors: on`、`collaborators: off` を宣言しています。このコミットの CHANGELOG の 2.11.0 の項(379行目)が、`enterprise` を除くすべての出荷済みスコープで Guard Policy の既定値を `off` に変更しました。それまでは `security-patch` と `infra` は `strict` でした。")
_s("11.4", "specific-changes-12", "SEM", [
    ("en", "(the CHANGELOG reports measured drops from 3 to 12 approval cards a run to zero)",
     "(in the CHANGELOG's measured runs, approval cards for knowledge-folder listings fell from 3 to 12 a run to zero, and for git checks at Code Generation from 6 to 1)"),
    ("ja", "(CHANGELOG は、1回の実行あたり承認カード 3〜12 枚が 0 枚に減った測定値を報告しています)",
     "(CHANGELOG の測定では、ヘルパーのナレッジフォルダー一覧に対する承認カードは 1 回の実行あたり 3〜12 枚から 0 枚に、Code Generation の git チェックでは 6 枚から 1 枚に減りました)")])
_s("11.4", "specific-changes-13", "SEM", [
    ("en", "a request typed again in more words while the plan question waits is used;",
     "a request typed again in more words in a new chat while the plan question waits is used;"),
    ("ja", "プランの質問が待っている間にもっと詳しい言葉で依頼をもう一度入力すると、それが使われます。",
     "プランの質問が待っている間に、新しいチャットでもっと詳しい言葉で依頼をもう一度入力すると、それが使われます。")])
_s("11.4", "specific-changes-25", "SEM", [
    ("en", "GitHub Copilot on Linux and macOS:", "GitHub Copilot CLI on Linux and macOS:"),
    ("ja", "Linux と macOS の GitHub Copilot:", "Linux と macOS の GitHub Copilot CLI:")])
_e("11.4", "applicability-2", "SEM",
   "People who use Kiro IDE or Kiro CLI on its v3 engine (Kiro CLI 2.24.1 or later); people on Kiro CLI's V2 engine stay on `--harness kiro-v2`. The Kiro approval and long-request items apply to people on Kiro, and some only to Kiro CLI (V2).",
   "Kiro IDE または v3 エンジンの Kiro CLI(Kiro CLI 2.24.1 以降)を使う人。V2 エンジンの Kiro CLI を使う人は `--harness kiro-v2` のままです。Kiro の承認と長い依頼の項目は Kiro を使う人に当てはまり、一部は Kiro CLI (V2) のみに当てはまります。")
_e("11.4", "applicability-4", "SEM",
   "Teams that use team-owned Units, from the lead to teammate clones. The Integration branch change applies where a file has Way of Working words but no line, and work begun before this release has the agent read the words once.",
   "チームが所有する Unit を使うチーム(リードからチームメイトのクローンまで)。Integration branch の変更は、ファイルに Way of Working の記述があってもその行がない場合に当てはまり、このリリースより前に始めた作業では、エージェントが記述を一度読みます。")
_e("11.4", "applicability-9", "SEM",
   "Windows PCs with a Group Policy execution policy of `AllSigned` or `Restricted`, and PCs where 2.11.3 stops commands after an uninstall that stopped. Other Windows PCs are not named as needing the one-line installer. The Windows script-file and installer items apply on Windows only.",
   "グループポリシーの実行ポリシーが `AllSigned` または `Restricted` の Windows PC、および止まったアンインストールの後に 2.11.3 がコマンドを止める PC。ほかの Windows PC は、1行のインストーラーが必要な PC としては挙げられていません。Windows のスクリプトファイルとインストーラーの項目は Windows だけに当てはまります。")
_e("11.4", "applicability-10", "SEM",
   "The plugins the CHANGELOG names for the rebuild step (test-pro, plugins that add an output to Functional Design or Infrastructure Design, plugins that bring agents for Kiro). Any plugin can add commands and house rules.",
   "CHANGELOG が再ビルドの手順で挙げるプラグイン(test-pro、Functional Design または Infrastructure Design に出力を追加するプラグイン、Kiro 用のエージェントを持つプラグイン)。コマンドとハウスルールの追加は、どのプラグインでもできます。")
_e("11.4", "applicability-11", "SEM",
   "People on Claude Code, Codex CLI or Cursor, each for the items about its own harness: Claude Code items (auto mode only when it is on), Codex CLI items (the Windows item only on Windows, the override item only with an `AGENTS.override.md`) and Cursor items (under strict or relaxed).",
   "Claude Code、Codex CLI、Cursor を使う人(それぞれのハーネスの項目について): Claude Code の項目(auto mode は、オンの場合のみ)、Codex CLI の項目(Windows の項目は Windows のみ、override の項目は `AGENTS.override.md` がある場合のみ)、Cursor の項目(strict または relaxed のとき)。")
_e("11.4", "applicability-13", "SEM",
   "People whose builds touch files they had before the work, who run side-by-side Unit builds, or who work in a project that holds a git submodule or Terraform, HCL or Bicep code.",
   "ビルドが作業の前からあるファイルに触れる人、Unit の並行ビルドを実行する人、git submodule や Terraform、HCL、Bicep のコードを持つプロジェクトで作業する人。")
_e("11.4", "applicability-16", "SEM",
   "People who upgrade to 2.11.4 (the CHANGELOG compares it with 2.11.3). The individual items apply under the conditions written in their CHANGELOG lines.",
   "2.11.4 にアップグレードする人(CHANGELOG は 2.11.3 と比べて説明しています)。個々の項目は、各 CHANGELOG の行に書かれた条件の下で適用されます。")

# ----------------------------------------------------------------------------------------------- v2.11.5, verbatim rewrites (WP2)
_e("11.5", "specific-changes-4", "VERB",
   "`aidlc system workspace-sync` now prints its usage, changes nothing and exits 0 for `--help`, `-h` and `help`. Any other flag or word it does not take (`--dry-run`, a mistyped `--forse`, `status`) is refused: it exits 1 with `workspace-sync does not take <flag>; nothing was changed`. Earlier, each of these ran a real sync that cloned repositories, rewrote the managed `.gitignore` block and wrote `aidlc.code-workspace`. These run as before: a bare sync, `--force`, `--project-dir <path>`, `--json`, `--quiet`, `--no-color`, `--yes` and `--verbose`.",
   "`aidlc system workspace-sync` は、`--help`、`-h`、`help` に対して、使い方を表示し、何も変更せず、終了コード 0 で終わるようになりました。コマンドが受け付けないそれ以外のフラグや語(`--dry-run`、`--forse` の打ち間違い、`status`)は拒否され、`workspace-sync does not take <flag>; nothing was changed` を出して終了コード 1 で終わります。以前はこれらのどれもが実際の同期を実行し、リポジトリの clone、管理対象の `.gitignore` ブロックの書き換え、`aidlc.code-workspace` の書き込みが行われていました。引数なしの同期、`--force`、`--project-dir <path>`、`--json`、`--quiet`、`--no-color`、`--yes`、`--verbose` は、これまでどおり動きます。")
_e("11.5", "specific-changes-6", "VERB",
   "In a Claude Code or Codex CLI project with no plugin installed and nothing composed, `aidlc engine plugin sync` now exits 0 and prints `no installed plugins; nothing to sync`. It used to exit 1 with `host inventory unavailable; ...`. The chat command `/aidlc plugin sync` gives the same message, and `aidlc plugin validate` and `aidlc plugin build` print their own usage and name a flag they do not accept. On opencode with a copied runtime, a plugin's tool that plugin sync installed can run (`bun .aidlc/tools/<plugin-tool>.ts ...`); a file that no sync installed, or that changed after the sync, is refused with one plain line.",
   "Claude Code または Codex CLI のプロジェクトで、プラグインがインストールされておらず何も構成されていない場合、`aidlc engine plugin sync` は終了コード 0 で終わり、`no installed plugins; nothing to sync` を出力するようになりました。以前は `host inventory unavailable; ...` を出して終了コード 1 でした。チャットの `/aidlc plugin sync` も同じメッセージを出し、`aidlc plugin validate` と `aidlc plugin build` は自身の使い方を表示して、受け付けないフラグを名指しします。opencode でランタイムをコピーしている場合は、plugin sync がインストールしたプラグイン用のツールを実行でき(`bun .aidlc/tools/<plugin-tool>.ts ...`)、sync がインストールしていないファイルや、sync の後に変更されたファイルは、1行のメッセージで拒否されます。")
_e("11.5", "specific-changes-7", "VERB",
   "`aidlc doctor --json` and `--quiet` now add one to the warning count for each harness whose setup files git does not track yet, and on Kiro for each agent model missing from Kiro CLI's model list. So `\"status\"` can read `\"warning\"` where it read `\"ok\"`; `ok` and the exit code do not change. The first `aidlc config` for a harness in a git repository names the untracked files once and stages nothing. On Kiro, `aidlc config models --quiet` prints such a model as a `Warning:` line, and `--json` adds `agentModels`.",
   "`aidlc doctor --json` と `--quiet` は、git がセットアップのファイルをまだ追跡していないハーネスごとに警告の数を1つ増やし、Kiro では Kiro CLI のモデル一覧にないエージェントのモデルごとにも1つ増やします。そのため `\"status\"` は、以前 `\"ok\"` だった場面で `\"warning\"` になることがあります。`ok` と終了コードは変わりません。git リポジトリでの最初の `aidlc config` は、追跡されていないファイルを1回示し、何もステージしません。Kiro では、`aidlc config models --quiet` はそのようなモデルを `Warning:` の行として出力し、`--json` は `agentModels` を追加します。")
_e("11.5", "specific-changes-17", "VERB",
   "Knowledge base: `/aidlc knowledge onboard` now stores an HTML page (for example a spec exported from Word, Confluence or Google Docs) as text in the page's own encoding, with tables as Markdown tables. Before, the raw markup (tags, styles, inline images) used up the 200,000-character cap. A Windows-1252 page is now read and no longer rejected as `unsupported_type`. Pages added earlier are read again at the next `/aidlc knowledge sync`. To keep a page's markup, such as a UI mockup, add a copy saved with a `.txt` name.",
   "ナレッジベース: `/aidlc knowledge onboard` は、HTML ページ(たとえば Word、Confluence、Google Docs から書き出した仕様)を、表を Markdown の表にして、ページ自身の文字コードのテキストとして保存するようになりました。以前は、生のマークアップ(タグ、スタイル、インライン画像)が 200,000 文字の上限を使い切っていました。Windows-1252 のページは読み込まれ、`unsupported_type` にはなりません。以前に追加したページは、次の `/aidlc knowledge sync` で読み直されます。UI のモックアップなど、ページのマークアップを残したい場合は、`.txt` の名前で保存したコピーを追加します。")

# 11.5 specific-changes-2 was corrected in r1 by adding a sentence that copies CHANGELOG line 72 for 204 characters. Rewritten here (an 11th rewrite).
_e("11.5", "specific-changes-2", "VERB",
   "When a newer AI-DLC wrote the work's record, AI-DLC now offers the update where it used to refuse in terms of the engine. A native install asks once; on a yes it updates AI-DLC, refreshes the project and continues with what you typed. Four other cases get a single line that names their own next step: a copied install, a pinned project, an install made by a package manager, and an unattended run. Doctor, `aidlc unit claim` and `aidlc unit release` give the same message, and no Unit of such work is claimed from the older release.",
   "新しい AI-DLC が記録を書いた作業は、エンジンの言葉での拒否ではなく、更新の提案を出すようになりました。ネイティブのインストールでは一度だけ尋ね、はいと答えると AI-DLC を更新し、プロジェクトを更新して、入力した内容で続けます。コピーしたインストール、ピン留めしたプロジェクト、パッケージマネージャーのインストール、無人実行の4つの場合には、それぞれの次の手順を示す1行が出ます。doctor、`aidlc unit claim`、`aidlc unit release` も同じことを述べ、そのような作業の Unit は古いリリースから claim されません。")

# ----------------------------------------------------------------------------------------------- v2.11.4, verbatim rewrites (WP2)
_e("11.4", "specific-changes-4", "VERB",
   "Team work now takes its integration branch only from one `- **Integration branch**: <name>` line under `## Way of Working` in `project.md`, `team.md` or `org.md`, and no longer from a sentence that also names the repositories. If a file has Way of Working text but no such line, as in every team project from an earlier release (its `org.md` too), `aidlc unit share` pushes nothing, and `aidlc unit claim`, `status`, `publish`, `pin`, `gate`, `land` and `release` exit 1 and name the step that reads it, until an agent records the line. For work begun before this release, the agent reads the existing wording once, records the line and says which branch and file it used. A script that runs `aidlc unit` commands without an agent must add the line to `team.md` or `project.md` first.",
   "チーム作業は、統合ブランチを、`project.md`、`team.md`、`org.md` の `## Way of Working` の下にある1本の `- **Integration branch**: <name>` の行からのみ取得し、リポジトリも名指しする文からは取得しません。ファイルに Way of Working の記述があってもこの行がない場合(以前のリリースのすべてのチームプロジェクトが該当し、その `org.md` も含みます)、`aidlc unit share` は何も push せず、`aidlc unit claim`、`status`、`publish`、`pin`、`gate`、`land`、`release` は、エージェントが行を記録するまで、それを読む手順を示して終了コード 1 になります。このリリースより前に始めた作業では、エージェントが既存の記述を一度読み、行を記録して、どのブランチとファイルを使ったかを伝えます。エージェントなしで `aidlc unit` コマンドを実行するスクリプトは、先に `team.md` または `project.md` に行を追加する必要があります。")
_e("11.4", "specific-changes-7", "VERB",
   "`aidlc engine intent add-repo <name>` without `--url`, for a repository that is neither on disk nor in `repos.json`, now exits with an error and clones nothing. It used to clone a guessed `git@github.com:<org>/<name>.git`. List the repository in `repos.json` (`{ \"name\": \"<name>\" }`) or pass `--url`. `aidlc engine knowledge onboard` now takes every path you give it, where it used to take the first and exit 0. Paths that together pass the batch cap add nothing and exit non-zero, and when none can be added it exits non-zero with `Nothing was added: ...`. Its JSON adds `not_added`.",
   "`--url` なしの `aidlc engine intent add-repo <name>` は、ディスクにも `repos.json` にもないリポジトリに対して、エラーで終わり、何も clone しなくなりました。以前は推測した `git@github.com:<org>/<name>.git` を clone していました。そのリポジトリを `repos.json`(`{ \"name\": \"<name>\" }`)に載せるか、`--url` を渡します。`aidlc engine knowledge onboard` は、渡したすべてのパスを受け付けるようになりました。以前は最初のパスだけを受け付けて終了コード 0 で終わっていました。パスの合計がバッチの上限を超えると何も追加せず非ゼロで終わり、追加できるものがないときは `Nothing was added: ...` を出して非ゼロで終わります。JSON には `not_added` が加わります。")
_e("11.4", "specific-changes-9", "VERB",
   "The `infra` plan now has 15 stages instead of 13: Code Generation (with its code plan approval) and Build and Test were added. Code Generation writes the Terraform or CDK under that approval, Build and Test runs static checks and applies nothing, and Environment Provisioning applies what you approved. Before, the plan reached the Deployment Pipeline gate with no IaC written. The CI Pipeline stage of an `infra` plan reads the file that its Build and Test writes. The scripts the CHANGELOG lists as affected include those that run unattended on the `infra` plan.",
   "`infra` プランは、コードプランの承認を伴う Code Generation と Build and Test が加わり、13 ではなく 15 ステージになりました。Code Generation はその承認の下で Terraform または CDK を書き、Build and Test は静的チェックを実行して何も適用せず、Environment Provisioning は承認された内容を適用します。以前は、IaC が書かれないまま Deployment Pipeline のゲートに達していました。`infra` プランの CI Pipeline ステージは、Build and Test が書くファイルを読みます。CHANGELOG が影響を受けるスクリプトとして挙げるものには、`infra` プランで無人実行するスクリプトが含まれます。")
_e("11.4", "specific-changes-11", "VERB",
   "With `aidlc doctor --json`, `\"status\"` is now `\"warning\"` instead of `\"ok\"` when the workflow raises warnings that the plain report already shows (for example hooks that have not run for a day); each is listed in `data.checks`, and `--quiet` counts them. `ok` and the exit code do not change. `aidlc doctor` no longer warns about a stage that waits for your approval or about a hook that fires only on rare events. `aidlc engine gen runners --check` exits 1 when the Reverse Engineering runner is missing, and no longer for a project's own skill on a stage the install switched off.",
   "`aidlc doctor --json` は、プレーンなレポートがすでに表示しているワークフローの警告(たとえば1日実行されていないフック)がある場合、`\"status\"` が `\"ok\"` ではなく `\"warning\"` になり、それぞれの警告を `data.checks` に挙げます。`--quiet` はそれらを数えます。`ok` と終了コードは変わりません。`aidlc doctor` は、承認待ちのステージや、まれなイベントでしか動かないフックについて、警告しなくなりました。`aidlc engine gen runners --check` は、Reverse Engineering のランナーがないとき終了コード 1 になり、インストールが無効にしたステージのプロジェクト自身のスキルでは、終了コード 1 になりません。")
_e("11.4", "specific-changes-23", "VERB",
   "Windows: `aidlc update` cannot move two kinds of PC to 2.11.4, and each needs the README's one-line installer (`irm ... | iex`) once. One is a PC where Group Policy sets PowerShell's execution policy to `AllSigned` or `Restricted`: there 2.11.3's `aidlc update` stops with `command pointer validation failed` and restores 2.11.3. On such a PC use that one-liner, not the download-and-run recipe under Fresh install. The other is a PC where 2.11.3 blocks every `aidlc` command with `Windows uninstall recovery failed: invalid Windows uninstall journal(s)` after an uninstall that stopped part way. After the installer has run, `aidlc update`, `aidlc use` and `aidlc rollback` work, including under `AllSigned` or `Restricted`. The installer also works when the profile folder's name has an accented letter.",
   "Windows: `aidlc update` では 2.11.4 に更新できない PC が2種類あり、どちらも README の1行のインストーラー(`irm ... | iex`)を一度実行する必要があります。1つ目は、グループポリシーが PowerShell の実行ポリシーを `AllSigned` または `Restricted` に設定している PC で、2.11.3 の `aidlc update` は `command pointer validation failed` で止まり、2.11.3 に戻します。そのような PC では、Fresh install のダウンロードして実行する手順ではなく、この1行を使います。2つ目は、途中で止まったアンインストールの後、2.11.3 がすべての `aidlc` コマンドを `Windows uninstall recovery failed: invalid Windows uninstall journal(s)` で止める PC です。インストーラーを実行した後は、`AllSigned` や `Restricted` の下でも、`aidlc update`、`aidlc use`、`aidlc rollback` が動きます。インストーラーは、プロファイルフォルダーの名前にアクセント付きの文字があっても動きます。")
_e("11.4", "specific-changes-24", "VERB",
   "Plugins: the test-pro plugin, and plugins that add an output to Functional Design or Infrastructure Design or that bring agents for Kiro, pick up this release's fixes after they are rebuilt with `aidlc plugin build <harness>` and installed again. A plugin can now add commands (run as `aidlc <name>` and `/aidlc <name>`) and its own house rules, kept in a separate section at the level the plugin names; `/aidlc plugin select --rules-level <plugin>=<org|team|project>` changes that level, and the rules are removed when the plugin is turned off. A plugin's per-Unit stage runs with its Unit, before Build and Test.",
   "プラグイン: test-pro プラグイン、および Functional Design または Infrastructure Design に出力を追加するプラグイン、Kiro 用のエージェントを持つプラグインは、`aidlc plugin build <harness>` で再ビルドして再インストールすると、このリリースの修正を取り込みます。プラグインは、コマンド(`aidlc <name>`、`/aidlc <name>` として実行)と、独自のハウスルールを追加できるようになりました。ハウスルールは、プラグインが指定するレベルの専用セクションに保たれ、`/aidlc plugin select --rules-level <plugin>=<org|team|project>` でそのレベルを変更でき、プラグインをオフにすると取り除かれます。プラグインの Unit ごとのステージは、Build and Test の前に、その Unit と一緒に実行されます。")

VERBATIM_TARGETS = tuple(k for k, v in EDITS.items() if v["group"] == "VERB")
