"""Final closure WP7: prompt contract v3 vs v3-s, checked by applicability conditions and bypass prevention, not by version names.

v3 and v3-s share one wire identifier. They differ by file bytes (instructions, run prompt, schema) and by the publication contract they map
to. The tests show (a) what differs, (b) that the wire identifier is a strict-mode switch in code, so a bump to v4 without changing that
switch moves every stored v3 bundle to the looser path, and (c) that the guards fail toward the stricter rules."""
import copy
import json
import subprocess
from pathlib import Path

import pytest

from adp import agentic as AG
from adp import candidate_gate as CG
from adp import generator_contracts as GC
from adp import quality as Q

ROOT = Path(__file__).resolve().parents[2]
V3 = next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == "prompt-contract-v3")
V3S = next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == "prompt-contract-v3-s")
V3T = next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == "prompt-contract-v3-t")
V3U = next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == "prompt-contract-v3-u")
V4 = "agentic-analysis-prompt/v4"


def test_v3_and_v3s_differ_in_bytes_and_publication_contract_not_in_wire_identifier():
    assert V3["prompt_version"] == V3S["prompt_version"]
    for key in ("instructions_sha256", "run_prompt_sha256", "output_schema_sha256"):
        assert V3[key] != V3S[key], key
    assert V3["publication_contract"] == GC.PUBLICATION_CONTRACT_LEGACY
    assert V3S["publication_contract"] == GC.PUBLICATION_CONTRACT_CURRENT
    assert (V3["status"], V3S["status"], V3T["status"], V3U["status"]) == (GC.LEGACY, GC.LEGACY, GC.LEGACY, GC.CURRENT)
    assert V3["output_schema_sha256"] != V3S["output_schema_sha256"]


def test_v3t_changes_only_the_run_prompt_against_v3s():
    """The OPS Hotfix changed the run prompt and the scheduled definitions. Instructions, schema and wire identifier are those of v3-s."""
    assert V3T["prompt_version"] == V3S["prompt_version"] == "agentic-analysis-prompt/v3"
    assert V3T["instructions_sha256"] == V3S["instructions_sha256"] and V3T["output_schema_sha256"] == V3S["output_schema_sha256"]
    assert V3T["run_prompt_sha256"] != V3S["run_prompt_sha256"]
    assert V3S["run_prompt_sha256"] == "cc1ca51893852c0e65a169a9754a160ebffd514f490cdf77ed057cee6ef61e9e"  # old hash never re-pinned
    t = GC.PROMPT_CONTRACT_TRANSITIONS[0]
    assert (t["generation"], t["from_status"], t["to_status"], t["superseded_by"]) == ("prompt-contract-v3-s", "CURRENT", "LEGACY", "prompt-contract-v3-t")


def test_v3s_instructions_only_append_to_v3_and_the_schema_change_is_additive():
    old = subprocess.run(["git", "-C", str(ROOT), "show", "%s:docs/ops/agentic-analysis-instructions.md" % V3["commit"]],
                         capture_output=True, text=True)
    assert old.returncode == 0, "git history for %s is required (CI python job uses fetch-depth: 0)" % V3["commit"]
    new = (ROOT / "docs/ops/agentic-analysis-instructions.md").read_text(encoding="utf-8")
    assert new.startswith(old.stdout.rstrip("\n"))  # nothing of A to R was edited or removed
    assert len(new) > len(old.stdout)
    props = json.loads((ROOT / "schemas/agentic-analysis.schema.json").read_text(encoding="utf-8"))
    claim = props["definitions"]["items"]["items"]
    for opt in ("aws_impact_class", "basis_i18n"):
        assert opt in claim["properties"] and opt not in claim.get("required", [])  # optional, so old outputs still validate


def test_a_bundle_stamped_v3_takes_the_strict_path_under_both_generations():
    """Strictness depends on the stamp equalling the registered wire identifier, which both generations share."""
    for gen in (V3, V3S):
        assert gen["prompt_version"] == AG.PROMPT_VERSION == Q.STRICT_PROMPT
    rec = {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": V3S["prompt_version"]}}}
    assert Q.is_strict_record(rec)


def test_bumping_the_identifier_alone_moves_stored_v3_records_to_the_loose_path(monkeypatch):
    """Why a rename to v4 is unsafe here: the strict switch is an equality test against the current value, so v3 stamps fall out of it."""
    rec = {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": V3["prompt_version"]}}}
    assert Q.is_strict_record(rec)
    assert V3["prompt_version"] == AG.PROMPT_VERSION  # agentic strict switch (dual.py, workspace.py) is this equality, true before the bump
    monkeypatch.setattr(Q, "STRICT_PROMPT", V4)
    monkeypatch.setattr(AG, "PROMPT_VERSION", V4)
    assert not Q.is_strict_record(rec)  # the Gate would skip evidence.pinning, analysis.unknown_reason, analysis.aws_impact
    assert V3["prompt_version"] != AG.PROMPT_VERSION  # agentic strict switch is false for the stored v3 stamp after the bump


def test_a_bump_without_a_registry_entry_is_detected(monkeypatch):
    monkeypatch.setattr(Q, "STRICT_PROMPT", V4)
    monkeypatch.setattr(AG, "PROMPT_VERSION", V4)
    with pytest.raises(GC.ContractError) as e:
        GC.current_prompt_contract()
    assert e.value.code == "PROMPT_CONTRACT_STALE"


def test_the_candidate_gate_closes_the_old_stamp_bypass_independent_of_the_gate_skip(monkeypatch):
    """A new candidate naming another prompt version would be skipped by the Quality Gate (not strict). The Candidate Gate blocks it by
    comparing with the current value, whatever that value is."""
    def rec(v):
        return {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": v, "prompt_version": v}}}
    assert CG.prompt_version_problem(rec(V3S["prompt_version"])) is None
    for stale in ("agentic-analysis-prompt/v2", "agentic-analysis-prompt/v1", V4, None, ""):
        assert CG.prompt_version_problem(rec(stale)), stale
    mixed = rec(V3S["prompt_version"])
    mixed["source_metadata"]["analysis"]["prompt_version"] = "agentic-analysis-prompt/v2"
    assert CG.prompt_version_problem(mixed)
    assert CG.prompt_version_problem(copy.deepcopy(rec(V3S["prompt_version"]))) is None
    monkeypatch.setattr(Q, "STRICT_PROMPT", V4)
    assert CG.prompt_version_problem(rec(V3S["prompt_version"]))  # after a bump a v3 stamp is refused as a new candidate


def test_a_text_edit_without_a_new_generation_is_refused_for_each_pinned_file(tmp_path):
    import shutil
    files = list(GC.PROMPT_CONTRACT_FILES.values()) + list(GC.SCHEDULED_DEFINITION_PINS["prompt-contract-v3-u"])
    for rel in files:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    for rel in files:
        p = tmp_path / rel
        orig = p.read_bytes()
        p.write_bytes(orig + b"\n ")
        with pytest.raises(GC.ContractError) as e:
            GC.current_prompt_contract(str(tmp_path))
        assert e.value.code == "PROMPT_CONTRACT_STALE", rel
        p.write_bytes(orig)
    assert GC.current_prompt_contract(str(tmp_path))["generation"] == V3U["generation"]
