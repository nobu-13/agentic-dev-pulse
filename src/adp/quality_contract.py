"""Quality assessment contract v1 (TDC WP7, adopted as policy by the human on 2026-12-14; formal re-audit is a later session).

Two rubrics, chosen by the record, never by the score:
  TECHNICAL  analyzed articles (analysis_state ANALYZED): technical accuracy, JA/EN semantics, evidence, safety, practical value, UI/UX
  METADATA   Metadata-only records (record_kind METADATA_ONLY, analysis_state NOT_ANALYZED): metadata accuracy, agreement with the official
             source, the reason it is not analyzed, prevention of misreading, evidence reproducibility, UI/UX
The absence of analysis is not a deduction for METADATA; inventing analysis is a forced fail on any axis.

Scoring: each axis 0 to 100, the article score is the weighted mean. PASS needs score >= pass_score AND every axis >= axis_floor AND no
forced-fail condition. Forced fail (FAIL whatever the mean): any CRITICAL or HIGH finding, any open safety finding (MEDIUM or above), any
fabricated analysis. A severe finding is never averaged away.

The old 100-point contract (target 95) is kept as its own column. Its result is never derived from, or turned into PASS by, this contract.
"""

CONTRACT = "adp-quality-contract/1"
AXES = {
    "TECHNICAL": {"technical_accuracy": 25, "semantics_ja_en": 20, "evidence": 20, "safety": 15, "practical_value": 10, "ui_ux": 10},
    "METADATA": {"metadata_accuracy": 25, "official_agreement": 20, "not_analyzed_reason": 15, "misreading_prevention": 15,
                 "evidence_reproducibility": 15, "ui_ux": 10},
}
PASS_SCORE = 90
AXIS_FLOOR = 70
SEVERE = ("CRITICAL", "HIGH")
OLD_CONTRACT = {"name": "phase-1.1 100-point audit contract", "target": 95}


def rubric_for(rec):
    """TECHNICAL or METADATA from the record itself."""
    if rec.get("record_kind") == "METADATA_ONLY" and rec.get("analysis_state") == "NOT_ANALYZED":
        return "METADATA"
    if rec.get("analysis_state", "ANALYZED") == "ANALYZED":
        return "TECHNICAL"
    raise ValueError("record is neither analyzed nor Metadata-only: %r" % rec.get("analysis_state"))


def assess(rubric, axis_scores, findings=(), fabricated_analysis=False):
    """axis_scores: {axis: 0..100} with exactly the axes of the rubric. findings: [{severity, safety (bool), open (bool)}].
    Returns {contract, rubric, score, verdict, forced_fail, reasons}."""
    axes = AXES[rubric]
    if set(axis_scores) != set(axes):
        raise ValueError("axes must be exactly %s" % sorted(axes))
    for k, v in axis_scores.items():
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100:
            raise ValueError("axis %s must be a number from 0 to 100" % k)
    score = round(sum(axis_scores[k] * w for k, w in axes.items()) / sum(axes.values()), 1)
    reasons = []
    for f in findings:
        if not f.get("open", True):
            continue
        if f.get("severity") in SEVERE:
            reasons.append("open %s finding" % f["severity"])
        elif f.get("safety") and f.get("severity") in ("MEDIUM",):
            reasons.append("open safety finding (MEDIUM)")
    if fabricated_analysis:
        reasons.append("fabricated analysis")
    low = sorted(k for k, v in axis_scores.items() if v < AXIS_FLOOR)
    forced = bool(reasons)
    if forced:
        verdict = "FAIL"
    elif score >= PASS_SCORE and not low:
        verdict = "PASS"
    else:
        verdict = "FAIL"
        if low:
            reasons.append("axis below %d: %s" % (AXIS_FLOOR, ", ".join(low)))
        if score < PASS_SCORE:
            reasons.append("score %.1f below %d" % (score, PASS_SCORE))
    return {"contract": CONTRACT, "rubric": rubric, "score": score, "verdict": verdict, "forced_fail": forced, "reasons": reasons}


def side_by_side(old_score, new_result):
    """Old and new results in separate columns. The old verdict is computed only from the old score and its own target."""
    old = None if old_score is None else {"score": old_score, "verdict": "PASS" if old_score >= OLD_CONTRACT["target"] else "FAIL"}
    return {"old_contract": OLD_CONTRACT["name"], "old": old if old is not None else "NOT_EXECUTED", "new": new_result}
