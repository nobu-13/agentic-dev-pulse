"""Phase 1.1 FEAT-004 pass 2: candidate text fixes from the adjudication of the audit findings (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py to round6.py. Each entry is a literal replacement, an edited claim or an added claim. Every added statement restates the CHANGELOG
text the record already cites, or says what this analysis did not read. Machine drafted, NOT human verified. Finding ids start with "F4 " so the manifest can
tell this pass from the review rounds. Round 1 code merges these lists (see the end of round1.py).
"""
_F = "F4 "
import re

# (update id, old, new, finding). Applied in this order to every displayed string of the record, after the round 1 to 6 fixes.
TEXT_FIXES_F4 = [
    # JA-014 / EN-002: the FACT claim named an audience; that is the analysis's reading, not the CHANGELOG's
    ("aidlc-release-v0.1.7", " This concerns people who run or maintain that CodeBuild evaluation.", "", _F + "JA-014"),
    ("aidlc-release-v0.1.7", "この CodeBuild 評価を実行または保守する人に関係する。", "", _F + "JA-014"),
    # JA-112: roll-up items shown as this version's change
    ("aidlc-release-v2.7.0", "2.7.0 consolidates the 2.6.x release cycle into a new minor baseline, and runtime behavior does not change from 2.6.124.",
     "2.7.0 consolidates the 2.6.x release cycle into a new minor baseline, and runtime behavior does not change from 2.6.124. The items below summarize the whole 2.6.x cycle: they are a new change only for an install from before 2.6.124.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "2.7.0 は 2.6.x 系を新しいマイナー基準版にまとめたリリースで、2.6.124 からランタイム動作は変わらない。",
     "2.7.0 は 2.6.x 系を新しいマイナー基準版にまとめたリリースで、2.6.124 からランタイム動作は変わらない。以下の項目は 2.6.x 系全体の内容で、2.6.124 より前のリリースから更新する場合にだけ新しい変更になる。", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "Consumers of the retired artifact names use `components.md`, `contract-summary.md`, `entities.md`, `rules.md`, `functional-spec.md` and `infrastructure-specification.md`.",
     "Consumers of the retired artifact names use `components.md`, `contract-summary.md`, `entities.md`, `rules.md`, `functional-spec.md` and `infrastructure-specification.md`. The CHANGELOG says runtime behavior does not change from 2.6.124, so this is not a new change for an install already on 2.6.124.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "旧成果物名の利用者は `components.md`、`contract-summary.md`、`entities.md`、`rules.md`、`functional-spec.md`、`infrastructure-specification.md` を使う。",
     "旧成果物名の利用者は `components.md`、`contract-summary.md`、`entities.md`、`rules.md`、`functional-spec.md`、`infrastructure-specification.md` を使う。CHANGELOG は 2.6.124 からランタイム動作は変わらないと述べているため、すでに 2.6.124 の環境にとっては新しい変更ではない。", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "Classic and Express are now first-class scopes, and Classic is the implicit default.",
     "Classic and Express are now first-class scopes, and Classic is the implicit default. The CHANGELOG says runtime behavior does not change from 2.6.124, so the default is not new for an install already on 2.6.124; it changes for an install from an earlier release.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "Classic と Express が正式なスコープになり、Classic が暗黙の既定になった。",
     "Classic と Express が正式なスコープになり、Classic が暗黙の既定になった。CHANGELOG は 2.6.124 からランタイム動作は変わらないと述べているため、すでに 2.6.124 の環境では既定は変わらない。それより前のリリースから更新する場合に既定が変わる。", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "do not set `AWS_AIDLC_DEFAULT_SCOPE` are affected by the change of the default to Classic.",
     "do not set `AWS_AIDLC_DEFAULT_SCOPE` are affected by the change of the default to Classic, when they update from a release before 2.6.124. An install already on 2.6.124 is not affected.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "`AWS_AIDLC_DEFAULT_SCOPE` を設定していない環境は、既定が Classic に変わる影響を受ける。",
     "`AWS_AIDLC_DEFAULT_SCOPE` を設定していない環境は、2.6.124 より前のリリースから更新する場合に、既定が Classic に変わる影響を受ける。すでに 2.6.124 の環境は影響を受けない。", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "Setting `AWS_AIDLC_DEFAULT_SCOPE=feature` retains the previous full-lifecycle default.",
     "Setting `AWS_AIDLC_DEFAULT_SCOPE=feature` retains the previous full-lifecycle default. This matters when updating from a release before 2.6.124.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "`AWS_AIDLC_DEFAULT_SCOPE=feature` を設定すると、以前のフルライフサイクルの既定を保てる。",
     "`AWS_AIDLC_DEFAULT_SCOPE=feature` を設定すると、以前のフルライフサイクルの既定を保てる。これは 2.6.124 より前のリリースから更新する場合に関係する。", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "a merge-copy upgrade must remove the stale runner.",
     "a merge-copy upgrade must remove the stale runner. This is new only for an install from before 2.6.124.", _F + "JA-112"),
    ("aidlc-release-v2.7.0", "マージコピーで更新した場合は古いランナーを削除する。",
     "マージコピーで更新した場合は古いランナーを削除する。これは 2.6.124 より前のリリースから更新する場合にだけ新しい変更になる。", _F + "JA-112"),
    # JA-074: "ensure a human prompt comes first" can be read as an automation imitating a human turn
    ("aidlc-tag-v2.1.6", "it may need to check the exit code or ensure a human prompt comes first, since a refusal exits non-zero and leaves state unchanged.",
     "it may need to check the exit code. Without a real human action at the checkpoint the call is refused: it exits non-zero and leaves state unchanged. Do not make the automation imitate a human prompt to get past the gate. Let a person approve, and let the automation stop when it sees the refusal.", _F + "JA-074"),
    ("aidlc-tag-v2.1.6", "拒否が非ゼロ終了で状態を変更しないため、終了コードを確認するか、先に人間のプロンプトを挟む必要がある可能性がある。",
     "終了コードを確認する必要がある可能性がある。チェックポイントで本物の人間の操作がないと呼び出しは拒否され、非ゼロ終了になり、状態は変わらない。ゲートを通すために自動化で人間のプロンプトを模擬してはならない。承認は人間が行い、自動化は拒否を検知したら止まるようにする。", _F + "JA-074"),
    ("aidlc-tag-v2.1.6", "The CHANGELOG states that refusals exit non-zero and leave state untouched. That a given automation script should check for this is",
     "The CHANGELOG states that approve and answer refuse to commit unless a real human acted at the checkpoint, and that refusals exit non-zero and leave state untouched. That an automation script should check the exit code, stop on a refusal and not imitate a human turn is", _F + "JA-074"),
    ("aidlc-tag-v2.1.6", "CHANGELOG は、拒否は 0 以外の終了コードで終了し、状態に手を加えないと述べている。特定の自動化スクリプトがこれを確認すべきというのはこの分析の推論であり、",
     "CHANGELOG は、approve と answer がチェックポイントで本物の人間が操作しない限りコミットを拒否すること、拒否は 0 以外の終了コードで終了し、状態に手を加えないことを述べている。自動化スクリプトが終了コードを確認し、拒否されたら止まり、人間のプロンプトを模擬しないべきだというのは、この分析の推論であり、", _F + "JA-074"),
    # JA-132: pinning an old version (see ADD_CLAIMS_F4 security-considerations-3)
    ("aidlc-release-v2.8.1", "Update with `aidlc update`, or with `install.sh` or `install.ps1` pinned to version 2.8.1.",
     "Update with `aidlc update`, or with `install.sh` or `install.ps1` pinned to version 2.8.1 (newer releases exist, and a pinned 2.8.1 is an old build: see the security note below).", _F + "JA-132"),
    ("aidlc-release-v2.8.1", "`aidlc update`、または `install.sh`/`install.ps1` でバージョン 2.8.1 を指定して更新します。",
     "`aidlc update`、または `install.sh`/`install.ps1` でバージョン 2.8.1 を指定して更新します(新しいリリースがあり、2.8.1 を指定すると古いビルドが入ります。下のセキュリティの注記を参照してください)。", _F + "JA-132"),
    ("aidlc-release-v2.8.1", "or `install.sh --version 2.8.1` (`install.ps1 -Version 2.8.1` on PowerShell).",
     "or `install.sh --version 2.8.1` (`install.ps1 -Version 2.8.1` on PowerShell). These are the paths of the 2.8.1 release. Newer releases exist, and a pinned 2.8.1 installs the 2.8.1 build (see the security note).", _F + "JA-132"),
    ("aidlc-release-v2.8.1", "`install.sh --version 2.8.1`(PowerShellでは `install.ps1 -Version 2.8.1`)です。",
     "`install.sh --version 2.8.1`(PowerShellでは `install.ps1 -Version 2.8.1`)です。これは 2.8.1 リリースの更新方法です。新しいリリースがあり、2.8.1 を指定すると 2.8.1 のビルドが入ります(セキュリティの注記を参照してください)。", _F + "JA-132"),
    # JA-185: a refusal became a prompt; confirming the prompt lets the operation run
    ("aidlc-release-v2.11.1", "On Kiro CLI and Kiro IDE a push or a recursive delete asks first instead of being refused, and on opencode the only ask is before a recursive delete or a push.",
     "On Kiro CLI and Kiro IDE a push or a recursive delete asks first instead of being refused. This is a looser rule than before: the operation was blocked, and now it runs if you confirm the prompt, so read what it will do before you answer. On opencode the only ask is before a recursive delete or a push.", _F + "JA-185"),
    ("aidlc-release-v2.11.1", "Kiro CLI と Kiro IDE では push と再帰削除は拒否ではなく先に確認を求め、opencode でも確認は再帰削除と push の前だけになる。",
     "Kiro CLI と Kiro IDE では、push と再帰削除は拒否されず、先に確認を求められるようになった。以前より緩い扱いで、以前は操作が止められていたが、今は確認に応じると実行されるため、答える前に操作の内容を確認すること。opencode で確認が出るのは、再帰削除と push の前だけである。", _F + "JA-185"),
    ("aidlc-release-v2.11.1", "On Kiro CLI and Kiro IDE, a push or recursive delete now prompts instead of being refused.",
     "On Kiro CLI and Kiro IDE, a push or recursive delete now prompts instead of being refused. That is a looser rule than refusing: confirming the prompt lets the operation run.", _F + "JA-185"),
    ("aidlc-release-v2.11.1", "Kiro CLI と Kiro IDE では、push や再帰削除は拒否ではなく先に確認を求める。",
     "Kiro CLI と Kiro IDE では、push や再帰削除は拒否ではなく先に確認を求める。拒否より緩い扱いで、確認に応じると操作は実行される。", _F + "JA-185"),
    # JA-186: the .env change reaches the tools the engine starts, and removes the variables set only there
    ("aidlc-release-v2.11.1", "and a project `.env` no longer reaches the engine.",
     "and a project `.env` no longer reaches the engine or the tools it starts.", _F + "JA-186"),
    ("aidlc-release-v2.11.1", "`.env` はエンジンに渡らなくなった。",
     "プロジェクトの `.env` はエンジンと、エンジンが起動するツールに渡らなくなった。", _F + "JA-186"),
    ("aidlc-release-v2.11.1", "A project's `.env` file no longer reaches the engine or the tools it starts, and the native engine never runs a project's bunfig preload.",
     "A project's `.env` file no longer reaches the engine or the tools it starts, so a variable set only in that file is no longer available to them, and the native engine never runs a project's bunfig preload.", _F + "JA-186"),
    ("aidlc-release-v2.11.1", "プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、ネイティブエンジンはプロジェクトの bunfig preload を実行しない。",
     "プロジェクトの `.env` はエンジンと起動するツールに渡らなくなり、そのファイルにだけ設定した変数はこれらから使えなくなる。ネイティブエンジンはプロジェクトの bunfig preload を実行しない。", _F + "JA-186"),
    # JA-195: "that environment" and the answer to "keep current" were not said
    ("aidlc-release-v2.11.2", "set that environment in the shared `settings.json` itself and answer \"keep current\"",
     "set the same Bedrock environment settings in the shared `settings.json` itself and answer \"keep current\" (the CHANGELOG line does not say which prompt this answers)", _F + "JA-195"),
    ("aidlc-release-v2.11.2", "その環境を共有の `settings.json` 自体に設定し、「keep current」と答える",
     "同じ Bedrock の環境設定を共有の `settings.json` 自体に書き、「keep current」(現在の設定を維持)と答える(どの質問への答えかは CHANGELOG の行に書かれていない)", _F + "JA-195"),
    # JA-196: the claim said the CHANGELOG names no AWS service; only the two script changes name none
    ("aidlc-release-v2.11.2", "The separate conditions are listed below. The CHANGELOG names no AWS service.",
     "The separate conditions are listed below. The two script changes behind this inference (the exit 4 of a copied project's `config` and the missing `AIDLC_UNATTENDED=1`) name no AWS service. The Bedrock change in the items above does.", _F + "JA-196"),
    ("aidlc-release-v2.11.2", "個別の条件は下に挙げます。変更記録は AWS のサービスに言及していません。",
     "個別の条件は下に挙げます。この推論の元になる 2 件のスクリプト変更(コピー済みプロジェクトの `config` が終了コード 4 になること、`AIDLC_UNATTENDED=1` が必要になること)は AWS のサービスに言及していません。上の Bedrock の変更は言及しています。", _F + "JA-196"),
    # JA-287: the option name and the earlier misrecording were dropped
    ("aidlc-release-v2.12.0", "After \"Several teams or people\", one approval at the end of each Unit is recorded only when you ask for it.",
     "After \"Several teams or people\", the option \"Approve once at the end of each Unit\" (one approval at the end of each Unit) is recorded only when you choose it, on the board or by saying it with your pick. Before, the agent could record it before you were asked, and the record said you chose it.", _F + "JA-287"),
    # JA-288: the condition is a name with no letter or digit that AI-DLC can keep
    ("aidlc-release-v2.12.0", "do not name a space with no letter or digit or, on Windows, a device name.",
     "do not name a space with no letter or digit that AI-DLC can keep or, on Windows, a device name.", _F + "JA-288"),
    ("aidlc-release-v2.12.0", "文字も数字も含まない名前のスペースや、Windows ではデバイス名のスペースも作らない。",
     "AI-DLC が名前に残せる文字や数字が 1 つもない名前のスペースや、Windows ではデバイス名のスペースも作らない。", _F + "JA-288"),
    ("aidlc-release-v2.12.0", "name work or spaces `delete`, with no letter or digit, or like a Windows device",
     "name work or spaces `delete`, with no letter or digit that AI-DLC can keep, or like a Windows device", _F + "JA-288"),
    ("aidlc-release-v2.12.0", "`delete`、文字や数字を含まない名前、Windows のデバイス名",
     "`delete`、AI-DLC が残せる文字や数字が 1 つもない名前、Windows のデバイス名", _F + "JA-288"),
    # JA-088: fail-open is a safety-relevant term that the page left undefined
    ("aidlc-tag-v2.2.0", "The CHANGELOG does not explain these two terms.",
     "The CHANGELOG does not explain these two terms. In general usage, fail-open means that when the check itself fails, the outcome is to allow and not to block, so a failed check could let the turn end at the gate. The CHANGELOG does not confirm that this is the meaning here, and it does not say what autonomy-guarded restricts.", _F + "JA-088"),
    ("aidlc-tag-v2.2.0", "「autonomy-guarded and fail-open」であると述べている。CHANGELOG はこの 2 つの語を説明していない。",
     "「autonomy-guarded and fail-open」であると述べている。CHANGELOG はこの 2 つの語を説明していない。一般に fail-open は、判定自体が失敗したときに止めず許可する側に倒れる設計を指すため、判定の失敗によってゲートでターンが終わりうる。ここでその意味かどうかは CHANGELOG からは確認できず、autonomy-guarded が何を制限するかも書かれていない。", _F + "JA-088"),
    # JA-026 / JA-034: "cannot be determined" must say that only the CHANGELOG was read
    ("aidlc-release-v1.0.0", "and whether it relates to AWS workloads, cannot be determined from it.",
     "and whether it relates to AWS workloads, cannot be determined from it. The CHANGELOG is the only source read here. Other files of the repository at that commit were not read, so this does not mean that no AWS connection exists there.", _F + "JA-026"),
    ("aidlc-release-v1.0.0", "AWS 上のワークロードに関係するかは、CHANGELOG からは判断できません。",
     "AWS 上のワークロードに関係するかは、CHANGELOG からは判断できません。ここで読んだ情報源は CHANGELOG だけで、同じ時点のリポジトリの他のファイルは読んでいないため、そこに AWS との関連がないという意味ではありません。", _F + "JA-026"),
    ("aidlc-release-v1.0.0", "The CHANGELOG gives no statement or clear grounds linking any listed change to AWS development.",
     "The CHANGELOG gives no statement or clear grounds linking any listed change to AWS development. Files other than the CHANGELOG were not read.", _F + "JA-026"),
    ("aidlc-release-v1.0.0", "CHANGELOG には、記載されたどの変更についても、AWS 開発との関連を示す記述はありません。",
     "CHANGELOG には、記載されたどの変更についても、AWS 開発との関連を示す記述はありません。CHANGELOG 以外のファイルは読んでいません。", _F + "JA-026"),
    ("aidlc-release-v1.0.0", "CHANGELOG は AWS のサービスに言及しておらず、レジリエンス拡張が AWS 上のワークロードに関係するかは判断できません。",
     "CHANGELOG は AWS のサービスに言及しておらず、レジリエンス拡張が AWS 上のワークロードに関係するかは判断できません(CHANGELOG 以外のファイルは読んでいません)。", _F + "JA-026"),
    ("aidlc-release-v1.0.1", "so the effect on AWS development cannot be determined.",
     "so the effect on AWS development cannot be determined. The only source read is the CHANGELOG. Other files of the repository at that commit were not read, so an AWS connection there is not ruled out.", _F + "JA-034"),
    ("aidlc-release-v1.0.1", "AWS 開発への影響は判断できません。",
     "AWS 開発への影響は判断できません。読んだ情報源は CHANGELOG だけで、同じ時点のリポジトリの他のファイルは読んでいないため、そこに AWS との関連があることは排除されていません。", _F + "JA-034"),
    # JA-117 / EN-072: the variable is for drivers with no person present
    ("aidlc-release-v2.7.0", "For any unattended driver that submits prompts without a person present, set `AIDLC_UNATTENDED=1`.",
     "For any unattended driver that submits prompts without a person present, set `AIDLC_UNATTENDED=1`. Set it only for a driver that really runs without a person present. What it does is described only in an older section of the CHANGELOG, which says it withholds human-presence authority (see the unknowns).", _F + "JA-117"),
    ("aidlc-release-v2.7.0", "人が付かずにプロンプトを送るドライバーでは `AIDLC_UNATTENDED=1` を設定する。",
     "人が付かずにプロンプトを送るドライバーでは `AIDLC_UNATTENDED=1` を設定する。人が付かずに本当に動くドライバーにだけ設定すること。この変数の働きは CHANGELOG の古い節にだけ書かれており、人間の在席の権限を与えないとされている(未確定事項を参照)。", _F + "JA-117"),
    # JA-165: the CHANGELOG says the complete tree must be replaced; the page added emphasis and no note on hand-edited files
    ("aidlc-release-v2.10.0", "Replacing only some files is not part of the stated procedure.",
     "If you edited files in that tree by hand, keep a copy of them first: the CHANGELOG gives no backup instruction.", _F + "JA-165"),
    ("aidlc-release-v2.10.0", "一部のファイルだけの置き換えは、記載された手順に含まれません。",
     "そのツリー内のファイルを手で編集している場合は、先にコピーを取っておいてください。CHANGELOG にはバックアップの指示は書かれていません。", _F + "JA-165"),
    ("aidlc-release-v2.10.0", "Manual-copy users complete the update only when they replace the whole runtime tree from the archive.",
     "Manual-copy users must replace the complete runtime tree from the archive.", _F + "JA-165"),
    ("aidlc-release-v2.10.0", "手動コピーの利用者は、アーカイブから完全なランタイムツリーを置き換えて初めて更新が完了します。",
     "手動コピーの利用者は、アーカイブから完全なランタイムツリーを置き換える必要があります。", _F + "JA-165"),
    # JA-107: overwrite and other harnesses are not stated
    ("aidlc-tag-v2.6.18", "For Claude, put it in the `env` block of `.claude/settings.json`, which now ships `classic`.",
     "For Claude, put it in the `env` block of `.claude/settings.json`, which now ships `classic`. The CHANGELOG does not say whether a later update of the shipped files overwrites a value you set there, so check the value after updating. It names no way to set it on harnesses other than Claude.", _F + "JA-107"),
    ("aidlc-tag-v2.6.18", "Claude では `.claude/settings.json` の `env` ブロックに置く。このブロックは現在 `classic` を同梱している。",
     "Claude では `.claude/settings.json` の `env` ブロックに置く。このブロックは現在 `classic` を同梱している。同梱ファイルの更新で設定した値が上書きされるかどうかは CHANGELOG に書かれていないため、更新後に値を確認すること。Claude 以外のハーネスでの設定方法も書かれていない。", _F + "JA-107"),
    # JA-174: Plan Approval is off on express and poc, so "approval gates do not change" needs the exception said
    ("aidlc-release-v2.11.0", "The leaner defaults do not change approval gates or human-turn checks.",
     "According to the CHANGELOG, the leaner defaults do not change approval gates or human-turn checks. They do change three things: Guard Policy is `off` and Collaborators is `off` outside `enterprise`, and `express` and `poc` ship with Plan Approval (the display of each code plan for approval) off. `/aidlc --plan-approval on` turns it on.", _F + "JA-174"),
    ("aidlc-release-v2.11.0", "より軽い既定は、承認ゲートと人間のターンの確認を変えない。",
     "CHANGELOG によると、より軽い既定は承認ゲートと人間のターンの確認を変えない。変わるのは 3 点である。`enterprise` 以外では Guard Policy と Collaborators が `off` になり、`express` と `poc` では Plan Approval(各コードプランを承認用に表示すること)がオフで出荷される。`/aidlc --plan-approval on` でオンにできる。", _F + "JA-174"),
    # JA-178: the CHANGELOG does say enterprise is not off for Guard Policy and Collaborators
    ("aidlc-release-v2.11.0", "The CHANGELOG does not state the Plan Approval and Collaborators defaults of the `enterprise` scope. It names `enterprise` only as the exception.",
     "The CHANGELOG says Guard Policy and Collaborators are `off` on every shipped scope except `enterprise`, so `enterprise` is not `off` for them, but it does not give the value. It does not state the Plan Approval default of `enterprise` either.", _F + "JA-178"),
    ("aidlc-release-v2.11.0", "CHANGELOG は `enterprise` スコープの Plan Approval と Collaborators の既定値を述べていない。`enterprise` は例外として挙げられているだけである。",
     "CHANGELOG は、Guard Policy と Collaborators が `enterprise` を除く同梱スコープで `off` だと述べているため、`enterprise` ではこれらは `off` ではないが、その値は書かれていない。`enterprise` の Plan Approval の既定値も述べていない。", _F + "JA-178"),
    # EN-034: "other settings" named what is kept, and what follows the new defaults
    ("aidlc-release-v2.11.0", "In-flight intents keep their recorded Guard Policy and other settings, but Plan Approval and Collaborators follow the new scope defaults.",
     "In-flight intents keep their recorded Guard Policy, sensors, learnings and summary confirmation. Plan Approval and Collaborators were never recorded, so they follow the new scope defaults: outside `enterprise`, the remaining stages run with the lead agent only unless `/aidlc --collaborators on` is typed.", _F + "EN-034"),
    ("aidlc-release-v2.11.0", "進行中の intent は記録済みの Guard Policy などの設定を保つが、Plan Approval と Collaborators は新しいスコープの既定に従う。",
     "進行中の intent は、記録済みの Guard Policy、センサー、学び、要約確認を保つ。Plan Approval と Collaborators は記録されていなかったため、新しいスコープの既定に従う。`enterprise` 以外では、`/aidlc --collaborators on` を入力しない限り、残りのステージはリードエージェントだけで実行される。", _F + "EN-034"),
    # JA-299 / EN-070: the approval stays the person's decision; strict teams are not affected
    ("aidlc-release-v2.12.0", "and \"approve it as it is\" is accepted, unless your team locked Guard Policy to strict.",
     "and \"approve it as it is\" is accepted when you give that answer. The approval stays your decision. If your team locked Guard Policy to strict, that answer is not accepted.", _F + "JA-299"),
    ("aidlc-release-v2.12.0", "「そのまま承認する」が通る。ただしチームが Guard Policy を strict に固定している場合を除く。",
     "利用者が「そのまま承認する」と答えれば承認が通る。承認は利用者自身の判断のままである。チームが Guard Policy を strict に固定している場合は、この答えは通らない。", _F + "JA-299"),
    # JA-303: what the two options do
    ("aidlc-release-v2.12.0", "`--merge-main` (offered once when main changed one of the Unit's own files), `--replace` (replace the branch pushed earlier)",
     "`--merge-main` (brings main in; offered once when main changed one of the Unit's own files), `--replace` (replace the branch pushed earlier, so what was pushed before is overwritten)", _F + "JA-303"),
    ("aidlc-release-v2.12.0", "`--merge-main`（main が Unit 自身のファイルを変更したときに一度提案される）、`--replace`（先に push したブランチを置き換える）",
     "`--merge-main`（main を取り込む。main が Unit 自身のファイルを変更したときに一度提案される）、`--replace`（先に push したブランチを置き換えるため、以前 push した内容は上書きされる）", _F + "JA-303"),
    # JA-276: "mode setting" is not a CHANGELOG term
    ("aidlc-release-v2.11.5", "プラン質問への返答とモード設定の扱いが修正され",
     "プラン質問への返答と、依頼と一緒に入力した設定(depth、レビュー水準、Guard Policy)の扱いが修正され", _F + "JA-276"),
    # EN-136: root is refused by default
    ("aidlc-release-v2.11.1", "In a container or CI job where root is the only user, pass `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) to `install.sh` or `aidlc uninstall`.",
     "In a container or CI job where root is the only user, pass `--allow-root` (or `AIDLC_ALLOW_ROOT=1`) to `install.sh` or `aidlc uninstall`. Use it only there: AI-DLC refuses root by default and under `sudo`.", _F + "EN-136"),
    ("aidlc-release-v2.11.1", "root が唯一のユーザーであるコンテナや CI ジョブで `install.sh` または `aidlc uninstall` を実行する場合は、`--allow-root`(または `AIDLC_ALLOW_ROOT=1`)を付ける。",
     "root が唯一のユーザーであるコンテナや CI ジョブで `install.sh` または `aidlc uninstall` を実行する場合は、`--allow-root`(または `AIDLC_ALLOW_ROOT=1`)を付ける。使うのはその場合だけにする。AI-DLC は既定で、また `sudo` の下で root を拒否する。", _F + "EN-136"),
    # EN-149: the CHANGELOG says the command is named and not run, it does not say the job stops
    ("aidlc-release-v2.11.3", "would stop at that command, because an AWS build job is the same kind of CI job.",
     "would not run that install, because an AWS build job is the same kind of CI job. AI-DLC names the command instead, so later steps that need the tool may fail.", _F + "EN-149"),
    ("aidlc-release-v2.11.3", "そのコマンドで止まります。",
     "そのインストールは実行されず、コマンドが示されるだけになります。そのツールを必要とする後続の手順は失敗する可能性があります。", _F + "EN-149"),
    # EN-052: the AWS association of the infra plan is an assumption
    ("aidlc-release-v2.11.4", "A CI job or script that drives AI-DLC's `infra` plan for AWS infrastructure code will see 15 stages instead of 13 and an extra code plan approval before IaC is written, so an unattended job may stop at that gate.",
     "A CI job or script that runs AI-DLC's `infra` plan unattended will see 15 stages instead of 13 and a code plan approval before any Terraform or CDK is written, so the job may stop at that approval. This concerns an AWS pipeline only if the Terraform or CDK it generates targets AWS, which the CHANGELOG does not say.", _F + "EN-052"),
    ("aidlc-release-v2.11.4", "AWS のインフラコードのために AI-DLC の `infra` プランを動かす CI ジョブやスクリプトは、13 ステージではなく 15 ステージと、IaC が書かれる前の追加の code plan の承認に遭遇するため、無人ジョブはそのゲートで止まる可能性がある。",
     "AI-DLC の `infra` プランを無人で動かす CI ジョブやスクリプトは、13 ステージではなく 15 ステージと、Terraform や CDK が書かれる前の code plan の承認に遭遇するため、ジョブはその承認で止まる可能性がある。AWS のパイプラインに関係するのは、生成される Terraform や CDK が AWS を対象とする場合だけで、それは CHANGELOG に書かれていない。", _F + "EN-052"),
    ("aidlc-release-v2.11.4", "For AWS infrastructure code, an unattended CI job on the `infra` plan may stop at the new code plan approval.",
     "An unattended CI job on the `infra` plan may stop at the new code plan approval. Whether this concerns an AWS pipeline depends on what the generated Terraform or CDK targets.", _F + "EN-052"),
    ("aidlc-release-v2.11.4", "AWS のインフラコードでは、`infra` プランの無人 CI ジョブが新しい code plan の承認で止まる可能性がある。",
     "`infra` プランの無人 CI ジョブは、新しい code plan の承認で止まる可能性がある。AWS のパイプラインに関係するかどうかは、生成される Terraform や CDK が何を対象とするかによる。", _F + "EN-052"),
    # EN-081: the umask failure is generic to any CI
    ("aidlc-release-v2.8.1", "If an AWS development pipeline or build environment runs `aidlc update`,",
     "If a CI job or build environment (including one used for AWS development) runs `aidlc update`,", _F + "EN-081"),
    ("aidlc-release-v2.8.1", "AWS開発のパイプラインやビルド環境が `aidlc update` を実行している場合、",
     "CI ジョブやビルド環境(AWS 開発で使うものを含む)が `aidlc update` を実行している場合、", _F + "EN-081"),
    # EN-133 / JA-182: the infra scope is not AWS specific
    ("aidlc-release-v2.11.0", "Teams that use the `infra` scope for AWS infrastructure work may see",
     "Teams that use the `infra` scope for infrastructure work (including work on AWS) may see", _F + "EN-133"),
    ("aidlc-release-v2.11.0", "AWS のインフラ作業に `infra` スコープを使うチームでは、",
     "`infra` スコープをインフラ作業(AWS 上の作業を含む)に使うチームでは、", _F + "EN-133"),
    # JA-150: the CI Pipeline and Operation stages and change-control are not AWS specific
    ("aidlc-release-v2.9.0", "Teams that relied on the CI Pipeline and Operation stages of the default Classic flow for AWS delivery may be affected,",
     "Teams that relied on the CI Pipeline and Operation stages of the default Classic flow (including for AWS delivery) may be affected,", _F + "JA-150"),
    ("aidlc-release-v2.9.0", "AWS 向けのデリバリーで Classic 標準フローの CI Pipeline と Operation ステージを使っていたチームは、",
     "Classic 標準フローの CI Pipeline と Operation ステージを(AWS 向けのデリバリーを含め)使っていたチームは、", _F + "JA-150"),
    ("aidlc-release-v2.9.0", "Scripts that automate AWS deployment or operations and call `aidlc-utility.ts change-control` may stop working after the update.",
     "Scripts that call `aidlc-utility.ts change-control`, including scripts that automate AWS deployment or operations, may stop working after the update.", _F + "JA-150"),
    ("aidlc-release-v2.9.0", "AWS のデプロイや運用を自動化し、`aidlc-utility.ts change-control` を呼ぶスクリプトは、更新後に動かなくなる可能性があります。",
     "`aidlc-utility.ts change-control` を呼ぶスクリプトは(AWS のデプロイや運用を自動化するものを含め)、更新後に動かなくなる可能性があります。", _F + "JA-150"),
    # JA-086: unsupported effect claim removed, AWS wording widened
    ("aidlc-tag-v2.1.7", " This may reduce per-run improvisation and make runs easier to reproduce.", "", _F + "JA-086"),
    ("aidlc-tag-v2.1.7", "実行ごとの場当たり的な対応が減り、再現しやすくなる可能性がある。", "", _F + "JA-086"),
    ("aidlc-tag-v2.1.7", "If you use AI-DLC for AWS infrastructure or delivery pipelines,",
     "If you use AI-DLC for infrastructure or delivery pipelines (including AWS ones),", _F + "JA-086"),
    ("aidlc-tag-v2.1.7", "AWS 上のインフラや配信パイプラインを AI-DLC で進める場合、",
     "インフラや配信パイプライン(AWS 向けを含む)を AI-DLC で進める場合、", _F + "JA-086"),
    # JA-111: the variable is an AI-DLC setting
    ("aidlc-tag-v2.6.18", "Pinning the scope explicitly may keep results consistent.",
     "Pinning the scope explicitly may keep results consistent. `AWS_AIDLC_DEFAULT_SCOPE` sets AI-DLC's default scope; the CHANGELOG does not tie it to AWS CLI or SDK settings.", _F + "JA-111"),
    ("aidlc-tag-v2.6.18", "スコープを明示して固定すると、結果の一貫性を保てる可能性がある。",
     "スコープを明示して固定すると、結果の一貫性を保てる可能性がある。`AWS_AIDLC_DEFAULT_SCOPE` は AI-DLC の既定スコープを決める設定で、CHANGELOG はこれを AWS CLI や SDK の設定とは結び付けていない。", _F + "JA-111"),
    # JA-073: a change to the shipped Claude Code settings, not to Bedrock
    ("aidlc-tag-v2.1.5", "The changed ANTHROPIC_DEFAULT_*_MODEL values are Bedrock model ID pins.",
     "The changed ANTHROPIC_DEFAULT_*_MODEL values are Bedrock model ID pins. This is a change to the Claude Code settings that AI-DLC ships, not a change to the Bedrock service itself.", _F + "JA-073"),
    ("aidlc-tag-v2.1.5", "変更された ANTHROPIC_DEFAULT_*_MODEL の値は Bedrock のモデルID固定です。",
     "変更された ANTHROPIC_DEFAULT_*_MODEL の値は Bedrock のモデルID固定です。これは AI-DLC が同梱する Claude Code の設定の変更であり、Bedrock サービス自体の変更ではありません。", _F + "JA-073"),
    # EN-138: three separate changes, not one script broken three ways
    ("aidlc-release-v2.11.1", "検証の失敗(終了コード 1)、インストール名、カタログのパスの三点で壊れる可能性がある。",
     "検証の失敗(終了コード 1)、インストール名、カタログのパスという最大三つの別々の変更の影響を受ける可能性がある。どれに当たるかはスクリプトによる。", _F + "EN-138"),
    # JA-037 / JA-106 / JA-192: English terms in Japanese sentences
    ("aidlc-release-v1.0.1", "Platform-Specific Setup の索引に OpenAI Codex の項目が加わりました",
     "プラットフォーム別セットアップ(Platform-Specific Setup)の索引に OpenAI Codex の項目が加わりました", _F + "JA-037"),
    ("aidlc-tag-v2.6.18", "収束した swarm の決済は再開後にレビューを繰り返さず、モジュールは上限付きの stale-receipt 復旧を維持する。",
     "収束した swarm の確定処理(settlement)は再開後にレビューを繰り返さず、モジュールは古くなった受領記録(stale receipt)からの、回数に上限のある復旧を維持する。", _F + "JA-106"),
    ("aidlc-release-v2.11.1", "(自律 Construction、presence check off、無人実行)",
     "(自律 Construction、人の在席チェック(presence check)がオフの場合、無人実行)", _F + "JA-192"),
    # JA-173: -Yes accepts the installer's warning
    ("aidlc-release-v2.11.0", "Automation that runs the Windows install without a person may need to pass `-Yes` and stop relying on `AIDLC_ALLOW_ADMIN_INSTALL`.",
     "Automation that runs the Windows install without a person may need to pass `-Yes` and stop relying on `AIDLC_ALLOW_ADMIN_INSTALL`. `-Yes` accepts the warning that the installer shows in a \"Run as administrator\" window. If you can, run the installer without administrator rights.", _F + "JA-173"),
    ("aidlc-release-v2.11.0", "人手を介さずに Windows のインストールを実行する自動化では、`-Yes` を渡し、`AIDLC_ALLOW_ADMIN_INSTALL` に頼るのをやめる必要があるかもしれない。",
     "人手を介さずに Windows のインストールを実行する自動化では、`-Yes` を渡し、`AIDLC_ALLOW_ADMIN_INSTALL` に頼るのをやめる必要があるかもしれない。`-Yes` は、「管理者として実行」ウィンドウでインストーラーが出す警告を承諾する指定である。可能なら、管理者権限を使わずにインストーラーを実行する。", _F + "JA-173"),
    # JA-176: what runs out is not stated
    ("aidlc-release-v2.11.0", "an exhausted question box never answers on the person's behalf",
     "an exhausted question box (the CHANGELOG does not say what runs out) never answers on the person's behalf", _F + "JA-176"),
    ("aidlc-release-v2.11.0", "尽きた質問ボックスが利用者に代わって回答することはなく",
     "使い切られた質問ボックス(何が尽きるかは CHANGELOG に書かれていない)が利用者に代わって回答することはなく", _F + "JA-176"),
    # JA-234: the switch does not take effect while the variable is set
    ("aidlc-release-v2.11.3", "start the editor or CLI without that variable for the switch to take effect.",
     "turning the check off does not take effect while that variable is set. Start the editor or CLI without that variable for the switch to take effect.", _F + "JA-234"),
    ("aidlc-release-v2.11.3", "設定されている場合は、スイッチを有効にするために、その変数なしでエディターや CLI を起動します。",
     "設定されている場合は、その変数が設定されている間、チェックを無効にした操作は実際には効きません。操作を効かせるために、その変数なしでエディターや CLI を起動します。", _F + "JA-234"),
    # JA-236: until the first AI-DLC step the second chat is not checked
    ("aidlc-release-v2.11.3", "only from its first AI-DLC step there.",
     "only from its first AI-DLC step there, so until then a write it makes is not held by them either; `/aidlc` in it still carries the work on.", _F + "JA-236"),
    ("aidlc-release-v2.11.3", "そこでの最初の AI-DLC ステップからのみ、作業のチェック（コード計画、レビューフリーズ）の対象になります。",
     "そこでの最初の AI-DLC ステップからのみ、作業のチェック（コード計画、レビューフリーズ）の対象になります。それまでは、そのチャットが行う書き込みもこれらのチェックの対象になりません。そのチャットで `/aidlc` を実行すれば、作業は引き続き進みます。", _F + "JA-236"),
    # JA-268: Trust all trusts every hook of the project
    ("aidlc-release-v2.11.5", "choose Trust all and continue when it asks about hooks\") in place of a `/hooks` step with nothing to trust.",
     "choose Trust all and continue when it asks about hooks\") in place of a `/hooks` step with nothing to trust. Trust all trusts every hook of the project, and a hook can run commands, so choose it only for a project you control (this caution is the analysis's, not the CHANGELOG's).", _F + "JA-268"),
    ("aidlc-release-v2.11.5", "信頼対象のない `/hooks` ステップは出ません。",
     "信頼対象のない `/hooks` ステップは出ません。Trust all はプロジェクトのすべてのフックを信頼する選択で、フックはコマンドを実行できるため、自分が管理するプロジェクトでだけ選んでください(この注意は CHANGELOG ではなくこの分析のものです)。", _F + "JA-268"),
    # JA-213: the page said "only"; the CHANGELOG states four conditions and does not say other runs never exit 4
    ("aidlc-release-v2.11.2", "The exit 4 applies only to a copied project's own `config` with no `--from`,",
     "The CHANGELOG states the exit 4 for a copied project's own `config` with no `--from`,", _F + "JA-213"),
    ("aidlc-release-v2.11.2", "when run without a terminal.",
     "when run without a terminal. It does not say whether other runs exit 4.", _F + "JA-213"),
    ("aidlc-release-v2.11.2", "終了コード 4 になるのは、`--from` なしのコピー済みプロジェクト自身の `config` を、",
     "CHANGELOG が終了コード 4 を述べているのは、`--from` なしのコピー済みプロジェクト自身の `config` を、", _F + "JA-213"),
    ("aidlc-release-v2.11.2", "端末なしで実行した場合に限られます。",
     "端末なしで実行した場合です。他の実行が終了コード 4 になるかどうかは書かれていません。", _F + "JA-213"),
    # JA-201: it is the teammate's clone that gets the warning
    ("aidlc-release-v2.11.2", "so a teammate does not inherit it and gets one warning that names `aidlc config providers`.",
     "so a teammate never inherits it, and a teammate's clone gets one warning that names `aidlc config providers`.", _F + "JA-201"),
    ("aidlc-release-v2.11.2", "チームメイトが引き継ぐことはなく、`aidlc config providers` を示す警告が 1 回出ます。",
     "チームメイトが引き継ぐことはなく、チームメイトのクローンでは `aidlc config providers` を示す警告が 1 回出ます。", _F + "JA-201"),
    # JA-206: the trust entry left on an older hook version read as trusted while another project's entry was current
    ("aidlc-release-v2.11.2", "on Linux and macOS a trust entry left on an older hook version now gets the usual trust step.",
     "on Linux and macOS a project's trust entry left on an older hook version, which used to read as trusted while another project's entry was current, now gets the usual trust step.", _F + "JA-206"),
    ("aidlc-release-v2.11.2", "Linux と macOS では古いフックバージョンのまま残った信頼エントリに通常の信頼ステップが適用されます。",
     "Linux と macOS では、プロジェクトの信頼エントリが古いフックバージョンのまま残っていて、別のプロジェクトの信頼エントリが最新のあいだは信頼済みと読まれていた場合に、通常の信頼ステップが適用されます。", _F + "JA-206"),
]

CLAIM_EDITS_F4 = []

_SC = "CHANGED_IN_VERSION"
# (update id, claim, finding). The claim id without its number names the section.
ADD_CLAIMS_F4 = [
    # JA-132: the 2.11.3 section of the same CHANGELOG reports the Bun decoder issue that a pinned 2.8.1 build has
    ("aidlc-release-v2.8.1", {
        "claim_id": "security-considerations-3", "kind": "INFERENCE", "evidence_refs": [],
        "text": {"en": "This page describes the 2.8.1 release. Newer releases exist. The 2.11.3 section of the same CHANGELOG says that a native `aidlc` 2.11.2 or earlier has the Bun Brotli decoder with CVE-2026-111497 built in, which CISA lists as exploited in the wild, and that `aidlc update` replaces it. Installing 2.8.1 by version therefore gives a build of that kind, so prefer `aidlc update` without a version.",
                 "ja": "このページは 2.8.1 リリースについて書いている。新しいリリースがある。同じ CHANGELOG の 2.11.3 の節は、ネイティブ `aidlc` の 2.11.2 以前には、CISA が悪用を確認済みとして挙げている CVE-2026-111497(Bun の Brotli デコーダー)が組み込まれており、`aidlc update` で置き換えられると述べている。したがって 2.8.1 を指定してインストールすると、この種のビルドが入るため、バージョンを指定せずに `aidlc update` を使うのがよい。"},
        "basis": "The 2.11.3 section of the CHANGELOG, which this page does not analyze (see the article of that release), states the decoder issue and the fix by `aidlc update`. That a pinned 2.8.1 install is such a build, and that an update without a version is preferable, is the reasoning of this analysis. It was not tested.",
        "basis_i18n": {"en": "The 2.11.3 section of the CHANGELOG, which this page does not analyze (see the article of that release), states the decoder issue and the fix by `aidlc update`. That a pinned 2.8.1 install is such a build, and that an update without a version is preferable, is the reasoning of this analysis. It was not tested.",
                       "ja": "CHANGELOG の 2.11.3 の節(このページは分析していない。そのリリースの記事を参照)が、デコーダーの問題と `aidlc update` による修正を述べている。2.8.1 を指定したインストールがそのようなビルドであり、バージョンを指定しない更新が望ましいというのは、この分析の推論である。動作は検証していない。"},
    }, _F + "JA-132"),
    # JA-195: the CHANGELOG puts the Bedrock environment into the shared, committed settings file
    ("aidlc-release-v2.11.2", {
        "claim_id": "how-to-use-13", "kind": "INFERENCE", "evidence_refs": ["r89"],
        "text": {"en": "Do not put access keys or other secrets into the shared, committed `settings.json` when you move a CI job's Bedrock environment there. Provide them to the job the way your CI provides secrets.",
                 "ja": "CI ジョブの Bedrock 環境設定をコミットされる共有の `settings.json` に移すときは、アクセスキーなどの秘密情報をそこに書かない。秘密情報は、利用中の CI が秘密情報を渡す方法でジョブに渡す。"},
        "basis": "The CHANGELOG says the CI job sets that environment in the shared `settings.json` itself. It does not say what the environment contains or warn about secrets. The caution is the reasoning of this analysis, because a committed file is visible to everyone who can read the repository.",
        "basis_i18n": {"en": "The CHANGELOG says the CI job sets that environment in the shared `settings.json` itself. It does not say what the environment contains or warn about secrets. The caution is the reasoning of this analysis, because a committed file is visible to everyone who can read the repository.",
                       "ja": "CHANGELOG は、CI ジョブがその環境設定を共有の `settings.json` 自体に書くと述べている。環境設定の中身も、秘密情報への注意も書かれていない。この注意は、コミットされたファイルがリポジトリを読める全員に見えることからの、この分析の推論である。"},
    }, _F + "JA-195"),
    # JA-186: the CHANGELOG gives no reason for the root refusal
    ("aidlc-release-v2.11.1", {
        "claim_id": "unknowns-6", "kind": "UNKNOWN", "evidence_refs": [], "checked_sources": ["changelog"],
        "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES",
        "text": {"en": "The CHANGELOG does not say why root is refused by default or what risk `--allow-root` accepts, so a reader cannot judge from it whether to use the opt-in outside a root-only container or CI job.",
                 "ja": "root がなぜ既定で拒否されるのか、`--allow-root` がどんなリスクを受け入れるのかは CHANGELOG に書かれていないため、root しか使えないコンテナや CI ジョブ以外でこのオプトインを使ってよいかは、そこからは判断できない。"},
    }, _F + "JA-186"),
    # JA-288: the CHANGELOG states the condition by what AI-DLC can keep; whether non-Latin names pass is not stated
    ("aidlc-release-v2.12.0", {
        "claim_id": "unknowns-4", "kind": "UNKNOWN", "evidence_refs": [], "checked_sources": ["changelog"],
        "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES",
        "text": {"en": "The CHANGELOG refuses a space name with no letter or digit that AI-DLC can keep, and says an accented letter becomes its base letter. It does not say whether a name made only of letters without a Latin base letter, for example Japanese, has a letter AI-DLC can keep. Check this before a script creates such a space.",
                 "ja": "CHANGELOG は、AI-DLC が残せる文字や数字が 1 つもない space 名を拒否し、アクセント付き文字は基底の文字になると述べている。日本語のように、ラテン文字の基底がない文字だけの名前に、AI-DLC が残せる文字があるかどうかは書かれていない。スクリプトでそのような space を作る前に確認すること。"},
    }, _F + "JA-288"),
    # JA-121: the whole-tree replacement can overwrite local edits; the CHANGELOG gives no backup instruction
    ("aidlc-release-v2.7.0", {
        "claim_id": "how-to-use-13", "kind": "INFERENCE", "evidence_refs": ["r1"],
        "text": {"en": "Replacing the complete `dist/<harness>/` tree can overwrite files you changed inside it. If you edited files there, keep a copy first.",
                 "ja": "`dist/<harness>/` ツリー全体を置き換えると、その中で自分が変更したファイルが上書きされる可能性がある。そこでファイルを編集している場合は、先にコピーを取っておく。"},
        "basis": "The CHANGELOG says to replace the complete tree in one operation. It does not say what happens to files a user edited in it and gives no backup instruction. The caution is the reasoning of this analysis.",
        "basis_i18n": {"en": "The CHANGELOG says to replace the complete tree in one operation. It does not say what happens to files a user edited in it and gives no backup instruction. The caution is the reasoning of this analysis.",
                       "ja": "CHANGELOG は、ツリー全体を一回の操作で置き換えるよう述べている。利用者が編集したファイルがどうなるかは書かれておらず、バックアップの指示もない。この注意はこの分析の推論である。"},
    }, _F + "JA-121"),
]

# (regex, replacement, finding). Applied to every displayed string of every record, after the literal fixes.
REGEX_FIXES_F4 = [
    # EN-138: three separate changes, not one script broken three ways (the approved text says "catalogue", a later regex says "catalog")
    (re.compile(r"may break in three ways: a validation failure \(exit 1\), the install name, and the catalog(?:ue)? path\."),
     "may be affected by up to three separate changes: a validation failure (exit 1), the install name, and the catalog path. Which of them applies depends on the script.", _F + "EN-138"),
    # JA-195: the Quick Summary sentence reaches this form only after a later regex quotes the answer
    (re.compile(r"その環境を共有の `settings.json` 自体に設定して「?keep current」?と答える"),
     "同じ Bedrock の環境設定を共有の `settings.json` 自体に書き、「keep current」(現在の設定を維持)と答える(どの質問への答えかは CHANGELOG の行に書かれていない)", _F + "JA-195"),
    (re.compile(r"「Several teams or people」を選んだ後、各 Unit の最後の承認は、(?:あなた|利用者)が求めたときだけ記録される。"),
     "「Several teams or people」を選んだ後、各 Unit の最後に 1 回だけ承認する方式(ボードの「Approve once at the end of each Unit」)は、利用者が自分で選んだときだけ記録される。選ぶ方法は、ボードで選ぶか、選択と一緒に伝えるかである。以前は、利用者に尋ねる前にエージェントがこの方式を記録でき、その記録には利用者が選んだと残っていた。", _F + "JA-287"),
]
