"""WP8-A collection first, Track E: one Run budget across CLI processes, request classes, NOT_MEASURED scopes and the Kiro product parameters.

Every "process" below only has the files of the previous one (the Kiro Run State under the kiro-* state root). No socket and no subprocess is used
(wp8a_nonet guard); the opener is injected; nothing is registered or started."""
import json
import os

import pytest
from adp import cli
from adp import delivery as D
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp.util import read_json
from adp_helpers import NOW
from test_adp_wp8a_realpath import ApiOpener, no_gh, plan_args, plan_env, run_real, world  # noqa: F401  (fixtures)
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCHED = os.path.join(ROOT, "docs", "ops", "scheduled-tasks")
PARAMS = os.path.join(ROOT, "docs", "ops", "scheduled-task-parameters", "kiro.json")


# ------------------------------------------------------------------ Run budget is stored once

def _spend(root, budget, n=1):
    """One CLI process: open the Run State, send n requests through a transport, close it. Returns the persisted state."""
    _, st, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, budget, NOW)
    b = NT.Budget(budget, used)

    class T:
        budget, stopped, stop_detail = b, None, None
    for _ in range(n):
        b.take()
    NS.close_run(root, st, T, NOW)
    return KRS.load(root)


def test_run_budget_is_stored_by_the_first_process_and_cannot_be_expanded_later(tmp_path):
    root = str(tmp_path / "kiro-state")
    st = _spend(root, 3, 2)
    assert st["request_budget"] == 3 and st["requests_total"] == 2
    for bigger in (4, 100):
        with pytest.raises(KRS.KiroRunStateError) as e:
            NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, bigger, NOW)
        assert e.value.code == "BUDGET_CONFLICT"
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 1, NOW)  # a smaller one is a conflict too
    assert e.value.code == "BUDGET_CONFLICT"
    assert KRS.load(root)["request_budget"] == 3
    _, _, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 3, NOW)
    assert NT.Budget(3, used).remaining() == 1  # cumulative over processes


def test_an_absent_budget_means_the_stored_one(tmp_path):
    root = str(tmp_path / "kiro-state")
    assert NS.resolve_budget(root, None, 10) == 10  # nothing stored yet: the default
    _spend(root, 4)
    assert NS.resolve_budget(root, None, 10) == 4
    assert NS.resolve_budget(root, 7, 10) == 7  # an explicit value is passed on and then refused by open_run
    with pytest.raises(KRS.KiroRunStateError):
        NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 7, NOW)


def test_a_conflicting_budget_in_close_run_is_refused_and_the_file_is_unchanged(tmp_path):
    root = str(tmp_path / "kiro-state")
    _spend(root, 3)
    before = open(os.path.join(root, KRS.STATE_FILE), "rb").read()
    st = KRS.load(root)

    class T:
        budget, stopped, stop_detail = NT.Budget(50, 1), None, None
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.close_run(root, st, T, NOW)
    assert e.value.code == "BUDGET_CONFLICT" and open(os.path.join(root, KRS.STATE_FILE), "rb").read() == before


def test_a_tampered_budget_or_classes_is_state_corrupt(tmp_path):
    root = str(tmp_path / "kiro-state")
    _spend(root, 3)
    path = os.path.join(root, KRS.STATE_FILE)
    d = json.load(open(path))
    d["request_budget"] = 999  # digest no longer matches
    json.dump(d, open(path, "w"))
    with pytest.raises(KRS.KiroRunStateError) as e:
        KRS.load(root)
    assert e.value.code == "STATE_CORRUPT"
    st = _spend(str(tmp_path / "kiro-other"), 3)
    st["requests_by_class"] = {"source_acquisition": -1}
    KRS.save(str(tmp_path / "kiro-other"), st, NOW)
    with pytest.raises(KRS.KiroRunStateError) as e:
        KRS.load(str(tmp_path / "kiro-other"))
    assert e.value.code == "STATE_CORRUPT"


# ------------------------------------------------------------------ request classes, NOT_MEASURED never 0

def test_classes_are_separate_and_unmeasured_ones_are_not_measured_never_zero(tmp_path):
    root = str(tmp_path / "kiro-state")
    st = _spend(root, 10, 3)
    assert st["requests_by_class"] == {"source_acquisition": 3, "state_check": NS.NOT_MEASURED, "delivery": NS.NOT_MEASURED}
    rep = NS.class_report(st)
    assert rep["measured_scopes"] == ["source_acquisition"] and rep["not_measured_scopes"] == ["state_check", "delivery"]
    assert rep["total"] == NS.NOT_MEASURED and rep["by_class"]["state_check"] == "NOT_MEASURED" and rep["recorded_total"] == 3
    st = NS.record_class(root, NS.STATE_CHECK, 2, NOW)
    assert st["requests_total"] == 5 and NS.class_report(st)["total"] == NS.NOT_MEASURED  # delivery still unmeasured: no partial total
    st = NS.record_class(root, NS.DELIVERY, 0, NOW)  # a measured 0 is a real 0
    rep = NS.class_report(st)
    assert rep["by_class"] == {"source_acquisition": 3, "state_check": 2, "delivery": 0} and rep["total"] == 5 and rep["not_measured_scopes"] == []
    # the next process starts its SOURCE budget from the source_acquisition count only (state_check and delivery are not part of it)
    _, _, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 10, NOW)
    assert used == 3
    st = _spend(root, 10, 1)
    assert st["requests_by_class"]["source_acquisition"] == 4 and st["requests_by_class"]["state_check"] == 2 and st["requests_total"] == 6


def test_record_class_refuses_other_classes_bad_counts_and_a_missing_state(tmp_path):
    root = str(tmp_path / "kiro-state")
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.record_class(root, NS.STATE_CHECK, 1, NOW)
    assert e.value.code == "STATE_MISSING"
    _spend(root, 5)
    for bad in ((NS.SOURCE_ACQUISITION, 1), ("other", 1), (NS.DELIVERY, -1), (NS.DELIVERY, True), (NS.DELIVERY, "1")):
        with pytest.raises(KRS.KiroRunStateError):
            NS.record_class(root, *bad, NOW)


def test_a_state_without_classes_reports_every_scope_not_measured():
    rep = NS.class_report({"requests_total": 4})
    assert rep["total"] == NS.NOT_MEASURED and set(rep["by_class"].values()) == {NS.NOT_MEASURED} and rep["recorded_total"] == 4
    assert NS.class_report({})["recorded_total"] == 0


def test_gh_api_remote_counts_the_calls_it_sends():
    calls = []

    def runner(args):
        calls.append(args)
        return 0, b"{}", b""
    r = D.GhApiRemote("o/n", runner, enabled=True)
    assert r.api_calls == 0
    r._call("GET", "git/ref/heads/main")
    r._call("GET", "contents/x")
    assert r.api_calls == len(calls) == 2


# ------------------------------------------------------------------ the CLI processes (plan, kiro-run) share the one budget

def test_plan_counts_source_and_state_check_separately_and_a_later_plan_cannot_raise_the_budget(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=50)
    assert cli._plan(a, NOW) == 0
    st = KRS.load(a.state_root)
    assert st["request_budget"] == 50 and st["requests_by_class"]["source_acquisition"] == len(op.calls)
    assert st["requests_by_class"]["state_check"] == NS.NOT_MEASURED  # no --repo: no own-repository request, so nothing was measured for that class
    op2 = ApiOpener(w)
    use(op2)
    assert cli._plan(plan_args(tmp_path, "pl2", a.state_root, budget=500), NOW) == 2 and op2.calls == []  # refused before any request
    assert KRS.load(a.state_root)["request_budget"] == 50
    assert cli._plan(plan_args(tmp_path, "pl3", a.state_root), NOW) == 0  # absent: the stored budget
    assert KRS.load(a.state_root)["request_budget"] == 50


def test_kiro_run_after_a_plan_cannot_raise_the_budget_and_reports_scopes(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=40)
    cli._plan(a, NOW)
    used = len(op.calls)
    op2 = ApiOpener(w)
    rc, rep, _ = run_real(tmp_path, w, w.plan(), op2, state_root=a.state_root, budget=400)
    assert rc == 2 and rep is None and op2.calls == []  # conflicting budget: refused, no request, nothing planned
    assert KRS.load(a.state_root)["request_budget"] == 40
    rc, rep, _ = run_real(tmp_path, w, w.plan(), op2, name="ok", state_root=a.state_root)  # no budget given: the stored one
    assert rep["request_budget"] == 40 and rep["request_scopes"]["request_budget"] == 40
    scopes = rep["request_scopes"]
    assert scopes["by_class"]["delivery"] == "NOT_MEASURED" and scopes["total"] == "NOT_MEASURED" and "source_acquisition" in scopes["measured_scopes"]
    assert rep["report"]["API_REQUESTS"] == KC.NOT_MEASURED and scopes["recorded_total"] >= used
    assert len(rep["report"]) == 14 and set(rep["report"]) == set(KC.REPORT_KEYS)


def test_kiro_run_budget_exhausted_by_earlier_processes_stays_exhausted(tmp_path, plan_env):
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=2)  # the plan process spends the whole Run budget
    cli._plan(a, NOW)
    assert len(op.calls) == 2 and KRS.load(a.state_root)["requests_total"] == 2
    op2 = ApiOpener(w)
    rc, rep, _ = run_real(tmp_path, w, w.plan(), op2, state_root=a.state_root)  # no budget given: the stored, spent one
    assert op2.calls == [] and KC.BUNDLE_FAILED in rep["stop_codes"] and KRS.load(a.state_root)["requests_total"] == 2
    rc, rep, _ = run_real(tmp_path, w, w.plan(), op2, name="more", state_root=a.state_root, budget=102)  # an expanded budget never reaches the transport
    assert rc == 2 and rep is None and op2.calls == [] and KRS.load(a.state_root)["request_budget"] == 2


def test_own_repository_state_reads_are_counted_as_state_check_and_do_not_spend_the_source_budget(tmp_path, no_gh):
    w, _ = world(tmp_path)

    class Own:
        def get(self, endpoint):
            return {"ok": endpoint}
    a = plan_args(tmp_path, budget=6)
    client, finish = KC.plan_client(a, w.reg, NOW, ApiOpener(w))
    own = client.count_state_client(Own())
    own.get("repos/o/n/pulls")
    own.get("repos/o/n/branches")
    finish()  # the process wrote its counts; no source request was made
    st = KRS.load(a.state_root)
    assert st["request_budget"] == 6 and st["requests_by_class"] == {"source_acquisition": NS.NOT_MEASURED, "state_check": 2, "delivery": NS.NOT_MEASURED}
    assert st["requests_total"] == 2
    _, _, used = NS.open_run(a.state_root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 6, NOW)
    assert used == 0  # state_check is recorded apart: it does not use up the source budget
    with pytest.raises(KRS.KiroRunStateError) as e:
        KC.plan_client(plan_args(tmp_path, "x", a.state_root, budget=60), w.reg, NOW, ApiOpener(w))
    assert e.value.code == "BUDGET_CONFLICT"


def test_deliver_records_the_calls_the_remote_really_counted_and_nothing_otherwise(tmp_path, monkeypatch):
    root = str(tmp_path / "kiro-state")
    _spend(root, 10, 1)
    monkeypatch.setattr(KC, "permission_refusals", lambda *a, **k: [])
    monkeypatch.setattr(KC, "plan_binding_problems", lambda *a, **k: [])
    monkeypatch.setattr(KC, "load_package", lambda *a, **k: (None, None))
    monkeypatch.setattr(KC.DR, "run_delivery", lambda *a, **k: {"overall": "DRY_RUN_OK", "results": []})

    class Counted:
        api_calls = 3

    class Uncounted:  # a simulated remote has no counter: the class stays NOT_MEASURED
        pass
    kw = dict(kiro_plan={"candidates": []}, scope=["s"], loader=lambda *a, **k: (None, None))
    assert KC.deliver("d", None, NOW, Uncounted(), net_state_root=root, **kw)["state"] == "DELIVERY_OK"
    assert KRS.load(root)["requests_by_class"]["delivery"] == NS.NOT_MEASURED
    assert KC.deliver("d", None, NOW, Counted(), net_state_root=root, **kw)["state"] == "DELIVERY_OK"
    st = KRS.load(root)
    assert st["requests_by_class"]["delivery"] == 3 and st["requests_total"] == 4


def test_report_stays_the_14_item_contract_and_unmeasured_values_are_not_measured():
    r = KC.build_report()
    assert tuple(r) == KC.REPORT_KEYS and len(r) == 14
    assert r["API_REQUESTS"] == r["CREDITS"] == "NOT_MEASURED" and r["API_REQUESTS"] != "0"
    assert KC.build_report(api_requests=0)["API_REQUESTS"] == "0"  # only a measured 0


# ------------------------------------------------------------------ Scheduled Task product parameters

def _params():
    return read_json(PARAMS)


def test_kiro_parameters_register_nothing_and_leave_the_common_definitions_alone():
    p = _params()
    assert p["package"] == "kiro" and p["enabled"] is False and p["status"] == "NOT_REGISTERED"
    kiro = read_json(os.path.join(SCHED, "kiro.json"))
    assert kiro["enabled"] is False and kiro["status"] == "NOT_REGISTERED"
    aidlc = read_json(os.path.join(SCHED, "aidlc.json"))
    assert aidlc["package"] == "aidlc" and "kiro-state" not in json.dumps(aidlc)
    prompt = open(os.path.join(SCHED, "run-prompt.md"), encoding="utf-8").read()
    assert "kiro-state" not in prompt and "scheduled-task-parameters" not in prompt  # AI-DLC compatible: the common prompt does not carry product values


def test_kiro_parameters_name_the_state_root_budget_classes_order_limits_and_gates():
    p = _params()
    assert os.path.basename(p["state_root"]["path"]).startswith("kiro-") and set(p["state_root"]["every_command"]) == {"plan", "analyze-prepare", "kiro-run"}
    assert p["request_budget"]["value"] == KC.DEFAULT_REQUEST_BUDGET and "--request-budget" in p["request_budget"]["argument"]
    assert set(p["request_classes"]) >= {"source_acquisition", "state_check", "delivery", "report"}
    for cmd in ("plan", "kiro-run", "analyze-prepare"):
        assert "--state-root <WORK>/kiro-state" in p["cli_arguments"][cmd]
    assert p["limits"]["max_analyses"] == 3 and p["limits"]["max_deliveries"] == 1 and p["limits"]["no_updates"] == "NORMAL_TERMINATION"
    for gate in ("Runtime Gate", "Decision", "run-targets-verify", "Quality Gate", "Candidate Gate", "Delivery Gate"):
        assert gate in p["gates_kept"]
    order = " ".join(p["execution_order"])
    assert order.index("plan") < order.index("kiro-run") < order.index("dual-prepare") < order.index("deliver")  # WP-OPS-08: no analyze-prepare between kiro-run and the agents
    assert "adp/" in order and "NO_UPDATES" in order
    assert "em dash" not in json.dumps(p) and "\u2014" not in json.dumps(p, ensure_ascii=False)
    # the parameters stay consistent with the code
    assert p["limits"]["max_analyses"] == KC.KP.MAX_ANALYSES


def test_state_check_64_does_not_reduce_the_source_budget_and_exhaustion_still_stops(tmp_path):
    root = str(tmp_path / "kiro-state")
    st = _spend(root, 20, 3)  # plan: 3 source requests
    NS.record_class(root, NS.STATE_CHECK, 64, NOW)
    NS.record_class(root, NS.DELIVERY, 2, NOW)
    _, _, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 20, NOW)
    assert used == 3 and NT.Budget(20, used).remaining() == 17
    st = _spend(root, 20, 2)  # kiro-run: source count accumulates across processes
    assert st["requests_by_class"] == {"source_acquisition": 5, "state_check": 64, "delivery": 2} and st["requests_total"] == 71
    assert NS.total_with_source(st, 5) == 71
    st = _spend(root, 20, 15)  # real exhaustion of the source count
    _, _, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 20, NOW)
    assert used == 20 and NT.Budget(20, used).remaining() == 0
    with pytest.raises(NT.NetError):
        NT.Budget(20, used).take()


def test_a_legacy_state_without_classes_starts_from_its_unclassified_total():
    assert NS.source_used({"requests_total": 4}) == 4
    assert NS.source_used({"requests_total": 4, "requests_by_class": {"state_check": 4}}) == 0
