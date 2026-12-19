"""WP8-B C1: the Kiro product parameters are enforced at run time, not only composed on request.

plan, analyze-prepare, kiro-run (scheduled path) and deliver of package kiro load docs/ops/scheduled-task-parameters/kiro.json themselves and exit 2 with a
reason code when the composed record is missing, the state root or the request budget differs, or the composed prompts lack the prompt additions. Package
aidlc has no parameter file and is never affected. No socket and no subprocess: every refusal happens before the first request."""
import argparse
import json
import os

import pytest
from adp import cli
from adp import scheduled_params as SP
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

SCHED = os.path.join("docs", "ops", "scheduled-tasks", "kiro.json")


@pytest.fixture
def run(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    comp = tmp_path / "composed"
    assert cli.main(["scheduled-compose", "--package", "kiro", "--work", str(work), "--out", str(comp)]) == 0
    return {"work": str(work), "state": str(work / "kiro-state"), "composed": str(comp), "tmp": tmp_path}


def plan_argv(run, **kw):
    a = {"--state-root": run["state"], "--request-budget": "40", "--composed": run["composed"]}
    a.update(kw)
    argv = ["plan", "--package", "kiro", "--out", str(run["tmp"] / "plan"), "--scheduled-definition", SCHED]
    for k, v in a.items():
        if v is not None:
            argv += [k, v]
    return argv


def refused(argv, code, capsys):
    assert cli.main(argv) == 2
    err = capsys.readouterr().err
    assert "reason_code=%s" % code in err and "Nothing was requested" in err


@pytest.fixture
def reached(monkeypatch):
    """Replaces the commands that follow the check: a call proves that the parameter check passed."""
    calls = []
    for name in ("_plan", "_analyze_prepare"):
        if hasattr(cli, name):
            monkeypatch.setattr(cli, name, lambda a, now, _n=name: calls.append(_n) or 0)
    return calls


def test_a_valid_composed_run_passes_the_check_and_reaches_plan(run, reached):
    assert cli.main(plan_argv(run)) == 0 and reached == ["_plan"]


def test_forgetting_the_compose_step_is_refused(run, capsys, reached):
    refused(plan_argv(run, **{"--composed": None}), "PARAMS_NOT_COMPOSED", capsys)
    refused(plan_argv(run, **{"--composed": str(run["tmp"] / "never-composed")}), "PARAMS_NOT_COMPOSED", capsys)
    assert reached == []


def test_a_mismatched_request_budget_is_refused(run, capsys, reached):
    refused(plan_argv(run, **{"--request-budget": "5"}), "REQUEST_BUDGET_MISMATCH", capsys)
    refused(plan_argv(run, **{"--request-budget": "11"}), "REQUEST_BUDGET_MISMATCH", capsys)
    refused(plan_argv(run, **{"--request-budget": None}), "REQUEST_BUDGET_REQUIRED", capsys)  # plan fixes the budget: it must carry the parameter value
    assert reached == []


def test_a_mismatched_state_root_is_refused(run, capsys, reached):
    for bad in (os.path.join(run["work"], "kiro-other"), os.path.join(run["work"], "state"), os.path.join(run["work"], "kiro-state", "runs")):
        refused(plan_argv(run, **{"--state-root": bad}), "STATE_ROOT_MISMATCH", capsys)
    assert reached == []


def test_a_composed_record_for_another_work_directory_is_refused(run, tmp_path, capsys, reached):
    other = tmp_path / "other"
    other.mkdir()
    refused(plan_argv(run, **{"--state-root": str(other / "kiro-state")}), "PARAMS_NOT_COMPOSED", capsys)
    assert reached == []


@pytest.mark.parametrize("name", ["agent-prompt.md", "integration-prompt.md"])
def test_composed_prompts_without_the_additions_are_refused(run, name, capsys, reached):
    p = os.path.join(run["composed"], name)
    text = open(p, encoding="utf-8").read()
    assert "section T" in text
    open(p, "w", encoding="utf-8").write(text.split("\n\nADDITIONAL INSTRUCTIONS")[0] + "\n")  # the generic prompt: what a forgotten transcription leaves
    refused(plan_argv(run), "PROMPT_ADDITIONS_ABSENT", capsys)
    assert reached == []


def test_analyze_prepare_and_kiro_run_are_checked_too(run, capsys, reached):
    ap = ["analyze-prepare", "--package", "kiro", "--out", str(run["tmp"] / "a"), "--scheduled-definition", SCHED, "--run-decision", "x.json", "--state-root", run["state"]]
    refused(ap, "PARAMS_NOT_COMPOSED", capsys)
    refused(ap + ["--composed", run["composed"], "--request-budget", "3"], "REQUEST_BUDGET_MISMATCH", capsys)
    cli.main(ap + ["--composed", run["composed"]])  # passes the check (the budget may be absent after plan: the stored one applies) and then fails on the missing decision file
    err = capsys.readouterr().err
    assert "reason_code" not in err and "x.json" in err
    kr = ["kiro-run", "--plan", "missing.json", "--scheduled-definition", SCHED, "--out", str(run["tmp"] / "o")]
    refused(kr + ["--state-root", run["state"]], "PARAMS_NOT_COMPOSED", capsys)
    refused(kr + ["--state-root", os.path.join(run["work"], "kiro-x"), "--composed", run["composed"]], "STATE_ROOT_MISMATCH", capsys)
    refused(kr + ["--state-root", run["state"], "--composed", run["composed"], "--request-budget", "9"], "REQUEST_BUDGET_MISMATCH", capsys)


def test_deliver_is_checked_through_the_state_dir(run, capsys):
    def ns(**kw):
        return argparse.Namespace(**dict({"cmd": "deliver", "state_dir": os.path.join(run["state"], "runs"), "composed": run["composed"], "manual_run": False}, **kw))
    assert cli._enforce_params(ns()) == 0
    for kw, code in (({"composed": None}, "PARAMS_NOT_COMPOSED"), ({"state_dir": os.path.join(run["work"], "state")}, "STATE_ROOT_MISMATCH"), ({"state_dir": None}, "STATE_ROOT_MISMATCH")):
        assert cli._enforce_params(ns(**kw)) == 2
        assert "reason_code=%s" % code in capsys.readouterr().err


def test_the_explicit_manual_mode_and_a_run_without_a_scheduled_definition_are_not_enforced(run, reached):
    assert cli.main(plan_argv(run, **{"--composed": None, "--request-budget": "3", "--state-root": "/x/kiro-any"}) + ["--manual-run"]) == 0
    argv = plan_argv(run, **{"--composed": None})
    del argv[argv.index("--scheduled-definition"):argv.index("--scheduled-definition") + 2]  # documented: without the definition the run is manual
    assert cli.main(argv) == 0 and reached == ["_plan", "_plan"]


def test_aidlc_is_unaffected(run, monkeypatch, reached):
    calls = []
    monkeypatch.setattr(SP, "enforce", lambda *a, **k: calls.append(a))
    assert SP.load("aidlc") is None
    assert cli.main(["plan", "--package", "aidlc", "--out", str(run["tmp"] / "p"), "--scheduled-definition", os.path.join("docs", "ops", "scheduled-tasks", "aidlc.json")]) == 0
    assert calls == [] and reached == ["_plan"]  # the parameter check is never called for another package
    monkeypatch.undo()
    assert SP.enforce("aidlc", "plan", None, None, None) is None and SP.enforce("aidlc", "plan", "/x/state", 99, "/nowhere") is None


def test_the_kiro_definition_carries_the_compose_step_and_stays_unregistered():
    d = json.load(open(os.path.join(SP.REPO_ROOT, SCHED), encoding="utf-8"))
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False
    pp = d["run_parameters"]["product_parameters"]
    assert "scheduled-compose --package kiro" in pp["compose_step"]["command"] and "--composed" in pp["arguments_added_to_the_common_commands"]["plan"]
    assert set(pp["runtime_enforcement"]["reason_codes"]) == {"STATE_ROOT_MISMATCH", "REQUEST_BUDGET_MISMATCH", "REQUEST_BUDGET_REQUIRED", "PARAMS_NOT_COMPOSED", "PROMPT_ADDITIONS_ABSENT"}
    assert "product_parameters" not in json.dumps(json.load(open(os.path.join(SP.REPO_ROOT, "docs", "ops", "scheduled-tasks", "aidlc.json"), encoding="utf-8")))


def test_deliver_without_the_composed_parameters_is_refused_after_the_delivery_contract(run, monkeypatch, capsys):
    from adp import kiro_cli as KC
    from adp.util import utc_now
    monkeypatch.setattr(KC, "deliver_guard", lambda a, reg, now: [])  # the delivery contract passes: only the product parameters are in question
    a = argparse.Namespace(package="kiro", out=str(run["tmp"]), repo="x/y", execute=False, expect_dual=True, state_dir=os.path.join(run["state"], "runs"),
                           local_enable=False, state_keys_plan=None, composed=None, manual_run=False)
    assert cli._deliver(a, utc_now()) == 2
    err = capsys.readouterr().err
    assert "reason_code=PARAMS_NOT_COMPOSED" in err and "Nothing was requested" in err
