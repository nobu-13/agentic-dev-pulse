"""OPS integration: negative tests that were missing for the 20 mandatory cases (docs/ops/phase-1.1-ops-integration/negative-test-map.md).

Only gaps are tested here. The other cases are covered by existing tests listed in the map. Nothing here starts a scheduled task or an AI analysis.
"""
import ast
import copy
import hashlib
import json
import re
from pathlib import Path

import pytest

from adp import candidate_gate as CG
from adp import delivery_run as DR
from adp import generator_contracts as GC
from adp import legacy_verification as LV
from adp import limits as LIM

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "adp"
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
PROMPT = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
PINS = json.loads((SRC / "scheduled_definition_pins.json").read_text(encoding="utf-8"))


# ---- 7 and 8: run-targets-verify absent or failed, versus the AI launch path.
# Finding (documented in the map): no Python module starts an AI run. The AI roles are started by the scheduled-task agent that follows
# run-prompt.md, so the only runtime parts are the exit codes of run-targets-verify (tested in test_adp_ops044_target_integrity.py) and the
# prompt order. These tests pin both facts; they do not claim a code level block, because there is none.

def _subprocess_users():
    users = {}
    for p in sorted(SRC.glob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) and n.func.value.id in ("subprocess", "os"):
                if n.func.attr in ("run", "Popen", "call", "check_call", "check_output", "system", "popen", "execv", "execvp", "spawnv"):
                    first = n.args[0] if n.args else None
                    users.setdefault(p.name, []).append(ast.dump(first)[:200] if first is not None else "")
    return users


def test_no_python_module_launches_an_ai_run_so_the_launch_gate_is_the_prompt_order_and_the_exit_codes():
    users = _subprocess_users()
    # every process start in the package is git or the adapters' own fetch helper; none can start an analysis role
    assert set(users) <= {"adapters.py", "approval_check.py", "deploy_guard.py", "generator_contracts.py", "publish_check.py", "scheduled.py",
                          "trust.py", "handoff_delivery.py", "evidence_guard.py"}, users
    # trust.py and handoff_delivery.py (PR #21) run argv through one helper each; every argv they build is git
    git_runners = {"adapters.py", "trust.py", "handoff_delivery.py"}
    for name, calls in users.items():
        if name not in git_runners:
            assert all("git" in c for c in calls), (name, calls)
    # evidence_guard.py (PR #18) is a test-time and CI check, not part of the runtime: its two process starts build a literal ["git", "-C", ...] argv,
    # and no runtime module, script or CLI imports it, so it adds no launch path for an AI run and no Evidence Guard step to the scheduled task
    guard_src = (SRC / "evidence_guard.py").read_text(encoding="utf-8")
    assert re.findall(r"subprocess\.run\((\[[^\]]*\])", guard_src) == ['["git", "-C", str(root)]'] * 2
    importers = [p for p in list(SRC.glob("*.py")) + list((ROOT / "scripts").glob("*.py")) if re.search(r"\bevidence_guard\b", p.read_text(encoding="utf-8")) and p.name != "evidence_guard.py"]
    assert importers == [], importers
    trust_src = (SRC / "trust.py").read_text(encoding="utf-8")
    assert re.findall(r"\brun\(\[\"(\w+)\"", trust_src) and set(re.findall(r"\brun\(\[\"(\w+)\"", trust_src)) == {"git"}
    assert 'args[0] != "git"' in (SRC / "handoff_delivery.py").read_text(encoding="utf-8")
    text = " ".join(p.read_text(encoding="utf-8") for p in SRC.glob("*.py"))
    assert not re.search(r"kiro-cli|claude\s+-p", text, re.I)


def test_prompt_orders_target_verification_before_delegation_and_every_role_and_stops_on_failure():
    i_verify = PROMPT.index("run-targets-verify --decision")
    i_deleg = PROMPT.index("Delegation check:")
    i_a = PROMPT.index("8. Agent A:")
    assert i_verify < i_deleg < i_a
    seg = PROMPT[i_verify:i_deleg]
    assert "before any role starts" in PROMPT[i_verify - 300:i_verify]
    assert "Exit 1 stops with FAILED_VALIDATION" in seg and "exit 2 stops with FAILED_PREFLIGHT" in seg and "END" in seg
    for pkg in ("aidlc", "kiro"):
        d = json.loads((SCHED / (pkg + ".json")).read_text(encoding="utf-8"))
        flat = json.dumps(d)
        assert "run-targets-verify" in flat


def test_run_targets_verify_exits_nonzero_for_missing_and_unreadable_inputs(tmp_path, capsys):
    from adp import cli
    rc = cli.main(["run-targets-verify", "--decision", str(tmp_path / "none.json"), "--plan", str(tmp_path / "none-plan.json"),
                   "--scheduled-definition", str(SCHED / "aidlc.json"), "--analyze-dir", str(tmp_path / "a")])
    assert rc == 2  # a run that never got a verified decision is never exit 0
    assert "INVALID" in capsys.readouterr().err


# ---- 11: old prompt generation cap bypass

@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_the_definition_keeps_cap_three_and_invalid_caps_are_refused(pkg):
    """The session cap 3 is held by the definition content and the code (no hash pin of the file): the definition says 3, a cap above the
    system maximum or a non-integer is refused by LIM.cap_from_definition, and the effective cap never exceeds the system maximum."""
    rel = "docs/ops/scheduled-tasks/%s.json" % pkg
    raw = (ROOT / rel).read_bytes()
    d = json.loads(raw)
    assert LIM.cap_from_definition(d, pkg, 5) == 3
    assert LIM.cap_from_definition(d, pkg, 3) == 3
    for bad in (4, 5):
        m = copy.deepcopy(d)
        m["session"]["session_cap"] = bad
        with pytest.raises(ValueError):
            LIM.cap_from_definition(m, pkg, 3)  # above the system maximum of 3
    for bad in (0, -1, True, "3", None, 6):
        m = copy.deepcopy(d)
        m["session"]["session_cap"] = bad
        with pytest.raises(ValueError):
            LIM.cap_from_definition(m, pkg, 5)


def test_a_legacy_generation_stamp_cannot_start_new_work_with_the_old_cap_rules(monkeypatch):
    legacy = {"generation": "prompt-contract-v3-s"}
    cur = GC.prompt_contract_stamp(GC.current_prompt_contract())
    assert GC.stamp_problem(dict(cur, generation="prompt-contract-v3-s")) and GC.stamp_problem(dict(cur, generation="prompt-contract-v3"))
    assert legacy["generation"] != GC.current_prompt_contract()["generation"]


# ---- 12: verification-only registry to new execution bypass

def _registered_candidate():
    uid, path, cand, doc = LV.load_set("closure-r2")[0]
    return uid, cand, doc


def test_a_registered_legacy_candidate_is_still_refused_by_the_strict_current_path():
    uid, cand, doc = _registered_candidate()
    LV.lookup(LV.binding_of(cand, doc, "closure-r2"))  # it is registered (verification only)
    assert CG.prompt_contract_problem(cand, strict=True)  # delivery and new execution still refuse its generation
    assert "PROMPT_CONTRACT_STAMP" in DR.record_problems(cand, uid, False)


def test_registry_membership_never_changes_the_current_generation_or_the_strict_check_outside_the_historical_context():
    uid, cand, doc = _registered_candidate()
    before = GC.current_prompt_contract()["generation"]
    LV.lookup(LV.binding_of(cand, doc, "closure-r2"))
    assert GC.current_prompt_contract()["generation"] == before == GC.verification_entry()["generation"]
    assert CG.prompt_contract_problem(cand) is None  # the Candidate Gate accepts the LEGACY v3-s stamp (same instructions, schema and contract)
    assert CG.prompt_contract_problem(cand, strict=True)  # the strict path of new work does not


# ---- 16 and 17 variants at the delivery edge

def test_a_forged_current_stamp_on_a_legacy_candidate_is_not_registered_even_with_valid_current_hashes():
    uid, cand, doc = _registered_candidate()
    forged = copy.deepcopy(cand)
    forged["source_metadata"]["analysis"]["prompt_contract"] = GC.prompt_contract_stamp(GC.current_prompt_contract())
    with pytest.raises(LV.LegacyError):
        LV.lookup(LV.binding_of(forged, doc, "closure-r2"))


def test_an_unregistered_candidate_of_a_registered_set_is_not_verifiable():
    uid, cand, doc = _registered_candidate()
    new = copy.deepcopy(cand)
    new["update_id"] = "aidlc-release-v99.0.0"
    with pytest.raises(LV.LegacyError):
        LV.lookup(LV.binding_of(new, doc, "closure-r2"))


# ---- 15 (analyzed path) and 19 (Git target swap): paths the mutation run showed were not covered

def test_two_analyzed_items_for_one_version_are_refused(tmp_path):
    from test_adp_publish_check import codes as pc_codes, write_tree as pc_tree
    a = pc_tree(tmp_path / "a", uid="syn-release-v1-0-0")
    assert "DUPLICATE_VERSION" not in pc_codes(a)
    b = pc_tree(tmp_path / "b", uid="syn-release-v1-0-0-b")
    ia = json.loads((Path(a) / "site-data" / "index.json").read_text(encoding="utf-8"))
    ib = json.loads((Path(b) / "site-data" / "index.json").read_text(encoding="utf-8"))
    detail_b = json.loads((Path(b) / "site-data" / "updates" / "syn-release-v1-0-0-b.json").read_text(encoding="utf-8"))
    detail_b["record"]["version"] = json.loads((Path(a) / "site-data" / "updates" / "syn-release-v1-0-0.json").read_text(encoding="utf-8"))["record"]["version"]
    ia["items"].append(ib["items"][0])
    (Path(a) / "site-data" / "index.json").write_text(json.dumps(ia), encoding="utf-8")
    (Path(a) / "site-data" / "updates" / "syn-release-v1-0-0-b.json").write_text(json.dumps(detail_b), encoding="utf-8")
    assert "DUPLICATE_VERSION" in pc_codes(a)


def test_git_target_swapped_to_another_repository_or_the_upstream_is_refused():
    from adp import scheduled as SC
    d = json.loads((SCHED / "aidlc.json").read_text(encoding="utf-8"))
    tracker, upstream = d["repository"]["tracker"], d["repository"].get("upstream")
    assert SC.verify_target(d, tracker) == []
    assert SC.verify_target(d, "other-owner/other-repo")
    if upstream:
        assert any("upstream" in p for p in SC.verify_target(d, upstream))
    swapped = copy.deepcopy(d)
    swapped["repository"]["clone"] = "git clone https://github.com/other-owner/other-repo.git"
    assert SC.verify_target(swapped, tracker)


def test_a_claimed_origin_cannot_stand_in_for_the_real_git_origin(tmp_path, monkeypatch):
    import os
    import subprocess
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    from adp import scheduled as SC
    tracker = json.loads((SCHED / "aidlc.json").read_text(encoding="utf-8"))["repository"]["tracker"]
    good = "https://github.com/%s.git" % tracker
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "remote", "add", "origin", good], check=True)
    assert SC.verify_actual_origin_file(str(SCHED / "aidlc.json"), tracker, good, str(tmp_path)) == []
    assert SC.verify_actual_origin_file(str(SCHED / "aidlc.json"), tracker, "https://github.com/other/repo.git", str(tmp_path))
