"""WP8-A final, Track B: `adp.cli kiro-run` through the common CLI. Offline. Plans come from the production planner over a synthetic Kiro Crew repository
(tests/adp/kiro_flow_fx.py: FakeClient reads, in-memory registry, shipped sources.json never changed); the bundle builder is the shared production one."""
import json
import os

import pytest
from adp import cli
from adp import kiro_cli as KC
from adp import kiro_pipeline as KP
from adp import permission_gate as PG
from adp import run_state as RS
from adp.registry import Registry
from adp.util import REPO_ROOT, read_json, sha256_bytes
from adp_helpers import NOW, all_kiro_disabled_registry, KIRO_DEV_ENABLED
from kiro_flow_fx import World, kiro_run, uid_of
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

DEFN = os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "kiro.json")
VERSIONS = ("1.4.0", "1.3.0", "1.2.0", "1.1.0", "1.0.0")


def H(s):
    return sha256_bytes(s.encode("utf-8"))


def world(tmp, n=1, **kw):
    w = World(tmp, versions=VERSIONS[:n] if n <= len(VERSIONS) else VERSIONS, **kw)
    return w, w.plan()


def go(tmp, w, plan, registry=None, state_root=None, **k):
    rc, rep, a = kiro_run(tmp, w, plan, registry=registry, state_root=state_root, name=k.pop("name", "out"), **k)
    return rc, rep, a


def sub(tmp, name):
    d = tmp / name
    d.mkdir()
    return d


def test_five_candidates_give_three_analyses_inputs_and_a_verified_target_set(tmp_path):
    w, plan = world(tmp_path, 5)
    rc, rep, a = go(tmp_path, w, plan)
    this_run = plan["limits"]["this_run"]
    assert rc == 0 and sorted(rep["analyses"]) == sorted(this_run) and len(this_run) == 3 and sorted(rep["carried_over"]) == sorted(set(uid_of(v) for v in VERSIONS) - set(this_run))
    assert sorted(os.listdir(os.path.join(a.out, "analyze", "analysis-input"))) == sorted(u + ".json" for u in this_run)
    assert sorted(os.listdir(os.path.join(a.out, "analyze", "kiro-target"))) == sorted(u + ".json" for u in this_run)
    assert rep["delivery"] == [] and rep["executed"] == {"analysis": False, "delivery": False}
    assert not os.path.exists(a.state_root)  # DRY_RUN writes nothing but --out


def test_dry_run_is_the_default_in_the_parser():
    ap_args = cli.argparse.ArgumentParser()
    cli._kiro_args(ap_args)
    ns = ap_args.parse_args(["--plan", "p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o"])
    assert ns.mode == "DRY_RUN"


def test_execute_is_refused_while_the_kiro_sources_are_disabled(tmp_path):
    w, plan = world(tmp_path)
    rc, rep, a = go(tmp_path, w, plan, registry=all_kiro_disabled_registry(), mode="EXECUTE")  # the earlier all-disabled state, in memory
    assert rc == 2 and rep is None
    assert not os.path.exists(a.state_root) and not os.path.exists(a.out)
    assert {s["source_id"] for s in Registry.load().sources() if s["package_id"] == "kiro" and s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED


def test_execute_with_an_enabled_synthetic_registry_records_only_kiro_state(tmp_path):
    w, plan = world(tmp_path, 2)
    rc, rep, a = go(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0 and rep["mode"] == "EXECUTE"
    assert os.path.isdir(a.state_root) and "kiro-state" in a.state_root


def test_the_process_permission_gate_blocks_analysis_inputs(tmp_path):
    w = World(tmp_path, versions=VERSIONS[:2], stages=(PG.STAGE_PUBLISH,))
    rc, rep, a = go(tmp_path, w, w.plan())
    assert rc == 1 and rep["analyses"] == [] and "PERMISSION_REFUSED" in rep["stop_codes"] and rep["report"]["OUTCOME"] == "FAILED (FAILED_PREFLIGHT)"
    assert not os.path.exists(os.path.join(a.out, "analyze"))


def test_draft_pr_delivery_is_refused_without_publish_permission(tmp_path, monkeypatch):
    done = {k: "x" for k in RS.ARTIFACTS}
    monkeypatch.setattr(RS, "read_state", lambda d: ({"artifacts": done, "stage": "INGESTED", "input_bundle_sha256": None}, []))
    monkeypatch.setattr(RS, "verify_item", lambda d: [])
    w = World(tmp_path, versions=VERSIONS[:2], stages=(PG.STAGE_PROCESS,))
    rc, rep, a = go(tmp_path, w, w.plan())
    assert rc == 1 and rep["delivery"] == [] and rep["delivery_carried_over"] and "PERMISSION_REFUSED" in rep["stop_codes"]
    assert {r["stage"] for r in rep["permission_refusals"]} == {"PUBLISH"} and not os.path.exists(os.path.join(a.out, "kiro-delivery-plan.json"))
    sub(tmp_path, "ok")
    w2 = World(tmp_path / "ok", versions=VERSIONS[:2])
    rc, rep, a = go(tmp_path / "ok", w2, w2.plan())
    assert len(rep["delivery"]) == 1 and "PERMISSION_REFUSED" not in rep["stop_codes"] and read_json(os.path.join(a.out, "kiro-delivery-plan.json"))["draft_pr"] is True


@pytest.mark.parametrize("branch", ["adp/aidlc-x/abcd1234", "adp/kiro-other/abcd1234"])
def test_any_open_adp_pr_carries_everything_over(tmp_path, branch):
    w, plan = world(tmp_path, 3)
    rc, rep, a = go(tmp_path, w, plan, open_prs=[branch])
    assert rc == 0 and rep["analyses"] == [] and rep["delivery"] == [] and rep["carry_reason"] == "SHARED_INDEX_OPEN_PR"
    assert not os.path.exists(os.path.join(a.out, "analyze")) and rep["report"]["OUTCOME"] == "NO_UPDATES"


def test_no_updates_means_zero_analysis_zero_delivery_and_no_input(tmp_path):
    w, plan = world(tmp_path)
    plan = dict(plan, outcome="NO_UPDATES", candidates=[])
    rc, rep, a = go(tmp_path, w, plan)
    assert rc == 0 and rep["outcome"] == "NO_UPDATES" and rep["analyses"] == [] and rep["delivery"] == []
    assert sorted(os.listdir(a.out)) == ["kiro-report.txt", "kiro-run.json"] and rep["report"]["OUTCOME"] == "NO_UPDATES"


@pytest.mark.parametrize("extra", [{"outcome": "COLLECTION_FAILED"}, {"package_state": "COLLECTION_FAILED"},
                                   {"source_completeness": {"required": [{"source_id": "x", "status": "FAILED"}]}}])
def test_an_incomplete_collection_analyses_and_publishes_nothing(tmp_path, extra):
    w, plan = world(tmp_path, 2)
    rc, rep, a = go(tmp_path, w, dict(plan, **extra))
    assert rc == 1 and rep["outcome"] == "STOPPED" and rep["analyses"] == [] and rep["delivery"] == []
    assert not os.path.exists(os.path.join(a.out, "analyze")) and rep["report"]["OUTCOME"] == "FAILED (COLLECTION_FAILED)"


def test_the_plan_cap_must_match_the_scheduled_definition(tmp_path):
    w, plan = world(tmp_path, 2)
    rc, rep, a = go(tmp_path, w, dict(plan, limits=dict(plan["limits"], effective_session_cap=1)))
    assert rc == 2 and rep is None


def test_a_non_kiro_plan_or_id_is_refused(tmp_path):
    w, plan = world(tmp_path)
    assert go(tmp_path, w, dict(plan, package="aidlc"))[0] == 2
    bad = json.loads(json.dumps(plan))
    bad["candidates"][0]["update_id"] = "v1.0.0"
    assert go(tmp_path, w, bad, name="o2")[0] == 2
    a = go(tmp_path, w, plan, name="o3")[2]
    a.scheduled_definition = os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "aidlc.json")
    assert KC.run(a, cli._run_targets_verify, w.reg, NOW, w.client, w.loader) == 2


def test_run_targets_verify_is_kiro_aware(tmp_path, capsys):
    w, plan = world(tmp_path, 2)
    rc, rep, a = go(tmp_path, w, plan)
    assert rc == 0
    ns = lambda: type("N", (), dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),  # noqa: E731
                                    scheduled_definition=DEFN, analyze_dir=os.path.join(a.out, "analyze"), resume_root=None))()
    assert cli._run_targets_verify(ns()) == 0
    # a plan candidate whose origin hash is not bound to its target hash and the current generation is caught
    pp = read_json(os.path.join(a.out, "kiro-plan.json"))
    uid = rep["analyses"][0]
    next(c for c in pp["candidates"] if c["update_id"] == uid)["kiro_origin_content_sha256"] = H("other")
    d = read_json(os.path.join(a.out, "kiro-run-decision.json"))
    d["plan_sha256"] = RS.plan_sha256(pp)
    json.dump(pp, open(os.path.join(a.out, "kiro-plan.json"), "w"))
    json.dump(d, open(os.path.join(a.out, "kiro-run-decision.json"), "w"))
    assert cli._run_targets_verify(ns()) == 1
    assert "not bound to its origin hash" in capsys.readouterr().err


def test_a_bundle_without_its_target_sidecar_or_with_a_changed_body_is_refused(tmp_path, capsys):
    w, plan = world(tmp_path, 1)
    rc, rep, a = go(tmp_path, w, plan)
    d = os.path.join(a.out, "analyze")
    uid = rep["analyses"][0]
    ns = type("N", (), dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),
                            scheduled_definition=DEFN, analyze_dir=d, resume_root=None))()
    side = os.path.join(d, "kiro-target", uid + ".json")
    keep = open(side, "rb").read()
    os.remove(side)
    assert cli._run_targets_verify(ns) == 1 and "no readable Kiro target sidecar" in capsys.readouterr().err
    open(side, "wb").write(keep)
    bp = os.path.join(d, "analysis-input", uid + ".json")
    b = read_json(bp)
    b["quote_limit_chars"] = 12
    json.dump(b, open(bp, "w"))
    assert cli._run_targets_verify(ns) == 1 and "changed after its sidecar" in capsys.readouterr().err


def test_extra_target_checks_enforce_namespace_and_the_cap_of_three():
    t = {"analyze": {"v1": "x"}, "resume": {}}
    assert KC.extra_target_checks({}, {"candidates": []}, t)
    many = {"analyze": {"kiro-%d" % i: "x" for i in range(4)}, "resume": {}}
    assert any("exceed" in p for p in KC.extra_target_checks({}, {"candidates": []}, many))


def test_origin_hash_is_kept_apart_from_the_reanalysis_target(tmp_path, monkeypatch):
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-2")
    w, plan = world(tmp_path, 1)
    uid, origin = uid_of(VERSIONS[0]), next(c for c in plan["candidates"] if c["update_id"] == uid_of(VERSIONS[0]))["content_sha256"]
    rc, rep, a = go(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-3")
    sub(tmp_path, "again")
    rc, rep, a2 = go(tmp_path / "again", w, plan, mode="EXECUTE", state_root=a.state_root)
    assert rep["stops"] and rep["stops"][0]["code"] == "ANALYSIS_PROMPT_GENERATION_STALE" and rc == 1
    side = read_json(os.path.join(a2.out, "analyze", "kiro-target", uid + ".json"))
    bundle = read_json(os.path.join(a2.out, "analyze", "analysis-input", uid + ".json"))
    assert side["origin_content_sha256"] == origin and bundle["candidate"]["content_sha256"] == origin
    assert side["target_sha256"] == KP.target_hash(origin, "gen-3") != origin
    assert rep["report"]["OUTCOME"] == "INCOMPLETE" and "ANALYSIS_PROMPT_GENERATION_STALE" in rep["report"]["REMAINING_ISSUES"]
