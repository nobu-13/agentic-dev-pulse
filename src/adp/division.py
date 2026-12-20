"""Product divisions inside one package (WP4). Kiro: ide, cli, web, crew, powers, models, blog, general, extensions, mobile. Only crew is verified in Phase 1.

Category divisions (WP10): general, extensions and mobile have no index of their own, so their entries are collected through a source another division
owns (kiro-changelog-md). A source stays in exactly one division. package.json `category_divisions` names such a division and the update id prefix of its
entries; update_review then reports the entries under that division instead of the source owner. Collection, review_eligible and every gate still read the
source owner, so nothing about the approved scope, the division report sources or an update's content changes.

Route groups (WP8b B1): package.json `route_groups` names alternate routes (RSS, Atom, HTML) to the same content, and a division lists
`required_route_groups` when that content is required for it. The group is satisfied when at least one route was collected OK and
exhaustively (its own outcome, never relaxed). When every route failed, was disabled or was truncated the group is NO_VALID_ROUTE and the
division is not COMPLETE. Routes are ordinary sources (usually AUXILIARY via source_role_overrides), so one failed alternate alone never
blocks. A division without required_route_groups (for example crew) is evaluated exactly as before.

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
import os

from . import collection as C
from .adapters import EXHAUSTIVE_SCOPES
from .util import read_json

KNOWN_DIVISIONS = ("ide", "cli", "web", "crew", "powers", "models", "general", "extensions", "mobile", "blog")
REPORT_SCHEMA = "adp-division-report/v1"
NOT_COVERED = "NOT_COVERED"
ROUTE_FORMATS = ("RSS", "ATOM", "RSS_OR_ATOM", "HTML")
GROUP_COMPLETE, GROUP_NO_VALID_ROUTE = "COMPLETE", "NO_VALID_ROUTE"


def validate_route_groups(cfg):
    """Config checks for packages/<id>/package.json `route_groups`: {group_id: {"routes": [{"source_id", "format"}]}}. Returns [(code, detail)]."""
    groups = cfg.get("route_groups")
    if groups is None:
        return []
    if not isinstance(groups, dict) or not groups:
        return [("ROUTE_GROUPS", "must be a non-empty object")]
    errs, ids = [], set(cfg.get("source_ids", []))
    for gid, g in groups.items():
        routes = g.get("routes") if isinstance(g, dict) else None
        if not isinstance(routes, list) or not routes:
            errs.append(("ROUTE_GROUP_FIELDS", str(gid)[:40]))
            continue
        seen = set()
        for r in routes:
            if not isinstance(r, dict) or r.get("format") not in ROUTE_FORMATS or not isinstance(r.get("source_id"), str):
                errs.append(("ROUTE_FIELDS", "%s: needs source_id and format in %s" % (str(gid)[:40], "/".join(ROUTE_FORMATS))))
                continue
            if r["source_id"] not in ids:
                errs.append(("ROUTE_SOURCE_UNKNOWN", "%s: %s" % (gid, r["source_id"])))
            if r["source_id"] in seen:
                errs.append(("ROUTE_DUPLICATE", "%s: %s" % (gid, r["source_id"])))
            seen.add(r["source_id"])
    return errs


def validate_category_divisions(cfg):
    """Config checks for packages/<id>/package.json `category_divisions`: {division: {"source_id", "update_id_prefix"}}. Returns [(code, detail)]."""
    cats = cfg.get("category_divisions")
    if cats is None:
        return []
    if not isinstance(cats, dict) or not cats:
        return [("CATEGORY_DIVISIONS", "must be a non-empty object")]
    errs, divs = [], cfg.get("divisions") or {}
    owned = {s for d in divs.values() if isinstance(d, dict) for s in d.get("source_ids", [])}
    prefixes = []
    for name, c in cats.items():
        if name not in KNOWN_DIVISIONS:
            errs.append(("CATEGORY_DIVISION_UNKNOWN", str(name)[:40]))
        if name in divs:
            errs.append(("CATEGORY_DIVISION_ALSO_DIVISION", str(name)[:40]))
        if not isinstance(c, dict) or not isinstance(c.get("source_id"), str) or not isinstance(c.get("update_id_prefix"), str) or not c.get("update_id_prefix"):
            errs.append(("CATEGORY_DIVISION_FIELDS", str(name)[:40]))
            continue
        if c["source_id"] not in owned:
            errs.append(("CATEGORY_DIVISION_SOURCE_UNOWNED", "%s: %s" % (name, c["source_id"])))
        prefixes.append(c["update_id_prefix"])
    for a in prefixes:
        if sum(1 for b in prefixes if b.startswith(a)) > 1:
            errs.append(("CATEGORY_DIVISION_PREFIX_OVERLAP", a))
    return errs


def validate_divisions(cfg, official_site_source_ids=()):
    """Config checks for packages/<id>/package.json `divisions`. Returns [(code, detail)]."""
    divs = cfg.get("divisions")
    if divs is None:
        return []
    if not isinstance(divs, dict) or not divs:
        return [("DIVISIONS", "must be a non-empty object")]
    all_ids = set(cfg["source_ids"])
    errs = validate_route_groups(cfg) + validate_category_divisions(cfg)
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
        if not isinstance(d.get("evidence_reviewable", False), bool):
            errs.append(("DIVISION_FIELDS", "%s evidence_reviewable must be boolean" % did))
        req = d.get("required_route_groups", [])
        groups = cfg.get("route_groups") if isinstance(cfg.get("route_groups"), dict) else {}
        if not isinstance(req, list) or any(g not in groups for g in req):
            errs.append(("DIVISION_ROUTE_GROUP_UNKNOWN", did))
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


def route_group_state(group, by_id):
    """Status of one route group from the outcomes of its routes. COMPLETE needs at least one route that is OK and exhaustive."""
    routes, valid = {}, []
    for r in group["routes"]:
        o = by_id.get(r["source_id"])
        ok = o is not None and o.status == "OK" and (o.scope is None or o.scope in EXHAUSTIVE_SCOPES)
        routes[r["source_id"]] = {"format": r["format"], "status": o.status if o is not None else "NOT_RUN", "valid": ok}
        if ok:
            valid.append(r["source_id"])
    return {"state": GROUP_COMPLETE if valid else GROUP_NO_VALID_ROUTE, "valid_routes": valid, "routes": routes}


def _with_groups(own, groups):
    """Division state when route groups are required. Never COMPLETE unless the own sources (when any) and every group are."""
    if own not in (None, "COMPLETE"):
        return own
    bad = [g for g in groups.values() if g["state"] != GROUP_COMPLETE]
    if not bad:
        return "COMPLETE"
    statuses = {r["status"] for g in bad for r in g["routes"].values()}
    return "COLLECTION_PARTIAL" if "OK" in statuses else ("COLLECTION_FAILED" if "FAILED" in statuses else "NOT_ENABLED")


def _availability(outcomes):
    if not outcomes:
        return "NONE_MAPPED"
    n = sum(1 for o in outcomes if o.status != "DISABLED")
    return "ALL_ENABLED" if n == len(outcomes) else ("PARTIALLY_ENABLED" if n else "ALL_DISABLED")


def _evidence_eligible(outs, groups):
    """EVIDENCE_BASED: a division can be reviewed when every REQUIRED source it holds was read OK and every required route group has a valid route. A LIMITED
    scope (for example one page of tags) alone does not make it ineligible: the collection_state stays the independent coverage indicator and the Quality Gate,
    the pinned evidence of the update and the Human Gate judge each article. A failed, disabled or INCOMPLETE REQUIRED source still makes it ineligible.
    A division without any REQUIRED source (blog: the AUXILIARY kiro-blog-feed, whose role is unchanged) is judged by the sources it holds; none means not eligible."""
    req = [o for o in outs if o.role == "REQUIRED"] or list(outs)  # blog (WP10): only an AUXILIARY source, so every source it holds must be OK
    if not req or any(o.status != "OK" or (o.scope is not None and o.scope not in EXHAUSTIVE_SCOPES and o.scope != "LIMITED") for o in req):
        return False
    return all(g["state"] == GROUP_COMPLETE for g in groups.values())


def evaluate(cfg, collection, reg=None):
    """Returns the division report, or None when the package defines no divisions."""
    divs = cfg.get("divisions")
    if not divs:
        return None
    by_id = {o.source_id: o for o in collection.outcomes}
    base = collection.state
    rep_divs, blocking = {}, []
    evidence_based = cfg.get("per_update_publishability", "PACKAGE_COMPLETE") == "EVIDENCE_BASED"
    for did in KNOWN_DIVISIONS:
        d = divs.get(did)
        if d is None:
            continue
        outs = [by_id[s] for s in d["source_ids"] if s in by_id]
        state = C.completeness(outs) if outs else NOT_COVERED
        groups = {g: route_group_state(cfg["route_groups"][g], by_id) for g in d.get("required_route_groups", [])}
        if groups:
            state = _with_groups(state if outs else None, groups)
        avail = _availability(outs)
        verified = bool(d["verified_in_phase1"])
        rep_divs[did] = {
            "scope": {"required_for_package": bool(d["required_for_package"]), "verified_in_phase1": verified},
            "sources": {o.source_id: {"status": o.status, "role": o.role,
                                      **({"eligibility": reg.get(o.source_id)["eligibility_status"]} if reg is not None and reg.has(o.source_id) else {})}
                        for o in outs},
            **({"route_groups": groups} if groups else {}),
            "source_availability": avail,
            "collection_state": state,
            # A division can be reviewed when its own collection is COMPLETE and it is a verified division. This is not
            # a publish permission: the package state and the Gate decide delivery.
            # EVIDENCE_BASED only: a division with evidence_reviewable true (kiro.dev changelog index, entries judged by their own page evidence) can be
            # reviewed without verified_in_phase1. The source checks (_evidence_eligible) and every gate stay unchanged.
            "review_eligible": (_evidence_eligible(outs, groups) and (verified or bool(d.get("evidence_reviewable", False)))) if evidence_based else (state == "COMPLETE" and verified),
        }
        if d["required_for_package"] and state != "COMPLETE":
            blocking.append(did)
    cat_divs = {}
    for name, c in (cfg.get("category_divisions") or {}).items():
        owner_div = next((k for k, v in rep_divs.items() if c["source_id"] in v["sources"]), None)
        if owner_div is not None:
            cat_divs[name] = {"source_id": c["source_id"], "update_id_prefix": c["update_id_prefix"], "source_division": owner_div,
                              "collection_state": rep_divs[owner_div]["collection_state"], "review_eligible": rep_divs[owner_div]["review_eligible"]}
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
            **({"category_divisions": cat_divs} if cat_divs else {}),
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


PER_UPDATE_PUBLISHABILITY = ("PACKAGE_COMPLETE", "EVIDENCE_BASED")


def update_review(report, plan, cfg=None):
    """Per update (NEW or CONTENT_UPDATE): which divisions its sources belong to and whether it is reviewable.
    publishable (default per_update_publishability PACKAGE_COMPLETE, the AI-DLC behavior) is true only when the whole package is COMPLETE.
    With EVIDENCE_BASED (package.json) Package and Division coverage stay UI and operations state: publishable then depends only on the update's
    own sources (review_eligible, which no other division can change). It is not a publish permission and records no approval: the Quality Gate,
    Candidate Gate, Delivery Gate and Human Gate still decide, and nothing is inferred for a source or date that was not verified."""
    if report is None:
        return {}
    owner = {s: did for did, d in report["divisions"].items() for s in d["sources"]}
    evidence_based = (cfg or {}).get("per_update_publishability", "PACKAGE_COMPLETE") == "EVIDENCE_BASED"
    out = {}
    for d in plan["candidates"]:
        if d["decision"] not in ("NEW", "CONTENT_UPDATE"):
            continue
        divs = sorted({owner[s] for s in d["source_ids"] if s in owner})
        cats = report.get("category_divisions") or {}
        shown = sorted({next((n for n, c in cats.items() if s == c["source_id"] and d["update_id"].startswith(c["update_id_prefix"])), owner[s])
                        for s in d["source_ids"] if s in owner})
        ok = bool(divs) and all(report["divisions"][x]["review_eligible"] for x in divs) \
            and all(s in owner for s in d["source_ids"] if s not in report["package_wide_sources"])
        out[d["update_id"]] = {"divisions": shown, **({"source_divisions": divs} if shown != divs else {}), "review_eligible": ok, "publishable": ok if evidence_based else report["package_complete"] and ok}
    return out


def bound_run_report(run_dir, plan):
    """The division report the run wrote next to its gate directory (<out>/prepare-summary.json `divisions`, gate directory <out>/run), or None
    when it is absent, malformed or not for this plan: same sources with the same status, same package state, base state COMPLETE or
    COLLECTION_PARTIAL and no package wide REQUIRED source that is not OK. The gate uses it only for EVIDENCE_BASED packages."""
    try:
        rep = read_json(os.path.join(os.path.dirname(os.path.abspath(run_dir)), "prepare-summary.json")).get("divisions")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(rep, dict) or not isinstance(rep.get("divisions"), dict) or not isinstance(rep.get("package_wide_sources", {}), dict):
        return None
    pkg = rep.get("package_wide_sources", {})
    if rep.get("base_package_state") not in ("COMPLETE", "COLLECTION_PARTIAL") or rep.get("package_state") != plan.get("package_state"):
        return None
    if any(not isinstance(v, dict) or (v.get("role") == "REQUIRED" and v.get("status") != "OK") for v in pkg.values()):
        return None
    seen = {}
    for d in rep["divisions"].values():
        if not isinstance(d, dict) or not isinstance(d.get("sources"), dict) or not isinstance(d.get("review_eligible"), bool):
            return None
        if any(s in seen or s in pkg for s in d["sources"]):
            return None  # a source belongs to exactly one division or is package wide
        seen.update({s: v["status"] for s, v in d["sources"].items()})
    seen.update({s: v["status"] for s, v in pkg.items()})
    sc = plan["source_completeness"]
    want = {r["source_id"]: r["status"] for r in sc["required"] + [x for x in sc.get("auxiliary", []) if isinstance(x, dict) and "source_id" in x]}
    return {**rep, "package_wide_sources": pkg} if want == seen else None
