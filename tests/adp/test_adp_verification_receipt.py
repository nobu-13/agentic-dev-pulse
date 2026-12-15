"""Verification receipt (C1) and its negative and positive tests (C2). Synthetic data, fake clients and files only.
No AI is started, no Scheduled Task is run, nothing is fetched. Each negative test names the mandatory case number of the task (N1 to N25)."""
import json
import os
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from adp import agentic as AG
from adp import cli
from adp import delivery_run as DR
from adp import dual as DU
from adp import generator_contracts as GC
from adp import legacy_verification as LV
from adp import run_state as RS
from adp import verification_receipt as VR
from adp_helpers import NOW
from test_adp_ops044_target_integrity import V, _ad, _plan_decide, _prepare, _resume, _verify  # noqa: F401
from test_adp_session_cap import CFG, CHANGELOG, FILE, QUALITY, REL, TAGS, _inputs, _reg, wired  # noqa: F401 (wired is a fixture)

ROOT = Path(__file__).resolve().parents[2]


def _ctx(tmp_path, monkeypatch, n=3, verify=True, name="prep", sub=None):
    base = tmp_path / sub if sub else tmp_path
    base.mkdir(exist_ok=True)
    d, plan, dec, decision = _plan_decide(base, monkeypatch, _ad(V[:n], stable=V[:n]))
    assert _prepare(base, d, dec, out=name) == 0
    out = str(base / name)
    assert cli.main(["dual-prepare", "--out", out]) == 0
    if verify:
        assert _verify(base, d, plan, dec, out=name) == 0
    return SimpleNamespace(d=d, plan=plan, dec=dec, decision=decision, out=out, base=base, ids=sorted(decision["analyze_or_resume"]))


def _receipt(c):
    return json.loads(Path(c.out, VR.RECEIPT_FILE).read_text(encoding="utf-8"))


def _edit(c, fn, rehash=True):
    """Rewrite the receipt. rehash=True also recomputes receipt_sha256 (the writer who edits the file and its hash together)."""
    r = _receipt(c)
    fn(r)
    if rehash:
        r.pop("receipt_sha256", None)
        r = VR._with_hash(r, "receipt_sha256")
    Path(c.out, VR.RECEIPT_FILE).write_text(json.dumps(r), encoding="utf-8")


def _outputs(out, role):
    d = Path(out, DU.ROLE_DIR[role])
    d.mkdir(exist_ok=True)
    for f in sorted(os.listdir(os.path.join(out, "analysis-input"))):
        (d / f).write_text(json.dumps({"model": {"name": "m-" + role}, "update_id": f[:-5], "role": role}), encoding="utf-8")


def _register(out, role, rev=False):
    _outputs(out, role)
    return DU.register_run(out, role, "COMPLETED", NOW, "ref-" + role)


def _refused_register(c, code=None):
    _outputs(c.out, "A")
    with pytest.raises(DU.DualError) as e:
        DU.register_run(c.out, "A", "COMPLETED", NOW, "ref-A")
    assert "verification receipt required" in str(e.value)
    if code:
        assert code in str(e.value)
    assert DU.load_manifest(c.out)["runs"]["A"]["status"] == "PLANNED"  # nothing registered
    assert not os.path.exists(os.path.join(c.out, VR.POSTRUN_FILE))


def _codes(c, **kw):
    return VR.check(c.out, **kw)[1]


# ------------------------------------------------------------------------------------------------ positive

def test_p1_valid_analyze_receipt_lets_the_run_proceed(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    r = _receipt(c)
    assert _codes(c) == []
    assert r["receipt_schema_version"] == "adp-verification-receipt/v1" and r["result"] == "PASS" and r["order"] == 1
    assert r["prompt_generation_id"] == GC.current_prompt_contract()["generation"]
    assert {t["execution_mode"] for t in r["targets"]} == {"ANALYZE"}
    assert not VR._contains_output_key(r)  # no AI output hash in the pre-generation receipt
    for role in ("A", "B", "INTEGRATION"):
        _register(c.out, role)
    man = DU.load_manifest(c.out)
    assert [man["runs"][x]["status"] for x in ("A", "B", "INTEGRATION")] == ["COMPLETED"] * 3
    assert VR.postrun_problems(c.out, r, man) == []
    assert VR.ingest_check(c.out, man)["receipt_sha256"] == r["receipt_sha256"]
    assert cli.main(["run-receipt-check", "--out", c.out, "--decision", c.dec, "--plan", c.plan]) == 0


def test_p2_valid_resume_receipt_binds_the_run_state(tmp_path, wired, monkeypatch):
    rid = "syn-release-v1.4.0"
    _resume(monkeypatch, [rid])
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    assert _prepare(tmp_path, d, dec) == 0
    assert _prepare(tmp_path, d, dec, "--select", rid, out="resume/" + rid) == 0
    h = next(i for i in decision["items"] if i["update_id"] == rid)["candidate_content_sha256"]
    sd = Path(RS.item_dir(str(tmp_path / "state"), "syn", rid, h))
    sd.mkdir(parents=True)
    (sd / RS.STATE_FILE).write_text('{"stage": "AGENTS_DONE"}', encoding="utf-8")
    assert cli.main(["run-targets-verify", "--decision", dec, "--plan", plan, "--scheduled-definition", d, "--analyze-dir", str(tmp_path / "prep"),
                     "--resume-root", str(tmp_path / "resume"), "--state-root", str(tmp_path / "state")]) == 0
    rdir = str(tmp_path / "resume" / rid)
    r, probs = VR.check(rdir, state_root=str(tmp_path / "state"))
    assert probs == []
    assert {t["update_id"]: t["execution_mode"] for t in r["targets"]}[rid] == "RESUME"
    assert next(t for t in r["targets"] if t["update_id"] == rid)["run_state_sha256"]
    # N20: the committed run state changes after the receipt was issued
    (sd / RS.STATE_FILE).write_text('{"stage": "INGESTED"}', encoding="utf-8")
    assert "RECEIPT_RUN_STATE_CHANGED" in VR.check(rdir, state_root=str(tmp_path / "state"))[1]
    # without a state root the later stages do not compare the state (it advances during the run); only run-receipt-check does
    assert "RECEIPT_STATE_UNCHECKED" not in VR.check(rdir)[1] and "RECEIPT_RUN_STATE_CHANGED" not in VR.check(rdir)[1]


def test_p3_multiple_targets_within_the_cap(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch, n=3)
    r = _receipt(c)
    assert len(r["targets"]) == 3 == r["session_cap"] and _codes(c) == []
    assert [t["update_id"] for t in r["targets"]] == c.ids


def test_p4_existing_history_still_verifies_after_the_new_generation():
    for gen in ("prompt-contract-v3", "prompt-contract-v3-s", "prompt-contract-v3-t"):
        assert GC.verify_historical_generation(gen)["verified"] is True
    assert [p["generation"] for p in GC.PROMPT_CONTRACTS if p["status"] == GC.CURRENT] == ["prompt-contract-v3-u"]


def test_p5_current_contract_revalidation_of_legacy_candidates_is_unchanged():
    sid = "closure-r1"
    uid, path, cand, doc = LV.load_set(sid)[0]
    parent = json.loads(next((ROOT / "data" / "updates" / uid).glob("*/data.json")).read_text(encoding="utf-8"))
    assert LV.verify_legacy_revision(cand, doc, parent, sid) == []


# ------------------------------------------------------------------------------------------------ negative

def test_n1_n2_no_receipt_stops_register_integration_ingest_and_delivery(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch, verify=False)  # N2: run-targets-verify was not run
    assert not os.path.exists(os.path.join(c.out, VR.RECEIPT_FILE))
    _refused_register(c, "RECEIPT_MISSING")
    assert cli.main(["dual-register-run", "--out", c.out, "--role", "A", "--status", "COMPLETED"]) == 2
    with pytest.raises(DU.DualError):
        DU.dual_integration_prepare(c.out, NOW)
    with pytest.raises(DU.DualError):
        DU.dual_ingest(None, None, None, c.out, NOW)
    with pytest.raises(AG.AgenticError) as e:  # the single-agent ingest of a bound directory is refused too (no registered, bound outputs)
        AG.ingest(None, None, None, c.out, NOW)
    assert "verification receipt required" in str(e.value)
    assert VR.delivery_problems(c.out, c.ids[0]) == ["RECEIPT_MISSING"]
    assert "RECEIPT_MISSING" in DR.record_problems({}, c.ids[0], False, c.out)
    assert cli.main(["run-receipt-check", "--out", c.out]) == 1


def test_n3_failed_verification_leaves_no_receipt_and_revokes_the_old_one(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    bp = Path(c.out, "analysis-input", c.ids[0] + ".json")
    b = json.loads(bp.read_text(encoding="utf-8"))
    b["candidate"]["content_sha256"] = "5" * 64
    bp.write_text(json.dumps(b), encoding="utf-8")
    assert _verify(c.base, c.d, c.plan, c.dec) == 1
    assert not os.path.exists(os.path.join(c.out, VR.RECEIPT_FILE))
    _refused_register(c, "RECEIPT_MISSING")


def test_n4_tampered_receipt(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r.__setitem__("version_note", "x"), rehash=False)
    assert "RECEIPT_SCHEMA" in _codes(c)
    c2 = _ctx(tmp_path, monkeypatch, sub="b")
    _edit(c2, lambda r: r["targets"][0].__setitem__("version", "9.9.9"), rehash=False)
    assert _codes(c2) == ["RECEIPT_TAMPERED"]
    _refused_register(c2, "RECEIPT_TAMPERED")


def test_n5_receipt_of_another_run(tmp_path, wired, monkeypatch):
    a = _ctx(tmp_path, monkeypatch, n=3, sub="a")
    b = _ctx(tmp_path, monkeypatch, n=2, sub="b")
    Path(a.out, VR.RECEIPT_FILE).write_text(Path(b.out, VR.RECEIPT_FILE).read_text(encoding="utf-8"), encoding="utf-8")
    codes = _codes(a)
    assert "RECEIPT_OTHER_RUN" in codes and "RECEIPT_DECISION_MISMATCH" in codes
    _refused_register(a, "RECEIPT_OTHER_RUN")


def test_n6_stale_run_receipt(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r.__setitem__("issued_at", "2000-01-01T00:00:00Z"))
    assert "RECEIPT_STALE" in _codes(c)
    # binding the directory again (a new analyze-prepare) removes the receipt of the earlier run
    first = _receipt(c)
    c2 = _ctx(tmp_path, monkeypatch, sub="s2")
    assert _prepare(c2.base, c2.d, c2.dec, out="prep") == 0
    assert not os.path.exists(os.path.join(c2.out, VR.RECEIPT_FILE)) and first["receipt_sha256"]


@pytest.mark.parametrize("field,code", [("decision_sha256", "RECEIPT_DECISION_MISMATCH"), ("plan_sha256", "RECEIPT_PLAN_MISMATCH")])
def test_n7_n8_decision_and_plan_hash_mismatch(tmp_path, wired, monkeypatch, field, code):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r.__setitem__(field, "a" * 64))
    assert code in _codes(c)
    _refused_register(c, code)


def test_n8_plan_given_to_the_check_must_match(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    other = tmp_path / "other-plan.json"
    other.write_text(json.dumps({"package": "syn", "candidates": []}), encoding="utf-8")
    assert cli.main(["run-receipt-check", "--out", c.out, "--plan", str(other)]) == 1


@pytest.mark.parametrize("field,code", [("version", "RECEIPT_VERSION_MISMATCH"), ("source_commit", "RECEIPT_SOURCE_MISMATCH"),
                                        ("expected_hash", "RECEIPT_EXPECTED_HASH_MISMATCH")])
def test_n9_n10_n11_target_version_commit_and_expected_hash_mismatch(tmp_path, wired, monkeypatch, field, code):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r["targets"][0].__setitem__(field, "tampered"))
    assert code in _codes(c)
    _refused_register(c, code)


def test_n12_input_artifact_swap(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    bp = Path(c.out, "analysis-input", c.ids[0] + ".json")
    b = json.loads(bp.read_text(encoding="utf-8"))
    b["constraints_note"] = "swapped after verification"
    bp.write_text(json.dumps(b), encoding="utf-8")
    assert "RECEIPT_INPUT_MISMATCH" in _codes(c)
    _refused_register(c, "RECEIPT_INPUT_MISMATCH")


def test_n13_prompt_generation_mismatch(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r.__setitem__("prompt_generation_id", "prompt-contract-v3-t"))
    assert "RECEIPT_PROMPT_GENERATION_MISMATCH" in _codes(c)
    c2 = _ctx(tmp_path, monkeypatch, sub="b")
    _edit(c2, lambda r: r.__setitem__("generator_contract", "b" * 64))
    assert "RECEIPT_PROMPT_GENERATION_MISMATCH" in _codes(c2)
    _refused_register(c2, "RECEIPT_PROMPT_GENERATION_MISMATCH")
    c3 = _ctx(tmp_path, monkeypatch, sub="c")  # the current generation moved on after issue
    old = GC.current_prompt_contract()
    monkeypatch.setattr(GC, "current_prompt_contract", lambda root=None: dict(old, generation="prompt-contract-v3-zz"))
    assert "RECEIPT_PROMPT_GENERATION_MISMATCH" in _codes(c3)


def test_n14_unregistered_legacy_candidate_is_not_a_target(tmp_path, wired, monkeypatch):
    legacy = json.loads((ROOT / "src" / "adp" / "legacy_verification_registry.json").read_text(encoding="utf-8"))["entries"][0]["update_id"]
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r["targets"].append(dict(r["targets"][0], update_id=legacy)))
    assert "RECEIPT_TARGET_SET_MISMATCH" in _codes(c)
    c2 = _ctx(tmp_path, monkeypatch, sub="b")  # a bundle of a candidate the decision never approved
    src = Path(c2.out, "analysis-input", c2.ids[0] + ".json")
    Path(c2.out, "analysis-input", legacy + ".json").write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    assert "RECEIPT_TARGET_NOT_APPROVED" in _codes(c2)


def test_n15_legacy_verification_path_cannot_bypass(tmp_path, wired, monkeypatch):
    for mod in ("legacy_verification.py", "legacy_candidate_revalidation.py"):
        p = ROOT / "src" / "adp" / mod
        if p.exists():
            assert "verification_receipt" not in p.read_text(encoding="utf-8")  # it can neither issue nor satisfy a receipt
    for p in (ROOT / "src" / "adp").glob("*.py"):
        # candidate_lineage.py is the offline lineage checker; test_adp_candidate_lineage pins that no other module imports it
        if p.name not in ("legacy_verification.py", "legacy_candidate_revalidation.py", "candidate_lineage.py"):
            assert "legacy_verification" not in p.read_text(encoding="utf-8")
    c = _ctx(tmp_path, monkeypatch, verify=False)
    with GC.historical_verification("prompt-contract-v3-s"):  # a legacy verification context does not open the receipt requirement
        _refused_register(c, "RECEIPT_MISSING")
        assert "RECEIPT_MISSING" in VR.check(c.out)[1]


def test_n16_analyze_resume_switch(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r["targets"][0].__setitem__("execution_mode", "RESUME"))
    assert "RECEIPT_MODE_MISMATCH" in _codes(c)
    _refused_register(c, "RECEIPT_MODE_MISMATCH")


def test_n17_cumulative_cap_exceeded(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r["targets"].append(dict(r["targets"][0], update_id="syn-release-v1.2.0")))
    codes = _codes(c)
    assert "RECEIPT_CAP_EXCEEDED" in codes and "RECEIPT_TARGET_SET_MISMATCH" in codes
    # a decision above the definition's cap of 3 is refused by run-targets-verify itself and issues no receipt
    c2 = _ctx(tmp_path, monkeypatch, sub="b")
    dd = json.loads(Path(c2.dec).read_text(encoding="utf-8"))
    dd["effective_session_cap"] = 4
    bad = tmp_path / "cap4.json"
    bad.write_text(json.dumps(dd), encoding="utf-8")
    assert _verify(c2.base, c2.d, c2.plan, str(bad)) == 2
    assert not os.path.exists(os.path.join(c2.out, VR.RECEIPT_FILE))
    # the cap recorded in the binding marker must equal the receipt's
    assert _verify(c2.base, c2.d, c2.plan, c2.dec) == 0
    assert _codes(c2) == []
    _edit(c2, lambda r: r.__setitem__("session_cap", 4))
    assert "RECEIPT_CAP_MISMATCH" in _codes(c2)


def test_n18_receipt_reuse(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _register(c.out, "A")
    man = DU.load_manifest(c.out)
    man["runs"]["A"].update(status="PLANNED", outputs={})  # replay: the run looks unregistered again
    (Path(c.out) / DU.MANIFEST_FILE).write_text(json.dumps(man), encoding="utf-8")
    with pytest.raises(DU.DualError) as e:
        DU.register_run(c.out, "A", "COMPLETED", NOW, "ref-A2")
    assert "RECEIPT_REUSED" in str(e.value)
    # the same receipt copied to another run directory fails its binding (other run, other inputs)
    c2 = _ctx(tmp_path, monkeypatch, n=2, sub="b")
    Path(c2.out, VR.RECEIPT_FILE).write_text(Path(c.out, VR.RECEIPT_FILE).read_text(encoding="utf-8"), encoding="utf-8")
    assert "RECEIPT_OTHER_RUN" in _codes(c2)


def test_n19_decision_changed_after_issue(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    dd = json.loads(Path(c.dec).read_text(encoding="utf-8"))
    dd["carried_over"] = ["x-extra"]
    Path(c.dec).write_text(json.dumps(dd), encoding="utf-8")
    assert "RECEIPT_DECISION_CHANGED" in VR.check(c.out, decision=dd)[1]
    assert cli.main(["run-receipt-check", "--out", c.out, "--decision", c.dec]) == 1
    # the copy of the decision inside the binding marker is also bound by its own hash
    mp = Path(c.out, VR.MARKER_FILE)
    m = json.loads(mp.read_text(encoding="utf-8"))
    m["decision"]["carried_over"] = ["x-extra"]
    mp.write_text(json.dumps(m), encoding="utf-8")
    assert _codes(c) == ["RECEIPT_BINDING_INVALID"]
    _refused_register(c, "RECEIPT_BINDING_INVALID")


def test_n21_receipt_to_output_artifact_binding_is_illegal(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _edit(c, lambda r: r["targets"][0].__setitem__("output_sha256", "c" * 64))
    assert _codes(c) == ["RECEIPT_ILLEGAL_OUTPUT_BINDING"]
    c2 = _ctx(tmp_path, monkeypatch, sub="b")
    for role in ("A", "B", "INTEGRATION"):
        _register(c2.out, role)
    pr = Path(c2.out, VR.POSTRUN_FILE)
    lines = [json.loads(x) for x in pr.read_text(encoding="utf-8").splitlines()]
    lines[0]["receipt_sha256"] = "d" * 64  # a post-run record that names another receipt
    pr.write_text("\n".join(json.dumps(x) for x in lines) + "\n", encoding="utf-8")
    with pytest.raises(VR.ReceiptError) as e:
        VR.ingest_check(c2.out, DU.load_manifest(c2.out))
    assert e.value.code == "RECEIPT_POSTRUN_OTHER_RECEIPT"


def test_n22_unverified_artifact_registration(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    man = DU.load_manifest(c.out)
    man["updates"]["syn-release-v9.9.9"] = dict(man["updates"][c.ids[0]])
    (Path(c.out) / DU.MANIFEST_FILE).write_text(json.dumps(man), encoding="utf-8")
    _refused_register(c, "RECEIPT_TARGET_NOT_APPROVED")


def test_n23_unverified_artifact_delivery(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    assert VR.delivery_problems(c.out, c.ids[0]) == []  # approved target, no role registered yet
    assert VR.delivery_problems(c.out, "syn-release-v9.9.9") == ["RECEIPT_TARGET_NOT_APPROVED"]
    for role in ("A", "B", "INTEGRATION"):
        _register(c.out, role)
    assert VR.delivery_problems(c.out, c.ids[0]) == []
    pr = Path(c.out, VR.POSTRUN_FILE)
    pr.write_text("", encoding="utf-8")  # post-run record removed: outputs are no longer bound to the receipt
    assert VR.delivery_problems(c.out, c.ids[0]) == ["RECEIPT_POSTRUN_MISSING"]
    assert "RECEIPT_POSTRUN_MISSING" in DR.record_problems({}, c.ids[0], False, c.out)
    os.remove(os.path.join(c.out, VR.RECEIPT_FILE))
    assert VR.delivery_problems(c.out, c.ids[0]) == ["RECEIPT_MISSING"]


def test_n24_receipt_and_hash_edited_together_is_still_rederived(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    bp = Path(c.out, "analysis-input", c.ids[0] + ".json")
    b = json.loads(bp.read_text(encoding="utf-8"))
    b["candidate"]["content_sha256"] = "6" * 64  # the bundle is swapped for another candidate hash ...
    bp.write_text(json.dumps(b), encoding="utf-8")
    from adp import agentic as AG
    _edit(c, lambda r: r["targets"][0].update(input_bundle_sha256=AG.input_sha256(b), expected_hash="6" * 64))  # ... and receipt and its hash follow
    codes = _codes(c)
    assert "RECEIPT_EXPECTED_HASH_MISMATCH" in codes  # the decision copy still says what was approved
    _refused_register(c, "RECEIPT_EXPECTED_HASH_MISMATCH")


def test_n25_abnormal_termination_of_the_verification(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    assert os.path.exists(os.path.join(c.out, VR.RECEIPT_FILE))

    def boom(*a, **k):
        raise OSError("disk gone")
    monkeypatch.setattr(VR, "write_receipt", boom)
    assert _verify(c.base, c.d, c.plan, c.dec) == 2
    assert not os.path.exists(os.path.join(c.out, VR.RECEIPT_FILE))
    assert not [f for f in os.listdir(c.out) if f.startswith(".tmp-")]
    _refused_register(c, "RECEIPT_MISSING")
    monkeypatch.undo()
    # a crash while the temp file is written leaves no receipt and no half file under the final name
    real_replace = os.replace
    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("killed")))
    with pytest.raises(OSError):
        VR.atomic_write_json(os.path.join(c.out, VR.RECEIPT_FILE), {"x": 1})
    monkeypatch.setattr(os, "replace", real_replace)
    assert not os.path.exists(os.path.join(c.out, VR.RECEIPT_FILE))
    assert not [f for f in os.listdir(c.out) if f.startswith(".tmp-")]


def test_receipt_has_deterministic_canonical_hash(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    r = _receipt(c)
    body = {k: v for k, v in r.items() if k != "receipt_sha256"}
    assert VR._sha(dict(reversed(list(body.items())))) == r["receipt_sha256"]  # key order does not matter


def test_manual_directory_without_a_run_binding_is_not_a_scheduled_run(tmp_path, wired, monkeypatch):
    """The manual flow (analyze-prepare without --run-decision) writes no binding: the receipt is not required there (documented limit)."""
    out = str(tmp_path / "manual")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--session-cap", "3", "--latest-stable", "1"]) == 0
    assert not VR.is_bound(out) and VR.require(out) is None


def test_the_receipt_step_is_in_the_prompt_text_but_prompt_text_is_not_the_enforcement():
    t = (ROOT / "docs/ops/scheduled-tasks/run-prompt.md").read_text(encoding="utf-8")
    assert "run-receipt-check" in t and "verification-receipt.json" in t
    assert re.search(r"Python does not (start|launch)", t)


def test_prompt_generation_v3u_follows_the_v3s_to_v3t_pattern_and_keeps_old_pins():
    byid = {p["generation"]: p for p in GC.PROMPT_CONTRACTS}
    u, t = byid["prompt-contract-v3-u"], byid["prompt-contract-v3-t"]
    assert u["status"] == GC.CURRENT and t["status"] == GC.LEGACY and u["prompt_version"] == t["prompt_version"] == "agentic-analysis-prompt/v3"
    assert u["instructions_sha256"] == t["instructions_sha256"] and u["output_schema_sha256"] == t["output_schema_sha256"]
    assert u["run_prompt_sha256"] != t["run_prompt_sha256"] and t["run_prompt_sha256"].startswith("d6d5d3eb")
    tr = GC.PROMPT_CONTRACT_TRANSITIONS[-1]
    assert (tr["generation"], tr["from_status"], tr["to_status"], tr["superseded_by"]) == ("prompt-contract-v3-t", "CURRENT", "LEGACY", "prompt-contract-v3-u")
    assert GC.HISTORICAL_PINS["prompt-contract-v3-t"]["commit"] == "849cdd2842a850ae269c9a38e62f84200c0996c9"
    assert set(GC.HISTORICAL_PINS["prompt-contract-v3-t"]["blobs"]) == {*GC.PROMPT_CONTRACT_FILES.values(), *GC.SCHEDULED_DEFINITION_PINS["prompt-contract-v3-t"]}
    assert GC.SCHEDULED_DEFINITION_PINS["prompt-contract-v3-t"]["docs/ops/scheduled-tasks/aidlc.json"].startswith("d14f2c7e")


# ------------------------------------------------------------------------------------------------ review iteration 1

def _delete_marker(c):
    os.remove(os.path.join(c.out, VR.MARKER_FILE))


def test_r1_deleting_the_marker_after_dual_prepare_does_not_unbind_the_directory(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    man = DU.load_manifest(c.out)
    assert man[VR.MANIFEST_BINDING_KEY] == VR.read_binding(c.out)["binding_sha256"]
    _register(c.out, "A")
    _delete_marker(c)
    assert VR.is_bound(c.out) and "RECEIPT_BINDING_UNREADABLE" in _codes(c)
    _outputs(c.out, "B")
    with pytest.raises(DU.DualError) as e:
        DU.register_run(c.out, "B", "COMPLETED", NOW, "ref-B")
    assert "verification receipt required" in str(e.value)
    with pytest.raises(DU.DualError):
        DU.dual_integration_prepare(c.out, NOW)
    with pytest.raises(DU.DualError):
        DU.dual_ingest(None, None, None, c.out, NOW)
    with pytest.raises(AG.AgenticError):
        AG.ingest(None, None, None, c.out, NOW, output_subdir="dual-final")
    assert VR.delivery_problems(c.out, c.ids[0]) == ["RECEIPT_BINDING_UNREADABLE"]
    assert cli.main(["run-receipt-check", "--out", c.out]) == 1


def test_r2_a_marker_other_than_the_one_dual_prepare_recorded_is_refused(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    m = VR.read_binding(c.out)
    m.pop("binding_sha256")
    m["created_at"] = "2001-01-01T00:00:00Z"
    Path(c.out, VR.MARKER_FILE).write_text(json.dumps(VR._with_hash(m, "binding_sha256")), encoding="utf-8")
    assert _codes(c) == ["RECEIPT_BINDING_CHANGED"]


def test_r3_resume_with_state_root_through_register_ingest_and_delivery(tmp_path, wired, monkeypatch):
    rid = "syn-release-v1.4.0"
    _resume(monkeypatch, [rid])
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    assert _prepare(tmp_path, d, dec) == 0
    assert _prepare(tmp_path, d, dec, "--select", rid, out="resume/" + rid) == 0
    h = next(i for i in decision["items"] if i["update_id"] == rid)["candidate_content_sha256"]
    sd = Path(RS.item_dir(str(tmp_path / "state"), "syn", rid, h))
    sd.mkdir(parents=True)
    (sd / RS.STATE_FILE).write_text('{"stage": "AGENTS_DONE"}', encoding="utf-8")
    rdir = str(tmp_path / "resume" / rid)
    assert cli.main(["dual-prepare", "--out", str(tmp_path / "prep")]) == 0
    assert cli.main(["dual-prepare", "--out", rdir]) == 0
    assert cli.main(["run-targets-verify", "--decision", dec, "--plan", plan, "--scheduled-definition", d, "--analyze-dir", str(tmp_path / "prep"),
                     "--resume-root", str(tmp_path / "resume"), "--state-root", str(tmp_path / "state")]) == 0
    rc = ["run-receipt-check", "--out", rdir, "--decision", dec, "--plan", plan, "--state-root", str(tmp_path / "state"), "--scheduled-definition", d]
    assert cli.main(rc) == 0
    for role in ("A", "B", "INTEGRATION"):  # the register stage passes no state root and is not refused
        _register(rdir, role)
    man = DU.load_manifest(rdir)
    assert VR.ingest_check(rdir, man) is not None
    assert VR.delivery_problems(rdir, rid) == []
    (sd / RS.STATE_FILE).write_text('{"stage": "INGESTED"}', encoding="utf-8")  # the pre-run check with the state root detects a change
    assert cli.main(rc) == 1
    assert VR.delivery_problems(rdir, rid) == []  # the state advances during the run, so later stages do not compare it


def test_r4_run_receipt_check_compares_the_cap_with_the_definition(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    assert cli.main(["run-receipt-check", "--out", c.out, "--decision", c.dec, "--plan", c.plan, "--scheduled-definition", c.d]) == 0
    assert "RECEIPT_CAP_MISMATCH" in _codes(c, expected_cap=2)
    m = VR.read_binding(c.out)
    m.pop("binding_sha256")
    m["session_cap"] = 9  # a binding above the system maximum is never valid, whatever the decision says
    Path(c.out, VR.MARKER_FILE).write_text(json.dumps(VR._with_hash(m, "binding_sha256")), encoding="utf-8")
    man = DU.load_manifest(c.out)
    man[VR.MANIFEST_BINDING_KEY] = VR.read_binding(c.out)["binding_sha256"]
    Path(c.out, DU.MANIFEST_FILE).write_text(json.dumps(man), encoding="utf-8")
    assert "RECEIPT_CAP_MISMATCH" in _codes(c)


def test_r5_registration_write_order_leaves_a_recoverable_state(tmp_path, wired, monkeypatch):
    c = _ctx(tmp_path, monkeypatch)
    _outputs(c.out, "A")
    real = VR.record_postrun
    monkeypatch.setattr(VR, "record_postrun", lambda *a, **k: (_ for _ in ()).throw(OSError("crash")))
    with pytest.raises(OSError):
        DU.register_run(c.out, "A", "COMPLETED", NOW, "ref-A")
    assert DU.load_manifest(c.out)["runs"]["A"]["status"] == "PLANNED"  # nothing half registered
    monkeypatch.setattr(VR, "record_postrun", real)
    DU.register_run(c.out, "A", "COMPLETED", NOW, "ref-A")  # the retry succeeds
    _outputs(c.out, "B")
    monkeypatch.setattr(VR, "consume", lambda *a, **k: (_ for _ in ()).throw(OSError("crash")))
    with pytest.raises(OSError):
        DU.register_run(c.out, "B", "COMPLETED", NOW, "ref-B")  # crash after manifest and post-run record
    man = DU.load_manifest(c.out)
    assert man["runs"]["B"]["status"] == "COMPLETED" and VR.postrun_problems(c.out, _receipt(c), man) == []
