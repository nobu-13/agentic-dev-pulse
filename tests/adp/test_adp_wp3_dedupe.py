"""WP3 dedupe: fixtures D1..D22, entry keys, decision table, review queue, classification, AI-DLC golden. No network."""
import glob
import hashlib
import json
import os
import socket

import pytest
from adp import kiro_dedupe as D
from adp.identity import identity_key
from adp.kiro_feed import Entry
from adp.util import REPO_ROOT, canonical_key, make_update_id

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "kiro_synthetic", "dedupe_cases.json")
with open(FIX, encoding="utf-8") as _f:
    CASES = json.load(_f)["cases"]
AIDLC_GOLDEN_SHA256 = "b39022ef7e1c35ea829f028ebb9b7e05b85c882090baaa4bd783d86db94857bb"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def build(case, label_map=None):
    out = []
    for raw in case["entries"]:
        raw = dict(raw)
        raw["labels"] = tuple(raw.get("labels", ()))
        out.append(D.prepare(Entry(**raw), label_map))
    return out


def run(case):
    return D.resolve(build(case, case["expect"].get("label_map")))


def test_fixture_file_has_exactly_d1_to_d22():
    assert [c["id"] for c in CASES] == ["D%d" % i for i in range(1, 23)]
    for c in CASES:
        for e in c["entries"]:
            assert "kiro.dev" not in json.dumps(e)  # invented text only


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_dedupe_case(case):
    ex, res = case["expect"], run(case)
    assert len(res.records) == ex["records"]
    if "links" in ex:
        assert sorted(l[2] for l in res.links) == sorted(ex["links"])
    if "queue" in ex:
        assert sorted(i["reason"] for i in res.queue.open_items()) == sorted(ex["queue"])
    if "flags" in ex:
        got = {f for r in res.records for f in r.flags}
        assert got == set() if not ex["flags"] else set(ex["flags"]) <= got
    if "source_refs" in ex:
        assert len(res.records[0].source_refs) == ex["source_refs"]
    if "aliases" in ex:
        assert list(res.records[0].aliases) == sorted(ex["aliases"])
    if "publishable" in ex:
        assert sum(res.publishable(r) for r in res.records) == ex["publishable"]
    elif not ex.get("queue"):
        assert all(res.publishable(r) for r in res.records)
    if "key_prefixes" in ex:
        assert sorted(r.entry_key.split(":")[0] + ":" for r in res.records) == sorted(ex["key_prefixes"])
    if "products" in ex:
        assert list(res.records[0].products) == ex["products"] and res.records[0].product == ex["primary"]
    if "metadata_only" in ex:
        assert res.records[0].metadata_only is ex["metadata_only"]
    if "aggregate" in ex:
        assert {i["aggregate_reason"] for i in res.queue.open_items()} == {ex["aggregate"]}
    if "proposed" in ex:
        assert {i["proposed"] for i in res.queue.open_items()} == {ex["proposed"]}
    if "collision_pages" in ex:
        assert len(res.collisions) == ex["collision_pages"]
    if ex.get("content_from") == "html":
        assert res.records[0].content_sha256 == build(case)[1].content_sha256
    if "id_stable_against" in ex:
        before = D.resolve(build(case)[:1]).records[0]
        assert res.records[0].record_id == before.record_id
    if ex.get("then_removed"):
        D.mark_source_removed(res.records, "syn-feed", [])
        assert len(res.records) == 1 and res.records[0].status == "SOURCE_REMOVED" and not res.publishable(res.records[0])


def test_no_case_ever_auto_merges_a_review_pair():
    for c in CASES:
        res = run(c)
        for item in res.queue.open_items():
            if item["proposed"] != "SAME":
                keys = [r for r in res.records if set(item["refs"]) <= r.refs]
                assert not keys, (c["id"], item)


# ------------------------------------------------------------------------------------------- entry key

def E(**kw):
    base = dict(source_id="s1", kind="rss", title="A Title", url="https://x.example/p/", date="2026-01-01", product="ide")
    base.update(kw)
    return D.prepare(Entry(**base))


def test_entry_key_ladder_and_tags():
    assert D.entry_key(E(guid="g1")) == "guid:s1:g1"
    assert D.entry_key(E()) == "url:https://x.example/p"
    assert D.entry_key(E(anchor="a1", url="https://x.example/p#a1")) == "url:https://x.example/p#a1"
    assert D.entry_key(E(url_scope="page", version="v2.0")) == "ver:ide:2.0"
    assert D.entry_key(E(url_scope="page")) == "slug:ide:2026-01-01:a-title"
    assert D.entry_key(E(url_scope="page", date=None)) == "slug:ide:undated:a-title"
    keys = {D.entry_key(E(guid="x")), D.entry_key(E(guid="x", source_id="s2")), D.entry_key(E())}
    assert len(keys) == 3


def test_canonical_key_utm_and_collision_report():
    a = E(url="https://X.example/p/?utm_source=a&k=1")
    assert canonical_key(a.url) == "https://x.example/p?k=1"
    es = [E(url="https://x.example/c", url_scope="page", anchor="a", title="One"),
          E(url="https://x.example/c", url_scope="page", anchor="b", title="Two"),
          E(url="https://x.example/other")]
    assert D.canonical_key_collisions(es) == {"https://x.example/c": ["url:https://x.example/c#a", "url:https://x.example/c#b"]}
    assert len(D.resolve(es).records) == 3  # a colliding canonical key never merges


def test_record_ids_use_kiro_namespace_and_are_stable():
    r1 = D.resolve([E(guid="g")]).records[0]
    r2 = D.resolve([E(guid="g", text="edited")]).records[0]
    assert r1.record_id == r2.record_id and r1.record_id.startswith("kiro-ide-")
    assert D.resolve([E(guid="g", product="unclassified", title="zzz")]).records[0].record_id.startswith("kiro-unclassified-")


# ----------------------------------------------------------------------------------- decision table rows

def v(a, b):
    return D.decide(a, b)


def test_table_rows():
    g = dict(guid="g1")
    assert v(E(**g), E(**g)).reason == "GUID_AND_URL"
    assert v(E(**g), E(url="https://x.example/q", **g)).reason == "GUID_URL_CHANGED"
    assert v(E(**g), E(url="https://x.example/q", date="2026-02-02", **g)).outcome == D.REVIEW
    assert v(E(guid="g1"), E(guid="g2")).reason == "URL_REUSE"
    assert v(E(guid="g1"), E(guid="g2", url="https://x.example/q")).outcome == D.DIFFERENT
    assert v(E(guid="g1", version="1.0", url="https://x.example/a"), E(guid="g2", version="1.0", url="https://x.example/b")).reason == "CONFLICT"
    # cross-source guid rows
    s2 = dict(source_id="s2")
    assert v(E(**g), E(url="https://x.example/q", **g, **s2)).reason == "GUID_CROSS_SOURCE_COLLISION"
    assert v(E(**g), E(**g, **s2)).reason == "GUID_CORROBORATED"
    assert v(E(version="1.0", **g), E(version="1.0", url="https://x.example/q", **g, **s2)).reason == "GUID_CORROBORATED"
    assert v(E(version="1.0", **g), E(version="2.0", **g, **s2)).outcome == D.REVIEW
    assert v(E(**g), E(**g, **dict(s2, product="cli"))).outcome == D.REVIEW
    # same url without guid
    assert v(E(), E(source_id="s2", url="https://x.example/p?utm_x=1")).outcome == D.SAME
    assert v(E(), E(source_id="s2", title="Other title entirely", text="same")).outcome == D.REVIEW
    assert v(E(text="t"), E(source_id="s2", title="Other title", text="t")).reason == "URL_REUSE"
    assert v(E(version="1.0"), E(source_id="s2", version="2.0")).reason == "URL_REUSE"
    assert v(E(), E(source_id="s2", product="cli")).reason == "CONFLICT"
    # versions
    a, b = E(url="https://x.example/a", version="1.2.0"), E(url="https://x.example/b", version="1.2.1")
    assert v(a, b).reason == "VERSION_DIFFERS"  # patch release: different, not related
    assert v(a, E(url="https://x.example/b", version="1.2.0", source_id="s2")).outcome == D.RELATED
    assert v(a, E(url="https://x.example/b", version="1.2.0")).reason == "CONFLICT"
    assert v(E(url="https://x.example/a", version="1.0", product="unclassified", title="x"),
             E(url="https://x.example/b", version="1.0", product="unclassified", title="y", source_id="s2")).reason == "CONFLICT"
    # versionless
    p = dict(url_scope="page")
    assert v(E(**p), E(**p)).flags == (D.FLAG_SLUG_REVIEW,)
    assert v(E(**p), E(source_id="s2", **p)).reason == "SLUG_COLLISION"
    assert v(E(**p), E(title="Quite different words", **p)).reason == "NO_SHARED_IDENTITY"
    assert v(E(**p), E(date="2026-05-05", **p)).reason == "RECURRING_TITLE"
    assert v(E(**p), E(date=None, **p)).reason == "SLUG_COLLISION"
    assert v(E(**p), E(date="2026-05-05", product="cli", **p)).reason == "PRODUCT_DIFFERS"
    assert v(E(**p), E(date="2026-05-05", product="unclassified", **p)).outcome == D.DIFFERENT


def test_unknown_product_never_auto_merges_on_product_rules():
    p = dict(url_scope="page", product="unclassified")
    x = D.prepare(Entry("s1", "rss", "Mystery thing", "https://x.example/1", url_scope="page", date="2026-01-01"))
    y = D.prepare(Entry("s1", "rss", "Mystery thing", "https://x.example/2", url_scope="page", date="2026-01-01"))
    assert x.product == "unclassified" and v(x, y).outcome == D.REVIEW
    assert len(D.resolve([x, y]).records) == 2


# ------------------------------------------------------------------------------------------ classification

def test_classification_rules():
    mk = lambda **k: Entry("s", "rss", k.pop("title", "t"), "https://x.example/a", **k)
    assert D.classify(mk(title="Kiro CLI gets faster"))[:2] == ("cli", ("cli",))
    assert D.classify(mk(title="Kiro IDE and Kiro CLI share settings"))[1] == ("ide", "cli")
    assert D.classify(mk(title="General news"))[::3] == ("unclassified", "NO_PRODUCT_EVIDENCE")
    assert D.classify(mk(labels=("Weird",)))[3] == "UNMAPPED_LABEL"
    assert D.classify(mk(labels=("Terminal",)), {"terminal": "cli"})[::3] == ("cli", "LABEL_MAP")
    assert D.classify(mk(title="New models and agents on mobile"))[2] == ("Mobile", "Models", "Agents")
    assert D.classify(mk(product="web"))[::3] == ("web", "DECLARED")
    assert D.classify(mk(product="bogus"))[0] == "unclassified"
    assert D.classify(mk(title="Powers and Crew news"))[1] == ("crew", "powers")
    # labels are kept verbatim, never renamed
    assert D.prepare(mk(labels=("Terminal",)), {"terminal": "cli"}).labels == ("Terminal",)


def test_version_normalization_and_title_extraction():
    assert D.norm_version("V1.2.0") == "1.2.0" and D.norm_version(None) is None and D.norm_version("vnext") == "vnext"
    assert D.base_version("1.2.0-rc1") == "1.2.0" and D.base_version(None) is None
    assert D.prepare(Entry("s", "rss", "Kiro CLI v1.9.2 released", "https://x.example/a")).version == "1.9.2"
    assert D.prepare(Entry("s", "rss", "No version here", "https://x.example/a")).version is None
    assert D.prepare(Entry("s", "rss", "Title 3.4", "https://x.example/a", version="v7.0")).version == "7.0"


# ---------------------------------------------------------------------------------------------- review queue

def forced_conflict():
    a = E(guid="g1", title="Alpha one")
    b = E(guid="g1", source_id="s2", title="Beta two", url="https://x.example/other")
    return a, b


def test_forced_conflict_leaves_both_unpublished_and_is_never_auto_resolved():
    a, b = forced_conflict()
    res = D.resolve([a, b])
    assert len(res.records) == 2 and not any(res.publishable(r) for r in res.records)
    (item,) = res.queue.open_items()
    assert item["reason"] == "GUID_CROSS_SOURCE_COLLISION" and item["signals"] == ["S1"] and len(item["entry_keys"]) == 2
    res2 = D.resolve([a, b], res.queue)  # running again never resolves it
    assert len(res2.records) == 2 and len(res2.queue.open_items()) == 1


def test_human_decision_is_required_stored_and_reused():
    a, b = forced_conflict()
    res = D.resolve([a, b])
    q, pid = res.queue, res.queue.open_items()[0]["pair_id"]
    for bad in (("", "r", "t"), ("me", "", "t"), ("me", "r", None)):
        with pytest.raises(D.ReviewError):
            q.decide(pid, D.DIFFERENT, *bad)
    with pytest.raises(D.ReviewError):
        q.decide(pid, "MAYBE", "me", "r", "2026-01-01")
    with pytest.raises(D.ReviewError):
        q.decide("nope", D.SAME, "me", "r", "2026-01-01")
    q.decide(pid, D.DIFFERENT, "reviewer-1", "different entries", "2026-01-02T00:00:00Z")
    assert q.decisions[pid]["reviewer"] == "reviewer-1" and q.open_items() == []
    again = D.resolve([a, b], q)
    assert len(again.records) == 2 and all(again.publishable(r) for r in again.records) and q.open_items() == []


def test_human_same_merges_and_keeps_aliases():
    a, b = forced_conflict()
    q = D.resolve([a, b]).queue
    q.decide(q.open_items()[0]["pair_id"], D.SAME, "reviewer-1", "same item", "2026-01-02")
    res = D.resolve([a, b], q)
    assert len(res.records) == 1 and len(res.records[0].keys) == 2 and res.publishable(res.records[0])
    assert len(res.records[0].aliases) == 2


def test_slug_collision_review_blocks_until_decided():
    p = dict(url_scope="page")
    a, b = E(text="one", **p), E(text="two", **p)
    res = D.resolve([a, b])
    assert len(res.records) == 1 and not res.publishable(res.records[0])
    q = res.queue
    q.decide(q.open_items()[0]["pair_id"], D.DIFFERENT, "rv", "two entries", "2026-01-03")
    res2 = D.resolve([a, b], q)
    assert len(res2.records) == 2 and all(res2.publishable(r) for r in res2.records)
    q2 = D.resolve([a, b]).queue
    q2.decide(q2.open_items()[0]["pair_id"], D.SAME, "rv", "one entry", "2026-01-03")
    res3 = D.resolve([a, b], q2)
    assert len(res3.records) == 1 and res3.publishable(res3.records[0])


def test_inconsistent_group_merges_nothing_and_queues_conflict():
    # a~b by URL, b~c by guid with a changed URL, but a vs c is only a slug collision across sources (review)
    a = E(url="https://x.example/u1", source_id="sa", title="Tri")
    b = E(url="https://x.example/u1", source_id="sb", title="Tri", guid="G")
    c = E(url="https://x.example/u2", source_id="sb", title="Tri", guid="G")
    assert (v(a, b).outcome, v(b, c).outcome, v(a, c).outcome) == (D.SAME, D.SAME, D.REVIEW)
    res = D.resolve([a, b, c])
    assert len(res.records) == 3 and not any(res.publishable(r) for r in res.records)
    assert {i["reason"] for i in res.queue.open_items()} == {"CONFLICT", "SLUG_COLLISION"}


def test_aggregate_reason_only_when_same_source_repeats():
    one = D.resolve([E(guid="a"), E(guid="b")])
    assert [i["aggregate_reason"] for i in one.queue.open_items()] == [None]


def test_source_removed_only_for_records_wholly_from_that_source():
    res = D.resolve([E(guid="a"), E(guid="a", source_id="s2")])
    D.mark_source_removed(res.records, "s1", [])
    assert res.records[0].status == "ACTIVE"
    res = D.resolve([E(guid="a"), E(guid="b", url="https://x.example/q")])
    D.mark_source_removed(res.records, "s1", ["guid:s1:a"])
    assert sorted(r.status for r in res.records) == ["ACTIVE", "SOURCE_REMOVED"]


def test_github_tag_only_vs_changelog_related_not_merged():
    tag = D.prepare(Entry("gh", "github", "Crew v1.0.0", "https://github.com/example-org/c/tag/v1.0.0", version="v1.0.0",
                          has_body=False, product="crew", date="2026-01-01"))
    log = D.prepare(Entry("s1", "rss", "Crew 1.0.0 notes", "https://x.example/c1", product="crew", guid="z", date="2026-01-01"))
    res = D.resolve([tag, log])
    assert len(res.records) == 2 and [l[2] for l in res.links] == ["SAME_PRODUCT_VERSION"]
    assert {r.metadata_only for r in res.records} == {True, False}


# ------------------------------------------------------------------------------------ AI-DLC 34 golden

def aidlc_rows():
    """The AI-DLC records only (record.package == 'aidlc'); records of other packages in data/ are validated generically elsewhere."""
    from adp_helpers import aidlc_details
    rows = []
    for d in aidlc_details():
        r = d["record"]
        rows.append([r["update_id"], r["source_url"], r.get("canonical_key"), r.get("content_sha256"),
                     d["human_review"].get("reviewed_content_sha256")])
    return rows


def test_aidlc_34_ids_urls_and_hashes_unchanged():
    # Since the final publication closure on main, 27 of the 34 items carry merge-gated content updates, so the content hashes of the current
    # data/site-data are no longer the golden's. The golden now pins the registered revisions (read from git, adp_helpers), and the current
    # data must keep the 34 ids, URLs and canonical keys and differ only by such updates (test-contract-mapping.md).
    rows = aidlc_rows()
    assert len(rows) == 34 and len({r[0] for r in rows}) == 34
    from adp_helpers import aidlc_34_contract_problems
    assert aidlc_34_contract_problems(AIDLC_GOLDEN_SHA256) == []


def test_existing_canonical_key_and_id_derivation_reproduce_aidlc_records():
    for uid, url, ck, _h, _r in aidlc_rows():
        if ck and uid.startswith("kiro-"):
            # Kiro keeps the stored key without ".md" and the source URL with it: they are the same article by the identity rule.
            assert identity_key(canonical_key(url)) == identity_key(ck)
        elif ck:
            assert canonical_key(url) == ck
        if uid.startswith("aidlc-release-") or uid.startswith("aidlc-tag-"):
            kind = uid.split("-")[1]
            assert make_update_id("aidlc", kind, uid.split("-", 2)[2]) == uid
    # new ids never collide with the AI-DLC namespace
    assert not any(r.record_id.startswith("aidlc-") for c in CASES for r in run(c).records)


def test_mutation_gaps_found_in_xr1():
    """Mutation testing (XR-1) found two surviving mutants: PRODUCT_DIFFERS returning SAME, and the cross-source GUID rule applying
    to different GUIDs. Both are now pinned by outcome and reason."""
    p = dict(url_scope="page")
    r = v(E(**p), E(date="2026-05-05", product="cli", **p))
    assert (r.outcome, r.reason) == (D.DIFFERENT, "PRODUCT_DIFFERS")
    r = v(E(guid="g1"), E(guid="g2", source_id="s2"))  # same entry-level url, different GUIDs, different sources
    assert r.reason != "GUID_CORROBORATED" and r.reason != "GUID_CROSS_SOURCE_COLLISION"
    assert r.outcome == D.SAME and r.reason == "URL_SAME_ENTRY"
