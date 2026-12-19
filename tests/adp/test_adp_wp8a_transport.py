"""WP8-A1: the guarded HTTPS transport. Injected fake openers only; any real socket fails the test."""
import socket

import pytest
from adp import net_transport as NT
from adp.adapters import AdapterError
from adp_helpers import NOW
from kiro_synth_registry import synthetic_registry
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

SID = "wp8a-src"
EP = "https://feed.example.org/releases.json"
OLD = "https://feed.example.org/old.json"
JSON = {"content-type": "application/json; charset=utf-8"}


class Fake:
    """Scripted opener: a list of (status, headers, body) or exceptions, consumed in order. Records every call."""

    def __init__(self, *script):
        self.script, self.calls = list(script), []

    def __call__(self, method, url, headers, timeout, max_bytes):
        self.calls.append((method, url, dict(headers), timeout, max_bytes))
        o = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(o, BaseException):
            raise o
        return o


def make(opener, n=10, endpoints=(EP,), stages=("PROCESS", "PUBLISH", "REDISTRIBUTE"), registry_endpoints=(EP, OLD), **kw):
    reg = synthetic_registry([SID], stages=stages + ("ACQUIRE",), endpoints=list(registry_endpoints))
    return NT.NetTransport(SID, reg, list(endpoints), opener, NT.Budget(n), now=NOW, **kw)


def ok(body=b"{}", **h):
    return 200, {**JSON, **h}, body


def test_guard_fails_on_a_real_socket():
    with pytest.raises(AssertionError):
        socket.socket()
    with pytest.raises(AssertionError):
        socket.getaddrinfo("feed.example.org", 443)


def test_default_opener_cannot_reach_the_network_under_the_guard():
    with pytest.raises(AssertionError):
        NT.https_opener("GET", EP, {}, 1, 10)


def test_get_returns_response_and_passes_timeout_limit_headers():
    f = Fake(ok(b'{"a":1}'))
    t = make(f, timeout=7, max_bytes=100)
    r = t(EP + "?page=1", {"If-None-Match": '"x"'})
    assert r.status == 200 and r.json() == {"a": 1} and t.get(EP).status == 200
    assert f.calls[0] == ("GET", EP + "?page=1", {"If-None-Match": '"x"', "User-Agent": NT.USER_AGENT}, 7, 100)


@pytest.mark.parametrize("url,code", [
    ("http://feed.example.org/releases.json", "URL_NOT_HTTPS"), ("ftp://feed.example.org/x", "URL_NOT_HTTPS"),
    ("https://user:pw@feed.example.org/releases.json", "URL_INVALID"), ("https://feed.example.org:8443/releases.json", "URL_INVALID"),
    ("https://localhost/releases.json", "URL_INTERNAL"), ("https://127.0.0.1/releases.json", "URL_INTERNAL"),
    ("https://10.0.0.5/releases.json", "URL_INTERNAL"), ("https://169.254.169.254/latest", "URL_INTERNAL"),
    ("https://[::1]/releases.json", "URL_INTERNAL"), ("https://2130706433/x", "URL_INTERNAL"),
    ("https://intranet/x", "URL_INTERNAL"), ("https://db.internal/x", "URL_INTERNAL"),
    ("https://feed.example.org/a b", "URL_INVALID"), ("", "URL_INVALID"), (None, "URL_INVALID"),
    ("https://feed.example.org/releases.json#f", "URL_INVALID"), ("https://feed.example.org\\@evil/x", "URL_INVALID"),
    ("https://other.example.org/releases.json", "URL_NOT_ALLOWED"), ("https://feed.example.org/other.json", "URL_NOT_ALLOWED"),
])
def test_invalid_or_internal_urls_never_reach_the_opener(url, code):
    f = Fake(ok())
    t = make(f)
    with pytest.raises(NT.NetError) as e:
        t(url)
    assert e.value.code == code and f.calls == [] and t.budget.used == 0


def test_endpoints_config_is_validated():
    for bad in (["http://feed.example.org/x"], ["https://127.0.0.1/x"], []):
        with pytest.raises(NT.NetError):
            make(Fake(ok()), endpoints=bad)


def test_redirect_to_an_allowlisted_url_is_followed_and_counted():
    f = Fake((301, {"Location": "/releases.json"}, b""), ok())
    t = make(f, endpoints=(EP, OLD))
    assert t(OLD).status == 200
    assert len(f.calls) == 2 and t.budget.used == 2


@pytest.mark.parametrize("loc", ["http://feed.example.org/releases.json", "https://evil.example.net/x", "https://127.0.0.1/x",
                                 "https://feed.example.org/elsewhere.json"])
def test_redirect_target_is_revalidated(loc):
    f = Fake((302, {"Location": loc}, b""), ok())
    t = make(f)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "REDIRECT_REJECTED" and len(f.calls) == 1


def test_redirect_loop_is_limited_and_credentials_headers_are_dropped():
    f = Fake((302, {"Location": EP}, b""))
    t = make(f, max_redirects=2)
    with pytest.raises(NT.NetError) as e:
        t(EP, {"Authorization": "x", "Accept": "a"})
    assert e.value.code == "REDIRECT_LIMIT" and len(f.calls) == 3
    assert f.calls[1][2] == {"Accept": "a", "User-Agent": NT.USER_AGENT}


def test_redirect_without_location_is_rejected():
    with pytest.raises(NT.NetError) as e:
        make(Fake((302, {}, b"")))(EP)
    assert e.value.code == "REDIRECT_REJECTED"


def test_timeout_and_network_errors():
    with pytest.raises(NT.NetError) as e:
        make(Fake(TimeoutError()))(EP)
    assert e.value.code == "TIMEOUT"
    with pytest.raises(NT.NetError) as e:
        make(Fake(ConnectionResetError()))(EP)
    assert e.value.code == "NETWORK"


def test_size_limit_and_content_type():
    with pytest.raises(NT.NetError) as e:
        make(Fake(ok(b"x" * 11)), max_bytes=10)(EP)
    assert e.value.code == "RESPONSE_TOO_LARGE"
    with pytest.raises(NT.NetError) as e:
        make(Fake((200, {"content-type": "application/octet-stream"}, b"x")))(EP)
    assert e.value.code == "CONTENT_TYPE_REJECTED"
    with pytest.raises(NT.NetError) as e:
        make(Fake((200, {}, b"x")))(EP)
    assert e.value.code == "CONTENT_TYPE_REJECTED"
    assert make(Fake((200, {"Content-Type": "text/html"}, b"<p>")), content_types=("text/html",))(EP).status == 200


def test_malformed_opener_result_is_refused():
    with pytest.raises(NT.NetError) as e:
        make(Fake(("200", {}, b"")))(EP)
    assert e.value.code == "OPENER_INVALID"
    with pytest.raises(NT.NetError):
        NT.NetTransport(SID, {}, [EP], "not callable", NT.Budget(1))


def test_conditional_get_304_is_returned_without_body_or_content_type_check():
    f = Fake((304, {"ETag": '"v1"'}, b""))
    t = make(f)
    r = t(EP, NT.conditional_headers(etag='"v1"', last_modified="Wed, 01 Jan 2026 00:00:00 GMT"))
    assert r.status == 304 and r.body == b"" and r.headers["etag"] == '"v1"'
    assert f.calls[0][2] == {"If-None-Match": '"v1"', "If-Modified-Since": "Wed, 01 Jan 2026 00:00:00 GMT", "User-Agent": NT.USER_AGENT}
    assert NT.conditional_headers() == {}


@pytest.mark.parametrize("status", [403, 429])
def test_403_429_is_a_safe_stop_with_retry_after(status):
    f = Fake((status, {"Retry-After": "120"}, b""), ok())
    t = make(f, clock=lambda: 1000)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "ACCESS_RESTRICTED" and e.value.resume == {"status": status, "resume_at_epoch": 1120, "source": "retry-after"}
    for _ in range(3):
        with pytest.raises(NT.NetError) as e2:
            t(EP)
        assert e2.value.code == "ACCESS_RESTRICTED"
    assert len(f.calls) == 1 and t.budget.used == 1
    ae = NT.to_adapter_error(e.value)
    assert isinstance(ae, AdapterError) and ae.kind == "ACCESS_RESTRICTED" and ae.http_status == status and ae.resume["resume_at_epoch"] == 1120


def test_403_without_resume_info_is_unknown_not_guessed():
    t = make(Fake((403, {}, b"")))
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.resume["resume_at_epoch"] is None and e.value.resume["source"] == "UNKNOWN"


def test_pagination_follows_next_links_and_revalidates_them():
    p2 = EP + "?page=2"
    f = Fake(ok(b"[1]", link='<%s>; rel="next"' % p2), ok(b"[2]"))
    t = make(f)
    rs = t.pages(EP)
    assert [r.json() for r in rs] == [[1], [2]] and f.calls[1][1] == p2
    f = Fake(ok(b"[1]", link='<https://evil.example.net/x>; rel="next"'), ok())
    with pytest.raises(NT.NetError) as e:
        make(f).pages(EP)
    assert e.value.code == "URL_NOT_ALLOWED" and len(f.calls) == 1
    f = Fake(ok(b"[1]", link='<%s>; rel="next"' % p2))
    with pytest.raises(NT.NetError) as e:
        make(f).pages(EP, max_pages=3)
    assert e.value.code == "PAGE_LIMIT" and len(f.calls) == 3


def test_budget_is_checked_before_the_request_and_exceeding_requests_are_zero():
    f = Fake(ok())
    t = make(f, n=2)
    t(EP)
    t(EP)
    for _ in range(3):
        with pytest.raises(NT.NetError) as e:
            t(EP)
        assert e.value.code == "BUDGET_EXHAUSTED"
    assert len(f.calls) == 2 and t.budget.used == 2 and t.requests_left() == 0
    z = Fake(ok())
    with pytest.raises(NT.NetError):
        make(z, n=0)(EP)
    assert z.calls == []


def test_cumulative_budget_resumes_from_saved_state():
    f = Fake(ok())
    t = make(f, n=3)
    t(EP)
    saved = t.budget.state()
    f2 = Fake(ok())
    reg = synthetic_registry([SID], stages=("ACQUIRE", "PROCESS"), endpoints=[EP])
    t2 = NT.NetTransport(SID, reg, [EP], f2, NT.Budget.from_state(saved), now=NOW)
    t2(EP)
    t2(EP)
    with pytest.raises(NT.NetError) as e:
        t2(EP)
    assert e.value.code == "BUDGET_EXHAUSTED" and len(f.calls) + len(f2.calls) == 3
    with pytest.raises(NT.NetError):
        NT.Budget(-1)
    with pytest.raises(NT.NetError):
        NT.Budget(True)


def test_redirect_hops_count_against_the_budget_before_they_are_made():
    f = Fake((302, {"Location": EP}, b""))
    t = make(f, n=2, max_redirects=5)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "BUDGET_EXHAUSTED" and len(f.calls) == 2


def test_endpoint_outside_the_registry_source_endpoints_is_rejected_even_when_the_gate_permits():
    f = Fake(ok())
    with pytest.raises(NT.NetError) as e:
        make(f, endpoints=(EP, "https://other.example.net/x.json"))
    assert e.value.code == "CONFIG_INVALID"
    with pytest.raises(NT.NetError):
        make(f, endpoints=(EP,), registry_endpoints=(OLD,))
    t = make(f, endpoints=(EP,))  # a caller may narrow the registry set: OLD is registered but not allowlisted
    with pytest.raises(NT.NetError) as e:
        t(OLD)
    assert e.value.code == "URL_NOT_ALLOWED" and f.calls == [] and t.budget.used == 0


def test_http_client_exceptions_become_network_errors():
    import http.client
    t = make(Fake(http.client.RemoteDisconnected("x")))
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "NETWORK"
    t = make(Fake(http.client.IncompleteRead(b"")))
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "NETWORK"


# ---------------------------------------------------------------- Track B1: default identification and the 403/429 diagnostic
API_SID = "wp8b-api"
API_EP = "repos/o/r/tags"
API_URL = "https://api.github.com/repos/o/r/tags"


def make_api(opener, n=10, **kw):
    reg = synthetic_registry([API_SID], stages=("PROCESS", "PUBLISH", "REDISTRIBUTE", "ACQUIRE"), endpoints=[API_EP])
    return NT.NetTransport(API_SID, reg, [API_EP], opener, NT.Budget(n), now=NOW, **kw)


def test_every_request_page_and_redirect_hop_carries_user_agent_accept_and_api_version():
    link = {**JSON, "link": '<%s?page=2>; rel="next"' % API_URL}
    f = Fake((200, link, b"[]"), (302, {"location": API_URL + "?page=3"}, b""), (200, JSON, b"[]"))
    t = make_api(f)
    t.pages(API_URL + "?per_page=100", {"If-None-Match": '"x"', "User-Agent": "", "Authorization": "Bearer t"})
    assert len(f.calls) == 3
    for _, _, h, _, _ in f.calls:
        assert h["User-Agent"] == NT.USER_AGENT and "agentic-dev-pulse/" in h["User-Agent"] and h["Accept"] == "application/vnd.github+json"
        assert h["X-GitHub-Api-Version"] == "2022-11-28"
    assert "Authorization" not in f.calls[2][2]  # stripped on the redirect hop; the transport never adds one


def test_the_transport_adds_no_credential_header_of_its_own():
    f = Fake((200, JSON, b"[]"))
    make_api(f)(API_URL)
    assert not {k.lower() for k in f.calls[0][2]} & {"authorization", "cookie", "proxy-authorization"}


def test_the_caller_cannot_blank_or_replace_the_user_agent_and_a_chosen_accept_is_kept():
    f = Fake((200, JSON, b"[]"))
    make_api(f)(API_URL, {"user-agent": "", "Accept": "application/json"})
    h = f.calls[0][2]
    assert h["User-Agent"] == NT.USER_AGENT and "user-agent" not in h and h["Accept"] == "application/json"


def test_github_api_headers_are_not_sent_to_another_host():
    f = Fake(ok())
    make(f)(EP)
    assert set(f.calls[0][2]) == {"User-Agent"}


def stop_of(headers, body, status=403):
    t = make_api(Fake((status, headers, body)))
    with pytest.raises(NT.NetError):
        t(API_URL)
    return t


def test_a_403_diagnostic_keeps_only_whitelisted_headers_and_a_short_json_message():
    body = b'{"message":"Forbidden","documentation_url":"https://docs.github.com/x","errors":[{"secret":"S"}],"other":"O"}'
    t = stop_of({"content-type": "application/json", "x-ratelimit-limit": "60", "x-ratelimit-remaining": "0", "x-ratelimit-reset": "1700000000",
                 "x-ratelimit-resource": "core", "x-ratelimit-used": "60", "retry-after": "30", "x-github-request-id": "R1", "server": "github.com",
                 "Set-Cookie": "sid=COOKIE", "Authorization": "Bearer abc", "x-other": "z"}, body)
    d = t.stop_detail["diagnostic"]
    assert d == {"status": 403, "x-ratelimit-limit": "60", "x-ratelimit-remaining": "0", "x-ratelimit-reset": "1700000000", "x-ratelimit-resource": "core",
                 "x-ratelimit-used": "60", "retry-after": "30", "x-github-request-id": "R1", "content-type": "application/json", "server": "github.com",
                 "body_bytes": len(body), "message": "Forbidden", "documentation_url": "https://docs.github.com/x"}
    assert "COOKIE" not in str(d) and "Bearer" not in str(d) and "secret" not in str(d)


def test_the_diagnostic_text_is_cut_cleaned_and_scrubbed():
    long = "A" * 5000
    tok = "ghp_" + "a" * 30
    body = ('{"message":"%s tok %s mail me@example.com\\u0000\\n x","documentation_url":"%s"}' % (long, tok, long)).encode()
    d = stop_of({"content-type": "application/json", "server": "s" * 500, "x-github-request-id": "id\r\nInjected: 1"}, body).stop_detail["diagnostic"]
    assert len(d["message"]) <= 300 and len(d["documentation_url"]) == 300 and len(d["server"]) == 100
    assert "\r" not in d["x-github-request-id"] and "\n" not in d["x-github-request-id"]
    short = stop_of({"content-type": "application/json"}, ('{"message":"tok %s mail me@example.com\\u0000 x"}' % tok).encode()).stop_detail["diagnostic"]
    assert tok not in short["message"] and "me@example.com" not in short["message"] and "\x00" not in short["message"]


@pytest.mark.parametrize("body,ctype", [(b"<html><body>Forbidden SECRETTEXT</body></html>", "text/html"), (b"not json SECRETTEXT", "text/plain"),
                                        (b'{"message":"%s"}' % (b"M" * 70000), "application/json"), (b"[1,2]", "application/json"), (b"", "application/json")])
def test_a_403_body_that_is_not_a_small_json_object_is_reduced_to_its_size(body, ctype):
    d = stop_of({"content-type": ctype}, body).stop_detail["diagnostic"]
    assert d["body_bytes"] == len(body) and "message" not in d and "documentation_url" not in d and "SECRETTEXT" not in str(d)


def test_a_429_diagnostic_is_kept_and_the_stop_and_budget_rules_are_unchanged():
    f = Fake((429, {"retry-after": "60"}, b'{"message":"slow down"}'), ok())
    t = make_api(f, n=2)
    with pytest.raises(NT.NetError) as e:
        t(API_URL)
    assert t.stop_detail["diagnostic"]["message"] == "slow down" and t.stopped["status"] == 429
    with pytest.raises(NT.NetError) as e2:
        t(API_URL)
    assert e2.value.code == "ACCESS_RESTRICTED" and len(f.calls) == 1 and t.budget.used == 1
    with pytest.raises(NT.NetError) as e3:
        make_api(Fake(ok()), n=0)(API_URL)
    assert e3.value.code == "BUDGET_EXHAUSTED"
    with pytest.raises(NT.NetError) as e4:
        make_api(Fake(ok()))("https://api.github.com/repos/o/other/tags")
    assert e4.value.code == "URL_NOT_ALLOWED"


# ---------------------------------------------------------------- caller credentials are stripped on every hop (first, redirect, pagination)
CRED = {"Authorization": "Bearer t", "cookie": "s=1", "Proxy-Authorization": "Basic QUJD", "If-None-Match": '"x"'}
CRED_NAMES = {"authorization", "cookie", "proxy-authorization"}


def test_caller_credential_headers_are_stripped_on_the_first_hop_in_any_case():
    for hdrs in (CRED, {k.upper(): v for k, v in CRED.items()}, {k.lower(): v for k, v in CRED.items()}):
        f = Fake((200, JSON, b"[]"))
        make_api(f)(API_URL, hdrs)
        h = f.calls[0][2]
        assert not {k.lower() for k in h} & CRED_NAMES and '"x"' in {v for k, v in h.items() if k.lower() == "if-none-match"}


def test_caller_credential_headers_are_stripped_on_the_redirect_and_pagination_hops():
    link = {**JSON, "link": '<%s?page=2>; rel="next"' % API_URL}
    f = Fake((200, link, b"[]"), (302, {"location": API_URL + "?page=3"}, b""), (200, JSON, b"[]"))
    make_api(f).pages(API_URL, dict(CRED))
    assert len(f.calls) == 3
    for _, _, h, _, _ in f.calls:
        assert not {k.lower() for k in h} & CRED_NAMES and h["If-None-Match"] == '"x"'


def test_via_is_a_diagnostic_header_cut_to_100_chars_and_set_cookie_is_not():
    f = Fake((403, {**JSON, "via": "1.1 proxy " + "v" * 200, "set-cookie": "a=SECRET", "proxy-authorization": "Basic QUJD"}, b"{}"))
    t = make_api(f)
    with pytest.raises(NT.NetError):
        t(API_URL)
    d = t.stop_detail["diagnostic"]
    assert d["via"].startswith("1.1 proxy") and len(d["via"]) == 100
    assert not {"set-cookie", "proxy-authorization"} & set(d)
