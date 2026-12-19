"""WP3 review round 1 regressions: gate bypass, fragment collisions, id stability, review precedence, decision keys,
cross-format content hash, UTF-8 BOM. Synthetic data, no network."""
import socket

import pytest
from adp import adapters as A
from adp import kiro_dedupe as D
from adp import kiro_feed as KF
from adp import kiro_html as KH
from adp import kiro_transport as KT
from adp.kiro_feed import Entry
from adp_helpers import NOW, tags_resp
from test_adp_permission_gate import reg_doc, synth


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def E(**kw):
    base = dict(source_id="s1", kind="rss", title="A Title", url="https://x.example/p/", date="2026-01-01", product="ide")
    base.update(kw)
    return D.prepare(Entry(**base))


def feed(*items, kind="rss"):
    body = "".join("<item><title>%s</title><link>%s</link><pubDate>Mon, 02 Mar 2026 00:00:00 GMT</pubDate></item>" % i for i in items)
    return ('<rss version="2.0"><channel>%s</channel></rss>' % body).encode()


# 1. gate bypass in github_entries
def test_github_entries_ignores_caller_endpoints_and_rejects_mismatch():
    ok = "repos/example-org/example-repo/tags"
    other = "repos/example-other-org/other-repo/tags"  # WP7.1: synthetic fixtures need a reserved owner
    s = synth("ACQUIRE", "GRANTED", "good", sid="syn-tags")
    reg = reg_doc(s)
    client = KT.synthetic_transport({ok: tags_resp("v1.0.0"), other: tags_resp("v9")}, label="gh")
    forged = dict(s, endpoints=[other])
    with pytest.raises(A.AdapterError) as e:
        KH.github_entries(forged, client, reg, NOW)
    assert e.value.kind == "SOURCE_NOT_ALLOWED" and e.value.message_code == "SOURCE_ENDPOINTS_MISMATCH"
    assert client.calls == []
    only_id = {"source_id": "syn-tags"}  # no endpoints in the dict: the registry's endpoints are used
    es = KH.github_entries(only_id, client, reg, NOW)
    assert client.calls == [ok] and [x.version for x in es] == ["v1.0.0"]
    for bad in ({}, {"source_id": 5}, None):
        with pytest.raises(A.AdapterError):
            KH.github_entries(bad, client, reg, NOW)
    assert client.calls == [ok]


# 2. fragment only differences
def test_feed_links_differing_by_fragment_keep_distinct_keys_and_ids():
    es = KF.parse_feed(feed(("One", "https://example.org/log#a"), ("Two", "https://example.org/log#b")), "s1")
    assert [e.anchor for e in es] == ["a", "b"]
    ps = [D.prepare(e.with_(product="ide")) for e in es]
    assert D.entry_key(ps[0]) != D.entry_key(ps[1])
    res = D.resolve(ps)
    assert len(res.records) == 2 and len({r.record_id for r in res.records}) == 2


def test_feed_fragment_matches_html_anchor():
    f = D.prepare(KF.parse_feed(feed(("One", "https://example.org/log#a")), "s1")[0].with_(product="ide"))
    h = E(source_id="s2", kind="html", url="https://example.org/log", anchor="a", title="One", date="2026-03-02")
    assert D.entry_key(f) == D.entry_key(h) and D.decide(f, h).outcome == "SAME"


def test_distinct_records_never_share_an_id():
    a = E(guid="g", title="One", url="https://x.example/1")
    b = E(guid="g", title="Two", url="https://x.example/2", date="2026-02-02")
    # same guid, URL and title differ: REVIEW, merge nothing, but the primary keys are identical
    res = D.resolve([a, b])
    assert len(res.records) == 2 and len({r.record_id for r in res.records}) == 2


# 3. id stability when a stronger key joins
def test_record_id_does_not_change_when_a_guid_entry_joins():
    h = E(source_id="s2", kind="html", url="https://x.example/p/", title="A Title")
    f = E(guid="g1")
    alone = D.resolve([h]).records[0]
    joined = D.resolve([h, f]).records[0]
    assert len(D.resolve([h, f]).records) == 1 and joined.entry_key.startswith("guid:")
    assert joined.record_id == alone.record_id


# 4. reviewed SAME inside a conflicted group
def _conflict_trio():
    # a-b SAME (url), b-c SAME (url), a-c REVIEW (versions differ on one URL): one group with an internal conflict
    a = E(guid="g1", url="https://x.example/a", title="Same Thing", version="1.0")
    b = E(source_id="s2", kind="html", url="https://x.example/a", title="Same Thing")
    c = E(source_id="s3", kind="html", url="https://x.example/a", title="Same Thing", version="9.9")
    return a, b, c


def test_reviewed_same_is_honored_when_conflict_is_outside_the_reviewed_pair():
    a, b, c = _conflict_trio()
    assert D.decide(a, b).outcome == D.decide(b, c).outcome == "SAME" and D.decide(a, c).outcome == "REVIEW"
    q = D.ReviewQueue()
    res = D.resolve([a, b, c], q)
    assert len(res.records) == 3  # unreviewed conflict: nothing merges
    q.decide(D.pair_id(a, b), "SAME", "rev", "same entry", "2026-01-01T00:00:00Z")
    res = D.resolve([a, b, c], q)
    assert sorted(len(r.members) for r in res.records) == [1, 2]
    assert not any(c in r.members and len(r.members) > 1 for r in res.records)


def test_reviewed_different_edge_is_honored_inside_a_conflicted_group():
    a, b, c = _conflict_trio()
    q = D.ReviewQueue()
    D.resolve([a, b, c], q)
    q.decide(D.pair_id(a, b), "DIFFERENT", "rev", "x", "t")
    res = D.resolve([a, b, c], q)
    assert sorted(len(r.members) for r in res.records) == [1, 2] and not any(a in r.members and len(r.members) > 1 for r in res.records)


# 5. review decisions survive an edit
def test_review_decision_survives_content_edit():
    a = E(guid="g", title="One", url="https://x.example/1")
    b = E(guid="g", title="One", url="https://x.example/2", date="2026-02-02")
    q = D.ReviewQueue()
    res = D.resolve([a, b], q)
    (item,) = q.open_items()
    q.decide(item["pair_id"], "DIFFERENT", "rev", "distinct", "t")
    edited = a.with_(text="edited body text")
    assert edited.content_sha256 != a.content_sha256 and edited.ref == a.ref
    D.resolve([edited, b], q)
    assert q.open_items() == [] and len(q.items) == 1


# 6. same entry in RSS and Atom does not look edited
def test_markup_only_difference_is_not_a_content_update():
    plain = E(source_id="s2", kind="atom", text="Added steering views")
    html = E(source_id="s3", kind="rss", text="<p>Added <b>steering</b> views</p>")
    assert html.content_sha256 == plain.content_sha256
    assert D.decide(html, plain).flags == ()
    assert KF.plain_text("a &amp; b <script>x()</script>c") == "a & b c"
    assert E(text="one").content_sha256 != E(text="two").content_sha256


# 7. UTF-8 BOM is accepted (documented)
def test_utf8_bom_is_accepted_and_utf16_rejected():
    es = KF.parse_feed(b"\xef\xbb\xbf" + feed(("One", "https://example.org/log")), "s1")
    assert [e.title for e in es] == ["One"]
    h = KH.parse_html(b"\xef\xbb\xbf<article id='a'><h2>Title</h2></article>", "s1", "https://example.org/log")
    assert h[0].title == "Title"
    with pytest.raises(A.AdapterError):
        KF.parse_feed(b"\xff\xfe<\x00r\x00", "s1")
