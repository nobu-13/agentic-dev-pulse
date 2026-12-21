"""Site data export (adp-site-data/v1). Python writes it, Astro reads only this directory.

Removed records are never exported. Records that share a canonical_key or an update_id produce a warning.
Nothing here carries source text: records hold identifiers, hashes, short excerpts and template text only.
"""
import os
import re

from . import record as Rec
from .identity import identity_key
from .util import iso, write_json

SCHEMA = "adp-site-data/v1"
PUBLIC_STATES = ("PUBLISHED",)


def _origin(r):
    return "SYNTHETIC" if r.get("synthetic") else "REAL"


def analysis_state(analysis):
    """ANALYZED (agent text), INSUFFICIENT_SOURCES (agent found too little), TEMPLATE (fixed template) or NOT_ANALYZED.

    The state is derived from source_metadata.analysis only. It never says anything about human review.
    """
    a = analysis or {}
    if a.get("origin") == "AGENT_INFERENCE":
        return "INSUFFICIENT_SOURCES" if a.get("status") == "INSUFFICIENT_SOURCES" else "ANALYZED"
    if a.get("origin") == "DETERMINISTIC_TEMPLATE":
        return "TEMPLATE"
    return "NOT_ANALYZED"


def _release_classification(r):
    """Release classification carried by a Tag-only record (source_metadata.release_classification); None for a formal Release."""
    rc = (r.get("source_metadata") or {}).get("release_classification")
    return rc.get("classification") if isinstance(rc, dict) else None


_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_TAG = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
READER_SOURCE_KIND = "GIT_TAG_COMMIT"


def reader_source(r):
    """Reader-facing official reference of a Tag-only record, or None.

    update_id, canonical_key and source_url stay internal identifiers (dedupe and the Input Manifest bind them); for a Tag-only
    record source_url has the form releases/tag/<tag>, which reads like a GitHub Release. This derives, without changing the record
    or its hash, the link a reader sees: the fixed commit the tag points to (https://github.com/<repo>/commit/<sha>), taken from
    source_metadata.provenance (repository, tag, tag_commit_sha). Nothing here names a Release. Deterministic, no network."""
    if _release_classification(r) != "TAG_ONLY":
        return None
    prov = (r.get("source_metadata") or {}).get("provenance") or {}
    repo, tag, sha = prov.get("repository"), prov.get("tag"), prov.get("tag_commit_sha")
    if not (isinstance(repo, str) and _REPO.match(repo) and isinstance(tag, str) and _TAG.match(tag) and isinstance(sha, str) and _SHA.match(sha)):
        return None
    return {"kind": READER_SOURCE_KIND, "url": "https://github.com/%s/commit/%s" % (repo, sha), "tag": tag, "commit_sha": sha}


def export_site_data(records, out_dir, now, states=PUBLIC_STATES, preview=False, local_dry_run=None):
    """records: v2 records. states: review_status values to export. preview=True marks the data as not published.
    local_dry_run: ids of sources enabled in memory for this run (--local-enable). Such data is a dry run and carries
    local_dry_run true in the index and in every detail label, so it cannot be mistaken for published data."""
    dry = sorted(local_dry_run or [])
    warnings, items, details, seen_keys = [], [], {}, {}
    for r in records:
        errs = Rec.validate_record(r)
        if errs:
            raise ValueError("invalid record %s: %s" % (r.get("update_id") if isinstance(r, dict) else None, errs[0]))
    for r in sorted(records, key=lambda x: x["update_id"]):
        if r["schema_version"] != "adp-update-record/v2":
            raise ValueError("only v2 records are exported")
        if r.get("removed") or r["review_status"] not in states:
            continue
        uid = r["update_id"]
        if uid in details:
            warnings.append({"code": "DUPLICATE_UPDATE_ID", "update_id": uid})
            continue
        ik = identity_key(r["canonical_key"])
        if ik in seen_keys:
            warnings.append({"code": "DUPLICATE_CANONICAL_KEY", "update_id": uid, "other": seen_keys[ik]})
        seen_keys[ik] = uid
        analysis = (r.get("source_metadata") or {}).get("analysis") or {"origin": "UNKNOWN", "ai_generated": None, "accuracy": "NOT_MEASURED"}
        items.append({"update_id": uid, "package": r["package"], "title": r["title"], "summary": r["summary"],
                      "version": r["version"], "release_status": r["release_status"], "published_date": r["published_date"],
                      "source_url": r["source_url"], "source_type": r["source_type"], "review_status": r["review_status"],
                      "data_origin": _origin(r), "analysis_origin": analysis.get("origin"), "analysis_state": analysis_state(analysis),
                      "last_verified_at": r["retrieved_at"]})
        labels = {"unofficial": True, "data_origin": _origin(r), "analysis": analysis, "analysis_state": analysis_state(analysis),
                  "preview_not_published": bool(preview), "local_dry_run": bool(dry)}
        rcls = _release_classification(r)
        if rcls:
            items[-1]["release_classification"] = rcls
            labels["release_classification"] = rcls
            rs = reader_source(r)
            if rs:
                items[-1]["reader_source"] = rs
                labels["reader_source"] = rs
        details[uid] = {"schema_version": SCHEMA, "record": r, "labels": labels}
    origins = sorted({i["data_origin"] for i in items})
    index = {"schema_version": SCHEMA, "generated_at": iso(now), "preview_not_published": bool(preview),
             "local_dry_run": bool(dry), "registry_overrides": dry,
             "published": False,  # the exporter never marks data published; a human-reviewed change to data/ does
             "data_origin": origins[0] if len(origins) == 1 else ("MIXED" if origins else "NONE"),
             "unofficial": True, "whole_product_coverage": False, "items": items, "warnings": warnings}
    os.makedirs(os.path.join(out_dir, "updates"), exist_ok=True)
    write_json(os.path.join(out_dir, "index.json"), index)
    for uid, d in details.items():
        write_json(os.path.join(out_dir, "updates", uid + ".json"), d)
    return index
