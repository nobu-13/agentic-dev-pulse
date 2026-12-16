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
from . import kiro_analysis as KA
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


def _check_legacy_scope_sources(decl, registry, now):
    for a in sorted(decl.get("approved_scope", []), key=lambda a: str(a.get("source_id"))):
        for check, label in ((PG.process_allowed, "PROCESS"), (PG.publish_allowed, "PUBLISH")):
            dec = check(a.get("source_id"), registry, now)
            if not dec:
                raise ViewError("%s: scope source %s %s %s in the view registry" % (VIEW_REGISTRY_MISMATCH, a.get("source_id"), label, dec.code))


def build_view(evaluation, decl, entries, registry, synthetic=True, now=None):
    """evaluation: kiro_view.evaluate_scope result (bound to `registry`; VIEW_REGISTRY_MISMATCH when it was made against a different
    registry) or a legacy KS.evaluate_scope result. decl: approved declaration or None.
    entries: [{update_id, division, published_date, title{en,ja}, source{label,url}, analysis(KA document), bundle}].
    registry: required. Every source of an item needs PROCESS and PUBLISH, and every quoted source needs REDISTRIBUTE, PERMITTED in
    this registry (permission_gate), because the view republishes verbatim anchor quotes. Otherwise the item is refused, not shown
    without its quotes. None means the repository sources.json, where no Kiro source has evidence, so it is refused."""
    if not synthetic:
        raise ViewError("REAL_VIEW_NOT_SUPPORTED")  # real publication is a human decision (WP8); this builder emits synthetic views only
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
    items = []
    for e in entries:
        doc = e["analysis"]
        sids = [a["source_id"] for a in doc.get("anchors", [])] + [x["source_id"] for x in e["bundle"].get("sources", [])]
        _require_stage(sids, PG.process_allowed, registry, now, "PROCESS")
        _require_stage(sids, PG.publish_allowed, registry, now, "PUBLISH")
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
        _check_legacy_scope_sources(decl, registry, now)
    view = {"schema_version": VIEW_SCHEMA, "data_origin": "SYNTHETIC", "whole_product_coverage": False, "products": products,
            "scope": KS.public_statement(decl) if valid else None, "items": items}
    errs = schema.validate(view, SCHEMA_FILE)
    if errs:
        raise ViewError("VIEW_SCHEMA: %s" % errs[0])
    return view
