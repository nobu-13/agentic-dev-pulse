"""WP8-A final integration, review round 2: the transport safeguards on the path production really uses.

`kiro-run` (adp.kiro_cli.run) builds its GitHub client from `net_transport.NetTransport` (adp.kiro_cli.TransportClient). The only synthetic parts are the
opener (no socket, no DNS, no `gh`) and the Agent invocation. Also covered: the generic `deliver --package kiro` guard, the contents/tags|releases
ordering of the metadata reducer and the TLS handshake under the total deadline."""
import argparse
import json
import os
import ssl
import time

import pytest
from adp import adapters as A
from adp import cli
from adp import delivery as D
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp import permission_gate as PG
from adp.registry import Registry
from adp.util import read_json, write_json
from adp_helpers import NOW, all_kiro_disabled_registry
from kiro_flow_fx import DEFN, World, uid_of
from test_adp_kiro_generation import analyse, first
from test_adp_wp8a_netfinal import Clock, Ctx, FakeSock, URL, http_ok, opener_for
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

API = "https://api.github.com/"
JSON_H = {"content-type": "application/json"}


class ApiOpener:
    """An opener over the world's FakeClient routes. `script` maps call number (1 based) to a replacement (status, headers, body)."""

    def __init__(self, world, script=None):
        self.client, self.script, self.calls = world.client, dict(script or {}), []

    def __call__(self, method, url, headers, timeout, max_bytes):
        self.calls.append(url)
        n = len(self.calls)
        if n in self.script:
            return self.script[n]
        assert url.startswith(API) and method == "GET", url
        r = self.client.get(url[len(API):])
        return r.status, dict(JSON_H), r.body


def run_real(tmp, world, plan, opener, *, name="out", state_root=None, budget=None, mode="DRY_RUN", registry=None, now=NOW):
    p = os.path.join(str(tmp), name + "-plan.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=state_root or os.path.join(str(tmp), "kiro-state"), scheduled_definition=DEFN, mode=mode, open_pr_branch=[],
                           out=os.path.join(str(tmp), name))
    if budget is not None:
        a.request_budget = budget
    rc = KC.run(a, cli._run_targets_verify, registry or world.reg, now, None, world.loader, opener)  # client None: the real path
    rp = os.path.join(a.out, "kiro-run.json")
    return rc, (read_json(rp) if os.path.isfile(rp) else None), a


@pytest.fixture
def no_gh(monkeypatch):
    """The `gh` subprocess client is not the real path any more: constructing it fails the test."""
    def boom(*a, **k):
        raise AssertionError("GhApiClient used on the kiro-run path")
    monkeypatch.setattr(A.GhApiClient, "__init__", boom)


ACQUIRE_STAGES = (PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE, "ACQUIRE")  # the transport also needs the ACQUIRE permission per request


def world(tmp, n=1):
    w = World(tmp, versions=("1.2.0", "1.1.0", "1.0.0")[:n], stages=ACQUIRE_STAGES)
    return w, w.plan()


# ------------------------------------------------------------------------------------------------ 1. the real path runs through the transport

def test_kiro_run_collects_through_the_transport_and_reports_measured_requests(tmp_path, no_gh):
    w, plan = world(tmp_path)
    op = ApiOpener(w)
    rc, rep, a = run_real(tmp_path, w, plan, op)
    assert rc == 0 and rep["analyses"] == [uid_of("1.2.0")] and op.calls and all(u.startswith(API + "repos/kirodotdev/KiroCrew/") for u in op.calls)
    assert rep["requests_in_bundle_stage"] == len(op.calls)
    assert rep["report"]["API_REQUESTS"] == KC.NOT_MEASURED  # never a partial number as the total: the plan step ran in another process
    st = KRS.load(a.state_root)  # the count is kept in the existing Kiro run state
    assert st["requests_total"] == len(op.calls) and st["status"] == "IN_PROGRESS" and st["block"] is None


def test_an_injected_client_is_not_a_measured_transport_and_reports_not_measured(tmp_path):
    w, plan = world(tmp_path)
    p = os.path.join(str(tmp_path), "p.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=os.path.join(str(tmp_path), "kiro-state"), scheduled_definition=DEFN, mode="DRY_RUN", open_pr_branch=[],
                           out=os.path.join(str(tmp_path), "o"))
    assert KC.run(a, cli._run_targets_verify, w.reg, NOW, w.client, w.loader) == 0
    assert read_json(os.path.join(a.out, "kiro-run.json"))["report"]["API_REQUESTS"] == KC.NOT_MEASURED and not os.path.exists(a.state_root)


def test_the_shipped_state_refuses_before_any_request_on_the_real_path(tmp_path, no_gh):
    w, plan = world(tmp_path)
    op = ApiOpener(w)
    rc, rep, a = run_real(tmp_path, w, plan, op, registry=all_kiro_disabled_registry(NOW))  # every Kiro source disabled (the state before the owner enabled the two Crew sources, in memory)
    assert rc == 1 and op.calls == [] and rep["analyses"] == [] and KC.PERMISSION_REFUSED in rep["stop_codes"] and rep["report"]["API_REQUESTS"] == KC.NOT_MEASURED
    rc, rep, a = run_real(tmp_path, w, plan, op, registry=all_kiro_disabled_registry(NOW), mode="EXECUTE", name="ex")
    assert rc == 2 and op.calls == [] and not os.path.exists(a.state_root)  # EXECUTE stays refused


def test_release_body_never_reaches_the_adapters_on_the_real_path(tmp_path, no_gh):
    w, plan = world(tmp_path)
    seen = []
    orig = A.GitHubAdapter.fetch

    def spy(self, source):
        res = orig(self, source)
        seen.append(json.dumps([c.__dict__ for c in res.candidates], default=str))
        return res

    A.GitHubAdapter.fetch = spy
    try:
        rc, rep, a = run_real(tmp_path, w, plan, ApiOpener(w))
    finally:
        A.GitHubAdapter.fetch = orig
    assert rc == 0 and seen and not any("SECRET BODY TEXT" in s for s in seen)


# ------------------------------------------------------------------------------------------------ 2. cumulative budget, checked before each request

def test_budget_is_checked_before_each_request_and_a_request_over_it_is_never_made(tmp_path, no_gh):
    w, plan = world(tmp_path)
    op = ApiOpener(w)
    rc, rep, a = run_real(tmp_path, w, plan, op, budget=1)
    assert rc == 1 and len(op.calls) == 1 and KC.BUNDLE_FAILED in rep["stop_codes"]
    assert KRS.load(a.state_root)["requests_total"] == 1 and rep["requests_in_bundle_stage"] == 1 and rep["report"]["API_REQUESTS"] == KC.NOT_MEASURED


def test_the_budget_is_cumulative_over_restarts(tmp_path, no_gh):
    w, plan = world(tmp_path)
    op = ApiOpener(w)
    sr = os.path.join(str(tmp_path), "kiro-state")
    run_real(tmp_path, w, plan, op, budget=1, state_root=sr, name="r1")
    assert len(op.calls) == 1
    rc, rep, a = run_real(tmp_path, w, plan, op, budget=1, state_root=sr, name="r2")  # a new process only has the state file
    assert rc == 1 and len(op.calls) == 1 and KRS.load(sr)["requests_total"] == 1  # nothing was requested: the budget is spent
    # the Run budget is stored once: a later process cannot expand it (WP8-A collection first, Track E), so the spent budget stays spent
    rc, rep, a = run_real(tmp_path, w, plan, op, budget=100, state_root=sr, name="r3")
    assert rc == 2 and len(op.calls) == 1 and KRS.load(sr)["requests_total"] == 1 and KRS.load(sr)["request_budget"] == 1
    # a Run that starts with the larger budget gets exactly that budget
    sr2 = os.path.join(str(tmp_path), "kiro-state-2")
    rc, rep, a = run_real(tmp_path, w, plan, op, budget=100, state_root=sr2, name="r4")
    assert rc == 0 and len(op.calls) > 1 and KRS.load(sr2)["requests_total"] == len(op.calls) - 1 and KRS.load(sr2)["request_budget"] == 100


def test_a_negative_budget_is_refused(tmp_path, no_gh):
    w, plan = world(tmp_path)
    op = ApiOpener(w)
    rc, rep, a = run_real(tmp_path, w, plan, op, budget=-1)
    assert rc == 2 and op.calls == []


def test_the_transport_client_stops_before_the_opener_when_the_budget_is_spent(tmp_path):
    w = World(tmp_path, stages=ACQUIRE_STAGES)
    op = ApiOpener(w)
    c = KC.TransportClient(w.reg, KC.scope_source_ids({}, w.reg), NT.Budget(1, 1), NOW, op)
    with pytest.raises(A.AdapterError) as e:
        c.check_budget("repos/kirodotdev/KiroCrew/tags")
    assert e.value.message_code == "REQUEST_BUDGET_EXHAUSTED"
    with pytest.raises(A.AdapterError):
        c.get("repos/kirodotdev/KiroCrew/tags")
    assert op.calls == []


def test_after_a_stop_no_other_source_of_the_transport_client_sends_a_request(tmp_path):
    w = World(tmp_path, stages=ACQUIRE_STAGES)
    op = ApiOpener(w, {1: (429, {"retry-after": "5"}, b"")})
    c = KC.TransportClient(w.reg, KC.scope_source_ids({}, w.reg), NT.Budget(50), NOW, op)
    with pytest.raises(A.AdapterError) as e:
        c.get("repos/kirodotdev/KiroCrew/tags")
    assert e.value.kind == "ACCESS_RESTRICTED" and c.stopped["status"] == 429
    for ep in ("repos/kirodotdev/KiroCrew/releases", "repos/kirodotdev/KiroCrew/contents/CHANGELOG.md", "repos/kirodotdev/KiroCrew/tags"):
        with pytest.raises(A.AdapterError) as e:
            c.get(ep)
        assert e.value.kind == "ACCESS_RESTRICTED"
    assert len(op.calls) == 1  # a different source (and so a different NetTransport) is stopped as well


# ------------------------------------------------------------------------------------------------ 3. 403/429 stop, Retry-After, restart, no retry

@pytest.mark.parametrize("status", [403, 429])
def test_a_403_or_429_on_the_real_path_is_persisted_and_refuses_the_next_run(tmp_path, no_gh, status):
    w, plan = world(tmp_path)
    op = ApiOpener(w, {1: (status, {"retry-after": "3600"}, b"")})
    before = time.time()
    rc, rep, a = run_real(tmp_path, w, plan, op)
    assert rc == 1 and len(op.calls) == 1  # no automatic retry
    assert KC.ACCESS_RESTRICTED in rep["stop_codes"] and rep["report"]["OUTCOME"] == "FAILED (COLLECTION_FAILED)" and rep["analyses"] == []
    assert rep["access_stop"]["status"] == status and rep["access_stop"]["retry_after"] == "3600"
    st = KRS.load(a.state_root)
    assert st["status"] == "BLOCKED_ACCESS" and st["block"]["status"] == status and st["block"]["retry_after"] == "3600"
    assert st["block"]["resume_at_epoch"] >= int(before) + 3600 and st["requests_total"] == 1
    # restart: only the files remain. The saved stop refuses before the plan is read and nothing is requested.
    op2 = ApiOpener(w)
    rc, rep2, a2 = run_real(tmp_path, w, plan, op2, name="again", now=NOW)
    assert rc == 1 and op2.calls == [] and rep2["reason"] == KC.ACCESS_RESTRICTED and rep2["access_stop"]["resume_at_epoch"] == st["block"]["resume_at_epoch"]
    assert rep2["report"]["OUTCOME"] == "FAILED (COLLECTION_FAILED)"
    # a later run, even after Retry-After, stays refused until the human acknowledgement; the stop is not cleared by time
    from datetime import timedelta
    rc, _, _ = run_real(tmp_path, w, plan, op2, name="later", now=NOW + timedelta(days=3))
    assert rc == 1 and op2.calls == []


def test_the_stop_is_cleared_only_by_the_existing_acknowledgement(tmp_path, no_gh):
    from datetime import timedelta
    from adp import kiro_backfill as KB
    w, plan = world(tmp_path)
    run_real(tmp_path, w, plan, ApiOpener(w, {1: (429, {"retry-after": "60"}, b"")}))
    sr = os.path.join(str(tmp_path), "kiro-state")
    KB.acknowledge_block(sr, "someone", NOW + timedelta(days=2))
    op = ApiOpener(w)
    rc, rep, a = run_real(tmp_path, w, plan, op, name="after", state_root=sr, now=NOW + timedelta(days=2))
    assert rc == 0 and op.calls and KRS.load(sr)["requests_total"] == 1 + len(op.calls)  # the earlier request still counts
    st = KRS.load(sr)
    assert st["block"] is None and st["block_history"][-1]["resumed_at"] and st["status"] == "IN_PROGRESS"
    # the resume happens once: a later INTERRUPTED state (another cause) is not resumed by the old acknowledgement
    st["status"] = "INTERRUPTED"
    KRS.save(KRS.check_root(sr), st, NOW)
    assert NS.resume_after_acknowledgement(KRS.check_root(sr), NOW) is False


def test_a_foreign_saved_state_is_not_reused_with_other_ids_by_accident(tmp_path, no_gh):
    w, plan = world(tmp_path)
    sr = os.path.join(str(tmp_path), "kiro-state")
    root, st, _ = NS.open_run(sr, "some-source", "some-budget", 5, NOW)
    NS.close_run(root, st, type("T", (), {"budget": NT.Budget(5, 2), "stopped": None, "stop_detail": None})(), NOW)
    rc, rep, a = run_real(tmp_path, w, plan, ApiOpener(w), state_root=sr)
    assert rc == 0 and KRS.load(sr)["source_id"] == "some-source"  # the ids of the saved state are kept; the count continues at 2
    assert KRS.load(sr)["requests_total"] > 2


# ------------------------------------------------------------------------------------------------ 4. the generic deliver command and the Kiro contract

def _deliver_args(out, plan=None, *extra):
    argv = ["deliver", "--package", "kiro", "--out", str(out), "--repo", "nobu-13/agentic-dev-pulse"] + list(extra)
    if plan:
        argv += ["--state-keys-plan", str(plan)]
    return argv


@pytest.fixture
def no_remote(monkeypatch):
    """Anything after the guard (remote state read, remote object) fails the test: the guard must refuse first."""
    def boom(*a, **k):
        raise AssertionError("the delivery command went past the Kiro guard")
    monkeypatch.setattr(cli.RS, "load_remote_state", boom)
    monkeypatch.setattr(cli.D, "GhApiRemote", boom)


def test_generic_deliver_refuses_kiro_without_the_publish_permission(tmp_path, capsys, no_remote):
    # shipped registry: every Kiro source disabled, no PUBLISH permission anywhere
    for extra in ((), ("--expect-dual",), ("--expect-dual", "--execute")):
        assert cli.main(_deliver_args(tmp_path, tmp_path / "plan.json", *extra)) == 2
        assert "KIRO_DELIVERY_CONTRACT" in capsys.readouterr().err


def test_generic_deliver_refuses_a_kiro_source_that_lacks_publish(tmp_path, monkeypatch, capsys, no_remote):
    from kiro_flow_fx import synthetic_kiro_registry
    reg = synthetic_kiro_registry(stages=(PG.STAGE_PROCESS,))  # enabled, PROCESS only
    monkeypatch.setattr(cli.Registry, "load", staticmethod(lambda now=None: reg))
    assert cli.main(_deliver_args(tmp_path, tmp_path / "plan.json", "--expect-dual")) == 2
    err = capsys.readouterr().err
    assert "KIRO_DELIVERY_CONTRACT" in err and "PUBLISH_" in err


def test_generic_deliver_requires_the_kiro_plan_dual_evidence_and_a_bound_run_directory(tmp_path, monkeypatch, capsys, no_remote):
    from kiro_flow_fx import synthetic_kiro_registry
    reg = synthetic_kiro_registry()  # PUBLISH permitted
    monkeypatch.setattr(cli.Registry, "load", staticmethod(lambda now=None: reg))
    out = tmp_path / "run"
    out.mkdir()

    def refused(argv, code):
        assert cli.main(argv) == 2
        assert code in capsys.readouterr().err

    refused(_deliver_args(out, None, "--expect-dual"), "KIRO_PLAN_REQUIRED")
    refused(_deliver_args(out, tmp_path / "plan.json"), "EXPECT_DUAL_REQUIRED")
    refused(_deliver_args(out, tmp_path / "missing.json", "--expect-dual"), "KIRO_PLAN_INVALID")
    write_json(tmp_path / "aidlc-plan.json", {"package": "aidlc", "candidates": []})
    refused(_deliver_args(out, tmp_path / "aidlc-plan.json", "--expect-dual"), "KIRO_PLAN_INVALID")
    write_json(tmp_path / "plan.json", {"package": "kiro", "candidates": []})
    refused(_deliver_args(out, tmp_path / "plan.json", "--expect-dual"), "RUN_DIR_UNREADABLE")
    refused(_deliver_args(out, tmp_path / "plan.json", "--expect-dual", "--execute", "--local-enable"), "LOCAL_ENABLE_NOT_ALLOWED_FOR_EXECUTE")


def test_generic_deliver_refuses_an_old_analysis_under_a_newer_plan_and_accepts_the_bound_one(tmp_path, monkeypatch):
    from adp import kiro_pipeline as KP
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-1")
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    now = NOW
    kplan = read_json(os.path.join(a.out, "kiro-plan.json"))
    ns = argparse.Namespace(out=d, execute=False, local_enable=False, expect_dual=True, state_keys_plan=os.path.join(a.out, "kiro-plan.json"))
    assert KC.deliver_guard(ns, w.reg, now) == []
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-2")  # the analysis is now older than the prompt generation
    assert any(x.startswith("ANALYSIS_PROMPT_GENERATION_STALE") for x in KC.deliver_guard(ns, w.reg, now))
    write_json(os.path.join(str(tmp_path), "other-plan.json"), dict(kplan, candidates=[]))
    ns.state_keys_plan = os.path.join(str(tmp_path), "other-plan.json")
    assert any(x.startswith("NOT_IN_PLAN") for x in KC.deliver_guard(ns, w.reg, now))


def test_the_non_kiro_deliver_command_is_untouched_by_the_guard(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(KC, "deliver_guard", lambda *a, **k: calls.append(1) or ["X"])
    with pytest.raises(Exception):
        cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", "o/r"])  # fails later (no gh, no records); never at the Kiro guard
    assert calls == []


# ------------------------------------------------------------------------------------------------ 5. metadata reducer ordering

@pytest.mark.parametrize("name", ["tags", "releases"])
def test_a_contents_file_named_tags_or_releases_is_reduced_as_a_file(name):
    body = json.dumps({"name": name, "path": "docs/" + name, "sha": "a" * 40, "size": 3, "type": "file", "encoding": "base64", "content": "YWJj",
                       "download_url": "https://x", "_links": {"self": "x"}}).encode()
    out = json.loads(NT._github_metadata("/repos/o/r/contents/docs/" + name, body))
    assert out == {"name": name, "path": "docs/" + name, "sha": "a" * 40, "size": 3, "type": "file", "encoding": "base64", "content": "YWJj"}


@pytest.mark.parametrize("name", ["tags", "releases"])
def test_a_contents_directory_named_tags_or_releases_is_reduced_without_file_content(name):
    body = json.dumps([{"name": "a.md", "path": "%s/a.md" % name, "sha": "b" * 40, "size": 1, "type": "file", "content": "SECRET", "git_url": "g"}]).encode()
    out = json.loads(NT._github_metadata("/repos/o/r/contents/" + name, body))
    assert out == [{"name": "a.md", "path": "%s/a.md" % name, "sha": "b" * 40, "size": 1, "type": "file"}]


def test_real_tag_and_release_lists_are_still_reduced_and_a_repo_named_contents_is_not_a_contents_path():
    assert NT._body_kind("/repos/o/r/tags") == "tags" and NT._body_kind("/repos/o/r/releases") == "releases"
    assert NT._body_kind("/repos/o/r/contents/x/releases") == "contents" and NT._body_kind("repos/o/r/contents/tags") == "contents"
    assert NT._body_kind("/repos/o/contents/tags") == "tags"  # a repository called "contents"
    out = json.loads(NT._github_metadata("/repos/o/contents/releases", json.dumps([{"tag_name": "v1", "body": "SECRET", "assets": [1]}]).encode()))
    assert out == [{"tag_name": "v1"}]


@pytest.mark.parametrize("path", ["/repos/o/r/releases/latest", "/repos/o/r/issues", "/user", "/repos/o/r/contents"])
def test_an_unknown_api_github_shape_is_refused_not_passed_on(path):
    with pytest.raises(NT.NetError) as e:
        NT._github_metadata(path, json.dumps({"body": "SECRET RELEASE BODY"}).encode())
    assert e.value.code == "RESPONSE_INVALID"


# ------------------------------------------------------------------------------------------------ 6. TLS handshake under the total deadline

class SlowHandshakeSock(FakeSock):
    """A TLS socket whose handshake never finishes by itself: every attempt wants a read and one second passes."""

    def __init__(self, clock, wants, step=1.0, chunks=(), exc=ssl.SSLWantReadError):
        super().__init__(list(chunks), clock)
        self.clock_, self.wants, self.step, self.attempts, self.exc = clock, wants, step, 0, exc

    def do_handshake(self):
        self.attempts += 1
        self.clock_.t += self.step
        if self.attempts <= self.wants:
            raise self.exc()


class SlowCtx(Ctx):
    def __init__(self, sock):
        super().__init__()
        self.sock = sock

    def wrap_socket(self, sock, server_hostname=None, **kw):
        assert kw.get("do_handshake_on_connect") is False  # the opener drives the handshake itself
        self.wrapped.append(server_hostname)
        self.sock.raw = sock
        return self.sock


def test_a_slow_drip_tls_handshake_hits_the_total_deadline():
    clock = Clock()
    sock = SlowHandshakeSock(clock, wants=10 ** 6)
    waits = []
    op = NT.make_https_opener(lambda h: ["93.184.216.34"], lambda ip, port, t: sock, SlowCtx(sock), clock, 30, wait=lambda s, w, t: waits.append(t))
    with pytest.raises(TimeoutError):
        op("GET", URL, {}, 10, 1000)
    assert clock.t <= 32 and sock.attempts <= 31 and sock.closed  # stopped at the deadline, not after a million attempts; the socket is closed
    assert all(0 < t <= 10 for t in waits)  # each wait is also bounded by the per-operation timeout


def test_a_handshake_that_keeps_wanting_to_write_hits_the_total_deadline_too():
    clock = Clock()
    sock = SlowHandshakeSock(clock, wants=10 ** 6, exc=ssl.SSLWantWriteError)
    waits = []
    op = NT.make_https_opener(lambda h: ["93.184.216.34"], lambda ip, port, t: sock, SlowCtx(sock), clock, 30, wait=lambda s, w, t: waits.append((w, t)))
    with pytest.raises(TimeoutError):
        op("GET", URL, {}, 10, 1000)
    assert clock.t <= 32 and waits and all(w is True and 0 < t <= 10 for w, t in waits)


def test_a_handshake_that_completes_within_the_deadline_continues_with_the_request():
    clock = Clock()
    sock = SlowHandshakeSock(clock, wants=3, chunks=[http_ok(b'{"a":1}')])
    op = NT.make_https_opener(lambda h: ["93.184.216.34"], lambda ip, port, t: sock, SlowCtx(sock), clock, 30, wait=lambda s, w, t: None)
    assert op("GET", URL, {}, 10, 1000)[2] == b'{"a":1}' and sock.attempts == 4


def test_a_handshake_that_uses_the_last_second_leaves_no_time_for_the_request():
    clock = Clock()
    sock = SlowHandshakeSock(clock, wants=0, step=31.0)  # one attempt that takes longer than the whole deadline
    op = NT.make_https_opener(lambda h: ["93.184.216.34"], lambda ip, port, t: sock, SlowCtx(sock), clock, 30, wait=lambda s, w, t: None)
    with pytest.raises(TimeoutError):
        op("GET", URL, {}, 10, 1000)
    assert sock.sent == b""  # no request was sent after the deadline


# ------------------------------------------------------------------------------------------------ 6. the plan step runs through the same transport

def plan_args(tmp, name="pl", state_root=None, budget=None, repo=None):
    return argparse.Namespace(package="kiro", out=os.path.join(str(tmp), name), repo=repo, data_dir=os.path.join(str(tmp), "nodata"), local_enable=False,
                              max_pages=10, session_cap=None, scheduled_definition=None, state_root=state_root or os.path.join(str(tmp), "kiro-state"),
                              request_budget=budget)


@pytest.fixture
def plan_env(monkeypatch, tmp_path, no_gh):
    w, _ = world(tmp_path)
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: w.reg))
    monkeypatch.setattr(cli, "load_package", w.loader)
    real_plan_client = KC.plan_client

    def use(op):
        monkeypatch.setattr(NT, "https_opener", op)
        # These tests exercise the NetTransport machinery (non GitHub-REST sources keep it). The product CLI now passes use_gh=True, so the direct-HTTPS path is selected explicitly.
        monkeypatch.setattr(KC, "plan_client", lambda a, reg, now, *x, **k: real_plan_client(a, reg, now, *x, **dict(k, use_gh=False)))
    return w, use


def test_plan_collects_through_the_transport_and_counts_in_the_state(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path)
    assert cli._plan(a, NOW) == 0 and op.calls and all(u.startswith(API + "repos/kirodotdev/KiroCrew/") for u in op.calls)
    st = KRS.load(a.state_root)
    assert st["requests_total"] == len(op.calls) and st["status"] == "IN_PROGRESS" and read_json(os.path.join(a.out, "plan.json"))["package_state"]


@pytest.mark.parametrize("status", [403, 429])
def test_a_plan_403_or_429_is_persisted_and_refuses_the_next_plan_and_kiro_run(tmp_path, plan_env, status):
    w, use = plan_env
    op = ApiOpener(w, {1: (status, {"retry-after": "3600"}, b"")})
    use(op)
    a = plan_args(tmp_path)
    cli._plan(a, NOW)
    assert len(op.calls) == 1  # no automatic retry
    st = KRS.load(a.state_root)
    assert st["status"] == "BLOCKED_ACCESS" and st["block"]["status"] == status and st["block"]["retry_after"] == "3600" and st["requests_total"] == 1
    op2 = ApiOpener(w)
    use(op2)
    assert cli._plan(plan_args(tmp_path, "pl2", a.state_root), NOW) == 1 and op2.calls == []  # the next plan is refused before any request
    plan = w.plan()
    rc, rep, _ = run_real(tmp_path, w, plan, op2, state_root=a.state_root)
    assert rc == 1 and op2.calls == [] and rep["reason"] == KC.ACCESS_RESTRICTED  # and so is kiro-run


def test_the_budget_is_shared_between_plan_and_kiro_run(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=2)  # the Run budget is stored by the plan process; kiro-run runs with the same one
    cli._plan(a, NOW)
    used = len(op.calls)
    assert used == 2
    plan = w.plan()
    op2 = ApiOpener(w)
    rc, rep, _ = run_real(tmp_path, w, plan, op2, state_root=a.state_root, budget=used)  # the plan already spent the whole budget
    assert op2.calls == [] and KC.BUNDLE_FAILED in rep["stop_codes"] and KRS.load(a.state_root)["requests_total"] == used
    use(op2)
    assert cli._plan(plan_args(tmp_path, "pl3", a.state_root, budget=used), NOW) == 0 and op2.calls == []  # a plan over the budget sends nothing


def test_plan_for_kiro_requires_a_state_root_and_never_uses_gh(tmp_path, plan_env, capsys):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path)
    a.state_root = None
    assert cli._plan(a, NOW) == 2 and op.calls == [] and "--state-root is required" in capsys.readouterr().err


def test_plan_of_another_package_still_uses_the_gh_client(tmp_path, monkeypatch):
    built = []
    class Stop(Exception):
        pass
    def fake(*a, **k):
        built.append(1)
        raise Stop()
    monkeypatch.setattr(A.GhApiClient, "__init__", fake)
    a = plan_args(tmp_path)
    a.package, a.state_root = "aidlc", None
    with pytest.raises(Stop):
        cli._plan(a, NOW)
    assert built == [1]


def test_a_plan_that_cannot_save_its_request_state_fails(tmp_path, plan_env, monkeypatch):
    w, use = plan_env
    use(ApiOpener(w))
    def boom(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(KC, "_persist_net", boom)
    assert cli._plan(plan_args(tmp_path), NOW) == 2


# ------------------------------------------------------------------------------------------------ 4. review round 4: no gh reads of Kiro sources in other commands

def prep_args(tmp, name="ap", state_root="default", budget=None, repo=None):
    return ["analyze-prepare", "--package", "kiro", "--out", os.path.join(str(tmp), name), "--data-dir", os.path.join(str(tmp), "nodata")] + (
        ["--state-root", os.path.join(str(tmp), "kiro-state") if state_root == "default" else state_root] if state_root else []) + (
        ["--request-budget", str(budget)] if budget is not None else []) + (["--repo", repo] if repo else [])


def test_analyze_prepare_for_kiro_requires_a_state_root_before_any_client_or_request(tmp_path, plan_env, capsys):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    rc = cli.main(prep_args(tmp_path, state_root=None))
    assert rc == 2 and op.calls == [] and "--state-root is required" in capsys.readouterr().err and not (tmp_path / "ap").exists() and not (tmp_path / "kiro-state").exists()


def test_analyze_prepare_for_kiro_checks_the_state_root_before_the_permission_gate(tmp_path, monkeypatch, no_gh, capsys):
    monkeypatch.setattr(NT, "https_opener", lambda *a, **k: (_ for _ in ()).throw(AssertionError("request")))
    assert cli.main(prep_args(tmp_path, state_root=None)) == 2  # shipped registry (all disabled): the missing --state-root is the first refusal
    assert "--state-root is required" in capsys.readouterr().err and not (tmp_path / "ap").exists()


def test_analyze_prepare_for_kiro_without_state_root_exits_2_with_the_exact_message_before_any_gate_or_client(tmp_path, plan_env, monkeypatch, capsys):
    from adp import kiro_cli
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    def reached(*a, **k):
        raise AssertionError("the Permission Gate or the client was reached before the --state-root check")
    monkeypatch.setattr(kiro_cli, "permission_refusals", reached)
    monkeypatch.setattr(kiro_cli, "plan_client", reached)
    assert cli.main(prep_args(tmp_path, state_root=None)) == 2
    err = capsys.readouterr().err
    assert "analyze-prepare refused: --state-root is required for package kiro" in err and "PERMISSION_REFUSED" not in err and op.calls == []
    assert not (tmp_path / "ap").exists() and not (tmp_path / "kiro-state").exists()


def test_analyze_prepare_for_kiro_is_refused_while_the_sources_are_disabled(tmp_path, monkeypatch, no_gh, capsys):
    monkeypatch.setattr(NT, "https_opener", lambda *a, **k: (_ for _ in ()).throw(AssertionError("request")))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: all_kiro_disabled_registry(NOW)))  # every Kiro source disabled (in memory, as before the owner enablement)
    rc = cli.main(prep_args(tmp_path))
    err = capsys.readouterr().err
    assert rc == 1 and "PERMISSION_REFUSED" in err and "NO_KIRO_SOURCE" in err and not (tmp_path / "ap").exists() and not (tmp_path / "kiro-state").exists()


def test_analyze_prepare_for_kiro_needs_the_process_permission(tmp_path, monkeypatch, no_gh, capsys):
    w = World(tmp_path, stages=(PG.STAGE_PUBLISH, "ACQUIRE"))  # no PROCESS permission
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: w.reg))
    monkeypatch.setattr(cli, "load_package", w.loader)
    op = ApiOpener(w)
    monkeypatch.setattr(NT, "https_opener", op)
    assert cli.main(prep_args(tmp_path)) == 1 and op.calls == [] and "PERMISSION_REFUSED" in capsys.readouterr().err and not (tmp_path / "ap").exists()


def test_analyze_prepare_for_kiro_collects_through_the_metered_transport(tmp_path, plan_env, capsys):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    now_args = prep_args(tmp_path, budget=10)
    assert cli.main(now_args) == 0
    out = capsys.readouterr().out
    assert "package=kiro" in out and "selected=kiro-release-v1.2.0" in out
    assert op.calls and all(u.startswith(API + "repos/kirodotdev/KiroCrew/") for u in op.calls)
    assert read_json(os.path.join(str(tmp_path), "ap", "analysis-input", uid_of("1.2.0") + ".json"))["update_id"] == uid_of("1.2.0")
    st = KRS.load(os.path.join(str(tmp_path), "kiro-state"))
    assert st["requests_total"] == len(op.calls)  # counted in the same state as plan and kiro-run


def test_analyze_prepare_for_kiro_respects_the_cumulative_budget_and_a_persisted_stop(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w, {1: (429, {"retry-after": "3600"}, b"")})
    use(op)
    assert cli.main(prep_args(tmp_path)) != 0 and len(op.calls) == 1  # no automatic retry
    st = KRS.load(os.path.join(str(tmp_path), "kiro-state"))
    assert st["status"] == "BLOCKED_ACCESS" and st["requests_total"] == 1
    op2 = ApiOpener(w)
    use(op2)
    assert cli.main(prep_args(tmp_path, "ap2")) == 1 and op2.calls == [] and not (tmp_path / "ap2").exists()  # refused before any request
    tight = ApiOpener(w)
    use(tight)
    assert cli.main(prep_args(tmp_path, "ap3", state_root=str(tmp_path / "other"), budget=1)) != 0 and len(tight.calls) <= 1  # a spent budget sends nothing more


def test_analyze_prepare_for_kiro_never_uses_gh(tmp_path, plan_env):
    w, use = plan_env  # plan_env includes no_gh: GhApiClient construction fails the test
    use(ApiOpener(w))
    assert cli.main(prep_args(tmp_path)) == 0


def test_handoff_refetch_refuses_kiro_without_files_dir_before_any_client(tmp_path, no_gh, capsys):
    rc = cli.main(["handoff-refetch", "--verified-dir", str(tmp_path / "v"), "--handoff-report", str(tmp_path / "h.json"), "--package", "kiro",
                   "--report", str(tmp_path / "r" / "r.json")])
    assert rc == 2 and "kiro-run" in capsys.readouterr().err


def test_handoff_refetch_with_files_dir_for_kiro_is_not_refused_by_the_guard(tmp_path, no_gh, capsys):
    rc = cli.main(["handoff-refetch", "--verified-dir", str(tmp_path / "v"), "--handoff-report", str(tmp_path / "h.json"), "--package", "kiro",
                   "--report", str(tmp_path / "r" / "r.json"), "--files-dir", str(tmp_path / "f")])
    assert "Use kiro-run" not in capsys.readouterr().err  # it fails later for its own reasons (no verified dir); the offline client needs no request
    assert rc == 2


def test_analyze_prepare_of_another_package_is_not_refused_by_the_kiro_guard(tmp_path, monkeypatch, capsys):
    class Stop(Exception):
        pass
    def fake(*a, **k):
        raise Stop()
    monkeypatch.setattr(A.GhApiClient, "__init__", fake)
    with pytest.raises(Stop):
        cli.main(["analyze-prepare", "--package", "aidlc", "--out", str(tmp_path / "o"), "--repo", "o/r"])


def test_handoff_refetch_of_another_package_is_not_refused_by_the_kiro_guard(tmp_path, capsys):
    rc = cli.main(["handoff-refetch", "--verified-dir", str(tmp_path / "v"), "--handoff-report", str(tmp_path / "h.json"), "--package", "aidlc",
                   "--report", str(tmp_path / "r" / "r.json")])
    assert "Use kiro-run" not in capsys.readouterr().err and rc == 2  # fails for its own reasons (no verified dir)
