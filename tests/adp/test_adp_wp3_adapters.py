"""WP3 adapters: RSS, Atom, HTML, GitHub reuse, XML hardening and the permission gate. Synthetic fixtures, no network."""
import os
import socket

import pytest
from adp import adapters as A
from adp import kiro_feed as KF
from adp import kiro_html as KH
from adp import kiro_transport as KT
from adp import permission_gate as G
from adp.registry import Registry
from adp_helpers import NOW, make_source, tags_resp, KIRO_DEV_ENABLED
from test_adp_permission_gate import reg_doc, synth

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "kiro_synthetic")
EP = "https://feed.example/changelog.xml"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def fx(name):
    with open(os.path.join(FIX, name), "rb") as f:
        return f.read()


def granted_registry(endpoint=EP, source_id="syn-feed"):
    s = synth("ACQUIRE", "GRANTED", "good", sid=source_id, endpoints=[endpoint])
    return reg_doc(s), source_id


def Transport(routes):
    """WP7.1: the adapters accept only an issued synthetic transport (kiro_transport); same routes, same `calls` record."""
    return KT.synthetic_transport(routes, label="wp3-adapters")


def test_sockets_are_blocked_in_this_module():
    with pytest.raises(AssertionError):
        socket.socket()


def test_rss_parse_fields_and_url_handling():
    es = KF.parse_feed(fx("rss_sample.xml"), "syn-feed", base_url="https://docs.example/changelog.xml")
    assert [e.kind for e in es] == ["rss", "rss"]
    a, b = es
    assert (a.guid, a.date, a.labels, a.has_body) == ("g-100", "2026-03-01", ("IDE",), False)
    assert a.url.endswith("?utm_source=feed")
    assert b.guid is None and b.url == "https://docs.example/changelog/relative" and b.date == "2026-03-02"


def test_atom_parse_prefers_alternate_link_and_content():
    (e,) = KF.parse_feed(fx("atom_sample.xml"), "syn-blog")
    assert e.kind == "atom" and e.guid == "urn:example:blog:100" and e.url == "https://docs.example/changelog/steering-views"
    assert e.date == "2026-03-01" and e.labels == ("IDE",) and e.text == "Invented full content." and e.has_body


def test_rss_and_atom_of_same_entry_share_url_identity():
    from adp.kiro_dedupe import decide, prepare
    r = prepare(KF.parse_feed(fx("rss_sample.xml"), "syn-feed", "https://docs.example/changelog.xml")[0])
    a = prepare(KF.parse_feed(fx("atom_sample.xml"), "syn-blog")[0])
    assert decide(r, a).outcome == "SAME"


@pytest.mark.parametrize("data,code", [
    (b'<?xml version="1.0"?><!DOCTYPE rss [<!ENTITY x "y">]><rss version="2.0"><channel/></rss>', "DTD_NOT_ALLOWED"),
    (b'<!doctype rss><rss version="2.0"><channel/></rss>', "DTD_NOT_ALLOWED"),
    (b'<?xml version="1.0"?><!ENTITY a "b"><rss/>', "DTD_NOT_ALLOWED"),
    (b"<rss", "INVALID_XML"),
    (b"<html></html>", "NOT_A_FEED"),
    (b'<rss version="2.0"><channel><item><title>t</title><link>javascript:alert(1)</link></item></channel></rss>', "ENTRY_SHAPE"),
    (b'<rss version="2.0"><channel><item><title>t</title></item></channel></rss>', "ENTRY_SHAPE"),
    (b'<rss version="2.0"><channel><item><link>https://a.example/x</link></item></channel></rss>', "ENTRY_SHAPE"),
    ("<rss/>".encode("utf-16"), "ENCODING_NOT_ALLOWED"),
    (b"\xff\xfe\xfd", "ENCODING_NOT_ALLOWED"),
    (b"<rss>\x80</rss>", "ENCODING_NOT_ALLOWED"),
    (123, "INPUT_TYPE"),
])
def test_hardened_parser_rejects(data, code):
    with pytest.raises(A.AdapterError) as e:
        KF.parse_feed(data, "syn-feed")
    assert e.value.message_code == code and e.value.kind == "PARSE_ERROR"


def test_size_and_entry_caps():
    with pytest.raises(A.AdapterError) as e:
        KF.parse_feed(b"<rss>" + b"a" * 100 + b"</rss>", "s", max_bytes=50)
    assert e.value.message_code == "INPUT_TOO_LARGE"
    item = "<item><title>t</title><link>https://a.example/x</link></item>"
    big = "<rss version='2.0'><channel>%s</channel></rss>" % (item * (KF.MAX_ENTRIES + 1))
    with pytest.raises(A.AdapterError) as e:
        KF.parse_feed(big, "s")
    assert e.value.message_code == "TOO_MANY_ENTRIES"
    assert len(KF.parse_feed(big.replace(item * (KF.MAX_ENTRIES + 1), item * KF.MAX_ENTRIES), "s")) == KF.MAX_ENTRIES


def test_str_input_and_atom_xml_base_and_rss_date_forms():
    xml = ('<feed xmlns="http://www.w3.org/2005/Atom" xml:base="https://b.example/"><entry><title>T</title><id>i</id>'
           '<link href="rel"/><updated>2026-01-02T00:00:00Z</updated></entry></feed>')
    (e,) = KF.parse_feed(xml, "s")
    assert e.url == "https://b.example/rel" and e.date == "2026-01-02" and not e.has_body
    assert KF.day("not a date") is None and KF.day(None) is None and KF.day("2026-02-03T01:02:03+09:00") == "2026-02-03"
    assert KF.safe_url(None, "ftp://a.example/x") is None and KF.safe_url(None, "") is None


def test_html_parse_anchor_scope_and_ignored_content():
    es = KH.parse_html(fx("page_sample.html"), "syn-page", "https://docs.example/changelog")
    assert len(es) == 2
    a, b = es
    assert (a.anchor, a.url_scope, a.version, a.product, a.date, a.labels) == ("steering-views", "page", "v1.2.0", "ide", "2026-03-01", ("IDE",))
    assert a.text == "Invented body paragraph one.\n\nInvented body paragraph two." and a.has_body
    assert (b.anchor, b.url_scope, b.url) == (None, "entry", "https://docs.example/changelog/own-link")
    assert "Hidden" not in "".join(x.title for x in es)


def test_html_errors():
    with pytest.raises(A.AdapterError) as e:
        KH.parse_html("<article><p>x</p></article>", "s", "https://a.example/")
    assert e.value.message_code == "ENTRY_SHAPE"
    with pytest.raises(A.AdapterError) as e:
        KH.parse_html("<p/>", "s", "javascript:x")
    assert e.value.message_code == "PAGE_URL"
    with pytest.raises(A.AdapterError):
        KH.parse_html(b"\xff\xfe", "s", "https://a.example/")
    many = "<article><h2>t</h2></article>" * (KF.MAX_ENTRIES + 1)
    with pytest.raises(A.AdapterError) as e:
        KH.parse_html(many, "s", "https://a.example/")
    assert e.value.message_code == "TOO_MANY_ENTRIES"
    nested = KH.parse_html("<article id='o'><h2>T</h2><article><h3>Inner</h3></article><p>z</p></article><script><article></script>", "s", "https://a.example/")
    assert len(nested) == 1 and nested[0].title == "T"


# ------------------------------------------------------------------------------------------------ gate

def test_feed_adapter_fetches_only_after_permitted_gate():
    doc, sid = granted_registry()
    t = Transport({EP: fx("rss_sample.xml")})
    es = KF.FeedAdapter(t).fetch(sid, doc, NOW)
    assert len(es) == 2 and t.calls == [EP]


def test_html_adapter_fetches_only_after_permitted_gate():
    ep = "https://docs.example/changelog"
    doc, sid = granted_registry(ep, "syn-page")
    t = Transport({ep: fx("page_sample.html")})
    assert len(KH.HtmlAdapter(t).fetch(sid, doc, NOW)) == 2 and t.calls == [ep]


def denied_registry(stage_state="UNCONFIRMED"):
    s = synth("ACQUIRE", stage_state, "good", sid="syn-feed", endpoints=[EP])
    return reg_doc(s)


@pytest.mark.parametrize("state,code", [("UNCONFIRMED", "STATE_UNCONFIRMED"), ("NOT_GRANTED", "STATE_NOT_GRANTED"),
                                          ("NOT_APPLICABLE", "STATE_NOT_APPLICABLE")])
def test_acquisition_without_permitted_is_refused_and_transport_untouched(state, code):
    t = Transport({EP: fx("rss_sample.xml")})
    for adapter in (KF.FeedAdapter(t), KH.HtmlAdapter(t)):
        with pytest.raises(A.AdapterError) as e:
            adapter.fetch("syn-feed", denied_registry(state), NOW)
        assert e.value.kind == "SOURCE_NOT_ALLOWED" and e.value.message_code in ("GATE_" + code, "GATE_REGISTRY_INVALID")
        # the specific denial code is pinned by the WP2 gate tests; here only "refused, fail closed" matters
    assert t.calls == []


def test_unregistered_and_missing_evidence_refused():
    t = Transport({})
    doc, _ = granted_registry()
    with pytest.raises(A.AdapterError) as e:
        KF.FeedAdapter(t).fetch("nope", doc, NOW)
    assert e.value.message_code == "GATE_SOURCE_UNREGISTERED"
    s = synth("ACQUIRE", "GRANTED", None, sid="syn-feed", endpoints=[EP])
    # collection-first: a missing evidence record is no stop reason (old: GATE_EVIDENCE_MISSING). It is allowed and never counted as a grant.
    d = G.acquire_allowed("syn-feed", reg_doc(s), NOW)
    assert d.allowed and d.code == "COLLECTABLE_PERMISSION_UNCONFIRMED" and d.state == "UNCONFIRMED"
    KF.acquire("syn-feed", reg_doc(s), NOW)
    s["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic",
        "technical_method": "synthetic", "known_prohibitions": [{"stages": ["ACQUIRE"], "text": "synthetic known prohibition"}]}
    with pytest.raises(A.AdapterError) as e:
        KF.acquire("syn-feed", reg_doc(s), NOW)
    assert e.value.message_code == "GATE_KNOWN_PROHIBITION"


def test_every_real_kiro_source_is_refused_by_every_adapter():
    reg = Registry.load()
    kiro = reg.sources(package_id="kiro")
    assert kiro
    t = Transport({})
    for s in kiro:
        sid = s["source_id"]
        if s["enabled"] and sid in KIRO_DEV_ENABLED:  # WP9 kiro.dev collection targets: the Gate allows them, the synthetic-only transport refuses the real host
            for call in (lambda: KF.FeedAdapter(t).fetch(sid, reg), lambda: KH.HtmlAdapter(t).fetch(sid, reg)):
                with pytest.raises(KT.TransportError) as te:
                    call()
                assert "TRANSPORT_NOT_SYNTHETIC" in str(te.value)
            continue
        if s["enabled"]:  # the two Crew sources enabled by the owner (2026-12-19): the Gate no longer refuses them, the synthetic-only transport still refuses a real endpoint
            assert sid in ("kiro-crew-git-files", "kiro-crew-git-tags")
            with pytest.raises(KT.TransportError) as te:
                KH.github_entries(s, KT.synthetic_transport({}, label="gh"), reg)
            assert te.value.args and "TRANSPORT_NOT_SYNTHETIC" in str(te.value)
            continue
        for call in (lambda: KF.FeedAdapter(t).fetch(sid, reg), lambda: KH.HtmlAdapter(t).fetch(sid, reg),
                     lambda: KH.github_entries(s, KT.synthetic_transport({}, label="gh"), reg), lambda: KF.acquire(sid, reg)):
            with pytest.raises(A.AdapterError) as e:
                call()
            assert e.value.kind == "SOURCE_NOT_ALLOWED" and e.value.message_code.startswith("GATE_")
    assert t.calls == []


# ------------------------------------------------------------------------------------------- github reuse

def test_github_adapter_reused_behind_gate():
    ep = "repos/example-org/example-repo/tags"
    s = synth("ACQUIRE", "GRANTED", "good", sid="syn-tags")
    reg = reg_doc(s)
    client = KT.synthetic_transport({ep: tags_resp("v1.0.0", "v1.1.0")}, label="gh")
    es = KH.github_entries(s, client, reg, NOW)
    assert [e.version for e in es] == ["v1.0.0", "v1.1.0"] and all(e.kind == "github" and not e.has_body for e in es)
    assert client.calls == [ep]
    denied = synth("ACQUIRE", "UNCONFIRMED", "good", sid="syn-tags")
    c2 = KT.synthetic_transport({ep: tags_resp("v1")}, label="gh")
    with pytest.raises(A.AdapterError):
        KH.github_entries(denied, c2, reg_doc(denied), NOW)
    assert c2.calls == []
    assert KH._tag_version("main") is None
