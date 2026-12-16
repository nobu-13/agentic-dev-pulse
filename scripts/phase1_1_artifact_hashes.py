#!/usr/bin/env python3
"""sha256 of every Phase 1.1 artifact (both docs directories). Regenerate after every final edit.

Usage: python3 scripts/phase1_1_artifact_hashes.py write --out NEW_FILE | check [--hashes FILE]
`write` never targets registered Evidence. `--out` is required and must be either a new, untracked file name inside
docs/evidence/phase-1.1/ (e.g. content-quality-hardening-r5/artifact-hashes-r5.json, to be appended to the ledger afterwards) or a
temporary file outside the repository. A path that git tracks or that the Phase 1.1 ledger lists is refused, even with identical bytes
(artifact-hashes.json was rewritten in place in 4742e3f; see content-quality-hardening-r5/). `check` defaults to the current index
(content-quality-hardening-r4/artifact-hashes-r4.json); older indexes are history and report MISMATCH by design. `check` exits 1 if any
file differs, is missing or is new.
The hash file itself is excluded (it cannot contain its own hash).
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DIRS = [ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening", ROOT / "docs" / "design" / "phase-1.1" / "content-quality-hardening"]
EXTRA_DIRS = [ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r2",
              ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r3",
              ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r4"]  # successor evidence, hashed only by successor index files
OUT = DIRS[0] / "artifact-hashes.json"  # registered Evidence, never rewritten
CURRENT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r4" / "artifact-hashes-r4.json"  # default `check` target


def collect(out=OUT):
    files = {}
    for d in DIRS + ([] if out == OUT else EXTRA_DIRS):
        for f in sorted(d.rglob("*")):
            if f.is_file() and f != out and "__pycache__" not in f.parts:
                files[f.relative_to(ROOT).as_posix()] = hashlib.sha256(f.read_bytes()).hexdigest()
    return files


def _opt(argv, name):
    if name in argv:
        i = argv.index(name)
        if i + 1 >= len(argv):
            sys.exit("%s needs a value" % name)
        return (ROOT / argv[i + 1]).resolve()
    return None


def registered_or_tracked(target):
    """Reason why target is registered Evidence (listed in the Phase 1.1 ledger or tracked by git), else None."""
    rel = target.relative_to(ROOT.resolve()).as_posix()
    ledger = ROOT / "docs" / "evidence" / "ledgers" / "phase-1.1.json"
    if ledger.is_file():
        d = json.loads(ledger.read_text(encoding="utf-8"))
        if rel in d.get("registration", {}).get("entries", {}) or rel in d.get("entries", {}):
            return "listed in the Phase 1.1 ledger"
    p = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--error-unmatch", "--", rel], capture_output=True)
    if p.returncode == 0:
        return "tracked by git"
    if p.returncode != 1:
        return "git could not tell whether it is tracked"  # any doubt refuses
    return None


def main(argv):
    cmd = argv[0] if argv else "check"
    target = _opt(argv, "--out" if cmd == "write" else "--hashes")
    if cmd == "write" and target is None:
        sys.exit("refused: write needs --out NEW_FILE (a new name under docs/evidence/phase-1.1/ or a temporary file outside the repository)")
    target = target or CURRENT
    evid_root = (ROOT / "docs" / "evidence" / "phase-1.1").resolve()
    inside_repo = ROOT.resolve() in target.parents
    if cmd == "write" and inside_repo:
        if evid_root not in target.parents:
            sys.exit("refused: %s is inside the repository but outside docs/evidence/phase-1.1/" % target)
        why = registered_or_tracked(target)
        if why:
            sys.exit("refused: %s is registered Evidence (%s); write the new index to a new file name" % (target.relative_to(ROOT), why))
    elif cmd != "write" and evid_root not in target.parents:
        sys.exit("refused: %s is outside docs/evidence/phase-1.1/" % target)
    files = collect(target)
    doc = {"schema": "adp-phase1.1-artifact-hashes/v1", "algorithm": "sha256", "file_count": len(files), "files": files}
    if cmd == "write":
        write_evidence(target, json.dumps(doc, indent=1, sort_keys=True) + "\n")
        print("wrote %d hashes to %s" % (len(files), target.relative_to(ROOT) if inside_repo else target))
        return 0
    cur = json.loads(target.read_text(encoding="utf-8"))["files"]
    diff = sorted(set(files) ^ set(cur)) + sorted(k for k in files if k in cur and files[k] != cur[k])
    print("artifact hashes", "OK (%d files)" % len(files) if not diff else "MISMATCH: %s" % diff[:10])
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
