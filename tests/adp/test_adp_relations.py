"""Cross-package relations and duplicate prevention. All records are SYNTHETIC."""
import copy

from adp import record as Rec
from adp import relations as R
from adp_helpers import make_record

KEY = "https://example.invalid/shared"


def rec(uid, pkg, key=None, **over):
    r = make_record(uid, package=pkg, **over)
    r["update_id"] = uid
    if key:
        r["canonical_key"] = key
    return r


def test_owner_is_canonical_and_gets_also_relevant_to():
    a, b = rec("alpha-v1", "alpha", KEY), rec("beta-v1", "beta", KEY)
    res = R.resolve([a, b], [{"canonical_key": KEY, "owner": "alpha", "also_relevant_to": ["beta"]}], {"alpha", "beta"})
    assert res["verdict"] == "PASS"
    assert [r["update_id"] for r in res["records"]] == ["alpha-v1"]
    assert res["records"][0]["also_relevant_to"] == ["beta"]
    assert res["suppressed"] == [{"update_id": "beta-v1", "reason": "NON_OWNER_DUPLICATE", "owner": "alpha"}]
    assert Rec.validate_record(res["records"][0]) == []


def test_ambiguous_owner_gives_review_and_no_merge():
    a, b = rec("alpha-v1", "alpha", KEY), rec("beta-v1", "beta", KEY)
    a["review_status"] = b["review_status"] = "APPROVED"
    res = R.resolve([a, b], [])
    assert res["verdict"] == "REVIEW"
    assert res["findings"][0]["code"] == "AMBIGUOUS_OWNER"
    assert len(res["records"]) == 2
    assert {r["review_status"] for r in res["records"]} == {"REVIEW_REQUIRED"}


def test_owner_mismatch_is_review():
    res = R.resolve([rec("alpha-v1", "alpha", KEY)], [{"canonical_key": KEY, "owner": "beta"}])
    assert res["verdict"] == "REVIEW" and res["findings"][0]["code"] == "OWNER_MISMATCH"


def test_rerun_is_idempotent_and_creates_no_duplicates():
    recs = [rec("alpha-v1", "alpha", KEY), rec("beta-v1", "beta", KEY)]
    decl = [{"canonical_key": KEY, "owner": "alpha", "also_relevant_to": ["beta"]}]
    first = R.resolve(recs, decl)
    second = R.resolve(first["records"] + recs, decl)
    assert second["records"] == first["records"]
    assert len({r["update_id"] for r in second["records"]}) == len(second["records"])


def test_same_record_twice_is_collapsed():
    a = rec("alpha-v1", "alpha")
    res = R.resolve([a, copy.deepcopy(a)])
    assert len(res["records"]) == 1 and res["verdict"] == "PASS"
    assert res["suppressed"][0]["reason"] == "DUPLICATE_SAME_CONTENT"


def test_same_id_different_content_is_review():
    a, b = rec("alpha-v1", "alpha"), rec("alpha-v1", "alpha", text_hash="f" * 64)
    res = R.resolve([a, b])
    assert res["verdict"] == "REVIEW" and res["findings"][0]["code"] == "DUPLICATE_UPDATE_ID_CONFLICT"


def test_relations_validated():
    a, b = rec("alpha-v1", "alpha", "https://example.invalid/a"), rec("beta-v1", "beta", "https://example.invalid/b")
    ok = R.resolve([a, b], [{"canonical_key": "https://example.invalid/a",
                             "relations": [{"update_id": "beta-v1", "kind": "related", "note": "synthetic"}]}])
    assert ok["verdict"] == "PASS" and ok["records"][0]["relations"][0]["update_id"] == "beta-v1"
    assert Rec.validate_record(ok["records"][0]) == []
    for bad in ({"update_id": "alpha-v1", "kind": "related"}, {"update_id": "missing", "kind": "related"},
                {"update_id": "beta-v1", "kind": "merged"}):
        res = R.resolve([a, b], [{"canonical_key": "https://example.invalid/a", "relations": [bad]}])
        assert res["verdict"] == "REVIEW" and res["findings"][0]["code"] == "RELATION_INVALID"
        assert res["records"][0]["relations"] == []


def test_unknown_package_is_review_and_self_is_flagged():
    a = rec("alpha-v1", "alpha", KEY)
    res = R.resolve([a], [{"canonical_key": KEY, "also_relevant_to": ["ghost", "alpha"]}], {"alpha"})
    assert {f["code"] for f in res["findings"]} == {"UNKNOWN_PACKAGE", "ALSO_RELEVANT_SELF"}
    assert res["records"][0]["also_relevant_to"] == []


def test_inputs_not_modified():
    a = rec("alpha-v1", "alpha", KEY)
    before = copy.deepcopy(a)
    R.resolve([a], [{"canonical_key": KEY, "also_relevant_to": ["beta"]}])
    assert a == before


def test_no_package_specific_logic_in_core():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[2] / "src" / "adp"
    text = (root / "relations.py").read_text(encoding="utf-8").lower()
    assert "aidlc" not in text and "kiro" not in text
