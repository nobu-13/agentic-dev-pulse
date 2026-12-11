"""Tag-only reader-facing source: the internal identifiers (update_id, canonical_key, source_url) stay as they are and the hash chain is
untouched, while the site data carries a separate display reference to the fixed commit of the official tag."""
import copy
import json
import os

import pytest

from adp import publish_check as PC
from adp import sitedata as SD
from adp import urlcheck as U
from adp.util import REPO_ROOT

ICI = os.path.join(REPO_ROOT, "docs", "evidence", "phase-1", "integrated-content-improvement")
FPR = os.path.join(REPO_ROOT, "docs", "evidence", "phase-1", "final-publication-readiness", "wp3-wp4", "tag-only-url-verification.json")
TAG_ONLY = ["v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18"]
BASE = "https://github.com/awslabs/aidlc-workflows"
NOW = __import__("datetime").datetime(2030, 1, 1)


def load(v, where="candidates"):
    with open(os.path.join(ICI, where, v, "record.json"), encoding="utf-8") as f:
        return json.load(f)


@pytest.mark.parametrize("v", TAG_ONLY)
def test_reader_source_is_the_fixed_commit_of_the_tag_and_identifiers_stay(v):
    rec = load(v)
    before = copy.deepcopy(rec)
    digest = PC.review_digest(rec)
    rs = SD.reader_source(rec)
    sha = rec["source_metadata"]["provenance"]["tag_commit_sha"]
    assert rs == {"kind": "GIT_TAG_COMMIT", "url": "%s/commit/%s" % (BASE, sha), "tag": v, "commit_sha": sha}
    assert rec == before and PC.review_digest(rec) == digest  # deriving the display field leaves the record and its Review Digest alone
    assert rec["update_id"] == "aidlc-tag-" + v
    assert rec["source_url"] == rec["canonical_key"] == "%s/releases/tag/%s" % (BASE, v)  # identifiers keep the old form
    assert U.https_url_problem(rs["url"]) is None and "/releases/" not in rs["url"] and rs["url"].startswith(BASE + "/commit/")


def test_identifiers_equal_the_formally_ingested_records():
    for v in TAG_ONLY:
        cand = load(v)
        base = json.load(open(os.path.join(REPO_ROOT, cand["source_metadata"]["content_revision"]["base_record_file"]), encoding="utf-8"))
        for k in ("update_id", "canonical_key", "source_url", "content_sha256"):
            assert cand[k] == base[k], (v, k)


def test_non_tag_only_record_has_no_reader_source():
    rec = load("v2.12.0")
    assert SD.reader_source(rec) is None


def test_export_carries_the_same_reader_source_in_index_and_detail_and_dedupe_is_unchanged(tmp_path):
    recs = [load(v) for v in TAG_ONLY]
    idx = SD.export_site_data(recs, str(tmp_path), NOW, states=("REVIEW_REQUIRED",), preview=True)
    assert idx["warnings"] == []  # no DUPLICATE_UPDATE_ID or DUPLICATE_CANONICAL_KEY
    assert sorted(i["update_id"] for i in idx["items"]) == sorted("aidlc-tag-" + v for v in TAG_ONLY)
    for it in idx["items"]:
        d = json.load(open(os.path.join(str(tmp_path), "updates", it["update_id"] + ".json"), encoding="utf-8"))
        assert it["reader_source"] == d["labels"]["reader_source"]
        assert it["source_url"].endswith("/releases/tag/" + it["reader_source"]["tag"])
        assert d["record"]["source_url"] == it["source_url"]


def test_urls_were_verified_against_the_official_repository():
    with open(FPR, encoding="utf-8") as f:
        ev = json.load(f)
    assert ev["repository"] == "awslabs/aidlc-workflows" and [r["version"] for r in ev["rows"]] == TAG_ONLY
    for r in ev["rows"]:
        assert r["peeled_equals_record"] and r["commit_exists"] and r["github_release_exists"] is False
        assert r["commit_url"] == SD.reader_source(load(r["version"]))["url"]


def _item_detail(tmp_path, rec):
    SD.export_site_data([rec], str(tmp_path), NOW, states=("REVIEW_REQUIRED",), preview=True)
    uid = rec["update_id"]
    idx = json.load(open(os.path.join(str(tmp_path), "index.json"), encoding="utf-8"))
    det = json.load(open(os.path.join(str(tmp_path), "updates", uid + ".json"), encoding="utf-8"))
    return idx["items"][0], det


def _codes(it, det, rec):
    out = []
    PC._check_tag_only(it, det, rec, lambda code, detail: out.append(code))
    return out


def test_gate_accepts_the_derived_reader_source(tmp_path):
    rec = load("v2.1.4")
    it, det = _item_detail(tmp_path, rec)
    assert _codes(it, det, rec) == []


@pytest.mark.parametrize("mutation", ["drop_item", "drop_label", "release_url", "http_url", "other_commit"])
def test_gate_rejects_a_missing_or_wrong_reader_source(tmp_path, mutation):
    rec = load("v2.1.4")
    it, det = _item_detail(tmp_path, rec)
    if mutation == "drop_item":
        del it["reader_source"]
    elif mutation == "drop_label":
        del det["labels"]["reader_source"]
    else:
        for tgt in (it["reader_source"], det["labels"]["reader_source"]):
            if mutation == "release_url":
                tgt["url"] = "%s/releases/tag/v2.1.4" % BASE
            elif mutation == "http_url":
                tgt["url"] = tgt["url"].replace("https://", "http://")
            else:
                tgt["url"] = "%s/commit/%s" % (BASE, "0" * 40)
    assert "TAG_ONLY_SOURCE_INVALID" in _codes(it, det, rec)
