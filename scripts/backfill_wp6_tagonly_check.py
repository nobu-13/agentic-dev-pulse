#!/usr/bin/env python3
"""WP6 open point (a): do the Tag-only records and the site data deterministically show Tag-only and no GitHub Release, and which final
claims mention the release status (human review items; analyses are never edited)? Reads the committed evidence only. No model, no network.

For every Tag-only version: the record's release_classification (classification TAG_ONLY, github_release_exists false), the site data
exported in memory from the record (index item release_classification TAG_ONLY; the Site shows the badge "Tag-only (no GitHub Release)"
from it), and the final claims (en or ja) that mention the release status, publication or a GitHub Release, each labelled
STATES_NO_GITHUB_RELEASE or SAYS_STATUS_UNKNOWN_ONLY. Claims in the second group are the ones a human should compare with the facts.

Usage: python3 scripts/backfill_wp6_tagonly_check.py [--out PATH]
"""
import argparse
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import integration_checks as IC  # noqa: E402
from adp import sitedata as SD  # noqa: E402

BF = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "backfill")
MENTION = re.compile(r"github release|release status|release_status|release metadata|tag[- ]only|tag only|publication date|published|公開|リリース状態|GitHub Release|タグのみ", re.I)
NO_RELEASE = re.compile(r"no github release|tag[- ]only|tag only|classif\w* (?:this |the )?\w* ?(?:as )?tag|GitHub Release(?:s)? (?:does|do) not exist|GitHub Release なし|タグのみ", re.I)
NOW = __import__("datetime").datetime(2026, 1, 1)


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def check():
    idx = rj(os.path.join(BF, "index.json"))
    rows = []
    for v, e in sorted(idx["versions"].items(), key=lambda kv: tuple(int(x) for x in kv[0][1:].split("."))):
        if "-tag-" not in e["uid"]:
            continue
        d = os.path.join(BF, "versions", v)
        rec = rj(os.path.join(d, "record.json"))
        rc = rec["source_metadata"]["release_classification"]
        with tempfile.TemporaryDirectory() as tmp:
            site = SD.export_site_data([rec], tmp, NOW, states=(rec["review_status"],), preview=True)
        item = [i for i in site["items"]][0]
        final = rj(os.path.join(d, "integration-output.json"))["final_output"]
        claims = []
        for cid, t in IC.claim_texts(final).items():
            if MENTION.search(t["en"]) or MENTION.search(t["ja"]):
                claims.append({"claim_id": cid, "kind": t["kind"], "label": "STATES_NO_GITHUB_RELEASE" if NO_RELEASE.search(t["en"]) else "SAYS_STATUS_UNKNOWN_ONLY",
                               "en": t["en"]})
        rows.append({"version": v, "record_classification": rc["classification"], "github_release_exists": rc["github_release_exists"],
                     "record_release_status": rec["release_status"], "record_published_date": rec["published_date"],
                     "site_index_release_classification": item.get("release_classification"), "site_index_release_status": item.get("release_status"),
                     "tag_only_shown": item.get("release_classification") == "TAG_ONLY" and rc["github_release_exists"] is False,
                     "claims_mentioning_release_status": claims})
    return {"schema_version": "adp-backfill-wp6-tagonly-check/v1",
            "labels": {"classification and site data": "VERIFIED (record fields, site data exported in memory from the record)",
                       "claim labels": "INFERENCE (keyword match on the final claim text; a human reads the claims)"},
            "versions": rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(BF, "tag-only-release-status.json"))
    a = ap.parse_args()
    out = check()
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    print("wrote %s (%d tag-only versions)" % (a.out, len(out["versions"])))


if __name__ == "__main__":
    main()
