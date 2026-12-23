"""WP-OPS-08: the Kiro execution contract of the unified daily task (daily-run-prompt.md section B2 and docs/ops/scheduled-task-parameters/kiro.json)
against the code. Fixtures and fake transports only: no real source, no real GitHub write, no Scheduled Task. A pass here says nothing about a real run."""
import argparse
import json
import os
import re
from pathlib import Path

from adp import cli
from adp import kiro_cli as KC
from adp import kiro_pipeline as KP
from adp import scheduled_params as SP
from adp.util import read_json
from adp_helpers import NOW
from adp import delivery as D
from kiro_flow_fx import World, build_manifest, deliver, dual_flow, ingest, kiro_run, persist, uid_of
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
PARAMS = json.loads((ROOT / "docs" / "ops" / "scheduled-task-parameters" / "kiro.json").read_text(encoding="utf-8"))
PROMPT = (SCHED / "daily-run-prompt.md").read_text(encoding="utf-8")
B2 = PROMPT.split("B2. Package kiro")[1].split("C. Delivery")[0]
VERSIONS = ("1.3.0", "1.2.0", "1.1.0", "1.0.0")  # 4 candidates: the session cap of 3 applies
UIDS = sorted(uid_of(v) for v in VERSIONS[:3])


# ------------------------------------------------------------------------------------------------ contract text and parameter file

def test_contract_and_parameter_file_agree_on_order_and_forbidden_commands():
    k = PARAMS["kiro_contract"]
    order = k["canonical_order"]
    assert order[:3] == ["scheduled-compose", "plan", "kiro-run"]
    assert order.index("kiro-run") < order.index("dual-prepare") < order.index("dual-ingest") < order.index("deliver")
    assert set(k["forbidden"]) == {"run-state-decide", "analyze-prepare"}
    assert set(k["forbidden_before_kiro_run"]) == {"dual-prepare", "manifest-build", "run-state-persist"}
    assert not set(k["forbidden"]) & set(order)
    # the daily prompt names the same order, the same forbidden commands and the same directories
    pos = [B2.index(c) for c in ("scheduled-compose", "plan --package kiro", "kiro-run --plan", "dual-prepare --out", "manifest-build --bundle", "dual-ingest --package kiro", "run-state-persist")]
    assert pos == sorted(pos)
    forbidden = B2.split("KIRO FORBIDDEN:")[1].split("NO RETRY")[0]
    for c in k["forbidden"] + k["forbidden_before_kiro_run"]:
        assert c in forbidden
    for must in ("replaces", "wins", "NEW EMPTY directory", "NO RETRY", "<WORK>/kiro-out/analyze", "<WORK>/kiro-out/kiro-plan.json", "<WORK>/kiro-state/runs"):
        assert must in B2
    # no forbidden command is issued before kiro-run in the executable steps K1 to K3
    head = B2.split("K4.")[0]
    assert not re.search(r"\b(run-state-decide|analyze-prepare|dual-prepare|manifest-build) --", head)
    assert "run-state-decide --" not in B2.split("KIRO FORBIDDEN")[0] and "analyze-prepare --" not in B2.split("KIRO FORBIDDEN")[0]


def test_canonical_order_has_register_run_and_manifest_bind_in_the_same_order_as_the_prompt():
    k = PARAMS["kiro_contract"]
    o = k["canonical_order"]
    seq = ["agent-a", "dual-register-run:A", "agent-b", "dual-register-run:B", "dual-integration-prepare", "integration",
           "dual-register-run:INTEGRATION", "manifest-bind", "dual-ingest", "run-state-persist", "deliver"]
    idx = [o.index(c) for c in seq]
    assert idx == sorted(idx)
    k4 = B2.split("K4.")[1]
    pos = [k4.index(c) for c in ("dual-register-run --out <WORK>/kiro-out/analyze --role A", "dual-register-run --role B", "dual-integration-prepare --out <WORK>/kiro-out/analyze",
                                 "dual-register-run --role INTEGRATION", "manifest-bind --manifest <WORK>/manifests/<id>.input-manifest.json --dual-out <WORK>/kiro-out/analyze",
                                 "dual-ingest --package kiro")]
    assert pos == sorted(pos)
    ca = PARAMS["cli_arguments"]
    for c in {x.split(":")[0] for x in o} - {"agent-a", "agent-b", "integration", "scheduled-compose"}:
        assert c in ca, c
    for c, v in ca.items():
        if c != "analyze-prepare":
            assert "<WORK>/agentic" not in v, c
    for n in (PARAMS["note"], k["note"]):
        assert "overrides section B2" not in n
    ex = " ".join(PARAMS["execution_order"])
    assert ex.index("Agent A") < ex.index("Agent B") < ex.index("dual-integration-prepare") < ex.index("Integration Agent") < ex.index("manifest-bind") < ex.index("dual-ingest")


def test_registration_prompt_points_at_the_contract_files_and_has_no_stale_order():
    reg = (SCHED / "daily-registration-prompt.md").read_text(encoding="utf-8")
    for f in ("daily-run-prompt.md", "daily.json", "run-prompt.md"):
        assert f in reg and (SCHED / f).is_file()
    assert "analyze-prepare --package kiro" not in reg and "run-state-decide" not in reg
    assert "kiro_contract" in PROMPT.splitlines()[2]


def test_parameter_file_stays_valid_and_every_kiro_command_names_the_kiro_directories():
    assert SP.validate(PARAMS, "kiro") == []
    ca = PARAMS["cli_arguments"]
    for c in ("kiro-run", "dual-prepare", "manifest-build", "dual-ingest", "deliver", "run-state-persist"):
        assert "<WORK>/agentic" not in ca[c] and "<WORK>/state " not in ca[c]
    assert "--composed <WORK>/composed" in ca["plan"] and "--composed <WORK>/composed" in ca["kiro-run"] and "--composed <WORK>/composed" in ca["deliver"]
    assert "--state-keys-plan <WORK>/kiro-out/kiro-plan.json" in ca["deliver"] and "--state-dir <WORK>/kiro-state/runs" in ca["deliver"] and "--expect-dual" in ca["deliver"]
    assert "--plan <WORK>/kiro-out/kiro-plan.json" in ca["run-state-persist"] and "--state-root <WORK>/kiro-state/runs" in ca["run-state-persist"]
    assert ca["analyze-prepare"].startswith("NOT USED")
    order = " ".join(PARAMS["execution_order"])
    assert order.index("kiro-run") < order.index("dual-prepare") < order.index("dual-ingest") < order.index("deliver")
    assert "No run-state-decide and no analyze-prepare" in order
    assert "\u2014" not in json.dumps(PARAMS, ensure_ascii=False) and "\u2014" not in PROMPT


def test_deliver_arguments_of_the_contract_pass_the_kiro_enforcement(tmp_path):
    """The deliver string of the parameter file (with --composed) is accepted by SP.enforce for the state dir <WORK>/kiro-state/runs."""
    work = str(tmp_path / "w")
    comp = SP.compose("kiro", work)
    out = SP.write(comp, os.path.join(work, "composed"))
    assert SP.enforce("kiro", "deliver", os.path.join(work, "kiro-state"), None, out) is not None
    try:
        SP.enforce("kiro", "deliver", os.path.join(work, "kiro-state"), None, None)
        raise AssertionError("deliver without --composed must be refused")
    except SP.ParamsError as e:
        assert e.code == "PARAMS_NOT_COMPOSED"


def test_aidlc_contract_is_not_changed_by_the_kiro_contract(tmp_path):
    b1 = PROMPT.split("B1. Package aidlc")[1].split("B2. Package kiro")[0]
    assert "run-prompt.md steps 2 to 13" in b1 and "aidlc.json" in b1 and "no extra argument" in b1
    for f in ("run-prompt.md", "aidlc.json"):
        t = (SCHED / f).read_text(encoding="utf-8")
        assert "KIRO CONTRACT" not in t and "kiro-out" not in t and "kiro_contract" not in t
    aid = {e["package"]: e for e in SP.daily_plan(str(tmp_path / "adp-ops08"))}["aidlc"]
    assert aid["commands"] == {} and aid["state_root"] is None and aid["product_parameters"] is False
    assert "kiro_contract" not in json.dumps(read_json(str(SCHED / "aidlc.json")))


# ------------------------------------------------------------------------------------------------ the canonical order in code (fixtures only)

def _world(tmp_path):
    return World(tmp_path, versions=VERSIONS)


def test_canonical_order_writes_bundles_and_target_sidecars_without_stale_in_a_fresh_state(tmp_path):
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan)  # fresh state root, nothing before kiro-run
    assert rc == 0 and rep["stop_codes"] == [] and KP.STALE not in json.dumps(rep["stop_codes"])
    assert sorted(rep["analyses"]) == UIDS and len(rep["analyses"]) <= 3
    d = os.path.join(a.out, "analyze")
    assert sorted(f[:-5] for f in os.listdir(os.path.join(d, "analysis-input"))) == UIDS
    for uid in UIDS:  # the Target Sidecar comes from kiro-run alone, under the current prompt generation
        side = read_json(os.path.join(d, "kiro-target", uid + ".json"))
        assert side["prompt_generation"] == KP.current_generation()
    for name in ("kiro-plan.json", "kiro-run-decision.json", "kiro-run.json"):
        assert os.path.isfile(os.path.join(a.out, name))
    assert not os.path.exists(os.path.join(str(tmp_path), "state")) and not os.path.exists(os.path.join(a.out, "agentic"))


def test_the_old_order_is_what_produced_stale_and_the_forbidden_commands_are_not_in_the_canonical_order(tmp_path):
    """Day 1 mechanism: a checkpoint (run-state-persist) before kiro-run leaves a stored state without a generation record, so the next kiro-run
    reports ANALYSIS_PROMPT_GENERATION_STALE. The canonical order never persists before kiro-run."""
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan)
    d = os.path.join(a.out, "analyze")
    dual_flow(d)
    mdir, _ = build_manifest(w, d, UIDS[0], bind=False)
    assert persist(a, d, UIDS[0], mdir) == 0
    rc2, rep2, _a2 = kiro_run(tmp_path, w, plan, name="out-again", state_root=a.state_root)
    assert KP.STALE in rep2["stop_codes"] and rc2 == 1
    order = PARAMS["kiro_contract"]["canonical_order"]
    assert order.index("kiro-run") < order.index("run-state-persist")


def test_source_requests_stay_within_the_budget_of_40_with_fake_transport(tmp_path):
    w = _world(tmp_path)
    plan = w.plan()
    plan_requests = len(w.client.calls)
    w.client.calls.clear()
    rc, rep, a = kiro_run(tmp_path, w, plan)
    bundle_requests = rep["requests_in_bundle_stage"]
    assert rc == 0 and isinstance(bundle_requests, int) and bundle_requests == len(w.client.calls)
    assert plan_requests + bundle_requests <= PARAMS["request_budget"]["value"] == 40  # fixture count, NOT a measurement of the real sources


def test_bundle_to_dual_ingest_to_deliver_dry_run_connect_on_kiro_out_analyze(tmp_path):
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan)
    d = os.path.join(a.out, "analyze")
    # dual-prepare covers every bundle of the directory, so all three get outputs
    dual_flow(d)
    s = ingest(w, d)
    assert s["accepted"] and s["gate_verdict"] in ("PASS", "REVIEW") and not s["failed_dual"]
    for u in sorted(s["accepted"]):
        mdir, _ = build_manifest(w, d, u)
        assert persist(a, d, u, mdir) == 0
    # the guard of `cli deliver --package kiro` binds the run directory to kiro-plan.json and the sidecar of kiro-run
    guard = argparse.Namespace(out=d, execute=False, local_enable=False, expect_dual=True, state_keys_plan=os.path.join(a.out, "kiro-plan.json"))
    with w.scope():
        assert KC.deliver_guard(guard, w.reg, NOW) == []
    remote = D.SimulatedRemote()
    res = deliver(w, d, remote, execute=False, state_dir=os.path.join(a.state_root, "runs"))
    assert res["state"] == "DELIVERY_OK" and res["delivery"]["overall"] in ("DRY_RUN_OK", "PENDING") and remote.log == []


def test_a_directory_without_the_kiro_run_sidecar_cannot_deliver(tmp_path):
    """analyze-prepare writes no kiro-target sidecar: delivery from such a directory is refused (TARGET_SIDECAR_MISSING)."""
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan)
    d = os.path.join(a.out, "analyze")
    dual_flow(d)
    s = ingest(w, d)
    assert s["accepted"]
    for u in s["accepted"]:
        os.remove(os.path.join(d, "kiro-target", u + ".json"))
    guard = argparse.Namespace(out=d, execute=False, local_enable=False, expect_dual=True, state_keys_plan=os.path.join(a.out, "kiro-plan.json"))
    with w.scope():
        why = KC.deliver_guard(guard, w.reg, NOW)
    assert why and all(x.startswith("TARGET_SIDECAR_MISSING:") for x in why)
    res = deliver(w, d, D.SimulatedRemote(), execute=False)
    assert res["state"] == KC.PLAN_BINDING_REFUSED


def test_run_targets_verify_needs_the_sidecar_of_kiro_run(tmp_path, capsys):
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan)
    ns = dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),
              scheduled_definition=a.scheduled_definition, analyze_dir=os.path.join(a.out, "analyze"), resume_root=None)
    assert cli._run_targets_verify(argparse.Namespace(**ns)) == 0
    os.remove(os.path.join(a.out, "analyze", "kiro-target", UIDS[0] + ".json"))
    assert cli._run_targets_verify(argparse.Namespace(**ns)) == 1
    assert "run-targets-verify MISMATCH" in capsys.readouterr().err


# ------------------------------------------------------------------------------------------------ DELIVER_ONLY (contract text only, no delivery logic)

def test_deliver_only_contract_text_and_parameter_file_agree():
    d = PARAMS["kiro_contract"]["deliver_only"]
    assert d["package_outcome"] == "INCOMPLETE" and d["reason"] == "DELIVER_ONLY_NOT_AUTOMATED"
    assert {"agent", "deliver", "remote write"} <= set(d["forbidden"])
    k3 = B2.split("K3.")[1].split("K4.")[0]
    for must in ("DELIVER_ONLY", "INCOMPLETE", "DELIVER_ONLY_NOT_AUTOMATED", "delivery_carried_over", "Start no Agent", "no remote write", "stays NO_UPDATES"):
        assert must in k3
    for field in ("delivery", "delivery_carried_over", "carried_over"):
        assert field in d["carried_over"]
    b1 = PROMPT.split("B1. Package aidlc")[1].split("B2. Package kiro")[0]
    assert "DELIVER_ONLY_NOT_AUTOMATED" in b1 and "INCOMPLETE" in b1 and "NO_UPDATES" in b1
    for f in ("run-prompt.md", "aidlc.json"):  # pinned AI-DLC files stay untouched
        assert "DELIVER_ONLY_NOT_AUTOMATED" not in (SCHED / f).read_text(encoding="utf-8")


def test_deliver_only_report_fields_match_the_contract(tmp_path):
    """Fixture: analyses persisted but not delivered, then a fresh kiro-run with the same state: no analysis, a delivery id, report INCOMPLETE."""
    w = _world(tmp_path)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    d = os.path.join(a.out, "analyze")
    dual_flow(d)
    s = ingest(w, d)
    for u in sorted(s["accepted"]):
        mdir, _ = build_manifest(w, d, u)
        assert persist(a, d, u, mdir) == 0
    rc2, rep2, a2 = kiro_run(tmp_path, w, plan, name="out2")
    assert rc2 == 0 and rep2["outcome"] == "NO_AI_ANALYSIS" and rep2["analyses"] == []
    pending = set(rep2["delivery"]) | set(rep2["delivery_carried_over"]) | set(rep2["carried_over"])
    assert rep2["delivery"] and pending
    assert rep2["report"]["OUTCOME"] == "INCOMPLETE"
    # the code report lists only delivery_carried_over and carried_over in CARRIED_OVER_IDS; the ids in `delivery` are named by the contract (union of the three fields)
    listed = {x.strip() for x in str(rep2["report"]["CARRIED_OVER_IDS"]).split(",") if x.strip() and x.strip() != "NONE"}
    assert listed == set(rep2["delivery_carried_over"]) | set(rep2["carried_over"])
    assert set(rep2["delivery"]).isdisjoint(listed)


def test_no_updates_stays_normal_termination(tmp_path):
    w = _world(tmp_path)
    plan = w.plan()
    plan = dict(plan, outcome="NO_UPDATES")
    rc, rep, _ = kiro_run(tmp_path, w, plan)
    assert rc == 0 and rep["outcome"] == "NO_UPDATES" and rep["analyses"] == [] and rep["delivery"] == []
    assert rep["report"]["OUTCOME"] == "NO_UPDATES"
