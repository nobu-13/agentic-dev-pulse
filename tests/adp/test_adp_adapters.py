import json

import pytest
from adp import adapters as A
from adp.registry import Registry
from adp_helpers import FakeClient, file_resp, jresp, make_source, releases_resp, tags_resp

TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"


def test_github_tags_adapter():
    s = make_source()
    c = FakeClient({TAGS: tags_resp("v1.0.0", "v1.1.0")})
    res = A.GitHubAdapter(c).fetch(s)
    assert [x.update_id for x in res.candidates] == ["syn-tag-v1.0.0", "syn-tag-v1.1.0"]
    assert all(x.origin == "AUTO" and len(x.content_sha256) == 64 for x in res.candidates)
    assert res.requests == [TAGS]


def test_release_metadata_only_never_body():
    s = make_source(endpoints=[REL])
    res = A.GitHubAdapter(FakeClient({REL: releases_resp(("v1.0.0", False, False), ("v1.1.0-rc1", True, False), ("v2", False, True))})).fetch(s)
    assert [x.release_status for x in res.candidates] == ["stable", "prerelease", "draft"]
    dumped = json.dumps([x.public() for x in res.candidates]) + "".join(x.text for x in res.candidates)
    assert "SECRET BODY TEXT" not in dumped


def test_file_adapter_keeps_text_private_in_memory_only():
    ep = "repos/example-org/example-repo/contents/CHANGELOG.md"
    s = make_source(endpoints=[ep])
    res = A.GitHubAdapter(FakeClient({ep: file_resp("CHANGELOG.md", "# Changes\r\n\r\n\r\n\r\nline  ")})).fetch(s)
    c = res.candidates[0]
    assert c.text == "# Changes\n\nline"
    assert "Changes" not in json.dumps(c.public())


def test_request_outside_registry_endpoints_rejected():
    s = make_source()
    g = A.EndpointGuard(FakeClient({"repos/other/repo/tags": tags_resp("x")}), s)
    with pytest.raises(A.AdapterError) as e:
        g.get("repos/other/repo/tags")
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED"
    assert g.client.calls == []


def test_query_string_does_not_widen_endpoint():
    s = make_source()
    c = FakeClient({TAGS: tags_resp("v1")})
    A.EndpointGuard(c, s).get(TAGS + "?per_page=10")
    with pytest.raises(A.AdapterError):
        A.EndpointGuard(c, s).get(TAGS + "/extra")


def test_request_budget_enforced():
    s = make_source()
    s["rate_limit"]["self_imposed"]["max_requests_per_run"] = 1
    g = A.EndpointGuard(FakeClient({TAGS: tags_resp("v1")}), s)
    g.get(TAGS)
    with pytest.raises(A.AdapterError) as e:
        g.get(TAGS)
    assert e.value.message_code == "REQUEST_BUDGET_EXCEEDED"


@pytest.mark.parametrize("status,kind", [(403, "ACCESS_RESTRICTED"), (429, "ACCESS_RESTRICTED"), (404, "HTTP_ERROR"), (500, "HTTP_ERROR")])
def test_http_failures_classified(status, kind):
    s = make_source()
    with pytest.raises(A.AdapterError) as e:
        A.GitHubAdapter(FakeClient({TAGS: A.Response(status)})).fetch(s)
    assert e.value.kind == kind and e.value.http_status == status


@pytest.mark.parametrize("body", [b"not json", b'{"a":1}', b'[{"name":"x"}]'])
def test_malformed_responses(body):
    with pytest.raises(A.AdapterError) as e:
        A.GitHubAdapter(FakeClient({TAGS: A.Response(200, body)})).fetch(make_source())
    assert e.value.kind == "PARSE_ERROR"


def test_unsupported_endpoint_shape():
    s = make_source(endpoints=["repos/example-org/example-repo/issues"])
    with pytest.raises(A.AdapterError):
        A.GitHubAdapter(FakeClient({"repos/example-org/example-repo/issues": jresp([])})).fetch(s)


# ---------------------------------------------------------------- gh api client
def test_gh_client_uses_rest_get_only():
    calls = []

    def runner(args):
        calls.append(args)
        return 0, b"[]", b""
    c = A.GhApiClient(runner)
    assert c.get("repos/o/r/tags").status == 200
    assert calls == [["gh", "api", "--method", "GET", "repos/o/r/tags"]]


@pytest.mark.parametrize("ep", ["graphql", "/graphql", "repos/o/r/../x", "https://api.github.com/x", "repos/o/r;rm -rf", "repos/o/r/tags\nx"])
def test_gh_client_refuses_graphql_and_odd_paths(ep):
    c = A.GhApiClient(lambda a: (0, b"[]", b""))
    with pytest.raises(A.AdapterError) as e:
        c.get(ep)
    assert e.value.kind == "CLIENT_REFUSED"


def test_gh_client_maps_failures():
    c = A.GhApiClient(lambda a: (1, b"", b"gh: Forbidden (HTTP 403)"))
    assert c.get("repos/o/r/tags").status == 403
    with pytest.raises(A.AdapterError) as e:
        A.GhApiClient(lambda a: (1, b"", b"dial tcp: timeout")).get("repos/o/r/tags")
    assert e.value.kind == "NETWORK"


# ---------------------------------------------------------------- manual
def test_manual_adapter_marks_origin_manual():
    s = make_source(method="MANUAL", endpoints=[])
    res = A.ManualAdapter([{"url": "https://example.invalid/post/a", "title": "T", "text": "body text", "key": "post-a"}]).fetch(s)
    c = res.candidates[0]
    assert c.origin == "MANUAL" and c.http_status is None and c.raw_sha256 is None
    assert c.update_id == "syn-manual-post-a" and res.requests == []


def test_manual_adapter_requires_registry_permission_and_valid_entry():
    s = make_source()
    s["manual_registration"]["allowed"] = False
    with pytest.raises(A.AdapterError):
        A.ManualAdapter([]).fetch(s)
    with pytest.raises(A.AdapterError):
        A.ManualAdapter([{"url": "javascript:x", "title": "t", "text": "x"}]).fetch(make_source())
    with pytest.raises(A.AdapterError):
        A.ManualAdapter([{"title": "t"}]).fetch(make_source())


# ---------------------------------------------------------------- feed (synthetic only)
FEED = "https://feed.example.invalid/changelog.xml"
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><item><title>First</title>
<link>https://feed.example.invalid/changelog/first/</link><pubDate>2026-12-01</pubDate>
<description>Synthetic description</description></item></channel></rss>"""
ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Second</title>
<link href="https://feed.example.invalid/changelog/second/"/><updated>2026-12-02T00:00:00Z</updated>
<summary>Synthetic summary</summary></entry></feed>"""


def feed_source(ep=FEED):
    return make_source(sid="syn-feed", method="OFFICIAL_FEED", endpoints=[ep])


def test_feed_adapter_rss_and_atom_synthetic():
    r = A.FeedAdapter(FakeClient({FEED: A.Response(200, RSS)})).fetch(feed_source())
    assert r.candidates[0].title == "First" and r.candidates[0].published == "2026-12-01"
    r = A.FeedAdapter(FakeClient({FEED: A.Response(200, ATOM)})).fetch(feed_source())
    assert r.candidates[0].canonical_key == "https://feed.example.invalid/changelog/second"


@pytest.mark.parametrize("ep", ["https://kiro.dev/changelog/feed.xml", "https://example.com/feed.xml"])
def test_feed_adapter_refuses_real_hosts(ep):
    c = FakeClient({ep: A.Response(200, RSS)})
    with pytest.raises(A.AdapterError) as e:
        A.FeedAdapter(c).fetch(feed_source(ep))
    assert e.value.message_code == "FEED_ADAPTER_SYNTHETIC_ONLY" and c.calls == []


def test_feed_adapter_refuses_the_real_kiro_feed_sources():
    reg = Registry.load()
    for sid in ("kiro-changelog-feed", "kiro-blog-feed"):
        with pytest.raises(A.AdapterError):
            A.FeedAdapter(FakeClient({})).fetch(reg.get(sid))


@pytest.mark.parametrize("body", [b"<rss", b"<html></html>", b"<!DOCTYPE x [<!ENTITY a 'b'>]><rss/>",
                                  b"<rss><channel><item><title>x</title></item></channel></rss>"])
def test_feed_adapter_malformed(body):
    with pytest.raises(A.AdapterError) as e:
        A.FeedAdapter(FakeClient({FEED: A.Response(200, body)})).fetch(feed_source())
    assert e.value.kind == "PARSE_ERROR"
