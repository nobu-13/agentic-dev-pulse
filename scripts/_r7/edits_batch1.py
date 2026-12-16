"""r7 batch 1: the 14 OPEN_FIXABLE_NOT_REACHED findings (text part) and the tag-only status/date statements."""
import re

from edits_lib import Rec

LOOKUP_DATE = "2026-12-13"


def tag_only(recs):
    """Tag-only records: the status statement says what was checked, and the CHANGELOG heading date is no longer called "not a publication date".

    Checked on LOOKUP_DATE: GET /repos/awslabs/aidlc-workflows/releases/tags/<tag> returned 404 for every tag below (stored in the r7 evidence).
    """
    spec = {
        "v2.1.1": (None, "unknowns-2", ""), "v2.1.2": ("applicability-2", "unknowns-1", ""), "v2.1.3": (None, "unknowns-4", ""),
        "v2.1.4": ("specific-changes-6", "unknowns-1", ""), "v2.1.5": (None, "unknowns-2", ""), "v2.1.6": ("compatibility-2", "unknowns-4", ""),
        "v2.1.7": ("constraints-2", "unknowns-2", "stable"), "v2.2.0": ("constraints-5", "unknowns-2", ""), "v2.3.0": ("applicability-2", "unknowns-3", ""),
        "v2.6.18": ("constraints-2", "unknowns-1", "maturity"),
    }
    for v, (status_id, unk_id, extra) in spec.items():
        uid = "aidlc-tag-" + v
        r = recs.setdefault(uid, Rec(uid))
        head = next(l for l in (r.line(n) for n in (4, 5)) if l.startswith("## [%s]" % v[1:]))
        date = head.rsplit(" - ", 1)[1].strip()
        status_en = ("%s is a tag only. On %s the repository's GitHub Releases lookup for tag %s returned \"not found\" (HTTP 404), so no GitHub Release was found for it. "
                     "The linked page is the tag's commit page; by itself it does not show that no Release exists." % (v, LOOKUP_DATE, v))
        status_ja = ("%s はタグのみの版である。%s に、リポジトリの GitHub Releases でタグ %s を照会したところ「見つからない」(HTTP 404)で、GitHub Release は確認できなかった。"
                     "リンク先はタグの commit ページで、それだけでは Release がないことは示せない。" % (v, LOOKUP_DATE, v))
        if extra == "stable":
            status_en += " Whether it is considered stable or a pre-release is not stated."
            status_ja += "安定版かプレリリースかは記載がない。"
        if extra == "maturity":
            status_en += " The CHANGELOG gives no maturity classification (stable or pre-release)."
            status_ja += "CHANGELOG には成熟度の区分(安定版かプレリリースか)の記載がない。"
        if status_id:
            r.set_text(status_id, "en", status_en)
            r.set_text(status_id, "ja", status_ja)
            r.set_scope(status_id, None)
        else:
            tmpl_src = next(s for s in r.data["source_references"] if s["source_id"] == "aidlc-tags")
            r.add_ref({"locator": "github-tag-commit-metadata:status-and-date", "ref_id": "e2", "reference_type": "LINK", "retrieved_at": tmpl_src["retrieved_at"],
                       "source_content_sha256": tmpl_src["content_sha256"], "source_id": "aidlc-tags", "source_kind": "TAG_META", "source_label": "release-metadata",
                       "update_id": uid, "url": "https://github.com/awslabs/aidlc-workflows/commit/" + tmpl_src["tag_commit_sha"]})
            n = len(r.analysis["sections"]["constraints"]) + 1
            r.add_claim("constraints", "constraints-%d" % n, "FACT", None, ["e2"], status_en, status_ja)
        unk_en = ("The publication date is unknown. The CHANGELOG heading of this version shows %s, but the CHANGELOG does not say that this is the publication date, "
                  "and the tag has no GitHub Release date." % date)
        unk_ja = ("公開日は不明である。この版の CHANGELOG 見出しには %s とあるが、CHANGELOG はこれを公開日とは述べておらず、タグには GitHub Release の日付もない。" % date)
        r.set_text(unk_id, "en", unk_en)
        r.set_text(unk_id, "ja", unk_ja)


def v018(recs):
    r = recs.setdefault("aidlc-release-v0.1.8", Rec("aidlc-release-v0.1.8"))
    # JA-023 / EN-126 / JA-022
    for cid in ("specific-changes-3", "specific-changes-4", "specific-changes-5", "specific-changes-6", "specific-changes-7", "specific-changes-8"):
        r.prefix(cid, "Upstream repository CI (the repository's own workflows, not a feature of the installed rules): ",
                 "上流リポジトリ(awslabs/aidlc-workflows)自身の CI について(インストールして使うルールの機能ではない): ")
    r.qs_set("Agent-driven setup was added", action="RECOMMENDED", claim_ids=["specific-changes-1", "specific-changes-2", "how-to-use-1"],
             en="Agent-driven setup was added, with the stated aim of dropping the manual steps, and extension opt-in prompts are presented in the user's conversation language. "
                "If you run the manual setup steps yourself, check what replaces them.",
             ja="エージェント駆動のセットアップが追加され、手動の手順をなくすことが目的とされています。拡張機能のオプトイン確認は利用者の会話言語で表示されます。"
                "手動のセットアップ手順を使っている場合は、置き換わる内容を確認してください。")
    r.qs_set("A security scanners workflow", claim_ids=["specific-changes-3", "specific-changes-4"],
             en="Upstream repository CI: a security scanners workflow and a trend report PR comment were added.",
             ja="上流リポジトリの CI: セキュリティスキャナのワークフローと、トレンドレポートの PR コメント投稿が追加されました。")
    r.qs_add("Scope and details of the security scanners workflow and the trend report PR comment cannot be determined from the CHANGELOG.",
             "セキュリティスキャナのワークフローとトレンドレポートの PR コメントについて、対象範囲や詳細は CHANGELOG からは判断できません。",
             ["unknowns-3"], "NONE", kind="UNKNOWN")
    r.qs_set("The CodeBuild action was updated", en="Upstream repository CI: the CodeBuild action was updated and a trigger was added, and forks skip CodeBuild. "
             "These are changes to the upstream repository's own workflows, and the CHANGELOG does not say they affect a user's environment.",
             ja="上流リポジトリの CI: CodeBuild のアクションが更新されてトリガーが追加され、フォークでは CodeBuild がスキップされます。"
                "これらは上流リポジトリ自身のワークフローの変更で、利用者の環境に影響するとは CHANGELOG に書かれていません。")
    r.qs_set("PR head branch detection", en="Upstream repository CI: PR head branch detection was restored and the tag creation process in the tag-on-merge workflow was modified.",
             ja="上流リポジトリの CI: PR ヘッドブランチ検出の復元と、tag-on-merge ワークフローのタグ作成処理の変更が入りました。")


def v017(recs):
    r = recs.setdefault("aidlc-release-v0.1.7", Rec("aidlc-release-v0.1.7"))
    # EN-124: developer tooling is named as such
    r.prefix("specific-changes-5", "Upstream repository CI and developer tooling: ", "上流リポジトリの CI と開発者向けツールについて: ")
    r.prefix("specific-changes-10", "Upstream repository developer tooling: ", "上流リポジトリの開発者向けツールについて: ")


def v100(recs):
    r = recs.setdefault("aidlc-release-v1.0.0", Rec("aidlc-release-v1.0.0"))
    # EN-024: the product is named as in the project README glossary entry, and the CHANGELOG's own spelling is marked
    r.summary("en", "The AI-DLC v1.0.0 CHANGELOG", "The CHANGELOG for AI-DLC (AI-Driven Development Life Cycle) v1.0.0")
    r.summary("en", "support for AIDLC v2 alpha and Codex OpenAI", "support for AIDLC v2 alpha and for Codex OpenAI (the CHANGELOG's spelling; the product is named OpenAI Codex)")
    r.summary("ja", "AI-DLC v1.0.0 の CHANGELOG は", "AI-DLC (AI-Driven Development Life Cycle) v1.0.0 の CHANGELOG は")
    r.summary("ja", "Codex OpenAI への対応", "Codex OpenAI(CHANGELOG の表記。製品名は OpenAI Codex)への対応")
    r.replace("specific-changes-2", "en", "added support for Codex OpenAI (#153)", "added support for Codex OpenAI (#153; the CHANGELOG's spelling, the product is named OpenAI Codex)")
    r.replace("specific-changes-2", "ja", "Codex OpenAI への対応が追加された", "Codex OpenAI(CHANGELOG の表記。製品名は OpenAI Codex)への対応が追加された")
    r.replace("applicability-2", "en", "Codex OpenAI support to users who run AI-DLC with Codex OpenAI", "Codex OpenAI (OpenAI Codex) support to users who run AI-DLC with OpenAI Codex")
    r.replace("applicability-2", "ja", "Codex OpenAI への対応は AI-DLC を Codex OpenAI で使う場合", "Codex OpenAI(OpenAI Codex)への対応は AI-DLC を OpenAI Codex で使う場合")
    r.add_claim("unknowns", "unknowns-3", "UNKNOWN", None, [],
                "The CHANGELOG does not define the term \"stage\" or the stage names it uses (for example Units Planning and Units Generation), so what each stage covers cannot be determined from it.",
                "CHANGELOG は「ステージ」という語や、使われているステージ名(たとえば Units Planning と Units Generation)を定義していないため、各ステージが何を指すかは CHANGELOG からは判断できません。")


def v281(recs):
    r = recs.setdefault("aidlc-release-v2.8.1", Rec("aidlc-release-v2.8.1"))
    # JA-134
    r.replace("how-to-use-2", "en", "The CHANGELOG does not say that `aidlc config` is needed for the hooks to work (see the compatibility item).",
              "According to the CHANGELOG, projects configured by 2.8.0 work after the binary update alone (see the compatibility item). What `aidlc config` adds is the rewritten wiring and, for Cursor, the collapsed duplicate entries.")
    r.replace("how-to-use-2", "ja", "CHANGELOGは、フックが動くために `aidlc config` が必要だとは述べていません（互換性の項を参照）。".replace("（", "(").replace("）", ")"),
              "CHANGELOGによると、2.8.0 で設定したプロジェクトはバイナリの更新だけで動作します(互換性の項を参照)。`aidlc config` が加えるのは、配線の書き換えと、Cursor の重複エントリの整理です。")
    r.set_text("unknowns-3", "en", "Whether older duplicate Cursor entries are cleaned up without running `aidlc config` after the update is not stated: the CHANGELOG describes the collapse only for `aidlc config`, and says projects configured by 2.8.0 work after the binary update alone.")
    r.set_text("unknowns-3", "ja", "更新後に `aidlc config` を実行しない場合に、古い重複エントリ(Cursor)が整理されるかどうかは書かれていません。CHANGELOGが整理を述べているのは `aidlc config` についてだけで、2.8.0 で設定したプロジェクトはバイナリの更新だけで動作するとしています。")
    r.qs_set("Running `aidlc config` in the project rewrites the wiring",
             en="Running `aidlc config` in the project rewrites the wiring to the canonical spelling, and for Cursor older duplicate entries collapse into one. According to the CHANGELOG, projects configured by 2.8.0 already work after the binary update alone.",
             ja="プロジェクトで `aidlc config` を実行すると配線が正規の表記に書き換わり、Cursorでは古い重複エントリが 1 つにまとまります。CHANGELOGによると、2.8.0 で設定したプロジェクトはバイナリの更新だけで動作します。",
             claim_ids=["how-to-use-2", "compatibility-1"])


def v2120(recs):
    r = recs.setdefault("aidlc-release-v2.12.0", Rec("aidlc-release-v2.12.0"))
    # JA-304
    r.replace("specific-changes-10", "ja", "引き継ぎの質問から作業を番号または名前で選んだとき",
              "「Carry on with <作業>, or not now?」(作業を続けるか、今はしないかを尋ねる質問)から作業を番号または名前で選んだとき")
    r.replace("specific-changes-13", "ja", "利用者のものとして残る質問", "利用者自身が答える質問")
    r.replace("specific-changes-32", "ja",
              "それらを独立した1コミットとして（CHANGELOG の例では main）（リポジトリの流儀のメッセージで、push はせずに）コミットするかを一度だけ尋ね、承諾すると",
              "それらを独立した1コミットとしてコミットしてよいかを一度だけ尋ね(CHANGELOG の例のブランチは main で、メッセージはリポジトリの流儀に合わせ、push はしない)、承諾すると")


def v212_tag(recs):
    # JA-051: the release form is not a statement about who is affected
    r = recs.setdefault("aidlc-tag-v2.1.2", Rec("aidlc-tag-v2.1.2"))
    r.move_claim("applicability-2", "applicability", "constraints")
    r.rename_claim("applicability-2", "constraints-2")


def apply(recs):
    v018(recs)
    v017(recs)
    v100(recs)
    v281(recs)
    v2120(recs)
    tag_only(recs)
    v212_tag(recs)
