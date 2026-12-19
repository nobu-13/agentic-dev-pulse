"""WP8-A3/A4: the explicit Kiro path (adp.kiro_pipeline) and prompt generation management. Offline; a real socket fails the test."""
import json
import os

import pytest
from adp import generator_contracts as GC
from adp import kiro_dryrun as DR
from adp import kiro_pipeline as P
from adp import kiro_run_state as KRS
from adp import run_state as RS
from adp.registry import Registry
from adp.util import REPO_ROOT, sha256_bytes
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_synth_registry import synthetic_source
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


def H(s):
    return sha256_bytes(s.encode("utf-8"))


def cand(n, decision="NEW"):
    return {"update_id": "kiro-upd-%d" % n, "content_sha256": H("c%d" % n), "decision": decision,
            "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}


def plan(n=1, outcome="UPDATES", package="kiro", cands=None):
    cs = cands if cands is not None else [cand(i) for i in range(n)]
    return {"schema_version": "adp-plan/v1", "package": package, "outcome": outcome, "candidates": cs}


@pytest.fixture
def root(tmp_path):
    return str(tmp_path / "kiro-state")


def run(p, root, **k):
    return P.prepare_run(p, root, NOW, **k)


def complete_state(monkeypatch, ids=None):
    def read_state(d):
        if ids is not None and not any(i in d for i in ids):
            return None, []
        return {"artifacts": {k: "x" for k in RS.ARTIFACTS}, "stage": "INGESTED", "input_bundle_sha256": None}, []
    monkeypatch.setattr(RS, "read_state", read_state)
    monkeypatch.setattr(RS, "verify_item", lambda d: [])


# ---- limits ------------------------------------------------------------------------------------------------------------------------------

def test_at_most_three_analyses_per_run_and_the_rest_is_carried_over(root):
    r = run(plan(5), root)
    assert r["outcome"] == "AI_ANALYSIS_NEEDED" and len(r["analyses"]) == 3 == P.MAX_ANALYSES
    assert r["carried_over"] == ["kiro-upd-3", "kiro-upd-4"]
    RS.validate_decision(r["decision"], "kiro", 3)


def test_a_plan_cap_above_three_is_lowered_never_raised(root):
    p = plan(5)
    p["limits"] = {"effective_session_cap": 5, "max_updates_per_session": 5}
    assert len(run(p, root)["analyses"]) == 3
    p["limits"] = {"effective_session_cap": 1, "max_updates_per_session": 5}
    assert len(run(p, root)["analyses"]) == 1


def test_one_delivery_per_run_and_the_rest_waits(root, monkeypatch):
    complete_state(monkeypatch)
    r = run(plan(3), root)
    assert r["analyses"] == [] and r["outcome"] == "NO_AI_ANALYSIS"
    assert r["delivery"] == ["kiro-upd-0"] and r["delivery_carried_over"] == ["kiro-upd-1", "kiro-upd-2"] and r["executed"]["delivery"] is False


@pytest.mark.parametrize("branch", ["adp/kiro-other-9/abcd1234", "adp/aidlc-x-1/abcd1234", "adp/odd"])
def test_any_open_adp_pr_carries_delivery_over(root, monkeypatch, branch):
    complete_state(monkeypatch)
    r = run(plan(2), root, open_pr_branches=[branch])
    assert r["delivery"] == [] and r["delivery_carried_over"] == ["kiro-upd-0", "kiro-upd-1"] and r["reason"] == "OPEN_PR_CARRY_OVER"
    assert r["carry_reason"] == "SHARED_INDEX_OPEN_PR" and r["analyses"] == [] and r["outcome"] == "NO_AI_ANALYSIS"
    assert run(plan(2), root, open_pr_branches=["feature/x"])["delivery"] == ["kiro-upd-0"]


def test_any_open_adp_pr_stops_analysis_as_well_as_delivery(root):
    r = run(plan(2), root, open_pr_branches=["adp/kiro-upd-0/abcd1234"])
    assert r["analyses"] == [] and r["delivery"] == [] and r["carried_over"] == ["kiro-upd-1"] and r["decision"] is None


def test_no_updates_means_zero_analysis_and_zero_delivery(root, monkeypatch):
    complete_state(monkeypatch)
    r = run(plan(0, outcome="NO_UPDATES"), root)
    assert r["outcome"] == "NO_UPDATES" and r["analyses"] == [] and r["delivery"] == [] and r["decision"] is None
    r = run(plan(2, outcome="NO_UPDATES"), root)
    assert r["analyses"] == [] and r["delivery"] == []


def test_incomplete_collection_stops_with_zero_analysis_and_delivery(root, tmp_path):
    r = run(plan(2, outcome="COLLECTION_FAILED"), root)
    assert r["outcome"] == "STOPPED" and r["reason"] == "INCOMPLETE_COLLECTION" and r["analyses"] == [] and r["delivery"] == []
    st = KRS.new_state("b-1", "kiro-pipeline", NOW)
    st["status"] = "BUDGET_EXHAUSTED"
    KRS.save(KRS.check_root(root), st, NOW)
    r = run(plan(2), root)
    assert r["reason"] == "INCOMPLETE_COLLECTION" and r["analyses"] == []


def test_resume_does_not_analyse_a_finished_candidate_twice(root, monkeypatch):
    complete_state(monkeypatch, ids=["kiro-upd-0"])
    r = run(plan(2), root)
    assert r["analyses"] == ["kiro-upd-1"] and r["delivery"] == ["kiro-upd-0"]
    assert len(set(r["analyses"])) == len(r["analyses"])


# ---- mode and isolation ------------------------------------------------------------------------------------------------------------------

def test_default_mode_is_dry_run_and_writes_nothing(root, tmp_path):
    run(plan(2), root)
    assert not os.path.exists(root)
    out = tmp_path / "out"
    pf = tmp_path / "plan.json"
    pf.write_text(json.dumps(plan(2)), encoding="utf-8")
    assert P.main(["--plan", str(pf), "--state-root", root, "--out", str(out)]) == 0
    assert sorted(os.listdir(out)) == ["kiro-pipeline.json", "kiro-plan.json", "kiro-run-decision.json"] and not os.path.exists(root)
    assert json.loads((out / "kiro-pipeline.json").read_text(encoding="utf-8"))["mode"] == "DRY_RUN"


def test_execute_is_refused_while_every_kiro_source_is_disabled(root):
    with pytest.raises(P.PipelineError) as e:
        run(plan(1), root, mode=P.MODE_EXECUTE)
    assert e.value.code == "KIRO_EXECUTE_REFUSED" and "SOURCE_DISABLED" in str(e.value) and not os.path.exists(root)


def test_execute_with_a_synthetic_enabled_registry_writes_only_the_kiro_state(root):
    s = synthetic_source("kiro-syn-1")
    s["package_id"] = "kiro"
    reg = Registry({"schema_version": "adp-sources/v1", "sources": [s]}, now=NOW)
    r = run(plan(2), root, mode=P.MODE_EXECUTE, registry=reg)
    assert r["outcome"] == "AI_ANALYSIS_NEEDED" and r["executed"] == {"analysis": False, "delivery": False}
    st = KRS.load(root)
    assert st["run_generation"] == P.current_generation() and set(st["generations"]) == {"kiro-upd-0", "kiro-upd-1"}
    assert sorted(os.listdir(root)) == ["kiro-run-state.json"]
    KRS.acquire_lock(KRS.check_root(root), "other-run", NOW)  # the run lock was released
    with pytest.raises(KRS.KiroRunStateError) as e:
        run(plan(2), root, mode=P.MODE_EXECUTE, registry=_reg())
    assert e.value.code == "DUPLICATE_RUN"


def test_the_shipped_sources_keep_kiro_disabled_and_aidlc_enabled():
    reg = Registry.load()
    assert {s["source_id"] for s in reg.sources() if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED
    assert P.execute_refusal(reg, NOW) == "SOURCE_DISABLED"


def test_aidlc_plans_ids_and_state_roots_are_refused(root, tmp_path):
    with pytest.raises(P.PipelineError) as e:
        run(plan(1, package="aidlc"), root)
    assert e.value.code == "PACKAGE_MISMATCH"
    with pytest.raises(P.PipelineError) as e:
        run(plan(cands=[dict(cand(0), update_id="aidlc-release-v1.0.0")]), root)
    assert e.value.code == "ID_NAMESPACE"
    with pytest.raises(KRS.KiroRunStateError):
        run(plan(1), str(tmp_path / "state"))  # not named kiro-*
    with pytest.raises(KRS.KiroRunStateError):
        run(plan(1), os.path.join(REPO_ROOT, "data", "kiro-x"))


# ---- prompt generation -------------------------------------------------------------------------------------------------------------------

def test_prompt_generation_is_unified_with_the_main_generator_contracts():
    assert DR.PROMPT_GENERATION.endswith("|" + GC.current_prompt_contract()["generation"])
    assert P.kiro_package_generation() in DR.PROMPT_GENERATION and P.current_generation() == DR.PROMPT_GENERATION


def _first_run(root, p=None):
    return run(p or plan(2), root, mode=P.MODE_EXECUTE, registry=_reg())


def _reg():
    s = synthetic_source("kiro-syn-1")
    s["package_id"] = "kiro"
    return Registry({"schema_version": "adp-sources/v1", "sources": [s]}, now=NOW)


def test_same_generation_is_not_stale_and_keeps_the_target_hash(root):
    a = _first_run(root)
    b = _first_run(root)
    assert b["stops"] == [] and [c["content_sha256"] for c in b["plan"]["candidates"]] == [c["content_sha256"] for c in a["plan"]["candidates"]]


def test_a_changed_generation_stops_with_stale_and_proposes_a_bound_new_analysis(root, monkeypatch):
    a = _first_run(root)
    old = DR.PROMPT_GENERATION
    monkeypatch.setattr(DR, "PROMPT_GENERATION", old + "-next")
    b = run(plan(2), root)
    assert {s["code"] for s in b["stops"]} == {P.STALE} and len(b["stops"]) == 2
    s0 = b["stops"][0]
    assert s0["recorded_generation"] == old and s0["current_generation"] == old + "-next"
    new = P.target_hash(H("c0"), old + "-next")
    assert s0["proposed_target_sha256"] == new != H("c0")
    items = {i["update_id"]: i for i in b["decision"]["items"]}
    assert items["kiro-upd-0"]["action"] == "ANALYZE" and items["kiro-upd-0"]["candidate_content_sha256"] == new
    assert b["decision"]["plan_sha256"] == RS.plan_sha256(b["plan"])
    assert b["plan"]["candidates"][0]["kiro_origin_content_sha256"] == H("c0")


def test_stale_old_artifacts_stay_and_no_old_approval_is_reused(root, monkeypatch, tmp_path):
    # an earlier analysis stored for the old hash (complete) is never DELIVER_ONLY under a new generation
    a = _first_run(root, plan(1))
    old_dir = RS.item_dir(os.path.join(KRS.check_root(root), "runs"), "kiro", "kiro-upd-0", H("c0"))
    os.makedirs(old_dir)
    marker = os.path.join(old_dir, "approval.txt")
    open(marker, "w").write("approved under the old generation")
    complete_state(monkeypatch, ids=[H("c0")[:8]])
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    b = run(plan(1), root)
    assert b["delivery"] == [] and b["analyses"] == ["kiro-upd-0"] and open(marker).read().startswith("approved")
    new_dir = RS.item_dir(os.path.join(KRS.check_root(root), "runs"), "kiro", "kiro-upd-0", P.target_hash(H("c0"), DR.PROMPT_GENERATION))
    assert new_dir != old_dir and not os.path.exists(new_dir)


def test_a_stored_state_without_a_generation_record_is_stale_not_current(root, monkeypatch):
    complete_state(monkeypatch, ids=[H("c0")[:8]])
    b = run(plan(1), root)
    assert [s["recorded_generation"] for s in b["stops"]] == [DR.PROMPT_GENERATION_UNRECORDED] and b["delivery"] == []


def test_resume_with_another_generation_is_detected(root, monkeypatch):
    _first_run(root)
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    b = run(plan(2), root)
    assert [f["code"] for f in b["findings"]] == ["RESUME_PROMPT_GENERATION_MISMATCH"]


def test_no_bulk_regeneration_of_published_or_unchanged_articles(root, monkeypatch):
    _first_run(root)
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    pub = dict(cand(7, "UNCHANGED"))
    published = dict(cand(8, "CONTENT_UPDATE"), dedupe={"published": True, "open_pr": None, "orphan_branch": None})
    b = run(plan(cands=[pub, published, cand(0)]), root)
    assert [s["update_id"] for s in b["stops"]] == ["kiro-upd-0"]
    assert b["decision"]["counts"].get("SKIP_PUBLISHED") == 2 and b["analyses"] == ["kiro-upd-0"]


def test_stale_reanalysis_respects_the_cap_of_three(root, monkeypatch):
    _first_run(root, plan(5))  # records the first 3 only
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    b = run(plan(5), root)
    assert len(b["analyses"]) == 3 and len(b["carried_over"]) == 2


def test_the_cli_exit_code_is_one_for_stale_generations(root, monkeypatch, tmp_path, capsys):
    _first_run(root)
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    pf = tmp_path / "p.json"
    pf.write_text(json.dumps(plan(2)), encoding="utf-8")
    assert P.main(["--plan", str(pf), "--state-root", root]) == 1
    assert P.STALE in capsys.readouterr().out
    assert P.main(["--plan", str(pf), "--state-root", root, "--mode", "EXECUTE"]) == 2  # sources are disabled in sources.json
