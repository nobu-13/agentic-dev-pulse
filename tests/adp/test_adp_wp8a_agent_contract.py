"""WP8-A5: the Agent A/B + Integration contract (adp.dual, adp.agentic) as the Kiro path reuses it. SYNTHETIC fixtures, no model call, no network.

Kiro has no agent infrastructure of its own: it hands the same bundles to the same dual-register-run / dual-ingest code. These tests pin that
every way an agent run can go wrong stops the run (safe stop), that a single agent or a stub never replaces the pair, and that nothing
confirmed only synthetically is presented as verified in production (a real Agent launch on a Scheduled Task is NOT verified here).
"""
import json
import os

import pytest
from adp import agentic as AG
from adp import delivery as D
from adp import delivery_run as DR
from adp import dual as DU
from adp import kiro_pipeline as P
from adp.util import read_json, write_json
from adp_helpers import NOW
from test_adp_agentic import QUALITY, _out
from test_adp_dual import CHANGELOG_INJ, INJECTED, Flow, _agent, _write, errs_of, full
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


def _no_record(f):
    return not os.path.exists(os.path.join(f.out, "run", "updates", f.uid + ".json"))


# ---- agent launch failure and single-agent fallback -------------------------------------------------------------------------------------

def test_agent_a_launch_failure_is_a_safe_stop_with_no_record_and_no_delivery(tmp_path):
    f = Flow(tmp_path)
    with pytest.raises(DU.DualError):
        DU.register_run(f.out, "A", "COMPLETED", NOW, "session-a")  # the agent never started: no output to register
    DU.register_run(f.out, "A", "FAILED", NOW, "session-a", failure="agent could not be launched")
    assert f.manifest()["runs"]["A"]["status"] == "FAILED"
    assert f.prepare_integration()["result"] == "REFUSED"
    with pytest.raises(DU.DualError):
        DU.register_run(f.out, "B", "COMPLETED", NOW, "session-b")
    s = f.ingest()
    assert s["accepted"] == [] and s["failed_dual"] is True and _no_record(f)
    assert DR.run_delivery(f.reg, QUALITY, f.out, NOW, D.SimulatedRemote(), {}, set(), base_tip="0" * 40)["results"] == []


def test_agent_b_launch_failure_never_falls_back_to_the_single_agent_result(tmp_path):
    f = Flow(tmp_path)
    _write(f.out, "A", f.uid, _agent(f.bundle, f.man, "A"))
    DU.register_run(f.out, "A", "COMPLETED", NOW, "session-a")
    DU.register_run(f.out, "B", "FAILED", NOW, "session-b", failure="agent could not be launched")
    assert "no single-agent result" in errs_of(f)
    assert f.prepare_integration()["result"] == "REFUSED"
    assert f.ingest()["accepted"] == [] and _no_record(f)


def test_integration_launch_failure_is_a_safe_stop(tmp_path):
    f = Flow(tmp_path).agents()
    assert f.prepare_integration()["result"] == "READY"
    DU.register_run(f.out, "INTEGRATION", "FAILED", NOW, "session-i", failure="agent could not be launched")
    s = f.ingest()
    assert s["accepted"] == [] and s["failed_dual"] is True and _no_record(f)


def test_a_launch_failure_without_a_description_is_refused_not_ignored(tmp_path):
    f = Flow(tmp_path)
    with pytest.raises(DU.DualError):
        DU.register_run(f.out, "A", "FAILED", NOW, "session-a")
    assert f.manifest()["runs"]["A"]["status"] == "PLANNED"


def test_a_single_agent_output_in_a_dual_directory_is_never_ingested(tmp_path):
    f = Flow(tmp_path)
    os.makedirs(os.path.join(f.out, "analysis-output"))
    write_json(os.path.join(f.out, "analysis-output", f.uid + ".json"), _out(f.bundle))
    s = f.ingest()
    assert s["accepted"] == [] and s["failed_dual"] is True and _no_record(f)


def test_a_copy_of_agent_a_posing_as_agent_b_is_refused(tmp_path):
    f = Flow(tmp_path)
    a = _agent(f.bundle, f.man, "A")
    _write(f.out, "A", f.uid, a)
    b = json.loads(json.dumps(a))
    b["run"] = {"run_id": f.man["runs"]["B"]["run_id"], "role": "B"}
    _write(f.out, "B", f.uid, b)
    DU.register_run(f.out, "A", "COMPLETED", NOW, "session-a")
    DU.register_run(f.out, "B", "COMPLETED", NOW, "session-b")
    assert "identical" in errs_of(f).lower() or "overlap" in errs_of(f).lower() or "copy" in errs_of(f).lower()


def test_delivery_refuses_a_record_without_dual_evidence_when_dual_is_expected(tmp_path):
    f = full(tmp_path)
    assert f.ingest()["accepted"] == [f.uid]
    rec = read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    rec["source_metadata"].pop("dual_analysis")
    os.remove(os.path.join(f.out, DU.MANIFEST_FILE))
    assert DU.delivery_problems(f.out, f.uid, rec, expect_dual=True) == ["DUAL_EVIDENCE_REQUIRED"]


# ---- FACT / INFERENCE / UNKNOWN, ja/en, prompt injection --------------------------------------------------------------------------------

def test_an_unverified_new_fact_is_refused_so_unconfirmed_text_cannot_become_a_fact(tmp_path):
    def add_fact(i):
        o = i["final_output"]
        o["fields"]["constraints"].append({"kind": "FACT", "text": {"en": "Scripts are affected.", "ja": "スクリプトが影響を受けます。"},
                                           "evidence_refs": [next(e["ref_id"] for e in o["evidence"])]})
    f = Flow(tmp_path).agents().integrate(mutate=add_fact)
    assert "has no comparison entry or new_facts reason" in errs_of(f)


def test_ja_en_inconsistency_and_unchecked_ja_en_stop_the_run(tmp_path):
    f = Flow(tmp_path / "a").agents().integrate(
        mutate=lambda i: i["ja_en_consistency"]["issues"].append({"claim_id": "compatibility-1", "description": "hedge differs", "resolved": False}))
    assert "ja/en inconsistency not resolved" in errs_of(f)
    f2 = Flow(tmp_path / "b").agents().integrate(mutate=lambda i: i["ja_en_consistency"].update(checked=False))
    assert "integration schema" in errs_of(f2)
    assert f.ingest()["accepted"] == [] and f2.ingest()["accepted"] == []


def test_prompt_injection_text_stays_data_and_never_sets_a_status(tmp_path):
    f = full(tmp_path, changelog=CHANGELOG_INJ)
    assert INJECTED in json.dumps(f.bundle)
    assert f.ingest()["accepted"] == [f.uid]
    rec = read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    assert rec["review_status"] == "REVIEW_REQUIRED" and "HUMAN_APPROVED" not in json.dumps(rec)
    assert all(k not in rec for k in ("approval", "publication", "human_review"))


def test_an_agent_that_writes_an_approval_block_is_refused_at_delivery(tmp_path):
    f = full(tmp_path)
    assert f.ingest()["accepted"] == [f.uid]
    rec = read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    rec["approval"] = {"status": "HUMAN_APPROVED"}
    assert "APPROVAL_IN_AI_OUTPUT" in DR.record_problems(rec, f.uid, False, f.out)
    rec.pop("approval")
    rec["review_status"] = "HUMAN_APPROVED"
    assert "NOT_REVIEW_REQUIRED" in DR.record_problems(rec, f.uid, False, f.out)


# ---- synthetic data and stubs never enter production -----------------------------------------------------------------------------------

def test_a_synthetic_record_is_refused_in_execute_mode_but_is_only_a_dry_run_otherwise(tmp_path):
    f = full(tmp_path)
    assert f.ingest()["accepted"] == [f.uid]
    rec = read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    rec["synthetic"] = True
    assert "SYNTHETIC_RECORD" in DR.record_problems(rec, f.uid, True, f.out)
    assert "SYNTHETIC_RECORD" not in DR.record_problems(rec, f.uid, False, f.out)


def test_the_production_kiro_path_has_no_agent_stub_and_no_single_agent_entry():
    src = open(P.__file__, encoding="utf-8").read()
    for word in ("subprocess", "socket", "urllib", "http.client", "requests", "SyntheticTransport", "kiro_transport", "stub", "single_agent", "fallback"):
        assert word not in src, word
    assert P.execute_refusal.__doc__ and P.MAX_ANALYSES == 3 and P.MAX_DELIVERIES == 1


def test_the_kiro_path_reuses_the_main_agent_contract_and_adds_no_delivery_of_its_own():
    import adp
    mods = sorted(os.listdir(os.path.dirname(adp.__file__)))
    assert not [m for m in mods if m.startswith("kiro_") and ("deliver" in m or "agent" in m or "dual" in m)]
    assert AG.PROMPT_VERSION and DU.MANIFEST_FILE and D.STATES
