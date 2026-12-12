"""Phase 1.1 independent review round 4: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py to round3.py. Each entry is a literal replacement of a sentence the round 4 reviewers flagged. The replacement restates
claims of the same record or the CHANGELOG sentence the record already cites, or removes a sentence the source does not support. Machine drafted,
NOT human verified. A reader must approve. Finding ids start with "R4 " so the manifest can tell the rounds apart.
Round 1 code merges these lists (see the end of round1.py).
"""
import re

_SEC = "R4 EN S-"

# (update id, old, new, finding). Applied in this order to every displayed string of the record, after the round 1 to 3 fixes.
TEXT_FIXES_R4 = [
    # S-1: pipeline wording that readers should never see (EN S-1). The Japanese basis already says "this analysis".
    ("aidlc-release-v2.7.0", "is the Integration agent's reasoning from both agents' similar inferences, not a statement of the source.",
     "is the reasoning of this analysis, not a statement of the source.", _SEC + "1"),
    ("aidlc-release-v2.7.0", "is a reading of that statement shared by both agents.", "is the interpretation of this analysis.", _SEC + "1"),
    ("aidlc-release-v2.11.0", "is the integration agent's recommendation", "is a recommendation of this analysis", _SEC + "1"),
    # S-2: the Security section must state that autonomous mode skips the remaining stage gates (the claim also gets the evidence ref of line 11)
    ("aidlc-release-v2.7.0", "Codex and Claude Code need explicit hook trust or approval steps.",
     "Codex and Claude Code need explicit hook trust or approval steps. In autonomous mode the remaining stage gates are skipped under the final-batch contract.", _SEC + "2"),
    ("aidlc-release-v2.7.0", "Codex と Claude Code では、明示的なフックの信頼または承認の手順が必要になる。",
     "Codex と Claude Code では、明示的なフックの信頼または承認の手順が必要になる。自律モードは、最終バッチ契約のもとで残りのステージゲートを省略する。", _SEC + "2"),
    # S-3: the re-confirmation applies only to a receipt over a body that already contained the newly excluded divider
    ("aidlc-release-v2.8.2", "A receipt recorded before the fix may need one fresh confirmation after upgrading.",
     "A summary receipt recorded before the fix, over a body that already contained the newly excluded divider, may need one fresh confirmation after upgrading.", _SEC + "3"),
    ("aidlc-release-v2.8.2", "修正前に記録されたレシートは、アップグレード後に再確認が一度必要になる場合がある。",
     "修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートは、アップグレード後に再確認が一度必要になる場合がある。", _SEC + "3"),
    ("aidlc-release-v2.8.2", "One summary re-confirmation may be needed after upgrading, and no other migration is stated.",
     "One summary re-confirmation may be needed after upgrading, only for a receipt recorded before the fix over a body that already contained the newly excluded divider, and no other migration is stated.", _SEC + "3"),
    ("aidlc-release-v2.8.2", "アップグレード後にサマリーの再確認が一度必要になる場合があり、他の移行は記載されていない。",
     "アップグレード後にサマリーの再確認が一度必要になる場合があるのは、修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートに限られ、他の移行は記載されていない。", _SEC + "3"),
    ("aidlc-release-v2.8.2", "Apart from the possible one-time summary re-confirmation, the CHANGELOG",
     "Apart from the possible one-time summary re-confirmation (only for a receipt recorded before the fix over a body that already contained the newly excluded divider), the CHANGELOG", _SEC + "3"),
    ("aidlc-release-v2.8.2", "一度限りのサマリー再確認が必要になる可能性を除き、",
     "一度限りのサマリー再確認が必要になる可能性(修正前に、すでに新たに除外対象となった区切り線を含む本文に対して記録されたサマリーレシートに限る)を除き、", _SEC + "3"),
    # S-14: advice does not belong in a FACT. The FACT keeps the refusal and the message; the advice stays in the INFERENCE (applicability) and the action label.
    ("aidlc-release-v2.8.2", ", and the message directs callers to `unit complete --wave`; a procedure that calls these commands on such a stage needs to use `unit complete --wave` instead.",
     ", and the message directs callers to `unit complete --wave`.", _SEC + "14"),
    ("aidlc-release-v2.8.2", "メッセージは `unit complete --wave` を案内する。そのようなステージでこれらを呼ぶ手順は、`unit complete --wave` を使う必要がある。",
     "メッセージは `unit complete --wave` を案内する。", _SEC + "14"),
    ("aidlc-release-v2.8.2", "Check any automation that calls these commands on such stages.", "Automation that calls these commands on such stages gets this refusal.", _SEC + "14"),
    ("aidlc-release-v2.8.2", "そのようなステージでこれらを呼ぶ自動化を確認する。", "そのようなステージでこれらを呼ぶ自動化は、この拒否を受ける。", _SEC + "14"),
    ("aidlc-release-v2.8.2", "Summary, review-findings and wave-stage fixes", "Summary, review-findings and unit-command fixes", _SEC + "10"),
    ("aidlc-release-v2.8.2", "要約、レビュー所見、ウェーブステージの修正", "要約、レビュー所見、ユニットコマンドの修正", _SEC + "10"),
    # S-4 and S-14: the CHANGELOG supports "keeps the current provider unless Bedrock is explicitly selected", not "updating alone does not move a project"
    ("aidlc-release-v2.10.0", ", so updating alone does not move a project to Bedrock.", ".", _SEC + "4"),
    ("aidlc-release-v2.10.0", "そのため、更新しただけでプロジェクトが Bedrock に移ることはありません。", "", _SEC + "4"),
    ("aidlc-release-v2.10.0", "; scripts that pass unknown positional arguments to intent creation must be updated.", ".", _SEC + "14"),
    ("aidlc-release-v2.10.0", "intent 作成に未知の位置引数を渡すスクリプトは更新が必要である。", "", _SEC + "14"),
    # JA C3: the conversational exception holds only when the prompt was answered without calling the workflow engine
    ("aidlc-tag-v2.1.3", "and when the harness delivers a transcript a chat turn ends with no nudge.",
     "and when the harness delivers a transcript and the most recent human prompt was answered without calling the workflow engine (`aidlc-orchestrate` or `aidlc-state`), the turn can end with no nudge.", "R4 JA C3"),
    ("aidlc-tag-v2.1.3", "トランスクリプトがある場合は会話のターンが一度も促されずに終わる。",
     "トランスクリプトがあり、直近の人間のプロンプトがワークフローエンジン(`aidlc-orchestrate` / `aidlc-state`)を呼ばずに応答された場合は、そのターンは一度も促されずに終われる。", "R4 JA C3"),
    # JA C2: "newer AI-DLC project" means a project set up by an AI-DLC newer than the one on this computer
    ("aidlc-release-v2.11.5", "`aidlc config` no longer takes a newer project down and stops with exit 5, and the exit codes",
     "`aidlc config` no longer takes a project that was set up by an AI-DLC newer than this computer's down to an older release (it changes nothing and exits 5), and the exit codes", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "`aidlc engine worktree`, plugin sync and `aidlc doctor` change", "`aidlc engine worktree`, plugin sync with no plugin installed and `aidlc doctor` change", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "`aidlc config` は新しい AI-DLC のプロジェクトを引き下げず終了コード 5 で止まり、",
     "`aidlc config` は、このコンピューターより新しい AI-DLC で設定されたプロジェクトを古いリリースへ引き下げず、何も変更せずに終了コード 5 で止まり、", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "、plugin sync、`aidlc doctor` の終了コードや status", "、プラグインが入っていないプロジェクトでの plugin sync、`aidlc doctor` の終了コードや status", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "`aidlc config` (exit 5), `aidlc unit pin` (exit 1)",
     "`aidlc config` in a project set up by an AI-DLC newer than this computer's (exit 5), `aidlc unit pin` (exit 1)", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "plugin sync (exit 0)", "plugin sync with no plugin installed (exit 0)", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "`aidlc config`(終了コード 5)", "このコンピューターより新しい AI-DLC で設定されたプロジェクトでの `aidlc config`(終了コード 5)", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "plugin sync(終了コード 0)", "プラグインが入っていないプロジェクトでの plugin sync(終了コード 0)", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "`aidlc config` no longer takes a project set up by a newer AI-DLC down to an older release, and offers the update instead.",
     "`aidlc config` no longer takes a project that was set up by an AI-DLC newer than this computer's down to an older release, and offers the update instead.", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "新しい AI-DLC が設定したプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。",
     "このコンピューターより新しい AI-DLC で設定されたプロジェクトを `aidlc config` が古いリリースへ引き下げなくなり、更新を提示します。", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "protection of projects set up by a newer AI-DLC,", "protection of projects set up by an AI-DLC newer than the computer's,", "R4 JA C2"),
    ("aidlc-release-v2.11.5", "新しい AI-DLC が設定したプロジェクトの保護", "このコンピューターより新しい AI-DLC で設定されたプロジェクトの保護", "R4 JA C2"),
    # JA C5: two separate conditions were joined by "ため"; the AWS section lacked the HUMAN_TURN condition
    ("aidlc-tag-v2.1.6", "Autonomous Construction is exempt, and an empty ledger fails open, so existing flows are unaffected until a HUMAN_TURN is recorded.",
     "Autonomous Construction is exempt, so unattended runs do not deadlock. An empty ledger fails open, so existing flows are unaffected until a HUMAN_TURN is recorded.", "R4 JA C5"),
    ("aidlc-tag-v2.1.6", "自律的な Construction は対象外で、空の台帳ではフェイルオープン",
     "自律的な Construction は対象外で、無人実行がデッドロックしないようになっている。空の台帳ではフェイルオープン", "R4 JA C5"),
    ("aidlc-tag-v2.1.6", "CI that drives approve or answer with no human turn is refused.",
     "CI that drives approve or answer with no human turn is refused once a HUMAN_TURN has been recorded in the ledger (an empty ledger fails open).", "R4 JA C5"),
    ("aidlc-tag-v2.1.6", "人間の操作なしで approve や answer を実行する CI は拒否されます。",
     "人間の操作なしで approve や answer を実行する CI は、台帳に HUMAN_TURN が一度記録された後は拒否されます(空の台帳ではフェイルオープンです)。", "R4 JA C5"),
    # JA C6: the repair removes files the reader added inside the runtime folder
    ("aidlc-release-v2.12.0", "puts missing or changed release files back with exit 0",
     "puts missing or changed release files back (a file you added inside the runtime folder is removed) with exit 0", "R4 JA C6"),
    ("aidlc-release-v2.12.0", "欠けている、または変更されたリリースのファイルを元に戻して以前は終了コード 4 だったコマンドを 0 で終わらせ",
     "欠けている、または変更されたリリースのファイルを元に戻し(runtime フォルダー内に自分で追加したファイルは削除される)、以前は終了コード 4 だったコマンドを 0 で終わらせ", "R4 JA C6"),
    # JA C9: which repository "this repository" is
    ("aidlc-release-v0.1.7", "this repository's own", "the upstream repository's (awslabs/aidlc-workflows) own", "R4 JA C9"),
    ("aidlc-release-v0.1.7", "このリポジトリ自身の", "上流リポジトリ(awslabs/aidlc-workflows)自身の", "R4 JA C9"),
    ("aidlc-tag-v2.3.0", "maintainers of this repository", "maintainers of the upstream repository (awslabs/aidlc-workflows)", "R4 JA C9"),
    ("aidlc-tag-v2.3.0", "このリポジトリの保守者", "上流リポジトリ(awslabs/aidlc-workflows)の保守者", "R4 JA C9"),
]

_JA = "\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef"
# (regex, replacement, finding). Applied to every displayed string of every record.
REGEX_FIXES_R4 = [
    # EN S-11: one variety of English (American), the same as the rest of the text
    (re.compile(r"\bcatalogues\b"), "catalogs", "R4 EN S-11"),
    (re.compile(r"\bcatalogue\b"), "catalog", "R4 EN S-11"),
    (re.compile(r"\bCatalogue\b"), "Catalog", "R4 EN S-11"),
    (re.compile(r"\blabelled\b"), "labeled", "R4 EN S-11"),
    (re.compile(r"\brecognise(s|d)?\b"), lambda m: "recognize" + (m.group(1) or ""), "R4 EN S-11"),
    # EN O-8 style first person left in contextual reasoning
    (re.compile(r"\bWe infer\b"), "This analysis infers", "R4 EN S-11"),
    # JA C4: the glossary heading is the English "Conductor"; the first use in a text names both
    (re.compile(r"\A((?:(?!Conductor)[\s\S])*?)コンダクター"), r"\1Conductor(コンダクター)", "R4 JA C4"),
    # JA C7: one term for the test data, one word for the reader, one counter
    (re.compile(r"フィクスチャ"), "テスト用データ(fixture)", "R4 JA C7"),
    (re.compile(r"あなた"), "利用者", "R4 JA C7"),
    (re.compile(r"三つ"), "3つ", "R4 JA C7"),
    # JA C9: "identity" was left untranslated
    (re.compile("AWS の identity ?(?=[%s])" % _JA), "AWS の認証情報の主体(identity)", "R4 JA C9"),
    (re.compile("AWS identity ?(?=[%s])" % _JA), "AWS の認証情報の主体(identity)", "R4 JA C9"),
]

# (update id, index prefix of the Quick Summary item, new action_needed, finding). EN S-7: the label matches what the item asks the reader to do.
ACTION_FIXES_R4 = [
    # The install commands are the upgrade step itself (like v2.8.1): required. The item that applies only from before 2.7.2 is a check.
    ("aidlc-release-v2.8.0", "2.7.2 workflow records need no migration.", "REQUIRED", "R4 EN S-7"),
    ("aidlc-release-v2.8.0", "When upgrading from before 2.7.2,", "RECOMMENDED", "R4 EN S-7"),
    # The How-to step tells maintainers not to run `compile`; "No action needed" contradicted it.
    ("aidlc-tag-v2.2.0", "A maintainer `compile` still drops", "RECOMMENDED", "R4 EN S-7"),
]

# (update id, claim id, evidence refs to add). An existing reference of the same record whose cited line states the added sentence.
CLAIM_REFS_R4 = [
    ("aidlc-release-v2.7.0", "security-considerations-1", ["r5"]),
]
