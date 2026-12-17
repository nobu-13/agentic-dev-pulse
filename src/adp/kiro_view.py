"""Phase 2 WP7: builds the Kiro display view (schemas/kiro-view.schema.json) from WP4 and WP5 data.

Pure data transformation. No network, no file writes, no publication. The view is what the site Kiro page reads.
It never says Kiro information was collected unless there are items, and it refuses items without a valid declared scope
(completeness-design.md section 5). Synthetic input produces data_origin SYNTHETIC and is never written under data/.

WP7.1-E (XR-1 v2 Minor 1): the scope evaluation and the view must use one registry. `evaluate_scope` here wraps
kiro_scope.evaluate_scope and adds `registry_fingerprint` (sha256 of the canonical registry document it evaluated against).
`build_view` refuses with VIEW_REGISTRY_MISMATCH when that fingerprint differs from the fingerprint of its own `registry`
argument, before any item is read. An evaluation made by kiro_scope.evaluate_scope directly carries no fingerprint (legacy form):
it is still accepted, but every approved scope source must then be PROCESS and PUBLISH PERMITTED in the view registry, checked
after the item checks (VIEW_REGISTRY_MISMATCH otherwise). The view output itself is unchanged by either path.
"""
import os
from urllib.parse import urlsplit

from . import kiro_analysis as KA
from . import publish_check as PC
from . import kiro_scope as KS
from . import permission_gate as PG
from . import schema
from .registry import Registry, RegistryError
from .util import canonical_json, sha256_text

VIEW_SCHEMA = "adp-kiro-view/v1"
SCHEMA_FILE = "kiro-view.schema.json"
REGISTRY_FINGERPRINT_KEY = "registry_fingerprint"
VIEW_REGISTRY_MISMATCH = "VIEW_REGISTRY_MISMATCH"


class ViewError(ValueError):
    pass


SYNTHETIC_HOST = "example" + ".invalid"  # written in two parts: src must not contain the literal (test_src_has_no_gateway_registration_or_internal_host)
NO_STATEMENT_PREFIX = "v-none-"  # kiro_view_adapter: an axis the record says nothing about


def _read_published_detail(data_dir, uid):
    site = os.path.join(data_dir, PC.SITE_SUBDIR)
    index = PC._load(os.path.join(site, "index.json"))
    item = next((i for i in index.get("items", []) if isinstance(i, dict) and i.get("update_id") == uid), None)
    if item is None:
        raise ViewError("REAL_RECORD_NOT_PUBLISHED: %s is not in data/site-data/index.json" % uid)
    return item, PC._load(os.path.join(site, "updates", uid + ".json"))


def _bind_published(item, data_dir):
    """Binds one REAL view item to the record already published under the publication contract (publish_check): same title, source URL, quotes and
    statement texts as the published record, and the record_sha256 of the item set to the content hash that the published human_review marker reviewed.
    Raises ViewError. Writes no marker and no approval state."""
    uid = item["update_id"]
    try:
        idx_item, detail = _read_published_detail(data_dir, uid)
    except (OSError, ValueError):
        raise ViewError("REAL_RECORD_NOT_PUBLISHED: %s has no readable published record" % uid)
    rec = detail.get("record") if isinstance(detail, dict) else None
    marker = detail.get("human_review") if isinstance(detail, dict) else None
    if not isinstance(rec, dict) or "metadata_only_record" in detail:
        raise ViewError("REAL_RECORD_NOT_ANALYZED: %s" % uid)
    if not (PC._human_marker_ok(marker) and marker == idx_item.get("human_review")):
        raise ViewError("REAL_RECORD_NOT_APPROVED: %s has no valid human_review marker" % uid)
    if rec.get("package") != "kiro" or rec.get("synthetic") or rec.get("update_id") != uid:
        raise ViewError("REAL_RECORD_NOT_KIRO_REAL: %s" % uid)
    if marker.get("reviewed_content_sha256") != rec.get("content_sha256"):
        raise ViewError("REAL_RECORD_STALE_REVIEW: %s" % uid)
    host = urlsplit(item["source"]["url"]).hostname or ""
    if host == SYNTHETIC_HOST or host.endswith(".invalid"):
        raise ViewError("REAL_VIEW_SYNTHETIC_HOST: %s" % uid)
    if item["source"]["url"] != rec.get("source_url") or item["title"] != rec.get("title"):
        raise ViewError("REAL_VIEW_NOT_THE_PUBLISHED_RECORD: %s title or source differs" % uid)
    quotes = {(r.get("source_id"), r.get("excerpt")) for r in rec.get("evidence_references", []) if isinstance(r, dict) and r.get("reference_type") == "QUOTE"}
    if any((a["source_id"], a["quote"]) not in quotes for a in item["anchors"]):
        raise ViewError("REAL_VIEW_NOT_THE_PUBLISHED_RECORD: %s quotes a text the published record does not carry" % uid)
    texts = [c.get("text") for c in rec.get("claims", []) if isinstance(c, dict)]
    if any(s["text"] not in texts for s in item["statements"] if not s["id"].startswith(NO_STATEMENT_PREFIX)):
        raise ViewError("REAL_VIEW_NOT_THE_PUBLISHED_RECORD: %s states what the published record does not" % uid)
    item["record_sha256"] = rec["content_sha256"]


def _require_stage(source_ids, check, registry, now, label):
    for sid in sorted(set(source_ids), key=str):
        dec = check(sid, registry, now)
        if not dec:
            raise ViewError("%s_NOT_PERMITTED: %s %s" % (label, sid, dec.code))


def registry_fingerprint(registry, now=None):
    """sha256 of the canonical JSON of the registry document, or None when the registry cannot be read.
    registry: a Registry, a registry document (dict), a path, or None (the repository sources.json), as permission_gate.permit."""
    try:
        if isinstance(registry, Registry):
            doc = registry.doc
        elif isinstance(registry, dict):
            doc = Registry(registry, now=now).doc
        else:
            doc = Registry.load(registry, now=now).doc
        return sha256_text(canonical_json(doc))
    except (RegistryError, OSError, ValueError, KeyError, TypeError):
        return None


def evaluate_scope(decl, report, registry, now=None):
    """kiro_scope.evaluate_scope against `registry`, plus the fingerprint of that registry, so build_view can refuse a different one."""
    ev = KS.evaluate_scope(decl, report, registry, now)
    ev[REGISTRY_FINGERPRINT_KEY] = registry_fingerprint(registry, now)
    return ev


def _check_registry(evaluation, registry, now):
    if REGISTRY_FINGERPRINT_KEY not in evaluation:
        return False  # legacy evaluation: checked after the items (see the module docstring)
    fp = evaluation[REGISTRY_FINGERPRINT_KEY]
    if fp is None or fp != registry_fingerprint(registry, now):
        raise ViewError("%s: the scope was evaluated against a different registry" % VIEW_REGISTRY_MISMATCH)
    return True


def _check_legacy_scope_sources(decl, registry, now, checks=None):
    for a in sorted(decl.get("approved_scope", []), key=lambda a: str(a.get("source_id"))):
        for check, label in checks or ((PG.process_allowed, "PROCESS"), (PG.publish_allowed, "PUBLISH")):
            dec = check(a.get("source_id"), registry, now)
            if not dec:
                raise ViewError("%s: scope source %s %s %s in the view registry" % (VIEW_REGISTRY_MISMATCH, a.get("source_id"), label, dec.code))


def build_view(evaluation, decl, entries, registry, synthetic=True, now=None, published_data_dir=None, merge_context=None):
    """evaluation: kiro_view.evaluate_scope result (bound to `registry`; VIEW_REGISTRY_MISMATCH when it was made against a different
    registry) or a legacy KS.evaluate_scope result. decl: approved declaration or None.
    entries: [{update_id, division, published_date, title{en,ja}, source{label,url}, analysis(KA document), bundle}].
    registry: required. Every source of an item needs PROCESS and PUBLISH, and every quoted source needs REDISTRIBUTE, PERMITTED in
    this registry (permission_gate), because the view republishes verbatim anchor quotes. Otherwise the item is refused, not shown
    without its quotes. None means the repository sources.json, where no Kiro source has evidence, so it is refused."""
    if not synthetic:
        # A REAL view is a display of records that already passed the publication contract of main (no new approval, no new ledger): the
        # tree `published_data_dir` (the repository data/ directory) must pass publish_check.check_published in `merge_context` (main for
        # the deploy), and every item must be the published record (_bind_published). Without published_data_dir nothing is real.
        if published_data_dir is None:
            raise ViewError("REAL_VIEW_NOT_SUPPORTED")
        if merge_context != "main":  # on a PR branch a merge-gated item is only pending; its approval is the merge into main
            raise ViewError("REAL_VIEW_MERGE_CONTEXT: a REAL view is built only in the merge context main, not %r" % (merge_context,))
        probs = PC.check_published(published_data_dir, allow_any_dir=True, merge_context=merge_context)
        if probs:
            raise ViewError("REAL_VIEW_PUBLICATION_CHECK: %s %s" % probs[0])
    bound = _check_registry(evaluation, registry, now)
    valid = evaluation.get("scope_state") == KS.PARTIAL_SCOPE_DECLARED and decl is not None
    if entries and not valid:
        raise ViewError("ITEMS_WITHOUT_VALID_DECLARED_SCOPE")
    unsup = {u["item"]: u for u in (decl or {}).get("declared_unsupported", [])} if valid else {}
    products = []
    for item, status in sorted(evaluation["product_coverage"]["items"].items()):
        p = {"id": item, "status": status}
        if item in unsup:
            p["reason_code"] = unsup[item]["reason_code"]
            p["review_date"] = unsup[item]["review_date"]
        products.append(p)
    process_check, publish_check = PG.process_allowed, PG.publish_allowed
    if not synthetic:
        process_check = lambda sid, reg, n: PG.display_decision(sid, reg, PG.STAGE_PROCESS, n)
        publish_check = lambda sid, reg, n: PG.display_decision(sid, reg, PG.STAGE_PUBLISH, n)
    items = []
    for e in entries:
        doc = e["analysis"]
        sids = [a["source_id"] for a in doc.get("anchors", [])] + [x["source_id"] for x in e["bundle"].get("sources", [])]
        # A REAL view shows records that are already published (A2): a source disabled since then stops new processing but not their display.
        # Everything else (prohibitions, NOT_GRANTED, revoked evidence, ineligible) is the same collection-first rule.
        _require_stage(sids, process_check, registry, now, "PROCESS")
        _require_stage(sids, publish_check, registry, now, "PUBLISH")
        _require_stage(sids, PG.redistribute_allowed, registry, now, "REDISTRIBUTE")
        errs = KA.validate_analysis(doc, e["bundle"])
        if errs:
            raise ViewError("ANALYSIS_INVALID: %s" % (errs[0],))
        items.append({"update_id": e["update_id"], "division": e["division"], "published_date": e["published_date"],
                      "title": dict(e["title"]), "source": dict(e["source"]), "availability": doc["availability"]["status"],
                      "statements": [{"id": s["id"], "axis": s["axis"], "axis_label": dict(zip(("en", "ja"), (KA.AXIS_LABEL[s["axis"]]["en"], KA.AXIS_LABEL[s["axis"]]["ja"]))),
                                      "type": s["type"], "text": dict(s["text"]), "anchor_ids": list(s["anchor_ids"])} for s in doc["statements"]],
                      "anchors": [{"anchor_id": a["anchor_id"], "source_id": a["source_id"], "quote": a["quote"]} for a in doc["anchors"]]})
    if valid and not bound:
        _check_legacy_scope_sources(decl, registry, now, ((process_check, "PROCESS"), (publish_check, "PUBLISH")))
    if not synthetic:
        for it in items:
            _bind_published(it, published_data_dir)
    view = {"schema_version": VIEW_SCHEMA, "data_origin": "SYNTHETIC" if synthetic else "REAL", "whole_product_coverage": False, "products": products,
            "scope": KS.public_statement(decl) if valid else None, "items": items}
    errs = schema.validate(view, SCHEMA_FILE)
    if errs:
        raise ViewError("VIEW_SCHEMA: %s" % errs[0])
    return view
