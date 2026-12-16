#!/usr/bin/env python3
"""Review build with candidate overlays: r1 candidates, then candidates-r6, then candidates-r7 (later wins).

Never published, never written into the repository. Reuses scripts/phase1_1_review_build.py (output path validation, export).
Usage: python3 scripts/recovery_r7_review_build.py --out DIR [--data-only]
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import phase1_1_review_build as RB  # noqa: E402

EV = ROOT / "docs" / "evidence" / "phase-1.1"
OVERLAYS = [EV / "content-quality-hardening-r6" / "candidates-r6", EV / "content-quality-hardening-r7" / "candidates-r7"]


def load_overlaid():
    recs = {}
    for base in [RB.CAND] + OVERLAYS:
        for f in sorted(glob.glob(str(base / "*" / "record.candidate.json"))):
            r = json.loads(Path(f).read_text(encoding="utf-8"))
            recs[Path(f).parent.name] = r
    return [recs[k] for k in sorted(recs)]


RB.load_candidates = load_overlaid

if __name__ == "__main__":
    sys.exit(RB.main(sys.argv[1:]))
