"""WP-OPS-09: the role routing contract of the daily Scheduled Task text.

These are contract tests of documents and of the composed role blocks. They check that the text says what it must say and that the pieces agree.
They do not prove that a real agent follows the text, nor how a Scheduled Task environment, a planner or a sub-agent tool behaves (NOT_VERIFIED).
The prohibitions are prompt text, not platform permission control.
"""
import json
import re
from pathlib import Path

import pytest

from adp import scheduled_params as SP

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
WORK = "/tmp/adp-ops09-contract-work"  # only used as a string for compose (nothing is written)
REG = (SCHED / "daily-registration-prompt.md").read_text(encoding="utf-8")
REG_BLOCK = REG.split("```text\n")[1].split("```")[0]
DAILY = (SCHED / "daily-run-prompt.md").read_text(encoding="utf-8")
RUN = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
LEGACY_REG = (SCHED / "registration-prompt.md").read_text(encoding="utf-8").split("```text\n")[1].split("```")[0]
README = (SCHED / "README.md").read_text(encoding="utf-8")
ROLES = ("A", "B", "INTEGRATION")
REASONS = ("MECHANISM_UNAVAILABLE", "BLOCKED_BY_HIGHER_RULE", "LAUNCH_REJECTED_BY_PLATFORM", "ROLE_EXECUTION_FAILED")
COMMON_PROHIBITIONS = (
    "You do not run the daily task", "you do not start any sub-agent", "you do not run plan, kiro-run, analyze-prepare",
    "you do not run deliver or any delivery", "no push, Pull Request, comment, merge or deploy", "you write no file except",
    "use only the Evidence, input and output paths", "not platform permission control", "ROLE_SAFE_STOP",
)


def _composed(pkg):
    c = SP.compose(pkg, WORK)
    return c["agent_prompt"], c["integration_prompt"]


# ------------------------------------------------------------------------------------------------ composed role blocks (both packages)

@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_composed_agent_block_carries_every_prohibition(pkg):
    agent, _ = _composed(pkg)
    for s in COMMON_PROHIBITIONS:
        assert s in agent, s
    assert "A and B never read each other" in agent
    assert "exactly one ADP_ROLE equal to <ROLE> (A or B)" in agent and "no ADP_ORCHESTRATOR" in agent
    assert "<WORK>/agentic/<OUTDIR>/<update_id>.json" in agent
    assert "Do not run dual-register-run" in agent  # unchanged from the earlier contract


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_composed_integration_block_carries_every_prohibition(pkg):
    _, integ = _composed(pkg)
    for s in COMMON_PROHIBITIONS:
        assert s in integ, s
    assert "exactly one ADP_ROLE equal to INTEGRATION" in integ and "no ADP_ORCHESTRATOR" in integ
    assert "do not replace a missing or refused analysis of A or B" in integ
    assert "your input is integration-input/<update_id>.json" in integ  # the existing integration-input contract
    assert "<WORK>/agentic/integration-output/<update_id>.json" in integ
    assert "Do not run dual-register-run" in integ


def test_kiro_additions_are_appended_and_aidlc_blocks_are_the_common_blocks():
    a_aidlc, i_aidlc = _composed("aidlc")
    a_kiro, i_kiro = _composed("kiro")
    assert "ADDITIONAL INSTRUCTIONS (package kiro only)" in a_kiro and "ADDITIONAL INSTRUCTIONS" not in a_aidlc
    assert a_kiro.startswith(a_aidlc.rstrip("\n")) and i_kiro.startswith(i_aidlc.rstrip("\n"))
    _h, agent, integ, _t = SP._blocks(RUN)
    assert a_aidlc == agent and i_aidlc == integ


def test_role_block_markers_stay_unique():
    for m in (SP.AGENT_MARK, SP.INTEGRATION_MARK, SP.OUTPUT_MARK):
        assert RUN.count(m) == 1


# ------------------------------------------------------------------------------------------------ registration text itself

def test_registration_text_carries_the_routing_clause_itself():
    assert len(REG_BLOCK) < 10000
    for s in ("user_instruction_verbatim", "environmental context", "ADP_ROLE", "A, B or INTEGRATION", "ROLE_BLOCK", "RUN_ID",
              "ADP_ORCHESTRATOR=<DAILY_RUN_ID>", "never start a sub-agent", "ROLE_SAFE_STOP", "never read the output of the other role",
              "prompt prohibitions, not platform permissions"):
        assert s in REG_BLOCK, s


def test_registration_text_defines_safe_stops_and_no_recursion():
    r2 = REG_BLOCK.split("R2 Safe stop:")[1].split("R3 ")[0]
    for s in ("empty", "another value", "more than once", "ADP_ORCHESTRATOR", "ROLE_BLOCK", "RUN_ID", "input path", "output path", "does not exist", "write nothing"):
        assert s in r2, s
    assert "FAILED_AGENT_A, FAILED_AGENT_B or FAILED_INTEGRATION" in r2
    r3 = REG_BLOCK.split("R3 Executing Orchestrator:")[1].split("R4 ")[0]
    assert "A missing marker alone is not proof of being the top-level agent" in r3
    assert "stops with FAILED_PREFLIGHT and launches nothing" in r3
    assert "never launches another Orchestrator" in r3


def test_responsibilities_of_parent_orchestrator_and_role_agent_are_separate():
    r1 = REG_BLOCK.split("R1 Role agent:")[1].split("R2 ")[0]
    r3 = REG_BLOCK.split("R3 Executing Orchestrator:")[1].split("R4 ")[0]
    r4 = REG_BLOCK.split("R4 Parent agent:")[1].split("R5 ")[0]
    assert "Never run steps 1 to 9" in r1 and "never start a sub-agent" in r1
    assert "never runs a role itself" in r3 and "launches each role" in r3 and "never run" not in r3.split("never runs a role itself")[0].split(".")[-1]
    assert "runs no step itself and takes over no role" in r4
    assert "ADP_ROLE" not in r4.split("launches exactly one Orchestrator")[1].split("NOT_VERIFIED")[0]  # the planner is given the orchestrator marker, not a role


def test_planner_path_is_not_verified_in_every_document():
    assert "NOT_VERIFIED" in REG_BLOCK.split("R4 Parent agent:")[1].split("R5 ")[0]
    assert "NOT_VERIFIED" in DAILY.split("Parent agent:")[1].split("Launch failure")[0]
    assert "Launch of a role from under a planner or coder Orchestrator is NOT_VERIFIED" in RUN
    assert "NOT_VERIFIED" in README.split("Role routing (WP-OPS-09)")[1].split("Budgets (per package")[0]


def test_registration_and_reference_documents_agree():
    for text in (REG_BLOCK, DAILY, RUN, LEGACY_REG):
        for s in ("ADP_ROLE", "ROLE_BLOCK", "ROLE_SAFE_STOP", "failure-reason.json"):
            assert s in text, s
        for reason in REASONS:
            assert reason in text, reason
    for text in (REG_BLOCK, DAILY, RUN):
        assert "ADP_ORCHESTRATOR" in text and "FAILED_PREFLIGHT" in text
    assert "ADP_ORCHESTRATOR=<DAILY_RUN_ID>" in LEGACY_REG and "never proves an agent is the top-level agent" in LEGACY_REG
    # the same safe-stop conditions of the role agent in the registration text and in the daily run prompt
    for cond in ("empty", "repeated", "ADP_ORCHESTRATOR", "input file missing"):
        assert cond in DAILY.split("Safe stop of a role agent")[1].split("Executing Orchestrator")[0]


def test_text_has_no_em_dash():
    for f in ("daily-registration-prompt.md", "daily-run-prompt.md", "run-prompt.md", "registration-prompt.md", "README.md"):
        assert "\u2014" not in (SCHED / f).read_text(encoding="utf-8"), f


# ------------------------------------------------------------------------------------------------ run-prompt rules and delegation check

def test_run_prompt_delegation_check_requires_the_orchestrator_and_does_not_trust_a_launch_tool():
    chk = RUN.split("Delegation check:")[1].split("8. Agent A:")[0]
    assert "executing Orchestrator" in chk and "If you are not the Orchestrator, stop with FAILED_PREFLIGHT" in chk
    assert "FAILED_SUBAGENT_UNAVAILABLE" in chk and "failure-reason.json" in chk
    assert "existence of a launch tool alone" in chk


def test_run_prompt_launches_each_role_with_its_marker():
    assert "ADP_ROLE=A and the AGENT PROMPT below as its ROLE_BLOCK" in RUN
    assert "ADP_ROLE=B" in RUN and "ADP_ROLE=INTEGRATION and the INTEGRATION PROMPT below as its ROLE_BLOCK" in RUN
    rules = RUN.split("- ROLE ROUTING")[1].split("\n")[0]
    for s in ("user_instruction_verbatim", "complete and unchanged", "facts only", "never starts a sub-agent", "never launches another Orchestrator",
              "A missing marker alone never proves an agent is the top-level agent", "safe stop", "not platform permission control"):
        assert s in rules, s


# ------------------------------------------------------------------------------------------------ launch failure reporting

def test_four_launch_failures_are_distinct_and_use_existing_outcomes():
    sec = RUN.split("LAUNCH FAILURE REASONS (no new Outcome")[1].split("RUN STATE (")[0]
    positions = [sec.index(r) for r in REASONS]
    assert positions == sorted(positions)
    assert "(1) MECHANISM_UNAVAILABLE" in sec and "(2) BLOCKED_BY_HIGHER_RULE" in sec and "(3) LAUNCH_REJECTED_BY_PLATFORM" in sec and "(4) ROLE_EXECUTION_FAILED" in sec
    assert sec.count("FAILED_SUBAGENT_UNAVAILABLE") == 3 and "FAILED_AGENT_A, FAILED_AGENT_B or FAILED_INTEGRATION" in sec
    assert "No retry, no single-agent substitute" in sec and "adp-failure-reason/v1" in sec and "sibling of failure-report.md" in sec
    assert "the code stays the existing one" in sec
    # the Outcome and failure code lists are unchanged
    codes = re.search(r"^FAILURE CODES: ([A-Z_, ]+)\.$", RUN, re.MULTILINE).group(1).split(", ")
    assert len(codes) == 16 and not set(REASONS) & set(codes)
    assert "FAILED_SUBAGENT_UNAVAILABLE" in codes and "FAILED_AGENT_A" in codes


def test_daily_prompt_maps_failures_without_retry_or_substitute():
    sec = DAILY.split("Launch failure (")[1].split("A. Shared start")[0]
    for r in REASONS:
        assert r in sec
    assert "No unauthorized retry and no single-agent substitute" in sec and "failure-reason.json" in sec
    assert "No single-agent fallback, no retry" in DAILY


# ------------------------------------------------------------------------------------------------ unchanged WP-OPS-08 contract, gates and budgets

def test_wp_ops08_order_sidecar_budget_and_gates_are_untouched():
    b2 = DAILY.split("B2. Package kiro")[1].split("C. Delivery")[0]
    pos = [b2.index(c) for c in ("scheduled-compose", "plan --package kiro", "kiro-run --plan", "dual-prepare --out", "manifest-build --bundle", "dual-integration-prepare", "dual-ingest --package kiro", "run-state-persist")]
    assert pos == sorted(pos)
    assert "--request-budget 40" in b2 and "Session cap 3" in b2 and "Target Sidecars" in b2 and "kiro-target" in b2
    assert "KIRO FORBIDDEN: run-state-decide" in b2 and "NO RETRY: never repeat plan, kiro-run" in b2
    assert "Only ONE adp/ Draft PR" in DAILY and "Delivery is section C" in b2
    assert "DELIVER_ONLY_NOT_AUTOMATED" in DAILY and DAILY.count("DELIVER_ONLY_NOT_AUTOMATED") == 2
    for gate in ("Quality Gate", "Delivery Gate", "Human Gate"):
        assert gate in RUN, gate
    assert "never approve, undo Draft, merge or enable auto-merge" in DAILY
    params = json.loads((ROOT / "docs/ops/scheduled-task-parameters/kiro.json").read_text(encoding="utf-8"))
    assert params["request_budget"]["value"] == 40
    assert json.loads((SCHED / "daily.json").read_text(encoding="utf-8"))["packages"]["package_order"] == ["aidlc", "kiro"]


# ------------------------------------------------------------------------------------------------ review fixes (consistency of the text)

def test_no_orchestrator_launches_another_orchestrator_not_even_per_package():
    b = DAILY.split("B. Per package")[1].split("\n")[0]
    assert "never launches another Orchestrator, not even per package" in b
    assert "parallel run is an Orchestrator" not in DAILY and "parallel run is an Orchestrator" not in RUN


def test_integration_inputs_agree_between_registration_text_and_integration_block():
    r1 = next(ln for ln in REG_BLOCK.splitlines() if ln.startswith("R1 "))
    assert "A/B result paths" not in r1
    assert "integration-input/<update_id>.json" in r1 and "never reads the A or B outputs directly" in r1


def test_marker_less_top_level_gap_is_stated_and_orchestrator_stop_rules_are_consistent():
    r3 = next(ln for ln in REG_BLOCK.splitlines() if ln.startswith("R3 "))
    assert "Residual gap, NOT_VERIFIED" in r3 and "writes no file" in r3 and "registers the child as ROLE_EXECUTION_FAILED" in r3
    daily_orch = next(ln for ln in DAILY.splitlines() if ln.startswith(" - Executing Orchestrator"))
    run_rule = RUN.split("- ROLE ROUTING")[1].split("\n")[0]
    for text in (r3, daily_orch, run_rule):
        # a briefing is not a stop condition by itself; the stop is tied to the missing or invalid marker
        assert "sees a launch briefing" not in text
        assert "ADP_ORCHESTRATOR=<DAILY_RUN_ID>" in text and "valid" in text and "no ADP_ROLE" in text or "without ADP_ROLE" in text
        assert "does not stop" in text
        assert "without a valid Orchestrator marker" in text
        assert "invalid, empty, repeated" in text and "conflicting" in text
        assert "FAILED_PREFLIGHT" in text
        assert "A missing marker alone" in text and ("not proof" in text or "never proves" in text)
        assert "launches another Orchestrator" in text
    # path 1 (top-level agent) and path 2 (single planner or coder Orchestrator) both stay valid
    assert "path 1" in r3 and "path 2" in r3
    r4 = next(ln for ln in REG_BLOCK.splitlines() if ln.startswith("R4 "))
    assert "launches exactly one Orchestrator" in r4 and "ADP_ORCHESTRATOR=<DAILY_RUN_ID>" in r4 and "sets DAILY_RUN_ID once" in r4
    # R2 safe stop for roles still covers an Orchestrator marker
    r2 = next(ln for ln in REG_BLOCK.splitlines() if ln.startswith("R2 "))
    assert "appears together with ADP_ORCHESTRATOR" in r2


def test_daily_and_role_run_ids_are_named_apart_and_isolation_wording_allows_common_instruction():
    assert "ROLE_RUN_ID" in REG_BLOCK and "DAILY_RUN_ID" in REG_BLOCK
    assert "RUN_ID (= ROLE_RUN_ID)=runs.A.run_id" in RUN and "RUN_ID (= ROLE_RUN_ID)=runs.INTEGRATION.run_id" in RUN
    assert "nothing about the other runs" not in RUN and "any text about A" not in RUN
    for text in (RUN, DAILY):
        assert "common full user instruction text" in text or "common full instruction text" in text
    assert "run-specific information" in RUN and "work history" in RUN
    assert "common Evidence does not violate independent analysis" in RUN


def test_failure_reason_json_is_advisory_everywhere():
    mig = (ROOT / "docs" / "ops" / "simplification" / "SCHEDULED_TASK_MIGRATION.md").read_text(encoding="utf-8")
    for text in (REG_BLOCK, DAILY, RUN, mig):
        assert "advisory: no schema or validator reads it" in text


# ------------------------------------------------------------------------------------------------ Stage 4.4: no package-level launches

DAILY_JSON_TEXT = (SCHED / "daily.json").read_text(encoding="utf-8")
DAILY_JSON = json.loads(DAILY_JSON_TEXT)
REG_STEP3 = next(ln for ln in REG_BLOCK.splitlines() if ln.startswith("3. "))
DAILY_B = next(ln for ln in DAILY.splitlines() if ln.startswith("B. "))
README_PARALLEL = next(ln for ln in README.splitlines() if ln.startswith("What runs in parallel"))
OLD_AMBIGUOUS = ("independent sub-agent runs", "as independent sub-agents", "sub-agents in parallel if you can")


def test_registration_step3_is_the_exact_single_orchestrator_text():
    assert REG_STEP3 == (
        "3. The single Executing Orchestrator runs each package independently according to the daily execution contract. "
        "Do not launch package-level Orchestrators or additional package-level sub-agents. "
        "Only the role agents defined in R1 to R5 may be launched, in parallel where the existing contract permits and with all required dependencies respected. "
        "A package without updates ends as NO_UPDATES with no AI analysis. A failure of one package or source never stops the other packages.")


def test_package_level_orchestrator_launch_is_forbidden_in_registration_and_daily_run():
    assert "Do not launch package-level Orchestrators" in REG_STEP3
    assert "never launches another Orchestrator, not even per package" in DAILY_B
    assert "runs the packages one after another" in DAILY_B


def test_sub_agent_launches_are_limited_to_role_agents():
    assert "additional package-level sub-agents" in REG_STEP3 and "Only the role agents defined in R1 to R5 may be launched" in REG_STEP3
    assert "Agent A, Agent B and Integration are launched one role per run" in DAILY_B
    for text in (DAILY_JSON["execution"]["parallelism"], README_PARALLEL):
        assert "only the role agents A, B and INTEGRATION are launched" in text
        assert "launches no package-level Orchestrator or sub-agent" in text


def test_parallel_launch_respects_dependencies():
    assert "with all required dependencies respected" in REG_STEP3
    assert "Agent A and Agent B may run in parallel or one after the other" in DAILY_B
    assert "Integration starts only after both A and B artifacts are verified" in README_PARALLEL
    # order of the kiro contract: both role registrations come before the Integration preparation and agent
    k4 = DAILY[DAILY.index("K4."):]
    assert k4.index("--role A") < k4.index("--role B") < k4.index("dual-integration-prepare") < k4.index("--role INTEGRATION")
    assert "Delivery is always serial" in README_PARALLEL


def test_package_failure_isolation_is_retained():
    assert "A failure of one package or source never stops the other packages" in REG_STEP3
    assert "A failure of a source or package gives that package `FAILED` and the others continue" in README
    assert "packages in daily.json order" in REG_BLOCK


def test_registration_block_size_and_daily_json_readme_consistency():
    assert len(REG_BLOCK) <= 10000
    for text in (DAILY_JSON["execution"]["parallelism"], README_PARALLEL, REG_BLOCK, DAILY_B):
        for old in OLD_AMBIGUOUS:
            assert old not in text
    for text in (DAILY_JSON["execution"]["parallelism"], README_PARALLEL):
        assert "one after another in one turn" in text and "Agent A and Agent B" in text
