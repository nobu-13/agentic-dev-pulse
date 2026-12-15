"""Prompt contract generations (OPS integration): semantic invariants of the scheduled task definitions, historical verification of legacy
generations, and enforcement of the CURRENT generation. Pins per generation are in adp/scheduled_definition_pins.json."""
import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from adp import agentic as AG
from adp import candidate_gate as CG
from adp import generator_contracts as GC
from adp import limits as LIM

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
DEFS = {p: json.loads((SCHED / (p + ".json")).read_text(encoding="utf-8")) for p in ("aidlc", "kiro")}
PROMPT = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
V3S, V3T, V3U = "prompt-contract-v3-s", "prompt-contract-v3-t", "prompt-contract-v3-u"


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_session_cap_is_three_and_the_definition_is_not_registered_or_enabled(pkg):
    d = DEFS[pkg]
    assert d["session"]["session_cap"] == 3 and d["dual_agent"]["per_run_max_analysis"]["session_cap"] == 3
    assert d["package"] == pkg and d["enabled"] is False and d["status"] == "NOT_REGISTERED"  # Kiro sources are not enabled here
    assert LIM.cap_from_definition(d, pkg, 5) == 3


def test_the_prompt_reads_the_cap_from_the_definition_and_never_from_itself():
    assert "session.session_cap" in PROMPT and "never from this prompt" in PROMPT
    assert PROMPT.count("--scheduled-definition") >= 3
    assert "at most 3 updates per run" in PROMPT


def test_decision_driven_targets_expected_hashes_and_target_verification():
    assert "--run-decision" in PROMPT and "run-state-decide" in PROMPT
    assert "run-targets-verify" in PROMPT and "before the delegation check" in PROMPT
    assert "expected_hashes" in AG.prepare.__code__.co_varnames
    assert "expected_hashes" in AG.prepare.__doc__
    steps = {s["id"]: s["action"] for s in DEFS["aidlc"]["steps"]}
    assert "--run-decision" in steps["analyze_prepare"] and "--scheduled-definition" in steps["collect"]


def test_git_target_is_the_executed_commit():
    assert "TARGET_SHA" in PROMPT and "git rev-parse HEAD" in PROMPT
    assert "FAILED_SHA_MISMATCH" in PROMPT and "FAILED_REPO_MISMATCH" in PROMPT
    assert DEFS["aidlc"]["repository"]["tracker"] == "nobu-13/agentic-dev-pulse" and DEFS["aidlc"]["repository"]["fresh_clone_each_run"] is True


def test_metadata_only_dedup_cumulative_cap_and_aggregation_exist_in_code():
    from adp import aggregation, identity
    assert hasattr(identity, "compare_metadata_only_evidence") and hasattr(identity, "record_canonical_key")
    assert hasattr(aggregation, "verify_aggregation") and hasattr(aggregation, "build_aggregation")
    assert LIM.plan_run_split and LIM.check_selection
    assert "ANALYZE" in PROMPT and "RESUME" in PROMPT and "carried" in PROMPT
    assert LIM.effective_session_cap(5, 3)[0] == 3
    with pytest.raises(Exception):
        LIM.check_selection(4, 3)


def test_stop_conditions_and_the_human_approval_boundary():
    for code in ("FAILED_PREFLIGHT", "FAILED_REMOTE_STATE", "FAILED_SUBAGENT_UNAVAILABLE", "FAILED_DELIVERY", "COLLECTION_FAILED"):
        assert code in PROMPT, code
    assert "nothing in this run approves anything" in PROMPT.lower()
    assert "HUMAN_APPROVED is never set" in json.dumps(DEFS["aidlc"])
    assert DEFS["aidlc"]["delivery"]["mode_default"] == "DRY_RUN"


# --- generations -----------------------------------------------------------------------------------------------------------------

def test_exactly_one_current_generation_and_v3s_is_legacy_with_its_old_hashes():
    byid = {p["generation"]: p for p in GC.PROMPT_CONTRACTS}
    assert [g for g, p in byid.items() if p["status"] == GC.CURRENT] == [V3U]
    assert byid[V3T]["status"] == GC.LEGACY and byid[V3T]["run_prompt_sha256"].startswith("d6d5d3eb")  # v3-t hashes never re-pinned
    assert byid[V3S]["status"] == GC.LEGACY and byid[V3S]["run_prompt_sha256"].startswith("cc1ca518")
    assert byid["prompt-contract-v3"]["run_prompt_sha256"].startswith("46d6077b")
    assert GC.current_prompt_contract()["generation"] == V3U


def test_legacy_generations_verify_from_git_and_never_from_the_disk():
    assert GC.verify_historical_generation("prompt-contract-v3")["source"] == "git"
    r = GC.verify_historical_generation(V3S)
    assert r["verified"] and r["commit"] == "34fbe617a8ed9fa690ea4e610ebc39aaf19c7032"
    assert r["files"]["docs/ops/scheduled-tasks/run-prompt.md"]["blob_sha"] == "5780fac243597bd5759cc1eb27486bc08602875d"
    t = GC.verify_historical_generation(V3T)  # LEGACY since the verification receipt step: verified at its pinned commit
    assert t["verified"] and t["commit"] == "849cdd2842a850ae269c9a38e62f84200c0996c9"
    assert t["files"]["docs/ops/scheduled-tasks/run-prompt.md"]["blob_sha"] == "b3639e9838f4dd81d617ea3b77cbf483fb72ba9a"
    with pytest.raises(GC.ContractError) as e:  # the CURRENT generation is not verified through the legacy path
        GC.verify_historical_generation(V3U)
    assert e.value.code == "HISTORICAL_NOT_LEGACY"
    with pytest.raises(GC.ContractError) as e:
        GC.verify_historical_generation("prompt-contract-v9")
    assert e.value.code == "HISTORICAL_UNKNOWN_GENERATION"


def test_historical_verification_fails_closed_when_the_pinned_bytes_are_unavailable(tmp_path):
    with pytest.raises(GC.ContractError) as e:
        GC.verify_historical_generation(V3S, repo=str(tmp_path))  # not a git repository
    assert e.value.code == "HISTORICAL_UNAVAILABLE"
    with pytest.raises(GC.ContractError) as e:
        GC.verify_historical_generation(V3S, fixture_dir=str(tmp_path))  # empty fixture
    assert e.value.code == "HISTORICAL_UNAVAILABLE"


def test_a_fixture_with_the_pinned_bytes_verifies_and_an_altered_one_does_not(tmp_path):
    import subprocess
    pin = GC.HISTORICAL_PINS[V3S]
    rels = list(GC.PROMPT_CONTRACT_FILES.values()) + list(GC.SCHEDULED_DEFINITION_PINS[V3S])
    for rel in rels:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", "%s:%s" % (pin["commit"], rel)], capture_output=True, check=True).stdout)
    assert GC.verify_historical_generation(V3S, fixture_dir=str(tmp_path))["source"] == "fixture"
    p = tmp_path / "docs/ops/scheduled-tasks/run-prompt.md"
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(GC.ContractError) as e:
        GC.verify_historical_generation(V3S, fixture_dir=str(tmp_path))
    assert e.value.code == "HISTORICAL_MISMATCH"


def test_a_legacy_verification_never_enables_the_legacy_generation_for_new_work():
    with GC.historical_verification(V3S) as entry:
        assert entry["generation"] == V3S and GC.verification_entry()["generation"] == V3S
        assert GC.current_prompt_contract()["generation"] == V3U  # prepare, ingest, scheduled run and delivery still require this
        assert GC.require_current_prompt_contract()["generation"] == V3U
        legacy_stamp = GC.prompt_contract_stamp()
        assert legacy_stamp["generation"] == V3S
        assert GC.stamp_problem(legacy_stamp)  # a legacy stamp is still not the current one
        from adp import delivery_run as DR
        rec = {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": AG.PROMPT_VERSION,
                                                "prompt_version": AG.PROMPT_VERSION, "prompt_contract": legacy_stamp}}}
        assert CG.prompt_contract_problem(rec) is None  # the gate sees the verification generation (reproduction only)
        assert CG.prompt_contract_problem(rec, strict=True)  # delivery never does
        assert "PROMPT_CONTRACT_STAMP" in DR.record_problems(rec, "x", False)
    assert GC.verification_entry()["generation"] == V3U


def test_the_historical_context_is_not_nestable_and_refuses_the_current_generation():
    with GC.historical_verification(V3S):
        with pytest.raises(GC.ContractError) as e:
            with GC.historical_verification("prompt-contract-v3"):
                pass
        assert e.value.code == "HISTORICAL_CONTEXT_NESTED"
    with pytest.raises(GC.ContractError):
        with GC.historical_verification(V3U):
            pass


def _agent_rec(stamp):
    return {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": AG.PROMPT_VERSION,
                                            "prompt_version": AG.PROMPT_VERSION, "prompt_contract": stamp}}}


def test_unknown_forged_altered_and_missing_stamps_are_rejected():
    cur = GC.prompt_contract_stamp(GC.current_prompt_contract())
    assert CG.prompt_contract_problem(_agent_rec(cur)) is None
    forged = [None, {}, "x", dict(cur, generation="prompt-contract-v9"), dict(cur, generation=V3S), dict(cur, run_prompt_sha256="0" * 64),
              dict(cur, instructions_sha256="0" * 64), dict(cur, output_schema_sha256="0" * 64), dict(cur, extra=1),
              {k: v for k, v in cur.items() if k != "run_prompt_sha256"}]
    for st in forged:
        assert CG.prompt_contract_problem(_agent_rec(st)), st
    assert "unknown" in GC.stamp_problem(dict(cur, generation="prompt-contract-v9"))
    assert "not the current" in GC.stamp_problem(dict(cur, generation=V3S))


def test_a_changed_scheduled_definition_without_a_new_generation_is_stale(tmp_path):
    files = list(GC.PROMPT_CONTRACT_FILES.values()) + list(GC.SCHEDULED_DEFINITION_PINS[V3U])
    for rel in files:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    assert GC.current_prompt_contract(str(tmp_path))["generation"] == V3U
    for rel in GC.SCHEDULED_DEFINITION_PINS[V3U]:
        p = tmp_path / rel
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["session"]["session_cap"] = 5
        p.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
        with pytest.raises(GC.ContractError) as e:
            GC.current_prompt_contract(str(tmp_path))
        assert e.value.code == "PROMPT_CONTRACT_STALE"
        shutil.copy(ROOT / rel, p)


def test_new_work_entry_points_refuse_a_stale_contract(monkeypatch):
    def stale(*a, **k):
        raise GC.ContractError("PROMPT_CONTRACT_STALE", "test")
    monkeypatch.setattr(GC, "current_prompt_contract", stale)
    with pytest.raises(AG.AgenticError):
        AG.prepare(None, {"id": "p"}, None, {}, None, "/nonexistent")
    with pytest.raises(AG.AgenticError):
        AG.ingest(None, None, None, "/nonexistent", None)
    from adp import pipeline as PL
    with pytest.raises(GC.ContractError):
        PL.run_package(None, {"id": "p"}, None, {}, None, "/nonexistent")


def test_the_definition_pin_file_keeps_the_old_generation_values():
    doc = json.loads((ROOT / "src/adp/scheduled_definition_pins.json").read_text(encoding="utf-8"))
    assert doc["generations"][V3S]["docs/ops/scheduled-tasks/aidlc.json"].startswith("2821a058")
    assert doc["generations"][V3S]["docs/ops/scheduled-tasks/kiro.json"].startswith("e16d429f")
    assert not re.search(r"\u2014", json.dumps(doc, ensure_ascii=False))
