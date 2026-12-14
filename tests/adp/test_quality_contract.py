"""TDC WP7: quality assessment contract v1 (src/adp/quality_contract.py)."""
import pytest

from adp import quality_contract as QC

T = {k: 95 for k in QC.AXES["TECHNICAL"]}
M = {k: 95 for k in QC.AXES["METADATA"]}


def test_rubric_is_chosen_by_the_record():
    assert QC.rubric_for({"analysis_state": "ANALYZED"}) == "TECHNICAL"
    assert QC.rubric_for({"record_kind": "METADATA_ONLY", "analysis_state": "NOT_ANALYZED"}) == "METADATA"
    with pytest.raises(ValueError):
        QC.rubric_for({"analysis_state": "TEMPLATE"})


def test_pass_needs_score_and_axis_floor():
    assert QC.assess("TECHNICAL", T)["verdict"] == "PASS"
    low = dict(T, safety=60)
    r = QC.assess("TECHNICAL", low)
    assert r["verdict"] == "FAIL" and any("axis below" in x for x in r["reasons"])
    assert QC.assess("TECHNICAL", {k: 89 for k in T})["verdict"] == "FAIL"


@pytest.mark.parametrize("finding", [{"severity": "CRITICAL"}, {"severity": "HIGH"}, {"severity": "MEDIUM", "safety": True}])
def test_severe_and_safety_findings_are_never_averaged_away(finding):
    r = QC.assess("TECHNICAL", {k: 100 for k in T}, [finding])
    assert r["verdict"] == "FAIL" and r["forced_fail"] and r["score"] == 100


def test_closed_findings_and_low_severity_do_not_force_fail():
    assert QC.assess("TECHNICAL", T, [{"severity": "HIGH", "open": False}, {"severity": "LOW"}, {"severity": "MEDIUM"}])["verdict"] == "PASS"


def test_metadata_only_is_not_penalized_for_missing_analysis_but_fails_on_fabrication():
    assert QC.assess("METADATA", M)["verdict"] == "PASS"
    assert QC.assess("METADATA", M, fabricated_analysis=True)["verdict"] == "FAIL"
    with pytest.raises(ValueError):
        QC.assess("METADATA", T)  # technical axes are not used for Metadata-only


def test_old_contract_is_its_own_column_and_never_converted():
    new = QC.assess("TECHNICAL", T)
    s = QC.side_by_side(81.9, new)
    assert s["old"] == {"score": 81.9, "verdict": "FAIL"} and s["new"]["verdict"] == "PASS"
    assert QC.side_by_side(None, new)["old"] == "NOT_EXECUTED"


@pytest.mark.parametrize("bad", [{}, dict(T, extra=1), dict(T, safety=101), dict(T, safety=True)])
def test_invalid_axis_scores_are_refused(bad):
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", bad)
