"""Cross-package relations and duplicate prevention (M5, T5.2).

Rules (no package-specific logic here; packages are plain ids):
- The package that owns a canonical_key is canonical. Other packages get `also_relevant_to` on the owner's record and
  never a copy of it.
- If the same canonical_key is produced by two packages and no owner is declared, the owner is ambiguous. Nothing is
  merged and the verdict is REVIEW.
- Re-running with the same input gives the same output (idempotent). Records are never duplicated.
- Relations are links by update_id. Targets must exist in the input and must not be the record itself.
"""
import copy

from .identity import identity_key

RELATION_KINDS = ("related", "same_topic")


def _finding(code, **kw):
    d = {"code": code}
    d.update(kw)
    return d


def resolve(records, declarations=None, known_packages=None):
    """records: v2 records (any packages). declarations: list of
    {"canonical_key", "owner" (optional package id), "also_relevant_to" (list), "relations" (list of
    {"update_id", "kind", "note"})}. known_packages: optional set of valid package ids.
    Returns {"records", "suppressed", "findings", "verdict"}. Inputs are not modified."""
    declarations = declarations or []
    findings, suppressed = [], []
    by_id = {}
    for r in sorted(records, key=lambda x: (x["update_id"], x["content_sha256"])):
        prev = by_id.get(r["update_id"])
        if prev is None:
            by_id[r["update_id"]] = copy.deepcopy(r)
        elif prev["content_sha256"] == r["content_sha256"] and prev["package"] == r["package"]:
            suppressed.append({"update_id": r["update_id"], "reason": "DUPLICATE_SAME_CONTENT"})
        else:
            findings.append(_finding("DUPLICATE_UPDATE_ID_CONFLICT", update_id=r["update_id"]))
    review_ids = {f["update_id"] for f in findings}
    decl = {}
    for d in declarations:
        dk = identity_key(d["canonical_key"])
        if dk in decl:
            findings.append(_finding("DUPLICATE_DECLARATION", canonical_key=d["canonical_key"]))
        decl.setdefault(dk, d)
    groups = {}
    for r in by_id.values():
        groups.setdefault(identity_key(r["canonical_key"]), []).append(r)
    for key, grp in sorted(groups.items()):
        pkgs = sorted({r["package"] for r in grp})
        d = decl.get(key, {})
        owner = d.get("owner")
        if len(grp) > 1 or len(pkgs) > 1:
            if owner in pkgs and sum(1 for r in grp if r["package"] == owner) == 1:
                for r in grp:
                    if r["package"] != owner:
                        suppressed.append({"update_id": r["update_id"], "reason": "NON_OWNER_DUPLICATE", "owner": owner})
                        del by_id[r["update_id"]]
                continue
            findings.append(_finding("AMBIGUOUS_OWNER", canonical_key=key, packages=pkgs,
                                     update_ids=sorted(r["update_id"] for r in grp)))
            review_ids.update(r["update_id"] for r in grp)
        elif owner is not None and owner != grp[0]["package"]:
            findings.append(_finding("OWNER_MISMATCH", canonical_key=key, declared=owner, actual=grp[0]["package"],
                                     update_id=grp[0]["update_id"]))
            review_ids.add(grp[0]["update_id"])
    for key, d in sorted(decl.items()):
        targets = [r for r in groups.get(key, []) if r["update_id"] in by_id and r["update_id"] not in review_ids]
        if len(targets) != 1:
            continue
        r = targets[0]
        also = []
        for p in d.get("also_relevant_to", []):
            if p == r["package"]:
                findings.append(_finding("ALSO_RELEVANT_SELF", update_id=r["update_id"], package=p))
            elif known_packages is not None and p not in known_packages:
                findings.append(_finding("UNKNOWN_PACKAGE", update_id=r["update_id"], package=p))
                review_ids.add(r["update_id"])
            else:
                also.append(p)
        rels = []
        for rel in d.get("relations", []):
            tid = rel["update_id"]
            if rel.get("kind") not in RELATION_KINDS or tid == r["update_id"] or tid not in by_id:
                findings.append(_finding("RELATION_INVALID", update_id=r["update_id"], target=tid))
                review_ids.add(r["update_id"])
                continue
            item = {"update_id": tid, "kind": rel["kind"]}
            if rel.get("note"):
                item["note"] = rel["note"]
            rels.append(item)
        r["also_relevant_to"] = sorted(set(also))
        r["relations"] = sorted(rels, key=lambda x: (x["update_id"], x["kind"]))
    for uid in review_ids:
        if uid in by_id:
            by_id[uid]["review_status"] = "REVIEW_REQUIRED"
    out = [by_id[k] for k in sorted(by_id)]
    return {"records": out, "suppressed": sorted(suppressed, key=lambda s: (s["update_id"], s["reason"])),
            "findings": findings, "verdict": "REVIEW" if findings else "PASS"}
