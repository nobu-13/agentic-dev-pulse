"""WP9: the kiro.dev Markdown index and feed adapter (adp.kiro_web). Fake transports only, no network."""
import pytest

from adp import adapters as A
from adp import collection as C
from adp import kiro_cli as KC
from adp import kiro_web as KW
from adp import net_transport as NT
from adp import plan as P
from adp.package import load_package
from adp.registry import Registry
from adp_helpers import NOW, FakeClient
import kiro_web_fx as FX


def _fetch(sid, endpoints, rt=None):
    client = FakeClient(rt or FX.routes())
    return FX.adapter(client).fetch(FX.source(sid, endpoints)), client


def test_the_index_gives_one_candidate_per_entry_with_stable_ids_and_the_md_page_as_evidence():
    res, client = _fetch("kiro-changelog-md", [FX.INDEX_EP])
    by = {c.update_id: c for c in res.candidates}
    assert len(res.candidates) == len(FX.ENTRIES) == len(by)
    c = by["kiro-changelog-cli-3-13"]
    assert (c.kind, c.version, c.published, c.release_status, c.origin) == ("changelog", "3.13.0", "2026-12-18", "unknown", "AUTO")
    assert c.url == "https://kiro.dev/changelog/cli/3-13.md" and c.canonical_key == "https://kiro.dev/changelog/cli/3-13"
    assert len(c.content_sha256) == 64 and c.text == ""  # metadata only: no body is read or kept
    assert by["kiro-changelog-models-fable-5-2-active"].version is None  # a non-version update is a candidate as well
    assert by["kiro-changelog-crew-0-16"].version == "0.16.0"
    assert res.scope == "COMPLETE_HISTORY" and client.calls == [FX.INDEX_EP]


def test_ids_and_hashes_are_deterministic_and_the_hash_follows_the_entry_fields():
    a, _ = _fetch("kiro-changelog-md", [FX.INDEX_EP])
    b, _ = _fetch("kiro-changelog-md", [FX.INDEX_EP])
    assert [(c.update_id, c.content_sha256) for c in a.candidates] == [(c.update_id, c.content_sha256) for c in b.candidates]
    changed = [("Renamed title",) + e[1:] if e[1] == "cli/3-13" else e for e in FX.ENTRIES]
    c, _ = _fetch("kiro-changelog-md", [FX.INDEX_EP], FX.routes(changed))
    old = {x.update_id: x.content_sha256 for x in a.candidates}
    new = {x.update_id: x.content_sha256 for x in c.candidates}
    assert [u for u in old if old[u] != new[u]] == ["kiro-changelog-cli-3-13"]


def test_the_feed_gives_the_same_candidates_and_is_limited():
    idx, _ = _fetch("kiro-changelog-md", [FX.INDEX_EP])
    feed, _ = _fetch("kiro-changelog-feed", [FX.CL_RSS, FX.CL_ATOM])
    assert feed.scope == "LIMITED"
    assert {(c.update_id, c.content_sha256) for c in feed.candidates} == {(c.update_id, c.content_sha256) for c in idx.candidates}


def test_the_blog_feed_gives_blog_candidates():
    res, _ = _fetch("kiro-blog-feed", [FX.BLOG_RSS, FX.BLOG_ATOM])
    assert [(c.update_id, c.kind, c.published) for c in res.candidates] == [("kiro-blog-hidden-defect-benchmarks", "blog", "2026-12-18")]
    assert res.candidates[0].url == "https://kiro.dev/blog/hidden-defect-benchmarks.md"


def test_a_patch_note_anchored_in_another_entry_page_is_not_a_second_candidate():
    xml = (b'<rss version="2.0"><channel><item><title>CLI 3.11.1: Patch</title><link>https://kiro.dev/changelog/cli/3-11#patch-3-11-1</link>'
           b'<pubDate>Wed, 16 Dec 2026 00:00:00 GMT</pubDate><category>CLI</category></item>'
           b'<item><title>CLI: Main</title><link>https://kiro.dev/changelog/cli/3-11</link><pubDate>Tue, 15 Dec 2026 00:00:00 GMT</pubDate><category>CLI</category></item></channel></rss>')
    res, _ = _fetch("kiro-changelog-feed", [FX.CL_RSS], {FX.CL_RSS: A.Response(200, xml)})
    assert [c.update_id for c in res.candidates] == ["kiro-changelog-cli-3-11"]


def test_all_sources_of_the_collector_merge_without_an_unstable_hash():
    reg = Registry.load()
    client = FakeClient(FX.routes())
    ads = {s["source_id"]: KW.KiroWebAdapter(client) for s in reg.sources("kiro") if s["method"] in KC.WEB_METHODS and s["enabled"]}
    assert sorted(ads) == ["kiro-blog-feed", "kiro-changelog-cli-md", "kiro-changelog-feed", "kiro-changelog-ide-md", "kiro-changelog-md", "kiro-changelog-web-md"]
    cfg, _ = load_package("kiro", reg)
    col = C.collect_package(reg, "kiro", ads, NOW, role_overrides=cfg["source_role_overrides"], source_order=cfg["source_order"])
    assert not [m.update_id for m in col.candidates if m.unstable]
    assert len(col.candidates) == len(FX.ENTRIES) + len(FX.BLOG)
    ok = {o.source_id: o for o in col.outcomes if o.status == "OK"}
    assert ok["kiro-changelog-md"].inventory_count == len(FX.ENTRIES) and ok["kiro-changelog-ide-md"].inventory_count == 2
    assert ok["kiro-changelog-feed"].scope == "LIMITED" and ok["kiro-changelog-md"].scope == "COMPLETE_HISTORY"


def test_every_entry_becomes_a_new_candidate_for_each_category_under_the_shipped_rules():
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    client = FakeClient(FX.routes())
    ads = {s["source_id"]: KW.KiroWebAdapter(client) for s in reg.sources("kiro") if s["method"] in KC.WEB_METHODS and s["enabled"]}
    col = C.collect_package(reg, "kiro", ads, NOW, role_overrides=cfg["source_role_overrides"], source_order=cfg["source_order"])
    plan = P.build_plan(col, "s", NOW, max_updates=300, prerelease_policy=cfg["prerelease_policy"], rules=cfg["candidate_rules"])
    new = {d["update_id"] for d in plan["candidates"] if d["decision"] == "NEW"}
    assert {"kiro-changelog-cli-3-13", "kiro-changelog-ide-1-7-54", "kiro-changelog-web-memories-in-kiro-web", "kiro-changelog-models-fable-5-2-active",
            "kiro-changelog-crew-0-16", "kiro-changelog-ide-power-search", "kiro-blog-hidden-defect-benchmarks"} <= new
    cats = {c.update_id: KW.category_of(c) for m in col.candidates for c in [m.candidate]}
    assert {cats[u] for u in new} == {"cli", "ide", "web", "models", "crew", "general", "blog"}
    assert KW.mentions_powers("Power Search in the IDE") and not KW.mentions_powers("Approve for Me")
    # newest first among the web entries (the order of the session cap), never by version across products
    by = {m.update_id: m.candidate for m in col.candidates}
    order = P.order_ids(sorted(new), by)
    assert set(order[:2]) == {"kiro-changelog-cli-3-13", "kiro-blog-hidden-defect-benchmarks"} and order.index("kiro-changelog-ide-power-search") > order.index("kiro-changelog-models-fable-5-2-active")


def test_a_published_entry_with_the_same_hash_is_unchanged_and_a_changed_hash_is_a_content_update():
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    res, _ = _fetch("kiro-changelog-md", [FX.INDEX_EP])
    col = C.CollectionResult("kiro", "COLLECTION_PARTIAL", [], [C.MergedCandidate(c, ["kiro-changelog-md"]) for c in res.candidates], {})
    pub = {"kiro-changelog-cli-3-13": {"content_sha256": res.candidates[0].content_sha256, "canonical_key": res.candidates[0].canonical_key},
           "kiro-changelog-crew-0-16": {"content_sha256": "0" * 64, "canonical_key": "https://example.invalid/x"}}
    plan = P.build_plan(col, "s", NOW, published=pub, max_updates=300, prerelease_policy=cfg["prerelease_policy"], rules=cfg["candidate_rules"])
    dec = {d["update_id"]: d["decision"] for d in plan["candidates"]}
    assert dec["kiro-changelog-cli-3-13"] == "UNCHANGED" and dec["kiro-changelog-crew-0-16"] == "CONTENT_UPDATE"


@pytest.mark.parametrize("ep", ["https://example.test/changelog.md", "http://kiro.dev/changelog.md", "https://kiro.dev/changelog/"])
def test_an_endpoint_that_is_not_a_kiro_dev_md_or_feed_is_refused_before_any_request(ep):
    client = FakeClient({})
    with pytest.raises(A.AdapterError) as e:
        FX.adapter(client).fetch(FX.source("x", [ep]))
    assert e.value.kind == "SOURCE_NOT_ALLOWED" and client.calls == []


def test_a_request_outside_the_registry_endpoints_is_refused_by_the_guard():
    g = A.EndpointGuard(FakeClient(FX.routes()), FX.source("kiro-changelog-md", [FX.INDEX_EP]))
    with pytest.raises(A.AdapterError) as e:
        g.get("https://kiro.dev/changelog/ide.md")
    assert e.value.message_code == "ENDPOINT_NOT_IN_REGISTRY"


def test_an_index_that_declares_no_entries_is_a_valid_empty_index():
    res, _ = _fetch("kiro-changelog-md", [FX.PRODUCT_EPS["govcloud"]])
    assert res.candidates == [] and res.scope == "COMPLETE_HISTORY"


@pytest.mark.parametrize("body,code", [("# Changelog\n\nEntries: 3, newest first.\n\n- [T](https://kiro.dev/changelog/cli/3-1.md): CLI 3.1.0, released 2026-01-01 (UTC).\n", "INDEX_COUNT_MISMATCH"),
                                       ("# Changelog\n\n- not an entry line shape\n", None),
                                       ("# Changelog\n\n- [T](https://kiro.dev/changelog/cli/3-1.md): CLI 3.1.0, no date here\n", "INDEX_ENTRY_SHAPE"),
                                       ("# Changelog\n\nno entries\n", "INDEX_COUNT_MISMATCH")])
def test_a_malformed_or_incomplete_index_is_a_parse_error(body, code):
    with pytest.raises(A.AdapterError) as e:
        _fetch("kiro-changelog-md", [FX.INDEX_EP], {FX.INDEX_EP: FX.md_resp(body)})
    assert e.value.kind == "PARSE_ERROR" and (code is None or e.value.message_code == code)


@pytest.mark.parametrize("xml,code", [(b"<!DOCTYPE x><rss/>", "DTD_NOT_ALLOWED"), (b"<rss", "INVALID_XML"), (b"<html/>", "NOT_A_FEED"),
                                      (b'<rss><channel><item><title>x</title><link>https://example.test/changelog/a</link><pubDate>Thu, 18 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>', "ENTRY_SHAPE")])
def test_a_bad_feed_is_a_parse_error(xml, code):
    with pytest.raises(A.AdapterError) as e:
        _fetch("kiro-changelog-feed", [FX.CL_RSS], {FX.CL_RSS: A.Response(200, xml)})
    assert e.value.kind == "PARSE_ERROR" and e.value.message_code == code


def test_a_failure_after_the_first_endpoint_keeps_what_was_read_as_a_partial_result():
    rt = FX.routes()
    rt[FX.PRODUCT_EPS["models"]] = A.AdapterError("NETWORK", "TIMEOUT")
    with pytest.raises(A.AdapterPartial) as e:
        _fetch("kiro-changelog-md", [FX.INDEX_EP, FX.PRODUCT_EPS["models"]], rt)
    assert e.value.partial.scope == "INCOMPLETE" and len(e.value.partial.candidates) == len(FX.ENTRIES)


def test_a_403_is_a_safe_stop_and_no_further_request_is_made():
    rt = FX.routes()
    rt[FX.INDEX_EP] = A.Response(429, b"", {"retry-after": "60"})
    client = FakeClient(rt)
    with pytest.raises(A.AdapterError) as e:
        FX.adapter(client).fetch(FX.source("kiro-changelog-md", [FX.INDEX_EP, FX.PRODUCT_EPS["ide"]]))
    assert e.value.kind == "ACCESS_RESTRICTED" and client.calls == [FX.INDEX_EP]


# ------------------------------------------------------------------ transport and Permission Gate

def _opener(table, seen):
    def opener(method, url, headers, timeout, max_bytes):
        seen.append(url)
        r = table[url]
        return r.status, {"content-type": "text/markdown" if url.endswith(".md") else "application/rss+xml"}, r.body
    return opener


def test_the_transport_client_serves_the_kiro_dev_endpoints_through_the_net_transport_and_the_gate():
    reg = Registry.load()
    seen = []
    budget = NT.Budget(5)
    tc = KC.TransportClient(reg, ["kiro-changelog-md", "kiro-changelog-feed"], budget, NOW, opener=_opener(FX.routes(), seen))
    ads = KC._adapters(reg, tc, 1)
    assert isinstance(ads["kiro-changelog-md"], KW.KiroWebAdapter) and "kiro-changelog-page" not in ads and "kiro-crew-git-tags" in ads
    src = dict(reg.get("kiro-changelog-md"), endpoints=[FX.INDEX_EP])
    res = ads["kiro-changelog-md"].fetch(src)
    assert len(res.candidates) == len(FX.ENTRIES) and seen == [FX.INDEX_EP] and budget.used == 1 and tc.requests == 1
    with pytest.raises(A.AdapterError):  # an endpoint that no source lists has no transport
        tc.get("https://kiro.dev/llms.txt")


def test_the_budget_stops_the_kiro_dev_requests_before_the_request():
    reg = Registry.load()
    seen = []
    tc = KC.TransportClient(reg, ["kiro-changelog-md"], NT.Budget(0), NOW, opener=_opener(FX.routes(), seen))
    with pytest.raises(A.AdapterError) as e:
        KC._adapters(reg, tc, 1)["kiro-changelog-md"].fetch(dict(reg.get("kiro-changelog-md"), endpoints=[FX.INDEX_EP]))
    assert e.value.message_code == "REQUEST_BUDGET_EXHAUSTED" and seen == [] and tc.budget_exhausted


def test_a_403_from_kiro_dev_is_persisted_as_the_access_stop_and_nothing_more_is_requested():
    reg = Registry.load()
    seen = []
    table = FX.routes()
    table[FX.INDEX_EP] = A.Response(403, b"{}")
    tc = KC.TransportClient(reg, ["kiro-changelog-md"], NT.Budget(5), NOW, opener=_opener(table, seen))
    src = dict(reg.get("kiro-changelog-md"), endpoints=[FX.INDEX_EP, FX.PRODUCT_EPS["ide"]])
    with pytest.raises(A.AdapterError) as e:
        KC._adapters(reg, tc, 1)["kiro-changelog-md"].fetch(src)
    assert e.value.kind == "ACCESS_RESTRICTED" and tc.stopped["status"] == 403 and seen == [FX.INDEX_EP]
