#!/usr/bin/env python3
"""Writes the r7 candidate records (docs/evidence/phase-1.1/content-quality-hardening-r7/candidates-r7) from the r6/r1 candidates plus the r7 edits.

Append-only: refuses to write into an existing candidates-r7 directory unless it is empty or missing. Candidates stay REVIEW_REQUIRED and unapproved.
The edits live in scripts/_r7/. Network (raw.githubusercontent.com at a pinned commit) is used read-only to hash CHANGELOG lines for new references.
Usage: python3 scripts/recovery_r7_candidates.py [--out DIR]
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "_r7"))
import edits_batch1  # noqa: E402
import edits_batch2  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r7" / "candidates-r7"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    out = Path(ap.parse_args(argv).out)
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only evidence)" % out, file=sys.stderr)
        return 2
    recs = {}
    edits_batch1.apply(recs)
    edits_batch2.apply(recs)
    for uid, r in sorted(recs.items()):
        if r.changed():
            d = out / uid
            d.mkdir(parents=True, exist_ok=True)
            (d / "record.candidate.json").write_text(json.dumps(r.data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
            (d / "diff-vs-prior.json").write_text(json.dumps(r.log, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
            print("wrote", uid, len(r.log), "changes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
