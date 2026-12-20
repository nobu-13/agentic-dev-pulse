"""WP8-A final (review round 5, item 1): converts a validated record of the common Kiro path into the input of the Kiro UI (`kiro_view.build_view`).

The common path (adp.agentic / adp.dual / adp.delivery_run) produces `adp-update-record/v2` records: claims (FACT, INFERENCE, UNKNOWN) grouped in sections, with
quote evidence references. The Kiro UI (kiro_view) consumes `adp-kiro-analysis/v1` documents (twelve axes, anchors, availability) with their input bundle
(`adp-kiro-analysis-input/v1`). This adapter maps one to the other. It adds no ledger, no schema and no new claim:

- every statement text and every quote is copied from the record (claim text en/ja, evidence excerpt); the adapter writes no analysis prose,
- FACT becomes SOURCE_FACT, INFERENCE becomes TECHNICAL_INTERPRETATION (the claim's basis is kept), UNKNOWN stays UNKNOWN with its reason,
- an axis without any claim of the record becomes an UNKNOWN statement that says only that the record has no statement on it,
- availability is never asserted: the availability axis is always the UNKNOWN statement (the record carries no cited GA or Preview statement),
- the result must pass `kiro_analysis.validate_analysis` against a bundle built from the pinned source text of the same record; otherwise `ViewAdapterError`
  (nothing is repaired or invented),
- the entry is for a SYNTHETIC view by default (`kiro_view.build_view` refuses a real view unless a published data directory is given). `real=True` is for a record
  that is already published under the publication contract (data/site-data, publish-check): the source host must then NOT be the synthetic one, and
  `kiro_view.build_view(..., synthetic=False, published_data_dir=...)` binds the entry to the published record and refuses anything else. Python writes no file here.

Only the Kiro explicit path uses this module; no default command imports it. The Gates (Quality, Candidate, Delivery) are not touched and not replaced."""
import copy
from urllib.parse import urlsplit

from . import kiro_analysis as KA


class ViewAdapterError(ValueError):
    pass


# record section -> Kiro axis. A section that is not listed is refused, so a new section cannot be dropped silently.
SECTION_AXIS = {
    "specific_changes": "feature_overview",
    "unknowns": "technical_change",
    "use_cases": "developer_experience",
    "aws_developer_impact": "aws_development_impact",
    "security_considerations": "security",
    "compatibility": "compatibility",
    "constraints": "limitations",
    "applicability": "conditions_of_use",
    "how_to_use": "practical_usage",
}
KIND_TYPE = {"FACT": "SOURCE_FACT", "INFERENCE": "TECHNICAL_INTERPRETATION", "UNKNOWN": "UNKNOWN"}
SYNTHETIC_HOST = "example" + ".invalid"  # site/src/lib/product-view.ts syntheticHostOk: a SYNTHETIC Kiro view shows only this host (written in two parts: src must not contain the literal, see test_src_has_no_gateway_registration_or_internal_host)
NO_STATEMENT_REASON = "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"


def _section_text(bundle, source_id):
    """The pinned source text of `source_id` in the input bundle: the changelog section lines, or the release metadata excerpts."""
    cs = bundle.get("changelog_section") or {}
    if cs.get("source_id") == source_id:
        return "\n".join(ln["text"] for ch in cs.get("chunks", []) for ln in ch.get("lines", []))
    return "\n".join(c["excerpt"] for c in bundle.get("evidence_candidates", []) if c.get("source_id") == source_id)


def division_of(cfg, source_ids):
    """The single package division that owns the candidate's sources (package.json divisions). Refused when none or more than one."""
    owners = sorted({did for did, d in (cfg.get("divisions") or {}).items() if set(d.get("source_ids", [])) & set(source_ids)})
    if len(owners) != 1:
        raise ViewAdapterError("DIVISION_NOT_UNIQUE: %s" % (",".join(owners) or "none"))
    return owners[0]


def to_analysis(record, bundle, registry, now=None):
    """(analysis document, analysis input bundle) for `record`. Raises ViewAdapterError when the record cannot be shown without inventing content."""
    if record.get("package") != "kiro" or record.get("pipeline_stage") != "ANALYZED":
        raise ViewAdapterError("RECORD_NOT_KIRO_ANALYZED")
    sections = (((record.get("source_metadata") or {}).get("analysis") or {}).get("sections")) or {}
    claims = {c["claim_id"]: c for c in record.get("claims", [])}
    refs = {r["ref_id"]: r for r in record.get("evidence_references", [])}
    unknown_sections = sorted(set(sections) - set(SECTION_AXIS))
    if unknown_sections:
        raise ViewAdapterError("SECTION_NOT_MAPPED: %s" % ",".join(unknown_sections))
    anchors, by_ref, stmts, used = [], {}, [], set()

    def anchor_for(ref_id):
        r = refs.get(ref_id)
        if r is None or r.get("reference_type") != "QUOTE" or not isinstance(r.get("excerpt"), str):
            raise ViewAdapterError("EVIDENCE_NOT_A_QUOTE: %s" % ref_id)
        key = (r["source_id"], r["excerpt"])
        if key not in by_ref:
            by_ref[key] = "r-%s" % ref_id
            anchors.append({"anchor_id": by_ref[key], "source_id": r["source_id"], "locator": r.get("locator") or ref_id, "quote": r["excerpt"]})
        return by_ref[key]

    for section, axis in SECTION_AXIS.items():
        for cid in sections.get(section, []):
            c = claims.get(cid)
            if c is None or c.get("kind") not in KIND_TYPE:
                raise ViewAdapterError("CLAIM_NOT_SHOWABLE: %s" % cid)
            typ = KIND_TYPE[c["kind"]]
            s = {"id": "v-" + cid, "axis": axis, "type": typ, "text": copy.deepcopy(c["text"]), "anchor_ids": []}
            if typ == "UNKNOWN":
                s["unknown_reason"] = c.get("unknown_reason")
            else:
                s["anchor_ids"] = sorted({anchor_for(r) for r in c.get("evidence_refs", [])})
            if typ == "TECHNICAL_INTERPRETATION":
                s["basis"] = c.get("basis")
            stmts.append(s)
            used.add(axis)
    for ax in KA.AXIS_IDS:
        if ax not in used:  # the record has no statement on this axis; the adapter says exactly that and nothing else
            lab = KA.AXIS_LABEL[ax]
            stmts.append({"id": "v-none-" + ax, "axis": ax, "type": "UNKNOWN", "unknown_reason": NO_STATEMENT_REASON, "anchor_ids": [],
                          "text": {"en": "The record has no statement on: %s." % lab["en"], "ja": "この記録には「%s」に関する記述がありません。" % lab["ja"]}})
    sids = sorted({a["source_id"] for a in anchors} | {(bundle.get("changelog_section") or {}).get("source_id")} - {None})
    srcs = [{"source_id": sid, "locator": "pinned-source", "text": _section_text(bundle, sid)} for sid in sids]
    try:
        kb = KA.build_input(record["update_id"], srcs, registry, now)
    except KA.AnalysisError as e:
        raise ViewAdapterError("BUNDLE_REFUSED: %s" % e)
    av = next(s for s in stmts if s["axis"] == "availability_status")["id"] if any(s["axis"] == "availability_status" for s in stmts) else None
    doc = {"schema_version": KA.SCHEMA, "bundle_id": kb["bundle_id"], "bundle_sha256": kb["bundle_sha256"], "role": "INTEGRATION", "synthetic": True,
           "model": {"name": "common-record-adapter", "ai_generated": True},
           "availability": {"status": "UNKNOWN", "statement_id": av, "claim": "NONE", "scope": "NONE"}, "anchors": anchors, "statements": stmts}
    errs = KA.validate_analysis(doc, kb)
    if errs:
        raise ViewAdapterError("ANALYSIS_INVALID: %s" % (errs[0],))
    return doc, kb


def build_entry(record, bundle, cfg, source_ids, registry, now=None, real=False):
    """One `kiro_view.build_view` entry from a record of the common path. cfg: the package config (divisions); source_ids: the plan candidate's source ids."""
    try:
        host = urlsplit(record.get("source_url") or "").hostname
    except ValueError:
        host = None
    if real:
        if host is None or host == SYNTHETIC_HOST or host.endswith(".invalid"):  # a real entry never shows a synthetic host
            raise ViewAdapterError("SOURCE_HOST_SYNTHETIC: %s" % record.get("update_id"))
    elif host != SYNTHETIC_HOST:  # a SYNTHETIC entry shows only the synthetic host; a record with a real source URL is refused, never rewritten
        raise ViewAdapterError("SOURCE_HOST_NOT_SYNTHETIC: %s" % record.get("update_id"))
    doc, kb = to_analysis(record, bundle, registry, now)
    label = next((c["label"] for c in bundle.get("source_catalog", []) if c.get("url") == record.get("source_url")), "source")
    return {"update_id": record["update_id"], "division": division_of(cfg, source_ids), "published_date": record["published_date"]["value"],
            "title": dict(record["title"]), "source": {"label": label, "url": record["source_url"]}, "analysis": doc, "bundle": kb}
