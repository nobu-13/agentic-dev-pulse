import copy
import glob
import json
import os

from adp import record as Rec
from adp.util import REPO_ROOT
from adp_helpers import make_record

V1 = {"schema_version": "adp-update-record/v1", "update_id": "kiro-changelog-x", "product": "Kiro", "primary_category": None,
      "related_categories": [], "title": "T", "version": None, "release_status": "stable", "published_date": None,
      "updated_date": None, "retrieved_at": "2026-12-08T00:00:00Z", "source_url": "https://example.invalid/x",
      "source_type": "changelog_page", "source_metadata": {}, "content_sha256": "a" * 64, "evidence_references": [],
      "analysis_level": 1, "pipeline_stage": "COLLECTED", "review_status": "REVIEW_REQUIRED",
      "discussion": {"key": "kiro-changelog-x", "discussion_id": None}}


def test_v2_valid():
    assert Rec.validate_record(make_record()) == []


def test_v1_still_validates():
    assert Rec.validate_record(V1) == []
    bad = copy.deepcopy(V1)
    bad["discussion"]["key"] = "other-id-1"
    assert any("discussion.key" in e for e in Rec.validate_record(bad))


def test_phase0_v1_schema_file_untouched_and_used():
    from adp.schema import V1_SCHEMA_PATH
    assert "docs/evidence/phase-0/poc-04d/update-schema.json" in str(V1_SCHEMA_PATH)
    assert json.load(open(V1_SCHEMA_PATH))["$id"] == "adp-update-record-v1"


def test_discussion_key_must_equal_update_id():
    r = make_record()
    r["discussion"]["key"] = "syn-release-other"
    assert any("discussion.key" in e for e in Rec.validate_record(r))


def test_required_v2_fields():
    for f in ("package", "canonical_key", "title", "summary", "claims", "flagged_claims", "source_references", "collection"):
        r = make_record()
        del r[f]
        assert Rec.validate_record(r), f


def test_title_and_summary_need_both_languages():
    r = make_record()
    r["title"] = "single string (v1 style)"
    assert Rec.validate_record(r)
    r = make_record()
    del r["summary"]["ja"]
    assert Rec.validate_record(r)


def test_claim_kind_enum_and_origin_enum():
    r = make_record()
    r["claims"][0]["kind"] = "UNSUPPORTED"
    assert Rec.validate_record(r)
    r = make_record()
    r["source_references"][0]["origin"] = "ROBOT"
    assert Rec.validate_record(r)
    r = make_record()
    r["source_references"][0]["origin"] = "MANUAL"
    r["source_references"][0]["http_status"] = None
    r["source_references"][0]["raw_sha256"] = None
    assert Rec.validate_record(r) == []


def test_collection_has_auxiliary_failures():
    r = make_record()
    del r["collection"]["auxiliary_failures"]
    assert Rec.validate_record(r)


def test_update_and_supersedes_fields():
    r = make_record(supersedes=None, supersedes_content_sha256="b" * 64, relations=[{"update_id": "syn-release-v0-9-0", "kind": "related", "note": "n"}],
                    also_relevant_to=["other"], removed=False)
    assert Rec.validate_record(r) == []
    r["supersedes_content_sha256"] = r["content_sha256"]
    assert Rec.validate_record(r)


def test_update_id_must_start_with_package():
    assert Rec.validate_record(make_record(package="other"))


def test_review_status_published_needs_human_records():
    assert Rec.validate_record(make_record(review_status="PUBLISHED"))
    assert Rec.validate_record(make_record(review_status="APPROVED"))


def test_non_object_and_unknown_version():
    assert Rec.validate_record([]) and Rec.validate_record({"schema_version": "x"})


def test_all_claims_normalizes_v1_and_v2():
    v1 = dict(V1, changes=[{"claim_id": "c", "type": "FACT", "text_ja": "あ", "text_en": "a", "evidence_refs": ["e"]}])
    assert Rec.all_claims(v1)[0]["kind"] == "FACT"
    assert Rec.all_claims(make_record())[0]["claim_id"] == "c1"
