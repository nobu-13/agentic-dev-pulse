"""Generates the SYNTHETIC preview data set (synthetic-v1) used by the GitHub Pages preview.
Every record is invented. No real update, URL, excerpt, hash or commit SHA appears here.
Run: python3 make_preview_data.py [output-dir]   (default: synthetic-v1 next to this file)
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "adp-site-data/v1"
GENERATED = "2030-07-01T00:00:00Z"
DATASET = "synthetic-v1"
SECTIONS = ["specific_changes", "aws_developer_impact", "use_cases", "how_to_use", "applicability",
            "constraints", "compatibility", "security_considerations", "unknowns"]
SECTION_TOPIC = {
    "specific_changes": ("a made-up change to the example command", "架空のサンプルコマンドの変更"),
    "aws_developer_impact": ("a made-up effect on an example cloud workflow", "架空のクラウド作業への影響"),
    "use_cases": ("a made-up use case for a demo team", "デモ用チームの架空の利用場面"),
    "how_to_use": ("a made-up step: run the example command with the sample flag", "架空の手順: サンプルのフラグを付けてサンプルコマンドを実行する"),
    "applicability": ("a made-up condition under which the sample change applies", "サンプルの変更が当てはまる架空の条件"),
    "constraints": ("a made-up limit of the sample feature", "サンプル機能の架空の制約"),
    "compatibility": ("a made-up compatibility note for the demo version", "デモ版の架空の互換性メモ"),
    "security_considerations": ("a made-up security note with no real advice", "実際の助言を含まない架空のセキュリティメモ"),
    "unknowns": ("a made-up open question that no source answers", "どの情報源にも答えのない架空の未確定事項"),
}
LONG_EN = ("This long sentence is invented to test line wrapping and has no real meaning, " * 6).strip()
LONG_JA = "これは折り返し表示を確認するために作った架空の長い文章であり、実際の意味はありません。" * 8
LONG_TOKEN = "synthetic_long_identifier_" + "abcdefghij" * 8


def loc(en, ja):
    return {"en": "SYNTHETIC: " + en, "ja": "【合成データ】" + ja}


def claim(section, n, kind, evidence, impact=None, long_text=False, ja_heavy=False):
    en, ja = SECTION_TOPIC[section]
    ja_text = ja + "。" + ("これはプレビュー用に作った架空の文章です。" * (6 if ja_heavy else 1))
    en_text = en + (". " + LONG_EN + " " + LONG_TOKEN if long_text else "")
    if long_text:
        ja_text += LONG_JA
    c = {"claim_id": "%s-%d" % (section.replace("_", "-"), n), "kind": kind, "evidence_refs": [] if kind == "UNKNOWN" else [evidence],
         "text": loc(en_text, ja_text)}
    if kind == "INFERENCE":
        c["basis"] = "SYNTHETIC basis: invented reasoning for the preview, not read from any source."
    if impact == "DIRECT":
        c["classification"] = "DIRECT_IMPACT"
    elif impact == "CONTEXTUAL":
        c["classification"] = "CONTEXTUAL_IMPACT"
        c["contextual"] = {
            "reasoning": loc("invented reasoning that links the sample change to a made-up cloud workflow", "サンプルの変更を架空のクラウド作業に結び付ける作り物の推論"),
            "assumed_aws_context": loc("a made-up account with a made-up deployment pipeline", "架空のデプロイ手順を持つ架空のアカウント"),
            "applicability_conditions": [loc("the demo pipeline runs the sample command", "デモの手順がサンプルコマンドを実行する")],
            "unverified_items": [loc("nothing here was checked in any real environment", "実際の環境では何も確認していません")],
        }
    elif impact == "UNKNOWN":
        c["classification"] = "UNKNOWN"
    return c


def analyzed(uid, impact, long_text=False, ja_heavy=False):
    """Claims, sections and quick summary of an agent-style analysis with FACT, INFERENCE and UNKNOWN claims."""
    ev = "e1"
    claims, sections = [], {}
    for s in SECTIONS:
        ids = []
        kinds = ["FACT", "INFERENCE"] if s != "unknowns" else ["UNKNOWN"]
        for n, kind in enumerate(kinds, 1):
            imp = None
            if s == "aws_developer_impact":
                if impact == "DIRECT":
                    imp, kind = "DIRECT", "FACT"
                elif impact == "CONTEXTUAL":
                    imp, kind = "CONTEXTUAL", "INFERENCE"
                else:
                    imp, kind = "UNKNOWN", "UNKNOWN"
                if n > 1:
                    break
            c = claim(s, n, kind, ev, imp, long_text=long_text and s == "specific_changes" and n == 1, ja_heavy=ja_heavy)
            claims.append(c)
            ids.append(c["claim_id"])
        sections[s] = ids
    qs = [
        {"kind": "FACT", "claim_ids": ["specific-changes-1"], "action_needed": "RECOMMENDED",
         "text": loc("a made-up change to the example command", "架空のサンプルコマンドの変更")},
        {"kind": "INFERENCE", "claim_ids": ["use-cases-2"], "action_needed": "NONE",
         "text": loc("a made-up use case that is only a guess", "推測にすぎない架空の利用場面")},
        {"kind": "UNKNOWN", "claim_ids": ["unknowns-1"], "action_needed": "NONE",
         "text": loc("a made-up open question", "架空の未確定事項")},
    ]
    return claims, sections, qs


def spec():
    """(package, version, date, status, category, related, state, impact, flags, source_type)"""
    return [
        ("kiro", "v0.1.0", "2030-01-10", "stable", "release", [], "ANALYZED", "DIRECT", "", "github_release"),
        ("kiro", "v0.1.1", "2030-02-14", "prerelease", "feature", ["docs"], "TEMPLATE", None, "", "github_release"),
        ("kiro", "v0.2.0", "2030-03-20", "stable", "security", [], "ANALYZED", "CONTEXTUAL", "", "github_release"),
        ("kiro", "v0.2.1", "2030-04-08", "stable", "docs", [], "NOT_ANALYZED", None, "", "git_tag"),
        ("kiro", "v0.3.0", "2030-05-22", "prerelease", "feature", ["release"], "INSUFFICIENT_SOURCES", None, "", "github_release"),
        ("kiro", "v0.3.1", "2030-06-18", "stable", "release", [], "ANALYZED", "UNKNOWN", "ja", "github_release"),
        ("aidlc", "v0.1.0", "2030-01-25", "stable", "release", ["docs"], "TEMPLATE", None, "", "github_release"),
        ("aidlc", "v0.1.2", "2030-02-27", "stable", "docs", [], "ANALYZED", "DIRECT", "long", "github_release"),
        ("aidlc", "v0.2.0", "2030-03-31", "stable", "feature", [], "TEMPLATE", None, "", "github_release"),
        ("aidlc", "v0.2.1", "2030-04-29", "prerelease", "security", [], "NOT_ANALYZED", None, "", "git_tag"),
        ("aidlc", "v0.3.0", "2030-05-30", "stable", "release", ["feature"], "ANALYZED", "CONTEXTUAL", "", "github_release"),
        ("aidlc", "v0.3.1", "2030-06-12", "stable", "docs", [], "INSUFFICIENT_SOURCES", None, "", "github_release"),
        ("aidlc", "v0.3.2", "2030-06-26", "prerelease", "feature", [], "ANALYZED", "DIRECT", "", "github_release"),
    ]


def build_one(pkg, version, date, status, cat, related, state, impact, flags, stype):
    uid = "%s-synthetic-%s" % (pkg, version.lstrip("v").replace(".", "-"))
    url = "https://example.invalid/%s/%s" % (pkg, uid)
    name = {"kiro": "Kiro sample", "aidlc": "AIDLC sample"}[pkg]
    title = loc("%s release %s (invented)" % (name, version), "%s %s のリリース(架空)" % (name, version))
    if flags == "ja":
        title = loc("%s release %s (invented)" % (name, version), "%s %s のリリース(架空): 日本語の長い見出しの折り返しを確認するための作り物の題名です" % (name, version))
    summary = loc("An invented summary for %s %s. No real release is described." % (name, version),
                  "%s %s の架空の要約です。実在するリリースの説明ではありません。" % (name, version))
    if flags == "long":
        summary = loc("An invented summary. " + LONG_EN + " " + LONG_TOKEN, "架空の要約です。" + LONG_JA)
    claims, sections, qs = [], None, None
    evidence = [{"ref_id": "e1", "url": url + "#evidence", "locator": "synthetic:line-1-3", "reference_type": "QUOTE",
                 "excerpt": "SYNTHETIC excerpt invented for the preview. It quotes nothing."}]
    if state == "ANALYZED":
        claims, sections, qs = analyzed(uid, impact, long_text=flags == "long", ja_heavy=flags == "ja")
        analysis = {"origin": "AGENT_INFERENCE", "ai_generated": True, "accuracy": "NOT_MEASURED",
                    "fact_accuracy": "UNCONFIRMED_PENDING_HUMAN_REVIEW", "status": "ANALYZED", "validated": True,
                    "model": {"name": "SYNTHETIC-MODEL", "produced_by": "preview-generator"},
                    "prompt_version": "synthetic-preview/v1", "sections": sections, "quick_summary": qs,
                    "note": "SYNTHETIC: this analysis is invented for the preview and was not produced from any source."}
    elif state == "INSUFFICIENT_SOURCES":
        claims = [claim("unknowns", 1, "UNKNOWN", "e1")]
        analysis = {"origin": "AGENT_INFERENCE", "ai_generated": True, "accuracy": "NOT_MEASURED", "status": "INSUFFICIENT_SOURCES",
                    "note": "SYNTHETIC: the invented sources are too thin for an analysis."}
    elif state == "TEMPLATE":
        claims = [claim("specific_changes", 1, "FACT", "e1"), claim("specific_changes", 2, "INFERENCE", "e1"),
                  claim("unknowns", 1, "UNKNOWN", "e1")]
        analysis = {"origin": "DETERMINISTIC_TEMPLATE", "ai_generated": False, "accuracy": "NOT_MEASURED",
                    "note": "SYNTHETIC: text is generated from a fixed template and invented metadata. No model was called."}
    else:
        claims = []
        analysis = {"origin": "NONE", "ai_generated": None, "accuracy": "NOT_MEASURED", "note": "SYNTHETIC: not analyzed."}
    pdate = {"value": date, "precision": "day", "source": "synthetic"}
    record = {
        "schema_version": "adp-update-record/v2", "package": pkg, "update_id": uid, "product": name,
        "canonical_key": url, "title": title, "summary": summary, "primary_category": cat, "related_categories": related,
        "version": version, "release_status": status, "published_date": pdate, "updated_date": None,
        "retrieved_at": GENERATED, "source_url": url, "source_type": stype, "review_status": "REVIEW_REQUIRED",
        "claims": claims, "evidence_references": evidence if claims else [], "usage_guidance": [], "localized": {},
        "discussion": {"key": uid, "discussion_id": None, "url": None}, "synthetic": True, "removed": False,
    }
    labels = {"unofficial": True, "data_origin": "SYNTHETIC", "analysis": analysis, "analysis_state": state,
              "preview_not_published": True, "preview_dataset": DATASET}
    detail = {"schema_version": SCHEMA, "record": record, "labels": labels}
    item = {"update_id": uid, "package": pkg, "title": title, "summary": summary, "version": version, "release_status": status,
            "published_date": pdate, "source_url": url, "source_type": stype, "review_status": "REVIEW_REQUIRED",
            "data_origin": "SYNTHETIC", "analysis_origin": analysis["origin"], "analysis_state": state, "last_verified_at": GENERATED}
    return item, detail


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, DATASET)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(os.path.join(out, "updates"))
    items, details = [], {}
    for row in spec():
        it, de = build_one(*row)
        items.append(it)
        details[it["update_id"]] = de
    index = {"schema_version": SCHEMA, "generated_at": GENERATED, "preview_not_published": True, "data_origin": "SYNTHETIC",
             "unofficial": True, "whole_product_coverage": False, "preview_dataset": DATASET, "items": items, "warnings": []}
    with open(os.path.join(out, "index.json"), "w", encoding="utf8") as f:
        json.dump(index, f, indent=2, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    for uid, det in details.items():
        with open(os.path.join(out, "updates", uid + ".json"), "w", encoding="utf8") as f:
            json.dump(det, f, indent=2, ensure_ascii=False, sort_keys=True)
            f.write("\n")


if __name__ == "__main__":
    main()
