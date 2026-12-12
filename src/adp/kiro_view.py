"""Phase 2 WP7: builds the Kiro display view (schemas/kiro-view.schema.json) from WP4 and WP5 data.

Pure data transformation. No network, no file writes, no publication. The view is what the site Kiro page reads.
It never says Kiro information was collected unless there are items, and it refuses items without a valid declared scope
(completeness-design.md section 5). Synthetic input produces data_origin SYNTHETIC and is never written under data/.
"""
from . import kiro_analysis as KA
from . import kiro_scope as KS
from . import permission_gate as PG
from . import schema

VIEW_SCHEMA = "adp-kiro-view/v1"
SCHEMA_FILE = "kiro-view.schema.json"


class ViewError(ValueError):
    pass


def _require_stage(source_ids, check, registry, now, label):
    for sid in sorted(set(source_ids), key=str):
        dec = check(sid, registry, now)
        if not dec:
            raise ViewError("%s_NOT_PERMITTED: %s %s" % (label, sid, dec.code))


def build_view(evaluation, decl, entries, registry, synthetic=True, now=None):
    """evaluation: KS.evaluate_scope result. decl: approved declaration or None.
    entries: [{update_id, division, published_date, title{en,ja}, source{label,url}, analysis(KA document), bundle}].
    registry: required. Every source of an item needs PROCESS and PUBLISH, and every quoted source needs REDISTRIBUTE, PERMITTED in
    this registry (permission_gate), because the view republishes verbatim anchor quotes. Otherwise the item is refused, not shown
    without its quotes. None means the repository sources.json, where no Kiro source has evidence, so it is refused."""
    if not synthetic:
        raise ViewError("REAL_VIEW_NOT_SUPPORTED")  # real publication is a human decision (WP8); this builder emits synthetic views only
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
    view = {"schema_version": VIEW_SCHEMA, "data_origin": "SYNTHETIC", "whole_product_coverage": False, "products": products,
            "scope": KS.public_statement(decl) if valid else None, "items": items}
    errs = schema.validate(view, SCHEMA_FILE)
    if errs:
        raise ViewError("VIEW_SCHEMA: %s" % errs[0])
    return view
