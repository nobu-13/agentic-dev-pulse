"""WP12 unified daily Scheduled Task: definition, AI-DLC equivalence, Kiro budgets and caps, package failure isolation. Fake runners only."""
import json
import os
import re
from pathlib import Path

import pytest

from adp import cli
from adp import scheduled as S
from adp import scheduled_params as SP

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
WORK = "/tmp/adp-daily-work"
DAILY = json.loads((SCHED / "daily.json").read_text(encoding="utf-8"))


def _def(p):
    return json.loads((SCHED / (p + ".json")).read_text(encoding="utf-8"))


def test_daily_definition_is_inert_and_scheduled_at_0600_jst():
    assert DAILY["schema_version"] == "adp-scheduled-task-definition/v3"
    assert DAILY["status"] == "NOT_REGISTERED" and DAILY["enabled"] is False
    assert DAILY["name"] == "Agentic Dev Pulse - Daily Update"
    assert DAILY["schedule"]["cron"] == "0 21 * * *" and DAILY["schedule"]["timezone"] == "UTC"
    assert _def("aidlc")["schedule"]["cron"] == _def("kiro")["schedule"]["cron"] == DAILY["schedule"]["cron"]
    for f in ("daily.json", "daily-run-prompt.md", "daily-registration-prompt.md", "README.md"):
        assert "\u2014" not in (SCHED / f).read_text(encoding="utf-8")


def test_registration_text_fits_the_form_and_names_both_documents():
    t = (SCHED / "daily-registration-prompt.md").read_text(encoding="utf-8")
    block = t.split("```text\n")[1].split("```")[0]
    assert len(block) < 10000
    assert "daily-run-prompt.md" in block and "NO_UPDATES" in block and "CARRIED_OVER" in block


def test_packages_are_discovered_and_ordered():
    assert SP.discover_packages() == ["aidlc", "kiro"]


def test_future_package_joins_automatically(tmp_path):
    root = tmp_path
    (root / "docs/ops/scheduled-tasks").mkdir(parents=True)
    (root / "docs/ops/scheduled-tasks/daily.json").write_text(json.dumps({"package_order": ["kiro", "aidlc"]}))
    for p in ("aidlc", "kiro", "newpkg"):
        (root / "packages" / p).mkdir(parents=True)
        (root / "packages" / p / "package.json").write_text(json.dumps({"id": p, "max_updates_per_session": 5}))
    assert SP.discover_packages(root) == ["kiro", "aidlc", "newpkg"]
    entries = {e["package"]: e for e in SP.daily_plan(WORK, root)}
    assert entries["newpkg"]["problem"] == "DEFINITION_MISSING"  # only that package is affected


def test_aidlc_through_unified_definition_equals_aidlc_json():
    e = {x["package"]: x for x in SP.daily_plan(WORK)}["aidlc"]
    d = _def("aidlc")
    assert e["problem"] is None and e["definition"] == "docs/ops/scheduled-tasks/aidlc.json"
    assert e["session_cap"] == d["session"]["session_cap"] == 3 and e["max_updates_per_session"] == 5
    assert e["commands"] == {} and e["state_root"] is None and e["request_budget"] is None and e["product_parameters"] is False
    comp = SP.compose("aidlc", WORK)
    common = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    _h, agent, integ, _t = SP._blocks(common)
    assert comp["agent_prompt"] == agent and comp["integration_prompt"] == integ  # byte for byte the common blocks
    # the commands a run issues for aidlc are those of run-prompt.md with <PACKAGE>.json; daily.json never replaces the sub-definition
    text = common
    for cmd in ("plan", "run-state-decide", "analyze-prepare"):
        for m in re.finditer(r"python3 -m adp\.cli %s([^`]*)`" % cmd, text):
            assert "--scheduled-definition docs/ops/scheduled-tasks/<PACKAGE>.json" in m.group(1)
            assert "daily.json" not in m.group(1)
    assert "daily.json" not in text


def test_kiro_budgets_and_caps_through_unified_definition():
    e = {x["package"]: x for x in SP.daily_plan(WORK)}["kiro"]
    assert e["problem"] is None
    assert e["session_cap"] == 3 and e["max_updates_per_session"] == 5 and e["request_budget"] == 40
    assert e["state_root"] == WORK + "/kiro-state"
    assert e["commands"]["plan"] == ["--state-root", WORK + "/kiro-state", "--request-budget", "40"]
    assert DAILY["budgets"]["kiro"]["request_budget"] == 40 and DAILY["budgets"]["kiro"]["session_cap"] == 3
    assert DAILY["budgets"]["aidlc"]["session_cap"] == 3 and DAILY["budgets"]["max_deliveries_per_run"] == 1


def test_scheduled_daily_plan_cli(capsys):
    assert cli.main(["scheduled-daily-plan", "--work", WORK]) == 0
    out = json.loads(capsys.readouterr().out)
    assert [x["package"] for x in out] == ["aidlc", "kiro"]
    assert cli.main(["scheduled-daily-plan", "--work", "relative"]) == 2


def test_daily_definition_passes_target_verification():
    assert S.verify_target(DAILY, "nobu-13/agentic-dev-pulse") == []
    assert S.verify_target(DAILY, "awslabs/aidlc-workflows") != []


class Fake:
    def __init__(self, updates, fail=()):
        self.updates, self.fail, self.calls, self.delivered = updates, set(fail), [], False

    def __call__(self, package, stage):
        if (package, stage) in self.fail:
            self.calls.append((package, stage))
            raise RuntimeError("boom")
        self.calls.append((package, stage))
        if stage == "detect":
            return {"updates": self.updates.get(package, 0)}
        if stage == "deliver":
            was, self.delivered = self.delivered, True
            return {"outcome": "CARRIED_OVER" if was else "SUCCESS_DRAFT_PR_READY"}
        return {}


def _entries():
    return SP.daily_plan(WORK)


def test_no_updates_means_no_ai_analysis():
    f = Fake({})
    out = SP.run_daily(_entries(), f)
    assert out["aidlc"] == {"outcome": "NO_UPDATES", "detail": "NO_AI_ANALYSIS"} and out["kiro"]["outcome"] == "NO_UPDATES"
    assert not [c for c in f.calls if c[1] in ("analyze", "deliver")]


def test_failure_of_one_package_does_not_stop_the_other():
    f = Fake({"aidlc": 1, "kiro": 2}, fail={("aidlc", "analyze")})
    out = SP.run_daily(_entries(), f)
    assert out["aidlc"]["outcome"] == "FAILED" and out["aidlc"]["detail"] == "RuntimeError"
    assert out["kiro"]["outcome"] == "SUCCESS_DRAFT_PR_READY"
    assert ("kiro", "analyze") in f.calls and ("kiro", "deliver") in f.calls and ("aidlc", "deliver") not in f.calls


def test_detect_failure_isolated_and_only_updated_package_analyzed():
    f = Fake({"kiro": 1}, fail={("aidlc", "detect")})
    out = SP.run_daily(_entries(), f)
    assert out["aidlc"]["outcome"] == "FAILED" and out["kiro"]["outcome"] == "SUCCESS_DRAFT_PR_READY"
    assert ("aidlc", "analyze") not in f.calls


def test_delivery_is_serial_in_package_order_and_second_is_carried_over():
    f = Fake({"aidlc": 1, "kiro": 1})
    out = SP.run_daily(_entries(), f)
    deliveries = [c for c in f.calls if c[1] == "deliver"]
    assert deliveries == [("aidlc", "deliver"), ("kiro", "deliver")]
    assert f.calls.index(("kiro", "analyze")) < f.calls.index(("aidlc", "deliver"))  # analysis first, delivery after
    assert out["aidlc"]["outcome"] == "SUCCESS_DRAFT_PR_READY" and out["kiro"]["outcome"] == "CARRIED_OVER"


def test_delivery_failure_isolated():
    f = Fake({"aidlc": 1, "kiro": 1}, fail={("aidlc", "deliver")})
    out = SP.run_daily(_entries(), f)
    assert out["aidlc"]["outcome"] == "FAILED" and out["kiro"]["outcome"] == "SUCCESS_DRAFT_PR_READY"


def test_missing_definition_is_that_packages_failure_only():
    es = _entries()
    es[0] = dict(es[0], problem="DEFINITION_MISSING")
    out = SP.run_daily(es, Fake({"kiro": 1}))
    assert out["aidlc"] == {"outcome": "FAILED", "detail": "DEFINITION_MISSING"} and out["kiro"]["outcome"] == "SUCCESS_DRAFT_PR_READY"


def test_open_pr_constraint_is_global_in_code():
    from adp import delivery_run as DR
    src = (ROOT / "src" / "adp" / "delivery_run.py").read_text(encoding="utf-8")
    assert DR.CARRY_OPEN_PR == "SHARED_INDEX_OPEN_PR" and "set(open_prs or ()) - {mine}" in src
    assert "package" not in src.split("others_open = ")[1].split("\n")[0]


def test_package_outcomes_match_daily_definition():
    assert list(SP.PACKAGE_OUTCOMES) == DAILY["execution"]["package_outcomes"]


@pytest.mark.parametrize("returned", [{"outcome": "CI_FAILED"}, {"outcome": "WHATEVER"}, {}, {"outcome": "ANALYZED"}, {"outcome": "DELIVERED"}])
def test_unknown_or_failed_deliver_outcome_is_not_delivered(returned):
    def runner(package, stage):
        if stage == "detect":
            return {"updates": 1}
        return returned if stage == "deliver" else {}
    out = SP.run_daily([{"package": "kiro"}], runner)
    assert out["kiro"]["outcome"] == "FAILED"


@pytest.mark.parametrize("o", ["SUCCESS_DRAFT_PR_READY", "CI_PENDING", "CARRIED_OVER", "INCOMPLETE"])
def test_known_deliver_outcomes_pass_through(o):
    out = SP.run_daily([{"package": "kiro"}], lambda p, s: {"updates": 1} if s == "detect" else ({"outcome": o} if s == "deliver" else {}))
    assert out["kiro"]["outcome"] == o


def test_kiro_definition_and_readme_state_budget_40():
    k = (SCHED / "kiro.json").read_text(encoding="utf-8")
    assert "--request-budget 10" not in k and k.count("--request-budget 40") == 2
    assert "`--request-budget`, 10)" not in (SCHED / "README.md").read_text(encoding="utf-8")
