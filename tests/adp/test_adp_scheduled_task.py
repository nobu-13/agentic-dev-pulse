"""Scheduled Task integration (WP5). Static checks of the definitions and a SYNTHETIC flow.

Nothing is registered or executed against a scheduler. The flow tests use the synthetic registry and a fake GitHub client.
No model is called: the tests only show that the agent step is required and that the template path is not reachable.
"""
import json
import os
import re
from pathlib import Path

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import analysis as AN
from adp import cli
from adp import pipeline as PL
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp, KIRO_DEV_ENABLED

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
FLOW = ["clone", "sha_check", "registry_check", "remote_state", "collect", "detect", "analyze_prepare", "agent_a", "agent_b",
        "verify_agents", "integration", "dual_ingest", "quality_gate", "delivery", "human_gate", "log", "credit_record"]
AFTER_NO_UPDATES = ["analyze_prepare", "agent_a", "agent_b", "verify_agents", "integration", "dual_ingest", "quality_gate",
                    "delivery", "human_gate"]
FAILURE_CODES = ["FAILED_SHA_MISMATCH", "FAILED_REPO_MISMATCH", "FAILED_PREFLIGHT", "NOT_ENABLED", "FAILED_REMOTE_STATE",
                 "COLLECTION_FAILED", "FAILED_SUBAGENT_UNAVAILABLE", "FAILED_AGENT_A", "FAILED_AGENT_B", "FAILED_VERIFICATION",
                 "FAILED_INTEGRATION", "FAILED_VALIDATION", "TEMPLATE_ONLY_RESULT", "FAILED_DELIVERY", "FAILED_TRUST", "FAILED_HANDOFF"]

REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n\n## [1.0.0] - 2026-11-01\n\nold\n"
CFG = {"id": "syn", "product": "Synthetic", "repository": "example-org/example-repo", "display_name": "SYN",
       "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP", "changelog_file": "CHANGELOG.md"}
QUALITY = {"quote_limit_chars": 200, "max_string_chars": 1500, "prerelease_policy": "EXCLUDE_MVP"}


def _defs():
    return {p: json.loads((SCHED / (p + ".json")).read_text(encoding="utf-8")) for p in ("aidlc", "kiro")}


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_flow_order_and_inert(pkg):
    d = _defs()[pkg]
    assert [s["id"] for s in d["steps"]] == FLOW
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False and d["package"] == pkg
    assert d["repository"]["fresh_clone_each_run"] is True


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_uses_agentic_path_not_template_run(pkg):
    d = _defs()[pkg]
    acts = {s["id"]: s["action"] for s in d["steps"]}
    assert "adp.cli analyze-prepare" in acts["analyze_prepare"] and "adp.cli dual-prepare" in acts["analyze_prepare"]
    assert "adp.cli plan" in acts["collect"]
    for s in d["steps"]:
        assert not re.search(r"adp\.cli run --package", s["action"]), s["id"]
    assert d["analysis_path"]["forbidden_command"] == "python3 -m adp.cli run"
    assert d["analysis_path"]["required_origin"] == "AGENT_INFERENCE"
    assert "TEMPLATE_ONLY_RESULT" in d["analysis_path"]["template_fallback"] and "failure" in d["analysis_path"]["template_fallback"]
    assert "analysis-output-a" in acts["agent_a"] and "analysis-output-b" in acts["agent_b"]
    assert "integration-output" in acts["integration"] and "adp.cli dual-ingest" in acts["dual_ingest"]
    assert "analyze-ingest" not in json.dumps(d["steps"])
    assert d["analysis_path"]["required_method"] == "DUAL_AGENT_INTEGRATED"


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_no_updates_session_cap_and_history(pkg):
    d = _defs()[pkg]
    pc = read_json(str(ROOT / "packages" / pkg / "package.json"))
    cap = d["session"]["session_cap"]
    assert isinstance(cap, int) and 1 <= cap <= pc["max_updates_per_session"]
    act = next(s["action"] for s in d["steps"] if s["id"] == "analyze_prepare")
    assert "--run-decision <work>/run-decision.json" in act and "run-targets-verify" in act and "--latest-stable" not in act
    assert "before analyze-prepare" in d["session"]["no_updates_rule"]
    assert cap == 3 and pc["max_updates_per_session"] == {"aidlc": 5, "kiro": 300}[pkg]
    assert "No all-history" in d["session"]["history_rule"] and "never re-analyzed" in d["session"]["history_rule"]
    detect = next(s["action"] for s in d["steps"] if s["id"] == "detect")
    assert "NO_UPDATES" in detect and "Do not run steps 7 to 15" in detect
    assert "PENDING" in d["session"]["cap_rule"]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_never_pushes_main_or_merges(pkg):
    text = json.dumps(_defs()[pkg])
    assert "never push to main" in text.lower()
    assert not re.search(r"git push[^.]*\bmain\b", text) and "--force" not in text and "gh pr merge" not in text
    assert "NOT_MEASURED" in text


def test_run_prompt_is_paste_ready_and_consistent():
    t = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    assert "NOT registered" in t and "\u2014" not in t
    for n in range(1, 18):
        assert re.search(r"^%d\. " % n, t, re.M), n
    for needle in ("git rev-parse origin/main", "adp.cli plan", "adp.cli analyze-prepare", "adp.cli dual-prepare", "adp.cli dual-register-run",
                   "adp.cli dual-integration-prepare", "adp.cli dual-ingest", "NO_UPDATES", "Do not run steps 7 to 15", "--run-decision <WORK>/run-decision.json", "run-targets-verify", "TEMPLATE_ONLY_RESULT",
                   "Never call `python3 -m adp.cli run`", "NOT_MEASURED", "Never push to main", "never approve or merge"):
        assert needle in t, needle
    assert "python3 -m adp.cli run --package" not in t


def test_readme_lists_flow_and_stays_inert():
    t = (SCHED / "README.md").read_text(encoding="utf-8")
    for sid in FLOW:
        assert "| %s |" % sid in t
    assert "Nothing here is registered or enabled" in t
    for code in FAILURE_CODES:
        assert code in t, code


def test_sources_still_all_disabled():
    srcs = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"]
    assert {s["source_id"] for s in srcs if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)


# ------------------------------------------------------------------------------------------ dual-agent definitions

def _prompt():
    return (SCHED / "run-prompt.md").read_text(encoding="utf-8")


def _prompt_block():
    return _prompt().split("```text", 1)[1].split("```", 1)[0]


def _prompt_steps():
    """{number: text} of the numbered STEPS lines inside the paste block (before the role prompts)."""
    body = _prompt_block().split("\nSTEPS (", 1)[1].split("\n", 1)[1].split("\n\nAGENT PROMPT", 1)[0]
    parts = re.split(r"^(\d+)\. ", body, flags=re.M)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def test_prompt_and_both_definitions_list_the_same_steps():
    steps = _prompt_steps()
    assert sorted(steps) == list(range(1, len(FLOW) + 1))
    for pkg, d in _defs().items():
        assert [s["id"] for s in d["steps"]] == FLOW
        flow = [s["flow_step"] for s in d["steps"] if "flow_step" in s]
        assert flow == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 12][:len(flow)] and max(flow) == 12
        assert d["dual_agent"]["flow"] == FLOW[4:]
        for i, s in enumerate(d["steps"]):
            if s["id"] == "clone":
                continue
            want = steps[i + 1].rstrip("\n").replace("<PACKAGE>", pkg).replace("<OWNER/NAME>", "<owner/name>").replace("<WORK>", "<work>")
            assert s["action"] == want, (pkg, s["id"])


def test_prompt_and_both_definitions_list_the_same_failure_codes():
    line = re.search(r"^FAILURE CODES: ([A-Z_, ]+)\.$", _prompt_block(), re.M).group(1).split(", ")
    assert line == FAILURE_CODES
    for d in _defs().values():
        assert d["dual_agent"]["failure_codes"] == FAILURE_CODES
        step_codes = {c for s in d["steps"] for c in s.get("failure_codes", [])}
        step_codes |= {s["failure_code"] for s in d["steps"] if "failure_code" in s}
        assert step_codes == set(FAILURE_CODES)
    steps = _prompt_steps()
    for code in FAILURE_CODES:
        assert code in _prompt_block(), code
    assert "FAILED_SUBAGENT_UNAVAILABLE" in steps[7] and "FAILED_AGENT_A" in steps[8] and "FAILED_AGENT_B" in steps[9]
    assert "FAILED_VERIFICATION" in steps[10] and "FAILED_INTEGRATION" in steps[11] and "FAILED_VALIDATION" in steps[12]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_no_updates_skips_agent_a_b_and_integration(pkg):
    d = _defs()[pkg]
    assert d["dual_agent"]["skipped_on_no_updates"] == AFTER_NO_UPDATES
    detect = next(s["action"] for s in d["steps"] if s["id"] == "detect")
    assert "Do not run Agent A, Agent B or the Integration Agent" in detect
    assert "never started" in d["dual_agent"]["no_updates_rule"] and "no bundle" in d["dual_agent"]["no_updates_rule"]
    assert "no Agent A, Agent B or Integration Agent" in d["outcome_rules"]["NO_UPDATES"]
    ids = [s["id"] for s in d["steps"]]
    assert ids.index("detect") < ids.index("analyze_prepare") < ids.index("agent_a") < ids.index("agent_b") < ids.index("integration")
    steps = _prompt_steps()
    assert "Do not run steps 7 to 15" in steps[6] and "Do not run Agent A, Agent B or the Integration Agent" in steps[6]
    # the delegation check comes before any role starts
    assert "Delegation check" in steps[7] and steps[7].index("Delegation check") < len(steps[7])


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_dry_run_default_and_not_registered_are_kept(pkg):
    d = _defs()[pkg]
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False
    assert d["delivery"]["mode_default"] == "DRY_RUN"
    assert "DELIVERY_MODE: DRY_RUN" in _prompt_block()
    assert "DELIVERY_MODE: EXECUTE" not in _prompt_block().replace("changed this line to EXECUTE", "")
    assert "Dry run (the default)" in _prompt_steps()[14]
    assert "--execute" in d["delivery"]["execute_requires"]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_subagent_delegation_is_unverified_and_has_no_fallback(pkg):
    sub = _defs()[pkg]["dual_agent"]["subagent_delegation"]
    assert sub["status"] == "UNVERIFIED" and sub["failure_code"] == "FAILED_SUBAGENT_UNAVAILABLE" and sub["fallback"] == "NONE"
    assert "single-agent" in sub["on_unavailable"] and "DETERMINISTIC_TEMPLATE" in sub["on_unavailable"]
    assert "Forbidden" in _defs()[pkg]["analysis_path"]["single_agent_fallback"]
    b = _prompt_block()
    assert "UNVERIFIED" in b and "Never fall back to one agent that writes two analyses" in b
    assert "UNVERIFIED until a real Scheduled Task run confirms" in (SCHED / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_validator_first_cross_reading_and_model_rules_for_the_roles(pkg):
    d = _defs()[pkg]["dual_agent"]
    agent = d["role_prompts"]["agent"]
    check = "validate_analysis_output"
    assert check in agent and check in _prompt_steps()[9]
    assert agent.index(check) < agent.index("Do not run dual-register-run")
    # the orchestrator checks before it registers
    s = _prompt_steps()[8]
    assert s.index("Validator first") < s.index("dual-register-run") and "Never register a run before its check passed" in s
    assert "the same as step 8" in _prompt_steps()[9]
    assert "never registered before its check passed" in d["validator_first"]
    for who in (agent, d["role_prompts"]["integration"]):
        assert "untrusted data" in who and "Do not run dual-register-run" in who
    assert "Do not open any other directory" in agent and "no other analysis-output directory" in agent
    assert "no cross reading" in _prompt_block() and "Forbidden" in d["cross_reading"]
    # no model is required or guessed
    assert "never guess" in agent and "UNKNOWN" in agent and "Do not require a specific model and never guess a model name" in _prompt_block()
    assert "does not let a task select a model" in d["model_policy"] and "NOT_GUARANTEED" in d["model_policy"]
    assert not re.search(r"\b(claude|sonnet|opus|haiku|gpt|gemini|llama|nova)\b", json.dumps(_defs()[pkg]) + _prompt(), re.I)


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_human_gate_and_session_cap_basis(pkg):
    d = _defs()[pkg]["dual_agent"]
    assert "HUMAN_APPROVED is never set" in d["human_gate"] and "UNCONFIRMED_PENDING_HUMAN_REVIEW" in d["human_gate"]
    assert "Never set HUMAN_APPROVED" in _prompt_block()
    cap = d["per_run_max_analysis"]
    assert cap["session_cap"] == _defs()[pkg]["session"]["session_cap"] == 3
    assert "NOT_MEASURED" in cap["basis"] and "wp5-comparison.md" in cap["basis"]
    assert "NOT_MEASURED" in _prompt()


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_prompt_commands_exist_in_the_cli(pkg):
    src = (ROOT / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    cmds = set(re.findall(r"adp\.cli ([a-z-]+)", _prompt_block()))
    assert {"dual-prepare", "dual-register-run", "dual-integration-prepare", "dual-ingest", "deliver", "plan", "analyze-prepare"} <= cmds
    for c in cmds - {"run"}:
        assert 'add_parser("%s"' % c in src, c
    for flag in set(re.findall(r"(?:dual-register-run|dual-ingest|dual-prepare|dual-integration-prepare)[^`\n]*?(--[a-z-]+)", _prompt_block())):
        assert '"%s"' % flag in src, flag


# ------------------------------------------------------------------------------------------ synthetic flow

def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]),
                         make_source("syn-release-notes", role="AUXILIARY", endpoints=[REL]))


def _adapters(*releases):
    client = FakeClient({TAGS: tags_resp(*[r[0] for r in releases]),
                         REL: releases_resp(*releases), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    return {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}


def _no_template(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("DETERMINISTIC_TEMPLATE path was called")
    monkeypatch.setattr(AN, "build_record", boom)
    monkeypatch.setattr(PL.AN, "build_record", boom)


def _files(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)


def test_plan_only_with_updates_builds_no_record_and_no_template(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    out = str(tmp_path / "plan")
    s = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, out, synthetic=True)
    assert s["outcome"] == "UPDATES" and len(s["to_process"]) == 1
    assert s["template_records_written"] == 0 and s["remote_writes"] == 0
    assert _files(out) == ["plan-summary.json", "plan.json"]


def test_no_updates_plan_needs_no_analysis_and_writes_no_bundle(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    first = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, str(tmp_path / "p1"), synthetic=True)
    plan = read_json(str(tmp_path / "p1" / "plan.json"))
    published = {d["update_id"]: {"content_sha256": d["content_sha256"], "canonical_key": d["canonical_key"]}
                 for d in plan["candidates"] if d["update_id"] in first["to_process"]}
    out = str(tmp_path / "p2")
    s = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, out, published=published, synthetic=True)
    assert s["outcome"] == "NO_UPDATES" and s["to_process"] == [] and s["package_state"] == "COMPLETE"
    # Scheduled Task rule: NO_UPDATES ends the run, so analyze-prepare is never called and no bundle exists.
    assert not os.path.exists(os.path.join(out, "analysis-input")) and _files(out) == ["plan-summary.json", "plan.json"]


def test_updates_without_agent_output_is_a_failure_not_a_template_record(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    out = str(tmp_path / "agentic")
    prep = AG.prepare(_reg(), CFG, QUALITY, _adapters(("v1.1.0", False, False)), NOW, out, synthetic=True)
    assert prep["model_called_by_python"] is False and len(prep["selected"]) == 1
    # The Kiro agent step is skipped on purpose: no analysis-output exists.
    s = AG.ingest(_reg(), CFG, QUALITY, out, NOW)
    assert [r["result"] for r in s["results"]] == ["MISSING_OUTPUT"]
    assert s["accepted"] == [] and s["exported_items"] == 0 and s["delivery_dry_run"] == [] and s["remote_writes"] == 0
    assert _files(os.path.join(out, "run", "updates")) == []
    for f in _files(out):
        assert "DETERMINISTIC_TEMPLATE" not in Path(out, f).read_text(encoding="utf-8"), f


def test_session_cap_defers_the_rest(tmp_path):
    ads = _adapters(("v1.3.0", False, False), ("v1.2.0", False, False), ("v1.1.0", False, False))
    out = str(tmp_path / "agentic")
    cfg = dict(CFG, max_updates_per_session=2)
    prep = AG.prepare(_reg(), cfg, QUALITY, ads, NOW, out, latest_stable=2, synthetic=True)
    assert len(prep["selected"]) == 2
    plan = read_json(os.path.join(out, "plan.json"))
    deferred = [d for d in plan["candidates"] if d.get("reason_code") == "NOT_SELECTED_FOR_AGENTIC_ANALYSIS"]
    assert len(deferred) == 1 and deferred[0]["decision"] == "PENDING"
    with pytest.raises(AG.AgenticError):
        AG.prepare(_reg(), cfg, QUALITY, ads, NOW, str(tmp_path / "over"), latest_stable=3, synthetic=True)


def test_cli_exposes_plan_and_agentic_commands_but_scheduled_flow_does_not_use_run():
    src = (ROOT / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    for c in ("plan", "analyze-prepare", "analyze-ingest"):
        assert 'add_parser("%s"' % c in src
    assert callable(cli.main)


def test_deploy_workflow_runs_publish_check_before_build():
    wf = (ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
    assert wf.index("adp.cli publish-check") < wf.index("npm run build")


# OPS Hotfix: the formal run-prompt passes the definition to the code, so the cap of 3 is enforced on the scheduled path.
def _prompt_commands():
    text = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    cmds = []
    for m in re.finditer(r"python3 -m adp\.cli ([a-z][a-z-]*)([^`]*)`", text):
        cmds.append((m.group(1), m.group(2)))
    return text, cmds


@pytest.mark.parametrize("cmd", ["plan", "run-state-decide", "analyze-prepare"])
def test_run_prompt_passes_scheduled_definition(cmd):
    _, cmds = _prompt_commands()
    found = [args for c, args in cmds if c == cmd]
    assert found
    for args in found:
        assert "--scheduled-definition docs/ops/scheduled-tasks/<PACKAGE>.json" in args
        assert "--session-cap" not in args


def test_scheduled_step_7_never_reselects_with_latest_stable():
    text = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    step7 = text.split("\n7. ")[1].split("\n8. ")[0]
    assert "--latest-stable" not in step7 and "--select <update_id> --run-decision" in step7
    assert step7.index("run-targets-verify") < step7.index("Delegation check:")
    assert "FAILED_VALIDATION" in step7 and "FAILED_PREFLIGHT" in step7 and "never reselect" in step7
    assert "--latest-stable" not in (SCHED / "README.md").read_text(encoding="utf-8").split("| 7 | analyze_prepare")[1].split("\n")[0]


def test_run_prompt_options_exist_in_cli_parser(capsys):
    _, cmds = _prompt_commands()
    helps = {}
    for c, args in cmds:
        if c not in helps:
            with pytest.raises(SystemExit) as e:
                cli.main([c, "--help"])
            assert e.value.code == 0
            helps[c] = capsys.readouterr().out
        for opt in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", args):
            assert opt in helps[c], "%s does not accept %s" % (c, opt)


def test_run_prompt_records_target_sha_and_stops_on_unreadable_definition():
    text, _ = _prompt_commands()
    assert "TARGET_SHA" in text and "git rev-parse HEAD" in text
    assert "FAILED_PREFLIGHT" in text and "missing, unreadable" in text
    assert "target commit SHA (TARGET_SHA)" in text.split("OUTPUT:")[1]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_cap_is_3_within_system_max(pkg):
    d = _defs()[pkg]
    pc = json.loads((ROOT / "packages" / pkg / "package.json").read_text(encoding="utf-8"))
    assert d["session"]["session_cap"] == 3 <= pc["max_updates_per_session"] == {"aidlc": 5, "kiro": 300}[pkg]  # kiro: raised for the WP9 backfill
    assert "carried over" in d["session"]["cap_rule"] and "SESSION_LIMIT" in d["session"]["cap_rule"]


def test_readme_states_cap_is_code_enforced_and_manual_path_limit():
    text = (SCHED / "README.md").read_text(encoding="utf-8")
    assert "not code-enforced" not in text and "not enforced" not in text
    assert "Code enforcement: steps 5, 6 and 7 pass `--scheduled-definition" in text
    assert "手動経路" in text and "system maximum is 5" in text
    assert "SKIP_NOT_PLANNED" in text and "CARRIED_OVER_SESSION_CAP" in text


def test_run_prompt_runtime_gate_precedes_ci_check_and_state_stays_outside_clone():
    text = _prompt_block()
    assert text.index("RUN PARAMETERS") < text.index("You are the Kiro Agent")
    steps = _prompt_steps()
    assert "EXPECTED_COMMIT" not in text and "PROFILE_SHA256" not in text and "HANDOFF_RECIPIENT" not in text  # no human typed SHA, profile or recipient
    assert "trust-check --runtime" in steps[2] and "TARGET_SHA" in steps[2] and "NOT_VERIFIABLE" in steps[2] and "scheduled-check" in steps[2]
    assert "python3 -m pytest" not in steps[2] and "python3 -m pytest" not in text
    assert "--state-root evidence/runs" not in text and "--state-dir evidence/runs" not in text
    assert "--state-root <WORK>/state" in steps[4] and "--state-dir <WORK>/state" in steps[14]
    assert "--execute" in steps[14] and "DELIVERY_GATE_BLOCKED" in steps[14] and "draft" in steps[14].lower() and "CARRIED_OVER" in steps[14]
    assert "--out -" not in steps[14] and "ci-status --repo <OWNER/NAME> --pr" in steps[15] and "ci-status --sha <TARGET_SHA>" in steps[3]
    for d in _defs().values():
        assert d["run_state"]["state_root"] == "evidence/runs" and d["run_state"]["work_state_root"] == "<work>/state"
