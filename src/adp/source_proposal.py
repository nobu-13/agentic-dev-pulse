"""Disabled-by-default proposal for a currently disabled source (Phase 1.1 WP4). PROPOSAL ONLY: nothing here enables a source.

Why it exists: the audit found that versions whose CHANGELOG is thin (v2.8.0, v2.8.1, v2.8.2, v2.10.0) could have more detail in the GitHub
Release notes body. That source (the package's release-notes source) is DEFER / CONDITIONAL in sources.json: permission UNCONFIRMED and the license scope
unclear. Enabling it is a human decision (H-1) and a reviewed sources.json change. This module only (1) describes what would have to be decided,
(2) refuses to read anything from a source that is not enabled, and (3) shows, on SYNTHETIC data, how a body would be reduced to a quote of
at most the project limit with its hash, so that the idea can be reviewed without touching real data.
"""
from .util import sha256_text

SYNTHETIC_ONLY = "SYNTHETIC_ONLY"


class SourceNotEnabled(Exception):
    pass


def enabled_source_ids(sources_doc):
    return sorted(s["source_id"] for s in sources_doc.get("sources") or [] if s.get("enabled") is True)


def open_decisions(entry):
    """What must be true before the source could be enabled, from the registry entry itself. Never marks anything as satisfied."""
    out = []
    for k in ("automation_permission", "processing_permission", "publication_permission"):
        st = (entry.get(k) or {}).get("state")
        if st != "GRANTED":
            out.append("%s is %s (needs GRANTED or a documented human decision H-1)" % (k, st))
    for c in entry.get("conditions") or []:
        if not c.get("satisfied"):
            out.append("condition not satisfied: %s" % c.get("text"))
    if entry.get("eligibility_status") not in ("ELIGIBLE",):
        out.append("eligibility_status is %s" % entry.get("eligibility_status"))
    return out


def proposal_for(entry):
    """A proposal document for a disabled source. enabled is always False and the decisions stay open."""
    return {"schema": "adp-source-proposal/v1", "status": "PROPOSAL_ONLY", "source_id": entry["source_id"], "enabled": False,
            "current_enabled": bool(entry.get("enabled")), "open_decisions": open_decisions(entry),
            "data_handling": {"quote_limit_chars": (entry.get("project_policy") or {}).get("quote_limit_chars", 200), "store_raw_body": False,
                              "translate_whole_body": False},
            "note": "Enabling needs a reviewed sources.json change and a human decision. This proposal changes nothing."}


def reduce_body(entry, release, synthetic=False):
    """Quote at most quote_limit_chars of a Release body and keep its hash. Reads only from an enabled source, or from synthetic data."""
    if entry.get("enabled") is not True and not synthetic:
        raise SourceNotEnabled("%s is not enabled; its Release bodies are not read" % entry.get("source_id"))
    limit = (entry.get("project_policy") or {}).get("quote_limit_chars", 200)
    body = release.get("body") or ""
    return {"tag": release.get("tag_name"), "quote": body[:limit], "quote_sha256": sha256_text(body[:limit]), "body_sha256": sha256_text(body),
            "truncated": len(body) > limit, "data_origin": SYNTHETIC_ONLY if synthetic and entry.get("enabled") is not True else "ENABLED_SOURCE"}
