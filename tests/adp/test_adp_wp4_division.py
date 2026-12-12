"""WP4 taxonomy v2, three axes, label mapping, deterministic inventory and versionless plan reuse. Synthetic, no network."""
import copy
import random
import socket
from datetime import datetime, timezone

import pytest
from adp import kiro_division as KD
from adp import kiro_pinning as KP
from adp import plan as PLN
from adp.adapters import Candidate
from adp.collection import CollectionResult, MergedCandidate, SourceOutcome
from adp.kiro_feed import Entry
from adp.util import canonical_key, make_update_id

NOW = datetime(2026, 12, 12, 0, 0, 0, tzinfo=timezone.utc)
ROW = {"label": "IDE", "ui_category": "ide", "approved_by": "reviewer", "approved_at": "2026-12-01"}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def E(title, url="https://docs.example/c#a1", **kw):
    kw.setdefault("source_id", "syn-page")
    kw.setdefault("kind", "html")
    kw.setdefault("anchor", "a1")
    kw.setdefault("text", "synthetic body of " + title)
    return Entry(title=title, url=url, **kw)


def test_item_list_is_the_nine_candidates_and_nothing_is_confirmed():
    assert set(KD.ITEMS) == {"ide", "cli", "web", "crew", "extensions", "models", "powers", "mobile", "agents"}
    assert set(KD.CANDIDATE_ITEMS) == {"extensions", "models", "mobile", "agents"}
    assert all(v["class"] == "UNKNOWN" for v in KD.ITEM_TABLE.values())
    assert {k for k, v in KD.ITEM_TABLE.items() if v["is_division"]} == set(KD.PACKAGE_DIVISIONS)


def test_three_axes_stay_separate_and_unconfirmed_is_unknown():
    c = KD.classify_entry(E("Synthetic note", labels=("Release Notes",)))
    assert c["official_labels"] == ["Release Notes"] and c["official_classification"] == "SOURCE_DECLARED"
    assert c["division"] == "unclassified" and c["division_reason"] == "UNMAPPED_LABEL"
    assert c["source"] == {"source_id": "syn-page", "kind": "html"} and c["functional_classification"] == "UNKNOWN"
    n = KD.classify_entry(E("Synthetic note"))
    assert n["official_classification"] == "UNKNOWN" and n["division_reason"] == "NO_PRODUCT_EVIDENCE"


def test_label_map_applies_without_rewriting_the_label():
    c = KD.classify_entry(E("Synthetic note", labels=("IDE",)), [ROW])
    assert c["division"] == "ide" and c["division_reason"] == "LABEL_MAP" and c["official_labels"] == ["IDE"]


def test_candidate_items_are_related_items_not_divisions():
    c = KD.classify_entry(E("New models and mobile agents"))
    assert c["division"] == "unclassified" and set(c["functional_items"]) == {"mobile", "models", "agents"}
    assert c["functional_classification"] == "UNKNOWN"


def test_label_map_validation():
    assert KD.validate_label_rows([ROW]) == []
    cases = [([dict(ROW, ui_category="models")], "LABEL_ROW_CATEGORY"), ([dict(ROW, ui_category="mobile")], "LABEL_ROW_CATEGORY"),
             ([ROW, dict(ROW, label="ide")], "LABEL_ROW_DUPLICATE"), ([dict(ROW, approved_by="")], "LABEL_ROW_EMPTY"),
             ([dict(ROW, approved_at="soon")], "LABEL_ROW_DATE"), ([{"label": "x"}], "LABEL_ROW_FIELDS"), ("x", "LABEL_MAP_SHAPE")]
    for rows, code in cases:
        assert code in {c for c, _ in KD.validate_label_rows(rows)}
    with pytest.raises(ValueError):
        KD.label_map([dict(ROW, ui_category="agents")])


def make_entries():
    return [E("Kiro IDE update", url="https://docs.example/c#a1", anchor="a1", date="2026-12-01", labels=("IDE",)),
            E("Kiro CLI update", url="https://docs.example/c#a2", anchor="a2", date="2026-12-02"),
            E("Models added", url="https://docs.example/c#a3", anchor="a3", date="2026-12-03"),
            E("Kiro IDE update", url="https://other.example/p", anchor=None, url_scope="entry", date="2026-12-01", source_id="syn-feed", kind="rss", guid="g1")]


def test_inventory_is_order_independent_so_record_ids_do_not_depend_on_arrival():
    base = make_entries()
    ids = None
    for seed in range(8):
        e = list(base)
        random.Random(seed).shuffle(e)
        inv, _ = KD.build_inventory("kiro", e)
        cur = [(r["record_id"], r["entry_key"]) for r in inv["records"]]
        ids = ids or cur
        assert cur == ids
    assert inv["counts"]["records"] == len(inv["records"]) and inv["records"][0]["functional_classification"] == "UNKNOWN"


def test_inventory_content_and_pins():
    pin = KP.pin_response("syn-page", "https://docs.example/c", b"x", NOW, '"e"', None)
    inv, res = KD.build_inventory("kiro", make_entries(), [pin], [ROW])
    assert inv["schema_version"] == "adp-kiro-inventory/v1" and inv["pins"][0]["content_sha256"] == pin["content_sha256"]
    assert inv["counts"]["by_division"].get("ide", 0) >= 1 and inv["counts"]["by_division"].get("unclassified", 0) >= 1
    assert all(r["record_id"].startswith("kiro-") for r in inv["records"]) and "text" not in repr(inv["records"][0])
    again, _ = KD.build_inventory("kiro", make_entries(), [pin], [ROW])
    assert again == inv


# --------------------------------------------------------------------------------------- versionless plan reuse

def cand(rec, text_hash=None):
    url = rec.members[0].url
    return Candidate(make_update_id("kiro", "feed", rec.record_id), "feed", rec.members[0].source_id, canonical_key(url), url,
                     rec.members[0].title, None, rec.members[0].date, text_hash or rec.content_sha256, None)


def plan_for(recs, published=None, hashes=None):
    merged = [MergedCandidate(cand(r, (hashes or {}).get(r.record_id)), ["syn-page"]) for r in recs]
    col = CollectionResult("kiro", "COMPLETE", [SourceOutcome("syn-page", "REQUIRED", "OK", len(merged), scope="COMPLETE_HISTORY")], merged, {})
    p = PLN.build_plan(col, "s1", NOW, published=published, synthetic=True)
    assert PLN.verify_plan(p) == []
    return p


def versionless_records(title="Models added", body="synthetic body of Models added"):
    e = E(title, text=body, date="2026-12-03")
    inv, res = KD.build_inventory("kiro", [e])
    assert res.records[0].entry_key.startswith("url:")
    return res.records


def test_versionless_entries_reuse_plan_new_unchanged_content_update():
    recs = versionless_records()
    p1 = plan_for(recs)
    d = p1["candidates"][0]
    assert d["decision"] == "NEW" and p1["counts"]["to_process"] == 1 and p1["outcome"] == "UPDATES"
    pub = {d["update_id"]: {"content_sha256": d["content_sha256"], "canonical_key": d["canonical_key"]}}
    p2 = plan_for(recs, pub)
    assert p2["candidates"][0]["decision"] == "UNCHANGED" and p2["outcome"] == "NO_UPDATES"
    edited = versionless_records(body="synthetic body, corrected")
    assert edited[0].record_id == recs[0].record_id  # entry URL keeps identity across body edits
    p3 = plan_for(edited, pub)
    c = p3["candidates"][0]
    assert c["decision"] == "CONTENT_UPDATE" and c["previous_content_sha256"] == d["content_sha256"]


def test_versionless_slug_keyed_title_edit_creates_a_new_id_not_a_content_update():
    """Finding: without guid or entry URL the WP3 key includes the title slug, so a title edit is a new record."""
    def slug_entry(title):
        return Entry(source_id="syn-page", kind="html", title=title, url="https://docs.example/changelog", url_scope="page",
                     date="2026-12-03", text="synthetic body")
    a = KD.build_inventory("kiro", [slug_entry("Models added")])[1].records
    b = KD.build_inventory("kiro", [slug_entry("Models were added")])[1].records
    assert a[0].entry_key.startswith("slug:") and a[0].record_id != b[0].record_id
    d = plan_for(a)["candidates"][0]
    pub = {d["update_id"]: {"content_sha256": d["content_sha256"], "canonical_key": d["canonical_key"]}}
    p = plan_for(b, pub)
    assert p["candidates"][0]["decision"] in ("EXCLUDED", "NEW")  # never CONTENT_UPDATE; same page canonical key is a duplicate
    assert p["candidates"][0]["decision"] != "CONTENT_UPDATE"


def test_versionless_candidates_never_match_release_tags():
    recs = versionless_records()
    merged = [MergedCandidate(cand(recs[0]), ["syn-page"])]
    tag = Candidate("syn-tag-v1", "tag", "syn-page", "tagkey", "https://x.example/t", "v1", None, None, "a" * 64, None)
    merged.append(MergedCandidate(tag, ["syn-page"]))
    col = CollectionResult("kiro", "COMPLETE", [SourceOutcome("syn-page", "REQUIRED", "OK", 2, scope="COMPLETE_HISTORY")], merged, {})
    p = PLN.build_plan(col, "s", NOW, synthetic=True)
    assert PLN.verify_plan(p) == [] and {d["decision"] for d in p["candidates"]} == {"NEW"}
