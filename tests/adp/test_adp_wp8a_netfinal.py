"""WP8-A final connection: relative GitHub endpoints through NetTransport, HTTPS safety with synthetic DNS and sockets, persisted stop
state, and the isolation fixture. No real network: every resolver, socket, TLS context and opener here is made in the test."""
import json
import os
import socket
import ssl
import subprocess

import pytest
from adp import adapters as A
from adp import kiro_backfill as KB
from adp import kiro_run_state as KRS
from adp import kiro_net_state as NS
from adp import net_transport as NT
from adp_helpers import NOW
from kiro_synth_registry import synthetic_registry
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

SID = "wp8a-gh"
STAGES = ("PROCESS", "PUBLISH", "REDISTRIBUTE", "ACQUIRE")
API = "https://api.github.com/"
TAGS, REL, FILE = ("repos/example-org/example-repo/tags", "repos/example-org/example-repo/releases",
                   "repos/example-org/example-repo/contents/CHANGELOG.md")
JSON = {"content-type": "application/json"}


class Opener:
    """routes: {absolute url (query ignored): [(status, headers, body) | exception, ...]}; the last entry repeats."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def __call__(self, method, url, headers, timeout, max_bytes):
        self.calls.append((url, dict(headers)))
        seq = self.routes[url.split("?")[0]]
        o = seq.pop(0) if len(seq) > 1 else seq[0]
        if isinstance(o, BaseException):
            raise o
        return o


def tags_body(*names):
    return json.dumps([{"name": n, "commit": {"sha": "a" * 40, "url": "x"}, "zipball_url": "z", "node_id": "n"} for n in names]).encode()


def gh(routes, endpoints=(TAGS, REL, FILE), n=20, **kw):
    reg = synthetic_registry([SID], stages=STAGES, endpoints=list(endpoints))
    t = NT.NetTransport(SID, reg, list(endpoints), Opener(routes), NT.Budget(n), now=NOW, **kw)
    return t, reg


def source(reg):
    s = dict(reg.get(SID))
    s["rate_limit"] = {"self_imposed": {"max_requests_per_run": 50, "min_interval_s": 0}}
    return s


# ------------------------------------------------------------------ A1: relative endpoints end to end

def test_relative_tags_endpoint_resolves_only_against_the_api_base():
    t, reg = gh({API + TAGS: [(200, JSON, tags_body("v1.0.0", "v1.1.0"))]}, endpoints=(TAGS,))
    res = A.GitHubAdapter(t).fetch(source(reg))
    assert sorted(c.version for c in res.candidates) == ["v1.0.0", "v1.1.0"]
    assert t.opener.calls[0][0] == API + TAGS and t.budget.used == 1


def test_release_metadata_drops_body_and_unneeded_fields_before_leaving_the_transport():
    rel = [{"tag_name": "v2", "name": "Two", "html_url": "https://github.com/example-org/example-repo/releases/tag/v2", "draft": False,
            "prerelease": False, "published_at": "2026-12-01T00:00:00Z", "body": "SECRET RELEASE NOTES", "body_html": "<p>x</p>",
            "author": {"login": "someone"}, "assets": [{"name": "a"}]}]
    t, reg = gh({API + REL: [(200, JSON, json.dumps(rel).encode())]}, endpoints=(REL,))
    r = t(REL)
    assert b"SECRET" not in r.body and b"author" not in r.body and b"assets" not in r.body and b"body" not in r.body
    assert json.loads(r.body)[0]["tag_name"] == "v2"


def test_release_metadata_reaches_the_adapter_without_body():
    rel = [{"tag_name": "v2", "name": "Two", "html_url": "https://github.com/example-org/example-repo/releases/tag/v2", "draft": False,
            "prerelease": True, "published_at": "2026-12-01T00:00:00Z", "body": "SECRET"}]
    t, reg = gh({API + REL: [(200, JSON, json.dumps(rel).encode())]}, endpoints=(REL,))
    c = A.GitHubAdapter(t).fetch(source(reg)).candidates[0]
    assert c.version == "v2" and c.release_status == "prerelease" and "SECRET" not in repr(c)


def test_repository_file_reaches_the_adapter_and_extra_fields_are_dropped():
    import base64
    d = {"name": "CHANGELOG.md", "path": "CHANGELOG.md", "html_url": "https://github.com/example-org/example-repo/blob/main/CHANGELOG.md",
         "content": base64.b64encode(b"# Changes\n").decode(), "encoding": "base64", "sha": "s", "download_url": "https://raw/x", "_links": {}}
    t, reg = gh({API + FILE: [(200, JSON, json.dumps(d).encode())]}, endpoints=(FILE,))
    assert b"download_url" not in t(FILE).body and b"_links" not in t(FILE).body
    c = A.GitHubAdapter(t).fetch(source(reg)).candidates[0]
    assert c.kind == "file"


def test_pagination_goes_through_the_guarded_transport_and_is_budgeted():
    link = {**JSON, "Link": '<https://api.github.com/repositories/42/tags?page=2>; rel="next"'}
    t, reg = gh({API + TAGS: [(200, link, tags_body("v1")), (200, JSON, tags_body("v2"))]}, endpoints=(TAGS,))
    res = A.GitHubAdapter(t).fetch(source(reg))
    assert sorted(c.version for c in res.candidates) == ["v1", "v2"]
    assert [u for u, _ in t.opener.calls] == [API + TAGS, API + TAGS + "?page=2"] and t.budget.used == 2


def test_conditional_get_and_304_pass_through_without_a_body():
    t, _ = gh({API + TAGS: [(304, {"etag": '"e"'}, b"")]}, endpoints=(TAGS,))
    r = t(TAGS, NT.conditional_headers(etag='"e"'))
    assert r.status == 304 and r.body == b"" and t.opener.calls[0][1] == {"If-None-Match": '"e"', "User-Agent": NT.USER_AGENT, "Accept": NT.API_ACCEPT, "X-GitHub-Api-Version": NT.API_VERSION}


@pytest.mark.parametrize("status", [403, 429])
def test_403_429_stop_with_retry_after_and_no_retry(status):
    t, reg = gh({API + TAGS: [(status, {"Retry-After": "60"}, b""), (200, JSON, tags_body("v1"))]}, endpoints=(TAGS,), clock=lambda: 500)
    with pytest.raises(AdapterErrorOrNet):
        t(TAGS)
    with pytest.raises(AdapterErrorOrNet):
        t(TAGS)
    assert len(t.opener.calls) == 1 and t.stopped["resume_at_epoch"] == 560


AdapterErrorOrNet = (NT.NetError, A.AdapterError)


def test_budget_exceeding_requests_are_zero():
    t, _ = gh({API + TAGS: [(200, JSON, tags_body("v1"))]}, endpoints=(TAGS,), n=2)
    t(TAGS)
    t(TAGS)
    with pytest.raises(NT.NetError) as e:
        t(TAGS)
    assert e.value.code == "BUDGET_EXHAUSTED" and len(t.opener.calls) == 2


def test_permission_gate_is_checked_before_the_request():
    # collection-first: absent ACQUIRE permission alone no longer refuses; a known prohibition (prohibit_acquire) does
    reg = synthetic_registry([SID], stages=("PROCESS",), endpoints=[TAGS], prohibit_acquire=True)
    o = Opener({API + TAGS: [(200, JSON, b"[]")]})
    t = NT.NetTransport(SID, reg, [TAGS], o, NT.Budget(5), now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(TAGS)
    assert e.value.code == "PERMISSION_DENIED" and o.calls == [] and t.budget.used == 0


@pytest.mark.parametrize("bad", ["https://api.github.com/repos/example-org/example-repo/tags", "https://evil.example.net/repos/a/b/tags",
                                 "repos/example-org/example-repo/tags/../../other/x/tags", "/repos/example-org/example-repo/tags",
                                 "repos/example-org/example-repo/issues", "graphql", "repos/other-org/example-repo/tags",
                                 "repos/example-org/example-repo/contents/%2e%2e/secret", "repos/example-org/example-repo/contents/../x",
                                 "http://api.github.com/repos/example-org/example-repo/tags", "repos//example-org/example-repo/tags"])
def test_invalid_or_unlisted_endpoints_never_reach_the_opener(bad):
    t, _ = gh({API + TAGS: [(200, JSON, b"[]")]}, endpoints=(TAGS,))
    # the absolute https://api.github.com/<same path> form is the SAME allowlisted target, so it is the only one that may pass
    same = bad == "https://api.github.com/" + TAGS
    if same:
        assert t(bad).status == 200
        return
    with pytest.raises(NT.NetError):
        t(bad)
    assert t.opener.calls == []


def test_relative_endpoint_outside_the_registry_is_a_config_error():
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[TAGS])
    with pytest.raises(NT.NetError) as e:
        NT.NetTransport(SID, reg, ["repos/example-org/other-repo/tags"], Opener({}), NT.Budget(1), now=NOW)
    assert e.value.code == "CONFIG_INVALID"
    with pytest.raises(NT.NetError):
        NT.NetTransport(SID, reg, ["repos/example-org/example-repo/../../x/tags"], Opener({}), NT.Budget(1), now=NOW)


@pytest.mark.parametrize("bad", ["repos/example-org/example-repo/issues", "repos/example-org/example-repo/contents/../x", "graphql",
                                 "repos/o/r/contents/%2e%2e/x", "repos/o/r/contents/./x", "repos/o/r/contents/a//b", "/repos/o/r/tags",
                                 "repos/o/r/tags/../releases", "repos/o/r/tags?x=%00", "repos/o/r/tags x", "user", "repos/o/tags"])
def test_resolve_endpoint_refuses_everything_but_the_rest_shape(bad):
    with pytest.raises(NT.NetError):
        NT.resolve_endpoint(bad)


def test_resolve_endpoint_accepts_the_registry_shapes_only_under_the_api_base():
    for ok in (TAGS, REL, FILE, TAGS + "?per_page=100&page=2"):
        assert NT.resolve_endpoint(ok) == API + ok


def test_tag_metadata_keeps_name_and_commit_sha_only():
    t, _ = gh({API + TAGS: [(200, JSON, tags_body("v1"))]}, endpoints=(TAGS,))
    assert json.loads(t(TAGS).body) == [{"name": "v1", "commit": {"sha": "a" * 40}}]


def test_invalid_github_response_shape_is_refused():
    t, _ = gh({API + TAGS: [(200, JSON, b'{"not": "a list"}')]}, endpoints=(TAGS,))
    with pytest.raises(NT.NetError) as e:
        t(TAGS)
    assert e.value.code == "RESPONSE_INVALID"


# ------------------------------------------------------------------ A2: HTTPS safety (synthetic DNS, sockets, TLS)

class FakeSock:
    def __init__(self, chunks, clock=None, step=0, peer="93.184.216.34"):
        self.sent, self.peer, self.clock, self.step, self.closed = b"", peer, clock, step, False
        self.data = b"".join(chunks)
        self.timeouts = []

    def settimeout(self, t):
        self.timeouts.append(t)

    def do_handshake(self):
        pass

    def getpeername(self):
        return (self.peer, 443)

    def sendall(self, b):
        self.sent += b

    def close(self):
        self.closed = True

    def makefile(self, mode="rb", buffering=None):
        import io
        sock = self

        class Raw(io.RawIOBase):
            def __init__(self):
                self.buf, self.pos = sock.data, 0

            def readable(self):
                return True

            def readinto(self, b):
                if self.pos >= len(self.buf):
                    return 0
                n = min(len(b), 16 if sock.step else len(b), len(self.buf) - self.pos)
                if sock.step:
                    sock.clock.t += sock.step  # slow drip: every read costs time
                b[:n] = self.buf[self.pos:self.pos + n]
                self.pos += n
                return n
        return io.BufferedReader(Raw())


class Ctx:
    verify_mode, check_hostname = ssl.CERT_REQUIRED, True

    def __init__(self):
        self.wrapped = []

    def wrap_socket(self, sock, server_hostname=None, **kw):  # the opener now passes do_handshake_on_connect=False and drives the handshake itself
        self.wrapped.append(server_hostname)
        return sock


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def http_ok(body=b"{}"):
    return b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(body) + body


def opener_for(resolver, sock_factory, ctx=None, clock=None, total=30):
    log = {"resolve": [], "connect": []}

    def resolve(h):
        log["resolve"].append(h)
        return resolver(h, len(log["resolve"]))

    def connect(ip, port, timeout):
        log["connect"].append((ip, port))
        return sock_factory(ip)

    return NT.make_https_opener(resolve, connect, ctx or Ctx(), clock or Clock(), total), log


URL = "https://feed.example.org/releases.json"


def test_connection_is_pinned_to_the_validated_address_and_sni_names_the_host():
    ctx = Ctx()
    op, log = opener_for(lambda h, n: ["93.184.216.34"] if n == 1 else ["127.0.0.1"], lambda ip: FakeSock([http_ok()]), ctx)
    status, headers, body = op("GET", URL, {"Accept": "x"}, 5, 1000)
    assert status == 200 and body == b"{}"
    assert log["resolve"] == ["feed.example.org"] and log["connect"] == [("93.184.216.34", 443)] and ctx.wrapped == ["feed.example.org"]


def test_dns_rebinding_second_answer_is_never_used():
    answers = iter([["93.184.216.34"], ["10.0.0.5"], ["10.0.0.5"]])
    op, log = opener_for(lambda h, n: next(answers), lambda ip: FakeSock([http_ok()]))
    op("GET", URL, {}, 5, 1000)
    assert log["connect"] == [("93.184.216.34", 443)] and len(log["resolve"]) == 1


def test_peer_address_mismatch_is_refused():
    op, log = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([http_ok()], peer="10.0.0.5"))
    with pytest.raises(NT.NetError) as e:
        op("GET", URL, {}, 5, 1000)
    assert e.value.code == "PEER_MISMATCH"


@pytest.mark.parametrize("addr", ["127.0.0.1", "10.1.2.3", "172.16.0.1", "192.168.1.1", "169.254.169.254", "0.0.0.0", "100.64.0.1",
                                  "224.0.0.1", "240.0.0.1", "255.255.255.255", "::1", "::", "fe80::1", "fc00::1", "ff02::1",
                                  "::ffff:127.0.0.1", "::ffff:10.0.0.1", "2002:0a00:0001::", "64:ff9b::a00:1", "2001:0:4136:e378:8000:63bf:f5ff:fffe"])
def test_non_public_addresses_are_refused_and_never_connected(addr):
    op, log = opener_for(lambda h, n: [addr], lambda ip: FakeSock([http_ok()]))
    with pytest.raises(NT.NetError) as e:
        op("GET", URL, {}, 5, 1000)
    assert e.value.code == "URL_INTERNAL" and log["connect"] == []


def test_one_private_address_among_public_ones_refuses_the_host():
    op, log = opener_for(lambda h, n: ["93.184.216.34", "10.0.0.1"], lambda ip: FakeSock([http_ok()]))
    with pytest.raises(NT.NetError):
        op("GET", URL, {}, 5, 1000)
    assert log["connect"] == []


def test_public_addresses_are_accepted():
    assert NT.public_address("93.184.216.34") and NT.public_address("2606:2800:220:1:248:1893:25c8:1946") and NT.public_address("::ffff:93.184.216.34")


def test_certificate_verification_cannot_be_disabled():
    class Lax(Ctx):
        verify_mode = ssl.CERT_NONE
    op, log = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([http_ok()]), Lax())
    with pytest.raises(NT.NetError) as e:
        op("GET", URL, {}, 5, 1000)
    assert e.value.code == "CONFIG_INVALID" and log["connect"] == []

    class NoHost(Ctx):
        check_hostname = False
    op, log = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([http_ok()]), NoHost())
    with pytest.raises(NT.NetError):
        op("GET", URL, {}, 5, 1000)


def test_default_context_verifies_certificates():
    ctx = ssl.create_default_context()
    assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname


def test_redirect_hop_is_resolved_and_checked_again_through_the_transport():
    clock = Clock()
    seen = []

    def resolver(h, n):
        seen.append(h)
        return ["93.184.216.34"] if h == "feed.example.org" else ["10.0.0.9"]

    def sock(ip):
        return FakeSock([b"HTTP/1.1 302 Found\r\nLocation: https://cdn.example.org/releases.json\r\nContent-Length: 0\r\n\r\n"])

    op, log = opener_for(resolver, sock, clock=clock)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[URL, "https://cdn.example.org/releases.json"])
    t = NT.NetTransport(SID, reg, [URL, "https://cdn.example.org/releases.json"], op, NT.Budget(5), now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(URL)
    assert e.value.code == "URL_INTERNAL" and seen == ["feed.example.org", "cdn.example.org"] and len(log["connect"]) == 1


def test_slow_drip_body_hits_the_total_deadline():
    clock = Clock()
    body = b"x" * 4000
    head = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 4000\r\n\r\n"
    op, _ = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([head + body], clock, step=1.0), clock=clock, total=30)
    with pytest.raises(TimeoutError):
        op("GET", URL, {}, 10, 100000)
    assert clock.t < 60  # stopped soon after the deadline, not after all 250 reads


def test_slow_drip_is_a_timeout_error_for_the_transport():
    clock = Clock()
    head = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 4000\r\n\r\n"
    op, _ = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([head + b"x" * 4000], clock, step=1.0), clock=clock, total=30)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[URL])
    t = NT.NetTransport(SID, reg, [URL], op, NT.Budget(5), now=NOW)
    with pytest.raises(NT.NetError) as e:
        t(URL)
    assert e.value.code == "TIMEOUT"


def test_fast_body_within_the_deadline_is_returned():
    clock = Clock()
    op, _ = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([http_ok(b'{"a":1}')], clock), clock=clock)
    assert op("GET", URL, {}, 5, 1000)[2] == b'{"a":1}'


def test_response_size_limit_cannot_be_bypassed():
    body = b"y" * 5000
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[URL])
    op, _ = opener_for(lambda h, n: ["93.184.216.34"], lambda ip: FakeSock([http_ok(body)]))
    t = NT.NetTransport(SID, reg, [URL], op, NT.Budget(5), now=NOW, max_bytes=1000)
    with pytest.raises(NT.NetError) as e:
        t(URL)
    assert e.value.code == "RESPONSE_TOO_LARGE"
    assert len(op("GET", URL, {}, 5, 1000)[2]) == 1001  # the opener itself never reads more than max_bytes + 1


def test_default_opener_is_the_pinned_one_and_touches_nothing_under_the_guard():
    with pytest.raises(AssertionError):
        NT.https_opener("GET", URL, {}, 1, 10)


# ------------------------------------------------------------------ A3: persisted stop state

def test_403_stop_survives_a_restart_and_budget_is_cumulative(tmp_path):
    root = str(tmp_path / "kiro-net-state")
    _, st, used = NS.open_run(root, SID, "budget-1", 5, NOW)
    budget = NT.Budget(5, used)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[TAGS])
    o = Opener({API + TAGS: [(200, JSON, tags_body("v1")), (429, {"Retry-After": "3600"}, b""), (200, JSON, tags_body("v9"))]})
    t = NT.NetTransport(SID, reg, [TAGS], o, budget, now=NOW, clock=lambda: 1000)
    try:
        t(TAGS)
        with pytest.raises(NT.NetError):
            t(TAGS)
    finally:
        NS.close_run(os.path.join(str(tmp_path), "kiro-net-state"), st, t, NOW)
    saved = KRS.load(root)
    assert saved["status"] == "BLOCKED_ACCESS" and saved["requests_total"] == 2
    assert saved["block"]["retry_after"] == "3600" and saved["block"]["status"] == 429 and saved["block"]["resume_at_epoch"] == 4600
    # "restart": a new process only has the files
    with pytest.raises(NS.RunStopped) as e:
        NS.open_run(root, SID, "budget-1", 5, NOW)
    assert e.value.code == "ACCESS_RESTRICTED" and e.value.resume["resume_at_epoch"] == 4600
    assert len(o.calls) == 2  # no automatic retry


def test_stop_is_cleared_only_by_the_existing_acknowledgement_and_budget_stays_cumulative(tmp_path):
    from datetime import timedelta
    root = str(tmp_path / "kiro-net-state")
    _, st, used = NS.open_run(root, SID, "budget-1", 5, NOW)
    budget = NT.Budget(5, used)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[TAGS])
    t = NT.NetTransport(SID, reg, [TAGS], Opener({API + TAGS: [(403, {"Retry-After": "60"}, b"")]}), budget, now=NOW, clock=lambda: 1000)
    with pytest.raises(NT.NetError):
        t(TAGS)
    NS.close_run(root, st, t, NOW)
    with pytest.raises(KB.BackfillError) as e:
        KB.acknowledge_block(root, "someone", NOW)
    assert e.value.code == "ACK_TOO_EARLY"
    KB.acknowledge_block(root, "someone", NOW + timedelta(days=2))
    _, st2, used2 = NS.open_run(root, SID, "budget-1", 5, NOW + timedelta(days=2))
    assert used2 == 1 and NT.Budget(5, used2).remaining() == 4


def test_budget_persisted_by_close_run_is_enforced_after_restart(tmp_path):
    root = str(tmp_path / "kiro-net-state")
    _, st, used = NS.open_run(root, SID, "budget-1", 2, NOW)
    budget = NT.Budget(2, used)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[TAGS])
    t = NT.NetTransport(SID, reg, [TAGS], Opener({API + TAGS: [(200, JSON, b"[]")]}), budget, now=NOW)
    t(TAGS)
    t(TAGS)
    NS.close_run(root, st, t, NOW)
    _, st2, used2 = NS.open_run(root, SID, "budget-1", 2, NOW)
    b2 = NT.Budget(2, used2)
    o = Opener({API + TAGS: [(200, JSON, b"[]")]})
    t2 = NT.NetTransport(SID, reg, [TAGS], o, b2, now=NOW)
    with pytest.raises(NT.NetError) as e:
        t2(TAGS)
    assert e.value.code == "BUDGET_EXHAUSTED" and o.calls == []


def test_state_of_another_source_is_not_reused(tmp_path):
    root = str(tmp_path / "kiro-net-state")
    _, st, used = NS.open_run(root, SID, "budget-1", 2, NOW)
    budget = NT.Budget(2, used)
    reg = synthetic_registry([SID], stages=STAGES, endpoints=[TAGS])
    t = NT.NetTransport(SID, reg, [TAGS], Opener({API + TAGS: [(200, JSON, b"[]")]}), budget, now=NOW)
    NS.close_run(root, st, t, NOW)
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.open_run(root, "other-source", "budget-1", 2, NOW)
    assert e.value.code == "STATE_FOREIGN"


# ------------------------------------------------------------------ Track F: isolation fixture

def test_fixture_blocks_sockets_dns_and_every_process_start():
    for fn in (lambda: socket.socket(), lambda: socket.create_connection(("x.example", 1)), lambda: socket.getaddrinfo("x.example", 1),
               lambda: socket.gethostbyname("x.example"), lambda: subprocess.run(["true"]), lambda: subprocess.Popen(["true"]),
               lambda: subprocess.check_output(["true"]), lambda: os.system("true"), lambda: os.popen("true"),
               lambda: os.posix_spawn("/bin/true", ["true"], {})):
        with pytest.raises(AssertionError):
            fn()


def test_gh_api_client_default_runner_cannot_start_gh_under_the_guard():
    with pytest.raises(AssertionError):
        A.GhApiClient().get(TAGS)


def test_fixture_docstring_states_its_real_scope():
    import wp8a_nonet
    doc = wp8a_nonet.__doc__
    assert "subprocess.Popen" in doc and "does NOT guarantee" in doc
