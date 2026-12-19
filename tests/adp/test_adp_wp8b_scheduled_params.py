"""WP8-B Track C: the product parameters of a Scheduled Task are applied by code (C1), the request budget is the source-acquisition hard limit and the
report keeps requests, agent launches and credits apart (C2), and the AI-DLC execution contract is checked as properties (C3, with
test_adp_wp8a_title_prompt_contract.py).

Nothing is registered, enabled or started. The parameter tests use copies of the definition files under tmp_path; no socket, no subprocess."""
import copy
import json
import os
import shutil

import pytest
from adp import cli
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import scheduled_params as SP
from adp.util import read_json
from test_adp_wp8a_budget_run import _spend  # noqa: F401
from adp_helpers import KIRO_DEV_ENABLED
from test_adp_wp8a_realpath import ApiOpener, no_gh, plan_args, plan_env, run_real, world  # noqa: F401  (fixtures)
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = "/work/adp-work/kiro-20260101T000000Z"
PARAMS_REL = os.path.join("docs", "ops", "scheduled-task-parameters", "kiro.json")
RUN_PROMPT_REL = os.path.join("docs", "ops", "scheduled-tasks", "run-prompt.md")


def _text(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


@pytest.fixture
def clone(tmp_path):
    """A throwaway root with the common definition and the Kiro parameters, so a test can break one of them."""
    for rel in (PARAMS_REL, RUN_PROMPT_REL):
        os.makedirs(os.path.dirname(tmp_path / rel), exist_ok=True)
        shutil.copy(os.path.join(ROOT, rel), tmp_path / rel)
    return tmp_path


def _edit_params(root, fn):
    p = root / PARAMS_REL
    d = json.loads(p.read_text(encoding="utf-8"))
    fn(d)
    p.write_text(json.dumps(d), encoding="utf-8")


# ------------------------------------------------------------------ C1: parameters applied by code

def test_compose_applies_state_root_budget_arguments_and_prompt_additions_without_transcription():
    c = SP.compose("kiro", WORK)
    p = read_json(os.path.join(ROOT, PARAMS_REL))
    assert c["product_parameters"] is True and c["registers"] is False
    assert c["state_root"] == WORK + "/kiro-state" and c["request_budget"] == p["request_budget"]["value"] == 60
    assert c["commands"]["plan"] == ["--state-root", WORK + "/kiro-state", "--request-budget", "60"]
    for cmd in ("analyze-prepare", "kiro-run"):
        assert c["commands"][cmd] == ["--state-root", WORK + "/kiro-state"]  # the budget is the stored one
    pa = p["prompt_additions"]
    assert pa["reading_list"] in c["agent_prompt"] and pa["agent"] in c["agent_prompt"] and pa["integration"] not in c["agent_prompt"]
    assert pa["reading_list"] in c["integration_prompt"] and pa["integration"] in c["integration_prompt"] and pa["agent"] not in c["integration_prompt"]


def test_the_composed_prompts_are_the_common_blocks_plus_the_additions():
    md = _text(RUN_PROMPT_REL)
    _h, agent, integ, _t = SP._blocks(md)
    c = SP.compose("kiro", WORK)
    assert c["agent_prompt"].startswith(agent.rstrip("\n")) and c["integration_prompt"].startswith(integ.rstrip("\n"))
    assert c["agent_prompt"].count("section T") >= 2 and "package kiro only" in c["agent_prompt"]


def test_the_parameter_file_passes_validation():
    assert SP.validate(read_json(os.path.join(ROOT, PARAMS_REL)), "kiro") == []


def test_aidlc_effective_definition_is_unaffected_by_kiro_parameter_loading():
    before_files = {rel: _text(rel) for rel in (RUN_PROMPT_REL, "docs/ops/scheduled-tasks/aidlc.json", "docs/ops/scheduled-tasks/kiro.json")}
    first = SP.compose("aidlc", WORK)
    SP.compose("kiro", WORK)
    SP.load("kiro")
    second = SP.compose("aidlc", WORK)
    assert first == second
    md = _text(RUN_PROMPT_REL)
    _h, agent, integ, _t = SP._blocks(md)
    assert first["agent_prompt"] == agent and first["integration_prompt"] == integ  # the common blocks, unchanged
    assert first["product_parameters"] is False and first["commands"] == {} and first["state_root"] is None and first["request_budget"] is None
    assert "section T" not in first["agent_prompt"] + first["integration_prompt"] and "kiro-state" not in json.dumps(first)
    assert {rel: _text(rel) for rel in before_files} == before_files  # composing wrote nothing into the common definition
    aidlc = read_json(os.path.join(ROOT, "docs/ops/scheduled-tasks/aidlc.json"))
    assert aidlc["package"] == "aidlc" and aidlc["run_state"]["work_state_root"] == "<work>/state" and "kiro-state" not in json.dumps(aidlc)


def test_aidlc_json_keeps_its_execution_contract_properties():
    d = read_json(os.path.join(ROOT, "docs/ops/scheduled-tasks/aidlc.json"))
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False and d["package"] == "aidlc"
    ap = d["analysis_path"]
    assert ap["required_method"] == "DUAL_AGENT_INTEGRATED" and ap["required_origin"] == "AGENT_INFERENCE" and ap["forbidden_command"] == "python3 -m adp.cli run"
    assert ap["single_agent_fallback"].startswith("Forbidden") and ap["template_fallback"].startswith("Forbidden")
    da = d["dual_agent"]
    assert da["flow"] == ["collect", "detect", "analyze_prepare", "agent_a", "agent_b", "verify_agents", "integration", "dual_ingest", "quality_gate", "delivery",
                          "human_gate", "log", "credit_record"]
    assert set(da["skipped_on_no_updates"]) <= set(da["flow"]) and {"FAILED_AGENT_A", "FAILED_AGENT_B", "FAILED_INTEGRATION"} <= set(da["failure_codes"])
    assert set(da["role_prompts"]) == {"agent", "integration"}
    rs = d["run_state"]
    assert rs["schema_version"] == "adp-run-state/v1" and rs["state_root"] == "evidence/runs" and rs["no_ai_outcome"] == "NO_AI_ANALYSIS"
    assert d["run_parameters"]["fields"] == ["WORKSPACE"] and "NO_UPDATES" in d["run_parameters"]["outcomes"]
    assert len(d["report_format"]) >= 1 and set(d) >= {"schedule", "repository", "session", "steps", "outcome_rules", "recovery", "credit_logging", "delivery"}


def test_the_cli_composes_checks_and_writes_outside_the_repository(tmp_path, capsys):
    assert cli.main(["scheduled-compose", "--package", "kiro", "--work", WORK, "--state-root", WORK + "/kiro-state", "--request-budget", "60",
                     "--out", str(tmp_path / "composed")]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["state_root"] == WORK + "/kiro-state" and out["commands"]["plan"][-2:] == ["--request-budget", "60"]
    assert sorted(os.listdir(tmp_path / "composed")) == ["agent-prompt.md", "composed.json", "integration-prompt.md"]
    assert "section T" in (tmp_path / "composed" / "agent-prompt.md").read_text(encoding="utf-8")
    assert cli.main(["scheduled-compose", "--package", "aidlc", "--work", WORK]) == 0


@pytest.mark.parametrize("extra", [["--request-budget", "11"], ["--request-budget", "1"], ["--state-root", "/work/state"], ["--state-root", WORK + "/other-state"],
                                   ["--out", os.path.join(ROOT, "scratch-out")]])
def test_the_cli_refuses_a_wrong_argument_and_writes_nothing(extra, capsys):
    assert cli.main(["scheduled-compose", "--package", "kiro", "--work", WORK] + extra) == 2
    assert "refused" in capsys.readouterr().err and not os.path.exists(os.path.join(ROOT, "scratch-out"))


def test_the_cli_refuses_a_relative_work_directory_and_arguments_for_a_package_without_parameters(capsys):
    assert cli.main(["scheduled-compose", "--package", "kiro", "--work", "relative/work"]) == 2
    assert cli.main(["scheduled-compose", "--package", "aidlc", "--work", WORK, "--request-budget", "60"]) == 2
    assert cli.main(["scheduled-compose", "--package", "../kiro", "--work", WORK]) == 2
    capsys.readouterr()


@pytest.mark.parametrize("name,fn", [
    ("state root of the shared state", lambda d: d["state_root"].update(path="<WORK>/state", argument="--state-root <WORK>/state")),
    ("state root outside WORK", lambda d: d["state_root"].update(path="/tmp/kiro-state", argument="--state-root /tmp/kiro-state")),
    ("state root traversal", lambda d: d["state_root"].update(path="<WORK>/../kiro-state", argument="--state-root <WORK>/../kiro-state")),
    ("budget zero", lambda d: d["request_budget"].update(value=0, argument="--request-budget 0")),
    ("budget as text", lambda d: d["request_budget"].update(value="10")),
    ("budget argument differs", lambda d: d["request_budget"].update(argument="--request-budget 20")),
    ("budget rule lost the source-acquisition meaning", lambda d: d["request_budget"].update(rule="ONE Run budget. BUDGET_CONFLICT.")),
    ("budget presented as a total limit", lambda d: d["request_budget"].update(rule="SOURCE-ACQUISITION BUDGET_CONFLICT total request limit")),
    ("plan arguments lost the budget", lambda d: d["cli_arguments"].update(plan="--package kiro --state-root <WORK>/kiro-state")),
    ("kiro-run arguments lost the state root", lambda d: d["cli_arguments"].update(**{"kiro-run": "--plan x"})),
    ("registered", lambda d: d.update(enabled=True)),
    ("status registered", lambda d: d.update(status="REGISTERED")),
    ("other package", lambda d: d.update(package="aidlc")),
    ("empty addition", lambda d: d["prompt_additions"].update(agent="  ")),
    ("missing addition", lambda d: d["prompt_additions"].pop("integration")),
    ("unknown command", lambda d: d["state_root"].update(every_command=["plan", "deliver"])),
    ("missing field", lambda d: d.pop("cli_arguments")),
])
def test_a_broken_parameter_file_is_refused_and_nothing_is_composed(clone, name, fn):
    _edit_params(clone, fn)
    with pytest.raises(SP.ParamsError):
        SP.compose("kiro", WORK, root=str(clone))


def test_a_common_prompt_that_lost_a_block_marker_is_refused(clone):
    p = clone / RUN_PROMPT_REL
    p.write_text(p.read_text(encoding="utf-8").replace("INTEGRATION PROMPT (step 11", "INTEGRATION (step 11"), encoding="utf-8")
    with pytest.raises(SP.ParamsError):
        SP.compose("kiro", WORK, root=str(clone))
    with pytest.raises(SP.ParamsError):
        SP.compose("aidlc", WORK, root=str(clone))


def test_write_refuses_a_directory_inside_the_repository():
    with pytest.raises(SP.ParamsError):
        SP.write(SP.compose("kiro", WORK), os.path.join(ROOT, "docs", "composed-out"))
    assert not os.path.exists(os.path.join(ROOT, "docs", "composed-out"))


def test_parameters_still_register_nothing_and_only_the_two_crew_sources_are_enabled():
    p = read_json(os.path.join(ROOT, PARAMS_REL))
    assert p["status"] == "NOT_REGISTERED" and p["enabled"] is False
    from adp.registry import Registry
    srcs = Registry.load().sources()
    assert sorted(s["source_id"] for s in srcs if s["package_id"] == "kiro" and s["enabled"]) == sorted(["kiro-crew-git-files", "kiro-crew-git-tags"] + list(KIRO_DEV_ENABLED))  # owner enablement 2026-12-19; no task is registered
    assert sum(1 for s in srcs if s["package_id"] == "aidlc" and s["enabled"]) == 4


# ------------------------------------------------------------------ C2: the budget is the source-acquisition hard limit

def test_the_budget_is_labelled_as_a_source_acquisition_limit_not_a_total():
    p = read_json(os.path.join(ROOT, PARAMS_REL))
    assert "SOURCE-ACQUISITION" in p["request_budget"]["rule"] and "not a limit on all requests" in p["request_budget"]["rule"]
    src = open(os.path.join(ROOT, "src", "adp", "cli.py"), encoding="utf-8").read()
    for line in (l for l in src.splitlines() if '"--request-budget"' in l and "sc_." not in l):
        assert "SOURCE-ACQUISITION" in line and "not a limit on all requests" in line, line
    for rel in ("docs/ops/scheduled-tasks/README.md", "docs/design/phase-2/wp8b-pilot-plan.md"):
        t = _text(rel)
        assert "SOURCE-ACQUISITION hard limit" in t and "It counts the measured request classes together" not in t, rel
    assert "SOURCE-ACQUISITION" in open(os.path.join(ROOT, "src", "adp", "kiro_cli.py"), encoding="utf-8").read()


def test_usage_report_keeps_requests_agent_launches_and_credits_apart():
    st = {"request_budget": 10, "requests_total": 9, "requests_by_class": {"source_acquisition": 5, "state_check": 3, "delivery": 1}}
    u = NS.usage_report(st, 4, 12.5)
    assert u == {"source_acquisition_hard_limit": 10, "source_acquisition_requests": 5, "state_check_requests": 3, "delivery_requests": 1,
                 "agent_launches": 4, "credits": 12.5, "limit_applies_to": "source_acquisition"}
    assert "total" not in u  # no summed "all requests" figure that the limit could be mistaken for


def test_usage_report_says_not_measured_never_zero():
    u = NS.usage_report({"request_budget": 10, "requests_total": 2, "requests_by_class": {"source_acquisition": 2}})
    assert u["state_check_requests"] == u["delivery_requests"] == u["agent_launches"] == u["credits"] == "NOT_MEASURED" and u["source_acquisition_requests"] == 2
    assert NS.usage_report({})["source_acquisition_requests"] == "NOT_MEASURED" and NS.usage_report({})["source_acquisition_hard_limit"] == "NOT_MEASURED"
    assert NS.usage_report({}, 0, 0)["agent_launches"] == 0 and NS.usage_report({}, 0, 0)["credits"] == 0  # a measured 0 is a real 0
    for bad in (-1, True, "3", 1.5):
        assert NS.usage_report({}, bad, None)["agent_launches"] == "NOT_MEASURED", bad
    for bad in (-0.1, True, "3"):
        assert NS.usage_report({}, None, bad)["credits"] == "NOT_MEASURED", bad


def test_kiro_run_json_reports_the_separate_fields_and_state_checks_use_the_limit_room(tmp_path, plan_env):
    from adp_helpers import NOW
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=40)
    cli._plan(a, NOW)
    rc, rep, ra = run_real(tmp_path, w, w.plan(), ApiOpener(w), state_root=a.state_root)
    u = rep["usage_report"]
    assert u["source_acquisition_hard_limit"] == 40 and u["limit_applies_to"] == "source_acquisition"
    assert isinstance(u["source_acquisition_requests"], int) and u["source_acquisition_requests"] > 0
    assert u["agent_launches"] == "NOT_MEASURED" and u["credits"] == "NOT_MEASURED" and u["delivery_requests"] == "NOT_MEASURED"
    assert rep["report"]["CREDITS"] == "NOT_MEASURED" and len(rep["report"]) == 14
    assert rep["request_scopes"]["by_class"]["source_acquisition"] == u["source_acquisition_requests"]


def test_kiro_run_reports_agent_launches_and_credits_only_when_measured(tmp_path, plan_env):
    import argparse
    from adp.util import write_json
    from test_adp_wp8a_realpath import DEFN
    from adp_helpers import NOW
    w, use = plan_env
    op = ApiOpener(w)
    use(op)
    a = plan_args(tmp_path, budget=40)
    cli._plan(a, NOW)
    p = os.path.join(str(tmp_path), "m-plan.json")
    write_json(p, w.plan())
    k = argparse.Namespace(plan=p, state_root=a.state_root, scheduled_definition=DEFN, mode="DRY_RUN", open_pr_branch=[], out=os.path.join(str(tmp_path), "m"),
                           agent_launches=3, credits=7.5)
    assert KC.run(k, cli._run_targets_verify, w.reg, NOW, None, w.loader, ApiOpener(w)) == 0
    rep = read_json(os.path.join(k.out, "kiro-run.json"))
    assert rep["usage_report"]["agent_launches"] == 3 and rep["usage_report"]["credits"] == 7.5 and rep["report"]["CREDITS"] == "7.5"
    assert rep["report"]["API_REQUESTS"] == "NOT_MEASURED"  # a credit figure never makes the request item a number


def test_the_budget_semantics_are_unchanged_fixed_once_and_no_source_request_over_the_limit(tmp_path):
    root = str(tmp_path / "kiro-state")
    st = _spend(root, 2, 2)
    assert st["request_budget"] == 2 and st["requests_by_class"]["source_acquisition"] == 2
    from adp import net_transport as NT
    from adp import kiro_run_state as KRS
    from adp_helpers import NOW
    _, _, used = NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 2, NOW)
    with pytest.raises(NT.NetError):
        NT.Budget(2, used).take()
    with pytest.raises(KRS.KiroRunStateError) as e:
        NS.open_run(root, KC.NET_SOURCE_ID, KC.NET_BUDGET_ID, 10, NOW)
    assert e.value.code == "BUDGET_CONFLICT"
