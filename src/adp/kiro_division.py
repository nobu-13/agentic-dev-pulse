"""Phase 2 WP4: taxonomy v2 items, three classification axes, label mapping file and source inventory.

Implements docs/design/phase-2/wp1-1/product-taxonomy-v2.md. Official labels, functional classification and source
classification are separate fields and never rewrite each other. Nothing is classified without evidence: an unconfirmed
item or entry is UNKNOWN or `unclassified`. A candidate item (Extensions, Models, Mobile, Agents) does not become a package
division here; it is carried in `related_items` until a human classifies it (decision rule of the taxonomy, section 2).
"""
import re

from . import kiro_dedupe as D
from .util import canonical_json, sha256_text

UNKNOWN = "UNKNOWN"
UNCLASSIFIED = D.UNCLASSIFIED
ITEMS = ("ide", "cli", "web", "crew", "extensions", "models", "powers", "mobile", "agents")
PACKAGE_DIVISIONS = D.DIVISIONS  # the divisions that exist in packages/kiro/package.json (ide, cli, web, crew, powers)
CANDIDATE_ITEMS = tuple(i for i in ITEMS if i not in PACKAGE_DIVISIONS)
INVENTORY_SCHEMA = "adp-kiro-inventory/v1"
LABEL_MAP_SCHEMA = "adp-kiro-label-map/v1"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

# Class of each item. No item is human-classified yet, so every class is UNKNOWN; `hint` is the design inference only.
ITEM_TABLE = {
    "ide": {"is_division": True, "class": UNKNOWN, "hint": "product (INFERENCE)"},
    "cli": {"is_division": True, "class": UNKNOWN, "hint": "product (INFERENCE)"},
    "web": {"is_division": True, "class": UNKNOWN, "hint": "product (INFERENCE); relation to Agents unknown"},
    "crew": {"is_division": True, "class": UNKNOWN, "hint": "product (INFERENCE)"},
    "powers": {"is_division": True, "class": UNKNOWN, "hint": "product or cross-product feature, unsettled"},
    "extensions": {"is_division": False, "class": UNKNOWN, "hint": "cross-product feature or distribution surface, unsettled"},
    "models": {"is_division": False, "class": UNKNOWN, "hint": "cross-product feature (INFERENCE)"},
    "mobile": {"is_division": False, "class": UNKNOWN, "hint": "nav item only; shipped product not established"},
    "agents": {"is_division": False, "class": UNKNOWN, "hint": "may be a product, a feature or another name for web"},
}


# ------------------------------------------------------------------------------------------------ label mapping

def validate_label_rows(rows):
    """Reviewed mapping file: [{label, ui_category, approved_by, approved_at}]. Returns [(code, detail)]."""
    if not isinstance(rows, list):
        return [("LABEL_MAP_SHAPE", "rows must be a list")]
    errs, seen = [], set()
    for i, r in enumerate(rows):
        where = "row %d" % i
        if not isinstance(r, dict) or set(r) != {"label", "ui_category", "approved_by", "approved_at"}:
            errs.append(("LABEL_ROW_FIELDS", where))
            continue
        if not all(isinstance(r[k], str) and r[k].strip() for k in r):
            errs.append(("LABEL_ROW_EMPTY", where))
            continue
        if r["ui_category"] not in PACKAGE_DIVISIONS:
            errs.append(("LABEL_ROW_CATEGORY", "%s: %s is not a package division" % (where, r["ui_category"][:40])))
        if not (_DATE_RE.match(r["approved_at"]) or _TS_RE.match(r["approved_at"])):
            errs.append(("LABEL_ROW_DATE", where))
        key = r["label"].strip().lower()
        if key in seen:
            errs.append(("LABEL_ROW_DUPLICATE", where))
        seen.add(key)
    return errs


def label_map(rows):
    """Rows to the {lower case label: division} table that kiro_dedupe.classify reads. Invalid rows raise ValueError."""
    errs = validate_label_rows(rows)
    if errs:
        raise ValueError("invalid label map: %s %s" % errs[0])
    return {r["label"].strip().lower(): r["ui_category"] for r in rows}


# ------------------------------------------------------------------------------------------------ classification

def classify_entry(entry, rows=None):
    """Four separate fields. `entry` may be raw or already prepared; it is prepared here from its source facts."""
    e = D.prepare(entry, label_map(rows) if rows else None)
    return {
        "official_labels": list(entry.labels),                      # verbatim, never mapped in place
        "official_classification": "SOURCE_DECLARED" if entry.labels else UNKNOWN,
        "functional_items": [i.lower() for i in e.related_items],  # cross-product feature names, source text based
        "functional_classification": UNKNOWN,                       # no item is human-classified (ITEM_TABLE)
        "source": {"source_id": entry.source_id, "kind": entry.kind},
        "division": e.product,
        "division_reason": e.class_reason,
        "divisions_mentioned": list(e.products),
    }


# ---------------------------------------------------------------------------------------------------- inventory

def stable_order(entries):
    """Fixed observation order from source facts only. Since WP7.1-A record ids no longer depend on order (kiro_dedupe
    sorts by `order_key` and derives ids from the member set anchor); this order is kept so that the inventory input
    and `order_basis` stay unchanged. Cross-run id persistence is kiro_identity.assign_ids."""
    return sorted(entries, key=lambda e: (e.source_id, e.kind, e.date or "", e.url, e.guid or "", e.anchor or "", e.title_slug))


def build_inventory(package, entries, pins=(), rows=None, queue=None):
    """Source inventory: one row per resolved record, classification axes, pins by source. Returns (inventory, resolution)."""
    lm = label_map(rows) if rows else None
    prepared = [D.prepare(e, lm) for e in stable_order(entries)]
    res = D.resolve(prepared, queue)
    by_ref = {e.ref: e for e in prepared}
    recs = []
    for r in sorted(res.records, key=lambda r: r.record_id):
        labels = sorted({l for m in r.members for l in by_ref[m.ref].labels})
        recs.append({
            "record_id": r.record_id, "entry_key": r.entry_key, "division": r.product, "divisions_mentioned": list(r.products),
            "related_items": [i.lower() for i in r.related_items], "official_labels": labels,
            "official_classification": "SOURCE_DECLARED" if labels else UNKNOWN, "functional_classification": UNKNOWN,
            "source_refs": [list(s) for s in r.source_refs], "content_sha256": r.content_sha256,
            "metadata_only": r.metadata_only, "publishable": res.publishable(r)})
    counts = {"records": len(recs), "by_division": {}}
    for r in recs:
        counts["by_division"][r["division"]] = counts["by_division"].get(r["division"], 0) + 1
    pin_rows = sorted(({"source_id": p["source_id"], "url": p["url"], "content_sha256": p["content_sha256"],
                        "fetched_at": p["fetched_at"]} for p in pins), key=lambda p: (p["source_id"], p["url"]))
    inv = {"schema_version": INVENTORY_SCHEMA, "package": package, "records": recs, "counts": counts, "pins": pin_rows,
           "order_basis": "stable_order(source_id, kind, date, url, guid, anchor, title_slug)"}
    inv["inventory_sha256"] = sha256_text(canonical_json({k: v for k, v in inv.items()}))
    return inv, res


def verify_inventory(inv):
    """Returns [(code, detail)]; empty means the inventory is well formed, internally consistent and its hash matches."""
    if not isinstance(inv, dict) or inv.get("schema_version") != INVENTORY_SCHEMA:
        return [("INVENTORY_SCHEMA", "schema_version")]
    errs = []
    for k, t in (("package", str), ("records", list), ("counts", dict), ("pins", list), ("order_basis", str), ("inventory_sha256", str)):
        if not isinstance(inv.get(k), t):
            errs.append(("INVENTORY_FIELD", k))
    if errs:
        return errs
    fields = ("record_id", "entry_key", "division", "divisions_mentioned", "related_items", "official_labels", "official_classification",
              "functional_classification", "source_refs", "content_sha256", "metadata_only", "publishable")
    ids, by_div = [], {}
    for i, r in enumerate(inv["records"]):
        if not isinstance(r, dict) or any(f not in r for f in fields) or not isinstance(r["record_id"], str) or not isinstance(r["division"], str):
            errs.append(("INVENTORY_RECORD", "row %d" % i))
            continue
        ids.append(r["record_id"])
        by_div[r["division"]] = by_div.get(r["division"], 0) + 1
        if r["division"] not in PACKAGE_DIVISIONS and r["division"] != UNCLASSIFIED:
            errs.append(("INVENTORY_DIVISION", "row %d" % i))
        if r["functional_classification"] != UNKNOWN or r["official_classification"] not in ("SOURCE_DECLARED", UNKNOWN):
            errs.append(("INVENTORY_CLASSIFICATION", "row %d" % i))
        if not isinstance(r["content_sha256"], str) or not re.match(r"^[0-9a-f]{64}$", r["content_sha256"]):
            errs.append(("INVENTORY_HASH", "row %d" % i))
    if len(set(ids)) != len(ids):
        errs.append(("INVENTORY_DUPLICATE_ID", "record ids repeat"))
    if ids != sorted(ids):
        errs.append(("INVENTORY_ORDER", "records are not sorted by record_id"))
    if inv["counts"] != {"records": len(inv["records"]), "by_division": by_div}:
        errs.append(("INVENTORY_COUNTS", "counts do not match records"))
    pk = [(p.get("source_id"), p.get("url")) if isinstance(p, dict) else None for p in inv["pins"]]
    if None in pk or pk != sorted(pk):
        errs.append(("INVENTORY_PINS", "pins malformed or not sorted"))
    if sha256_text(canonical_json({k: v for k, v in inv.items() if k != "inventory_sha256"})) != inv["inventory_sha256"]:
        errs.append(("INVENTORY_SHA256", "hash does not match content"))
    return errs
