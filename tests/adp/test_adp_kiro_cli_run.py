"""WP8-A final, Track B: `adp.cli kiro-run` through the common CLI. Offline, synthetic registry and plans; sources.json is never changed."""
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
from adp_helpers import NOW
from kiro_synth_registry import synthetic_registry
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

DEFN = os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "kiro.json")


def H(s):
    return sha256_bytes(s.encode("utf-8"))


def cand(n, decision="NEW"):
    return {"update_id": "kiro-upd-%d" % n, "content_sha256": H("c%d" % n), "decision": decision,
            "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}


def mkplan(n=1, outcome="UPDATES", **extra):
    return dict({"schema_version": "adp-plan/v1", "package": "kiro", "outcome": outcome, "candidates": [cand(i) for i in range(n)]}, **extra)


def synth(stages=PG.STAGES):
    reg = synthetic_registry(["syn-k1", "syn-k2"], stages=stages)
    for s in reg.sources():
        s["package_id"] = "kiro"
    return reg


class Args:
    def __init__(self, tmp, plan, mode="DRY_RUN", open_prs=(), defn=DEFN):
        p = tmp / "plan.json"
        p.write_text(json.dumps(plan), encoding="utf-8")
        self.plan, self.state_root, self.scheduled_definition = str(p), str(tmp / "kiro-state"), defn
        self.mode, self.open_pr_branch, self.out = mode, list(open_prs), str(tmp / "out")


def sub(tmp, name):
    d = tmp / name
    d.mkdir()
    return d


def go(tmp, plan, registry=None, state_root=None, **k):
    a = Args(tmp, plan, **k)
    a.state_root = state_root or a.state_root
    rc = KC.run(a, cli._run_targets_verify, registry or synth(), NOW)
    rep = read_json(os.path.join(a.out, "kiro-run.json")) if os.path.isfile(os.path.join(a.out, "kiro-run.json")) else None
    return rc, rep, a


def test_five_candidates_give_three_analyses_inputs_and_a_verified_target_set(tmp_path):
    rc, rep, a = go(tmp_path, mkplan(5))
    assert rc == 0 and rep["analyses"] == ["kiro-upd-0", "kiro-upd-1", "kiro-upd-2"] and rep["carried_over"] == ["kiro-upd-3", "kiro-upd-4"]
    assert sorted(os.listdir(os.path.join(a.out, "analyze", "analysis-input"))) == ["kiro-upd-%d.json" % i for i in range(3)]
    assert rep["delivery"] == [] and rep["executed"] == {"analysis": False, "delivery": False}
    assert not os.path.exists(a.state_root)  # DRY_RUN writes nothing but --out


def test_dry_run_is_the_default_in_the_parser():
    ap_args = cli.argparse.ArgumentParser()
    cli._kiro_args(ap_args)
    ns = ap_args.parse_args(["--plan", "p", "--state-root", "s", "--scheduled-definition", "d", "--out", "o"])
    assert ns.mode == "DRY_RUN"


def test_execute_is_refused_while_the_kiro_sources_are_disabled(tmp_path):
    a = Args(tmp_path, mkplan(1), mode="EXECUTE")
    assert KC.run(a, cli._run_targets_verify, Registry.load(now=NOW), NOW) == 2
    assert not os.path.exists(a.state_root) and not os.path.exists(a.out)
    assert all(s["enabled"] is False for s in Registry.load().sources() if s["package_id"] == "kiro")


def test_execute_with_an_enabled_synthetic_registry_records_only_kiro_state(tmp_path):
    rc, rep, a = go(tmp_path, mkplan(2), mode="EXECUTE")
    assert rc == 0 and rep["mode"] == "EXECUTE"
    assert os.path.isdir(a.state_root) and "kiro-state" in a.state_root


def test_the_process_permission_gate_blocks_analysis_inputs(tmp_path):
    rc, rep, a = go(tmp_path, mkplan(2), registry=synth(stages=(PG.STAGE_PUBLISH,)))
    assert rc == 1 and rep["analyses"] == [] and "PERMISSION_REFUSED" in rep["stop_codes"]
    assert not os.path.exists(os.path.join(a.out, "analyze"))


def test_draft_pr_delivery_is_refused_without_publish_permission(tmp_path, monkeypatch):
    done = {k: "x" for k in RS.ARTIFACTS}
    monkeypatch.setattr(RS, "read_state", lambda d: ({"artifacts": done, "stage": "INGESTED", "input_bundle_sha256": None}, []))
    monkeypatch.setattr(RS, "verify_item", lambda d: [])
    rc, rep, a = go(tmp_path, mkplan(2), registry=synth(stages=(PG.STAGE_PROCESS,)))
    assert rc == 1 and rep["delivery"] == [] and rep["delivery_carried_over"] and "PERMISSION_REFUSED" in rep["stop_codes"]
    assert {r["stage"] for r in rep["permission_refusals"]} == {"PUBLISH"} and not os.path.exists(os.path.join(a.out, "kiro-delivery-plan.json"))
    rc, rep, a = go(sub(tmp_path, "ok"), mkplan(2))
    assert rep["delivery"] == ["kiro-upd-0"] and "PERMISSION_REFUSED" not in rep["stop_codes"] and read_json(os.path.join(a.out, "kiro-delivery-plan.json"))["draft_pr"] is True


@pytest.mark.parametrize("branch", ["adp/aidlc-x/abcd1234", "adp/kiro-other/abcd1234"])
def test_any_open_adp_pr_carries_everything_over(tmp_path, branch):
    rc, rep, a = go(tmp_path, mkplan(3), open_prs=[branch])
    assert rc == 0 and rep["analyses"] == [] and rep["delivery"] == [] and rep["carry_reason"] == "SHARED_INDEX_OPEN_PR"
    assert not os.path.exists(os.path.join(a.out, "analyze"))


def test_no_updates_means_zero_analysis_zero_delivery_and_no_input(tmp_path):
    rc, rep, a = go(tmp_path, mkplan(0, outcome="NO_UPDATES"))
    assert rc == 0 and rep["outcome"] == "NO_UPDATES" and rep["analyses"] == [] and rep["delivery"] == []
    assert sorted(os.listdir(a.out)) == ["kiro-run.json"]


@pytest.mark.parametrize("extra", [{"outcome": "COLLECTION_FAILED"}, {"package_state": "COLLECTION_FAILED"},
                                   {"source_completeness": {"required": [{"source_id": "x", "status": "FAILED"}]}}])
def test_an_incomplete_collection_analyses_and_publishes_nothing(tmp_path, extra):
    plan = mkplan(2, **extra)
    rc, rep, a = go(tmp_path, plan)
    assert rc == 1 and rep["outcome"] == "STOPPED" and rep["analyses"] == [] and rep["delivery"] == []
    assert not os.path.exists(os.path.join(a.out, "analyze"))


def test_the_plan_cap_must_match_the_scheduled_definition(tmp_path):
    rc, rep, a = go(tmp_path, mkplan(2, limits={"effective_session_cap": 1}))
    assert rc == 2 and rep is None


def test_a_non_kiro_plan_or_id_is_refused(tmp_path):
    assert go(tmp_path, dict(mkplan(1), package="aidlc"))[0] == 2
    bad = mkplan(1)
    bad["candidates"][0]["update_id"] = "v1.0.0"
    assert go(tmp_path, bad)[0] == 2
    assert go(tmp_path, mkplan(1), defn=os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "aidlc.json"))[0] == 2


def test_run_targets_verify_is_kiro_aware(tmp_path, capsys):
    rc, rep, a = go(tmp_path, mkplan(2))
    assert rc == 0
    ns = lambda: type("N", (), dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),
                                    scheduled_definition=DEFN, analyze_dir=os.path.join(a.out, "analyze"), resume_root=None))()
    assert cli._run_targets_verify(ns()) == 0
    # a bundle with another origin hash/target pairing is caught: re-target the plan candidate without a matching generation hash
    plan = read_json(os.path.join(a.out, "kiro-plan.json"))
    plan["candidates"][0]["kiro_origin_content_sha256"] = H("other")
    d = read_json(os.path.join(a.out, "kiro-run-decision.json"))
    d["plan_sha256"] = RS.plan_sha256(plan)
    json.dump(plan, open(os.path.join(a.out, "kiro-plan.json"), "w"))
    json.dump(d, open(os.path.join(a.out, "kiro-run-decision.json"), "w"))
    assert cli._run_targets_verify(ns()) == 1
    assert "not bound to its origin hash" in capsys.readouterr().err


def test_extra_target_checks_enforce_namespace_and_the_cap_of_three():
    t = {"analyze": {"v1": "x"}, "resume": {}}
    assert KC.extra_target_checks({}, {"candidates": []}, t)
    many = {"analyze": {"kiro-%d" % i: "x" for i in range(4)}, "resume": {}}
    assert any("exceed" in p for p in KC.extra_target_checks({}, {"candidates": []}, many))


def test_origin_hash_is_kept_apart_from_the_reanalysis_target(tmp_path, monkeypatch):
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-2")
    plan = mkplan(1)
    rc, rep, a = go(tmp_path, plan, mode="EXECUTE")
    assert rc == 0
    monkeypatch.setattr(KP, "current_generation", lambda: "gen-3")
    rc, rep, a2 = go(sub(tmp_path, "again"), plan, mode="EXECUTE", state_root=a.state_root)
    assert rep["stops"] and rep["stops"][0]["code"] == "ANALYSIS_PROMPT_GENERATION_STALE" and rc == 1
    b = read_json(os.path.join(a2.out, "analyze", "analysis-input", "kiro-upd-0.json"))
    assert b["origin_content_sha256"] == H("c0") and b["candidate"]["content_sha256"] == KP.target_hash(H("c0"), "gen-3")
