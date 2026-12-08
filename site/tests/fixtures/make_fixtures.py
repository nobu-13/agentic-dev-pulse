"""Regenerates the synthetic fixtures. Every record is SYNTHETIC test data, not a real update.
Run: python3 make_fixtures.py
"""
import copy
import json
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA = "adp-site-data/v1"
T = "2030-01-15T00:00:00Z"


def loc(en, ja):
    return {"en": en, "ja": ja}


def record(pkg, n, cat, ai=False, review="PUBLISHED", extra=False):
    uid = "%s-sample-%02d" % (pkg, n)
    day = "2030-01-%02d" % (n + 1)
    r = {
        "schema_version": "adp-update-record/v2", "package": pkg, "update_id": uid, "product": "Sample %s" % pkg,
        "canonical_key": "https://example.invalid/%s" % uid,
        "title": loc("Sample %s update %d" % (pkg, n), "サンプル %s 更新 %d" % (pkg, n)),
        "summary": loc("SYNTHETIC sample summary %d." % n, "合成のサンプル要約 %d です。" % n),
        "primary_category": cat, "related_categories": ["docs"] if n % 3 == 0 else [],
        "version": "v0.%d.0" % n, "release_status": "stable",
        "published_date": {"value": day, "precision": "day", "source": "synthetic"},
        "updated_date": None, "retrieved_at": T,
        "source_url": "https://example.invalid/%s" % uid, "source_type": "github_release",
        "claims": [
            {"claim_id": "c1", "kind": "FACT", "evidence_refs": ["e1"], "text": loc("A synthetic fact.", "合成の事実です。")},
            {"claim_id": "c2", "kind": "INFERENCE", "evidence_refs": ["e1"], "basis": "synthetic basis",
             "text": loc("A synthetic inference.", "合成の推論です。")},
            {"claim_id": "c3", "kind": "UNKNOWN", "evidence_refs": [], "text": loc("A synthetic unknown.", "合成の不明事項です。")},
        ],
        "evidence_references": [{"ref_id": "e1", "update_id": uid, "url": "https://example.invalid/e1", "locator": "synthetic:line-1",
                                 "excerpt": "synthetic quoted excerpt"}],
        "usage_guidance": [], "localized": {},
        "review_status": review, "discussion": {"key": uid, "discussion_id": None, "url": None},
        "synthetic": True, "removed": False,
    }
    if extra:
        r["usage_guidance"] = [{"id": "g1", "kind": "INFERENCE", "evidence_refs": ["e1"],
                                "text": loc("Synthetic usage guidance.", "合成の利用ガイダンスです。"),
                                "constraints": loc("Synthetic constraint.", "合成の制約です。")}]
        r["localized"] = {"aws_developer_impact": loc("Synthetic AWS developer impact.", "合成の AWS 開発者への影響です。")}
    analysis = ({"origin": "MODEL", "ai_generated": True, "accuracy": "NOT_MEASURED", "note": "Synthetic AI label."} if ai else
                {"origin": "DETERMINISTIC_TEMPLATE", "ai_generated": False, "accuracy": "NOT_MEASURED",
                 "note": "Text is generated from a fixed template and metadata. No model was called."})
    detail = {"schema_version": SCHEMA, "record": r,
              "labels": {"unofficial": True, "data_origin": "SYNTHETIC", "analysis": analysis, "preview_not_published": False}}
    item = {"update_id": uid, "package": pkg, "title": r["title"], "summary": r["summary"], "version": r["version"],
            "release_status": "stable", "published_date": r["published_date"], "source_url": r["source_url"],
            "source_type": r["source_type"], "review_status": review, "data_origin": "SYNTHETIC",
            "analysis_origin": analysis["origin"], "last_verified_at": T}
    return item, detail


def index(items, origin="SYNTHETIC", preview=False):
    return {"schema_version": SCHEMA, "generated_at": T, "preview_not_published": preview, "data_origin": origin,
            "unofficial": True, "whole_product_coverage": False, "items": items, "warnings": []}


def write(name, idx, details):
    d = os.path.join(HERE, name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(os.path.join(d, "updates"))
    with open(os.path.join(d, "index.json"), "w") as f:
        json.dump(idx, f, indent=2, ensure_ascii=False, sort_keys=True)
    for uid, det in details.items():
        with open(os.path.join(d, "updates", uid + ".json"), "w") as f:
            json.dump(det, f, indent=2, ensure_ascii=False, sort_keys=True)


def main():
    write("empty", index([], origin="NONE"), {})
    items, details = [], {}
    cats = ["release", "security", "docs", "feature"]
    for n in range(1, 13):
        pkg = "aidlc" if n % 2 else "kiro"
        it, de = record(pkg, n, cats[n % 4], ai=(n == 2), review="REVIEW_REQUIRED" if n % 4 else "PUBLISHED", extra=(n == 3))
        items.append(it)
        details[it["update_id"]] = de
    write("many", index(items), details)

    good_i, good_d = record("aidlc", 1, "release")
    items, details = [good_i], {good_i["update_id"]: good_d}
    missing_i, _ = record("aidlc", 2, "release")
    items.append(missing_i)  # no detail file
    mm_i, mm_d = record("aidlc", 3, "release")
    mm_d["record"]["update_id"] = "aidlc-sample-99"  # update_id mismatch
    items.append(mm_i)
    details[mm_i["update_id"]] = mm_d
    bs_i, bs_d = record("aidlc", 4, "release")
    bs_d["schema_version"] = "adp-site-data/v0"  # bad schema_version
    items.append(bs_i)
    details[bs_i["update_id"]] = bs_d
    nj_i, nj_d = record("aidlc", 5, "release")
    nj_d["record"]["summary"]["ja"] = ""  # missing ja text
    items.append(nj_i)
    details[nj_i["update_id"]] = nj_d
    tr_i, tr_d = record("aidlc", 6, "release")
    tr_i["update_id"] = "../escape"  # unsafe id
    items.append(tr_i)
    write("inconsistent", index(items), details)

    bad = index([], origin="NONE")
    bad["schema_version"] = "adp-site-data/v0"
    write("bad-index-schema", bad, {})


main()
