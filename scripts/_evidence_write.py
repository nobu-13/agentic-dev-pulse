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
    for parent in p.parents:
        if parent.is_symlink():
            sys.exit("refused: parent directory %s is a symbolic link" % parent)
    if p.exists():
        if p.is_file() and p.read_bytes() == data:
            return False
        sys.exit("refused: %s exists with different content. Registered Evidence is append-only: write the correction to a new file name." % p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(p), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
    return True


def replace_atomic(path, text):
    """Rewrite one existing regular file atomically (temp file in the same directory, fsync, os.replace).

    Used only for the ledger, whose `entries` grow. A crash leaves either the old or the new bytes, never a partial file.
    """
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        sys.exit("refused: %s is not a regular file" % p)
    for parent in p.parents:
        if parent.is_symlink():
            sys.exit("refused: parent directory %s is a symbolic link" % parent)
    tmp = p.with_name(p.name + ".tmp-%d" % os.getpid())
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(text.encode("utf-8"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp), str(p))
    except BaseException:
        if tmp.exists():
            tmp.unlink()
        raise
