"""WP8-A final, review round 5 item 3: `adp.cli._deliver --execute` for package=kiro, end to end, down to the GhApiRemote boundary.

The path under test is the production one: cli._deliver -> kiro_cli.deliver_guard (PUBLISH permission, --expect-dual, plan binding) -> cli._delivery_gate
(adp.trust.evaluate_delivery_gate) -> remote construction (adp.delivery.GhApiRemote in production) -> adp.delivery_run.run_delivery (Quality Gate result
re-check, Candidate Gate, dual evidence) -> remote calls. Only the external boundary is replaced:
- the gh and git subprocess results the Delivery Gate reads (`run` and `api` arguments of evaluate_delivery_gate; the verdict logic is production code),
- the remote state read (remote_state.load_remote_state: GET only) and
- the remote itself: `cli.D.GhApiRemote` is replaced by a factory that returns an adp.delivery.SimulatedRemote and records the constructor arguments the
  production code passed (repo, enabled, env, write_authorization). Gates and guards are only observed (call-through spies), never replaced.
No socket and no subprocess is possible (wp8a_nonet). NOT verified here: a real `gh api` write to GitHub (GhApiRemote's own request shapes are covered by
tests/adp/test_adp_delivery*.py with a fake runner; nothing in the WP8-A tests writes to a real repository)."""
import argparse
import os

import pytest
from adp import cli
from adp import delivery as D
from adp import kiro_cli as KC
from adp import permission_gate as PG
from adp import trust as T
from adp.util import branch_name, read_json
from adp_helpers import NOW
from test_adp_kiro_flow_e2e import UID, finish, record_of, start
from kiro_flow_fx import gate_runner
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


class Boundary:
    """Spies and the injected external boundary of one cli._deliver call."""

    def __init__(self, monkeypatch, world, remote, runner=None):
        self.events, self.remote, self.ctor = [], remote, []
        self.world = world
        monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: world.reg))
        monkeypatch.setattr(cli, "load_package", world.loader)
        monkeypatch.setattr(cli.RS, "load_remote_state", lambda client, repo, **k: {"published": {}, "open_prs": set(), "orphan_branches": set()})
        guard, gate, cgate = KC.deliver_guard, cli.TR.evaluate_delivery_gate, cli.DR.CG.run_candidate_gate

        def spy_guard(*a, **k):
            r = guard(*a, **k)
            self.events.append("guard:" + (",".join(r) or "OK"))
            return r

        def spy_gate(*a, **k):
            r = gate(*a, **{**k, **(runner or gate_runner())})  # only the git and gh results are injected, the verdict is computed by production code
            self.events.append("delivery_gate:" + r["verdict"])
            return r

        def spy_cgate(*a, **k):
            r = cgate(*a, **k)
            self.events.append("candidate_gate:" + r["verdict"])
            return r

        def factory(repo, runner, enabled=False, env=None, write_authorization=None):
            self.ctor.append({"repo": repo, "enabled": enabled, "env": dict(env or {}), "write_authorization": write_authorization})
            self.events.append("remote")
            return remote

        monkeypatch.setattr(KC, "deliver_guard", spy_guard)
        monkeypatch.setattr(cli.TR, "evaluate_delivery_gate", spy_gate)
        monkeypatch.setattr(cli.DR.CG, "run_candidate_gate", spy_cgate)
        monkeypatch.setattr(cli.D, "GhApiRemote", factory)


def args(run_dir, a, **kw):
    ns = argparse.Namespace(package="kiro", out=run_dir, repo=T.TRACKER_SLUG, execute=True, expect_dual=True, state_dir=None, local_enable=False,
                            manual_run=True, composed=None,  # these tests exercise the delivery contract; the product parameters are tested in test_adp_wp8b_scheduled_params_enforced.py
                            state_keys_plan=os.path.join(a.out, "kiro-plan.json"))
    for k, v in kw.items():
        setattr(ns, k, v)
    return ns


@pytest.fixture
def ready(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    with w.scope():  # the synthetic approved Crew scope declaration of the shipped package is the committed one for the whole test
        yield w, a, d


def test_execute_runs_guard_then_delivery_gate_then_candidate_gate_then_the_remote_and_creates_one_draft_pr(ready, monkeypatch, capsys):
    w, a, d = ready
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a), NOW) == 0
    ev = b.events
    assert ev[0] == "guard:OK" and ev[1] == "delivery_gate:" + T.DELIVERY_PASS and ev[2] == "remote"
    assert ev[3].startswith("candidate_gate:") and ev[3] != "candidate_gate:BLOCK"
    assert remote.log == ["write_branch", "create_pr"] and remote.main_writes == 0  # one branch write and one PR, nothing on main
    # the production code built the remote as a write-enabled, gate-authorised, env-bound remote of the tracker repository
    assert b.ctor == [{"repo": T.TRACKER_SLUG, "enabled": True, "env": {D.WRITE_ENV: "1", **b.ctor[0]["env"]}, "write_authorization": "WRITE_CONDITIONS_MET"}]
    name = branch_name(UID, record_of(d)["content_sha256"])
    assert remote.count_prs(name) == 1 and set(remote.branches[name]) and all(p.startswith(("data/", "evidence/")) for p in remote.branches[name])
    res = read_json(os.path.join(d, "delivery-result.json"))
    assert res["overall"] == "DELIVERED" and res["results"][0]["state"] == "DELIVERED"
    assert "delivery=DELIVERED" in capsys.readouterr().out


def test_execute_without_publish_permission_is_refused_before_the_gate_and_any_remote_call(ready, monkeypatch, capsys):
    w, a, d = ready
    from kiro_flow_fx import synthetic_kiro_registry
    noreg = synthetic_kiro_registry(stages=(PG.STAGE_PROCESS,))
    w.reg = noreg
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a), NOW) == 2
    err = capsys.readouterr().err
    assert "KIRO_DELIVERY_CONTRACT" in err and "PUBLISH_" in err and "nothing was written" in err
    assert b.events == [b.events[0]] and b.events[0].startswith("guard:PUBLISH_") and b.ctor == [] and remote.log == []
    assert not os.path.exists(os.path.join(d, "delivery-result.json"))


def test_execute_with_every_kiro_source_disabled_is_refused_before_any_remote_call(ready, monkeypatch, capsys):
    w, a, d = ready
    from adp_helpers import all_kiro_disabled_registry
    w.reg = all_kiro_disabled_registry(NOW)  # the earlier shipped state, in memory: all Kiro sources disabled, no PUBLISH (the owner enabled two Crew sources on 2026-12-19)
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a), NOW) == 2
    assert "NO_KIRO_SOURCE" in capsys.readouterr().err and len(b.events) == 1 and b.ctor == [] and remote.log == []


@pytest.mark.parametrize("change,code", [({"expect_dual": False}, "EXPECT_DUAL_REQUIRED"), ({"state_keys_plan": None}, "KIRO_PLAN_REQUIRED"),
                                         ({"local_enable": True}, "LOCAL_ENABLE_NOT_ALLOWED_FOR_EXECUTE")])
def test_execute_order_guard_refuses_before_the_gate_and_the_remote(ready, monkeypatch, capsys, change, code):
    w, a, d = ready
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a, **change), NOW) == 2
    assert code in capsys.readouterr().err and b.events == ["guard:" + code] and b.ctor == [] and remote.log == []


def test_execute_with_a_plan_that_does_not_bind_the_run_directory_is_refused(ready, monkeypatch, capsys, tmp_path):
    w, a, d = ready
    other = tmp_path / "other"
    other.mkdir()
    (other / "kiro-plan.json").write_text("{}")
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a, state_keys_plan=str(other / "kiro-plan.json")), NOW) == 2
    assert b.events == ["guard:KIRO_PLAN_INVALID"] and b.ctor == [] and remote.log == []


def test_execute_without_the_writes_env_is_refused_and_no_remote_is_built(ready, monkeypatch, capsys):
    w, a, d = ready
    monkeypatch.delenv(D.WRITE_ENV, raising=False)
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    assert cli._deliver(args(d, a), NOW) == 2
    assert "REMOTE_WRITES_NOT_ENABLED" in capsys.readouterr().err and b.ctor == [] and remote.log == []


@pytest.mark.parametrize("kw,reason", [({"tip": "b" * 40}, "HEAD_NOT_REMOTE_MAIN_TIP"), ({"rid": 1}, "REPO_ID_MISMATCH"), ({"dirty": " M x\n"}, "CLEAN_TREE_FAILED")])
def test_a_blocked_delivery_gate_stops_before_the_remote(ready, monkeypatch, capsys, kw, reason):
    w, a, d = ready
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote, runner=gate_runner(**kw))
    assert cli._deliver(args(d, a), NOW) == 2
    assert reason in capsys.readouterr().err and b.events == ["guard:OK", "delivery_gate:" + T.DELIVERY_BLOCKED] and b.ctor == [] and remote.log == []


def test_a_candidate_gate_block_after_the_delivery_gate_writes_nothing_to_the_remote(ready, monkeypatch, capsys):
    w, a, d = ready
    rec_path = os.path.join(d, "run", "updates", UID + ".json")
    rec = read_json(rec_path)
    rec["title"] = {"en": "kiro v1.1.0 (stable)", "ja": "kiro v1.1.0 (stable)"}  # a raw version-only title: the Gates decide, nothing is mocked
    from adp.util import write_json
    write_json(rec_path, rec)
    monkeypatch.setenv(D.WRITE_ENV, "1")
    remote = D.SimulatedRemote()
    b = Boundary(monkeypatch, w, remote)
    rc = cli._deliver(args(d, a), NOW)
    assert rc != 0 and remote.log == [] and remote.main_writes == 0 and "create_pr" not in remote.log
    assert rc == 1 and b.events[-1] == "candidate_gate:BLOCK" and not any(e.startswith("candidate_gate:P") for e in b.events)
