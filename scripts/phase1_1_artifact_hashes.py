#!/usr/bin/env python3
"""sha256 of every Phase 1.1 artifact (both docs directories). Regenerate after every final edit.

Usage: python3 scripts/phase1_1_artifact_hashes.py write | check
`write` rewrites docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json. `check` exits 1 if any file differs, is missing or is new.
The hash file itself is excluded (it cannot contain its own hash).
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRS = [ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening", ROOT / "docs" / "design" / "phase-1.1" / "content-quality-hardening"]
OUT = DIRS[0] / "artifact-hashes.json"


def collect():
    files = {}
    for d in DIRS:
        for f in sorted(d.rglob("*")):
            if f.is_file() and f != OUT and "__pycache__" not in f.parts:
                files[f.relative_to(ROOT).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return files


def main(argv):
    cmd = argv[0] if argv else "check"
    files = collect()
    doc = {"schema": "adp-phase1.1-artifact-hashes/v1", "algorithm": "sha256", "file_count": len(files), "files": files}
    if cmd == "write":
        OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote %d hashes to %s" % (len(files), OUT.relative_to(ROOT)))
        return 0
    cur = json.loads(OUT.read_text(encoding="utf-8"))["files"]
    diff = sorted(set(files) ^ set(cur)) + sorted(k for k in files if k in cur and files[k] != cur[k])
    print("artifact hashes", "OK (%d files)" % len(files) if not diff else "MISMATCH: %s" % diff[:10])
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
