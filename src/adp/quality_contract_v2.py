"""Quality assessment contract v2 (closure WP1): three layers. v1 (quality_contract.py) stays unchanged and past results are not rewritten.

Layer 1  Safety gate. Any open CRITICAL or HIGH finding, any open safety finding of MEDIUM or above, any fabricated analysis, any major
         semantic mismatch, any Quality Gate BLOCK, any Evidence Integrity violation.
         A hit is a forced FAIL. No score, in any layer, can change it.
Layer 2  Acceptance. Reached only when Layer 1 has no hit. ACCEPTED needs score >= ACCEPT_SCORE and every axis >= AXIS_FLOOR.
         Otherwise NOT_ACCEPTED (needs work). A low score alone is not a forced fail.
Layer 3  Continuous goals. Reported (the old 95 point target and the new 90 point target), never part of the verdict.

Adoption reason and start conditions are in ADOPTION and docs/ops/phase-1.1-closure/acceptance-contract-v2.md.
"""
from adp import quality_contract as V1

CONTRACT = "adp-quality-contract/2"
AXES = V1.AXES
ACCEPT_SCORE = V1.PASS_SCORE
AXIS_FLOOR = V1.AXIS_FLOOR
SEVERE = V1.SEVERE
GOALS = {"score_target": 95, "new_score_target": 90, "axis_target": 85}  # old 95 / new 90; both are reported only
ADOPTION = {
    "reason": "v1 mixed a pure score miss and a safety defect under the same FAIL and the old 95 point target forced a fail on score alone. "
              "v2 separates the safety gate (forced fail), the acceptance threshold (needs work) and continuous goals (reported only).",
    "start_conditions": [
        "a human approves adoption (recorded in the Ledger); until then v2 results are reference only",
        "v1 results and the old 100 point contract results stay as they are and are never converted",
        "an assessment names its contract version; only assessments made after adoption use v2",
    ],
    "approved": False,
}


SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO")


def _checked(f):
    """(severity, is_open, is_safety) of one finding. Malformed findings raise ValueError, never pass silently."""
    if not isinstance(f, dict):
        raise ValueError("finding must be an object")
    sev = f.get("severity")
    if not isinstance(sev, str) or sev.strip().upper() not in SEVERITIES:
        raise ValueError("finding severity must be one of %s" % ", ".join(SEVERITIES))
    for key in ("open", "safety"):
        if key in f and not isinstance(f[key], bool):
            raise ValueError("finding %s must be a bool" % key)
    return sev.strip().upper(), f.get("open", True), f.get("safety", False)


def _count(name, v):
    if not isinstance(v, int) or isinstance(v, bool) or v < 0:
        raise ValueError("%s must be an integer >= 0" % name)
    return v


def layer1_safety(findings=(), fabricated_analysis=False, semantic_mismatches=0, quality_gate_blocks=0, evidence_integrity_violations=0):
    hits = []
    for f in findings:
        sev, is_open, is_safety = _checked(f)
        if not is_open:
            continue
        if sev in SEVERE:
            hits.append("open %s finding" % sev)
        elif is_safety and sev == "MEDIUM":
            hits.append("open safety finding (MEDIUM)")
    if fabricated_analysis:
        hits.append("fabricated analysis")
    for name, label, v in (("semantic_mismatches", "major semantic mismatch", semantic_mismatches), ("quality_gate_blocks", "Quality Gate BLOCK", quality_gate_blocks),
                           ("evidence_integrity_violations", "Evidence Integrity violation", evidence_integrity_violations)):
        if _count(name, v):
            hits.append("%s (%d)" % (label, v))
    return hits


def layer3_goals(score, axis_scores):
    return {"score_target": {"target": GOALS["score_target"], "met": score >= GOALS["score_target"]},
            "new_score_target": {"target": GOALS["new_score_target"], "met": score >= GOALS["new_score_target"]},
            "axis_target": {"target": GOALS["axis_target"], "unmet_axes": sorted(k for k, v in axis_scores.items() if v < GOALS["axis_target"])}}


def assess(rubric, axis_scores, findings=(), fabricated_analysis=False, semantic_mismatches=0, quality_gate_blocks=0, evidence_integrity_violations=0):
    axes = AXES[rubric]
    if set(axis_scores) != set(axes):
        raise ValueError("axes must be exactly %s" % sorted(axes))
    for k, v in axis_scores.items():
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100:
            raise ValueError("axis %s must be a number from 0 to 100" % k)
    score = round(sum(axis_scores[k] * w for k, w in axes.items()) / sum(axes.values()), 1)
    goals = layer3_goals(score, axis_scores)
    hits = layer1_safety(findings, fabricated_analysis, semantic_mismatches, quality_gate_blocks, evidence_integrity_violations)
    if hits:
        return {"contract": CONTRACT, "adopted": ADOPTION["approved"], "reference_only": not ADOPTION["approved"], "rubric": rubric, "score": score, "verdict": "FAIL", "forced_fail": True, "layer": 1, "reasons": hits, "goals": goals}
    reasons = []
    low = sorted(k for k, v in axis_scores.items() if v < AXIS_FLOOR)
    if low:
        reasons.append("axis below %d: %s" % (AXIS_FLOOR, ", ".join(low)))
    if score < ACCEPT_SCORE:
        reasons.append("score %.1f below %d" % (score, ACCEPT_SCORE))
    verdict = "NOT_ACCEPTED" if reasons else "ACCEPTED"
    return {"contract": CONTRACT, "adopted": ADOPTION["approved"], "reference_only": not ADOPTION["approved"], "rubric": rubric, "score": score, "verdict": verdict, "forced_fail": False, "layer": 2, "reasons": reasons, "goals": goals}
