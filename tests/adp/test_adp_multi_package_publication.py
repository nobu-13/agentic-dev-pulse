"""Publication of more than one package: every non-AI-DLC record in data/ is validated generically, versionless duplicates are told apart
by canonical identity, and the AI-DLC protection (adp_helpers) still detects any change of an AI-DLC file or index entry while
allowing added records of other packages. On main (AI-DLC only) the generic checks run over zero records and pass; with Kiro records
in data/ they run over each of them."""
import copy
import json
import os
import subprocess
from pathlib import Path

import pytest

import adp_helpers as H
from adp import publish_check as PC
from adp import quality as Q
from adp import record as Rec
from adp.identity import identity_key
from adp.util import REPO_ROOT

ROOT = Path(REPO_ROOT)
DATA = ROOT / "data"


def _index():
    return json.loads((DATA / "site-data" / "index.json").read_text(encoding="utf-8"))


def _other_details():
    return [(u, d) for u, d in H.site_details() if d["record"].get("package") != "aidlc"]


# ---------------------------------------------------------------------------------------- generic validation of other packages

def test_P_every_non_aidlc_record_is_valid_approved_and_from_a_registered_package():
    packages = {p.parent.name for p in (ROOT / "packages").glob("*/package.json")}
    for uid, d in _other_details():
        rec = d["record"]
        assert Rec.validate_record(rec) == [], uid
        assert rec["update_id"] == uid and rec["package"] in packages, uid
        assert rec["review_status"] == "APPROVED", uid
        assert not rec.get("synthetic") and not rec.get("removed") and not rec.get("corrected"), uid
        assert d["human_review"]["decision"] == "APPROVED", uid
        assert d["labels"]["preview_not_published"] is False, uid


def test_P_the_published_data_passes_the_publication_check_in_the_main_context():
    assert PC.check_published(str(DATA), merge_context="main") == []


def test_P_identities_are_unique_across_all_packages():
    seen = {}
    for uid, d in H.site_details():
        rec = d["record"]
        key = identity_key(rec.get("canonical_key") or rec.get("source_url"))
        assert key, uid
        assert key not in seen, (uid, seen.get(key))
        seen[key] = uid
    assert len(seen) == len(H.site_details())


def test_P_sources_of_other_packages_are_registered_and_permitted():
    for uid, d in _other_details():
        rec = d["record"]
        approved = Q.package_approved_source_ids(rec["package"])
        assert approved, rec["package"]
        assert Q.source_use_findings(rec, approved) == [], uid


def test_P_other_package_titles_and_summaries_have_japanese_and_english():
    for uid, d in _other_details():
        rec = d["record"]
        for field in ("title", "summary"):
            assert set(rec[field]) >= {"ja", "en"} and rec[field]["ja"].strip() and rec[field]["en"].strip(), (uid, field)


def test_P_index_and_detail_agree_for_every_item_of_every_package():
    idx = _index()
    details = dict(H.site_details())
    assert [i["update_id"] for i in idx["items"]].count(idx["items"][0]["update_id"]) == 1
    assert {i["update_id"] for i in idx["items"]} == set(details)
    for it in idx["items"]:
        rec = details[it["update_id"]]["record"]
        for k in ("package", "title", "summary", "review_status", "source_url", "version"):
            if k in it:
                assert it[k] == rec.get(k), (it["update_id"], k)


# ---------------------------------------------------------------------------------------- versionless duplicates (synthetic)

URL_A = "https://kiro.dev/changelog/extensions/synthetic-article-a"
URL_B = "https://kiro.dev/changelog/extensions/synthetic-article-b"


def _two_item_tree(tmp_path, specs):
    """A site-data tree with one item per spec (uid, package, version, canonical_key, source_url) built on the publish-check fixture."""
    from test_adp_publish_check import write_tree
    root = write_tree(tmp_path / "a", uid=specs[0][0])
    site = Path(root) / "site-data"
    index = json.loads((site / "index.json").read_text(encoding="utf-8"))
    base = json.loads((site / "updates" / (specs[0][0] + ".json")).read_text(encoding="utf-8"))
    index["items"] = []
    for uid, pkg, version, ck, url in specs:
        d = copy.deepcopy(base)
        d["record"].update(update_id=uid, package=pkg, version=version, canonical_key=ck, source_url=url)
        d["record"]["discussion"]["key"] = uid
        item = copy.deepcopy(json.loads((site / "index.json").read_text(encoding="utf-8"))["items"][0])
        item.update(update_id=uid, package=pkg)
        index["items"].append(item)
        (site / "updates" / (uid + ".json")).write_text(json.dumps(d), encoding="utf-8")
    (site / "index.json").write_text(json.dumps(index), encoding="utf-8")
    return root


def _dup(root):
    from test_adp_publish_check import granted_registry
    got = {c for c, _ in PC.check_published(root, granted_registry(), allow_any_dir=True)}
    assert "RECORD_SCHEMA" not in got, got  # the fixture records are valid, so the duplicate check really ran for both items
    return "DUPLICATE_VERSION" in got


def test_N_the_same_versionless_article_under_two_update_ids_is_rejected(tmp_path):
    root = _two_item_tree(tmp_path, [("kiro-syn-one", "kiro", None, URL_A, URL_A + ".md"), ("kiro-syn-two", "kiro", None, URL_A, URL_A)])
    assert _dup(root)


def test_P_different_versionless_articles_are_accepted(tmp_path):
    root = _two_item_tree(tmp_path, [("kiro-syn-one", "kiro", None, URL_A, URL_A + ".md"), ("kiro-syn-two", "kiro", None, URL_B, URL_B + ".md")])
    assert not _dup(root)


def test_N_a_versioned_aidlc_duplicate_is_still_rejected(tmp_path):
    ck1 = "https://github.com/example-org/example-repo/releases/tag/v1.0.0"
    root = _two_item_tree(tmp_path, [("aidlc-syn-one", "aidlc", "1.0.0", ck1, ck1), ("aidlc-syn-two", "aidlc", "1.0.0", ck1 + "-again", ck1 + "-again")])
    assert _dup(root)


# ---------------------------------------------------------------------------------------- AI-DLC protection with other packages present

def _git(root, *a):
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout


def _aidlc_rec(uid, h):
    return {"update_id": uid, "package": "aidlc", "source_url": "https://example.invalid/%s" % uid, "content_sha256": h}


def _put(root, rel, doc):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def _add_record(root, uid, pkg, h, h8):
    rec = _aidlc_rec(uid, h)
    rec["package"] = pkg
    _put(root, "data/updates/%s/%s/data.json" % (uid, h8), rec)
    _put(root, "data/site-data/updates/%s.json" % uid, {"record": rec, "human_review": {"decision": "APPROVED"}})


def _index_doc(root, entries):
    _put(root, "data/site-data/index.json", {"items": [{"update_id": u, "package": p, "source_url": "https://example.invalid/%s" % u} for u, p in entries]})


@pytest.fixture
def mini(tmp_path):
    """A git repo whose committed data/ holds two AI-DLC records; the working tree starts identical (the registered era is HEAD)."""
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "config", "user.email", "t@example.invalid")
    _git(r, "config", "user.name", "t")
    for n in ("aidlc-one", "aidlc-two"):
        _add_record(r, n, "aidlc", "a" * 64, "aaaaaaaa")
    _index_doc(r, [("aidlc-one", "aidlc"), ("aidlc-two", "aidlc")])
    _git(r, "add", "-A")
    _git(r, "commit", "-q", "-m", "base")
    return r


def test_P_adding_kiro_records_and_index_items_is_not_a_change_of_aidlc(mini):
    assert H.data_changes_beyond_content_updates(mini) == []
    _add_record(mini, "kiro-changelog-x", "kiro", "b" * 64, "bbbbbbbb")
    _index_doc(mini, [("aidlc-one", "aidlc"), ("kiro-changelog-x", "kiro"), ("aidlc-two", "aidlc")])
    assert H.data_changes_beyond_content_updates(mini) == []
    assert H.aidlc_ids(mini) == ["aidlc-one", "aidlc-two"]
    assert [r["update_id"] for r in H.non_aidlc_records(mini)] == ["kiro-changelog-x"]
    assert H.protected_aidlc_paths(mini) == ["data/updates/aidlc-one/", "data/site-data/updates/aidlc-one.json",
                                             "data/updates/aidlc-two/", "data/site-data/updates/aidlc-two.json"]


def test_N_a_modified_aidlc_record_file_is_detected(mini):
    _put(mini, "data/updates/aidlc-one/aaaaaaaa/data.json", dict(_aidlc_rec("aidlc-one", "a" * 64), title="edited"))
    assert H.data_changes_beyond_content_updates(mini) == ["M data/updates/aidlc-one/aaaaaaaa/data.json"]


def test_N_a_modified_aidlc_site_detail_is_detected(mini):
    _put(mini, "data/site-data/updates/aidlc-two.json", {"record": _aidlc_rec("aidlc-two", "a" * 64), "human_review": {"decision": "REJECTED"}})
    # a site detail may change only as part of a merge-gated content update; none exists here
    assert H.data_changes_beyond_content_updates(mini) == ["M data/site-data/updates/aidlc-two.json"]


def test_N_a_deleted_aidlc_file_is_detected(mini):
    os.remove(mini / "data" / "updates" / "aidlc-one" / "aaaaaaaa" / "data.json")
    assert H.data_changes_beyond_content_updates(mini) == ["D data/updates/aidlc-one/aaaaaaaa/data.json"]


def test_N_an_added_aidlc_record_or_a_file_next_to_a_registered_revision_is_detected(mini):
    _add_record(mini, "aidlc-three", "aidlc", "c" * 64, "cccccccc")
    got = H.data_changes_beyond_content_updates(mini)
    assert "A data/updates/aidlc-three/cccccccc/data.json" in got and "A data/site-data/updates/aidlc-three.json" in got
    _put(mini, "data/updates/aidlc-one/dddddddd/data.json", _aidlc_rec("aidlc-one", "d" * 64))
    assert "A data/updates/aidlc-one/dddddddd/data.json" in H.data_changes_beyond_content_updates(mini)


def test_N_an_aidlc_index_entry_changed_removed_or_reordered_is_detected(mini):
    _index_doc(mini, [("aidlc-two", "aidlc"), ("aidlc-one", "aidlc")])
    assert H.data_changes_beyond_content_updates(mini) == ["M data/site-data/index.json (AI-DLC entries)"]
    _index_doc(mini, [("aidlc-one", "aidlc")])
    assert H.data_changes_beyond_content_updates(mini) == ["M data/site-data/index.json (AI-DLC entries)"]
    idx = json.loads((mini / "data" / "site-data" / "index.json").read_text(encoding="utf-8"))
    idx["items"] = [dict(i, source_url=i["source_url"] + "-x") for i in [{"update_id": "aidlc-one", "package": "aidlc", "source_url": "https://example.invalid/aidlc-one"},
                                                                          {"update_id": "aidlc-two", "package": "aidlc", "source_url": "https://example.invalid/aidlc-two"}]]
    (mini / "data" / "site-data" / "index.json").write_text(json.dumps(idx), encoding="utf-8")
    assert H.data_changes_beyond_content_updates(mini) == ["M data/site-data/index.json (AI-DLC entries)"]


def test_N_a_record_added_under_an_existing_aidlc_id_with_another_package_label_is_not_waved_through(mini):
    # the id exists in the era: adding a file under it never counts as "another package", whatever the record claims
    _put(mini, "data/updates/aidlc-one/eeeeeeee/data.json", dict(_aidlc_rec("aidlc-one", "e" * 64), package="kiro"))
    assert "A data/updates/aidlc-one/eeeeeeee/data.json" in H.data_changes_beyond_content_updates(mini)
