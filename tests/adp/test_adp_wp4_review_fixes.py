"""WP4 review round 1 regression tests (2026-wp4-review-v1). Synthetic data only, no network.
Each scope and plan test fails on 687eff6, where record scope and the report were trusted from the caller."""
import copy
import inspect
import json
import os

import pytest
from adp import collection as C
from adp import division as DV
from adp import kiro_division as KD
from adp import kiro_pinning as KP
from adp import kiro_scope as KS
from adp.util import read_json
from adp_helpers import NOW, make_plan, make_record, make_registry, make_source, write_run
from test_adp_wp4_division import make_entries
from test_adp_wp4_scope import declaration, partial_record, permit_all, report, scoped_run

REG = make_registry(make_source())
NOW_PIN = "2026-12-01T00:00:00Z"


def _run(tmp_path, rec, name, decl=None, rep=None, plan=None):
    p = plan or make_plan([rec], state="COLLECTION_PARTIAL")
    d = write_run(str(tmp_path / name), p, [rec])
    return KS.run_gate_scoped(d, REG, decl or declaration(), rep or report(), None, None, None, NOW, permit_all), d


def test_record_scope_parameter_is_gone():
    assert "record_scope" not in inspect.signature(KS.run_gate_scoped).parameters


def test_record_with_unapproved_source_reference_is_not_waived(tmp_path):
    rec = partial_record(source_id="other-src")  # plan candidate still says syn-tags
    res, _ = _run(tmp_path, rec, "a")
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE" and not res["scope_declaration"]["applied"]


def test_candidate_with_unapproved_source_is_not_waived(tmp_path):
    rec = partial_record()
    plan = make_plan([rec], state="COLLECTION_PARTIAL")
    plan["candidates"][0]["source_ids"] = ["syn-tags", "other-src"]
    res, _ = _run(tmp_path, rec, "b", plan=plan)
    assert res["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE" and not res["scope_declaration"]["applied"]


def test_record_without_candidate_or_with_wrong_id_is_not_waived(tmp_path):
    rec = partial_record()
    other = partial_record(uid="syn-release-v9-9-9")
    plan = make_plan([rec], state="COLLECTION_PARTIAL")
    d = write_run(str(tmp_path / "c"), plan, [rec, other])
    res = KS.run_gate_scoped(d, REG, declaration(), report(), None, None, None, NOW, permit_all)
    assert res["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE" and not res["scope_declaration"]["applied"]


def test_record_date_outside_window_is_read_from_the_record(tmp_path):
    rec = partial_record(published_date={"value": "2027-03-01", "precision": "day", "source": "synthetic"})
    res, _ = _run(tmp_path, rec, "d")
    assert res["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE" and res["verdict"] == "BLOCK"
    rec = partial_record(published_date={"value": "2026-12", "precision": "month", "source": "synthetic"})
    res, _ = _run(tmp_path, rec, "d2")
    assert not res["scope_declaration"]["applied"]


def test_unreadable_record_is_not_waived(tmp_path):
    rec = partial_record()
    d = write_run(str(tmp_path / "e"), make_plan([rec], state="COLLECTION_PARTIAL"), [rec], {"updates/bad.json": "{not json"})
    res = KS.run_gate_scoped(d, REG, declaration(), report(), None, None, None, NOW, permit_all)
    assert not res["scope_declaration"]["applied"] and res["verdict"] == "BLOCK"


def test_in_scope_record_is_still_waived(tmp_path):
    res, _ = scoped_run(tmp_path, declaration(), name="ok")
    assert res["verdict"] == "PASS" and res["scope_declaration"]["applied"]


def test_report_from_another_run_is_not_accepted(tmp_path):
    rec = partial_record()
    # The report knows a package wide source that is not in this run's plan, so it describes another run.
    rep = report(extra_wide=["syn-wide"])
    outs = [C.SourceOutcome("syn-tags", "REQUIRED", "OK", 1, scope="COMPLETE_HISTORY"), C.SourceOutcome("syn-wide", "REQUIRED", "OK", 1, scope="COMPLETE_HISTORY")]
    cfg = {"divisions": {"ide": {"required_for_package": True, "verified_in_phase1": False, "source_ids": []},
                         "crew": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["syn-tags"]}},
           "package_wide_source_ids": ["syn-wide"]}
    rep = DV.evaluate(cfg, C.CollectionResult("syn", C.completeness(outs), outs, [], {}))
    res, _ = _run(tmp_path, rec, "f", rep=rep)
    assert res["scope_declaration"]["reason"] == "REPORT_NOT_FOR_THIS_RUN" and res["verdict"] == "BLOCK"


def test_report_with_different_package_state_is_not_accepted(tmp_path):
    rec = partial_record()
    rep = copy.deepcopy(report())
    rep["package_state"] = "COMPLETE"
    res, _ = _run(tmp_path, rec, "g", rep=rep)
    assert res["scope_declaration"]["reason"] == "REPORT_NOT_FOR_THIS_RUN" and not res["scope_declaration"]["applied"]


@pytest.mark.parametrize("plan", [[], "x", {"package": "syn", "package_state": "COLLECTION_PARTIAL"},
                                  {"package": "syn", "package_state": "COLLECTION_PARTIAL", "candidates": {}, "source_completeness": {"required": []}},
                                  {"package": "syn", "package_state": "COLLECTION_PARTIAL", "candidates": [], "source_completeness": {"required": ["x"]}},
                                  {"package": "syn", "package_state": "COLLECTION_PARTIAL", "candidates": [], "source_completeness": []}])
def test_malformed_plan_returns_the_gate_block_result_not_an_exception(tmp_path, plan):
    rec = partial_record()
    d = write_run(str(tmp_path / "m"), make_plan([rec], state="COLLECTION_PARTIAL"), [rec])
    with open(os.path.join(d, "plan.json"), "w") as f:
        json.dump(plan, f)
    res = KS.run_gate_scoped(d, REG, declaration(), report(), None, None, None, NOW, permit_all)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is False
    assert res["scope_declaration"]["reason"] == "PLAN_UNREADABLE"


def test_malformed_plan_file_and_missing_plan_do_not_raise(tmp_path):
    rec = partial_record()
    d = write_run(str(tmp_path / "n"), make_plan([rec], state="COLLECTION_PARTIAL"), [rec])
    with open(os.path.join(d, "plan.json"), "w") as f:
        f.write("{")
    assert KS.run_gate_scoped(d, REG, declaration(), report(), None, None, None, NOW, permit_all)["verdict"] == "BLOCK"


@pytest.mark.parametrize("rep", [{}, {"divisions": 5}, {"divisions": {"crew": 1}, "base_package_state": "COMPLETE"}, []])
def test_malformed_report_does_not_raise_and_does_not_waive(tmp_path, rep):
    rec = partial_record()
    d = write_run(str(tmp_path / "r"), make_plan([rec], state="COLLECTION_PARTIAL"), [rec])
    res = KS.run_gate_scoped(d, REG, declaration(), rep, None, None, None, NOW, permit_all)
    assert res["verdict"] == "BLOCK" and not res["scope_declaration"]["applied"]


# ---------------------------------------------------------------------------------------- approval provenance
def test_contract_and_module_state_the_approval_provenance_limit():
    assert "reviewed committed path" in KS.__doc__
    ev = KS.evaluate_scope(declaration(), report(), None, NOW, permit_all)
    c = KS.publication_contract(ev, declaration())
    assert any("reviewed committed path" in r for r in c["requires"])


# ---------------------------------------------------------------------------------------------------- inventory
def _inv():
    pin = KP.pin_response("syn-page", "https://docs.example/changelog", b"body", NOW_PIN)
    return KD.build_inventory("kiro", make_entries(), [pin])[0]


def test_inventory_verifier_accepts_a_built_inventory():
    assert KD.verify_inventory(_inv()) == []


def test_inventory_verifier_rejects_tampering():
    def codes(inv):
        return {c for c, _ in KD.verify_inventory(inv)}
    inv = _inv()
    assert inv["records"]
    x = copy.deepcopy(inv); x["records"][0]["division"] = "web" if inv["records"][0]["division"] != "web" else "ide"
    assert "INVENTORY_SHA256" in codes(x)
    x = copy.deepcopy(inv); x["counts"]["records"] += 1
    assert "INVENTORY_COUNTS" in codes(x)
    x = copy.deepcopy(inv); x["records"].append(copy.deepcopy(x["records"][0]))
    assert "INVENTORY_DUPLICATE_ID" in codes(x)
    x = copy.deepcopy(inv); x["records"][0]["functional_classification"] = "product"
    assert "INVENTORY_CLASSIFICATION" in codes(x)
    x = copy.deepcopy(inv); x["records"][0]["content_sha256"] = "zz"
    assert "INVENTORY_HASH" in codes(x)
    x = copy.deepcopy(inv); x["records"][0].pop("publishable")
    assert "INVENTORY_RECORD" in codes(x)
    x = copy.deepcopy(inv); x["pins"] = x["pins"] + [None]
    assert "INVENTORY_PINS" in codes(x)
    x = copy.deepcopy(inv); del x["package"]
    assert "INVENTORY_FIELD" in codes(x)
    assert KD.verify_inventory({"schema_version": "x"})[0][0] == "INVENTORY_SCHEMA" and KD.verify_inventory([])[0][0] == "INVENTORY_SCHEMA"


# ------------------------------------------------------------------------------------------------------ pin URL
@pytest.mark.parametrize("url", ["https://docs.example/changelog?token=abc", "https://docs.example/changelog?", "https://docs.example/a?x=1#f"])
def test_pin_rejects_query_strings(url):
    with pytest.raises(KP.KiroPinError):
        KP.pin_response("syn-page", url, b"x", NOW_PIN)


def test_pin_without_query_still_works_and_verify_rejects_a_query():
    pin = KP.pin_response("syn-page", "https://docs.example/changelog", b"x", NOW_PIN)
    assert KP.verify_pin(pin) == []
    pin["url"] += "?t=1"
    assert any(c == "PIN_URL" for c, _ in KP.verify_pin(pin))
