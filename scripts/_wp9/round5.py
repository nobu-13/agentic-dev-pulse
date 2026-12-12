"""Phase 1.1 independent review round 5: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py to round4.py. Each entry is a literal replacement of a sentence the round 5 reviewers flagged. The replacement restates
claims of the same record or the CHANGELOG sentence the record already cites, or says what the pinned CHANGELOG file holds outside the analyzed range
(line numbers checked against the pinned file). Machine drafted, NOT human verified. A reader must approve. Finding ids start with "R5 " so the manifest can
tell the rounds apart. Round 1 code merges these lists (see the end of round1.py).
"""
import re

_EN, _JA = "R5 EN ", "R5 JA "

# (update id, old, new, finding). Applied in this order to every displayed string of the record, after the round 1 to 4 fixes.
TEXT_FIXES_R5 = [
    # JA C-M1 / EN O5: the confirmation that was removed and the Windows administrator install that was loosened belong in the summary (key point and Security are added below)
    ("aidlc-release-v2.11.0", "Three changes break scripts. Outside `enterprise`,",
     "Three changes break scripts. At a terminal, `aidlc uninstall` and `aidlc system versions prune` no longer ask `[y/N]` before they remove anything, and on Windows `install.ps1` in a \"Run as administrator\" window under UAC now warns and asks instead of refusing. Outside `enterprise`,", _JA + "C-M1"),
    ("aidlc-release-v2.11.0", "スクリプトを壊す変更が みっつある。`enterprise` 以外では、",
     "スクリプトを壊す変更が3つある。端末では、`aidlc uninstall` と `aidlc system versions prune` は削除の前に `[y/N]` の確認をしなくなり、Windows の `install.ps1` は UAC 下の「管理者として実行」ウィンドウで、拒否する代わりに警告して確認するようになった。`enterprise` 以外では、", _JA + "C-M1"),
    # JA C-M2: what the reader is told to do with repos.json
    ("aidlc-release-v2.12.0", "add a `url` and read `aidlc/repos.json`.",
     "add a `url` to each repo that needs cloning (in `aidlc/repos.local.json` for your own copy), and change scripts that read `./repos.json` to read `aidlc/repos.json`.", _JA + "C-M2"),
    ("aidlc-release-v2.12.0", "`url` を追加し、`aidlc/repos.json` を読むこと。",
     "clone が必要な各リポジトリに `url` を追加し(自分のコピーだけなら `aidlc/repos.local.json`)、`./repos.json` を読むスクリプトは `aidlc/repos.json` を読むように変更すること。", _JA + "C-M2"),
    # EN C2: the pinned file's own 2.7.2 section describes the provenance and verification steps; only the 2.8.0 section was analyzed
    ("aidlc-release-v2.8.0", "The concrete provenance and verification steps are not described in the CHANGELOG and cannot be determined here.",
     "The 2.8.0 section does not describe the concrete provenance and verification steps. The 2.7.2 section of the same pinned CHANGELOG (lines 13 to 20) does: tag binding, rejection of a tag that does not match `AIDLC_VERSION`, and attestation verification with the optional GitHub CLI. This analysis did not read that section.", _EN + "C2"),
    ("aidlc-release-v2.8.0", "来歴と検証の具体的な手順はCHANGELOGに記載がなく、ここでは判断できない。",
     "2.8.0 のセクションには、来歴と検証の具体的な手順の記載がない。同じ固定 CHANGELOG の 2.7.2 のセクション(13〜20 行目)には、タグへの結び付け、`AIDLC_VERSION` と一致しないタグの拒否、任意の GitHub CLI によるアテステーション検証が書かれている。この分析はそのセクションを読んでいない。", _EN + "C2"),
    ("aidlc-release-v2.8.0", "The CHANGELOG lines do not describe the concrete provenance and verification steps (signature method, verification command, failure behavior). The section also gives no security assessment of this release.",
     "The 2.8.0 section does not describe the concrete provenance and verification steps. The 2.7.2 section of the same pinned CHANGELOG (lines 13 to 20) describes tag binding, rejection of a tag that does not match `AIDLC_VERSION`, and attestation verification with the optional GitHub CLI, but it names no verification command and no signature method. This analysis did not read that section, and no section gives a security assessment of this release.", _EN + "C2"),
    ("aidlc-release-v2.8.0", "来歴と検証の具体的な手順(署名方式、検証コマンド、失敗時の挙動)は、CHANGELOGの該当行に記載がない。このセクションにはこのリリースに対するセキュリティ上の評価もない。",
     "2.8.0 のセクションには、来歴と検証の具体的な手順の記載がない。同じ固定 CHANGELOG の 2.7.2 のセクション(13〜20 行目)には、タグへの結び付け、`AIDLC_VERSION` と一致しないタグの拒否、任意の GitHub CLI によるアテステーション検証が書かれているが、検証コマンドや署名方式の名前はない。この分析はそのセクションを読んでおらず、このリリースに対するセキュリティ上の評価はどのセクションにもない。", _EN + "C2"),
    # EN C3 / JA C-L10: reviewers are disabled in express; the label must not say "no action"
    ("aidlc-tag-v2.6.18", "The new `express` scope is a lightweight route with reviewers, Unit DAGs, skeleton ceremony and swarm dispatch disabled, and it uses stage-level artifacts.",
     "The new `express` scope is a lightweight route. In it, reviewers, Unit DAGs, skeleton ceremony and swarm dispatch are disabled, and it uses stage-level artifacts.", _EN + "C3"),
    ("aidlc-tag-v2.6.18", "新しい `express` スコープは軽量な経路で、レビュアー、Unit DAG、skeleton ceremony、swarm dispatch は無効、成果物はステージ単位になる。",
     "新しい `express` スコープは軽量な経路である。この経路では、レビュアー、Unit DAG、skeleton ceremony、swarm dispatch は無効になり、成果物はステージ単位になる。", _EN + "C3"),
    # JA C-L1: the 2.8.1 sentence is about Copilot and Cursor projects only
    ("aidlc-release-v2.8.1", "Projects configured by 2.8.0 work once the binary is updated.", "Copilot and Cursor projects configured by 2.8.0 work once the binary is updated.", _JA + "C-L1"),
    ("aidlc-release-v2.8.1", "2.8.0 で設定したプロジェクトは、バイナリを更新すれば動作します。", "2.8.0 で設定した Copilot と Cursor のプロジェクトは、バイナリを更新すれば動作します。", _JA + "C-L1"),
    # EN K1 / JA: the warning that these two switches are for dry runs, not for a real run, is back in the key point and the later claim
    ("aidlc-tag-v2.1.3", "The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` as ways to skip the artifact guard in automated dry runs.",
     "The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` for automated dry runs. Both skip the artifact guard, so they are not for a real run.", _EN + "K1"),
    ("aidlc-tag-v2.1.3", "CHANGELOG は、自動ドライランで成果物ガードを省略する手段として `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。",
     "CHANGELOG は、自動ドライラン向けとして `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。どちらも成果物ガードを省略するため、実際の実行には使わない。", _EN + "K1"),
    ("aidlc-tag-v2.1.3", "Both skip the artifact guard.", "Both skip the artifact guard, so they are not for a real run.", _EN + "K1"),
    ("aidlc-tag-v2.1.3", "どちらも成果物ガードを省略する。", "どちらも成果物ガードを省略するため、実際の実行には使わない。", _EN + "K1"),
    # EN C9: the cap is 2; the CHANGELOG also says a chatting human is released after one nudge. Say both, once.
    ("aidlc-tag-v2.1.3", "now allows at most 2 nudges when no progress is made, down from 8,",
     "now has a no-progress cap of 2, down from 8 (the CHANGELOG says a chatting or pausing human is released after one nudge),", _EN + "C9"),
    ("aidlc-tag-v2.1.3", "進捗のないときに促せる回数の上限が 8 から 2 に下がり、",
     "進捗のないときの上限が 8 から 2 に下がり(CHANGELOG は、会話中または一時停止中の人間は1回の促しで解放されるとしている)、", _EN + "C9"),
    # EN C13: the CHANGELOG scopes Bolt branches, refs and worktrees by intent
    ("aidlc-release-v2.10.0", "and Bolts are scoped per intent.", "and Bolt branches, refs and worktrees are scoped by intent.", _EN + "C13"),
    ("aidlc-release-v2.10.0", "Bolt は intent 単位で分離されます。", "Bolt のブランチ、ref、ワークツリーは intent 単位で分離されます。", _EN + "C13"),
    # EN C7 / JA C-L5: internal claim ids and field names are not reader text
    ("aidlc-release-v2.8.0", "(condition in applicability-2)", "(the condition is in the \"Who this applies to\" section)", _EN + "C7"),
    ("aidlc-release-v2.8.0", "(条件はapplicability-2)", "(条件は「対象となる人」の項にある)", _EN + "C7"),
    ("aidlc-tag-v2.2.0", "(see applicability-4 for who is affected)", "(the \"Who this applies to\" section says who is affected)", _EN + "C7"),
    ("aidlc-tag-v2.2.0", "(対象者は applicability-4 を参照)", "(対象者は「対象となる人」の項を参照)", _EN + "C7"),
    ("aidlc-tag-v2.1.7", "(see specific-changes-1)", "(see the first item under \"Specific changes\")", _EN + "C7"),
    ("aidlc-tag-v2.1.7", "(specific-changes-1 を参照)", "(「具体的な変更」の 1 件目を参照)", _EN + "C7"),
    ("aidlc-release-v2.11.1", "(the three changes are in specific_changes)", "(the three changes are listed under \"Specific changes\")", _EN + "C7"),
    ("aidlc-release-v2.11.1", "(個別の三件は specific_changes を参照)", "(個別の3件は「具体的な変更」を参照)", _EN + "C7"),
    # EN C10: pipeline terms ("bundle", "supplement file") in reader text
    ("aidlc-release-v2.11.3", "Only the CHANGELOG text was read, no supplement file was in the bundle, and nothing was executed.",
     "Only the CHANGELOG text was read, no other source was read, and nothing was executed.", _EN + "C10"),
    ("aidlc-release-v2.11.3", "読んだのは CHANGELOG の本文のみで、バンドルに補足ファイルはなく、何も実行していません。",
     "読んだのは CHANGELOG の本文のみで、ほかの情報源は読んでおらず、何も実行していません。", _EN + "C10"),
    ("aidlc-release-v2.12.0", "The bundle text does not describe", "The CHANGELOG text does not describe", _EN + "C10"),
    ("aidlc-release-v2.12.0", "バンドルのテキストには、", "CHANGELOG の本文には、", _EN + "C10"),
    ("aidlc-tag-v2.1.2", "cannot be confirmed from the bundle.", "cannot be confirmed from the CHANGELOG.", _EN + "C10"),
    ("aidlc-tag-v2.1.2", "バンドルからは確認できない。", "CHANGELOG からは確認できない。", _EN + "C10"),
    # EN C12: loose phrasing
    ("aidlc-release-v0.1.8", "and a restored PR head branch detection with a changed tag creation process.",
     "the restored detection of the PR head branch, and a changed tag creation process in the tag-on-merge workflow.", _EN + "C12"),
    ("aidlc-release-v2.11.3", "and bundles fixes to gates,", "and includes fixes to gates,", _EN + "C12"),
    ("aidlc-release-v2.11.3", "and bundles the user-visible changes merged since 2.11.2.", "and includes the user-visible changes merged since 2.11.2.", _EN + "C12"),
    ("aidlc-release-v2.9.0", "and the new ceremony defaults apply immediately where the CHANGELOG notes it.",
     "and the CHANGELOG says the new ceremony defaults apply immediately \"where noted below\" without listing where, so this analysis does not say which ones.", _EN + "C12"),
    ("aidlc-release-v2.9.0", "新しい ceremony の既定値は CHANGELOG が記す箇所で直ちに適用されます。",
     "新しい ceremony の既定値は、CHANGELOG が「以下に記した箇所」で直ちに適用されるとしていますが、箇所の一覧はなく、この分析もどれかは特定していません。", _EN + "C12"),
    # JA C-M6: "NEW starvation" is the CHANGELOG's phrase; say what it is read to mean and that the CHANGELOG does not define it
    ("aidlc-tag-v2.2.0", "It validates strictly against NEW starvation,",
     "It validates strictly against what the CHANGELOG calls \"NEW starvation\" (read here as a required input that the flip newly leaves with no stage that produces it; the CHANGELOG does not define the phrase),", _JA + "C-M6"),
    ("aidlc-tag-v2.2.0", "NEW の入力不足に対して厳格に検証し、",
     "CHANGELOG の言う「NEW starvation」(ここでは、切り替えによって、必須入力を作るステージが新たになくなる状態と読む。CHANGELOG はこの語句を定義していない)がないか厳格に検証し、", _JA + "C-M6"),
    ("aidlc-tag-v2.2.0", "入力が得られない必須入力を強く拒否する", "必須入力を作るステージがなくなった状態(starved)の必須入力を強く拒否する", _JA + "C-M6"),
    # JA C-L6: a tag without a GitHub Release is not "the release"
    ("aidlc-tag-v2.2.0", "このリリースは GA(一般提供)を宣言しない", "このタグのバージョンは GA(一般提供)を宣言しない", _JA + "C-L6"),
    # JA C-L3: "multiple-choice options" are options of a question with choices, not a multi-select
    ("aidlc-release-v1.0.0", "複数選択式の選択肢を空行で区切る", "選択式の質問の選択肢を空行で区切る", _JA + "C-L3"),
    ("aidlc-release-v1.0.0", "複数選択式の選択肢の表示", "選択式の質問の選択肢の表示", _JA + "C-L3"),
    # JA C-M4: the long list of affected scripts is a list of separate cases; the Japanese text separates them with a full-width semicolon so the page shows one case per line
    ("aidlc-release-v2.12.0", '次のようなスクリプトは影響を受ける。2.11 のままのコンピュータや CI ジョブから 2.12 のチーム作業を開く、リモート上の新しいチーム作業で `aidlc unit claim` や `aidlc unit share` を実行する、または `claim/` ブランチを探す、プロジェクトの AI-DLC ファイルが `aidlc config` 実行時にだけ変わると想定する、プロジェクトルートの `repos.json` を読む、または `url` のないリポジトリを持つ `repos.json` を同期する、`aidlc/` 直下の AI-DLC 自身のファイルを読む、`aidlc config` 後のプロジェクトのファイルを確認する、`delete`、文字や数字を含まない名前、Windows のデバイス名で作業や space を作る、AI-DLC プロジェクト外でのプラグイン同期を確認する、`aidlc doctor` の警告数や終了コードを読む、コピーインストールでプロジェクトの `.env` に依存する、リリースのファイルが欠けている、または変更されているときの終了コードを確認する、アクセント付き文字を含む名前の作業のフォルダ名を導出する。',
     '次のようなスクリプトは影響を受ける。2.11 のままのコンピュータや CI ジョブから 2.12 のチーム作業を開く；リモート上の新しいチーム作業で `aidlc unit claim` や `aidlc unit share` を実行する、または `claim/` ブランチを探す；プロジェクトの AI-DLC ファイルが `aidlc config` 実行時にだけ変わると想定する；プロジェクトルートの `repos.json` を読む、または `url` のないリポジトリを持つ `repos.json` を同期する；`aidlc/` 直下の AI-DLC 自身のファイルを読む；`aidlc config` 後のプロジェクトのファイルを確認する；`delete`、文字や数字を含まない名前、Windows のデバイス名で作業や space を作る；AI-DLC プロジェクト外でのプラグイン同期を確認する；`aidlc doctor` の警告数や終了コードを読む；コピーインストールでプロジェクトの `.env` に依存する；リリースのファイルが欠けている、または変更されているときの終了コードを確認する；アクセント付き文字を含む名前の作業のフォルダ名を導出する。', _JA + "C-M4"),
]

# (regex, replacement, finding). Applied to every displayed string of every record.
REGEX_FIXES_R5 = [
    # JA C-M5: "deterministic" is 決定論的, not 決定的 (decisive)
    (re.compile("決定的"), "決定論的", _JA + "C-M5"),
    # JA C-L2: a space between Japanese text and the Latin gloss "Conductor(コンダクター)" (v2.2.0)
    (re.compile("に対してConductor\\(コンダクター\\)が"), "に対して Conductor(コンダクター)が", _JA + "C-L2"),
]

# (update id, index prefix of the Quick Summary item, new action_needed, finding).
ACTION_FIXES_R5 = [
    # Reviewers are disabled in express; the Security section says to check before choosing it. Not "No action needed".
    ("aidlc-tag-v2.6.18", "The new `express` scope is a lightweight route", "RECOMMENDED", _EN + "C3"),
]

# (update id, claim id, {field: new value}, finding). Kind changes and rewritten claims. A `text` or `basis_i18n` value is the whole dict.
CLAIM_EDITS_R5 = [
    # EN C4: an absence reading is an INFERENCE, and the page says compatibility is UNKNOWN
    ("aidlc-release-v1.0.1", "applicability-2", {
        "kind": "INFERENCE",
        "text": {"en": "Neither of the 2 lines describes a change that breaks existing use; both are written as additions. This is a reading of what the two lines say, not a statement that nothing breaks.",
                 "ja": "この 2 件の行には、既存の利用を壊す変更であるという記述はなく、どちらも追加として書かれています。これは 2 件の記述の読み取りであり、何も壊れないという記述ではありません。"},
        "basis": "Two short lines that name no breaking change do not show that nothing breaks. The compatibility section of this page says compatibility cannot be determined from the sources.",
        "basis_i18n": {"en": "Two short lines that name no breaking change do not show that nothing breaks. The compatibility section of this page says compatibility cannot be determined from the sources.",
                       "ja": "破壊的変更を挙げていない短い 2 行だけでは、何も壊れないことは示せません。このページの互換性の項は、互換性が情報源から判断できないとしています。"},
    }, _EN + "C4"),
]

# (update id, claim, finding). The section is the claim id without its number. Appended to the claims and to the section list.
_SC = "CHANGED_IN_VERSION"
ADD_CLAIMS_R5 = [
    ("aidlc-release-v2.11.0", {
        "claim_id": "security-considerations-5", "kind": "FACT", "scope": _SC, "evidence_refs": ["r13"],
        "text": {"en": "At a terminal, `aidlc uninstall` and `aidlc system versions prune` now say what they remove and proceed with no `[y/N]` question. Without a terminal they still need `--yes`.",
                 "ja": "端末では、`aidlc uninstall` と `aidlc system versions prune` は、削除対象を示したうえで `[y/N]` の質問なしに進むようになった。端末がない場合は、引き続き `--yes` が必要である。"},
    }, _JA + "C-M1"),
    ("aidlc-release-v2.11.0", {
        "claim_id": "security-considerations-6", "kind": "FACT", "scope": _SC, "evidence_refs": ["r22", "e25"],
        "text": {"en": "On Windows, `install.ps1` in a \"Run as administrator\" window under UAC now warns and asks instead of refusing. A non-interactive run there stops unless it passes `-Yes`, and `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read.",
                 "ja": "Windows では、UAC 下の「管理者として実行」ウィンドウでの `install.ps1` は、拒否する代わりに警告して確認するようになった。そこでの非対話実行は `-Yes` を渡さない限り停止し、`AIDLC_ALLOW_ADMIN_INSTALL` は読み取られなくなった。"},
    }, _JA + "C-M1"),
    # JA C-L7: the 2.7.0 section only names AIDLC_UNATTENDED=1. What it does is in an older section of the pinned file that was not analyzed.
    ("aidlc-release-v2.7.0", {
        "claim_id": "unknowns-3", "kind": "UNKNOWN", "evidence_refs": [], "checked_sources": ["changelog"],
        "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES",
        "text": {"en": "The analyzed 2.7.0 section names `AIDLC_UNATTENDED=1` but does not say what it does. An older section of the same pinned CHANGELOG (lines 167 to 170) says it withholds human-presence authority, so scheduled prompts cannot satisfy approval and interview gates. This analysis did not read that section.",
                 "ja": "分析した 2.7.0 のセクションは `AIDLC_UNATTENDED=1` を挙げているが、その働きは書いていない。同じ固定 CHANGELOG の古いセクション(167〜170 行目)には、人間の在席の権限を与えないため、定期実行のプロンプトが承認やインタビューのゲートを満たせなくなると書かれている。この分析はそのセクションを読んでいない。"},
    }, _JA + "C-L7"),
]

# (update id, Quick Summary item, finding). Appended after the existing items. claim_ids must exist after ADD_CLAIMS_R5.
ADD_QS_R5 = [
    ("aidlc-release-v2.11.0", {
        "action_needed": "RECOMMENDED", "kind": "FACT", "claim_ids": ["security-considerations-5", "security-considerations-6"],
        "text": {"en": "Two confirmations changed. At a terminal, `aidlc uninstall` and `aidlc system versions prune` no longer ask `[y/N]` before removing, and on Windows `install.ps1` in a \"Run as administrator\" window under UAC warns and asks instead of refusing.",
                 "ja": "確認の仕組みが 2 つ変わった。端末では、`aidlc uninstall` と `aidlc system versions prune` は削除の前に `[y/N]` の確認をしなくなり、Windows の `install.ps1` は UAC 下の「管理者として実行」ウィンドウで、拒否する代わりに警告して確認するようになった。"},
    }, _JA + "C-M1"),
]
