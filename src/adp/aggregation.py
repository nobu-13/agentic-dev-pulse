"""Two-axis aggregation of a plan (OPS-005). Both axes cover the SAME population: all collected candidates.

by_kind: release, tag, file, changelog, blog (Candidate.kind). by_decision: NEW, CONTENT_UPDATE, UNCHANGED, PENDING, EXCLUDED (plan).
Each axis is exclusive (every candidate in exactly one class) and sums to the population. The axes are never added together.
"""
from .plan import DECISIONS

KINDS = ("release", "tag", "file", "changelog", "blog")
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


def _count(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _shape_errors(agg, plan):
    """Structure and type problems of the inputs as [("AGG_MALFORMED", detail)]. Nothing is repaired or defaulted."""
    errs = []

    def bad(detail):
        errs.append(("AGG_MALFORMED", detail))
    if not isinstance(agg, dict):
        return [("AGG_MALFORMED", "aggregation is not an object")]
    if not isinstance(plan, dict):
        return [("AGG_MALFORMED", "plan is not an object")]
    if not _count(agg.get("population")):
        bad("population must be an integer >= 0")
    if not _count(agg.get("to_process")):
        bad("to_process must be an integer >= 0")
    for name in ("by_kind", "by_decision"):
        ax = agg.get(name)
        if not isinstance(ax, dict):
            bad("%s missing or not an object" % name)
            continue
        if not _count(ax.get("population")):
            bad("%s.population must be an integer >= 0" % name)
        cl = ax.get("classes")
        if not isinstance(cl, dict) or not all(isinstance(k, str) and _count(v) for k, v in cl.items()):
            bad("%s.classes must map names to integers >= 0" % name)
    rc = agg.get("reason_codes")
    if not isinstance(rc, dict) or not all(isinstance(k, str) and _count(v) for k, v in rc.items()):
        bad("reason_codes must map names to integers >= 0")
    cross = agg.get("cross")
    if not isinstance(cross, dict) or not all(isinstance(r, dict) and all(_count(v) for v in r.values()) for r in cross.values()):
        bad("cross must map kinds to rows of integers >= 0")
    cands, counts = plan.get("candidates"), plan.get("counts")
    if not isinstance(cands, list) or not all(isinstance(d, dict) and isinstance(d.get("update_id"), str) for d in cands):
        bad("plan.candidates must be a list of objects with an update_id")
    if not isinstance(counts, dict) or not all(_count(counts.get(k)) for k in ("candidates", "to_process") + tuple(k for k, _ in _COUNT_KEYS)):
        bad("plan.counts must hold integers >= 0 for every count key")
    return errs


def verify_aggregation(agg, plan):
    """Recomputes every check from the numbers (stored flags are not trusted). Returns a list of (code, detail).
    A malformed input (missing field, wrong type, negative number) is reported as AGG_MALFORMED, never raised."""
    errs = _shape_errors(agg, plan)
    if errs:
        return errs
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
