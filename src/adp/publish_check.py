"""Publication check. Decides publishability by positive evidence, never by the absence of a preview flag.

The only canonical published tree is the repository `data/` directory on `main`. Its site data lives in
`data/site-data/` (adp-site-data/v1). Validation and evidence output (docs/evidence/..., run directories) is never
published. Nothing in this module writes a human review marker: only a human sets `human_review` on an item.

Positive evidence required for every published item:
  - the index carries `published: true`, `preview_not_published: false`, `data_origin: REAL`
  - the index item and its detail carry `review_status: PUBLISHED` and a human review marker
    (`human_review` with decision APPROVED, reviewed_by and reviewed_at)
  - the detail record passes the v2 schema, is not synthetic, not removed, not corrected
  - the human_review marker of the index item and of the detail are identical and carry the digests of the reviewed
    record (`reviewed_content_sha256` = record.content_sha256, `reviewed_record_sha256` = review_digest(record)), so an
    updated or edited record is rejected until a human reviews it again. The marker is a claim in a file: it does not
    prove that a human approved anything. main branch protection and the Human Gate are the authority.
  - every source of the record is registered, ELIGIBLE and has publication_permission GRANTED
  - when data/updates/<id>/<hash8>/data.json exists (the delivery PR writes it) it equals the detail record
"""
import json
import os

from . import record as Rec
from .registry import Registry
from .util import REPO_ROOT, canonical_json, sha256_text

SITE_SUBDIR = "site-data"
SCHEMA = "adp-site-data/v1"
CANONICAL_DATA_DIR = REPO_ROOT / "data"


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _under_evidence(path):
    parts = os.path.normpath(os.path.realpath(path)).split(os.sep)
    return any(parts[i] == "docs" and parts[i + 1] == "evidence" for i in range(len(parts) - 1))


def _human_marker_ok(m):
    return (isinstance(m, dict) and m.get("decision") == "APPROVED" and isinstance(m.get("reviewed_by"), str)
            and bool(m["reviewed_by"].strip()) and isinstance(m.get("reviewed_at"), str) and bool(m["reviewed_at"].strip()))


def review_digest(rec):
    """sha256 over the canonical JSON of the whole record (existing canonical_json). A reviewer records it in the marker."""
    return sha256_text(canonical_json(rec))


def check_published(data_dir, registry=None, allow_any_dir=False):
    """Returns a list of (code, detail). Empty means the tree is publishable."""
    errs = []
    real = os.path.realpath(data_dir)
    if _under_evidence(data_dir):
        return [("EVIDENCE_PATH", "path is under docs/evidence and can never be published")]
    if not allow_any_dir and real != os.path.realpath(CANONICAL_DATA_DIR):
        return [("NOT_CANONICAL_DIR", "only the repository data/ directory can be published")]
    site = os.path.join(data_dir, SITE_SUBDIR)
    if os.path.islink(site) or os.path.islink(os.path.join(site, "index.json")):
        return [("SYMLINK", "site data must not be a symbolic link")]
    idx_path = os.path.join(site, "index.json")
    if not os.path.isfile(idx_path):
        return [("NO_PUBLISHED_INDEX", "%s/index.json is missing (nothing is published)" % SITE_SUBDIR)]
    try:
        index = _load(idx_path)
    except ValueError as e:
        return [("INDEX_UNREADABLE", str(e)[:120])]
    if not isinstance(index, dict) or index.get("schema_version") != SCHEMA:
        return [("INDEX_SCHEMA", "schema_version must be %s" % SCHEMA)]
    if index.get("published") is not True:
        errs.append(("NOT_MARKED_PUBLISHED", "index.published is not true"))
    if index.get("preview_not_published") is not False:
        errs.append(("PREVIEW", "index.preview_not_published must be false"))
    if index.get("data_origin") != "REAL":
        errs.append(("DATA_ORIGIN", "index.data_origin is %r, must be REAL" % (index.get("data_origin"),)))
    if index.get("local_dry_run") or index.get("registry_overrides"):
        errs.append(("LOCAL_DRY_RUN", "index comes from a local dry run (sources enabled in memory); it is never published"))
    items = index.get("items")
    if not isinstance(items, list):
        return errs + [("INDEX_ITEMS", "items must be an array")]
    if registry is None:
        registry = Registry.load()
    if not items:
        errs.append(("EMPTY_INDEX", "index.items is empty; an empty site is never published"))
    seen = set()
    for pos, it in enumerate(items):
        errs.extend(_check_item(site, it, pos, registry, seen))
    return errs


def _check_item(site, it, pos, registry, seen):
    if not isinstance(it, dict) or not isinstance(it.get("update_id"), str):
        return [("ITEM_SHAPE", "items[%d]" % pos)]
    uid = it["update_id"]
    errs = []

    def bad(code, detail):
        errs.append((code, "%s: %s" % (uid, detail)))

    if uid in seen:
        bad("DUPLICATE_UPDATE_ID", "listed twice")
    seen.add(uid)
    if os.sep in uid or uid.startswith(".") or "/" in uid:
        return errs + [("ITEM_ID", "unsafe update_id")]
    if it.get("review_status") != "PUBLISHED":
        bad("REVIEW_STATUS", "index review_status is %r, must be PUBLISHED" % (it.get("review_status"),))
    if it.get("data_origin") != "REAL":
        bad("DATA_ORIGIN", "item data_origin is %r" % (it.get("data_origin"),))
    if it.get("removed") or it.get("corrected"):
        bad("REMOVED_OR_CORRECTED", "removed or corrected items are not published")
    if not _human_marker_ok(it.get("human_review")):
        bad("NO_HUMAN_REVIEW", "index item lacks an APPROVED human_review marker")
    f = os.path.join(site, "updates", uid + ".json")
    if os.path.islink(os.path.join(site, "updates")):
        return errs + [("SYMLINK", "updates directory must not be a symbolic link")]
    if not os.path.isfile(f) or os.path.islink(f):
        return errs + [("NO_DETAIL", "%s: updates/%s.json is missing" % (uid, uid))]
    try:
        d = _load(f)
    except ValueError:
        return errs + [("DETAIL_UNREADABLE", uid)]
    rec = d.get("record") if isinstance(d, dict) else None
    labels = d.get("labels") if isinstance(d, dict) else None
    if not isinstance(rec, dict) or not isinstance(labels, dict):
        return errs + [("DETAIL_SHAPE", uid)]
    problems = Rec.validate_record(rec)
    if problems:
        bad("RECORD_SCHEMA", problems[0])
        return errs
    if rec.get("update_id") != uid:
        bad("ID_MISMATCH", "detail record update_id differs")
    if rec.get("synthetic"):
        bad("SYNTHETIC", "synthetic record")
    if rec.get("removed"):
        bad("REMOVED", "record is removed")
    if rec.get("corrected") or rec.get("correction"):
        bad("CORRECTED", "record is marked corrected")
    if rec.get("review_status") != "PUBLISHED":
        bad("REVIEW_STATUS", "record review_status is %r, must be PUBLISHED" % (rec.get("review_status"),))
    if labels.get("preview_not_published") is not False:
        bad("PREVIEW", "detail labels.preview_not_published must be false")
    if labels.get("data_origin") != "REAL":
        bad("DATA_ORIGIN", "detail data_origin is %r" % (labels.get("data_origin"),))
    if labels.get("local_dry_run"):
        bad("LOCAL_DRY_RUN", "detail comes from a local dry run")
    if not _human_marker_ok(d.get("human_review")):
        bad("NO_HUMAN_REVIEW", "detail lacks an APPROVED human_review marker")
    _check_binding(it, d, rec, bad)
    _check_record_store(site, rec, bad)
    refs = rec.get("source_references") or []
    if not refs:
        bad("NO_SOURCES", "record has no source_references")
    for ref in refs:
        sid = ref.get("source_id")
        if not registry.has(sid):
            bad("UNKNOWN_SOURCE", str(sid))
            continue
        s = registry.get(sid)
        if s["eligibility_status"] != "ELIGIBLE":
            bad("SOURCE_NOT_ELIGIBLE", sid)
        if s["publication_permission"]["state"] != "GRANTED":
            bad("PUBLICATION_NOT_GRANTED", sid)
    return errs


def _check_record_store(site, rec, bad):
    """The delivery PR carries the record under data/updates/<id>/<hash8>/data.json too (the source of the next run's dedupe).
    When it exists it must equal the record the site shows, so the reviewer cannot publish an edit in only one of the two."""
    store = os.path.join(os.path.dirname(site), "updates", rec["update_id"], str(rec.get("content_sha256", ""))[:8], "data.json")
    if not os.path.isfile(store) or os.path.islink(store):
        return
    try:
        stored = _load(store)
    except ValueError:
        bad("RECORD_STORE_MISMATCH", "data/updates record is not valid JSON")
        return
    if stored != rec:
        bad("RECORD_STORE_MISMATCH", "data/updates/%s/%s/data.json differs from the record in site-data (edit both together)" % (rec["update_id"], str(rec.get("content_sha256", ""))[:8]))


def _check_binding(it, d, rec, bad):
    """The reviewed content must be the published content: index item, detail and marker digests must agree."""
    m_item, m_det = it.get("human_review"), d.get("human_review")
    if _human_marker_ok(m_item) and _human_marker_ok(m_det) and m_item != m_det:
        bad("MARKER_MISMATCH", "index and detail human_review markers differ")
    for field in ("title", "summary", "version", "source_url", "review_status"):
        if field in it and it[field] != rec.get(field):
            bad("INDEX_DETAIL_MISMATCH", "index %s differs from the detail record" % field)
    for label, m in (("index", m_item), ("detail", m_det)):
        if not _human_marker_ok(m):
            continue
        if m.get("reviewed_content_sha256") != rec.get("content_sha256"):
            bad("STALE_REVIEW", "%s marker reviewed_content_sha256 does not match record.content_sha256 (re-review needed)" % label)
        if m.get("reviewed_record_sha256") != review_digest(rec):
            bad("RECORD_CHANGED_AFTER_REVIEW", "%s marker reviewed_record_sha256 does not match the record (re-review needed)" % label)
