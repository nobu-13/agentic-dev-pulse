"""Tag-only classification from an inventory snapshot, and analyzed-record gates staying strict. SYNTHETIC data only."""
import json

from adp import inventory as INV
from adp import metadata_only as MO
from test_adp_inventory import NOW, REPO, Fake, by, page, rel, routes, tg


def snap():
    r = routes(page([rel("v1.1.0")]), None, page([tg("v1.1.0", 1), tg("v1.0.0", 2), tg("nightly", 3), tg("v1.2.0-preview.1", 4)], name="tags"))
    return INV.build_snapshot(Fake(r), NOW, REPO)


def test_tag_without_release_is_tag_only_never_formal():
    v = by(snap())
    assert MO.release_class(v["v1.1.0"]) == "FORMAL_RELEASE"
    assert MO.release_class(v["v1.0.0"]) == "TAG_ONLY" and v["v1.0.0"]["has_release"] is False
    assert MO.release_class(v["nightly"]) == "TAG_ONLY"
    assert MO.release_class(v["v1.2.0-preview.1"]) == "PRERELEASE"
    assert v["v1.0.0"]["published_at"] is None and v["v1.0.0"]["published_at_source"] == "UNKNOWN"


def test_tag_only_record_from_snapshot_has_unknown_date_and_no_release():
    v = by(snap())["v1.0.0"]
    r = MO.build_record(v, "syn", "syn-tags", REPO)
    assert r["github_release_exists"] is False and r["published_date"]["state"] == "UNKNOWN"
    assert MO.validate_record(r) == []


def test_inventory_classification_strings_unchanged():
    assert INV.CLASSES == ("FORMAL_RELEASE", "PRERELEASE", "DRAFT", "TAG_ONLY_FORMAL_CANDIDATE", "TAG_ONLY_UNKNOWN")


def test_analyzed_record_gates_not_relaxed():
    from adp import gate as G
    assert G.BLOCK == "BLOCK"
    for k in ("analysis.agentic", "policy.release_status", "permission.publish", "schema.record"):
        assert G.DEFAULT_SEVERITY[k] == "BLOCK"
    assert {"schema.record", "permission.publish", "analysis.agentic"} <= G.LOCKED_BLOCK
