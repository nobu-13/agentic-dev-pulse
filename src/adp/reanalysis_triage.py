"""Triage of the claims that Phase 1.1 revision candidates changed by hand (semantic closure, WP5).

Every claim a candidate changed against its approved parent is classified from the revision's own change list (never from a guess):

  DETERMINISTIC_SUFFICIENT  the change cannot alter what the claim asserts: only a basis, an unknown_reason, checked sources or a
                            classification field changed; or only the Japanese wording changed while the English text, kind and evidence are
                            equal (a parity check against the English still has to pass); or the claim was removed; or the claim was rewritten
                            from a semantic item whose official check is CONFIRMED (the engineer read the pinned official line).
  NEEDS_INDEPENDENT         everything else: a new claim, a changed kind, scope or evidence, an English text that was edited or had sentences
                            appended, or a semantic item whose official check is NOT_CONFIRMABLE. A fresh Agent run over the pinned input
                            (or a human decision on the source) has to produce these; a mechanical edit is not an independent reanalysis.

The triage never says a claim is true. It says whether a deterministic edit is enough to hand the claim to human review.
"""
from . import semantic_claim as SC

DETERMINISTIC = "DETERMINISTIC_SUFFICIENT"
INDEPENDENT = "NEEDS_INDEPENDENT"
METADATA_FIELDS = {"basis", "basis_i18n", "unknown_reason", "checked_sources", "classification"}


def classify_claim(changes, semantic_result=None):
    """changes: the revision's change entries of ONE claim. semantic_result: official_check result of a semantic item for it, or None.
    Returns (category, reasons). A CONFIRMED semantic item covers an English text edit; it never covers a new claim, a changed kind, scope or
    evidence."""
    by_field = {c["field"]: c for c in changes}
    whole = by_field.get("claim")
    if whole is not None and whole["after"] is None:
        return DETERMINISTIC, ["REMOVED"]
    reasons = []
    if whole is not None and whole["before"] is None:
        reasons.append("NEW_CLAIM")
    for f in ("kind", "scope", "evidence_refs"):
        if f in by_field:
            reasons.append("%s_CHANGED" % f.upper())
    t = by_field.get("text")
    en_edit = None
    if t is not None and t["before"] is not None and t["before"].get("en") != t["after"].get("en"):
        en_edit = "EN_TEXT_APPENDED" if SC.is_mechanical_append({"en": t["before"].get("en")}, {"en": t["after"].get("en")}) else "EN_TEXT_EDITED"
    if semantic_result == "NOT_CONFIRMABLE":
        reasons.append("OFFICIAL_SOURCE_NOT_CONFIRMABLE")
    if en_edit and semantic_result != "CONFIRMED":
        reasons.append(en_edit)
    if reasons:
        return INDEPENDENT, reasons
    if semantic_result == "CONFIRMED":
        return DETERMINISTIC, ["SEMANTIC_ITEM_OFFICIAL_CHECK_CONFIRMED"]
    if set(by_field) <= METADATA_FIELDS:
        return DETERMINISTIC, ["METADATA_ONLY"]
    if set(by_field) <= METADATA_FIELDS | {"text"}:
        return DETERMINISTIC, ["JA_ONLY_TEXT_CHANGE"]
    return INDEPENDENT, ["UNCLASSIFIED_CHANGE"]


def triage_revision(revision_doc, semantic_checks=None):
    """revision_doc: a revision.json. semantic_checks: {claim_id: official_check result} of the semantic items for this update.
    Returns {"deterministic": {claim_id: reasons}, "independent": {claim_id: reasons}}."""
    semantic_checks = semantic_checks or {}
    grouped = {}
    for c in revision_doc["changes"]:
        if c["where"] == "claim" and c["claim_id"]:
            grouped.setdefault(c["claim_id"], []).append(c)
    out = {"deterministic": {}, "independent": {}}
    for cid in sorted(grouped):
        cat, reasons = classify_claim(grouped[cid], semantic_checks.get(cid))
        out["deterministic" if cat == DETERMINISTIC else "independent"][cid] = reasons
    return out
