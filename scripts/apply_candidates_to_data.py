#!/usr/bin/env python3
"""Apply the canonical candidates of the registry to data/ as content updates of the published items (new-flow, merge-gated).

For every update_id of docs/ops/phase-1.1-final-defect-closure/canonical-candidate-registry.json:
  * the approved parent in data/site-data must equal data/updates/<id>/<hash8>/data.json and carry the candidate's parent hash;
  * a candidate whose reader-visible content equals the parent is left untouched (listed as UNCHANGED);
  * METADATA_ONLY candidates have no reader-visible change (the site renders only the reason code, which is equal) and are never written;
  * otherwise the update record is the candidate with a new content_sha256, supersedes_content_sha256 = parent hash and the merge-gated
    marker written by adp.delivery_run.build_files (approval_mode PR_MERGE, no approval_ref of a human, no claim of human approval).
Writes data/updates/<id>/<hash8>/data.json, data/site-data/updates/<id>.json and data/site-data/index.json. Idempotent.

Usage: python3 scripts/apply_candidates_to_data.py [--check] [--root DIR]   (--check writes nothing and exits 1 when work is pending)
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import delivery_run as DR  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp.util import canonical_json, sha256_text  # noqa: E402

REGISTRY = "docs/ops/phase-1.1-final-defect-closure/canonical-candidate-registry.json"
NOW = datetime(2026, 12, 12, 0, 0, 0, tzinfo=timezone.utc)
HASH_FIELDS = ("content_sha256", "supersedes_content_sha256", "approval", "review_status", "publication")


def canonical_rows(root):
    reg = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
    rows = []
    for u in sorted(reg["updates"], key=lambda x: x["update_id"]):
        canon = [c for c in u["candidates"] if c["state"] == "CANONICAL_REVIEW_CANDIDATE" and c["set"] == u["canonical_set"]]
        if len(canon) != 1:
            raise ValueError("%s: expected exactly one canonical candidate" % u["update_id"])
        rows.append((u["update_id"], u["kind"], canon[0]))
    return rows


def revision_hash(candidate, parent_hash):
    """Deterministic content hash of the update revision: bound to the parent and to the whole candidate content."""
    body = {k: v for k, v in candidate.items() if k not in HASH_FIELDS}
    return sha256_text("adp-content-update/v1:" + parent_hash + ":" + canonical_json(body))


def update_record(candidate, parent):
    rec = json.loads(json.dumps(candidate))
    for k in ("publication", "approval"):
        rec.pop(k, None)
    rec["supersedes_content_sha256"] = parent["content_sha256"]
    rec["content_sha256"] = revision_hash(candidate, parent["content_sha256"])
    rec["review_status"] = "REVIEW_REQUIRED"
    return rec


def run(root, check=False):
    """Returns {"UPDATED": [...], "UNCHANGED": [...], "METADATA_ONLY": [...]}; writes unless check."""
    out = {"UPDATED": [], "UNCHANGED": [], "METADATA_ONLY": []}
    for uid, kind, c in canonical_rows(root):
        if kind == "METADATA_ONLY":
            out["METADATA_ONLY"].append(uid)
            continue
        detail = json.loads((root / "data/site-data/updates" / (uid + ".json")).read_text(encoding="utf-8"))
        parent = detail["record"]
        phash = parent["content_sha256"]
        stored = root / "data/updates" / uid / phash[:8] / "data.json"
        if c["parent_content_sha256"] != phash:
            # an already applied update: the head is the update, whose parent is recorded in supersedes_content_sha256
            if parent.get("supersedes_content_sha256") == c["parent_content_sha256"]:
                out["UNCHANGED"].append(uid)
                continue
            raise ValueError("%s: approved parent %s is not the candidate parent %s" % (uid, phash[:8], c["parent_content_sha256"][:8]))
        if not stored.is_file() or json.loads(stored.read_text(encoding="utf-8")) != parent:
            raise ValueError("%s: data/updates/%s/%s/data.json is missing or differs from the site-data record" % (uid, uid, phash[:8]))
        cand = json.loads((root / c["path"]).read_text(encoding="utf-8"))
        rec = update_record(cand, parent)
        if PC._reader_content(rec) == PC._reader_content(parent):
            out["UNCHANGED"].append(uid)
            continue
        out["UPDATED"].append(uid)
        if check:
            continue
        index = json.loads((root / DR.SITE_INDEX_PATH).read_text(encoding="utf-8"))
        for rel, data in DR.build_files(rec, index, NOW).items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(data)
    return out


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    a = ap.parse_args(argv)
    res = run(Path(a.root), a.check)
    for k, v in res.items():
        print("%s %d: %s" % (k, len(v), ", ".join(v)))
    return 1 if (a.check and res["UPDATED"]) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
