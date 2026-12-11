"""Metadata-only record contract: schema, gate rules, publication rules, site shape, backfill candidate. SYNTHETIC data only."""
import copy
import hashlib

import pytest

from adp import backfill as BF
from adp import gate as G
from adp import metadata_only as MO
from adp import publish_check as PC
from adp.util import make_update_id
from adp_helpers import make_registry, make_source

C40 = "a" * 40


def inv(cls="FORMAL_RELEASE", state="NO_SECTION", published="2026-01-01T00:00:00Z", has_release=True, version="v0.1.2", commit=C40):
    return {"version": version, "classification": cls, "access": "OBTAINABLE" if commit else "UNOBTAINABLE", "has_release": has_release,
            "has_tag": True, "commit_sha": commit, "published_at": published, "published_at_source": "RELEASE_METADATA" if published else "UNKNOWN",
            "release_url": "https://github.com/example-org/example-repo/releases/tag/" + version if has_release else None,
            "changelog": {"state": state, "reason": None}, "section": None}


def registry(granted=True):
    s = make_source(sid="syn-tags")
    s["publication_permission"] = dict(s["publication_permission"], state="GRANTED" if granted else "NOT_GRANTED", basis=["LICENSE"] if granted else ["NONE"])
    return make_registry(s)


def rec(**kw):
    r = MO.build_record(kw.pop("v", None) or inv(), "syn", "syn-tags", "example-org/example-repo")
    for k, v in kw.items():
        r[k] = v
    r["content_sha256"] = MO.content_hash(r)
    return r


def codes(errs):
    return {c for c, _ in errs}


def test_build_record_has_only_facts_and_validates():
    r = rec()
    assert MO.validate_record(r) == []
    assert r["record_kind"] == "METADATA_ONLY" and r["analysis_state"] == "NOT_ANALYZED"
    assert r["release_classification"] == "FORMAL_RELEASE" and r["commit_sha"] == C40
    assert r["reason_not_analyzable"]["code"] == "NO_CHANGELOG_SECTION"
    assert not (set(r) & MO.ANALYSIS_KEYS)


@pytest.mark.parametrize("field", sorted(MO.ANALYSIS_KEYS))
def test_any_analysis_field_is_rejected_by_contract_and_gate(field):
    r = rec()
    r[field] = {"en": "x", "ja": "y"} if field in ("summary", "title") else []
    r["content_sha256"] = MO.content_hash(r)
    assert "ANALYSIS_CONTENT_PRESENT" in codes(MO.validate_record(r))
    assert "ANALYSIS_CONTENT_PRESENT" in codes(MO.gate_check(r, registry()))


def test_nested_analysis_field_is_rejected():
    r = rec()
    r["reason_not_analyzable"] = dict(r["reason_not_analyzable"], aws_impact="none")
    assert "ANALYSIS_CONTENT_PRESENT" in codes(MO.validate_record(r))


@pytest.mark.parametrize("state", ["ANALYZED", "INSUFFICIENT_SOURCES", "TEMPLATE", "OTHER"])
def test_never_treated_as_analyzed(state):
    r = rec(analysis_state=state)
    assert MO.validate_record(r)  # any state except NOT_ANALYZED fails
    assert "TREATED_AS_ANALYZED" in codes(MO.validate_record(r)) or "SCHEMA" in codes(MO.validate_record(r))


def test_unknown_date_is_never_guessed():
    r = rec(v=inv("TAG_ONLY_UNKNOWN", published=None, has_release=False))
    assert r["published_date"] == {"state": "UNKNOWN", "value": None, "source": "UNKNOWN"}
    r2 = rec(published_date={"state": "UNKNOWN", "value": "2026-01-01", "source": "CHANGELOG"})
    assert "DATE_GUESSED" in codes(MO.validate_record(r2))
    r3 = rec(published_date={"state": "CONFIRMED", "value": None, "source": "UNKNOWN"})
    assert "SCHEMA" in codes(MO.validate_record(r3)) or "DATE_UNCONFIRMED" in codes(MO.validate_record(r3))


def test_tag_only_states_no_release_even_with_changelog_corroboration():
    v = inv("TAG_ONLY_FORMAL_CANDIDATE", state="SECTION_FOUND", has_release=False, published=None, version="v2.1.1")
    r = rec(v=v)
    assert r["release_classification"] == "TAG_ONLY" and r["github_release_exists"] is False
    assert r["published_date"]["state"] == "UNKNOWN"
    bad = rec(v=v, github_release_exists=True)
    assert "TAG_ONLY_RELEASE_CLAIMED" in codes(MO.validate_record(bad))
    bad = rec(v=v, published_date={"state": "CONFIRMED", "value": "2026-01-01", "source": "RELEASE_METADATA"})
    assert "TAG_ONLY_RELEASE_DATE" in codes(MO.validate_record(bad))
    item = MO.site_item(r, "2026-12-09T00:00:00Z")
    assert item["release_classification"] == "TAG_ONLY" and item["source_type"] == "github_tag" and item["published_date"] is None
    assert "no GitHub Release exists" in item["summary"]["en"]


@pytest.mark.parametrize("cls,expected", [("FORMAL_RELEASE", "FORMAL_RELEASE"), ("PRERELEASE", "PRERELEASE"), ("DRAFT", "DRAFT"),
                                          ("TAG_ONLY_FORMAL_CANDIDATE", "TAG_ONLY"), ("TAG_ONLY_UNKNOWN", "TAG_ONLY"), ("weird", "UNKNOWN")])
def test_release_class_mapping(cls, expected):
    assert MO.release_class({"classification": cls}) == expected


def test_formal_release_requires_release_flag():
    assert "RELEASE_FLAG" in codes(MO.validate_record(rec(github_release_exists=False)))


def test_gate_source_and_url_rules():
    assert MO.gate_check(rec(), registry()) == []
    assert "PUBLICATION_NOT_GRANTED" in codes(MO.gate_check(rec(), registry(granted=False)))
    r = rec()
    r["official_source"] = {"source_id": "nope", "url": r["official_source"]["url"]}
    r["content_sha256"] = MO.content_hash(r)
    assert "UNKNOWN_SOURCE" in codes(MO.gate_check(r, registry()))
    r = rec()
    r["official_source"] = dict(r["official_source"], url="https://evil.example/x")
    r["content_sha256"] = MO.content_hash(r)
    assert "OFFICIAL_URL" in codes(MO.gate_check(r, registry()))
    r["official_source"]["url"] = "http://github.com/x"
    r["content_sha256"] = MO.content_hash(r)
    assert MO.gate_check(r, registry())


def test_reason_is_required():
    r = rec()
    del r["reason_not_analyzable"]
    r["content_sha256"] = MO.content_hash(r)
    assert "SCHEMA" in codes(MO.validate_record(r))
    r = rec()
    r["reason_not_analyzable"]["detail"] = ""
    r["content_sha256"] = MO.content_hash(r)
    assert "SCHEMA" in codes(MO.validate_record(r))


def human(r, **kw):
    m = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2030-01-01T00:00:00Z", "reviewed_content_sha256": r["content_sha256"]}
    m.update(kw)
    return m


def published(**kw):
    r = rec(review_status="PUBLISHED", **kw)
    return r


def test_publication_requires_human_review_and_matching_hash():
    r = published()
    assert MO.publication_check(r, human(r), registry()) == []
    assert "NO_HUMAN_REVIEW" in codes(MO.publication_check(r, None, registry()))
    assert "NO_HUMAN_REVIEW" in codes(MO.publication_check(r, human(r, decision="REJECTED"), registry()))
    assert "STALE_REVIEW" in codes(MO.publication_check(r, human(r, reviewed_content_sha256="0" * 64), registry()))
    reviewed = human(r)
    r2 = copy.deepcopy(r)
    r2["reason_not_analyzable"]["detail"] = "edited after review"
    r2["content_sha256"] = MO.content_hash(r2)
    assert "STALE_REVIEW" in codes(MO.publication_check(r2, reviewed, registry()))
    r3 = copy.deepcopy(r)
    r3["version"] = "v9.9.9"  # edited without rehash
    assert "CONTENT_HASH" in codes(MO.publication_check(r3, human(r), registry()))


def test_publication_requires_published_status_and_permission():
    r = rec()  # REVIEW_REQUIRED
    assert "REVIEW_STATUS" in codes(MO.publication_check(r, human(r), registry()))
    r = published()
    assert "PUBLICATION_NOT_GRANTED" in codes(MO.publication_check(r, human(r), registry(granted=False)))


def test_metadata_only_record_is_not_accepted_by_analyzed_paths():
    r = rec()
    from adp import record as Rec
    assert Rec.validate_record(r)  # analyzed-record validation rejects it (unsupported schema_version)
    assert PC.review_digest  # existing publication path is untouched and still importable
    assert G.GATE_VERSION == "adp-gate/2"


def test_site_item_and_detail_have_no_analysis():
    r = rec()
    item = MO.site_item(r, "2026-12-09T00:00:00Z")
    assert item["analysis_state"] == "NOT_ANALYZED" and item["record_kind"] == "METADATA_ONLY" and item["analysis_origin"] is None
    assert item["summary"]["en"].startswith("No analysis.")
    d = MO.site_detail(r, "2026-12-09T00:00:00Z")
    assert d["record"]["claims"] == [] and d["record"]["evidence_references"] == [] and d["labels"]["analysis_state"] == "NOT_ANALYZED"
    from adp import sitedata
    assert sitedata.analysis_state(d["labels"]["analysis"]) == "NOT_ANALYZED"


def test_backfill_candidate_carries_the_contract_fields():
    v = inv("FORMAL_RELEASE", state="ABSENT", version="v0.1.0")
    c = BF.metadata_candidate(v, {"tier_reason": "x"}, "example-org/example-repo")
    assert c["record_kind"] == "METADATA_ONLY" and c["analysis_state"] == "NOT_ANALYZED" and c["summary"] is None
    assert c["release_classification"] == "FORMAL_RELEASE" and c["reason_not_analyzable"]["code"] == "NO_CHANGELOG_FILE"
    assert c["publishable"] is False and c["human_approval"] == "NOT_GRANTED"
    t = BF.metadata_candidate(inv("TAG_ONLY_FORMAL_CANDIDATE", has_release=False, published=None), {"tier_reason": "x"}, "o/r")
    assert t["release_classification"] == "TAG_ONLY" and t["github_release_exists"] is False


def test_no_commit_cannot_build_a_record():
    with pytest.raises(ValueError):
        MO.build_record(inv(commit=None), "syn", "syn-tags", "o/r")
