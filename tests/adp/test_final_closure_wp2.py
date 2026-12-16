"""Final publication closure WP2 to WP4: LEGACY generation compatibility of the Candidate Gate, the v0.1.8 registry entry, the review build."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from adp import candidate_gate as CG  # noqa: E402
from adp import generator_contracts as GC  # noqa: E402

REGISTRY = ROOT / "docs" / "ops" / "phase-1.1-final-defect-closure" / "canonical-candidate-registry.json"
V3, V3S, V3T, V3U = "prompt-contract-v3", "prompt-contract-v3-s", "prompt-contract-v3-t", "prompt-contract-v3-u"


def _stamp(generation):
    return GC.prompt_contract_stamp(next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == generation))


def _rec(stamp):
    return {"source_metadata": {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": "agentic-analysis-prompt/v3",
                                             "prompt_version": "agentic-analysis-prompt/v3", "prompt_contract": stamp}}}


def test_current_and_legacy_v3s_v3t_stamps_are_compatible():
    assert GC.current_prompt_contract()["generation"] == V3U
    for g in (V3U, V3S, V3T):
        assert CG.prompt_contract_problem(_rec(_stamp(g))) is None, g
    assert _stamp(V3S)["run_prompt_sha256"] != _stamp(V3U)["run_prompt_sha256"]  # only the run prompt hash differs


def test_legacy_compatibility_does_not_apply_to_new_work():
    for g in (V3S, V3T):
        assert CG.prompt_contract_problem(_rec(_stamp(g)), strict=True)
        assert GC.stamp_problem(_stamp(g))


@pytest.mark.parametrize("stamp", [
    None, {}, "x",
    _stamp(V3),                                                             # plain v3: older instructions and schema
    dict(_stamp(V3S), generation="prompt-contract-v9"),                     # unknown generation
    dict(_stamp(V3S), instructions_sha256="0" * 64),
    dict(_stamp(V3S), output_schema_sha256="0" * 64),
    dict(_stamp(V3S), run_prompt_sha256="0" * 64),                          # not the registered stamp of v3-s
    dict(_stamp(V3S), extra=1),
    dict(_stamp(V3U), generation=V3S),                                      # name of a legacy generation on the hashes of another
    dict(_stamp(V3U), instructions_sha256="0" * 64),
])
def test_other_stamps_still_block(stamp):
    assert CG.prompt_contract_problem(_rec(stamp))


def test_a_legacy_generation_with_another_publication_contract_blocks(monkeypatch):
    changed = [dict(p, publication_contract="publication-contract/other") if p["generation"] == V3S else p for p in GC.PROMPT_CONTRACTS]
    monkeypatch.setattr(GC, "PROMPT_CONTRACTS", tuple(changed))
    assert CG.prompt_contract_problem(_rec(_stamp(V3S)))
    assert CG.prompt_contract_problem(_rec(_stamp(V3T))) is None


def test_a_legacy_generation_with_other_instruction_or_schema_hash_in_the_registry_blocks(monkeypatch):
    for field in ("instructions_sha256", "output_schema_sha256"):
        changed = [dict(p, **{field: "1" * 64}) if p["generation"] == V3S else p for p in GC.PROMPT_CONTRACTS]
        monkeypatch.setattr(GC, "PROMPT_CONTRACTS", tuple(changed))
        assert CG.prompt_contract_problem(_rec(_stamp(V3S))), field


def _registry():
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def test_registry_has_exactly_one_canonical_candidate_per_update_and_v018_is_the_final_release():
    reg = _registry()
    assert len(reg["updates"]) == 34 == len({u["update_id"] for u in reg["updates"]})
    for u in reg["updates"]:
        canon = [c for c in u["candidates"] if c["state"] == "CANONICAL_REVIEW_CANDIDATE"]
        assert len(canon) == 1 and canon[0]["set"] == u["canonical_set"], u["update_id"]
    assert sum(u["kind"] == "TECHNICAL" for u in reg["updates"]) == 27 and sum(u["kind"] == "METADATA_ONLY" for u in reg["updates"]) == 7
    u = next(x for x in reg["updates"] if x["update_id"] == "aidlc-release-v0.1.8")
    states = {c["set"]: c["state"] for c in u["candidates"]}
    assert states["final-release"] == "CANONICAL_REVIEW_CANDIDATE" and states["closure-r2"] == "HISTORICAL_REVISION"
    assert next(c for c in u["candidates"] if c["set"] == "final-release")["path"] == \
        "docs/ops/phase-1.1-final-release-candidates/aidlc-release-v0.1.8/record.candidate.json"
    assert reg["counts"]["CANONICAL_REVIEW_CANDIDATE"] == 34


def test_every_canonical_technical_candidate_passes_the_candidate_gate_without_block():
    import final_publication_verify as FPV  # noqa: F401  (the verifier shares the gate; it must import cleanly)
    for u in _registry()["updates"]:
        if u["kind"] != "TECHNICAL":
            continue
        path = next(c["path"] for c in u["candidates"] if c["state"] == "CANONICAL_REVIEW_CANDIDATE")
        rec = json.loads((ROOT / path).read_text(encoding="utf-8"))
        assert CG.prompt_contract_problem(rec) is None, u["update_id"]


def test_review_build_selects_the_registry_canonical_candidates(tmp_path):
    out = tmp_path / "rb"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "phase1_1_review_build.py"), "--data-only", "--out", str(out)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    idx = json.loads((out / "site-data" / "index.json").read_text(encoding="utf-8"))
    assert len(idx["items"]) == 34 and idx["preview_not_published"] is True
    import phase1_1_review_build as RB
    rows = dict(RB.canonical_candidates())
    assert rows["aidlc-release-v0.1.8"].startswith("docs/ops/phase-1.1-final-release-candidates/")
    assert sum(1 for p in rows.values() if p) == 27
    want = json.loads((ROOT / rows["aidlc-release-v0.1.8"]).read_text(encoding="utf-8"))["summary"]
    got = json.loads((out / "site-data" / "updates" / "aidlc-release-v0.1.8.json").read_text(encoding="utf-8"))
    assert got["record"]["summary"] == want
    assert got["record"]["review_status"] == "REVIEW_REQUIRED"


def test_review_build_candidates_dir_reads_a_fixed_fixture_set(tmp_path):
    wp9 = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "candidates"
    out = tmp_path / "rb"
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "phase1_1_review_build.py"), "--data-only", "--out", str(out), "--candidates-dir", str(wp9)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr
    idx = json.loads((out / "site-data" / "index.json").read_text(encoding="utf-8"))
    assert len(idx["items"]) == 34
    want = json.loads((wp9 / "aidlc-release-v0.1.8" / "record.candidate.json").read_text(encoding="utf-8"))["summary"]
    got = json.loads((out / "site-data" / "updates" / "aidlc-release-v0.1.8.json").read_text(encoding="utf-8"))
    assert got["record"]["summary"] == want
