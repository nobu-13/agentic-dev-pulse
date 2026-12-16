"""Quality assessment contract v2 (closure WP1): three layers. v1 (quality_contract.py) stays unchanged and past results are not rewritten.

Layer 1  Safety gate. Any open CRITICAL or HIGH finding, any open safety finding of MEDIUM or above, any fabricated analysis, any major
         semantic mismatch, any Quality Gate BLOCK, any Evidence Integrity violation.
         A hit is a forced FAIL. No score, in any layer, can change it.
Layer 2  Independent acceptance. Reached only when Layer 1 has no hit. ACCEPTED needs every LAYER2_CONDITIONS entry to be True (measured and
         satisfied), score >= ACCEPT_SCORE and every axis >= AXIS_FLOOR. A condition that is False or not measured (None), or a score that is
         not measured, is never a pass: the verdict is NOT_ACCEPTED (needs work). A low score alone is not a forced fail.
Layer 3  Continuous goals. Reported (the old 95 point target, the new 90 point target, axis target and the qualitative goals), never part
         of the verdict. An unmeasured score is None, never 0 and never met.

Technical analysis articles use the TECHNICAL rubric and Metadata-only records use the METADATA rubric. Lacking technical analysis is not a
deduction for METADATA; inventing analysis is a forced fail for both. A past verdict (v1 or the old 100 point contract) is never rewritten here.

Adoption reason and start conditions are in ADOPTION and docs/ops/phase-1.1-closure/acceptance-contract-v2.md.
"""
from adp import quality_contract as V1

CONTRACT = "adp-quality-contract/2"
AXES = V1.AXES
ACCEPT_SCORE = V1.PASS_SCORE
AXIS_FLOOR = V1.AXIS_FLOOR
SEVERE = V1.SEVERE
GOALS = {"score_target": 95, "new_score_target": 90, "axis_target": 85}  # old 95 / new 90; both are reported only
LAYER2_CONDITIONS = ("technical_accuracy", "mandatory_audit_scope_complete", "source_eligibility", "revision_provenance", "ci_success",
                     "human_gate_effective", "required_environment_verified", "phase2_compatible")
QUALITATIVE_GOALS = ("ja_en_naturalness", "readability", "practical_value", "ui_ux")
ADOPTION = {
    "reason": "v1 mixed a pure score miss and a safety defect under the same FAIL and the old 95 point target forced a fail on score alone. "
              "v2 separates the safety gate (forced fail), the acceptance threshold (needs work) and continuous goals (reported only).",
    "start_conditions": [
        "a human approves adoption (recorded in the Ledger); until then v2 results are reference only",
        "v1 results and the old 100 point contract results stay as they are and are never converted",
        "an assessment names its contract version; only assessments made after adoption use v2",
    ],
    "scope": "the contract adoption policy only; never an approval of an individual article, a Finding or the Trust Anchor",
    "approved": False,
    # Why approved stays False (docs/ops/phase-1.1-final-defect-closure/quality-contract-v2-adoption-report.md): the start condition needs the
    # human approval recorded in the Ledger. No such record exists in the repository, and this code may not write a formal approval.
    "unmet_conditions": ["no Ledger record of the human approval of the contract adoption policy exists in the repository"],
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


def _tri(name, v):
    if v is not None and not isinstance(v, bool):
        raise ValueError("%s must be True, False or None (not measured)" % name)
    return v


def layer2_conditions(conditions=None):
    """(unmet, unmeasured) names of the independent acceptance conditions. Missing or None is not measured, never satisfied."""
    conditions = {} if conditions is None else conditions
    if not isinstance(conditions, dict) or set(conditions) - set(LAYER2_CONDITIONS):
        raise ValueError("layer2 must be an object with keys from %s" % ", ".join(LAYER2_CONDITIONS))
    unmet = [k for k in LAYER2_CONDITIONS if _tri(k, conditions.get(k)) is False]
    unmeasured = [k for k in LAYER2_CONDITIONS if conditions.get(k) is None]
    return unmet, unmeasured


def layer3_goals(score, axis_scores, qualitative=None):
    """score is None when not measured: a goal is then met None (unknown), never False from a zero."""
    qualitative = {} if qualitative is None else qualitative
    if not isinstance(qualitative, dict) or set(qualitative) - set(QUALITATIVE_GOALS):
        raise ValueError("qualitative goals must be an object with keys from %s" % ", ".join(QUALITATIVE_GOALS))
    measured = {k: v for k, v in axis_scores.items() if v is not None}
    return {"score_target": {"target": GOALS["score_target"], "met": None if score is None else score >= GOALS["score_target"]},
            "new_score_target": {"target": GOALS["new_score_target"], "met": None if score is None else score >= GOALS["new_score_target"]},
            "axis_target": {"target": GOALS["axis_target"], "unmet_axes": sorted(k for k, v in measured.items() if v < GOALS["axis_target"]),
                            "unmeasured_axes": sorted(k for k, v in axis_scores.items() if v is None)},
            "qualitative": {k: _tri(k, qualitative.get(k)) for k in QUALITATIVE_GOALS}}


def assess(rubric, axis_scores, findings=(), fabricated_analysis=False, semantic_mismatches=0, quality_gate_blocks=0, evidence_integrity_violations=0,
           layer2=None, qualitative_goals=None):
    """axis_scores values are 0..100 or None (not measured). layer2: {condition: True|False|None}, see LAYER2_CONDITIONS."""
    axes = AXES[rubric]
    if set(axis_scores) != set(axes):
        raise ValueError("axes must be exactly %s" % sorted(axes))
    for k, v in axis_scores.items():
        if v is None:
            continue
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not 0 <= v <= 100:
            raise ValueError("axis %s must be a number from 0 to 100, or None when not measured" % k)
    unmeasured_axes = sorted(k for k, v in axis_scores.items() if v is None)
    score = None if unmeasured_axes else round(sum(axis_scores[k] * w for k, w in axes.items()) / sum(axes.values()), 1)
    goals = layer3_goals(score, axis_scores, qualitative_goals)
    unmet2, unmeasured2 = layer2_conditions(layer2)
    hits = layer1_safety(findings, fabricated_analysis, semantic_mismatches, quality_gate_blocks, evidence_integrity_violations)
    if hits:
        return {"contract": CONTRACT, "adopted": ADOPTION["approved"], "reference_only": not ADOPTION["approved"], "rubric": rubric, "score": score, "verdict": "FAIL", "forced_fail": True, "layer": 1, "reasons": hits, "goals": goals}
    reasons = []
    reasons += ["Layer 2 condition not satisfied: %s" % k for k in unmet2]
    reasons += ["Layer 2 condition not measured: %s" % k for k in unmeasured2]
    if score is None:
        reasons.append("score not measured (axes: %s)" % ", ".join(unmeasured_axes))
    low = sorted(k for k, v in axis_scores.items() if v is not None and v < AXIS_FLOOR)
    if low:
        reasons.append("axis below %d: %s" % (AXIS_FLOOR, ", ".join(low)))
    if score is not None and score < ACCEPT_SCORE:
        reasons.append("score %.1f below %d" % (score, ACCEPT_SCORE))
    verdict = "NOT_ACCEPTED" if reasons else "ACCEPTED"
    return {"contract": CONTRACT, "adopted": ADOPTION["approved"], "reference_only": not ADOPTION["approved"], "rubric": rubric, "score": score, "verdict": verdict, "forced_fail": False, "layer": 2, "reasons": reasons, "goals": goals}
