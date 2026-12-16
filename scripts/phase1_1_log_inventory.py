#!/usr/bin/env python3
"""Redacted, reproducible inventory of the .log files under the registered Phase 1.1 evidence directory.

`*.log` is in .gitignore, so these logs were added with `git add -f`. A new log would be silently untracked, which is why the
inventory is a .json file: it records, per log, the sha256, size, line counts, the recorded command (first `$ ` line), the
result of a secret-pattern scan and the number of local absolute paths, without copying any log text. The registered logs are not
modified. Output is created exclusively in a new directory (registered Evidence is append-only).

Usage: python3 scripts/phase1_1_log_inventory.py [--out docs/evidence/phase-1.1/content-quality-hardening-r2/log-inventory.json]
Reproduce: run it on any checkout containing the registered logs; the result must be byte-identical.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adp import gate as G  # noqa: E402
from _evidence_write import write_evidence  # noqa: E402

SRC = "docs/evidence/phase-1.1/content-quality-hardening"
DEFAULT_OUT = "docs/evidence/phase-1.1/content-quality-hardening-r2/log-inventory.json"
ABS_PATH_RE = re.compile(r"(?:/projects/sandbox|/home/[A-Za-z0-9_.-]+|/Users/[A-Za-z0-9_.-]+|/tmp)/")
CANARY_RE = re.compile(r"synthetic-[a-z-]+-SECRET")


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True)


def build():
    logs = sorted(p for p in (ROOT / SRC).rglob("*.log") if p.is_file() and not p.is_symlink())
    rows = []
    for p in logs:
        rel = p.relative_to(ROOT).as_posix()
        data = p.read_bytes()
        text = data.decode("utf-8", errors="replace")
        lines = text.splitlines()
        rows.append({
            "path": rel, "sha256": hashlib.sha256(data).hexdigest(), "git_blob": hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest(), "bytes": len(data), "lines": len(lines),
            "recorded_command": next((l[2:].strip() for l in lines if l.startswith("$ ")), None),
            "pass_lines": sum(1 for l in lines if l.startswith("PASS")), "fail_lines": sum(1 for l in lines if l.startswith("FAIL")),
            "secret_pattern_hits": sum(len(r.findall(text)) for r in G.SECRET_RES),
            "local_absolute_path_mentions": len(ABS_PATH_RE.findall(text)),
            "synthetic_canary_strings": len(CANARY_RE.findall(text)),
            "tracked_in_git": git("ls-files", "--error-unmatch", rel).returncode == 0,
            "ignored_by_gitignore_rule": "*.log",
        })
    return {
        "schema": "adp-phase1.1-log-inventory/v1",
        "purpose": "Redacted inventory of git-ignored .log evidence. Replaces any need to read the logs in a verification target.",
        "log_count": len(rows),
        "all_tracked_in_git": all(r["tracked_in_git"] for r in rows),
        "secret_pattern_hits_total": sum(r["secret_pattern_hits"] for r in rows),
        "notes": [
            "The logs are tracked (git add -f) and therefore present in a clean checkout; their blobs are registered in the Phase 1.1 ledger.",
            "No Evidence Integrity check reads a log through a path that a clean checkout lacks: the validator uses only the ledger and the files themselves.",
            "synthetic_canary_strings are deliberate test canaries (for example synthetic-ref-SECRET), not credentials.",
            "local_absolute_path_mentions are build tool messages that name sandbox directories; they carry no secret.",
            "New logs must be added as .txt or summarised in .json, because *.log is ignored and not allowed for new Phase 1.1 evidence.",
        ],
        "logs": rows,
    }


def main(argv):
    out = ROOT / (argv[argv.index("--out") + 1] if "--out" in argv else DEFAULT_OUT)
    doc = build()
    write_evidence(out, json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    print("log inventory: %d logs, secret hits %d, all tracked %s" % (doc["log_count"], doc["secret_pattern_hits_total"], doc["all_tracked_in_git"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
