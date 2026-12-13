#!/usr/bin/env python3
"""Pin the revisions approved under publication-contract/1 (src/adp/legacy_approved_revisions.json).

Usage: python3 scripts/phase1_1_legacy_revisions.py write | check
`write` reads data/site-data (read only) and writes the closed list once. It refuses to run when the file already exists, because the list
must never grow: a new revision is judged by publication-contract/2. `check` verifies that every pinned revision is still the approved
revision in data/site-data, or is absent from it (withdrawn or superseded); it never adds entries.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import generator_contracts as GC  # noqa: E402
from adp import metadata_only as MO  # noqa: E402
from adp import publish_check as PC  # noqa: E402

SITE = ROOT / "data" / "site-data"


def current_approved():
    idx = json.loads((SITE / "index.json").read_text(encoding="utf-8"))
    out = []
    for it in idx["items"]:
        d = json.loads((SITE / "updates" / (it["update_id"] + ".json")).read_text(encoding="utf-8"))
        # The digest is recomputed from the record, never copied from the marker.
        if "metadata_only_record" in d:
            rec = d["metadata_only_record"]
            digest = MO.approved_review_digest(rec)
        else:
            rec = d["record"]
            digest = PC.approved_review_digest(rec)
        sha = rec["content_sha256"]
        out.append({"update_id": it["update_id"], "content_sha256": sha, "approved_review_digest": digest})
    return sorted(out, key=lambda r: r["update_id"])


def main(argv):
    cmd = argv[0] if argv else "check"
    path = Path(GC.LEGACY_REVISIONS_PATH)
    if cmd == "write":
        if path.exists():
            print("refused: %s exists; the legacy list is closed" % path)
            return 1
        doc = {"contract": GC.PUBLICATION_CONTRACT_LEGACY,
               "note": "Closed list of revisions approved before PHASE11_RULES existed. Approval under contract 1 is not proof of conformance to contract 2.",
               "revisions": current_approved()}
        path.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote %d revisions" % len(doc["revisions"]))
        return 0
    pinned = GC.load_legacy_revisions()
    cur = {(r["update_id"], r["content_sha256"], r["approved_review_digest"]) for r in current_approved()}
    ids = {p[0] for p in pinned}
    bad = sorted(c for c in cur if c[0] in ids and c not in pinned)
    print("pinned=%d in_data=%d changed_revision_not_pinned=%d" % (len(pinned), len(cur), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
