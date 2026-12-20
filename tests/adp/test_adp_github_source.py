"""WP8-B FEAT-002: GitHubSourceClient (adp.github_source) and the backward-compatible GhApiClient options.

No real `gh`, socket or process: the runner is injected, and the Popen based runner is tested through a fake process. The nonet guard (wp8a_nonet)
blocks subprocess.Popen, so any accidental start fails the test."""
import base64
import io
import json
import threading

import pytest
from adp import adapters as A
from adp import github_source as GS
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp.registry import Registry
from adp_helpers import NOW
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

REL = "repos/o/r/releases"
TAGS = "repos/o/r/tags"
CHG = "repos/o/r/contents/CHANGELOG.md"
OTHER = "repos/o/r/contents/docs/other.md"
TOKEN = "ghp_" + "A" * 36


def head(status, headers=None):
    text = {200: "OK", 304: "Not Modified", 403: "Forbidden", 429: "Too Many Requests", 302: "Found"}.get(status, "X")
    lines = ["HTTP/2.0 %d %s" % (status, text)] + ["%s: %s" % kv for kv in (headers or {}).items()]
    return ("\r\n".join(lines) + "\r\n\r\n").encode()


def ok(body, headers=None):
    b = json.dumps(body).encode()
    return 0, head(200, dict({"Content-Type": "application/json"}, **(headers or {}))) + b, b""


class Runner:
    """Fake gh: replies from a queue (or a callable) and records every args list. No hop counter, like any plain injected runner."""

    def __init__(self, *replies):
        self.replies, self.calls = list(replies), []

    def __call__(self, args):
        self.calls.append(list(args))
        return self.replies.pop(0)


def client(runner, budget=None, **kw):
    return GS.GitHubSourceClient(budget or NT.Budget(10), runner, **kw)


# ----------------------------------------------------------------------------------------------------- GhApiClient defaults unchanged
@pytest.mark.parametrize("hdrs,expect", [(False, ["gh", "api", "--method", "GET", "repos/o/r/tags"]),
                                         (True, ["gh", "api", "--method", "GET", "-i", "repos/o/r/tags"])])
def test_ghapiclient_default_args_are_unchanged(hdrs, expect):
    r = Runner((0, head(200) + b"[]" if hdrs else b"[]", b""))
    A.GhApiClient(runner=r, include_headers=hdrs).get("repos/o/r/tags")
    assert r.calls == [expect]


def test_ghapiclient_default_failure_behavior_is_unchanged():
    called = []
    c = A.GhApiClient(runner=Runner((1, b"", b"gh: forbidden (HTTP 403)")), include_headers=False)
    assert c.get("repos/o/r/tags").status == 403 and called == []
    with pytest.raises(A.AdapterError):
        A.GhApiClient(runner=Runner((1, b"", b"boom"))).get("repos/o/r/tags")


def test_ghapiclient_accepts_only_conditional_headers():
    r = Runner((0, head(200) + b"[]", b""))
    A.GhApiClient(runner=r, include_headers=True).get("repos/o/r/tags", {"If-None-Match": '"abc"'})
    assert r.calls[0] == ["gh", "api", "--method", "GET", "-i", "-H", 'If-None-Match: "abc"', "repos/o/r/tags"]
    for bad in ({"Authorization": "token x"}, {"Cookie": "a=b"}, {"If-None-Match": '"a"\nX: y'}, {"If-None-Match": ""}, {"Accept": "x"}):
        with pytest.raises(A.AdapterError) as e:
            A.GhApiClient(runner=Runner(), include_headers=True).get("repos/o/r/tags", bad)
        assert e.value.kind == "CLIENT_REFUSED"


def test_ghapiclient_diagnostics_hook_is_optional_and_does_not_change_the_result():
    seen = []
    c = A.GhApiClient(runner=Runner((1, head(403, {"X-RateLimit-Remaining": "0"}) + b'{"message":"m"}', b"gh: m (HTTP 403)")), include_headers=True,
                      diagnostics=lambda *a: seen.append(a))
    r = c.get("repos/o/r/tags")
    assert r.status == 403 and r.body == b"" and seen[0][0] == 403 and seen[0][2] == b'{"message":"m"}'


# ----------------------------------------------------------------------------------------------------- invocation and refusals
def test_invocation_contract_get_only_with_include_headers():
    r = Runner(ok([{"name": "v1", "commit": {"sha": "s", "url": "u"}, "zipball_url": "z"}]))
    resp = client(r).get(TAGS)
    assert r.calls == [["gh", "api", "--method", "GET", "-i", TAGS]]
    assert json.loads(resp.body) == [{"commit": {"sha": "s"}, "name": "v1"}]


@pytest.mark.parametrize("ep", ["https://api.github.com/repos/o/r/tags", "http://x/repos/o/r/tags", "/repos/o/r/tags", "graphql", "repos/o/r/../x/tags",
                                "repos/o/r/contents/../../x", "user", "repos/o/r/issues", "repos/o/r/tags;rm", "repos/o/r/tags\n", "", "repos/o/r/contents/a b",
                                "repos/o/r/graphql/tags", "repos/o/r/tags#x"])
def test_refuses_absolute_other_host_graphql_and_traversal(ep):
    r = Runner()
    with pytest.raises(A.AdapterError) as e:
        client(r).get(ep)
    assert e.value.kind == "CLIENT_REFUSED" and r.calls == []


def test_endpoint_limited_to_the_given_list_and_no_budget_taken_on_refusal():
    r, b = Runner(), NT.Budget(10)
    c = client(r, b, endpoints=[TAGS])
    with pytest.raises(A.AdapterError) as e:
        c.get(REL)
    assert e.value.message_code == "ENDPOINT_NOT_IN_REGISTRY" and r.calls == [] and b.used == 0
    with pytest.raises(NT.NetError):
        client(r, endpoints=["https://api.github.com/repos/o/r/tags"])


def test_method_and_headers_cannot_be_chosen_through_the_client():
    c = client(Runner())
    with pytest.raises(TypeError):
        c.get(TAGS, {"Authorization": "x"})  # get() takes the endpoint only
    assert not hasattr(c, "post") and not hasattr(c, "request")


def test_token_never_in_args_state_or_outputs(tmp_path):
    r = Runner(ok([{"tag_name": "v1", "body": TOKEN}], {"ETag": '"e1"'}), (1, head(403) + b"{}", ("gh: bad %s (HTTP 403)" % TOKEN).encode()))
    c = client(r)
    c.get(REL)
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    st = KRS.new_state("kiro-run-1", "kiro-pipeline", NOW)
    NS.close_run(str(tmp_path), st, c, NOW)
    dump = json.dumps([r.calls, c.stop_detail, c.stopped, st])
    assert TOKEN not in dump and "uthorization" not in dump and "ghp_" not in dump


# ----------------------------------------------------------------------------------------------------- budget
def test_budget_precheck_needs_room_for_one_hop_and_never_exceeds_cap():
    b = NT.Budget(10)
    r = Runner(*[ok([]) for _ in range(20)])
    c = client(r, b)
    n = 0
    while True:
        try:
            c.get(TAGS)
            n += 1
        except A.AdapterError as e:
            assert e.message_code == "REQUEST_BUDGET_EXHAUSTED"
            break
    assert n == 8 and b.used == 8 <= 10 and len(r.calls) == 8 and b.remaining() == 2
    assert c.budget_remaining() == 2


def test_check_budget_refuses_before_a_request_is_recorded_and_after_a_stop():
    b = NT.Budget(10, 9)
    r = Runner()
    c = client(r, b)
    with pytest.raises(A.AdapterError):
        c.check_budget(TAGS)
    assert r.calls == [] and b.used == 9
    g = A.EndpointGuard(client(r, NT.Budget(10, 9), endpoints=[TAGS]), {"endpoints": [TAGS], "rate_limit": {"self_imposed": {"max_requests_per_run": 5}}})
    with pytest.raises(A.AdapterError):
        g.get(TAGS)
    assert r.calls == [] and g.requests == []


def test_shared_budget_counts_requests_of_other_clients():
    b = NT.Budget(10, 7)
    r = Runner(ok([]), ok([]))
    c = client(r, b)
    c.get(TAGS)
    assert b.used == 8
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert len(r.calls) == 1


def test_a_failed_invocation_is_still_counted():
    b = NT.Budget(10)
    c = client(Runner((1, b"", b"Get \"https://x\": EOF")), b)
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert b.used == 1 and len(c.requests) == 1


# ----------------------------------------------------------------------------------------------------- 403 / 429 stop
@pytest.mark.parametrize("status", [403, 429])
def test_403_429_stop_diagnostic_and_persisted_across_a_new_client(tmp_path, status):
    hdr = {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "1790000000", "Retry-After": "60", "X-GitHub-Request-Id": "ID1", "Set-Cookie": "a=b",
           "Content-Type": "application/json", "Server": "github.com", "X-Other": "no"}
    body = json.dumps({"message": "rate limited " + "x" * 400, "documentation_url": "https://docs", "other": "no"}).encode()
    r = Runner((1, head(status, hdr) + body, b"gh: x (HTTP %d)" % status))
    b = NT.Budget(10)
    c = client(r, b)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.kind == "ACCESS_RESTRICTED" and e.value.http_status == status and c.stopped["status"] == status
    d = c.stop_detail["diagnostic"]
    assert d["status"] == status and d["x-ratelimit-remaining"] == "0" and d["retry-after"] == "60" and d["x-github-request-id"] == "ID1"
    assert len(d["message"]) <= 300 and "set-cookie" not in d and "x-other" not in d and "other" not in d
    with pytest.raises(A.AdapterError):  # nothing more is sent
        c.get(REL)
    assert len(r.calls) == 1
    root = str(tmp_path / "kiro-state")
    st = KRS.new_state("kiro-run-1", "kiro-pipeline", NOW)
    NS.close_run(root, st, c, NOW)
    saved = KRS.load(root)
    assert saved["status"] == "BLOCKED_ACCESS" and saved["block"]["code"] == "HTTP_%d" % status and saved["requests_total"] == 1
    with pytest.raises(NS.RunStopped):  # a new process refuses to start
        NS.open_run(root, "kiro-pipeline", "kiro-run-1", 10, NOW)


def test_403_without_body_uses_the_scrubbed_error_line_message():
    c = client(Runner((1, head(403), b"gh: you are blocked (HTTP 403)")))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert c.stop_detail["diagnostic"]["message"] == "you are blocked"


def test_previous_run_state_is_protected_budget_conflict_and_cumulative(tmp_path):
    root = str(tmp_path / "kiro-state")
    r, st, used = NS.open_run(root, "kiro-pipeline", "kiro-run-1", 10, NOW)
    b = NT.Budget(10, used)
    c = client(Runner(ok([]), ok([])), b)
    c.get(TAGS)
    c.get(TAGS)
    NS.close_run(r, st, c, NOW)
    _r, _s, used2 = NS.open_run(root, "kiro-pipeline", "kiro-run-1", 10, NOW)
    assert used2 == 2
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.open_run(root, "kiro-pipeline", "kiro-run-1", 20, NOW)
    assert e.value.code == "BUDGET_CONFLICT"


# ----------------------------------------------------------------------------------------------------- ETag / 304
def test_etag_is_stored_sent_on_the_next_run_and_304_is_counted(tmp_path):
    root = str(tmp_path / "kiro-state")
    r1 = Runner(ok([{"tag_name": "v1"}], {"ETag": 'W/"abc123"'}))
    c1 = client(r1)
    c1.get(REL)
    assert c1.etags == {REL: 'W/"abc123"'}
    st = KRS.new_state("kiro-run-1", "kiro-pipeline", NOW)
    NS.close_run(root, st, c1, NOW)
    saved = KRS.load(root)
    assert saved["source_etags"] == {REL: 'W/"abc123"'}
    r2 = Runner((1, head(304, {"ETag": 'W/"abc123"'}), b"gh: HTTP 304"))
    b = NT.Budget(10, 1)
    c2 = client(r2, b, etags=NS.etags_of(saved))
    resp = c2.get(REL)
    assert r2.calls[0][-3:-1] == ["-H", 'If-None-Match: W/"abc123"'] and r2.calls[0][-1] == REL
    assert resp.status == 304 and resp.body == b"" and c2.unchanged == [REL] and b.used == 2 and c2.stopped is None


def test_invalid_etags_are_neither_stored_nor_sent():
    r = Runner(ok([], {"ETag": "no-quotes"}))
    c = client(r, etags={TAGS: "bad value", REL: '"ok"'})
    assert c.etags == {REL: '"ok"'}
    c.get(TAGS)
    assert c.etags == {REL: '"ok"'} and "-H" not in r.calls[0]


# ----------------------------------------------------------------------------------------------------- pagination, minimization
def test_pagination_through_link_rel_next_with_the_shared_adapter_helpers():
    r = Runner(ok([{"tag_name": "v2"}], {"Link": '<https://api.github.com/repositories/1/releases?page=2>; rel="next"'}), ok([{"tag_name": "v1"}]))
    c = client(r)
    first = c.get(REL)
    nxt = A.next_link(first.headers)
    assert nxt
    second = c.get(A.rebase_next(nxt, REL))
    assert r.calls[1][-1].startswith("repos/o/r/releases?page=2") and json.loads(second.body) == [{"tag_name": "v1"}]
    assert [x[:5] for x in r.calls] == [["gh", "api", "--method", "GET", "-i"]] * 2  # one invocation per page, never --paginate
    assert "--paginate" not in r.calls[0]


def test_release_fields_are_minimized():
    rel = {"tag_name": "v1", "name": "n", "published_at": "2026-01-01T00:00:00Z", "prerelease": False, "draft": False, "html_url": "https://h", "id": 7,
           "body": "SECRET NOTES", "assets": [{"x": 1}], "author": {"login": "a"}, "reactions": {"+1": 1}, "mentions_count": 3, "body_html": "<p>"}
    out = json.loads(client(Runner(ok([rel]))).get(REL).body)
    assert out == [{"tag_name": "v1", "name": "n", "published_at": "2026-01-01T00:00:00Z", "prerelease": False, "draft": False, "html_url": "https://h"}]


def test_contents_keep_content_only_for_changelog_and_readme():
    def f(path):
        return {"name": path.rsplit("/", 1)[-1], "path": path, "sha": "s", "size": 3, "type": "file", "encoding": "base64", "html_url": "https://h",
                "content": base64.b64encode(b"hello").decode(), "download_url": "d", "_links": {}, "git_url": "g"}
    a = json.loads(client(Runner(ok(f("CHANGELOG.md")))).get(CHG).body)
    assert a["content"] and a["encoding"] == "base64" and a["sha"] == "s" and "download_url" not in a and "_links" not in a and "git_url" not in a
    assert "content" in json.loads(client(Runner(ok(f("README.md")))).get("repos/o/r/contents/README.md").body)
    o = json.loads(client(Runner(ok(f("docs/other.md")))).get(OTHER).body)
    assert "content" not in o and "encoding" not in o and o["path"] == "docs/other.md"
    d = json.loads(client(Runner(ok([f("a.md")]))).get("repos/o/r/contents/docs").body)
    assert "content" not in d[0]


def test_unknown_or_malformed_bodies_are_refused():
    with pytest.raises(A.AdapterError) as e:
        client(Runner((0, head(200) + b"<html>", b""))).get(TAGS)
    assert e.value.kind == "PARSE_ERROR"
    with pytest.raises(A.AdapterError):
        client(Runner(ok({"not": "a list"}))).get(TAGS)


def test_response_headers_are_reduced():
    r = client(Runner(ok([], {"Link": "<x>; rel=next", "Set-Cookie": "a=b", "X-Other": "1", "X-RateLimit-Remaining": "5"}))).get(TAGS)
    assert set(r.headers) <= set(GS.KEEP_HEADERS) and "set-cookie" not in r.headers and r.headers["x-ratelimit-remaining"] == "5"


# ----------------------------------------------------------------------------------------------------- redirects
@pytest.mark.parametrize("status", [301, 302, 307, 308])
def test_a_visible_3xx_status_is_a_stop_persisted_with_its_own_code(tmp_path, status):
    c = client(Runner((1, head(status, {"Location": "https://other.invalid/x"}) + b"", b"gh: moved (HTTP %d)" % status)))
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.kind == "ACCESS_RESTRICTED" and e.value.message_code == GS.REDIRECT_OBSERVED
    assert c.stopped["code"] == GS.REDIRECT_OBSERVED
    with pytest.raises(A.AdapterError) as e2:
        c.get(TAGS)
    assert "REDIRECT_OBSERVED" in e2.value.message_code
    root = str(tmp_path / "kiro-state")
    NS.close_run(root, KRS.new_state("kiro-run-1", "kiro-pipeline", NOW), c, NOW)
    saved = KRS.load(root)
    assert saved["status"] == "BLOCKED_ACCESS" and saved["block"]["code"] == "REDIRECT_OBSERVED"
    with pytest.raises(NS.RunStopped):
        NS.open_run(root, "kiro-pipeline", "kiro-run-1", 10, NOW)


class HopRunner(Runner):
    """A runner with the PopenRunner counters: it reports `hops` and `killed` of the last call."""

    def __init__(self, hops, killed, *replies):
        super().__init__(*replies)
        self._h, self._k, self.hops, self.killed = hops, killed, 0, False

    def __call__(self, args):
        self.hops, self.killed = self._h, self._k
        return super().__call__(args)


def test_observed_hops_are_counted_and_a_redirect_stops():
    b = NT.Budget(10)
    r = HopRunner(2, True, (-9, b"", b""))
    c = client(r, b)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.message_code == GS.REDIRECT_OBSERVED and b.used == 2 and c.stopped["code"] == GS.REDIRECT_OBSERVED
    b2 = NT.Budget(10)  # a process that finished with 2 hops even though it was not killed (a late read) is still a stop
    c2 = client(HopRunner(3, False, ok([])), b2)
    with pytest.raises(A.AdapterError):
        c2.get(TAGS)
    assert b2.used == 3


def test_single_hop_is_counted_once():
    b = NT.Budget(10)
    c = client(HopRunner(1, False, ok([])), b)
    c.get(TAGS)
    assert b.used == 1 and c.stopped is None


def test_worst_case_never_exceeds_the_cap_with_two_hops_per_invocation():
    b = NT.Budget(10)
    for _ in range(20):
        c = client(HopRunner(2, True, (-9, b"", b"")), b)
        try:
            c.get(TAGS)
        except A.AdapterError:
            pass
    assert b.used == 8  # four invocations of two requests: never more than the cap, and the fifth is refused for lack of room (reserve 3)
    # (a persisted stop would block a new process after the first one: see test_a_visible_3xx_status_is_a_stop_persisted_with_its_own_code)


def test_worst_case_sequence_with_hops_stays_within_cap_while_room_exists():
    b = NT.Budget(10)
    sent = 0
    for _ in range(10):
        r = HopRunner(2, True, (-9, b"", b""))
        c = client(r, b)
        try:
            c.get(TAGS)
        except A.AdapterError as e:
            if e.message_code == "REQUEST_BUDGET_EXHAUSTED":
                break
        sent += len(r.calls) * 2
    assert sent <= 10


# ----------------------------------------------------------------------------------------------------- PopenRunner through a fake process
class FakeProc:
    def __init__(self, out=b"", err=b"", code=0, kill_sets_code=-9):
        self.stdout, self.stderr = io.BytesIO(out), io.BytesIO(err)
        self.code, self.killed, self.kill_sets_code = code, False, kill_sets_code

    def kill(self):
        self.killed = True
        self.code = self.kill_sets_code

    def wait(self, timeout=None):
        return self.code


class FakePopen:
    def __init__(self, proc):
        self.proc, self.calls = proc, []

    def __call__(self, args, **kw):
        self.calls.append((args, kw))
        return self.proc


DEBUG_ONE = b"* Request to https://h/api/v3/repos/o/r/tags\n> GET /api/v3/repos/o/r/tags HTTP/1.1\n> Authorization: token \xe2\x96\x88\xe2\x96\x88\n\n"
DEBUG_TWO = DEBUG_ONE + b"< HTTP/1.1 302 Found\n* Request to https://other.invalid/x\n"


def test_popen_runner_sets_debug_env_counts_one_hop_and_keeps_no_stderr():
    p = FakeProc(head(200) + b"[]", DEBUG_ONE + b"{\"secret\": \"" + TOKEN.encode() + b"\"}\n")
    fp = FakePopen(p)
    run = GS.PopenRunner(popen=fp, env={"PATH": "/x"})
    code, out, err = run(["gh", "api", "--method", "GET", "-i", TAGS])
    args, kw = fp.calls[0]
    assert args == ["gh", "api", "--method", "GET", "-i", TAGS] and kw["env"]["GH_DEBUG"] == "api" and kw["env"]["PATH"] == "/x"
    assert not any("TOKEN" in k.upper() for k in kw["env"])
    assert (code, run.hops, run.killed, err) == (0, 1, False, b"") and out == head(200) + b"[]" and TOKEN.encode() not in err
    assert not p.killed


def test_popen_runner_kills_on_the_second_request_line():
    p = FakeProc(b"", DEBUG_TWO + b"* Request to https://third/\n")
    run = GS.PopenRunner(popen=FakePopen(p))
    code, out, err = run(["gh", "api", "--method", "GET", "-i", TAGS])
    assert p.killed and run.killed and run.hops >= 2 and code == -9 and err == b""


def test_popen_runner_keeps_only_a_scrubbed_gh_error_line():
    msg = "forbidden " + TOKEN + " a@b.example"
    p = FakeProc(head(403), DEBUG_ONE + ("gh: %s (HTTP 403)\n" % msg).encode(), code=1)
    run = GS.PopenRunner(popen=FakePopen(p))
    code, out, err = run(["gh", "api"])
    assert run.last_status == 403 and TOKEN.encode() not in err and b"a@b.example" not in err and err.endswith(b"(HTTP 403)") and len(err) < 400


def test_popen_runner_refuses_an_oversized_body_and_resets_counters_per_call():
    p = FakeProc(b"x" * 50, DEBUG_ONE)
    run = GS.PopenRunner(popen=FakePopen(p), max_bytes=10)
    with pytest.raises(A.AdapterError):
        run(["gh", "api"])
    assert p.killed
    p2 = FakeProc(b"ok", b"")
    run.popen = FakePopen(p2)
    run(["gh", "api"])
    assert run.hops == 0 and run.killed is False


def test_popen_runner_default_uses_subprocess_popen_which_the_guard_blocks():
    with pytest.raises(AssertionError):
        GS.PopenRunner()(["gh", "api", "--method", "GET", "-i", TAGS])  # the nonet guard stops it: nothing was started


def test_client_with_popen_runner_end_to_end_redirect_stop():
    b = NT.Budget(10)
    c = GS.GitHubSourceClient(b, GS.PopenRunner(popen=FakePopen(FakeProc(b"", DEBUG_TWO))))
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.message_code == GS.REDIRECT_OBSERVED and b.used == 2


def test_client_with_popen_runner_end_to_end_ok():
    b = NT.Budget(10)
    c = GS.GitHubSourceClient(b, GS.PopenRunner(popen=FakePopen(FakeProc(head(200, {"ETag": '"e"'}) + b'[{"name":"v1","zipball_url":"z"}]', DEBUG_ONE))))
    assert json.loads(c.get(TAGS).body) == [{"name": "v1"}] and b.used == 1 and c.etags == {TAGS: '"e"'}


def test_popen_runner_deadline_kills_a_hanging_process():
    class Hang(FakeProc):
        def __init__(self):
            super().__init__()
            self.ev = threading.Event()
            self.stdout = self

        def read(self, n):
            self.ev.wait(5)
            return b""

        def kill(self):
            super().kill()
            self.ev.set()
    p = Hang()
    run = GS.PopenRunner(popen=FakePopen(p), timeout=0.05)
    run(["gh", "api"])
    assert p.killed and run.killed


# ----------------------------------------------------------------------------------------------------- routing
class Reg:
    def __init__(self, srcs):
        self.srcs = srcs

    def get(self, sid):
        return self.srcs[sid]


def test_routing_by_source_type_and_transport_surface():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS, REL, "repos/o/powers"]},
               "web": {"method": "OFFICIAL_FEED", "endpoints": ["https://kiro.dev/changelog/feed.xml"]}})
    b = NT.Budget(10)
    r = Runner(ok([{"name": "v1"}]))
    gh = GS.GitHubSourceClient(b, r, endpoints=[TAGS, REL])
    tc = KC.TransportClient(reg, ["gh", "web"], b, NOW, opener=lambda *a: (_ for _ in ()).throw(AssertionError("net used")), github=gh)
    assert json.loads(tc.get(TAGS).body) == [{"name": "v1"}] and r.calls[0][-1] == TAGS
    assert tc.requests == 1 and tc.budget_remaining() == 9 and tc.stopped is None and tc.etags == {}
    assert [t.source_id for t in tc.transports] == ["web"]  # the REST endpoints went to the gh client, a bare `repos/o/powers` is not a REST shape and nobody serves it; WP9: an https web source gets a NetTransport
    c = tc.count_state_client(Runner(ok([])))
    assert tc.state_check_requests == 0 and c.requests == 0


def test_routing_default_without_github_is_unchanged_net_transport():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    tc = KC.TransportClient(reg, ["gh"], NT.Budget(10), NOW, opener=lambda *a: (200, {}, b"[]"))
    assert len(tc.transports) == 1 and tc.github is None and tc.etags == {}


def test_transport_client_stop_and_budget_with_a_gh_stop():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    b = NT.Budget(10)
    gh = GS.GitHubSourceClient(b, Runner((1, head(429, {"Retry-After": "5"}), b"gh: slow (HTTP 429)")), endpoints=[TAGS])
    tc = KC.TransportClient(reg, ["gh"], b, NOW, github=gh)
    with pytest.raises(A.AdapterError) as e:
        tc.get(TAGS)
    assert e.value.kind == "ACCESS_RESTRICTED" and tc.stopped["status"] == 429 and tc.stop_detail["retry_after"] == "5"
    with pytest.raises(A.AdapterError):
        tc.check_budget(TAGS)


def test_transport_client_check_budget_reserves_a_hop_only_for_gh_endpoints():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    b = NT.Budget(10, 9)
    gh = GS.GitHubSourceClient(b, Runner(), endpoints=[TAGS])
    with pytest.raises(A.AdapterError):
        KC.TransportClient(reg, ["gh"], b, NOW, github=gh).check_budget(TAGS)
    KC.TransportClient(reg, ["gh"], b, NOW, opener=lambda *a: None).check_budget(TAGS)  # NetTransport path: one request left is enough, as before


def test_make_github_client_uses_the_permission_gate_and_release_meta_stays_disabled():
    reg = Registry.load()
    b = NT.Budget(10)
    scope = sorted(s["source_id"] for s in reg.sources() if s["package_id"] == "kiro" and s["method"] == "GITHUB_API")
    r = Runner()
    gh = KC.make_github_client(reg, scope, b, NOW, r)
    assert gh is not None and "repos/kirodotdev/KiroCrew/tags" in gh.allowed and "repos/kirodotdev/powers" not in gh.allowed
    with pytest.raises(A.AdapterError) as e:
        gh.get("repos/kirodotdev/KiroCrew/releases")  # shipped state: this Kiro source is disabled, so the Gate refuses before anything starts
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED" and r.calls == [] and b.used == 0
    assert KC.make_github_client(reg, [], b, NOW, r) is None


def test_plan_client_default_does_not_use_gh(tmp_path):
    import argparse
    a = argparse.Namespace(state_root=str(tmp_path / "kiro-s"), request_budget=None)
    c, _fin = KC.plan_client(a, Registry.load(), NOW)
    assert c.github is None
    c2, _ = KC.plan_client(argparse.Namespace(state_root=str(tmp_path / "kiro-s2"), request_budget=None), Registry.load(), NOW, use_gh=True, gh_runner=Runner())
    assert isinstance(c2.github, GS.GitHubSourceClient) or c2.github is None


def test_module_is_product_neutral_and_has_no_token_handling():
    import ast
    import inspect
    tree = ast.parse(inspect.getsource(GS))
    mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not any("kiro" in (m or "") or "aidlc" in (m or "") for m in mods)
    code = "\n".join(l for l in inspect.getsource(GS).splitlines() if not l.lstrip().startswith("#"))
    body = ast.get_source_segment(inspect.getsource(GS), tree.body[0]) or ""
    code = code.replace(body, "")  # without the module text
    for word in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "getenv", "environ.get", "Authorization"):
        assert word not in code, word


# ----------------------------------------------------------------------------------------------------- reservation 3 and the launch cap
def test_reservation_is_three_and_two_remaining_is_refused_before_launch():
    assert GS.RESERVE_PER_INVOCATION == 3
    for used, launched in ((7, 1), (8, 0)):
        b = NT.Budget(10, used)
        r = Runner(ok([]))
        c = client(r, b)
        if launched:
            c.get(TAGS)
        else:
            with pytest.raises(A.AdapterError) as e:
                c.get(TAGS)
            assert e.value.message_code == "REQUEST_BUDGET_EXHAUSTED" and r.calls == [] and b.used == 8


def test_launch_cap_refuses_the_next_launch_before_it_starts():
    b = NT.Budget(10)
    r = Runner(*[ok([]) for _ in range(6)])
    c = client(r, b, max_launches=5)
    for _ in range(5):
        c.get(TAGS)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED" and e.value.message_code == GS.LAUNCH_CAP_REACHED == "LAUNCH_CAP_REACHED"
    assert len(r.calls) == 5 and b.used == 5 and c.launches == 5 and c.stopped is None
    with pytest.raises(A.AdapterError) as e2:
        c.check_budget(TAGS)
    assert e2.value.message_code == "LAUNCH_CAP_REACHED"


def test_no_launch_cap_by_default_and_the_cap_is_validated():
    assert client(Runner()).max_launches is None
    for bad in (0, 10, -1, 2.0, True, "5"):
        with pytest.raises(NT.NetError):
            client(Runner(), max_launches=bad)
    for good in (1, 5, 9):
        assert client(Runner(), max_launches=good).max_launches == good


def test_a_failed_launch_counts_against_the_launch_cap():
    c = client(Runner((1, b"", b"boom"), ok([])), max_launches=1)
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.message_code == "LAUNCH_CAP_REACHED"


@pytest.mark.parametrize("launch", [1, 2, 3, 4, 5])
def test_worst_case_with_a_redirect_on_any_launch_stays_within_10_if_the_kill_is_under_5_rtt_late(launch):
    cap = 5
    for delay in range(0, 5):  # 0..4 round trips late
        assert GS.worst_case_requests(cap, launch, delay) <= 10
        b = NT.Budget(10)
        for i in range(1, launch):
            client(Runner(ok([])), b, max_launches=cap).get(TAGS)  # earlier launches: one request each
        c = client(HopRunner(2 + delay, True, (-9, b"", b"")), b, max_launches=cap)
        with pytest.raises(A.AdapterError) as e:
            c.get(TAGS)
        assert e.value.message_code == GS.REDIRECT_OBSERVED
        assert b.used == GS.worst_case_requests(cap, launch, delay) <= 10
        with pytest.raises(A.AdapterError):  # the persisted stop blocks every later launch of this client
            c.get(TAGS)
    assert GS.worst_case_requests(cap, 5, 5) == 11 > 10  # the stated limit: a kill late by 5 round trips on the last launch can exceed the cap
    assert GS.worst_case_requests(cap, 1, 5) == 7


def test_the_guarantee_wording_claims_no_hard_http_bound():
    g = GS.BUDGET_GUARANTEE
    assert "launch cap 8 or less" in g and "Pilot 2 proposal: 8 in all" in g and "Pilot 2 proposal: 20" in g and "NOT guaranteed" in g
    assert "UNVERIFIED and not counted" in g and "holds unless" not in g and all(len(x) <= 300 for x in GS.BUDGET_CONTRACT)



# ----------------------------------------------------------------------------------------------------- redirect diagnostics (no following)
def _redirect_run(first, status_line, second):
    err = b"* Request to " + first + b"\n> Authorization: token \xe2\x96\x88\n" + status_line + b"* Request to " + second + b"\n"
    run = GS.PopenRunner(popen=FakePopen(FakeProc(b"", err)))
    run(["gh", "api", "--method", "GET", "-i", TAGS])
    return run


@pytest.mark.parametrize("second,cls", [
    (b"https://h/api/v3/repos/o/r/other?token=SECRET#frag", "SAME_HOST"),
    (b"https://user:pw@other.invalid/x/y?access_token=SECRET", "CROSS_HOST"),
    (b"http://h/x", "NON_HTTPS"),
    (b"not a url", "UNKNOWN"),
])
def test_popen_runner_classifies_and_redacts_the_redirect_target(second, cls):
    run = _redirect_run(b"https://h/api/v3/repos/o/r/tags", b"< HTTP/1.1 302 Found\n< Location: https://x/?t=SECRET\n", second)
    assert run.killed and run.hops == 2 and run.redirect["classification"] == cls and run.redirect["http_status"] == 302
    blob = json.dumps(run.redirect)
    assert "SECRET" not in blob and "pw" not in blob and "frag" not in blob and "?" not in blob and "Authorization" not in blob


def test_redirect_with_unknown_debug_format_is_classified_unknown_and_status_none():
    run = _redirect_run(b"https://h/a", b"", b"")
    assert run.redirect == {"http_status": None, "target": None, "classification": "UNKNOWN"}


def test_no_redirect_diagnostic_without_a_second_hop():
    run = GS.PopenRunner(popen=FakePopen(FakeProc(head(200) + b"[]", DEBUG_ONE)))
    run(["gh", "api"])
    assert run.redirect is None


def test_redirect_stop_record_is_persisted_with_status_target_and_classification_only(tmp_path):
    b = NT.Budget(10)
    c = GS.GitHubSourceClient(b, GS.PopenRunner(popen=FakePopen(FakeProc(b"", DEBUG_TWO))))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    root = str(tmp_path / "kiro-state")
    NS.close_run(root, KRS.new_state("kiro-run-1", "kiro-pipeline", NOW), c, NOW)
    blk = KRS.load(root)["block"]
    assert blk["code"] == "REDIRECT_OBSERVED"
    assert blk["redirect"] == {"http_status": 302, "target": "https://other.invalid/x", "classification": "CROSS_HOST"}
    assert "Authorization" not in json.dumps(blk) and b.used == 2


def test_redirect_with_a_plain_runner_still_stops_and_records_unknown(tmp_path):
    c = client(HopRunner(2, True, ok([])), NT.Budget(10))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert c.stop_detail["redirect"]["classification"] == "UNKNOWN"


def _ack_state(tmp_path):
    root = str(tmp_path / "kiro-state")
    b = NT.Budget(10)
    c = GS.GitHubSourceClient(b, GS.PopenRunner(popen=FakePopen(FakeProc(b"", DEBUG_TWO))))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    NS.close_run(root, KRS.new_state("kiro-run-1", "kiro-pipeline", NOW), c, NOW)
    return root


def test_redirect_stop_is_acknowledged_and_resumed_only_with_approval_ref_and_change_note(tmp_path):
    from datetime import timedelta
    from adp import kiro_backfill as KB
    root = _ack_state(tmp_path)
    later = NOW + timedelta(days=2)
    with pytest.raises(KB.BackfillError) as e:
        KB.acknowledge_block(root, "human", later)
    assert e.value.code == "APPROVAL_REF_REQUIRED"
    with pytest.raises(KB.BackfillError) as e:
        KB.acknowledge_block(root, "human", later, approval_ref="REF-1")
    assert e.value.code == "CHANGE_NOTE_REQUIRED"
    assert KRS.load(root)["status"] == "BLOCKED_ACCESS"  # refusals leave the stop untouched
    KB.acknowledge_block(root, "human", later, approval_ref="REF-1", change_note="gateway now answers directly")
    assert NS.resume_after_acknowledgement(root, later) is True
    st = KRS.load(root)
    assert st["status"] == "IN_PROGRESS" and st["block_history"][-1]["code"] == "REDIRECT_OBSERVED"
    assert st["block_history"][-1]["approval_ref"] == "REF-1" and st["block_history"][-1]["change_note"]
    assert st["request_budget"] == 10


def test_an_acknowledged_redirect_stop_without_the_records_is_not_resumed(tmp_path):
    from datetime import timedelta
    from adp import kiro_backfill as KB
    root = _ack_state(tmp_path)
    st = KRS.load(root)
    st["block_history"] = [dict(st["block"], acknowledged_by="h", acknowledged_at="2026-01-01T00:00:00Z")]
    st["block"], st["status"] = None, "INTERRUPTED"
    KRS.save(root, st, NOW)
    assert NS.resume_after_acknowledgement(root, NOW + timedelta(days=2)) is False
