"""OPS-001: Release identity supplements canonical_key for Metadata-only records. Synthetic data only."""
import glob
import json
import os
from types import SimpleNamespace

import pytest
from adp import adapters as A
from adp import collection as C
from adp import identity as ID
from adp import pipeline as PL
from adp import plan as P
from adp import remote_state as RS
from adp.util import write_json
from adp_helpers import NOW, FakeClient, H, jresp, make_registry, make_source, releases_resp, tags_resp
from test_adp_pagination import RemoteClient, b64, entry
from test_adp_plan import REL, TAGS, collect, plan_for  # noqa: F401

BASE = "https://github.com/example-org/example-repo/releases/tag/"
VER = "v7.3.1"


def commit_of(name):
    return H("c-" + name)[:40]  # same commit tags_resp() gives the tag


def mo_rec(version=VER, commit=None, cls="FORMAL_RELEASE", url=None, repo="example-org/example-repo", **over):
    r = {"record_kind": "METADATA_ONLY", "update_id": "syn-metadata-only-%s" % version, "version": version,
         "content_sha256": H("mo-%s" % version), "commit_sha": commit or commit_of(str(version)), "release_classification": cls,
         "official_source": {"source_id": "syn", "url": url or "https://github.com/%s/releases/tag/%s" % (repo, version)}}
    r.update(over)
    return r


def pub(*recs):
    return {r["update_id"]: ID.published_entry(r) for r in recs}


def only(p, kind=None):
    ds = [d for d in p["candidates"] if kind is None or "-" + kind + "-" in d["update_id"]]
    assert len(ds) == 1
    return ds[0]


def assert_safe(p, d):
    assert P.verify_plan(p) == []
    assert d["decision"] != "NEW" and p["counts"]["to_process"] == 0


# ---- derivation
def test_derives_key_from_release_tag_url_in_candidate_form():
    assert ID.record_canonical_key(mo_rec()) == (BASE + VER, "DERIVED_FROM_OFFICIAL_SOURCE")


def test_record_canonical_key_wins_and_legacy_records_stay_absent():
    assert ID.record_canonical_key({"canonical_key": "k", "record_kind": "METADATA_ONLY"}) == ("k", "RECORD")
    assert ID.record_canonical_key({"update_id": "x"}) == (None, "ABSENT")


def test_trailing_slash_and_utm_query_are_normalized():
    r = mo_rec(url=BASE + VER + "/?utm_source=x")
    assert ID.record_canonical_key(r)[0] == BASE + VER


def test_commit_url_derives_tag_key_when_commit_matches():
    c = "a" * 40
    r = mo_rec(commit=c, cls="TAG_ONLY", url="https://github.com/example-org/example-repo/commit/" + c)
    assert ID.record_canonical_key(r) == (BASE + VER, "DERIVED_FROM_OFFICIAL_SOURCE")


@pytest.mark.parametrize("over", [
    {"official_source": {"url": "not a url"}},
    {"official_source": {"url": ""}},
    {"official_source": None},
    {"official_source": {"url": "https://example.invalid/example-org/example-repo/releases/tag/" + VER}},
    {"official_source": {"url": "http://github.com/example-org/example-repo/releases/tag/" + VER}},
    {"official_source": {"url": BASE + "v9.9.9"}},
    {"official_source": {"url": "https://github.com/example-org/example-repo/pull/3"}},
    {"official_source": {"url": "https://github.com/example-org/example-repo/commit/" + "b" * 40}},
    {"version": None},
])
def test_ambiguous_identity_raises(over):
    with pytest.raises(ID.IdentityError) as ei:
        ID.record_canonical_key(mo_rec(**over))
    assert ei.value.code == "AMBIGUOUS_IDENTITY" and isinstance(ei.value, ValueError)


def test_commit_url_without_version_is_ambiguous():
    c = "a" * 40
    with pytest.raises(ID.IdentityError):
        ID.record_canonical_key(mo_rec(commit=c, version=None, url="https://github.com/o/r/commit/" + c))


def test_version_prefix_is_not_a_match():
    with pytest.raises(ID.IdentityError):
        ID.record_canonical_key(mo_rec(version="v7.3", url=BASE + "v7.3.1"))
    assert ID.record_canonical_key(mo_rec(version="v7.3"))[0] != ID.record_canonical_key(mo_rec(version="v7.3.1"))[0]


def test_same_version_other_repo_has_other_key():
    assert ID.record_canonical_key(mo_rec(repo="other-org/other-repo"))[0] != ID.record_canonical_key(mo_rec())[0]


def test_published_entry_shapes():
    a = {"content_sha256": "a" * 64, "canonical_key": "k", "update_id": "u1", "extra": 1}
    assert ID.published_entry(a) == {"content_sha256": "a" * 64, "canonical_key": "k"}
    assert ID.published_entry({"content_sha256": "a" * 64, "update_id": "u"}) == {"content_sha256": "a" * 64, "canonical_key": None}
    e = ID.published_entry(mo_rec())
    assert e["canonical_key"] == BASE + VER and e["record_kind"] == "METADATA_ONLY"
    assert e["commit_sha"] == commit_of(VER) and e["release_classification"] == "FORMAL_RELEASE"


# ---- evidence comparison
def cand(kind, status="stable", commit=None):
    return SimpleNamespace(kind=kind, release_status=status, commit_sha=commit)


def test_compare_evidence_table():
    e = ID.published_entry(mo_rec(commit="a" * 40, cls="FORMAL_RELEASE"))
    cmp = ID.compare_metadata_only_evidence
    assert cmp(e, cand("release"), "a" * 40) == ("UNCHANGED", [])
    assert cmp(e, cand("tag", "unknown", "a" * 40), None) == ("UNCHANGED", [])
    assert cmp(e, cand("release"), "b" * 40)[0] == "CHANGED"
    assert cmp(e, cand("tag", "unknown", "b" * 40), None)[0] == "CHANGED"
    assert cmp(e, cand("release"), None)[0] == "UNDETERMINABLE"
    assert cmp(e, cand("release", "prerelease"), "a" * 40) == ("CHANGED", ["RELEASE_CLASSIFICATION_CHANGED"])
    assert cmp(e, cand("release", "unknown"), "a" * 40)[0] == "UNDETERMINABLE"
    e2 = ID.published_entry(mo_rec(commit="a" * 40, cls="TAG_ONLY"))
    assert cmp(e2, cand("release"), "a" * 40) == ("CHANGED", ["RELEASE_CLASSIFICATION_CHANGED"])
    assert cmp(e2, cand("tag", "unknown", "a" * 40), None)[0] == "UNCHANGED"


def test_compare_evidence_record_without_commit_is_undeterminable_not_changed():
    cmp = ID.compare_metadata_only_evidence
    for missing in (None, ""):
        e = dict(ID.published_entry(mo_rec(commit="a" * 40, cls="FORMAL_RELEASE")), commit_sha=missing)
        assert cmp(e, cand("release"), "b" * 40) == ("UNDETERMINABLE", ["RECORD_COMMIT_MISSING"])
        assert cmp(e, cand("tag", "unknown", "a" * 40), None) == ("UNDETERMINABLE", ["RECORD_COMMIT_MISSING"])


# ---- plan decisions
def test_release_candidate_with_metadata_only_record_is_excluded_not_new():
    col = collect(VER, releases=releases_resp((VER, False, False)))
    p = plan_for(col, published=pub(mo_rec()))
    d = only(p, "release")
    assert (d["decision"], d["reason_code"]) == ("EXCLUDED", "DUPLICATE_CANONICAL_KEY")
    assert d["identity_match"]["evidence_state"] == "UNCHANGED" and d["identity_match"]["matched_record_kind"] == "METADATA_ONLY"
    assert only(p, "tag")["reason_code"] == "TAG_COVERED_BY_RELEASE"
    assert_safe(p, d)


def test_tag_candidate_with_tag_only_record_is_excluded_not_new():
    p = plan_for(collect(VER), published=pub(mo_rec(cls="TAG_ONLY")))
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("EXCLUDED", "DUPLICATE_CANONICAL_KEY")
    assert_safe(p, d)


def test_same_version_other_repo_is_new():
    p = plan_for(collect(VER), published=pub(mo_rec(repo="other-org/other-repo")))
    assert p["candidates"][0]["decision"] == "NEW" and "identity_match" not in p["candidates"][0]


def test_version_prefix_does_not_collide():
    p = plan_for(collect("v7.3.10"), published=pub(mo_rec(version="v7.3.1")))
    assert p["candidates"][0]["decision"] == "NEW"


def test_commit_url_tag_only_record_matches_tag_candidate():
    r = mo_rec(cls="TAG_ONLY", url="https://github.com/example-org/example-repo/commit/" + commit_of(VER))
    p = plan_for(collect(VER), published=pub(r))
    assert p["candidates"][0]["reason_code"] == "DUPLICATE_CANONICAL_KEY"


def test_commit_moved_needs_review():
    p = plan_for(collect(VER), published=pub(mo_rec(commit="d" * 40, cls="TAG_ONLY")))
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("PENDING", "EVIDENCE_CHANGED_REVIEW_REQUIRED")
    assert d["identity_match"]["evidence_reasons"] == ["COMMIT_CHANGED"]
    assert_safe(p, d)


def test_tag_only_record_now_has_release_needs_review():
    p = plan_for(collect(VER, releases=releases_resp((VER, False, False))), published=pub(mo_rec(cls="TAG_ONLY")))
    d = only(p, "release")
    assert (d["decision"], d["reason_code"]) == ("PENDING", "EVIDENCE_CHANGED_REVIEW_REQUIRED")
    assert "RELEASE_CLASSIFICATION_CHANGED" in d["identity_match"]["evidence_reasons"]
    assert_safe(p, d)


def test_commit_unavailable_is_undeterminable():
    col = collect("v1", releases=releases_resp((VER, False, False)))  # no tag for VER: its commit is unknown
    p = plan_for(col, published=pub(mo_rec()))
    d = only(p, "release")
    assert (d["decision"], d["reason_code"]) == ("PENDING", "IDENTITY_EVIDENCE_UNDETERMINABLE")
    assert P.verify_plan(p) == [] and [x["update_id"] for x in p["candidates"] if x["decision"] == "NEW"] == ["syn-tag-v1"]


def test_failed_source_gives_fetch_failed_never_new():
    col = collect(state_fail=500, releases=releases_resp((VER, False, False)))
    p = plan_for(col, published=pub(mo_rec()))
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("PENDING", "IDENTITY_EVIDENCE_FETCH_FAILED")
    assert d["identity_match"]["evidence_state"] == "UNDETERMINABLE"
    assert P.verify_plan(p) == [] and p["counts"]["to_process"] == 0 and p["outcome"] == "COLLECTION_FAILED"


def test_content_sha256_difference_alone_does_not_change_decision():
    col = collect(VER, releases=releases_resp((VER, False, False)))
    a = plan_for(col, published=pub(mo_rec(content_sha256=H("one"))))
    b = plan_for(col, published=pub(mo_rec(content_sha256=H("two"))))
    assert only(a, "release") == only(b, "release") and only(a, "release")["decision"] == "EXCLUDED"


def test_two_published_records_sharing_a_key_are_ambiguous():
    other = mo_rec(update_id="syn-metadata-only-dup", content_sha256=H("dup"))
    p = plan_for(collect(VER), published=pub(mo_rec(), other))
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("PENDING", "AMBIGUOUS_IDENTITY")
    assert d["identity_match"]["evidence_reasons"] == sorted([mo_rec()["update_id"], "syn-metadata-only-dup"])
    assert_safe(p, d)


def test_analyzed_record_is_never_altered_or_promoted():
    c = collect(VER).candidates[0].candidate
    published = {"syn-other": {"content_sha256": H("x"), "canonical_key": c.canonical_key}}
    before = json.dumps(published, sort_keys=True)
    p = plan_for(collect(VER), published=published)
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("EXCLUDED", "DUPLICATE_CANONICAL_KEY")
    assert d["identity_match"]["matched_record_kind"] == "ANALYZED" and json.dumps(published, sort_keys=True) == before
    assert P.verify_plan(p) == []


def test_published_tag_record_then_later_release_stays_excluded():
    tag = collect(VER).candidates[0].candidate
    published = {tag.update_id: {"content_sha256": tag.content_sha256, "canonical_key": tag.canonical_key}}
    p = plan_for(collect(VER, releases=releases_resp((VER, False, False))), published=published)
    assert only(p, "release")["reason_code"] == "DUPLICATE_CANONICAL_KEY"
    assert only(p, "tag")["reason_code"] == "TAG_COVERED_BY_RELEASE"
    assert P.verify_plan(p) == []


def test_plan_is_deterministic():
    col = collect(VER, "v7.4.0", releases=releases_resp((VER, False, False)))
    published = pub(mo_rec(), mo_rec(version="v7.4.0", commit="e" * 40))
    a, b = plan_for(col, published=published), plan_for(col, published=published)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) and P.verify_plan(a) == []


# ---- loaders
def test_load_published_and_remote_state_derive_the_same_key(tmp_path):
    r = dict(mo_rec(), schema_version="adp-metadata-only-record/v1")
    d = tmp_path / "updates" / r["update_id"] / r["content_sha256"][:8]
    d.mkdir(parents=True)
    write_json(str(d / "data.json"), r)
    local = PL.load_published(str(tmp_path))
    tree = {"truncated": False, "tree": [entry(r["update_id"], r["content_sha256"][:8], "f" * 40)]}
    remote = RS.load_remote_state(RemoteClient(tree, {"f" * 40: r}), "o/r")["published"]
    assert local == remote == pub(r) and local[r["update_id"]]["canonical_key"] == BASE + VER


def test_remote_state_ambiguous_identity_fails_closed():
    r = mo_rec(url="https://example.invalid/x")
    tree = {"truncated": False, "tree": [entry(r["update_id"], r["content_sha256"][:8], "f" * 40)]}
    with pytest.raises(RS.RemoteStateError) as ei:
        RS.load_remote_state(RemoteClient(tree, {"f" * 40: r}), "o/r")
    assert ei.value.code == "IDENTITY_AMBIGUOUS"


def test_load_published_ambiguous_identity_raises_value_error(tmp_path):
    r = mo_rec(url="https://example.invalid/x")
    d = tmp_path / "updates" / r["update_id"] / r["content_sha256"][:8]
    d.mkdir(parents=True)
    write_json(str(d / "data.json"), r)
    with pytest.raises(ValueError):
        PL.load_published(str(tmp_path))


def test_every_repo_metadata_only_record_derives_a_unique_key():
    root = os.path.join(os.path.dirname(__file__), "..", "..", "data")
    published = PL.load_published(root)
    mos = {u: e for u, e in published.items() if e.get("record_kind") == "METADATA_ONLY"}
    keys = [e["canonical_key"] for e in mos.values()]
    assert all(keys) and len(keys) == len(set(keys))
    assert len(mos) == len([f for f in glob.glob(os.path.join(root, "updates", "*", "*", "data.json"))
                            if json.load(open(f, encoding="utf-8")).get("record_kind") == "METADATA_ONLY"])


def test_unrelated_optional_source_failure_is_not_a_fetch_failure():
    srcs = [make_source(), make_source(sid="syn-rel", endpoints=[REL]),
            make_source(sid="syn-aux", role="AUXILIARY", endpoints=["repos/example-org/example-repo/contents/X.md"])]
    ads = {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: tags_resp("v1")})),
           "syn-rel": A.GitHubAdapter(FakeClient({REL: releases_resp((VER, False, False))})),
           "syn-aux": A.GitHubAdapter(FakeClient({"repos/example-org/example-repo/contents/X.md": A.Response(500)}))}
    col = C.collect_package(make_registry(*srcs), "syn", ads, NOW)
    assert any(o.source_id == "syn-aux" and o.status != "OK" for o in col.outcomes)
    p = plan_for(col, published=pub(mo_rec()))
    d = only(p, "release")
    assert (d["decision"], d["reason_code"]) == ("PENDING", "IDENTITY_EVIDENCE_UNDETERMINABLE")


def test_truncated_tag_list_is_persistently_pending_and_never_new():
    col = collect("v1", releases=releases_resp((VER, False, False)))  # VER missing from the tag list (e.g. beyond max_pages)
    for _ in range(2):  # same result every run: documented residual risk, never NEW
        d = only(plan_for(col, published=pub(mo_rec())), "release")
        assert (d["decision"], d["reason_code"]) == ("PENDING", "IDENTITY_EVIDENCE_UNDETERMINABLE")
