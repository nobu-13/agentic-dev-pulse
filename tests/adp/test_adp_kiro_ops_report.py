"""WP8-A final, Track E: the WP-OPS-07 final report (14 items) for the Kiro path, from real artifacts of the production flow.

The names and meaning are the current ones (docs/ops/scheduled-tasks/run-prompt.md and registration-prompt.md). A value that was not measured is NOT_MEASURED
(QUALITY_GATE and CANDIDATE_GATE: NOT_RUN); nothing is estimated and no API_REQUESTS or CREDITS value is made up. Gateway authenticity stays NOT_VERIFIABLE
and a real Scheduled Task Agent launch stays UNVERIFIED: nothing here runs a Scheduled Task or a real Agent. Synthetic: Agent invocation, GitHub reads and writes.
"""
import os
import re

import pytest
from adp import adapters as A
from adp import delivery as D
from adp import dual as DU
from adp import kiro_cli as KC
from adp import net_transport as NT
from adp import permission_gate as PG
from adp import trust as T
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW
from kiro_flow_fx import (DEFN, HEAD, World, api_runner, build_manifest, deliver, dual_flow, gate_runner, git_runner, ingest, kiro_run, persist,
                          run_agents, run_integration, synthetic_kiro_registry, uid_of)
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

V = "1.1.0"
UID = uid_of(V)
KEYS = KC.REPORT_KEYS


def one(tmp_path, **kw):
    w = World(tmp_path, versions=(V,), **kw)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    return w, plan, rc, rep, a, os.path.join(a.out, "analyze")


def rep_of(a, **kw):
    kp = read_json(os.path.join(a.out, "kiro-plan.json")) if os.path.isfile(os.path.join(a.out, "kiro-plan.json")) else None
    dec = read_json(os.path.join(a.out, "kiro-run-decision.json")) if os.path.isfile(os.path.join(a.out, "kiro-run-decision.json")) else None
    return KC.build_report(kp, dec, **kw)


def lines(report):
    return KC.render_report(report).splitlines()


# ------------------------------------------------------------------------------------------------ the 14 items

def test_the_report_has_the_14_current_items_in_the_current_order_and_meaning():
    reg = open(os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "registration-prompt.md"), encoding="utf-8").read()
    names = re.search(r"TARGET_SHA, OUTCOME.*?REMAINING_ISSUES", reg).group(0).split(", ")
    assert tuple(names) == KEYS and len(KEYS) == 14
    prompt = open(os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "run-prompt.md"), encoding="utf-8").read()
    block = prompt[prompt.index("TARGET_SHA: the target commit SHA"):]
    assert tuple(re.findall(r"^([A-Z_]+):", block, re.M)[:14]) == KEYS
    r = KC.build_report()
    assert tuple(r) == KEYS and [x.split(":")[0] for x in lines(r)] == list(KEYS)


def test_unmeasured_values_are_not_measured_and_nothing_is_invented():
    r = KC.build_report()
    assert r["API_REQUESTS"] == r["CREDITS"] == r["ELAPSED_TIME"] == r["TARGET_SHA"] == r["CI"] == KC.NOT_MEASURED
    assert r["QUALITY_GATE"] == r["CANDIDATE_GATE"] == "NOT_RUN" and r["DRAFT_PR_URLS"] == "NONE" and r["REMAINING_ISSUES"] == "NONE"
    assert "UNKNOWN" not in KC.render_report(r)
    for bad in (True, -1, "7", 1.5):
        assert KC.build_report(api_requests=bad)["API_REQUESTS"] == KC.NOT_MEASURED
    assert KC.build_report(api_requests=0)["API_REQUESTS"] == "0" and KC.build_report(api_requests=7)["API_REQUESTS"] == "7"


def test_outcome_values_follow_the_prompt_and_failure_codes_are_the_documented_ones():
    assert KC.derive_outcome(nothing_to_do=True) == "NO_UPDATES"
    assert KC.derive_outcome(pr_created=True, ci="CI_PASSED") == "SUCCESS_DRAFT_PR_READY"
    assert KC.derive_outcome(pr_created=True, ci="CI_FAILED") == "CI_FAILED"
    assert all(KC.derive_outcome(pr_created=True, ci=c) == "CI_PENDING" for c in (None, "CI_PENDING", "CI_NOT_RUN", "CI_TIMEOUT"))
    assert KC.derive_outcome(incomplete=True) == "INCOMPLETE" and KC.derive_outcome(failure_code="FAILED_TRUST") == "FAILED (FAILED_TRUST)"
    with pytest.raises(ValueError):
        KC.derive_outcome(failure_code="FAILED_MADE_UP")
    prompt = open(os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "README.md"), encoding="utf-8").read()
    assert all(c in prompt for c in KC.FAILURE_CODES)


# ------------------------------------------------------------------------------------------------ the ten scenarios

def test_1_normal_run_to_a_draft_pr_in_the_simulated_remote(tmp_path):
    w, plan, rc, rep, a, d = one(tmp_path)
    assert rep["report"]["OUTCOME"] == "INCOMPLETE" and rep["report"]["QUALITY_GATE"] == "NOT_RUN"  # after kiro-run the run is unfinished
    dual_flow(d)
    s = ingest(w, d)
    mdir, _ = build_manifest(w, d, UID)
    assert persist(a, d, UID, mdir) == 0
    remote = D.SimulatedRemote()
    r = deliver(w, d, remote, state_dir=os.path.join(a.state_root, "runs"))
    final = rep_of(a, outcome=KC.derive_outcome(pr_created=r["delivery"]["overall"] == "DELIVERED"), analyzed=rep["analyses"], carried=rep["carried_over"],
                   quality_gate=s["gate_verdict"], candidate_gate=r["delivery"]["gate_verdict"], remaining=["DRAFT_PR_IS_SIMULATED"])
    assert final["OUTCOME"] == "CI_PENDING" and final["ANALYZED_IDS"] == UID and final["QUALITY_GATE"] == "REVIEW" and final["CANDIDATE_GATE"] == "REVIEW"
    assert final["NEW_UPDATES_DETECTED"] == "1" and final["DRAFT_PR_URLS"] == "NONE" and final["API_REQUESTS"] == final["CREDITS"] == KC.NOT_MEASURED
    assert final["REMAINING_ISSUES"] == "DRAFT_PR_IS_SIMULATED"


def test_2_no_updates(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan = dict(w.plan(), outcome="NO_UPDATES", candidates=[])
    rc, rep, a = kiro_run(tmp_path, w, plan)
    r = rep["report"]
    assert rc == 0 and r["OUTCOME"] == "NO_UPDATES" and r["ANALYZED_IDS"] == r["CARRIED_OVER_IDS"] == "NONE" and r["QUALITY_GATE"] == "NOT_RUN"
    assert open(os.path.join(a.out, "kiro-report.txt"), encoding="utf-8").read() == KC.render_report(r)


def test_3_open_pr_carry_over_reports_no_analysis_and_the_carried_ids(tmp_path):
    w = World(tmp_path, versions=("1.1.0", "1.0.0"))
    rc, rep, a = kiro_run(tmp_path, w, w.plan(), open_prs=["adp/aidlc-release-v9.9.9/abcd1234"])
    r = rep["report"]
    assert rc == 0 and r["OUTCOME"] == "NO_UPDATES" and r["ANALYZED_IDS"] == "NONE" and r["CARRIED_OVER_IDS"] == ",".join(sorted([uid_of("1.1.0"), uid_of("1.0.0")]))
    assert not os.path.exists(os.path.join(a.out, "analyze"))


def test_4_permission_refusal_is_a_failed_preflight_with_no_analysis(tmp_path):
    w = World(tmp_path, versions=(V,), stages=(PG.STAGE_PUBLISH,))
    rc, rep, a = kiro_run(tmp_path, w, w.plan())
    r = rep["report"]
    assert rc == 1 and r["OUTCOME"] == "FAILED (FAILED_PREFLIGHT)" and r["ANALYZED_IDS"] == "NONE" and "PERMISSION_REFUSED" in r["REMAINING_ISSUES"]


class BudgetClient:
    """The external boundary of a budgeted GitHub reader: a request over the budget is refused before it is made (adp.net_transport.Budget)."""

    def __init__(self, inner, n):
        self.inner, self.budget = inner, NT.Budget(n)

    def get(self, endpoint):
        try:
            self.budget.take()
        except NT.NetError as e:
            raise A.AdapterError("CLIENT_REFUSED", e.code)
        return self.inner.get(endpoint)


def test_5_budget_stop_during_collection_is_a_collection_failure_and_analyses_nothing(tmp_path):
    w = World(tmp_path, versions=(V,))
    bc = BudgetClient(w.client, 1)
    plan = w.plan(client=bc)
    assert plan["package_state"] in ("COLLECTION_PARTIAL", "COLLECTION_FAILED") and bc.budget.used == 1 and bc.budget.remaining() == 0
    rc, rep, a = kiro_run(tmp_path, w, plan)
    final = rep_of(a, outcome=rep["report"]["OUTCOME"], api_requests=bc.budget.used)
    assert rc == 1 and rep["outcome"] == "STOPPED" and final["OUTCOME"] == "FAILED (COLLECTION_FAILED)" and final["ANALYZED_IDS"] == "NONE"
    assert final["API_REQUESTS"] == "1" and not os.path.exists(os.path.join(a.out, "analyze"))


@pytest.mark.parametrize("role,code", [("A", "FAILED_AGENT_A"), ("B", "FAILED_AGENT_B"), ("INTEGRATION", "FAILED_INTEGRATION")])
def test_6_agent_launch_failure_stops_safely_without_a_record_or_a_delivery(tmp_path, role, code):
    from kiro_flow_fx import agent_output
    from test_adp_dual import _write
    w, plan, rc, rep, a, d = one(tmp_path)
    fail = dict(failure="agent could not be launched")
    if role == "A":
        DU.dual_prepare(d, NOW)
        DU.register_run(d, "A", "FAILED", NOW, "session-a", **fail)
    elif role == "B":
        man = DU.dual_prepare(d, NOW)
        _write(d, "A", UID, agent_output(read_json(os.path.join(d, "analysis-input", UID + ".json")), man, "A"))
        DU.register_run(d, "A", "COMPLETED", NOW, "session-a")
        DU.register_run(d, "B", "FAILED", NOW, "session-b", **fail)
    else:
        run_agents(d)
        assert DU.dual_integration_prepare(d, NOW)["results"][0]["result"] == "READY"
        DU.register_run(d, "INTEGRATION", "FAILED", NOW, "session-i", **fail)
    s = ingest(w, d)
    assert s["accepted"] == [] and s["failed_dual"] is True and not os.path.exists(os.path.join(d, "run", "updates", UID + ".json"))
    remote = D.SimulatedRemote()
    r = deliver(w, d, remote)
    assert remote.log == [] and r["delivery"]["results"] == []
    final = rep_of(a, outcome=KC.derive_outcome(failure_code=code), analyzed=rep["analyses"], quality_gate="NOT_RUN")
    assert final["OUTCOME"] == "FAILED (%s)" % code and final["QUALITY_GATE"] == "NOT_RUN" and final["DRAFT_PR_URLS"] == "NONE"


def test_7_delivery_failure_is_reported_and_nothing_is_reported_delivered(tmp_path):
    w, plan, rc, rep, a, d = one(tmp_path)
    dual_flow(d)
    s = ingest(w, d)
    remote = D.SimulatedRemote()
    remote.fail_write_after = 1
    r = deliver(w, d, remote)
    assert r["state"] == "DELIVERY_FAILED" and r["delivery"]["overall"] == "FAILED_DELIVERY"
    final = rep_of(a, outcome=KC.derive_outcome(failure_code="FAILED_DELIVERY"), analyzed=rep["analyses"], quality_gate=s["gate_verdict"],
                   candidate_gate=r["delivery"]["gate_verdict"], remaining=r["reason_codes"])
    assert final["OUTCOME"] == "FAILED (FAILED_DELIVERY)" and final["DRAFT_PR_URLS"] == "NONE" and final["REMAINING_ISSUES"] == "REMOTE_WRITE_FAILED"
    assert remote.main_writes == 0 and "create_pr" not in remote.log


def test_8_resume_continues_a_stored_run_and_reports_the_analysed_id(tmp_path):
    w, plan, rc, rep, a, d = one(tmp_path)
    outs = run_agents(d)
    mdir, _ = build_manifest(w, d, UID, bind=False)
    assert persist(a, d, UID, mdir) == 0  # AGENTS_DONE
    (tmp_path / "resume").mkdir()
    rc2, rep2, a2 = kiro_run(tmp_path / "resume", w, plan, mode="EXECUTE", state_root=a.state_root)
    r = rep2["report"]
    assert rc2 == 0 and rep2["prepared"]["resume"] == [UID] and r["OUTCOME"] == "INCOMPLETE" and r["ANALYZED_IDS"] == UID
    rd = os.path.join(a2.out, "resume", UID)
    run_integration(rd, {UID: (read_json(os.path.join(rd, DU.ROLE_DIR["A"], UID + ".json")), read_json(os.path.join(rd, DU.ROLE_DIR["B"], UID + ".json")))})
    assert ingest(w, rd)["accepted"] == [UID] and outs


def test_9_runtime_gate_refusal_is_a_failed_trust_and_the_gateway_stays_unverified(tmp_path):
    definition = read_json(DEFN)
    ok = T.evaluate_runtime_gate(definition, T.TRACKER_SLUG, ".", **gate_runner())
    assert ok["verdict"] == T.RUNTIME_PASS and ok["api_endpoint_verification"] == "NOT_VERIFIABLE"
    for kw, why in (({"tip": "b" * 40}, "HEAD_NOT_REMOTE_MAIN_TIP"), ({"rid": 1}, "REPO_ID_MISMATCH"), ({"dirty": " M f\n"}, "CLEAN_TREE_FAILED")):
        res = T.evaluate_runtime_gate(definition, T.TRACKER_SLUG, ".", **gate_runner(**kw))
        assert res["verdict"] == T.RUNTIME_BLOCKED and why in res["reasons"] and res["api_endpoint_verification"] == "NOT_VERIFIABLE"
        final = KC.build_report(outcome=KC.derive_outcome(failure_code="FAILED_TRUST"), target_sha=res["head"], remaining=res["reasons"])
        assert final["OUTCOME"] == "FAILED (FAILED_TRUST)" and final["TARGET_SHA"] == HEAD and final["ANALYZED_IDS"] == "NONE" and final["QUALITY_GATE"] == "NOT_RUN"


def test_10_delivery_gate_refusal_is_a_failed_trust_and_writes_nothing(tmp_path):
    w, plan, rc, rep, a, d = one(tmp_path)
    dual_flow(d)
    s = ingest(w, d)
    remote = D.SimulatedRemote()
    r = deliver(w, d, remote, env={})
    assert r["state"] == KC.DELIVERY_GATE_BLOCKED and "WRITES_ENV_NOT_SET" in r["reason_codes"] and remote.log == [] and remote.main_writes == 0
    final = rep_of(a, outcome=KC.derive_outcome(failure_code="FAILED_TRUST"), analyzed=rep["analyses"], quality_gate=s["gate_verdict"], remaining=r["reason_codes"])
    assert final["OUTCOME"] == "FAILED (FAILED_TRUST)" and final["CANDIDATE_GATE"] == "NOT_RUN" and "WRITES_ENV_NOT_SET" in final["REMAINING_ISSUES"]
    assert r["gate"]["api_endpoint_verification"] == "NOT_VERIFIABLE"
