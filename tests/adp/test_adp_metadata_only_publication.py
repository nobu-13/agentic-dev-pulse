"""Metadata-only items in the formal publish-check. SYNTHETIC data in temp dirs, plus the committed real candidates (never written).

Positive evidence only: an unapproved, stale, mismatched or analysis-carrying Metadata-only item is never publishable, and the
analyzed-record rules are not loosened (they are covered by test_adp_publish_check.py and test_adp_withdrawal.py)."""
import copy
import json
from pathlib import Path

import pytest

from adp import cli
from adp import metadata_only as MO
from adp import publish_check as PC
from adp.registry import Registry
from adp.util import write_json
from test_adp_metadata_only import C40, inv, rec as mo_rec, registry as mo_registry
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RETRIEVED = "2026-12-09T00:00:00Z"
CANDIDATES = ROOT / "docs" / "evidence" / "phase-1" / "backfill-readiness" / "backfill" / "metadata-only" / "candidates"


def marker(r, **kw):
    m = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2030-01-01T00:00:00Z",
         "reviewed_content_sha256": r["content_sha256"], "reviewed_version": r["version"], "reviewed_commit_sha": r["commit_sha"]}
    m.update(kw)
    return m


def published_record(**kw):
    r = mo_rec(review_status="PUBLISHED", **kw)
    return r


def write_tree(root, r=None, edit=None, human=True):
    """A data dir with one Metadata-only item. edit(index, item, detail, record) may break it."""
    r = r or published_record()
    hr = marker(r) if human else None
    detail = MO.publication_detail(r, RETRIEVED, hr)
    item = dict(MO.site_item(r, RETRIEVED))
    if hr:
        item["human_review"] = copy.deepcopy(hr)
    index = {"schema_version": "adp-site-data/v1", "published": True, "preview_not_published": False, "data_origin": "REAL",
             "items": [item]}
    if edit:
        edit(index, item, detail, r)
    site = Path(root) / "site-data"
    (site / "updates").mkdir(parents=True, exist_ok=True)
    write_json(str(site / "index.json"), index)
    write_json(str(site / "updates" / (item["update_id"] + ".json")), detail)
    return str(root)


def codes(root, reg=None, snapshot=None):
    return {c for c, _ in PC.check_published(root, reg or mo_registry(), allow_any_dir=True, inventory_snapshot=snapshot)}


def test_valid_metadata_only_item_is_accepted(tmp_path):
    assert PC.check_published(write_tree(tmp_path), mo_registry(), allow_any_dir=True) == []


def test_valid_item_with_matching_snapshot_is_accepted(tmp_path):
    assert codes(write_tree(tmp_path), snapshot={"versions": [inv()]}) == set()


def test_snapshot_disagreement_rejects(tmp_path):
    v = inv(commit="d" * 40)
    assert "SNAPSHOT_COMMIT_MISMATCH" in codes(write_tree(tmp_path), snapshot={"versions": [v]})
    assert "SNAPSHOT_VERSION_MISSING" in codes(write_tree(tmp_path / "x"), snapshot={"versions": []})


# ---- the unapproved and stale cases: never publishable
def test_unapproved_record_is_not_publishable(tmp_path):
    r = mo_rec()  # REVIEW_REQUIRED, as every committed candidate
    root = write_tree(tmp_path, r, human=False)
    c = codes(root)
    assert {"REVIEW_STATUS", "NO_HUMAN_REVIEW", "MO_NO_HUMAN_REVIEW", "MO_REVIEW_STATUS"} <= c


def test_review_required_status_with_a_marker_is_still_rejected(tmp_path):
    r = mo_rec()
    root = write_tree(tmp_path, r)
    assert "MO_REVIEW_STATUS" in codes(root)


@pytest.mark.parametrize("name,edit,expected", [
    ("pending marker on detail", lambda i, it, d, r: d["human_review"].update(decision="PENDING"), "MO_NO_HUMAN_REVIEW"),
    ("rejected marker on detail", lambda i, it, d, r: d["human_review"].update(decision="REJECTED"), "MO_NO_HUMAN_REVIEW"),
    ("no marker on item", lambda i, it, d, r: it.pop("human_review"), "NO_HUMAN_REVIEW"),
    ("no marker on detail", lambda i, it, d, r: d.pop("human_review"), "MO_NO_HUMAN_REVIEW"),
    ("marker without reviewer", lambda i, it, d, r: (d["human_review"].update(reviewed_by=" "), it["human_review"].update(reviewed_by=" ")), "MO_NO_HUMAN_REVIEW"),
    ("hash of another record", lambda i, it, d, r: (d["human_review"].update(reviewed_content_sha256="0" * 64), it["human_review"].update(reviewed_content_sha256="0" * 64)), "MO_STALE_REVIEW"),
    ("marker for another version", lambda i, it, d, r: (d["human_review"].update(reviewed_version="v9.9.9"), it["human_review"].update(reviewed_version="v9.9.9")), "MO_VERSION_NOT_ATTESTED"),
    ("marker for another commit", lambda i, it, d, r: (d["human_review"].update(reviewed_commit_sha="e" * 40), it["human_review"].update(reviewed_commit_sha="e" * 40)), "MO_COMMIT_NOT_ATTESTED"),
    ("item and detail markers differ", lambda i, it, d, r: it["human_review"].update(reviewed_by="someone else"), "MARKER_MISMATCH"),
    ("index not PUBLISHED", lambda i, it, d, r: it.update(review_status="REVIEW_REQUIRED"), "REVIEW_STATUS"),
    ("index preview", lambda i, it, d, r: i.update(preview_not_published=True), "PREVIEW"),
])
def test_marker_and_status_negatives(tmp_path, name, edit, expected):
    assert expected in codes(write_tree(tmp_path, edit=edit)), name


def test_record_edited_after_review_is_rejected(tmp_path):
    def edit(i, it, d, r):
        d["metadata_only_record"]["reason_not_analyzable"]["detail"] = "edited after the review"
    c = codes(write_tree(tmp_path, edit=edit))
    assert "MO_CONTENT_HASH" in c


def test_record_edited_and_rehashed_needs_a_new_review(tmp_path):
    def edit(i, it, d, r):
        mo = d["metadata_only_record"]
        mo["reason_not_analyzable"]["detail"] = "edited and rehashed"
        mo["content_sha256"] = MO.content_hash(mo)
    assert "MO_STALE_REVIEW" in codes(write_tree(tmp_path, edit=edit))


# ---- source and URL
def test_source_negatives(tmp_path):
    root = write_tree(tmp_path)
    assert "MO_PUBLICATION_NOT_GRANTED" in codes(root, mo_registry(granted=False))
    from adp_helpers import make_registry, make_source
    other = make_source(sid="other-src", package="syn")
    assert "MO_UNKNOWN_SOURCE" in codes(root, make_registry(other))
    elig = make_source(sid="syn-tags", package="syn", eligibility_status="CONDITIONAL", enabled=False)
    elig["publication_permission"] = dict(elig["publication_permission"], state="GRANTED", basis=["LICENSE"])
    assert "MO_SOURCE_NOT_ELIGIBLE" in codes(root, make_registry(elig))
    wrong_pkg = make_source(sid="syn-tags", package="elsewhere")
    wrong_pkg["publication_permission"] = dict(wrong_pkg["publication_permission"], state="GRANTED", basis=["LICENSE"])
    assert "MO_SOURCE_PACKAGE_MISMATCH" in codes(root, make_registry(wrong_pkg))


@pytest.mark.parametrize("url,expected", [
    ("http://github.com/example-org/example-repo/releases/tag/v0.1.2", "MO_SCHEMA"),
    ("https://example.com/example-org/example-repo/releases/tag/v0.1.2", "MO_OFFICIAL_URL"),
    ("https://github.com/other-org/other-repo/releases/tag/v0.1.2", "MO_OFFICIAL_URL"),
    ("https://github.com/example-org/example-repo/releases/tag/v6.6.6", "MO_OFFICIAL_URL_VERSION_COMMIT"),
    ("https://github.com/example-org/example-repo", "MO_OFFICIAL_URL"),
    ("https://user:pw@github.com/example-org/example-repo/releases/tag/v0.1.2", "MO_OFFICIAL_URL"),
])
def test_url_negatives(tmp_path, url, expected):
    def edit(i, it, d, r):
        mo = d["metadata_only_record"]
        mo["official_source"]["url"] = url
        mo["content_sha256"] = MO.content_hash(mo)
        d["human_review"]["reviewed_content_sha256"] = mo["content_sha256"]
        it["human_review"]["reviewed_content_sha256"] = mo["content_sha256"]
    assert expected in codes(write_tree(tmp_path, edit=edit)), url


# ---- analysis content and shape
@pytest.mark.parametrize("place", ["record", "detail_record", "index", "detail_extra", "label"])
def test_analysis_content_is_rejected_everywhere(tmp_path, place):
    def edit(i, it, d, r):
        if place == "record":
            d["metadata_only_record"]["summary"] = {"en": "x", "ja": "y"}
            d["metadata_only_record"]["content_sha256"] = MO.content_hash(d["metadata_only_record"])
        elif place == "detail_record":
            d["record"]["summary"] = {"en": "This version fixes bugs.", "ja": "x"}
        elif place == "index":
            it["summary"] = {"en": "This version fixes bugs.", "ja": "x"}
        elif place == "detail_extra":
            d["claims"] = [{"claim_id": "c1"}]
        elif place == "label":
            d["labels"]["analysis_state"] = "ANALYZED"
    assert codes(write_tree(tmp_path, edit=edit)), place


def test_missing_contract_record_is_rejected(tmp_path):
    assert "MO_NO_RECORD" in codes(write_tree(tmp_path, edit=lambda i, it, d, r: d.pop("metadata_only_record")))


def test_metadata_only_cannot_pass_as_analyzed(tmp_path):
    """The kind marker is dropped from the index item and the labels: the contract record in the detail still routes it to the
    Metadata-only rules, which reject the mismatch."""
    def edit(i, it, d, r):
        it.pop("record_kind")
        d["labels"].pop("record_kind")
    c = codes(write_tree(tmp_path, edit=edit))
    assert "MO_RECORD_KIND" in c
    assert "RECORD_SCHEMA" not in c  # never judged by the analyzed rules


def test_reason_not_analyzable_is_required(tmp_path):
    def edit(i, it, d, r):
        mo = d["metadata_only_record"]
        del mo["reason_not_analyzable"]
        mo["content_sha256"] = MO.content_hash(mo)
    assert "MO_SCHEMA" in codes(write_tree(tmp_path, edit=edit))


def test_data_origin_and_removed_flags_are_checked(tmp_path):
    assert "DATA_ORIGIN" in codes(write_tree(tmp_path, edit=lambda i, it, d, r: it.update(data_origin="SYNTHETIC")))
    assert "REMOVED_OR_CORRECTED" in codes(write_tree(tmp_path / "b", edit=lambda i, it, d, r: it.update(removed=True)))


# ---- Tag-only consistency
def tag_only_record(**kw):
    v = inv("TAG_ONLY_FORMAL_CANDIDATE", has_release=False, published=None, version="v0.2.0")
    return mo_rec(v=v, review_status="PUBLISHED", **kw)


def test_tag_only_metadata_only_item_is_accepted_with_tag_wording(tmp_path):
    r = tag_only_record()
    root = write_tree(tmp_path, r)
    # the official URL of a tag without a Release is the commit URL, not a Release page
    assert r["official_source"]["url"].endswith("/commit/" + C40) or "/releases/tag/" in r["official_source"]["url"]
    c = codes(root)
    assert c == set(), c
    item = json.loads((Path(root) / "site-data" / "index.json").read_text())["items"][0]
    assert item["release_classification"] == "TAG_ONLY" and "Tag-only" in item["summary"]["en"] and item["published_date"] is None


def test_tag_only_cannot_claim_a_release_or_a_date(tmp_path):
    def claim(i, it, d, r):
        mo = d["metadata_only_record"]
        mo["github_release_exists"] = True
        mo["content_sha256"] = MO.content_hash(mo)
    assert "MO_TAG_ONLY_RELEASE_CLAIMED" in codes(write_tree(tmp_path / "a", tag_only_record(), claim))

    def dated(i, it, d, r):
        mo = d["metadata_only_record"]
        mo["published_date"] = {"state": "CONFIRMED", "value": "2026-01-01", "source": "RELEASE_METADATA"}
        mo["content_sha256"] = MO.content_hash(mo)
    assert "MO_TAG_ONLY_RELEASE_DATE" in codes(write_tree(tmp_path / "b", tag_only_record(), dated))


def test_same_version_cannot_be_published_twice(tmp_path):
    root = write_tree(tmp_path)
    p = Path(root) / "site-data"
    idx = json.loads((p / "index.json").read_text())
    r2 = published_record()
    r2["update_id"] = "syn-metadata-only-v0-1-2-b"
    r2["content_sha256"] = MO.content_hash(r2)
    it2 = dict(MO.site_item(r2, RETRIEVED), human_review=marker(r2))
    idx["items"].append(it2)
    write_json(str(p / "index.json"), idx)
    write_json(str(p / "updates" / (r2["update_id"] + ".json")), MO.publication_detail(r2, RETRIEVED, marker(r2)))
    assert "DUPLICATE_VERSION" in codes(root)


# ---- the committed real candidates are not publishable
def test_committed_candidates_are_not_publishable_with_the_real_registry(tmp_path):
    reg = Registry.load()
    files = sorted(CANDIDATES.glob("v*.json"))
    assert len(files) == 7
    for f in files:
        r = json.loads(f.read_text())
        assert r["review_status"] == "REVIEW_REQUIRED"
        errs = {c for c, _ in MO.publication_check(r, None, reg)}
        assert {"NO_HUMAN_REVIEW", "REVIEW_STATUS"} <= errs, f.name
        # even when someone edits the status, an unreviewed hash is stale
        r2 = dict(r, review_status="PUBLISHED")
        r2["content_sha256"] = MO.content_hash(r2)
        assert "NO_HUMAN_REVIEW" in {c for c, _ in MO.publication_check(r2, None, reg)}


def test_committed_candidates_pass_the_mechanical_gate_with_the_real_registry():
    reg = Registry.load()
    for f in sorted(CANDIDATES.glob("v*.json")):
        assert MO.gate_check(json.loads(f.read_text()), reg) == [], f.name


# ---- CLI
def test_cli_publish_check_rejects_unapproved_and_accepts_nothing_for_the_repo(tmp_path, monkeypatch, capsys):
    root = write_tree(tmp_path, mo_rec(), human=False)
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    assert cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests"]) == 1
    # the repository has no data/site-data (fails closed), or exactly the approved registration (passes)
    assert cli.main(["publish-check", "--merge-context", "main"]) == (0 if registered_approval_only() else 1)
    capsys.readouterr()
    bad = tmp_path / "missing.json"
    assert cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests", "--inventory-snapshot", str(bad)]) == 1


def test_analyzed_rules_are_not_loosened():
    from adp import gate as G
    assert {"schema.record", "permission.publish", "analysis.agentic"} <= G.LOCKED_BLOCK
    assert PC.check_published.__defaults__[-1] is None  # snapshot is opt-in; nothing else about analyzed items depends on it


# ---- Tag-only publication control for ANALYZED records (consistency, tightening only)
def _tag_only_analyzed(i, it, d, r, **over):
    rc = {"classification": "TAG_ONLY", "github_release_exists": False, "published_date": None}
    rc.update(over.pop("rc", {}))
    r.setdefault("source_metadata", {})["release_classification"] = rc
    r["published_date"] = over.pop("published_date", None)
    r["release_status"] = over.pop("release_status", "unknown")
    r["source_type"] = over.pop("source_type", "github_tag")
    it["release_classification"] = over.pop("item_cls", "TAG_ONLY")
    d["labels"]["release_classification"] = over.pop("label_cls", "TAG_ONLY")


def test_analyzed_tag_only_record_consistent_is_not_rejected_for_tag_reasons(tmp_path):
    from test_adp_publish_check import codes as pc_codes, write_tree as pc_tree
    c = pc_codes(pc_tree(tmp_path, lambda i, it, d, r: _tag_only_analyzed(i, it, d, r)))
    assert "TAG_ONLY_INCONSISTENT" not in c


@pytest.mark.parametrize("over", [
    {"rc": {"github_release_exists": True}}, {"published_date": {"value": "2026-01-01", "precision": "day", "source": "x"}}, {"release_status": "stable"},
    {"source_type": "github_release"}, {"item_cls": None}, {"label_cls": "FORMAL"}])
def test_analyzed_tag_only_inconsistencies_are_rejected(tmp_path, over):
    from test_adp_publish_check import codes as pc_codes, write_tree as pc_tree

    def edit(i, it, d, r):
        _tag_only_analyzed(i, it, d, r, **copy.deepcopy(over))
        if it.get("release_classification") is None:
            it.pop("release_classification")
    assert "TAG_ONLY_INCONSISTENT" in pc_codes(pc_tree(tmp_path, edit)), over
