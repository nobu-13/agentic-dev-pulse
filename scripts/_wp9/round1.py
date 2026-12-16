"""Phase 1.1 independent review round 1: candidate text fixes (new REVIEW_REQUIRED revisions only, never approved data).

Every fix is a literal replacement of a sentence that the independent reviewers flagged. The replacement adds nothing the claims of the same
record do not already say (the source claim is named in each comment). Machine drafted, NOT human verified. A reader must approve them.
"""
import re

# aws_impact_class overrides applied after the WP4 heuristic. None = remove the proposal (keep the approved classification).
AWS_OVERRIDES = {
    # The source names no AWS service (only "Terraform or CDK"). NOT_STATED is the accurate class (EN review O-H2, JA review C-05).
    ("aidlc-release-v2.11.4", "aws-developer-impact-1"): "NOT_STATED",
    # The claim says the 1M window requires Bedrock model access: a requirement on the reader's own AWS account (JA review C-07).
    ("aidlc-tag-v2.1.5", "aws-developer-impact-1"): None,
}

# Reader-facing titles: product, version, main change. Each main change restates the first Quick Summary item or the summary of the same record.
TITLES = {
    "aidlc-release-v0.1.7": ("CodeBuild runs gated by label and rules paths", "CodeBuild の実行をラベルとルールのパスで制限"),
    "aidlc-release-v0.1.8": ("Agent-driven setup added", "エージェント駆動のセットアップを追加"),
    "aidlc-release-v1.0.0": ("AIDLC v2 alpha, Codex OpenAI support, new tools", "AIDLC v2 alpha、Codex OpenAI 対応、新しいツール"),
    "aidlc-release-v1.0.1": ("AIDLC Code Reviewer tool added", "AIDLC Code Reviewer ツールを追加"),
    "aidlc-release-v2.7.0": ("Roll-up of 2.6.x, no runtime change from 2.6.124", "2.6.x のロールアップ、2.6.124 からランタイム変更なし"),
    "aidlc-release-v2.8.0": ("New minor baseline consolidating 2.7.x", "2.7.x をまとめた新しいマイナーのベースライン"),
    "aidlc-release-v2.8.1": ("Fixes for Copilot and Cursor hooks and umask update failure", "Copilot と Cursor のフックと umask 起因の update 失敗を修正"),
    "aidlc-release-v2.8.2": ("Summary, review-findings and wave-stage fixes", "要約、レビュー所見、ウェーブステージの修正"),
    "aidlc-release-v2.9.0": ("18-stage default for new Classic intents, change-control route removed", "新しい Classic の既定は 18 ステージ、change-control ルートを削除"),
    "aidlc-release-v2.10.0": ("Harness coexistence, extended AIDA review, stronger Construction gates", "ハーネスの共存、AIDA レビューの拡張、Construction のゲート強化"),
    "aidlc-release-v2.11.0": ("Three script-breaking changes, Guard Policy off outside enterprise", "スクリプトを壊す変更 3 件、enterprise 以外で Guard Policy は off"),
    "aidlc-release-v2.11.1": ("Breaking changes for plugin validate, build and install scripts", "プラグインの検証、ビルド、インストールのスクリプトに破壊的変更"),
    "aidlc-release-v2.11.2": ("Script-breaking changes in config, unattended turns and Bedrock settings", "config、無人実行のターン、Bedrock 設定でスクリプトを壊す変更"),
    "aidlc-release-v2.11.3": ("Native aidlc rebuilt with Bun 1.4.4 for CVE-2026-111497", "CVE-2026-111497 対応でネイティブ aidlc を Bun 1.4.4 で再ビルド"),
    "aidlc-release-v2.11.4": ("Kiro merged into one harness, breaking for scripts", "Kiro を 1 つのハーネスに統合、スクリプトに破壊的な変更"),
    "aidlc-release-v2.11.5": ("Breaking for scripts: config, unit pin, worktree and doctor", "スクリプトに破壊的な変更(config、unit pin、worktree、doctor)"),
    "aidlc-release-v2.12.0": ("Cross-repository team Units, breaking for scripts", "リポジトリをまたぐチームの Unit、スクリプトに破壊的な変更"),
    "aidlc-tag-v2.1.1": ("Custom stages no longer silently skipped", "カスタムステージが無言でスキップされなくなった"),
    "aidlc-tag-v2.1.2": ("Multi-unit Construction runs every unit through design stages", "複数ユニットの Construction で全ユニットが設計ステージを通る"),
    "aidlc-tag-v2.1.3": ("Stages cannot complete without declared artifacts", "宣言された成果物がないとステージを完了できない"),
    "aidlc-tag-v2.1.4": ("--test-run and Test Run Mode removed", "--test-run とテスト実行モードを削除"),
    "aidlc-tag-v2.1.5": ("[1m] suffix added to Bedrock model pins", "Bedrock モデル固定に [1m] を追加"),
    "aidlc-tag-v2.1.6": ("Approve and answer need a recorded human turn", "approve と answer に記録された人間の操作が必要"),
    "aidlc-tag-v2.1.7": ("Run-stage directive separates existing and missing inputs", "run-stage ディレクティブが存在する入力と欠落した入力を分ける"),
    "aidlc-tag-v2.2.0": ("Adaptive Workflows composer added", "Adaptive Workflows のコンポーザーを追加"),
    "aidlc-tag-v2.3.0": ("Optional plugin mechanism added", "任意のプラグイン機構を追加"),
    "aidlc-tag-v2.6.18": ("Classic becomes the implicit default scope", "Classic が暗黙の既定スコープになる"),
}

# (update id, old, new, finding). Applied to every displayed string of the record (claims, summary, quick summary). Each `old` must occur.
TEXT_FIXES = [
    ("aidlc-release-v2.12.0", "Units built side by side now carry on on a teammate's clone", "Units built side by side now work on a teammate's clone", "EN O-M4"),
    ("aidlc-release-v2.11.5",
     "Do not fix a rejected `aidlc engine worktree purge` call by deleting the word: a purge without its filter deleted every parked attempt for the slug.",
     "If `aidlc engine worktree purge` rejects a call, do not drop the extra word to make it run. Pass the value with the flag name that the error message lists. Before 2.11.5, a purge without its filter deleted every parked attempt for that slug.",
     "EN O-M6"),
    ("aidlc-release-v2.11.5",
     "A rejected `aidlc engine worktree purge` call must not be fixed by dropping the unread word, because a purge without its filter deleted every parked attempt for the slug.",
     "If `aidlc engine worktree purge` rejects a call, do not drop the extra word to make it run. Pass the value with the flag name that the error message lists, because before 2.11.5 a purge without its filter deleted every parked attempt for that slug.",
     "EN O-M6"),
    ("aidlc-release-v2.11.5",
     "拒否された `aidlc engine worktree purge` の呼び出しは、語を削除して通さないでください。絞り込みのない purge は、その slug の保存された試行を全て削除していました。",
     "`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通さないでください。エラーメッセージが示すフラグ名を付けて値を渡してください。2.11.5 より前は、絞り込みのない purge が、その slug の保存された試行を全て削除していました。",
     "EN O-M6"),
    ("aidlc-release-v2.11.5",
     "拒否された `aidlc engine worktree purge` の呼び出しは、解釈されない語を削除して通してはいけません。絞り込みのない purge は、その slug の保存された試行を全て削除していたためです。",
     "`aidlc engine worktree purge` の呼び出しが拒否されたときは、余分な語を削除して通してはいけません。エラーメッセージが示すフラグ名を付けて値を渡してください。2.11.5 より前は、絞り込みのない purge が、その slug の保存された試行を全て削除していたためです。",
     "EN O-M6"),
    ("aidlc-tag-v2.1.6",
     "approve and answer are refused unless a HUMAN_TURN was recorded since the last gate resolution (non-zero exit, state untouched).",
     "approve and answer are refused unless a person's turn (a HUMAN_TURN entry in the audit ledger) was recorded since the last gate resolution (non-zero exit, state untouched). Autonomous Construction and an empty ledger are exempt, so the check does not apply there.",
     "EN O-M5"),
    ("aidlc-tag-v2.1.6",
     "直近のゲート解決以降に HUMAN_TURN が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。",
     "直近のゲート解決以降に、人間の操作(監査台帳の HUMAN_TURN)が記録されていないと、approve と answer は拒否される(非ゼロ終了、状態は変更されない)。自律的な Construction と空の台帳は対象外であり、その場合はこの確認が働かない。",
     "EN O-M5"),
    ("aidlc-tag-v2.1.6", "preToolUse 下限に相当する強制", "preToolUse による強制に相当する仕組み", "JA P-07"),
    ("aidlc-tag-v2.1.6", "preToolUse 下限", "preToolUse による強制(enforcement floor)", "JA P-07"),
    ("aidlc-release-v2.11.0",
     "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off.",
     "Outside `enterprise`, new work starts leaner: Guard Policy `off`, `collaborators` `off` (lead agent only), and a Plan Approval setting that `express` and `poc` ship switched off. The earlier default for `security-patch` and `infra` was `strict`, so they now start with a weaker guard unless team memory holds `Mode: strict`, which still takes precedence.",
     "JA P-06"),
    ("aidlc-release-v2.11.0",
     "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。",
     "`enterprise` 以外では、新規作業がより軽く始まる。Guard Policy は `off`、`collaborators` は `off`(リードエージェントのみ)で、Plan Approval の設定は `express` と `poc` ではオフで出荷される。以前の既定は `security-patch` と `infra` が `strict` だったため、これらはチームメモリに `Mode: strict` がない限り、弱いガードで始まる。`Mode: strict` がある場合は、引き続きそちらが優先される。",
     "JA P-06"),
    ("aidlc-release-v2.11.0",
     "Outside `enterprise`, new work starts with Guard Policy `off` and the lead agent only.",
     "Outside `enterprise`, new work starts with Guard Policy `off` and the lead agent only. This lowers the earlier `strict` default of `security-patch` and `infra`.",
     "JA P-06"),
    ("aidlc-release-v2.11.0",
     "`enterprise` 以外では、新規作業は Guard Policy `off` とリードエージェントのみで始まる。",
     "`enterprise` 以外では、新規作業は Guard Policy `off` とリードエージェントのみで始まる。これは `security-patch` と `infra` の以前の既定 `strict` を下げる変更である。",
     "JA P-06"),
    ("aidlc-release-v2.11.0",
     "`install.ps1` on Windows under UAC changed together with `-Yes` and `AIDLC_ALLOW_ADMIN_INSTALL`.",
     "`install.ps1` on Windows under UAC now warns and asks, so a non-interactive run needs `-Yes`, and `AIDLC_ALLOW_ADMIN_INSTALL` is no longer read.",
     "EN O-L5"),
    ("aidlc-release-v2.11.0",
     "UAC 下の Windows `install.ps1` の変更(`-Yes` と `AIDLC_ALLOW_ADMIN_INSTALL` を含む)である。",
     "UAC 下の Windows `install.ps1` が警告して確認する方式に変わったこと(非対話実行には `-Yes` が必要で、`AIDLC_ALLOW_ADMIN_INSTALL` は読み取られなくなった)である。",
     "EN O-L5"),
    ("aidlc-release-v2.7.0", "Updating means replacing the whole `dist/<harness>/` tree and running",
     "Updating means replacing the whole `dist/<harness>/` tree in one operation while nothing else is running, and running", "EN O-L4"),
    ("aidlc-release-v2.7.0", "更新は `dist/<harness>/` 全体の入れ替えと、", "更新は `dist/<harness>/` 全体を、他の操作が動いていない状態で一回の操作として入れ替えることと、", "EN O-L4"),
    ("aidlc-tag-v2.1.3", "closes the trap where an agent marks stages complete with no output", "stops an agent from marking a stage complete when it produced no output", "EN O-L6"),
    ("aidlc-release-v2.8.1", "every native GitHub Copilot and Cursor hook was dead in", "no native GitHub Copilot or Cursor hook worked in", "EN O-L6"),
    ("aidlc-release-v2.8.1", "native GitHub Copilot and Cursor hooks were all dead in 2.8.0", "native GitHub Copilot and Cursor hooks did not work in 2.8.0", "EN O-L6"),
    ("aidlc-release-v2.8.1", "the hooks were all dead, so the guard hook", "none of the hooks worked, so the guard hook", "EN O-L6"),
    ("aidlc-tag-v2.2.0", "This cut does NOT declare GA.", "This release does NOT declare general availability (GA).", "EN O-L6"),
    ("aidlc-tag-v2.2.0", "this cut does NOT declare GA", "this release does NOT declare general availability (GA)", "EN O-L6"),
    ("aidlc-tag-v2.2.0", "このカットは GA を宣言しない。", "このリリースは GA(一般提供)を宣言しない。", "JA P-07"),
    ("aidlc-tag-v2.2.0", "このカットは GA を宣言しない", "このリリースは GA(一般提供)を宣言しない", "JA P-07"),
    ("aidlc-release-v2.8.0", "are not in this bundle, which holds only the 2.8.0 section", "are not in the analyzed CHANGELOG, which holds only the 2.8.0 section", "EN O-L6"),
    ("aidlc-release-v2.12.0", "壊れたリリースのファイルを元に戻して", "欠けている、または変更されたリリースのファイルを元に戻して", "JA P-07"),
]

# Applied to every Japanese string of every record (JA P-08): the stray space before a counted word.
_JA_SPACE = re.compile(r" (?=ひとつ|ふたつ|みっつ)")
_V281_PUNCT_SPACE = re.compile(r"(?<=[、。]) +(?=\d)")


def _walk(o, fn, skip=("dual_analysis", "evidence_references")):
    if isinstance(o, dict):
        for k in list(o):
            if k in skip:
                continue
            v = o[k]
            if isinstance(v, str):
                o[k] = fn(v)
            else:
                _walk(v, fn, skip)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            if isinstance(v, str):
                o[i] = fn(v)
            else:
                _walk(v, fn, skip)


def apply_text_fixes(uid, cand, check=True):
    """Edits the candidate in place. Returns the list of finding ids that were applied. Raises when a fix finds nothing (stale fix)."""
    hits = {}
    mine = [f for f in TEXT_FIXES if f[0] == uid]

    def fn(s):
        for old, new, fid in R2_GLOBAL:
            if old in s:
                s = s.replace(old, new)
                hits[old] = fid
        for _, old, new, fid in mine:
            if old in s:
                s = s.replace(old, new)
                hits[old] = fid
        for rx, repl, fid in REGEX_FIXES:
            s3 = rx.sub(repl, s)
            if s3 != s:
                s = s3
                hits[rx.pattern] = fid
        s2 = _JA_SPACE.sub("", s)
        if uid == "aidlc-release-v2.8.1":
            s2 = _V281_PUNCT_SPACE.sub("", s2)
        if s2 != s:
            hits[" JA spacing"] = "JA P-08"
        return s2

    _walk(cand, fn)
    # The pairs (EN, JA) of one finding may each be absent from a record, but every fix must hit at least once in total.
    missing = [f[1][:40] for f in mine if f[1] not in hits and f[3] not in ("EN O-L6", "JA P-07")]
    if missing and check:
        raise SystemExit("stale text fix for %s: %s" % (uid, missing))
    return sorted(set(hits.values()))


# Round 2 (independent-review-response-r2.md): the fixes live in round2.py and are merged here so every user of TEXT_FIXES sees them.
import round2 as _R2  # noqa: E402

TEXT_FIXES.extend(_R2.TEXT_FIXES_R2)
R2_GLOBAL = list(_R2.GLOBAL_FIXES_R2)
ACTION_FIXES = list(_R2.ACTION_FIXES_R2)

# Round 3 (independent-review-response-r3.md): literal fixes, regex fixes, action labels and added claims live in round3.py.
import round3 as _R3  # noqa: E402

TEXT_FIXES.extend(_R3.TEXT_FIXES_R3)
REGEX_FIXES = list(_R3.REGEX_FIXES_R3)
ACTION_FIXES.extend(_R3.ACTION_FIXES_R3)
ADD_CLAIMS = list(_R3.ADD_CLAIMS_R3)

# Round 4 (independent-review-response-r4.md): literal fixes, regex fixes, action labels and added evidence refs live in round4.py.
import round4 as _R4  # noqa: E402

TEXT_FIXES.extend(_R4.TEXT_FIXES_R4)
REGEX_FIXES.extend(_R4.REGEX_FIXES_R4)
ACTION_FIXES.extend(_R4.ACTION_FIXES_R4)
CLAIM_REFS = list(_R4.CLAIM_REFS_R4)


def apply_claim_refs(uid, cand):
    """Adds existing evidence refs of the same record to a claim. Returns the finding ids applied. Raises when the claim or ref is missing."""
    done = []
    for u, cid, refs in CLAIM_REFS:
        if u != uid:
            continue
        claim = [c for c in cand["claims"] if c["claim_id"] == cid]
        known = {e["ref_id"] for e in cand.get("evidence_references") or []}
        if len(claim) != 1 or any(r not in known for r in refs):
            raise SystemExit("stale evidence ref fix for %s %s" % (uid, cid))
        for r in refs:
            if r not in claim[0]["evidence_refs"]:
                claim[0]["evidence_refs"].append(r)
        done.append("R4 EN S-2")
    return done


def apply_added_claims(uid, cand):
    """Appends the claims added for this record (rounds 3 and 5), to the claims and to the section list that the page renders from.
    Returns the finding ids applied (none when the record has no added claim). The claim id without its number names the section."""
    import copy
    done = []
    for u, claim, *rest in ADD_CLAIMS:
        if u != uid:
            continue
        if any(c["claim_id"] == claim["claim_id"] for c in cand["claims"]):
            raise SystemExit("claim %s already in %s" % (claim["claim_id"], uid))
        cand["claims"].append(copy.deepcopy(claim))
        field = re.sub(r"-\d+$", "", claim["claim_id"]).replace("-", "_")
        secs = cand["source_metadata"]["analysis"]["sections"]
        if claim["claim_id"] not in secs.setdefault(field, []):
            secs[field].append(claim["claim_id"])
        done.append(rest[0] if rest else "R3 EN C18")
    return done


def apply_action_fixes(uid, cand):
    """Sets action_needed of Quick Summary items (a judgment label, not a fact). Returns the finding ids applied. Raises when the item is gone."""
    done = []
    for u, prefix, action, fid in ACTION_FIXES:
        if u != uid:
            continue
        items = [q for q in cand["source_metadata"]["analysis"]["quick_summary"] if q["text"]["en"].startswith(prefix)]
        if len(items) != 1:
            raise SystemExit("stale action fix for %s: %r matches %d items" % (uid, prefix, len(items)))
        items[0]["action_needed"] = action
        done.append(fid)
    return done

# Round 5 (independent-review-response-r5.md): literal fixes, regex fixes, action labels, claim edits, added claims and added key points live in round5.py.
import round5 as _R5  # noqa: E402

TEXT_FIXES.extend(_R5.TEXT_FIXES_R5)
REGEX_FIXES.extend(_R5.REGEX_FIXES_R5)
ACTION_FIXES.extend(_R5.ACTION_FIXES_R5)
CLAIM_EDITS = list(_R5.CLAIM_EDITS_R5)
ADD_CLAIMS.extend(_R5.ADD_CLAIMS_R5)
ADD_QS = list(_R5.ADD_QS_R5)

# Round 6 (independent-review-response-r6.md): literal fixes, regex fixes, edited claims and added key points live in round6.py.
import round6 as _R6  # noqa: E402

TEXT_FIXES.extend(_R6.TEXT_FIXES_R6)
REGEX_FIXES.extend(_R6.REGEX_FIXES_R6)
ACTION_FIXES.extend(_R6.ACTION_FIXES_R6)
CLAIM_EDITS.extend(_R6.CLAIM_EDITS_R6)
ADD_CLAIMS.extend(_R6.ADD_CLAIMS_R6)
ADD_QS.extend(_R6.ADD_QS_R6)

# FEAT-004 pass 2 (audit finding adjudication): literal fixes, edited claims and added claims live in round7.py.
import round7 as _R7  # noqa: E402

TEXT_FIXES.extend(_R7.TEXT_FIXES_F4)
REGEX_FIXES.extend(_R7.REGEX_FIXES_F4)
CLAIM_EDITS.extend(_R7.CLAIM_EDITS_F4)
ADD_CLAIMS.extend(_R7.ADD_CLAIMS_F4)


def apply_qs_ids(uid, cand):
    """Sets claim_ids of Quick Summary items found by their English prefix. Returns the finding ids applied. Raises when the item or a claim is gone."""
    done = []
    known = {c["claim_id"] for c in cand["claims"]}
    for u, prefix, ids, fid in _R6.QS_IDS_R6:
        if u != uid:
            continue
        items = [q for q in cand["source_metadata"]["analysis"]["quick_summary"] if q["text"]["en"].startswith(prefix)]
        if len(items) != 1 or any(i not in known for i in ids):
            raise SystemExit("stale key point claim ids for %s: %r" % (uid, prefix))
        items[0]["claim_ids"] = list(ids)
        done.append(fid)
    return done


def apply_claim_edits(uid, cand):
    """Replaces fields of a claim (kind, text, basis). Returns the finding ids applied. Raises when the claim is gone."""
    done = []
    for u, cid, fields, fid in CLAIM_EDITS:
        if u != uid:
            continue
        claim = [c for c in cand["claims"] if c["claim_id"] == cid]
        if len(claim) != 1:
            raise SystemExit("stale claim edit for %s %s" % (uid, cid))
        import copy
        claim[0].update(copy.deepcopy(fields))
        done.append(fid)
    return done


def apply_added_qs(uid, cand):
    """Appends Quick Summary items (key points). Returns the finding ids applied. Raises when a claim id they name does not exist."""
    import copy
    done = []
    known = {c["claim_id"] for c in cand["claims"]}
    for u, item, fid in ADD_QS:
        if u != uid:
            continue
        if any(cid not in known for cid in item["claim_ids"]):
            raise SystemExit("key point of %s names a missing claim" % uid)
        cand["source_metadata"]["analysis"]["quick_summary"].append(copy.deepcopy(item))
        done.append(fid)
    return done
