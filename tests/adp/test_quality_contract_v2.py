"""Closure WP1: three layer acceptance contract (src/adp/quality_contract_v2.py)."""
import pytest

from adp import quality_contract as V1
from adp import quality_contract_v2 as QC

T = {k: 95 for k in QC.AXES["TECHNICAL"]}
PERFECT = {k: 100 for k in QC.AXES["TECHNICAL"]}


@pytest.mark.parametrize("finding", [{"severity": "CRITICAL"}, {"severity": "HIGH"}, {"severity": "MEDIUM", "safety": True}])
def test_high_score_with_a_safety_defect_fails(finding):
    r = QC.assess("TECHNICAL", PERFECT, [finding])
    assert r["score"] == 100 and r["verdict"] == "FAIL" and r["forced_fail"] and r["layer"] == 1


def test_fabricated_analysis_fails_whatever_the_score():
    r = QC.assess("METADATA", {k: 100 for k in QC.AXES["METADATA"]}, fabricated_analysis=True)
    assert r["verdict"] == "FAIL" and r["forced_fail"]


def test_a_closed_or_low_severity_finding_does_not_trigger_layer1():
    r = QC.assess("TECHNICAL", T, [{"severity": "HIGH", "open": False}, {"severity": "LOW"}, {"severity": "MEDIUM"}])
    assert r["verdict"] == "ACCEPTED" and not r["forced_fail"]


def test_low_score_alone_is_not_a_forced_fail():
    r = QC.assess("TECHNICAL", {k: 85 for k in T})
    assert r["verdict"] == "NOT_ACCEPTED" and r["forced_fail"] is False and r["layer"] == 2


def test_axis_floor_is_a_layer2_condition():
    r = QC.assess("TECHNICAL", dict(PERFECT, safety=60))
    assert r["verdict"] == "NOT_ACCEPTED" and not r["forced_fail"] and any("axis below" in x for x in r["reasons"])


def test_layer3_goals_are_reported_and_never_change_the_verdict():
    a = QC.assess("TECHNICAL", {k: 91 for k in T})
    b = QC.assess("TECHNICAL", {k: 96 for k in T})
    assert a["verdict"] == b["verdict"] == "ACCEPTED"
    assert a["goals"]["score_target"]["met"] is False and b["goals"]["score_target"]["met"] is True


def test_v1_is_unchanged_and_v2_does_not_edit_it():
    assert V1.CONTRACT == "adp-quality-contract/1" and QC.CONTRACT == "adp-quality-contract/2"
    assert V1.assess("TECHNICAL", {k: 85 for k in T})["verdict"] == "FAIL"


def test_adoption_is_recorded_and_not_yet_approved():
    assert QC.ADOPTION["reason"] and QC.ADOPTION["start_conditions"] and QC.ADOPTION["approved"] is False


@pytest.mark.parametrize("bad", [{}, dict(T, extra=1), dict(T, safety=101), dict(T, safety=True)])
def test_invalid_axis_scores_are_refused(bad):
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", bad)


@pytest.mark.parametrize("finding", [{"severity": "critical"}, {"severity": " High "}, {"severity": "medium", "safety": True}])
def test_severity_is_case_normalized_and_still_fails(finding):
    r = QC.assess("TECHNICAL", PERFECT, [finding])
    assert r["verdict"] == "FAIL" and r["forced_fail"]


@pytest.mark.parametrize("finding", [{}, {"severity": None}, {"severity": "SEVERE"}, {"severity": 3}, "HIGH",
                                     {"severity": "HIGH", "open": None}, {"severity": "HIGH", "open": 0},
                                     {"severity": "MEDIUM", "safety": 1}])
def test_malformed_findings_are_refused_not_accepted(finding):
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", PERFECT, [finding])


def test_results_say_the_contract_is_not_adopted():
    for findings in ([], [{"severity": "HIGH"}]):
        r = QC.assess("TECHNICAL", PERFECT, findings)
        assert r["adopted"] is False and r["reference_only"] is True
