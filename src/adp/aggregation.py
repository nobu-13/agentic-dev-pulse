"""Two-axis aggregation of a plan (OPS-005). Both axes cover the SAME population: all collected candidates.

by_kind: release, tag, file (Candidate.kind). by_decision: NEW, CONTENT_UPDATE, UNCHANGED, PENDING, EXCLUDED (plan).
Each axis is exclusive (every candidate in exactly one class) and sums to the population. The axes are never added together.
"""
from .plan import DECISIONS

KINDS = ("release", "tag", "file")
UNKNOWN = "UNKNOWN"
_COUNT_KEYS = (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
               ("pending", "PENDING"), ("excluded", "EXCLUDED"))


def _axis(values, known, ids):
    classes = {k: 0 for k in known}
    for v in values:
        classes[v if v in known else UNKNOWN] = classes.get(v if v in known else UNKNOWN, 0) + 1
    if not classes.get(UNKNOWN):
        classes.pop(UNKNOWN, None)
    exclusive = len(ids) == len(set(ids)) and UNKNOWN not in classes
    return {"population": len(values), "classes": classes, "exclusive": exclusive,
            "total_ok": sum(classes.values()) == len(values)}


def build_aggregation(collection, plan):
    decisions = {d["update_id"]: d for d in plan["candidates"]}
    rows = [(m.update_id, m.candidate.kind, decisions.get(m.update_id, {}).get("decision")) for m in collection.candidates]
    ids = [r[0] for r in rows]
    cross = {k: {x: 0 for x in DECISIONS} for k in KINDS}
    for _, kind, dec in rows:
        cross.setdefault(kind if kind in KINDS else UNKNOWN, {x: 0 for x in DECISIONS})
        row = cross[kind if kind in KINDS else UNKNOWN]
        row[dec if dec in DECISIONS else UNKNOWN] = row.get(dec if dec in DECISIONS else UNKNOWN, 0) + 1
    reasons = {}
    for d in plan["candidates"]:
        if d["decision"] in ("EXCLUDED", "PENDING"):
            key = "%s:%s" % (d["decision"], d.get("reason_code") or "NONE")
            reasons[key] = reasons.get(key, 0) + 1
    by_decision = _axis([r[2] for r in rows], DECISIONS, ids)
    return {"population": len(rows), "by_kind": _axis([r[1] for r in rows], KINDS, ids), "by_decision": by_decision,
            "cross": cross, "reason_codes": dict(sorted(reasons.items())),
            "to_process": by_decision["classes"]["NEW"] + by_decision["classes"]["CONTENT_UPDATE"]}


def verify_aggregation(agg, plan):
    """Recomputes every check from the numbers (stored flags are not trusted). Returns a list of (code, detail)."""
    errs = []
    pop = agg["population"]
    ids = [d["update_id"] for d in plan["candidates"]]
    if len(ids) != len(set(ids)):  # recomputed from the plan, not from the stored 'exclusive' flag
        errs.append(("AGG_NOT_EXCLUSIVE", "duplicate update_id in plan.candidates"))
    for name in ("by_kind", "by_decision"):
        ax = agg[name]
        if ax["population"] != pop or pop != plan["counts"]["candidates"]:
            errs.append(("AGG_POPULATION_MISMATCH", "%s: axis %s, aggregation %s, plan %s" % (
                name, ax["population"], pop, plan["counts"]["candidates"])))
        known = KINDS if name == "by_kind" else DECISIONS
        if any(k not in known for k in ax["classes"]):
            errs.append(("AGG_NOT_EXCLUSIVE", name))
        if sum(ax["classes"].values()) != ax["population"]:
            errs.append(("AGG_SUM_MISMATCH", "%s: classes sum %d, population %d" % (name, sum(ax["classes"].values()), ax["population"])))
    pend = sum(v for k, v in agg["reason_codes"].items())
    want = agg["by_decision"]["classes"].get("EXCLUDED", 0) + agg["by_decision"]["classes"].get("PENDING", 0)
    if pend != want:
        errs.append(("AGG_SUM_MISMATCH", "reason_codes sum %d, excluded+pending %d" % (pend, want)))
    c = plan["counts"]
    for key, dec in _COUNT_KEYS:
        if agg["by_decision"]["classes"].get(dec) != c[key]:
            errs.append(("AGG_COUNTS_DISAGREE_WITH_PLAN", "%s: aggregation %s, plan %s" % (dec, agg["by_decision"]["classes"].get(dec), c[key])))
    if agg["to_process"] != c["to_process"]:
        errs.append(("AGG_COUNTS_DISAGREE_WITH_PLAN", "to_process: aggregation %s, plan %s" % (agg["to_process"], c["to_process"])))
    cross = agg["cross"]
    for kind, ax_n in agg["by_kind"]["classes"].items():
        if sum(cross.get(kind, {}).values()) != ax_n:
            errs.append(("AGG_CROSS_MISMATCH", "kind %s: row sum != by_kind" % kind))
    for dec, ax_n in agg["by_decision"]["classes"].items():
        if sum(r.get(dec, 0) for r in cross.values()) != ax_n:
            errs.append(("AGG_CROSS_MISMATCH", "decision %s: column sum != by_decision" % dec))
    return errs


def summary_fields(collection, plan):
    agg = build_aggregation(collection, plan)
    errs = verify_aggregation(agg, plan)
    return {"aggregation": agg, "aggregation_check": "OK" if not errs else sorted({e[0] for e in errs})}
