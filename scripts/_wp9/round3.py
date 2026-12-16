"""Phase 1.1 independent review round 3: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Same rules as round1.py and round2.py. Each entry is a literal replacement of a sentence the round 3 reviewers flagged. The replacement restates
claims of the same record (and, where it explains a term, the CHANGELOG sentence the record already cites, or says that the CHANGELOG does not
define the term). Machine drafted, NOT human verified. A reader must approve. Finding ids start with "R3 " so the manifest can tell the rounds apart.
Round 1 code merges these lists (see the end of round1.py).
"""
import re

# (update id, old, new, finding). Applied in this order to every displayed string of the record, after the round 1 and round 2 fixes.
TEXT_FIXES_R3 = [
    # v2.8.0: the pinned file does hold the 2.7.x sections; only the 2.8.0 section was analyzed (EN candidate 1)
    ("aidlc-release-v2.8.0", "are not in the analyzed CHANGELOG, which holds only the 2.8.0 section, so they are not determined here.",
     "are not described here. Only the 2.8.0 section of the pinned CHANGELOG was analyzed (the file also holds the 2.7.2, 2.7.1 and 2.7.0 sections, which were not analyzed), so they are not determined.", "R3 EN C1"),
    ("aidlc-release-v2.8.0", "は、2.8.0 のセクションしか含まないこのバンドルには入っておらず、ここでは判断しない。",
     "は、ここでは記述しない。分析したのは固定した CHANGELOG の 2.8.0 のセクションだけで(このファイルには 2.7.2、2.7.1、2.7.0 のセクションもあるが、分析していない)、ここでは判断しない。", "R3 EN C1"),
    # v2.1.6: dangling "Calling them deliberate" (EN candidate 9), fail-open, ledger, HUMAN_TURN, fixture (JA S-M2), Kiro hook label (EN candidate 15)
    ("aidlc-tag-v2.1.6", "Calling them deliberate and the advice about interactive environments are our judgment and are not stated by the source.",
     "The advice about interactive environments is the judgment of this analysis and is not stated by the source.", "R3 EN C9"),
    ("aidlc-tag-v2.1.6", "それらを意図的と呼ぶことや、対話的な環境についての助言はこの分析の判断であり、ソースには書かれていない。",
     "対話的な環境についての助言はこの分析の判断であり、ソースには書かれていない。", "R3 EN C9"),
    ("aidlc-tag-v2.1.6", "(フェイルオープン)", "(フェイルオープン。確認が働かないときに、止めずに通す動作)", "R3 JA S-M2"),
    ("aidlc-tag-v2.1.6", "空の台帳ではフェイルオープンになる", "空の台帳ではフェイルオープン(確認が働かず、止めずに通す動作)になる", "R3 JA S-M2"),
    ("aidlc-tag-v2.1.6", "実際の人間のプロンプトは、監査台帳に HUMAN_TURN イベントとして記録される。",
     "実際の人間のプロンプトは、監査台帳(監査イベントの記録)に、人間の入力があったことを示す HUMAN_TURN イベントとして記録される。", "R3 JA S-M2"),
    ("aidlc-tag-v2.1.6", "最小限の fixture", "最小限のテスト用データ(fixture)", "R3 JA S-M2"),
    # v2.2.0: undefined terms and the section name (EN candidate 11)
    ("aidlc-tag-v2.2.0", "the Stop hook allowance for a pending compose proposal is autonomy-guarded and fail-open.",
     "the Stop hook allowance for a pending compose proposal is \"autonomy-guarded and fail-open\". The CHANGELOG does not explain these two terms.", "R3 EN C11"),
    ("aidlc-tag-v2.2.0", "保留中の compose 提案に対する Stop フックの許可は、自律性で保護され、フェイルオープンである。",
     "保留中の compose 提案に対する Stop フックの許可は「autonomy-guarded and fail-open」であると述べている。CHANGELOG はこの 2 つの語を説明していない。", "R3 EN C11"),
    ("aidlc-tag-v2.2.0", "Its Kiro sandbox is described under security considerations.", "Its Kiro sandbox is described in the Security section.", "R3 EN C11"),
    # v2.7.0 grammar (EN candidate 16)
    ("aidlc-release-v2.7.0", "From 2.6.124 the certain steps are replacing", "From 2.6.124 the steps that apply are replacing", "R3 EN C16"),
    # v2.1.3: advice that the source does not give, stated inside a FACT (EN candidate 10)
    ("aidlc-tag-v2.1.3", "Both skip the artifact guard, so use them only for such dry runs, not for a real run.", "Both skip the artifact guard.", "R3 EN C10"),
    ("aidlc-tag-v2.1.3", "どちらも成果物ガードを省略するため、使うのはそのドライランに限り、実際の実行では使わない。", "どちらも成果物ガードを省略する。", "R3 EN C10"),
    ("aidlc-tag-v2.1.3", "Re-copy `dist/<harness>/` when upgrading, and use `--test-run` or `AIDLC_SKIP_ARTIFACT_GUARD=1` only for dry runs.",
     "Re-copy `dist/<harness>/` when upgrading. The CHANGELOG names `--test-run` and `AIDLC_SKIP_ARTIFACT_GUARD=1` as ways to skip the artifact guard in automated dry runs.", "R3 EN C10"),
    ("aidlc-tag-v2.1.3", "アップグレード時は `dist/<harness>/` を再コピーし、`--test-run` や `AIDLC_SKIP_ARTIFACT_GUARD=1` はドライランにだけ使う。",
     "アップグレード時は `dist/<harness>/` を再コピーする。CHANGELOG は、自動ドライランで成果物ガードを省略する手段として `--test-run` と `AIDLC_SKIP_ARTIFACT_GUARD=1` を挙げている。", "R3 EN C10"),
    # v2.11.2: one INFERENCE bundled four conditions (EN candidate 5); the conditions move into the condition list, one each
    ("aidlc-release-v2.11.2",
     " A run that does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction is treated as a person driving, so when the agent stops the turn ends and the Stop hook no longer carries the work on. A copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, exits 4 when run without a terminal. The CHANGELOG names no AWS service.",
     " The separate conditions are listed below. The CHANGELOG names no AWS service.", "R3 EN C5"),
    ("aidlc-release-v2.11.2",
     "`AIDLC_UNATTENDED=1` を設定せず、自律的な Construction でもない実行は、人が操作しているものとして扱われ、エージェントが止まるとターンが終わり、AI-DLC の Stop hook が作業を引き継いで続けることはなくなります。コピー済みプロジェクト自身の `config` を `--from` なしで、`.aidlc-version` で pin していないプロジェクトで、ネイティブの `aidlc` もある `AIDLC_RUNTIME_ROOT` 未設定のマシンから端末なしで実行すると、終了コード 4 になります。変更記録は AWS のサービスに言及していません。",
     "個別の条件は下に挙げます。変更記録は AWS のサービスに言及していません。", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "The copied-project refresh behavior matters only on a machine that also has a native aidlc.",
     "Exit 4: a copied project's own `config` with no `--from`, in a project with no `.aidlc-version` pin, on a machine that also has a native `aidlc` and no `AIDLC_RUNTIME_ROOT` set, exits 4 when run without a terminal.", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "コピー済みプロジェクトの更新の挙動は、ネイティブ aidlc があるマシンにのみ関係します。",
     "終了コード 4: コピー済みプロジェクト自身の `config` を `--from` なしで、`.aidlc-version` で pin していないプロジェクトで、ネイティブの `aidlc` もあり `AIDLC_RUNTIME_ROOT` 未設定のマシンから端末なしで実行すると、終了コード 4 になります。", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "The job does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction.",
     "The job does not set `AIDLC_UNATTENDED=1` and is not in autonomous Construction. Such a run is treated as a person driving, so when the agent stops the turn ends and the Stop hook no longer carries the work on.", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "ジョブが `AIDLC_UNATTENDED=1` を設定しておらず、自律的な Construction でもない場合です。",
     "ジョブが `AIDLC_UNATTENDED=1` を設定しておらず、自律的な Construction でもない場合です。この実行は人が操作しているものとして扱われ、エージェントが止まるとターンが終わり、AI-DLC の Stop hook が作業を引き継いで続けることはなくなります。", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "answer keep current", "answer \"keep current\"", "R3 EN C5"),
    ("aidlc-release-v2.11.2", "keep current と答え", "「keep current」と答え", "R3 EN C5"),
    # v2.11.1: a hedge inside a FACT moves to an UNKNOWN claim (EN candidate 18)
    ("aidlc-release-v2.11.1", " Behaviour in an AWS environment was not verified; this rests on the CHANGELOG description.", "", "R3 EN C18"),
    ("aidlc-release-v2.11.1", "AWS 環境での動作は未確認で、この記述は CHANGELOG の説明に基づく。", "", "R3 EN C18"),
    # v2.10.0: the AIDA note leaves the title (EN candidate 6, JA C-L2) and sits where AIDA is first used in the quick summary (EN candidate 19, JA S-M2)
    ("aidlc-release-v2.10.0", "Harness coexistence, an extended AIDA review (the CHANGELOG does not say what AIDA stands for), stronger Construction gates",
     "Harness coexistence, extended AIDA review, stronger Construction gates", "R3 EN C6"),
    ("aidlc-release-v2.10.0", "ハーネスの共存、AIDA レビューの拡張(CHANGELOG は AIDA の正式名を示していない)、Construction のゲート強化",
     "ハーネスの共存、AIDA レビューの拡張、Construction のゲート強化", "R3 EN C6"),
    ("aidlc-release-v2.10.0", "The AIDA pull-request and issue workflows were extended.",
     "The AIDA pull-request and issue workflows (the CHANGELOG does not say what AIDA stands for) were extended.", "R3 EN C19"),
    ("aidlc-release-v2.10.0", "AIDA のプルリクエストと Issue のワークフローが拡張されました。",
     "AIDA(CHANGELOG は正式名を示していません)のプルリクエストと Issue のワークフローが拡張されました。", "R3 EN C19"),
    # v2.1.5: internal key name in reader text (JA S-L1)
    ("aidlc-tag-v2.1.5", "in the how_to_use items", "in the \"How to use\" items", "R3 JA S-L1"),
    ("aidlc-tag-v2.1.5", "how_to_use にある2つのアップグレード手段", "「使い方」にある 2 つのアップグレード手段", "R3 JA S-L1"),
    # v2.11.3: list items that end without a predicate (JA S-L8)
    ("aidlc-release-v2.11.3", "エージェントが system package を自らインストールする無人実行。1.18.29 より古い opencode 1 に対して opencode 用の `aidlc config runtime --check` を実行する場合。",
     "エージェントが system package を自らインストールする無人実行では破壊的です。1.18.29 より古い opencode 1 に対して opencode 用の `aidlc config runtime --check` を実行する場合も破壊的です。", "R3 JA S-L8"),
    # Terms that the CHANGELOG uses without defining them (JA S-M2): say so at the first use
    ("aidlc-release-v2.8.2", "エンジンがそのステージをウェーブとして扱う間は", "エンジンがそのステージをウェーブ(複数の Unit をまとめて扱う単位。CHANGELOG は定義していない)として扱う間は", "R3 JA S-M2"),
    ("aidlc-release-v2.11.0", "助言的な linter と型チェックのセンサーを", "助言的な linter と型チェックのセンサー(自動で実行されるチェックを指す語。CHANGELOG は定義していない)を", "R3 JA S-M2"),
]

# (regex, replacement, finding). Applied to every displayed string of every record. A function replacement gets the match.
_JA = "\u3000-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uff00-\uffef"
REGEX_FIXES_R3 = [
    # The harness file set that the CHANGELOG calls the "shell" (JA S-M1); an ordinary shell (command line) is left as it is.
    (re.compile(r"(dist/<harness>/`?|dist/claude/\.claude/) ?(?:の)?シェル"), r"\1 のハーネスファイル一式", "R3 JA S-M1"),
    (re.compile(r"古いシェル"), "古いハーネスファイル一式", "R3 JA S-M1"),
    (re.compile(r"新しいシェルは"), "新しいハーネスファイル一式は", "R3 JA S-M1"),
    (re.compile(r"ワークスペースシェル"), "ワークスペースのハーネスファイル一式", "R3 JA S-M1"),
    (re.compile(r"\.claudeシェル"), ".claude のハーネスファイル一式", "R3 JA S-M1"),
    (re.compile(r"(?<!ハーネス)(?<!ハーネスファイル一式)シェルの再コピー"), "ハーネスファイル一式の再コピー", "R3 JA S-M1"),
    (re.compile(r"ハーネスのシェルだけ"), "ハーネスのファイル一式だけ", "R3 JA S-M1"),
    # Spelling and wording (EN candidate 8): one variety of English, one name for the file, one attribution form
    (re.compile(r"\bBehaviour\b"), "Behavior", "R3 EN C8"),
    (re.compile(r"\bbehaviour\b"), "behavior", "R3 EN C8"),
    (re.compile(r"\bsummarise\b"), "summarize", "R3 EN C8"),
    (re.compile(r"\brecognised\b"), "recognized", "R3 EN C8"),
    (re.compile(r"\bhonour\b"), "honor", "R3 EN C8"),
    (re.compile(r"\b((?:[Tt]he|this|a|its)\s+(?:(?:checked|pinned|analyzed|whole)\s+)?)changelog\b"), r"\1CHANGELOG", "R3 EN C8"),
    (re.compile(r"\bPer the CHANGELOG, "), "According to the CHANGELOG, ", "R3 EN C8"),
    (re.compile(r"\bPer the CHANGELOG: (\S[^\n]*)"), lambda m: "According to the CHANGELOG, " + _lower_first_text(m.group(1)), "R3 EN C8"),
    (re.compile(r"\b(?:is|are) our (interpretation|suggestion|reasoning|judgment|judgement)\b"), lambda m: ("is" if m.group(0).startswith("is") else "are") + " the " + m.group(1).replace("judgement", "judgment") + " of this analysis", "R3 EN C8"),
    (re.compile(r"\bFrom this I infer\b"), "From this the analysis infers", "R3 EN C8"),
    # Stray space between two Japanese characters (JA S-L4) and hiragana counters next to digits-style counters
    (re.compile("(?<=[%s]) (?=[%s])" % (_JA, _JA)), "", "R3 JA S-L4"),
    (re.compile(r"ひとつ"), "1つ", "R3 JA S-L4"),
    (re.compile(r"ふたつ"), "2つ", "R3 JA S-L4"),
    (re.compile(r"みっつ"), "3つ", "R3 JA S-L4"),
]


def _lower_first_text(rest):
    if len(rest) > 1 and (rest[1].isupper() or rest[1] in "-`"):
        return rest
    return rest[0].lower() + rest[1:]


# (update id, index prefix of the Quick Summary item, new action_needed, finding).
ACTION_FIXES_R3 = [
    # The Kiro preToolUse hook now blocks tool calls while approval is pending: not "No action needed" (EN candidate 15)
    ("aidlc-tag-v2.1.6", "Kiro CLI and Kiro IDE add a preToolUse hook", "RECOMMENDED", "R3 EN C15"),
]

# Claims appended to a record: (update id, claim). An UNKNOWN claim carries the hedge that does not belong in a FACT (EN candidate 18).
ADD_CLAIMS_R3 = [
    ("aidlc-release-v2.11.1", {
        "claim_id": "aws-developer-impact-4",
        "classification": "UNKNOWN",
        "kind": "UNKNOWN",
        "evidence_refs": [],
        "checked_sources": ["changelog"],
        "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES",
        "text": {
            "en": "Whether the AWS identity check before deployment behaves as described in an AWS environment was not verified. The description of that check rests on the CHANGELOG text only.",
            "ja": "デプロイ前の AWS の認証情報の主体(identity)の確認が、AWS 環境で説明どおりに動作するかは確認していない。この確認の説明は CHANGELOG の記述だけに基づく。",
        },
    }),
]
