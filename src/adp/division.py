"""Product divisions inside one package (WP4). Kiro: ide, cli, web, crew, powers. Only crew is verified in Phase 1.

Six things are kept apart and reported separately:
  package scope        what the package claims (whole_product_coverage stays false; required divisions)
  division scope       per division: required for the package, verified in Phase 1
  source availability  per division: are its sources enabled (or none mapped)
  division state       per division: collection.completeness() over the division's own sources (never relaxed)
  package state        collection.completeness() over all sources, then downgraded when a required division is not COMPLETE
  review eligibility   per update: a flag for human review. It is not a publish permission and not an approval.

The Completeness Gate (collection.completeness, plan.verify_plan, gate.run_gate) is not changed. The package state can
only be downgraded here, never upgraded: a COMPLETE division cannot make the package COMPLETE.
"""
from . import collection as C

KNOWN_DIVISIONS = ("ide", "cli", "web", "crew", "powers")
REPORT_SCHEMA = "adp-division-report/v1"
NOT_COVERED = "NOT_COVERED"


def validate_divisions(cfg, official_site_source_ids=()):
    """Config checks for packages/<id>/package.json `divisions`. Returns [(code, detail)]."""
    divs = cfg.get("divisions")
    if divs is None:
        return []
    errs = []
    if not isinstance(divs, dict) or not divs:
        return [("DIVISIONS", "must be a non-empty object")]
    all_ids = set(cfg["source_ids"])
    wide = cfg.get("package_wide_source_ids", [])
    seen = {}
    for did, d in divs.items():
        if did not in KNOWN_DIVISIONS:
            errs.append(("DIVISION_UNKNOWN", did))
            continue
        if not isinstance(d, dict) or not isinstance(d.get("source_ids"), list):
            errs.append(("DIVISION_FIELDS", did))
            continue
        if not isinstance(d.get("required_for_package"), bool) or not isinstance(d.get("verified_in_phase1"), bool):
            errs.append(("DIVISION_FIELDS", "%s needs boolean required_for_package and verified_in_phase1" % did))
        for sid in d["source_ids"]:
            if sid not in all_ids:
                errs.append(("DIVISION_SOURCE_UNKNOWN", "%s: %s" % (did, sid)))
            if sid in seen:
                errs.append(("DIVISION_SOURCE_SHARED", "%s in %s and %s" % (sid, seen[sid], did)))
            seen[sid] = did
            if d.get("verified_in_phase1") and sid in official_site_source_ids:
                errs.append(("DIVISION_OFFICIAL_SITE_SOURCE", "%s: %s" % (did, sid)))
    for sid in wide:
        if sid not in all_ids:
            errs.append(("DIVISION_SOURCE_UNKNOWN", "package_wide: %s" % sid))
        if sid in seen:
            errs.append(("DIVISION_SOURCE_SHARED", "%s is package wide and in %s" % (sid, seen[sid])))
    unassigned = all_ids - set(seen) - set(wide)
    if unassigned:
        errs.append(("DIVISION_SOURCE_UNASSIGNED", ",".join(sorted(unassigned))))
    if not any(d.get("required_for_package") for d in divs.values() if isinstance(d, dict)):
        errs.append(("DIVISION_NONE_REQUIRED", "at least one division must be required for the package"))
    return errs


def _availability(outcomes):
    if not outcomes:
        return "NONE_MAPPED"
    n = sum(1 for o in outcomes if o.status != "DISABLED")
    return "ALL_ENABLED" if n == len(outcomes) else ("PARTIALLY_ENABLED" if n else "ALL_DISABLED")


def evaluate(cfg, collection, reg=None):
    """Returns the division report, or None when the package defines no divisions."""
    divs = cfg.get("divisions")
    if not divs:
        return None
    by_id = {o.source_id: o for o in collection.outcomes}
    base = collection.state
    rep_divs, blocking = {}, []
    for did in KNOWN_DIVISIONS:
        d = divs.get(did)
        if d is None:
            continue
        outs = [by_id[s] for s in d["source_ids"] if s in by_id]
        state = C.completeness(outs) if outs else NOT_COVERED
        avail = _availability(outs)
        verified = bool(d["verified_in_phase1"])
        rep_divs[did] = {
            "scope": {"required_for_package": bool(d["required_for_package"]), "verified_in_phase1": verified},
            "sources": {o.source_id: {"status": o.status, "role": o.role,
                                      **({"eligibility": reg.get(o.source_id)["eligibility_status"]} if reg is not None and reg.has(o.source_id) else {})}
                        for o in outs},
            "source_availability": avail,
            "collection_state": state,
            # A division can be reviewed when its own collection is COMPLETE and it is a verified division. This is not
            # a publish permission: the package state and the Gate decide delivery.
            "review_eligible": state == "COMPLETE" and verified,
        }
        if d["required_for_package"] and state != "COMPLETE":
            blocking.append(did)
    package_state = base
    if base == "COMPLETE" and blocking:
        package_state = "COLLECTION_PARTIAL"
    return {"schema_version": REPORT_SCHEMA,
            "package_scope": {"whole_product_coverage": bool(cfg.get("whole_product_coverage", False)),
                              "required_divisions": [k for k in KNOWN_DIVISIONS if k in divs and divs[k]["required_for_package"]],
                              "verified_divisions": [k for k in KNOWN_DIVISIONS if k in divs and divs[k]["verified_in_phase1"]]},
            "package_wide_sources": {s: {"status": by_id[s].status, "role": by_id[s].role}
                                     for s in cfg.get("package_wide_source_ids", []) if s in by_id},
            "divisions": rep_divs,
            "base_package_state": base,
            "package_state": package_state,
            "blocking_divisions": blocking,
            "package_complete": package_state == "COMPLETE"}


def apply(cfg, collection, reg=None):
    """Downgrades collection.state (never upgrades) and returns the report (or None)."""
    rep = evaluate(cfg, collection, reg)
    if rep is not None:
        collection.state = rep["package_state"]
    return rep


def update_review(report, plan):
    """Per update (NEW or CONTENT_UPDATE): which divisions its sources belong to and whether it is reviewable.
    publishable is true only when the whole package is COMPLETE. Neither flag records an approval."""
    if report is None:
        return {}
    owner = {s: did for did, d in report["divisions"].items() for s in d["sources"]}
    out = {}
    for d in plan["candidates"]:
        if d["decision"] not in ("NEW", "CONTENT_UPDATE"):
            continue
        divs = sorted({owner[s] for s in d["source_ids"] if s in owner})
        ok = bool(divs) and all(report["divisions"][x]["review_eligible"] for x in divs) \
            and all(s in owner for s in d["source_ids"] if s not in report["package_wide_sources"])
        out[d["update_id"]] = {"divisions": divs, "review_eligible": ok, "publishable": report["package_complete"] and ok}
    return out
