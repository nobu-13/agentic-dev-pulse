"""WP8-B FEAT-004: tests added after a mutation run over the GitHub transport safety boundaries (github_source, GhApiClient request headers, TransportClient
routing, Run State ETag and stop, the Pilot 1 gh recorder). Each test pins a behavior that a mutant of the changed code survived before.

No real `gh`, socket or process: runners and openers are injected."""
import argparse
import json

import pytest
from adp import adapters as A
from adp import cli
from adp import github_source as GS
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp.util import write_json
from adp_helpers import NOW
from kiro_flow_fx import DEFN
from test_adp_github_source import DEBUG_ONE, DEBUG_TWO, FakePopen, FakeProc, HopRunner, Reg, Runner, TAGS, REL, client, head, ok
from test_adp_wp8b_pilot1 import P
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


# ----------------------------------------------------------------------------------------------------- redirect detection
@pytest.mark.parametrize("status", [300, 399])
def test_the_edges_of_the_3xx_range_are_redirects(status):
    c = client(Runner((1, head(status) + b"", b"gh: x (HTTP %d)" % status)))
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.message_code == GS.REDIRECT_OBSERVED and c.stopped["code"] == GS.REDIRECT_OBSERVED and c.stopped["status"] == status


@pytest.mark.parametrize("status", [200, 304, 400])
def test_statuses_next_to_the_3xx_range_are_not_redirects(status):
    c = client(Runner((0, head(status) + b"[]", b"")))
    try:
        c.get(TAGS)
    except A.AdapterError:
        pass
    assert c.stopped is None or c.stopped.get("code") != GS.REDIRECT_OBSERVED


def test_a_killed_process_is_a_redirect_stop_even_with_one_counted_hop():
    b = NT.Budget(10)
    c = client(HopRunner(1, True, ok([])), b)  # killed by the deadline or the size limit: no response is trusted
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.message_code == GS.REDIRECT_OBSERVED and c.stopped["code"] == GS.REDIRECT_OBSERVED and b.used == 1


def test_popen_runner_kills_exactly_when_the_second_request_line_appears():
    p = FakeProc(b"", DEBUG_TWO)  # two request lines and no third one
    run = GS.PopenRunner(popen=FakePopen(p))
    run(["gh", "api", "--method", "GET", "-i", TAGS])
    assert p.killed and run.killed and run.hops == 2
    p1 = FakeProc(head(200) + b"[]", DEBUG_ONE)
    run1 = GS.PopenRunner(popen=FakePopen(p1))
    run1(["gh", "api", "--method", "GET", "-i", TAGS])
    assert not p1.killed and not run1.killed and run1.hops == 1


def test_only_lines_that_start_with_request_to_are_hops():
    p = FakeProc(head(200) + b"[]", b"> X * Request to y\n  * Request to z\n* Request to https://h/a\nbody * Request to z\n")
    run = GS.PopenRunner(popen=FakePopen(p))
    run(["gh", "api"])
    assert run.hops == 1 and not run.killed


# ----------------------------------------------------------------------------------------------------- stop is final
def test_get_after_a_stop_does_not_call_the_gate_or_take_budget():
    seen, b = [], NT.Budget(10)
    c = client(Runner((1, head(429), b"gh: slow (HTTP 429)")), b, permit=lambda ep: seen.append(ep) or True)
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.kind == "ACCESS_RESTRICTED" and seen == [TAGS] and b.used == 1 and len(c.requests) == 1


def test_check_budget_alone_refuses_after_a_stop_even_with_budget_left():
    c = client(Runner((1, head(403), b"gh: no (HTTP 403)")))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert c.budget_remaining() >= GS.RESERVE_PER_INVOCATION
    with pytest.raises(A.AdapterError) as e:
        c.check_budget(TAGS)
    assert e.value.kind == "ACCESS_RESTRICTED" and e.value.message_code == "STOPPED_AFTER_HTTP_403"


def test_the_stop_detail_keeps_the_endpoint():
    c = client(Runner((1, head(403, {"Retry-After": "7"}), b"gh: no (HTTP 403)")))
    with pytest.raises(A.AdapterError):
        c.get(TAGS)
    assert c.stop_detail["url"] == TAGS and c.stop_detail["retry_after"] == "7"


# ----------------------------------------------------------------------------------------------------- request headers (GhApiClient)
@pytest.mark.parametrize("hdrs", [{"If-None-Match": 5}, {5: '"a"'}, {"If-None-Match": None}, {"If-None-Match": b'"a"'}, {"If-None-Match": ['"a"']}])
def test_ghapiclient_refuses_non_string_header_names_and_values(hdrs):
    r = Runner()
    with pytest.raises(A.AdapterError) as e:
        A.GhApiClient(runner=r, include_headers=True).get(TAGS, hdrs)
    assert e.value.kind == "CLIENT_REFUSED" and r.calls == []


def test_ghapiclient_accepts_if_modified_since_case_insensitively():
    r = Runner((0, head(200) + b"[]", b""))
    A.GhApiClient(runner=r, include_headers=True).get(TAGS, {"if-modified-since": "Wed, 21 Oct 2015 07:28:00 GMT"})
    assert r.calls[0][-3:] == ["-H", "if-modified-since: Wed, 21 Oct 2015 07:28:00 GMT", TAGS]


@pytest.mark.parametrize("ep", ["http/x", "https/x", "httpbin/get"])
def test_ghapiclient_refuses_an_endpoint_starting_with_http(ep):
    r = Runner()
    with pytest.raises(A.AdapterError) as e:
        A.GhApiClient(runner=r).get(ep)
    assert e.value.kind == "CLIENT_REFUSED" and r.calls == []


# ----------------------------------------------------------------------------------------------------- endpoint restriction takes no budget
@pytest.mark.parametrize("ep", ["repos/o/r/contents/../../x", "repos/o/r/contents/a/../b", "repos/o/r/graphql/tags", "repos/o/r/contents/GraphQL",
                                "orgs/o/r/tags", "user/o/r/releases", "users/o/r/tags", "/repos/o/r/tags", "https://api.github.com/repos/o/r/tags",
                                "repos/o/r/tags?a=b c", "repos/o/r/tags?a=%0a", "repos/o/r/tags?a=b;c", "repos/o/r/tags?a=b#c", "repos/o/r/tags?a=b?c", "repos/o/r/tags?a=(1)"])
def test_the_client_refuses_before_taking_budget_or_starting_a_process(ep):
    r, b = Runner(), NT.Budget(10)
    c = client(r, b)
    with pytest.raises(A.AdapterError) as e:
        c.get(ep)
    assert e.value.kind == "CLIENT_REFUSED" and r.calls == [] and b.used == 0 and c.requests == []


def test_the_allowed_list_ignores_the_query_on_both_sides():
    r = Runner(ok([]), ok([]))
    c = client(r, endpoints=[TAGS + "?per_page=5"])
    assert c.allowed == frozenset([TAGS])
    c.get(TAGS)
    c.get(TAGS + "?per_page=100&page=2")
    with pytest.raises(A.AdapterError):
        c.get(REL + "?per_page=5")
    assert len(r.calls) == 2


def test_a_falsy_permit_without_a_code_is_refused_with_the_default_code():
    c = client(Runner(), permit=lambda ep: None)
    with pytest.raises(A.AdapterError) as e:
        c.get(TAGS)
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED" and e.value.message_code == "PERMISSION_DENIED"


# ----------------------------------------------------------------------------------------------------- minimization
def _f(path, content="aGk="):
    return {"name": path.rsplit("/", 1)[-1], "path": path, "sha": "s", "size": 2, "type": "file", "encoding": "base64", "html_url": "https://h", "content": content}


def test_listing_entries_never_carry_content_even_for_changelog_and_readme():
    out = json.loads(client(Runner(ok([_f("CHANGELOG.md"), _f("README.md")]))).get("repos/o/r/contents/docs").body)
    assert all("content" not in x and "encoding" not in x for x in out) and [x["path"] for x in out] == ["CHANGELOG.md", "README.md"]


@pytest.mark.parametrize("path", ["package.json", "docs/CHANGELOG.md.bak", "docs/readme.md", "src/index.js", "NOTES.md"])
def test_content_is_kept_only_for_the_two_named_files(path):
    out = json.loads(client(Runner(ok(_f(path)))).get("repos/o/r/contents/" + path).body)
    assert "content" not in out and "encoding" not in out


def test_content_is_kept_for_changelog_and_readme_in_subdirectories_by_file_name():
    out = json.loads(client(Runner(ok(_f("docs/README.md")))).get("repos/o/r/contents/docs/README.md").body)
    assert out["content"] == "aGk=" and out["encoding"] == "base64"


@pytest.mark.parametrize("ep", ["repos/o/r/tags", "repos/o/r/releases"])
def test_minimize_refuses_a_non_list_and_a_list_of_non_objects(ep):
    for bad in ({"a": 1}, [1, 2], ["x"], "text", None):
        with pytest.raises(A.AdapterError) as e:
            GS.minimize(ep, json.dumps(bad).encode())
        assert e.value.kind == "PARSE_ERROR"


def test_minimize_refuses_scalar_contents_and_unknown_kinds_and_never_passes_data_on():
    for bad in ("text", 5, None, [1], ["x"]):
        with pytest.raises(A.AdapterError) as e:
            GS.minimize("repos/o/r/contents/a.md", json.dumps(bad).encode())
        assert e.value.message_code == "UNEXPECTED_SHAPE"
    with pytest.raises(A.AdapterError) as e:
        GS.minimize("repos/o/r/issues", b'[{"title": "SECRET"}]')
    assert e.value.message_code == "UNKNOWN_SHAPE"
    with pytest.raises(A.AdapterError) as e:
        GS.minimize("repos/o", b"[]")
    assert e.value.message_code == "UNKNOWN_SHAPE"


# ----------------------------------------------------------------------------------------------------- ETag and 304
@pytest.mark.parametrize("bad", ['"a\nb"', '"a b"', '"a\tb"', '"a\rb"', '"' + "x" * 101 + '"', '""', "abc", '"abc', 'w/"abc"', '"a\x7fb"', '"a\x00b"'])
def test_an_etag_with_a_control_character_space_or_bad_length_is_never_loaded_or_stored(bad):
    r = Runner(ok([]))
    c = client(r, etags={TAGS: bad})
    assert c.etags == {}
    c.get(TAGS)
    assert "-H" not in r.calls[0]


@pytest.mark.parametrize("good", ['"abc"', 'W/"abc"', '"' + "x" * 100 + '"'])
def test_a_valid_etag_is_loaded(good):
    assert client(Runner(), etags={TAGS: good}).etags == {TAGS: good}


def test_a_304_never_returns_a_body():
    c = client(Runner((0, head(304, {"ETag": '"a"'}) + b"UNEXPECTED BODY", b"")), etags={TAGS: '"a"'})
    r = c.get(TAGS)
    assert r.status == 304 and r.body == b"" and c.unchanged == [TAGS]


def test_a_200_stores_the_etag_for_that_endpoint_only():
    c = client(Runner(ok([], {"ETag": '"t1"'}), ok([], {"ETag": '"r1"'})))
    c.get(TAGS)
    c.get(REL)
    assert c.etags == {TAGS: '"t1"', REL: '"r1"'}


def test_the_transport_client_exposes_the_etags_of_the_gh_client():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    b = NT.Budget(10)
    gh = GS.GitHubSourceClient(b, Runner(), endpoints=[TAGS], etags={TAGS: '"e"'})
    tc = KC.TransportClient(reg, ["gh"], b, NOW, github=gh)
    assert tc.etags == {TAGS: '"e"'} and tc.etags is gh.etags


class _Spy:
    def __init__(self):
        self.etags = []

    def __call__(self, registry, scope, budget, now, runner, etags):
        self.etags.append(dict(etags))
        return None


def _saved_etags_state(root):
    ids = KC._net_ids(root)
    r, st, used = NS.open_run(root, ids[0], ids[1], 10, NOW)
    c = GS.GitHubSourceClient(NT.Budget(10, used), Runner(ok([], {"ETag": '"saved"'})), endpoints=[TAGS])
    c.get(TAGS)
    NS.close_run(r, st, c, NOW)
    assert KRS.load(r)["source_etags"] == {TAGS: '"saved"'}


def test_plan_client_loads_the_saved_etags_into_the_gh_client(tmp_path, monkeypatch):
    root = str(tmp_path / "kiro-state")
    _saved_etags_state(root)
    spy = _Spy()
    monkeypatch.setattr(KC, "make_github_client", spy)
    from adp.registry import Registry
    KC.plan_client(argparse.Namespace(state_root=root, request_budget=None), Registry.load(), NOW, use_gh=True, gh_runner=Runner())
    assert spy.etags == [{TAGS: '"saved"'}]


def test_run_loads_the_saved_etags_into_the_gh_client(tmp_path, monkeypatch):
    from test_adp_wp8a_realpath import ApiOpener, world
    root = str(tmp_path / "kiro-state")
    _saved_etags_state(root)
    w, plan = world(tmp_path)
    p = str(tmp_path / "plan.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=root, scheduled_definition=DEFN, mode="DRY_RUN", open_pr_branch=[], out=str(tmp_path / "out"))
    spy = _Spy()
    monkeypatch.setattr(KC, "make_github_client", spy)
    KC.run(a, cli._run_targets_verify, w.reg, NOW, None, w.loader, ApiOpener(w), use_gh=True, gh_runner=Runner())
    assert spy.etags and all(e == {TAGS: '"saved"'} for e in spy.etags)


def test_etags_of_ignores_malformed_saved_values():
    assert NS.etags_of({"source_etags": {TAGS: '"a"', 5: '"b"', REL: 7}}) == {TAGS: '"a"'}
    assert NS.etags_of({"source_etags": ["x"]}) == {} and NS.etags_of(None) == {} and NS.etags_of({}) == {}


# ----------------------------------------------------------------------------------------------------- routing
def test_an_endpoint_nobody_serves_is_refused_by_name():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    b = NT.Budget(10)
    r = Runner()
    tc = KC.TransportClient(reg, ["gh"], b, NOW, github=GS.GitHubSourceClient(b, r, endpoints=[TAGS]))
    with pytest.raises(A.AdapterError) as e:
        tc.get(REL)
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED" and e.value.message_code == "NO_TRANSPORT_FOR_ENDPOINT" and r.calls == [] and b.used == 0


def test_a_non_gh_endpoint_is_served_by_the_net_transport_callable_not_a_get_method():
    reg = Reg({"gh": {"method": "GITHUB_API", "endpoints": [TAGS]}})
    seen = []

    class OnlyCall:
        def __call__(self, url, headers=None):
            seen.append(url)
            return "via-call"
    tc = KC.TransportClient(reg, ["gh"], NT.Budget(10), NOW, opener=lambda *a: (200, {}, b"[]"))
    tc._route[TAGS] = OnlyCall()
    assert tc.get(TAGS) == "via-call" and seen == [TAGS]


# ----------------------------------------------------------------------------------------------------- Pilot 1 gh recorder
ENDPOINT = "repos/kirodotdev/KiroCrew/tags"


class _Inner:
    def __init__(self, reply, hops=None, killed=None):
        self.reply, self.calls = reply, 0
        if hops is not None:
            self.hops = hops
        if killed is not None:
            self.killed = killed

    def __call__(self, args):
        self.calls += 1
        return self.reply


def _gh(tmp_path, inner):
    rec = P.Recorder(None, str(tmp_path))
    return P.GhRecorder(inner, rec), rec


def _call(g):
    return g(["gh", "api", "--method", "GET", "-i", ENDPOINT])


def test_gh_recorder_stops_on_observed_hops_a_kill_or_a_visible_3xx(tmp_path):
    ok200 = (0, head(200) + b"[]", b"")
    for inner in (_Inner(ok200, hops=2, killed=False), _Inner(ok200, hops=1, killed=True), _Inner((0, head(302, {"Location": "https://x.invalid/"}), b"")),
                  _Inner((0, head(300), b"")), _Inner((0, head(399), b""))):
        g, rec = _gh(tmp_path, inner)
        _call(g)
        assert rec.stop == "REDIRECT_OBSERVED", inner.reply[1][:20]
        _call(g)
        assert inner.calls == 1  # after a stop the inner runner is never called again


def test_gh_recorder_does_not_stop_on_one_hop_200_or_304(tmp_path):
    for reply in ((0, head(200) + b"[]", b""), (0, head(304, {"ETag": '"a"'}), b"")):
        g, rec = _gh(tmp_path, _Inner(reply, hops=1, killed=False))
        assert _call(g) == reply and rec.stop is None


def test_gh_recorder_stops_when_gh_returns_no_http_status(tmp_path):
    for reply in ((1, b"", b"Get https://x: EOF"), (0, b"", b""), (0, b"not http", b"")):
        g, rec = _gh(tmp_path, _Inner(reply))
        assert _call(g) == (1, b"", b"pilot stop") and rec.stop == "TRANSPORT_FAILURE"
        _call(g)
        assert g.inner.calls == 1


def test_gh_recorder_takes_the_status_from_the_error_line_when_gh_failed(tmp_path):
    g, rec = _gh(tmp_path, _Inner((1, b"", b"gh: nope (HTTP 403)")))
    _call(g)
    assert rec.stop == "HTTP_403"


def test_the_state_check_refuses_a_non_200_and_a_runner_failure():
    for reply in ((0, head(304), b""), (1, head(403) + b"{}", b"gh: x (HTTP 403)"), (1, b"", b"boom")):
        with pytest.raises(P.PilotRefused) as e:
            P._state_check(Runner(reply))
        assert e.value.code == "STATE_CHECK_FAILED"
    body = json.dumps({"resources": {"core": {"limit": 60, "remaining": 59, "reset": 1790000000, "extra": "x"}}}).encode()
    s = P._state_check(Runner((0, head(200) + body, b"")))
    assert s["core"] == {"limit": 60, "remaining": 59, "reset": 1790000000} and s["counted_against_source_budget"] is False

