#!/usr/bin/env python3
"""Recompute the audit unit reuse classification against the canonical candidate line (C6.3).

Input: the non-public per-unit audit file (units.json of the private audit, passed with --units)
and the public canonical candidate registry. Output: summary counts only. Per-unit rows are never
written. Reading the private file is read-only; this script does not fetch anything.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "docs/ops/phase-1.1-final-defect-closure/canonical-candidate-registry.json"


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def steps(field_path: str):
    out = []
    for part in field_path.split("."):
        m = re.fullmatch(r"(\w+)((?:\[\d*\])*)", part)
        if not m:
            return None
        out.append(m.group(1))
        for idx in re.findall(r"\[(\d*)\]", m.group(2)):
            out.append(int(idx) if idx else None)
    return out


def resolve(rec: dict, unit: dict):
    """Return the (en, ja) text of the canonical counterpart, 'ABSENT', or 'UNRESOLVABLE'."""
    path = steps(unit["field_path"])
    if not path or path[0] != "record":
        return "UNRESOLVABLE"
    node = rec
    path = path[1:]
    i = 0
    while i < len(path):
        key = path[i]
        if key == "claims" and i + 1 < len(path) and isinstance(path[i + 1], int):
            cid = unit.get("claim_id")
            claim = next((c for c in rec.get("claims", []) if c.get("claim_id") == cid), None)
            if claim is None:
                return "ABSENT"
            node = claim
            i += 2
            continue
        if isinstance(key, int):
            if not isinstance(node, list) or key >= len(node):
                return "ABSENT"
            node = node[key]
        else:
            if not isinstance(node, dict) or key not in node:
                return "ABSENT"
            node = node[key]
        i += 1
    if isinstance(node, dict) and "en" in node and "ja" in node:
        return node["en"], node["ja"]
    if isinstance(node, str):
        return node, None
    return "UNRESOLVABLE"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--units", required=True, help="non-public units.json (read only)")
    ap.add_argument("--out", help="write the summary JSON here")
    a = ap.parse_args()
    raw = Path(a.units).read_bytes()
    units = json.loads(raw)["units"]
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    canon = {}
    for u in reg["updates"]:
        for c in u["candidates"]:
            if c["state"] == "CANONICAL_REVIEW_CANDIDATE":
                canon[u["approved_parent"]["update_id"]] = c
    recs = {}
    for uid, c in canon.items():
        data = json.loads((ROOT / c["path"]).read_text(encoding="utf-8"))
        recs[uid] = data.get("record", data)
    classes, body, why = Counter(), Counter(), Counter()
    for un in units:
        uid = un["update_id"]
        if un["source"] != "crew-candidate":
            # metadata-only text and site template units: the canonical metadata-only candidate is
            # a different schema; identity by body hash alone is not allowed (C6.3).
            classes["REVALIDATION_REQUIRED"] += 1
            body["NOT_COMPARABLE_SCHEMA"] += 1
            continue
        rec = recs.get(uid)
        if rec is None:
            classes["MISSING_EVIDENCE"] += 1
            body["NO_CANONICAL_RECORD"] += 1
            continue
        got = resolve(rec, un)
        if got == "ABSENT":
            classes["SUPERSEDED"] += 1
            body["ABSENT_IN_CANONICAL"] += 1
        elif got == "UNRESOLVABLE":
            classes["REVALIDATION_REQUIRED"] += 1
            body["UNRESOLVABLE_PATH"] += 1
        else:
            en, ja = got
            same = sha(en) == un["en_sha256"] and (ja is None or sha(ja) == un["ja_sha256"])
            if same:
                # identical body, but no per-unit verification record exists: UNVERIFIED
                classes["UNVERIFIED"] += 1
                body["BODY_IDENTICAL"] += 1
            else:
                classes["REVALIDATION_REQUIRED"] += 1
                body["BODY_CHANGED"] += 1
    # NEW_UNIT: claims in the canonical line that no audit unit names
    new_units = 0
    audited_claims = {(un["update_id"], un.get("claim_id")) for un in units if un["source"] == "crew-candidate" and un.get("claim_id")}
    for uid, rec in recs.items():
        if rec.get("schema_version", "").startswith("adp-metadata-only"):
            continue
        for c in rec.get("claims", []):
            if (uid, c.get("claim_id")) not in audited_claims:
                new_units += 1
    classes["NEW_UNIT"] += new_units
    out = {
        "schema": "adp-audit-unit-reuse-summary/1",
        "units_json_sha256": hashlib.sha256(raw).hexdigest(),
        "units_json_bytes": len(raw),
        "units_total": len(units),
        "unique_unit_ids": len({u["unit_id"] for u in units}),
        "canonical_updates": len(canon),
        "classes": dict(sorted(classes.items())),
        "body_identity": dict(sorted(body.items())),
        "REUSABLE_VERIFICATION": classes.get("REUSABLE_VERIFICATION", 0),
    }
    text = json.dumps(out, indent=2, sort_keys=True)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
