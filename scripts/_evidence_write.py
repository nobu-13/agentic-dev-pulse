"""Append-only writer for Evidence files (Phase 1.1 regenerator scripts).

Registered Evidence is never overwritten. `write_evidence(path, text)` creates a new file with
exclusive-create semantics. If the file already exists with identical bytes it is a no-op (idempotent
regeneration). If it exists with different bytes it raises SystemExit(1) and changes nothing: corrections
must go to a new file name (see docs/design/phase-1.1/content-quality-hardening/final-closure/evidence-integrity.md).
"""
import os
import sys
from pathlib import Path


def write_evidence(path, text):
    p = Path(path)
    data = text.encode("utf-8")
    if p.is_symlink():
        sys.exit("refused: %s is a symbolic link" % p)
    if p.exists():
        if p.is_file() and p.read_bytes() == data:
            return False
        sys.exit("refused: %s exists with different content. Registered Evidence is append-only: write the correction to a new file name." % p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    return True
