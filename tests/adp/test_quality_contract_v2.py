"""Closure WP1: three layer acceptance contract (src/adp/quality_contract_v2.py)."""
import pytest

from adp import quality_contract as V1
from adp import quality_contract_v2 as QC

T = {k: 95 for k in QC.AXES["TECHNICAL"]}
PERFECT = {k: 100 for k in QC.AXES["TECHNICAL"]}
L2 = {k: True for k in QC.LAYER2_CONDITIONS}  # every Layer 2 independent acceptance condition measured and satisfied


@pytest.mark.parametrize("finding", [{"severity": "CRITICAL"}, {"severity": "HIGH"}, {"severity": "MEDIUM", "safety": True}])
def test_high_score_with_a_safety_defect_fails(finding):
    r = QC.assess("TECHNICAL", PERFECT, [finding])
    assert r["score"] == 100 and r["verdict"] == "FAIL" and r["forced_fail"] and r["layer"] == 1


def test_fabricated_analysis_fails_whatever_the_score():
    r = QC.assess("METADATA", {k: 100 for k in QC.AXES["METADATA"]}, fabricated_analysis=True)
    assert r["verdict"] == "FAIL" and r["forced_fail"]


def test_a_closed_or_low_severity_finding_does_not_trigger_layer1():
    r = QC.assess("TECHNICAL", T, [{"severity": "HIGH", "open": False}, {"severity": "LOW"}, {"severity": "MEDIUM"}], layer2=L2)
    assert r["verdict"] == "ACCEPTED" and not r["forced_fail"]


def test_low_score_alone_is_not_a_forced_fail():
    r = QC.assess("TECHNICAL", {k: 85 for k in T})
    assert r["verdict"] == "NOT_ACCEPTED" and r["forced_fail"] is False and r["layer"] == 2


def test_axis_floor_is_a_layer2_condition():
    r = QC.assess("TECHNICAL", dict(PERFECT, safety=60))
    assert r["verdict"] == "NOT_ACCEPTED" and not r["forced_fail"] and any("axis below" in x for x in r["reasons"])


def test_layer3_goals_are_reported_and_never_change_the_verdict():
    a = QC.assess("TECHNICAL", {k: 91 for k in T}, layer2=L2)
    b = QC.assess("TECHNICAL", {k: 96 for k in T}, layer2=L2)
    assert a["verdict"] == b["verdict"] == "ACCEPTED"
    assert a["goals"]["score_target"]["met"] is False and b["goals"]["score_target"]["met"] is True


def test_v1_is_unchanged_and_v2_does_not_edit_it():
    assert V1.CONTRACT == "adp-quality-contract/1" and QC.CONTRACT == "adp-quality-contract/2"
    assert V1.assess("TECHNICAL", {k: 85 for k in T})["verdict"] == "FAIL"


def test_adoption_is_recorded_and_not_yet_approved():
    # The human approval of the adoption policy is not recorded in the Ledger in this repository, so the state stays "proposal"
    # (docs/ops/phase-1.1-final-defect-closure/quality-contract-v2-adoption-report.md). It may flip only together with that record.
    assert QC.ADOPTION["reason"] and QC.ADOPTION["start_conditions"] and QC.ADOPTION["approved"] is False
    assert QC.ADOPTION["unmet_conditions"] and "never an approval of an individual article" in QC.ADOPTION["scope"]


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


# ---- HD-V2-ADOPTION: the approved three layers (OPS integration)

LAYER1_COUNTERS = [("semantic_mismatches", "major semantic mismatch"), ("quality_gate_blocks", "Quality Gate BLOCK"),
                   ("evidence_integrity_violations", "Evidence Integrity violation")]


@pytest.mark.parametrize("finding", [{"severity": "CRITICAL"}, {"severity": "HIGH"}, {"severity": "MEDIUM", "safety": True}])
def test_a_serious_defect_is_never_offset_by_any_score_or_goal(finding):
    for rubric, axes in QC.AXES.items():
        r = QC.assess(rubric, {k: 100 for k in axes}, [finding])
        assert r["score"] == 100 and r["verdict"] == "FAIL" and r["forced_fail"] and r["layer"] == 1
        assert r["goals"]["score_target"]["met"] and r["goals"]["new_score_target"]["met"]  # every Layer 3 goal met, still FAIL


@pytest.mark.parametrize("counter,label", LAYER1_COUNTERS)
def test_each_remaining_layer1_condition_forces_a_fail_at_a_perfect_score(counter, label):
    r = QC.assess("TECHNICAL", PERFECT, **{counter: 1})
    assert r["verdict"] == "FAIL" and r["forced_fail"] and r["layer"] == 1 and any(label in x for x in r["reasons"])
    assert QC.assess("TECHNICAL", PERFECT, layer2=L2, **{counter: 0})["verdict"] == "ACCEPTED"


@pytest.mark.parametrize("counter,label", LAYER1_COUNTERS)
@pytest.mark.parametrize("bad", [-1, 1.5, True, "1", None])
def test_layer1_counters_reject_malformed_values_instead_of_passing(counter, label, bad):
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", PERFECT, **{counter: bad})


def test_layer3_reports_the_old_95_and_the_new_90_target_and_never_changes_the_verdict():
    r = QC.assess("TECHNICAL", {k: 92 for k in T}, layer2=L2)
    assert r["goals"]["score_target"] == {"target": 95, "met": False} and r["goals"]["new_score_target"] == {"target": 90, "met": True}
    assert r["verdict"] == "ACCEPTED"
    low = QC.assess("TECHNICAL", {k: 89 for k in T})
    assert low["goals"]["new_score_target"]["met"] is False and low["verdict"] == "NOT_ACCEPTED" and not low["forced_fail"]  # by the Layer 2 threshold, not Layer 3


# ---- C5: Layer 2 independent acceptance, unmeasured values, Metadata-only, past verdicts

M = {k: 100 for k in QC.AXES["METADATA"]}


def test_layer2_conditions_are_the_approved_eight():
    assert QC.LAYER2_CONDITIONS == ("technical_accuracy", "mandatory_audit_scope_complete", "source_eligibility", "revision_provenance",
                                    "ci_success", "human_gate_effective", "required_environment_verified", "phase2_compatible")


def test_all_layer2_conditions_met_at_a_high_score_is_accepted():
    assert QC.assess("TECHNICAL", PERFECT, layer2=L2)["verdict"] == "ACCEPTED"


@pytest.mark.parametrize("key", ["mandatory_audit_scope_complete", "human_gate_effective"] + [k for k in QC.LAYER2_CONDITIONS if k not in ("mandatory_audit_scope_complete", "human_gate_effective")])
def test_an_unsatisfied_layer2_condition_is_not_a_pass_even_at_a_perfect_score(key):
    r = QC.assess("TECHNICAL", PERFECT, layer2=dict(L2, **{key: False}))
    assert r["verdict"] == "NOT_ACCEPTED" and r["forced_fail"] is False and r["layer"] == 2 and any(key in x for x in r["reasons"])


@pytest.mark.parametrize("layer2", [None, {}, dict(L2, ci_success=None)])
def test_an_unmeasured_layer2_condition_is_not_a_pass(layer2):
    r = QC.assess("TECHNICAL", PERFECT, layer2=layer2)
    assert r["verdict"] == "NOT_ACCEPTED" and not r["forced_fail"] and any("not measured" in x for x in r["reasons"])


@pytest.mark.parametrize("bad", [{"nope": True}, dict(L2, ci_success=1), dict(L2, ci_success="yes"), [("ci_success", True)]])
def test_malformed_layer2_is_refused(bad):
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", PERFECT, layer2=bad)


@pytest.mark.parametrize("counter", ["semantic_mismatches"])
def test_a_major_ja_en_mismatch_fails_a_perfect_score_with_layer2_met(counter):
    r = QC.assess("TECHNICAL", PERFECT, layer2=L2, **{counter: 1})
    assert r["verdict"] == "FAIL" and r["forced_fail"] and any("semantic mismatch" in x for x in r["reasons"])


def test_layer1_is_decided_before_layer2():
    r = QC.assess("TECHNICAL", PERFECT, [{"severity": "CRITICAL"}], layer2=dict(L2, ci_success=False))
    assert r["verdict"] == "FAIL" and r["layer"] == 1 and not any("Layer 2" in x for x in r["reasons"])


def test_missing_the_90_and_95_goals_alone_is_never_a_forced_fail():
    r = QC.assess("TECHNICAL", {k: 80 for k in T}, layer2=L2)
    assert r["score"] == 80 and r["verdict"] == "NOT_ACCEPTED" and r["forced_fail"] is False and r["layer"] == 2
    assert r["goals"]["score_target"]["met"] is False and r["goals"]["new_score_target"]["met"] is False
    ok = QC.assess("TECHNICAL", {k: 91 for k in T}, layer2=L2)  # misses the old 95 goal only: accepted
    assert ok["verdict"] == "ACCEPTED" and ok["goals"]["score_target"]["met"] is False


def test_metadata_only_is_not_failed_or_penalized_for_lacking_technical_analysis():
    assert not any("technical" in k for k in QC.AXES["METADATA"])
    r = QC.assess("METADATA", M, layer2=dict(L2, technical_accuracy=True), qualitative_goals={"readability": True})
    assert r["rubric"] == "METADATA" and r["verdict"] == "ACCEPTED" and not r["forced_fail"]
    assert QC.assess("METADATA", M, fabricated_analysis=True, layer2=L2)["verdict"] == "FAIL"  # inventing analysis is still forced


def test_an_unmeasured_score_is_neither_zero_nor_a_pass():
    r = QC.assess("TECHNICAL", dict(PERFECT, ui_ux=None), layer2=L2)
    assert r["score"] is None and r["verdict"] == "NOT_ACCEPTED" and not r["forced_fail"]
    assert any("score not measured" in x for x in r["reasons"]) and not any("below" in x for x in r["reasons"])
    g = r["goals"]
    assert g["score_target"]["met"] is None and g["new_score_target"]["met"] is None and g["axis_target"]["unmeasured_axes"] == ["ui_ux"]


def test_an_unmeasured_score_still_fails_a_layer1_hit():
    r = QC.assess("TECHNICAL", dict(PERFECT, ui_ux=None), [{"severity": "HIGH"}], layer2=L2)
    assert r["verdict"] == "FAIL" and r["forced_fail"] and r["score"] is None


def test_qualitative_goals_are_reported_unmeasured_as_none_and_never_change_the_verdict():
    a = QC.assess("TECHNICAL", PERFECT, layer2=L2)
    b = QC.assess("TECHNICAL", PERFECT, layer2=L2, qualitative_goals={k: False for k in QC.QUALITATIVE_GOALS})
    assert a["goals"]["qualitative"] == {k: None for k in QC.QUALITATIVE_GOALS}
    assert b["goals"]["qualitative"] == {k: False for k in QC.QUALITATIVE_GOALS} and a["verdict"] == b["verdict"] == "ACCEPTED"
    with pytest.raises(ValueError):
        QC.assess("TECHNICAL", PERFECT, layer2=L2, qualitative_goals={"x": True})


def test_past_verdicts_are_not_rewritten_and_old_targets_are_kept():
    past = V1.assess("TECHNICAL", {k: 85 for k in T})
    before = dict(past)
    QC.assess("TECHNICAL", {k: 85 for k in T}, layer2=L2)
    assert past == before and past["verdict"] == "FAIL" and past["contract"] == "adp-quality-contract/1"
    assert QC.GOALS["score_target"] == 95 and QC.GOALS["new_score_target"] == 90 and V1.OLD_CONTRACT["target"] == 95
    assert QC.assess("TECHNICAL", PERFECT, layer2=L2)["contract"] == "adp-quality-contract/2"


def test_assess_does_not_mutate_its_inputs():
    axes, l2, f = dict(PERFECT), dict(L2), [{"severity": "LOW"}]
    QC.assess("TECHNICAL", axes, f, layer2=l2)
    assert axes == PERFECT and l2 == L2 and f == [{"severity": "LOW"}]
