#!/usr/bin/env python3
"""Final closure WP2 to WP4: five content fixes as new REVIEW_REQUIRED revision candidates (nothing approved is touched).

Parent: the approved record of the same update (data/updates/<id>/<hash8>/data.json), read only.
Edited input: the Kiro Crew candidate of the same update (docs/ops/phase-1.1-crew-candidates/<id>/record.candidate.json), read only,
plus the fixed wording in FIXES below. No article is regenerated, no claim is re-analysed and no score is computed.
Allowed evidence: the CHANGELOG and README at the pinned commit of each update. Release Notes, official docs, Issue and PR bodies are not used.
Every fix carries its before text in the revision's `changes` list (computed by adp.revision_contract, not supplied here).

Fixes (finding of the independent incremental audit at 45f7323, unit):
  SA-001 (A-017)         v1.0.0  claims security-considerations-1: the sentence "not meant to disable security checks" had no basis in CHANGELOG L19.
  SA-002 (A-007/JA-026)  v1.0.0  summary: says "no AWS mention" without the README statement (L734-738, evidence p1) that the Design Reviewer uses AWS Bedrock.
  SC-010                 v2.11.1 claims security-considerations-5, JA: names the mechanism of the untrusted repository hook risk as EN does.
  SC-014                 v2.11.4 claims applicability-5, JA: says the installer is a remote one-line script named only for the two kinds of PC.
  SC-036                 v2.1.4  claims applicability-1, JA: keeps the UNKNOWN that other approval routes are not excluded.
Batch 2 (--batch 2, reopened items of the final closure, explicit task instruction): NB-001/B-001/EN-004 (v2.8.0), NB-002/B-002/EN-005 (v2.8.1),
NA-001/NA-002/JA-132 (v2.8.0, v2.8.1, v2.8.2 install guidance), NC-001 (v2.12.0), NA-004/NB-005/B-004 (v1.0.0, v0.1.8), NA-008 (v2.7.0),
NA-005 (v2.11.1) and NA-013 (Metadata-only versions). Base: the batch 1 candidate when the update has one, else the Kiro Crew candidate (read only).
The README of v2.12.0 is not a pinned file of aidlc-pinned-files, so it is not cited; NC-001 uses the CHANGELOG only.
Batch 3 (--batch 3, final release prep, WP1): B-004 of v0.1.8 on top of the batch 2 candidate; written to a new directory because stored batch 1 and 2 candidates are
legacy stamped (prompt-contract-v3-s) and are never rewritten. The batch 3 candidate is stamped with the CURRENT generation and verifies without the legacy registry.
Output (unpinned, derived only): docs/ops/phase-1.1-closure-revision-candidates/<update_id>/{record.candidate.json,revision.json} and
closure-summary.json. Append-only: refuses a non-empty output directory.
Usage: python3 scripts/closure_content_revisions.py [--out DIR]
"""
import argparse
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import publish_check as PC  # noqa: E402
from adp import registry as R  # noqa: E402
from adp import revision_contract as RC  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates"
CREW = ROOT / "docs" / "ops" / "phase-1.1-crew-candidates"
NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)

SEMGREP_EN_OLD = "The semgrep entry excludes scanner rules that the line calls noisy; it does not describe disabling security checks."
SEMGREP_EN_NEW = ("The semgrep entry (#311) says only that noisy rules that generate false positives are excluded; "
                  "the CHANGELOG does not say what effect this has on security checking.")
SEMGREP_JA_OLD = "#311 の項目は、ノイズが多いとする scanner のルールを除外するもので、セキュリティチェックを無効にするという趣旨ではなく、そうすることを勧める記述でもありません。"
SEMGREP_JA_NEW = "#311 の項目は、誤検知を生むノイズの多い semgrep のルールを除外するとだけ述べており、これがセキュリティチェックにどのような影響を与えるかは書かれていません。"

SUMMARY_EN_OLD = "The CHANGELOG gives no breaking change, migration step or AWS mention; this does not show compatibility or absence of AWS impact."
SUMMARY_EN_NEW = ("The CHANGELOG gives no breaking change or migration step and does not mention AWS. The README at the same commit says that "
                  "the AIDLC Design Reviewer added in this release uses Claude models via AWS Bedrock, so the missing CHANGELOG mention does not "
                  "show absence of AWS impact. Compatibility is not shown either.")
SUMMARY_JA_OLD = "破壊的変更、移行手順、AWS への言及はなく、これは互換性があることや AWS への影響がないことを示すものではありません。"
SUMMARY_JA_NEW = ("破壊的変更や移行手順の記載はなく、CHANGELOG は AWS に触れていません。ただし同じコミットの README は、このリリースで追加された "
                  "AIDLC Design Reviewer が AWS Bedrock を通じて Claude のモデルを使うと述べているため、CHANGELOG に AWS の記載がないことは "
                  "AWS への影響がないことを示しません。互換性があることも示しません。")

SC010_JA_OLD = "信頼できないリポジトリでは注意が必要です。"
SC010_JA_NEW = "信頼できないリポジトリの場合は、そのリポジトリのフックも実行される可能性があります。"

SC014_JA_OLD = "インストーラーの実行後は、`aidlc update`、`aidlc use`、`aidlc rollback` が通るようになります。"
SC014_JA_NEW = SC014_JA_OLD + "このインストーラーは README にある 1 行のリモートスクリプトで、CHANGELOG はこの 2 種類の PC についてだけ挙げています。"

SC036_JA_OLD = "なお、なくなったのは `--test-run` による経路です。"
SC036_JA_NEW = SC036_JA_OLD + "エージェントが他の手段で承認できなくなったとは、CHANGELOG は述べていません。"

# (update_id) -> (finding ids, rationale per finding, edit function name)
PLAN = {
    "aidlc-release-v1.0.0": {
        "SA-001": "A-017 residual: security-considerations-1 stated that the semgrep exclusion (#311) is not meant to disable security checks. CHANGELOG L19 "
                  "(blob 1d4599de, commit 31edd162) has only the line 'exclude noisy semgrep rules that generate false positives (#311)'. The sentence is "
                  "replaced by a statement of what the line says and that its effect on security checking is not stated (EN and JA).",
        "SA-002": "A-007 / JA-026 residual: the summary said the CHANGELOG has no AWS mention without the README statement at the same commit "
                  "(README.md L734-738, blob 76f5f901, evidence p1, already used by claim aws-developer-impact-3): the Design Reviewer uses Claude models "
                  "via AWS Bedrock. The last summary sentence now says so (EN and JA). No new evidence is added.",
    },
    "aidlc-release-v2.11.1": {
        "SC-010": "JA claim security-considerations-5 said only that caution is needed for untrusted repositories. It now says what EN says: the hooks of an "
                  "untrusted repository could run too. The claim stays INFERENCE with its basis (CHANGELOG L34 at 895a35d8 names hooks in the user's git setup)."},
    "aidlc-release-v2.11.4": {
        "SC-014": "JA claim applicability-5 now says, as EN does, that the installer is a one-line remote script from the README that the CHANGELOG names only for "
                  "the two kinds of Windows PC (CHANGELOG at 61fdb122, Windows paragraph, e10)."},
    "aidlc-tag-v2.1.4": {
        "SC-036": "JA claim applicability-1 now keeps the UNKNOWN that EN states: the CHANGELOG removes only the --test-run route and does not say an agent can "
                  "no longer approve by other means (the 2.1.4 CHANGELOG itself keeps AIDLC_SKIP_ARTIFACT_GUARD=1 as a bypass, e4)."},
}


def replace_once(text, old, new, where):
    if text.count(old) != 1:
        raise SystemExit("STALE_BASE: %s does not contain the expected text exactly once" % where)
    return text.replace(old, new)


def claim(rec, cid):
    return next(c for c in rec["claims"] if c["claim_id"] == cid)


def edit(uid, rec):
    rec = copy.deepcopy(rec)
    if uid == "aidlc-release-v1.0.0":
        t = claim(rec, "security-considerations-1")["text"]
        t["en"] = replace_once(t["en"], SEMGREP_EN_OLD, SEMGREP_EN_NEW, uid + " sec-1 en")
        t["ja"] = replace_once(t["ja"], SEMGREP_JA_OLD, SEMGREP_JA_NEW, uid + " sec-1 ja")
        rec["summary"]["en"] = replace_once(rec["summary"]["en"], SUMMARY_EN_OLD, SUMMARY_EN_NEW, uid + " summary en")
        rec["summary"]["ja"] = replace_once(rec["summary"]["ja"], SUMMARY_JA_OLD, SUMMARY_JA_NEW, uid + " summary ja")
    elif uid == "aidlc-release-v2.11.1":
        t = claim(rec, "security-considerations-5")["text"]
        t["ja"] = replace_once(t["ja"], SC010_JA_OLD, SC010_JA_NEW, uid)
    elif uid == "aidlc-release-v2.11.4":
        t = claim(rec, "applicability-5")["text"]
        t["ja"] = replace_once(t["ja"], SC014_JA_OLD, SC014_JA_NEW, uid)
    elif uid == "aidlc-tag-v2.1.4":
        t = claim(rec, "applicability-1")["text"]
        t["ja"] = replace_once(t["ja"], SC036_JA_OLD, SC036_JA_NEW, uid)
    return rec


def delta_vs_crew(crew, cand):
    """Field-level before (Kiro Crew candidate) and after (this revision) of the closure fixes only."""
    out = []
    for lang in ("en", "ja"):
        if crew["summary"][lang] != cand["summary"][lang]:
            out.append({"field": "summary.%s" % lang, "before": crew["summary"][lang], "after": cand["summary"][lang]})
    cc = {c["claim_id"]: c for c in crew["claims"]}
    for c in cand["claims"]:
        for lang in ("en", "ja"):
            if cc[c["claim_id"]]["text"][lang] != c["text"][lang]:
                out.append({"field": "claims[%s].text.%s" % (c["claim_id"], lang), "before": cc[c["claim_id"]]["text"][lang], "after": c["text"][lang]})
    return out


def parent_of(uid):
    files = PC.registered_revision_paths(str(ROOT / "data"), uid)
    if len(files) != 1:
        raise SystemExit("%s: expected exactly one approved record, found %d" % (uid, len(files)))
    return json.loads(Path(files[0]).read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------------------------------------------------------------------
# Batch 2
# ---------------------------------------------------------------------------------------------------------------------------------------
DEFAULT_OUT2 = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates-r2"
BATCH1 = DEFAULT_OUT

LATER_CL = {"tag": "v2.11.3", "commit": "a8721be3631e6a254cf524ea57e5932aa56b4149", "path": "CHANGELOG.md", "line": 16,
            "blob_sha": "d23f72d39716902a3e41dd64ff4321fbe9ad1732"}
README_V100 = {"commit": "31edd1622284dbcf6c75cd1460f831523b6f2972", "blob_sha": "76f5f901d75635e0fea997d2643d95af49925477",
               "source_content_sha256": "31f7cc2112d60e8d64d47900eec7722fd04dae3ff1ba849393421d273103047d"}


def scope_en(v):
    return ("Scope: this analysis is based on the CHANGELOG section for %s at the pinned commit. It does not cover the whole of the GitHub Release Notes, "
            "so what the Release Notes say is not shown here." % v)


def scope_ja(v):
    return ("分析の範囲: この分析は、固定したコミットにある %s の CHANGELOG セクションに基づいています。GitHub の Release Notes 全体は対象としていないため、"
            "Release Notes に書かれている内容はここでは示されません。" % v)


def hist_en(v):
    return (" This is the upgrade procedure written for %s at that release, not a current recommendation. The %s CHANGELOG does not say whether "
            "installing %s is safe today." % (v, v, v))


def hist_ja(v):
    return ("これは %s のリリース時点で書かれたアップグレード手順であり、現在の推奨ではありません。%s の CHANGELOG は、現時点で %s をインストールしても"
            "安全かどうかを述べていません。" % (v, v, v))


def install_unknown_en(v):
    return ("The %s CHANGELOG does not say whether it is safe to install %s today, and this article did not check it, so the version-pinned install "
            "commands are not advice to install %s. A later release's CHANGELOG (2.11.3, read separately and not the pinned source of this article, "
            "L16) says that the native `aidlc` is built with Bun 1.4.4, which fixes CVE-2026-111497 in the Brotli decoder bundled in Bun, and that a "
            "native `aidlc` 2.11.2 or earlier has the affected decoder built in. That CHANGELOG says to run `aidlc update`. Read the newest release "
            "article before installing." % (v, v, v))


def install_unknown_ja(v):
    return ("%s の CHANGELOG は、現時点で %s をインストールしても安全かどうかを述べておらず、この記事でも確認していません。そのため、バージョンを指定する"
            "インストールコマンドは、%s のインストールを勧めるものではありません。後のリリースの CHANGELOG(2.11.3、別に読んだもので、この記事の固定した"
            "情報源ではありません。L16)は、ネイティブ `aidlc` が Bun 1.4.4 でビルドされ、Bun に同梱された Brotli デコーダーの CVE-2026-111497 が"
            "修正されたこと、また 2.11.2 以前のネイティブ `aidlc` には影響を受けるデコーダーが組み込まれていることを述べています。その CHANGELOG は "
            "`aidlc update` の実行を案内しています。インストールする前に、最新のリリースの記事を読んでください。" % (v, v, v))


def install_basis(v):
    return {"en": "The statement about 2.11.3 comes from CHANGELOG.md L16 at commit %s (blob %s), a later commit than the one pinned for %s. It is "
                  "not an evidence reference of this record and is not mixed with it." % (LATER_CL["commit"], LATER_CL["blob_sha"][:8], v),
            "ja": "2.11.3 についての記述は、コミット %s の CHANGELOG.md L16(blob %s)によるもので、%s で固定したコミットよりも後のものです。この記録の"
                  "根拠参照ではなく、混ぜていません。" % (LATER_CL["commit"], LATER_CL["blob_sha"][:8], v)}


def scope_unknown_en(v):
    return ("This analysis is based on the CHANGELOG section for %s at the pinned commit. The GitHub Release Notes text was not read, so what it says "
            "cannot be determined here, and the missing AWS mention in the CHANGELOG does not show that AWS is unaffected." % v)


def scope_unknown_ja(v):
    return ("この分析は、固定したコミットにある %s の CHANGELOG セクションに基づいています。GitHub の Release Notes の本文は読んでいないため、そこに何が書かれて"
            "いるかはここでは判断できません。また、CHANGELOG に AWS の記載がないことは、AWS への影響がないことを示すものではありません。" % v)


def add_unknown(rec, cid, en, ja, basis_en, basis_ja):
    if any(c["claim_id"] == cid for c in rec["claims"]):
        raise SystemExit("STALE_BASE: %s already has claim %s" % (rec["update_id"], cid))
    rec["claims"].append({"claim_id": cid, "kind": "UNKNOWN", "evidence_refs": [], "text": {"en": en, "ja": ja}, "basis": basis_en,
                          "basis_i18n": {"en": basis_en, "ja": basis_ja}, "checked_sources": ["changelog"],
                          "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"})
    rec["source_metadata"]["analysis"]["sections"]["unknowns"].append(cid)


def quick(rec):
    return rec["source_metadata"]["analysis"]["quick_summary"]


def append_text(obj, en, ja):
    obj["text"]["en"] = obj["text"]["en"] + en
    obj["text"]["ja"] = obj["text"]["ja"] + ja


def mark_install(rec, v, claim_ids, qs_needle, summary_edit):
    """Historical-procedure wording on the claims, the quick summary item and the summary that carry the version-pinned install commands."""
    uid = rec["update_id"]
    for cid in claim_ids:
        append_text(claim(rec, cid), hist_en(v), hist_ja(v))
    hits = [q for q in quick(rec) if qs_needle in q["text"]["en"]]
    if len(hits) != 1:
        raise SystemExit("STALE_BASE: %s quick summary item with %r found %d times" % (uid, qs_needle, len(hits)))
    append_text(hits[0], hist_en(v), hist_ja(v))
    old_en, new_en, old_ja, new_ja = summary_edit
    rec["summary"]["en"] = replace_once(rec["summary"]["en"], old_en, new_en, uid + " summary en")
    rec["summary"]["ja"] = replace_once(rec["summary"]["ja"], old_ja, new_ja, uid + " summary ja")
    b = install_basis(v)
    add_unknown(rec, "unknowns-92", install_unknown_en(v), install_unknown_ja(v), b["en"], b["ja"])


def scope_title_and_quick(rec, v):
    uid = rec["update_id"]
    t = rec["title"]
    t["en"] = replace_once(t["en"], "AI-DLC v%s:" % v, "AI-DLC v%s (based on the CHANGELOG only, not the whole Release Notes):" % v, uid + " title en")
    t["ja"] = replace_once(t["ja"], "AI-DLC v%s:" % v, "AI-DLC v%s(CHANGELOG のみに基づく分析、Release Notes 全体は対象外):" % v, uid + " title ja")
    add_unknown(rec, "unknowns-91", scope_unknown_en(v), scope_unknown_ja(v),
                "Scope statement. The Release Notes are not an enabled source, so nothing here comes from them and nothing is asserted about them.",
                "範囲の説明です。Release Notes は有効な情報源ではないため、ここにある内容はそこから得たものではなく、その内容についての主張もしていません。")
    quick(rec).insert(0, {"kind": "UNKNOWN", "action_needed": "NONE", "claim_ids": ["unknowns-91"],
                          "text": {"en": scope_en(v) + " The missing AWS mention in the CHANGELOG does not show that AWS is unaffected.",
                                   "ja": scope_ja(v) + "CHANGELOG に AWS の記載がないことは、AWS への影響がないことを示すものではありません。"}})


def edit2_v280(rec):
    v = "2.8.0"
    scope_title_and_quick(rec, v)
    s = rec["summary"]
    s["en"] = replace_once(s["en"], "and does not mention AWS.", "and does not mention AWS, which does not show that AWS is unaffected.", "v2.8.0 summary en AWS")
    s["ja"] = replace_once(s["ja"], "AWS には触れていません。", "AWS には触れていません。ただし、これは AWS への影響がないことを示すものではありません。", "v2.8.0 summary ja AWS")
    s["en"] = scope_en(v) + " " + s["en"]
    s["ja"] = scope_ja(v) + s["ja"]
    mark_install(rec, v, ["how-to-use-1", "how-to-use-2"], "install.sh --version 2.8.0", (
        "manual replacement overwrites the copy and the CHANGELOG says nothing on backup.",
        "manual replacement overwrites the copy and the CHANGELOG says nothing on backup." + hist_en(v),
        "手動での置き換えはそのコピーを上書きしますが、バックアップについては CHANGELOG に記載がありません。",
        "手動での置き換えはそのコピーを上書きしますが、バックアップについては CHANGELOG に記載がありません。" + hist_ja(v)))
    return rec


def edit2_v281(rec):
    v = "2.8.1"
    scope_title_and_quick(rec, v)
    s = rec["summary"]
    s["en"] = replace_once(s["en"], "The CHANGELOG does not mention AWS.", "The CHANGELOG does not mention AWS, which does not show that AWS is unaffected.", "v2.8.1 summary en AWS")
    s["ja"] = replace_once(s["ja"], "CHANGELOG は AWS に言及していません。", "CHANGELOG は AWS に言及していません。ただし、これは AWS への影響がないことを示すものではありません。",
                           "v2.8.1 summary ja AWS")
    mark_install(rec, v, ["how-to-use-1"], "install.sh --version 2.8.1", (
        "projects configured by 2.8.0 work after the binary update.", "projects configured by 2.8.0 work after the binary update." + hist_en(v),
        "2.8.0 で設定されたプロジェクトはバイナリの更新後に動作するとしています。", "2.8.0 で設定されたプロジェクトはバイナリの更新後に動作するとしています。" + hist_ja(v)))
    return rec


def edit2_v282(rec):
    v = "2.8.2"
    mark_install(rec, v, ["how-to-use-1"], "install.sh --version 2.8.2", (
        "The CHANGELOG gives `aidlc update` or the install scripts for the upgrade,",
        "The CHANGELOG gives `aidlc update` or the install scripts for the upgrade (a historical procedure, not a current recommendation),",
        "CHANGELOG はアップグレード方法として `aidlc update` またはインストールスクリプトを挙げており、",
        "CHANGELOG はアップグレード方法として `aidlc update` またはインストールスクリプト(当時の手順であり、現在の推奨ではありません)を挙げており、"))
    return rec


def edit2_v212(rec):
    c = claim(rec, "how-to-use-11")
    t = c["text"]
    t["en"] = replace_once(t["en"], "This is an inference. On a copy install, names such as",
                           "This is an inference. On a copy install (the CHANGELOG also says \"a project set up by the copy channel\"), where Bun still loads a "
                           "project's `.env` (a command typed by hand), names such as", "v2.12.0 how-to-use-11 en")
    t["ja"] = replace_once(t["ja"], "`NODE_OPTIONS`、`NODE_TLS_REJECT_UNAUTHORIZED`、`LD_*`、`BASH_ENV` などの名前は、",
                           "コピーインストール(CHANGELOG は「コピーチャネルで設定したプロジェクト」とも述べています)では、Bun がプロジェクトの `.env` を読み込む場合(手で入力した"
                           "コマンドなど)に、`NODE_OPTIONS`、`NODE_TLS_REJECT_UNAUTHORIZED`、`LD_*`、`BASH_ENV` などの名前は、", "v2.12.0 how-to-use-11 ja")
    add_en = " The CHANGELOG does not define a copy install. The README at the pinned commit is not a pinned file of this source, so it is not cited here."
    add_ja = "CHANGELOG は、コピーインストールが何を指すかを定義していません。固定したコミットの README は、この情報源の固定ファイルではないため、ここでは引用していません。"
    c["basis"] = c["basis"] + add_en
    c["basis_i18n"]["en"] = c["basis_i18n"]["en"] + add_en
    c["basis_i18n"]["ja"] = c["basis_i18n"]["ja"] + add_ja
    return rec


def readme_v100_ref(lines):
    from adp import pinning as PIN
    return {"aws_terms": [], "blob_sha": README_V100["blob_sha"], "condition_words": [], "line_end": 5, "line_start": 3, "locator": "README.md:L3-L5",
            "note": "README (NB-005): the 2.0 Preview announcement at the v1.0.0 tag commit.", "path": "README.md",
            "range_sha256": PIN.range_sha256(lines[2:5]), "ref_id": "p3", "reference_type": "LINK", "repo": "awslabs/aidlc-workflows",
            "source_commit_sha": README_V100["commit"], "source_content_sha256": README_V100["source_content_sha256"], "source_id": "aidlc-pinned-files",
            "source_kind": "GIT_FILE", "source_label": "s1", "unit_ids": [], "update_id": "aidlc-release-v1.0.0",
            "url": "https://github.com/awslabs/aidlc-workflows/blob/%s/README.md#L3-L5" % README_V100["commit"]}


def readme_v100_lines():
    """Lines of the README at the pinned v1.0.0 commit, read through gh api GET and checked against the pin (blob SHA and content SHA-256)."""
    import base64
    import hashlib
    import subprocess
    from adp import pinning as PIN
    out = subprocess.run(["gh", "api", "repos/awslabs/aidlc-workflows/contents/README.md?ref=" + README_V100["commit"]], capture_output=True, text=True, check=True)
    raw = base64.b64decode(json.loads(out.stdout)["content"])
    if PIN.git_blob_sha(raw) != README_V100["blob_sha"] or hashlib.sha256(raw).hexdigest() != README_V100["source_content_sha256"]:
        raise SystemExit("PIN_MISMATCH: README at %s is not the pinned file" % README_V100["commit"])
    return raw.decode("utf-8").split("\n")


def edit2_v100(rec, readme_lines):
    uid = "aidlc-release-v1.0.0"
    if any(e["ref_id"] == "p3" for e in rec["evidence_references"]):
        raise SystemExit("STALE_BASE: %s already has p3" % uid)
    rec["evidence_references"].append(readme_v100_ref(readme_lines))
    # NA-004: subject and source scope of the AWS wording
    c = claim(rec, "aws-developer-impact-1")["text"]
    c["en"] = replace_once(c["en"], "for the resiliency extension and the traceability tool, no AWS connection was found in the sources read.",
                           "the README ranges read (L734-L738 and L686-L689) do not link the resiliency extension or the traceability tool to AWS. The rest of "
                           "the README and the tools themselves were not read, so this does not show that they have no AWS connection.", uid + " aws-1 en")
    c["ja"] = replace_once(c["ja"], "resiliency 拡張機能と traceability ツールについては、読んだ情報源に AWS との関係は見つかりませんでした。",
                           "読んだ README の範囲(L734-L738 と L686-L689)は、resiliency 拡張機能と traceability ツールを AWS と結び付けていません。README のそれ以外の部分と"
                           "ツール自体は読んでいないため、これらに AWS との関係がないことを示すものではありません。", uid + " aws-1 ja")
    q = quick(rec)[6]
    q["text"]["en"] = replace_once(q["text"]["en"], "so that tool depends on AWS; whether the resiliency extension relates to AWS workloads is not stated.",
                                   "so, according to the README, that tool uses AWS Bedrock; whether the resiliency extension relates to AWS workloads is not stated. "
                                   "Only the README ranges cited here were read, so other parts of the README or the tools may say more about AWS.", uid + " qs6 en")
    q["text"]["ja"] = replace_once(q["text"]["ja"], "このツールは AWS に依存します。resiliency 拡張機能が AWS のワークロードに関係するかどうかは書かれていません。",
                                   "README によれば、このツールは AWS Bedrock を使います。resiliency 拡張機能が AWS のワークロードに関係するかどうかは書かれていません。"
                                   "読んだのはここで引用した README の範囲だけで、README のほかの部分やツールには AWS についてさらに書かれている可能性があります。", uid + " qs6 ja")
    # NB-005: the Alpha caution, from the README of the same pinned commit
    k = claim(rec, "constraints-1")
    k["text"]["en"] = k["text"]["en"] + (" The README at the same commit announces \"2.0 (Preview)\" as a Preview release and says that feedback will shape \"the path to GA\" "
                                         "(L3-L5). This caution comes from the README. It does not use the word alpha, so whether \"alpha\" and \"Preview\" name the same "
                                         "status is not stated.")
    k["text"]["ja"] = k["text"]["ja"] + ("同じコミットの README は、「2.0 (Preview)」を Preview リリースとして告知し、フィードバックが「GA への道筋」を形作ると述べています(L3-L5)。"
                                         "この注意は README によるものです。README は alpha という語を使っていないため、「alpha」と「Preview」が同じ状態を指すかどうかは書かれていません。")
    k["evidence_refs"] = k["evidence_refs"] + ["p3"]
    return rec


def edit2_v018(rec):
    q = quick(rec)[7]
    q["text"]["en"] = q["text"]["en"] + (" The experimental label and shell-access requirement of agent-driven setup (first item) come from the README at the same commit; "
                                         "that safety caution is separate from the missing compatibility information.")
    q["text"]["ja"] = q["text"]["ja"] + ("エージェント主導のセットアップが実験的であることとシェルへのアクセスが必要なこと(最初の項目)は、同じコミットの README によるものです。"
                                         "この安全上の注意は、互換性に関する情報が書かれていないこととは別の事柄です。")
    return rec


def edit2_v270(rec):
    for cid in ["specific-changes-%d" % i for i in range(2, 10)] + ["security-considerations-1", "security-considerations-2"]:
        c = claim(rec, cid)
        if c.get("scope") != "CHANGED_IN_VERSION":
            raise SystemExit("STALE_BASE: v2.7.0 %s scope is %r" % (cid, c.get("scope")))
        c["scope"] = "EXISTING_CONTEXT"
    return rec


def edit2_v2111(rec):
    s = rec["summary"]
    s["en"] = replace_once(s["en"], "a plugin build names the host plugin and its catalogue differently, so a script that installs the output as `aidlc-<name>@aidlc-plugins` must change;",
                           "the build of a plugin AI-DLC does not ship names its host plugin and catalogue differently, so a script that installs its output as "
                           "`aidlc-<name>@aidlc-plugins` must change;", "v2.11.1 summary en")
    s["ja"] = replace_once(s["ja"], "プラグインのビルドはホストのプラグインとカタログの名前の付け方が変わったため、出力を `aidlc-<name>@aidlc-plugins` としてインストールするスクリプトは変更が必要です。",
                           "AI-DLC が同梱していないプラグインのビルドは、ホストのプラグインとカタログの名前の付け方が変わったため、そのビルドの出力を `aidlc-<name>@aidlc-plugins` として"
                           "インストールするスクリプトは変更が必要です。AI-DLC 自身のプラグインの名前は変わりません。", "v2.11.1 summary ja")
    return rec


PLAN2 = {
    "aidlc-release-v0.1.8": {
        "B-004": "EN-020 part of B-004: the compatibility item of the quick summary now says that the experimental label and shell-access requirement of agent-driven "
                 "setup come from the README at the same commit and are separate from the missing compatibility information. The README caveats of EN-018, EN-019, "
                 "EN-023 and EN-025 were already in the Kiro Crew candidates. The release-body parts (EN-030, EN-080, EN-085) need a source scope decision."},
    "aidlc-release-v1.0.0": {
        "NA-004": "AWS wording: aws-developer-impact-1 said that no AWS connection was found in the sources read for the resiliency extension and the traceability "
                  "tool, although only README L734-738 and L686-689 were read, and quick summary item 6 said the Design Reviewer 'depends on AWS'. The subject (the CHANGELOG, "
                  "the README ranges read) and the source scope are now named and the dependency claim is attributed to the README.",
        "NB-005": "Alpha caution: constraints-1 now carries the README statement of the same pinned commit (L3-L5, blob 76f5f901, new reference p3) that 2.0 is a Preview "
                  "release and that feedback shapes the path to GA, and says the README does not use the word alpha.",
        "B-004": "Safety statements of the README (Preview, experimental Design Reviewer with AWS Bedrock, extension disclaimers) are separated from what the CHANGELOG says "
                 "and from what was not read; the claim that the tool 'depends on AWS' is replaced by 'according to the README, uses AWS Bedrock'."},
    "aidlc-release-v2.11.1": {
        "NA-005": "The summary said a plugin build names the host plugin and catalogue differently without the condition of claim applicability-2 and specific-changes-12: it "
                  "concerns a plugin that AI-DLC does not ship, and AI-DLC's own plugins keep their names. Both languages now carry the condition."},
    "aidlc-release-v2.12.0": {
        "NC-001": "how-to-use-11: the copy install condition is restored in JA (it was missing) and aligned in EN: a copy install, and only where Bun still loads a project's "
                  "`.env` (CHANGELOG L93 and L133 at a278ff75). The README at that commit defines the manual-copy path but is not a pinned file of aidlc-pinned-files, so it is "
                  "not cited; the basis says so."},
    "aidlc-release-v2.7.0": {
        "NA-008": "Cumulative claims: 2.7.0 leaves runtime behavior unchanged from 2.6.124, so the claims that describe the contents of the 2.6.x cycle (specific-changes-2 to "
                  "specific-changes-9, security-considerations-1 and security-considerations-2) are now scope EXISTING_CONTEXT. Upgrade steps and breaking items stay "
                  "CHANGED_IN_VERSION. The audit's list of the 40 claims is not available, so this is a rule-based classification for human review."},
    "aidlc-release-v2.8.0": {
        "NB-001": "Scope: title, summary and quick summary say that the analysis is based on the CHANGELOG and does not cover the whole Release Notes; the missing AWS mention "
                  "is stated as not showing that AWS is unaffected. No Release Notes text is used and no new fact is added (also B-001 and EN-004).",
        "NA-001": "Install guidance: how-to-use-1, how-to-use-2, the summary and the quick summary item are marked as the procedure written for 2.8.0, not a current recommendation; "
                  "a new UNKNOWN claim says that the safety of installing 2.8.0 today is not stated or checked and points to the 2.11.3 CHANGELOG L16 (CVE-2026-111497, native "
                  "aidlc 2.11.2 or earlier, fixed with Bun 1.4.4 in 2.11.3), attributed as a later commit."},
    "aidlc-release-v2.8.1": {
        "NB-002": "Scope: title and quick summary say that the analysis is based on the CHANGELOG and does not cover the whole Release Notes (the summary already did); the AWS "
                  "silence is stated as not showing that AWS is unaffected. The finding is not marked closed (also B-002 and EN-005).",
        "NA-002": "Install guidance of 2.8.1: how-to-use-1, the summary and the quick summary item are marked as a historical procedure; a new UNKNOWN claim says the safety of "
                  "installing 2.8.1 today is not stated or checked and cites the 2.11.3 CHANGELOG L16 as a later commit.",
        "JA-132": "The text of JA-132 is in prior/audits/phase-1.1/FINAL_REPORT_JA.md (aidlc-release-v2.8.1, how-to-use-1 and the quick summary): the pinned install command could "
                  "install a version with the Bun Brotli decoder (CVE-2026-111497). The identifier, the affected native aidlc 2.11.2 or earlier and the fix in 2.11.3 are verified "
                  "against CHANGELOG.md L16 at a8721be3 (blob d23f72d3). The article now says it is a historical procedure and not advice to install 2.8.1."},
    "aidlc-release-v2.8.2": {
        "NA-002": "Install guidance of 2.8.2: how-to-use-1, the summary and the quick summary item are marked as a historical procedure; a new UNKNOWN claim says the safety of "
                  "installing 2.8.2 today is not stated or checked and cites the 2.11.3 CHANGELOG L16 as a later commit."},
}

EDITS2 = {"aidlc-release-v0.1.8": edit2_v018, "aidlc-release-v2.11.1": edit2_v2111, "aidlc-release-v2.12.0": edit2_v212, "aidlc-release-v2.7.0": edit2_v270,
          "aidlc-release-v2.8.0": edit2_v280, "aidlc-release-v2.8.1": edit2_v281, "aidlc-release-v2.8.2": edit2_v282}


def edit2(uid, rec, readme_lines=None):
    rec = copy.deepcopy(rec)
    if uid == "aidlc-release-v1.0.0":
        return edit2_v100(rec, readme_lines)
    return EDITS2[uid](rec)


def base_of(uid):
    p = BATCH1 / uid / "record.candidate.json"
    if not p.exists():
        p = CREW / uid / "record.candidate.json"
    return json.loads(p.read_text(encoding="utf-8"))


def field_delta(base, cand):
    """Field-level before and after of this batch against its base (batch 1 candidate or Crew candidate)."""
    out = []
    for f in ("title", "summary"):
        for lang in ("en", "ja"):
            if base[f][lang] != cand[f][lang]:
                out.append({"field": "%s.%s" % (f, lang), "before": base[f][lang], "after": cand[f][lang]})
    bq, cq = base["source_metadata"]["analysis"].get("quick_summary") or [], cand["source_metadata"]["analysis"].get("quick_summary") or []
    if bq != cq:
        out.append({"field": "analysis.quick_summary", "before": bq, "after": cq})
    bc = {c["claim_id"]: c for c in base["claims"]}
    for c in cand["claims"]:
        b = bc.get(c["claim_id"])
        if b is None:
            out.append({"field": "claims[%s]" % c["claim_id"], "before": None, "after": c})
            continue
        for f in ("kind", "scope", "text", "evidence_refs", "basis", "basis_i18n"):
            if b.get(f) != c.get(f):
                out.append({"field": "claims[%s].%s" % (c["claim_id"], f), "before": b.get(f), "after": c.get(f)})
    be = {e["ref_id"] for e in base["evidence_references"]}
    for e in cand["evidence_references"]:
        if e["ref_id"] not in be:
            out.append({"field": "evidence_references[%s]" % e["ref_id"], "before": None, "after": e})
    return out


def main2(out, readme_lines=None, fetch=None):
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    summary = {"schema": "adp-closure-revision-summary/2", "generated_for": "FEAT-002 reopened", "revisions": [], "blocked": [], "metadata_only": []}
    if readme_lines is None:
        readme_lines = readme_v100_lines()
    for uid, rationale in sorted(PLAN2.items()):
        base = base_of(uid)
        res = RC.generate_revision(parent_of(uid), edit2(uid, base, readme_lines), sorted(rationale), rationale, reg, NOW)
        v = res["revision"]["verification"]
        row = {"update_id": uid, "base": "batch1" if (BATCH1 / uid).exists() else "crew", "finding_ids": sorted(rationale), "verdict": v["verdict"],
               "blocking_checks": v["blocking_checks"], "review_checks": v["review_checks"], "revision_hash": res["revision"]["revision_hash"],
               "artifact_sha256": res["revision"]["artifact_sha256"], "claim_ids": res["revision"]["claim_ids"], "delta_vs_base": field_delta(base, res["candidate"])}
        if res["proceed"]:
            RC.write_revision(str(out), res)
            summary["revisions"].append(row)
        else:
            summary["blocked"].append(row)
        print(uid, v["verdict"], v["blocking_checks"], v["review_checks"])
    summary["metadata_only"] = write_metadata_only(out, fetch or fetch_changelog)
    out.mkdir(parents=True, exist_ok=True)
    (out / "closure-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if not summary["blocked"] else 1


# ---------------------------------------------------------------------------------------------------------------------------------------
# NA-013: Metadata-only revision candidates (follow-up CHANGELOG evidence of the versions that have no section at their own tag commit)
# ---------------------------------------------------------------------------------------------------------------------------------------
MO_SCHEMA = "adp-closure-metadata-only-candidate/1"
MO_VERSIONS = ["v0.1.0", "v0.1.1", "v0.1.2", "v0.1.3", "v0.1.4", "v0.1.5", "v0.1.6"]
# tag commits of the later versions, in order (the same commits as the approved records and the pinned files of those versions)
LATER_TAGS = [("v0.1.1", "b0ebbb2e5a0272a83b2980b1c350c02ff360af12"), ("v0.1.2", "534ad7fdd39c6fd2277e7066b4944629a06f9779"),
              ("v0.1.3", "585a92a6921d381a4e0163d646cf4b01709074ce"), ("v0.1.4", "768df566ec1e2fb7bef5c1321f09d4db5f77462d"),
              ("v0.1.5", "c86b663f3b5fa82d342577704897691a3ccc0744"), ("v0.1.6", "4e3f7a06930a9e1766d1530212c764d17372c576"),
              ("v0.1.7", "2556c507641656290e66399d1b52e676e28c44c0"), ("v0.1.8", "9491deae33e697036d5c44d574c10d405f62e5f4"),
              ("v1.0.0", "31edd1622284dbcf6c75cd1460f831523b6f2972"), ("v1.0.1", "e49341dbeb8af82758dd85e96ed7fe9bcf38a447")]
HEAD_RE = r"^## \[(\d+\.\d+\.\d+)\]"


def fetch_changelog(commit):
    """(blob_sha, raw bytes) of CHANGELOG.md at a commit through gh api GET, or None when the file is absent at that commit."""
    import base64
    import subprocess
    p = subprocess.run(["gh", "api", "repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=" + commit], capture_output=True, text=True)
    if p.returncode != 0:
        if "404" in p.stdout + p.stderr or "Not Found" in p.stdout + p.stderr:
            return None
        raise SystemExit("FETCH_FAILED: %s" % (p.stderr or p.stdout)[:200])
    body = json.loads(p.stdout)
    return body["sha"], base64.b64decode(body["content"])


def section_range(lines, version):
    """(first, last) 1-based line numbers of the `## [version]` section: the heading through the last non-blank line before the next `## [` heading."""
    import re
    first = None
    for i, ln in enumerate(lines):
        m = re.match(HEAD_RE, ln)
        if m and m.group(1) == version:
            first = i + 1
            break
    if first is None:
        return None
    last = len(lines)
    for j in range(first, len(lines)):
        if re.match(r"^## \[", lines[j]):
            last = j
            break
    while last > first and not lines[last - 1].strip():
        last -= 1
    return first, last


def mo_text(version, own, later):
    en = ("No analysis. %s has no CHANGELOG section at its own tag commit %s (%s). A later CHANGELOG has one: tag %s, commit %s, CHANGELOG.md L%d-L%d (blob %s). "
          "That section was not analyzed, because this site analyzes the one CHANGELOG pinned for each version; whether to analyze from the later commit is a human decision."
          % (version, own["commit"][:8], own["state_en"], later["tag"], later["commit"][:8], later["line_start"], later["line_end"], later["blob_sha"][:8]))
    ja = ("分析なし。%s には、そのタグのコミット %s(%s)に CHANGELOG のセクションがありません。後のコミットの CHANGELOG にはセクションがあります: タグ %s、コミット %s、"
          "CHANGELOG.md の L%d-L%d(blob %s)。このサイトは各バージョンについて固定した 1 つの CHANGELOG を分析するため、このセクションは分析していません。後のコミットから"
          "分析するかどうかは、人が判断します。"
          % (version, own["commit"][:8], own["state_ja"], later["tag"], later["commit"][:8], later["line_start"], later["line_end"], later["blob_sha"][:8]))
    return {"en": en, "ja": ja}


def build_metadata_only(version, record, fetch=fetch_changelog):
    """Candidate for one Metadata-only version. The version's own tag commit and the later commit are kept apart in two blocks."""
    import hashlib
    from adp import pinning as PIN
    bare = version.lstrip("v")
    own_commit = record["commit_sha"]
    own_got = fetch(own_commit)
    if own_got is None:
        own = {"commit": own_commit, "changelog": "ABSENT", "blob_sha": None, "file_sha256": None, "has_section": False,
               "state_en": "no CHANGELOG.md", "state_ja": "CHANGELOG.md なし"}
    else:
        if section_range(own_got[1].decode("utf-8").split("\n"), bare):
            raise SystemExit("OWN_COMMIT_HAS_SECTION: %s" % version)
        own = {"commit": own_commit, "changelog": "NO_SECTION", "blob_sha": own_got[0], "file_sha256": hashlib.sha256(own_got[1]).hexdigest(), "has_section": False,
               "state_en": "CHANGELOG.md without this version", "state_ja": "このバージョンのない CHANGELOG.md"}
    order = [t for t, _ in LATER_TAGS]
    later = None
    for tag, commit in LATER_TAGS[order.index(version) + 1:] if version in order else LATER_TAGS:
        got = fetch(commit)
        if got is None:
            continue
        lines = got[1].decode("utf-8").split("\n")
        rng = section_range(lines, bare)
        if rng:
            later = {"tag": tag, "commit": commit, "path": "CHANGELOG.md", "blob_sha": got[0], "file_sha256": hashlib.sha256(got[1]).hexdigest(),
                     "heading": lines[rng[0] - 1].strip(), "line_start": rng[0], "line_end": rng[1], "range_sha256": PIN.range_sha256(lines[rng[0] - 1:rng[1]]),
                     "url": PIN.permalink("awslabs/aidlc-workflows", commit, "CHANGELOG.md", rng[0], rng[1])}
            break
    if later is None:
        raise SystemExit("NO_FOLLOW_UP_SECTION: %s" % version)
    text = mo_text(version, own, later)
    doc = {"schema": MO_SCHEMA, "update_id": record["update_id"], "version": version, "record_kind": "METADATA_ONLY", "analysis_state": "NOT_ANALYZED",
           "release_classification": record["release_classification"], "review_status": "REVIEW_REQUIRED", "approval_state": "CANDIDATE_UNAPPROVED",
           "finding_ids": ["NA-013"], "parent_content_sha256": record["content_sha256"],
           "own_tag_commit": {k: v for k, v in own.items() if not k.startswith("state_")}, "follow_up_changelog": later,
           "unanalyzed_reason": {"code": record["reason_not_analyzable"]["code"],
                                 "en": "The version is not analyzed under the one-commit-per-version policy; the follow-up section is evidence of where the CHANGELOG text is, not an analysis.",
                                 "ja": "1 バージョンにつき 1 コミットを分析する方針のため、このバージョンは分析していません。後のコミットのセクションは CHANGELOG の本文の所在を示す"
                                       "証拠であり、分析ではありません。"},
           "display_text": text,
           "rule": "own_tag_commit and follow_up_changelog are different commits and are never merged; nothing of the later section's content is stated"}
    doc["candidate_hash"] = hashlib.sha256(json.dumps({k: v for k, v in doc.items() if k != "candidate_hash"}, sort_keys=True, ensure_ascii=False,
                                                      separators=(",", ":")).encode("utf-8")).hexdigest()
    return doc


def write_metadata_only(out, fetch=fetch_changelog):
    rows = []
    for v in MO_VERSIONS:
        uid = "aidlc-metadata-only-" + v
        files = PC.registered_revision_paths(str(ROOT / "data"), uid)
        if len(files) != 1:
            raise SystemExit("%s: expected exactly one approved record" % uid)
        doc = build_metadata_only(v, json.loads(Path(files[0]).read_text(encoding="utf-8")), fetch)
        d = out / "metadata-only"
        d.mkdir(parents=True, exist_ok=True)
        (d / (uid + ".candidate.json")).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        rows.append({"update_id": uid, "later_tag": doc["follow_up_changelog"]["tag"], "later_commit": doc["follow_up_changelog"]["commit"],
                     "candidate_hash": doc["candidate_hash"]})
    return rows


# ---------------------------------------------------------------------------------------------------------------------------------------
# Batch 3 (final release prep, WP1): limited fixes on top of the latest candidate; a new directory, nothing stored is rewritten
# ---------------------------------------------------------------------------------------------------------------------------------------
DEFAULT_OUT3 = ROOT / "docs" / "ops" / "phase-1.1-final-release-candidates"
BATCH2 = DEFAULT_OUT2

V018_SUM_EN_OLD = "what the agent runs and with which permissions or approvals is not stated."
V018_SUM_EN_NEW = ("the CHANGELOG does not say what the agent runs or with which permissions or approvals. The README at the same commit labels an experimental "
                   "AI-assisted setup that needs an agent with shell access, and its prompt has the agent run `curl`, `unzip -o` and `rm -rf` with no approval step described.")
V018_SUM_JA_OLD = "エージェントが何を実行するのか、どのような権限や承認が必要なのかは書かれていません。"
V018_SUM_JA_NEW = ("CHANGELOG には、エージェントが何を実行するのか、どのような権限や承認が必要なのかは書かれていません。同じコミットの README は、実験的な AI 支援セットアップを挙げ、"
                   "シェルへのアクセスがあるエージェントが必要で、そのプロンプトはエージェントに `curl`、`unzip -o`、`rm -rf` を実行させ、承認の手順は述べていません。")
V018_CLAIM_EN_OLD = " The README does not describe an approval step before these commands."
V018_CLAIM_EN_NEW = V018_CLAIM_EN_OLD + " The prompt fetches whichever release is the latest when it runs, which is not necessarily 0.1.8."
V018_CLAIM_JA_OLD = "README は、これらのコマンドの前の承認の手順を述べていません。"
V018_CLAIM_JA_NEW = V018_CLAIM_JA_OLD + "このプロンプトは、実行した時点で最新のリリースを取得するため、0.1.8 とは限りません。"


def edit3_v018(rec):
    s = rec["summary"]
    s["en"] = replace_once(s["en"], V018_SUM_EN_OLD, V018_SUM_EN_NEW, "v0.1.8 summary en")
    s["ja"] = replace_once(s["ja"], V018_SUM_JA_OLD, V018_SUM_JA_NEW, "v0.1.8 summary ja")
    t = claim(rec, "specific-changes-13")["text"]
    t["en"] = replace_once(t["en"], V018_CLAIM_EN_OLD, V018_CLAIM_EN_NEW, "v0.1.8 specific-changes-13 en")
    t["ja"] = replace_once(t["ja"], V018_CLAIM_JA_OLD, V018_CLAIM_JA_NEW, "v0.1.8 specific-changes-13 ja")
    return rec


PLAN3 = {
    "aidlc-release-v0.1.8": {
        "B-004": "The summary said the CHANGELOG does not state the permissions or approvals of agent-driven setup, without the README caution of the same pinned commit "
                 "(README.md L735-L755, evidence p1 and p2, already cited by specific-changes-13): an experimental workflow that needs an agent with shell access, whose prompt "
                 "runs curl, unzip -o and rm -rf and describes no approval step. Both languages of the summary now carry it, and specific-changes-13 says the prompt fetches the "
                 "latest release when it runs, not necessarily 0.1.8. No new source and no new evidence reference."},
}
EDITS3 = {"aidlc-release-v0.1.8": edit3_v018}


def edit3(uid, rec):
    return EDITS3[uid](copy.deepcopy(rec))


def main3(out):
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    summary = {"schema": "adp-closure-revision-summary/3", "generated_for": "final release prep WP1", "revisions": [], "blocked": []}
    for uid, rationale in sorted(PLAN3.items()):
        base = json.loads((BATCH2 / uid / "record.candidate.json").read_text(encoding="utf-8"))
        res = RC.generate_revision(parent_of(uid), edit3(uid, base), sorted(rationale), rationale, reg, NOW)
        v = res["revision"]["verification"]
        row = {"update_id": uid, "base": "closure-r2", "finding_ids": sorted(rationale), "verdict": v["verdict"], "blocking_checks": v["blocking_checks"],
               "review_checks": v["review_checks"], "revision_hash": res["revision"]["revision_hash"], "artifact_sha256": res["revision"]["artifact_sha256"],
               "claim_ids": res["revision"]["claim_ids"], "delta_vs_base": field_delta(base, res["candidate"])}
        if res["proceed"]:
            RC.write_revision(str(out), res)
            summary["revisions"].append(row)
        else:
            summary["blocked"].append(row)
        print(uid, v["verdict"], v["blocking_checks"], v["review_checks"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "closure-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if not summary["blocked"] else 1


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--batch", type=int, choices=(1, 2, 3), default=1)
    args = ap.parse_args(argv)
    if args.batch == 3:
        return main3(Path(args.out or DEFAULT_OUT3))
    if args.batch == 2:
        return main2(Path(args.out or DEFAULT_OUT2))
    out = Path(args.out or DEFAULT_OUT)
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    summary = {"schema": "adp-closure-revision-summary/1", "generated_for": "FEAT-002", "revisions": [], "blocked": []}
    for uid, rationale in sorted(PLAN.items()):
        crew = json.loads((CREW / uid / "record.candidate.json").read_text(encoding="utf-8"))
        res = RC.generate_revision(parent_of(uid), edit(uid, crew), sorted(rationale), rationale, reg, NOW)
        v = res["revision"]["verification"]
        row = {"update_id": uid, "finding_ids": sorted(rationale), "verdict": v["verdict"], "blocking_checks": v["blocking_checks"],
               "review_checks": v["review_checks"], "revision_hash": res["revision"]["revision_hash"],
               "artifact_sha256": res["revision"]["artifact_sha256"], "claim_ids": res["revision"]["claim_ids"],
               "closure_delta_vs_crew_candidate": delta_vs_crew(crew, res["candidate"])}
        if res["proceed"]:
            RC.write_revision(str(out), res)
            summary["revisions"].append(row)
        else:
            summary["blocked"].append(row)
        print(uid, v["verdict"], v["blocking_checks"])
    out.mkdir(parents=True, exist_ok=True)
    (out / "closure-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0 if not summary["blocked"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
