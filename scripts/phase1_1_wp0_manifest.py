#!/usr/bin/env python3
"""WP0 input gate: derive a manifest (sizes, SHA-256, git blob sha, finding ID lists) from the private audit inputs.

No audit text is written. Inputs live outside the repository (default /projects/sandbox/audit-input) and are fetched with the REST raw
API at the pinned commit of nobu-13/agentic-dev-pulse-private. 1-byte placeholder files named `a` are not fetched and so are not listed.

Usage:
  python3 scripts/phase1_1_wp0_manifest.py write [--inputs DIR] [--out FILE]
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from phase1_1_audit_parse import extract_ids  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUTS = "/projects/sandbox/audit-input"
DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-wp0-input-manifest.json"
PRIVATE_REPO = "nobu-13/agentic-dev-pulse-private"
PRIVATE_COMMIT = "970d2a340a4fb559d731a14f3278255ee522acf5"
AUDITS = {"JA": ("audits/phase-1.1/FINAL_REPORT_JA.md", 310), "EN": ("audits/phase-1.1/adp-en-audit-2026-12-12.md", 220)}
SESSION_ID = re.compile(r"(?<![A-Za-z0-9])D-\d{1,3}(?!\d)")


def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def file_entry(base, path):
    data = (base / path).read_bytes()
    return {"path": path, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(), "git_blob_sha": blob_sha(data)}


def session_ids(base):
    root = base / "final-acceptance"
    a = json.loads((root / "session-a" / "session-a-findings.json").read_text(encoding="utf-8"))
    b = json.loads((root / "session-b" / "session-b-findings.json").read_text(encoding="utf-8"))
    c = json.loads((root / "session-c" / "session-c-findings.json").read_text(encoding="utf-8"))
    d = (root / "session-d" / "FINAL_ACCEPTANCE_SECURITY.md").read_text(encoding="utf-8")
    return {"A": sorted(x["finding_id"] for x in a["new_findings"]), "B": sorted(x["id"] for x in b["findings"]),
            "C": sorted(x["fid"] for x in c), "D": sorted(set(SESSION_ID.findall(d)))}


def build(inputs):
    base = Path(inputs)
    audits = {}
    for lang, (rel, expected) in AUDITS.items():
        ids = extract_ids((base / rel).read_text(encoding="utf-8"), lang)
        want = ["%s-%03d" % (lang, i) for i in range(1, expected + 1)]
        audits[lang] = {**file_entry(base, rel), "id_count": len(ids), "ids_complete": ids == want, "first_id": ids[0], "last_id": ids[-1], "ids": ids}
    files = []
    for p in sorted((base / "final-acceptance").rglob("*")):
        if not p.is_file():
            continue
        files.append(file_entry(base, p.relative_to(base).as_posix()))
    sess = session_ids(base)
    return {"schema": "adp-phase1.1-wp0-input-manifest/v1", "private_repo": PRIVATE_REPO, "private_commit": PRIVATE_COMMIT,
            "note": "Derived values only (sizes, hashes, IDs). No audit text.",
            "id_pattern": r"(?<![A-Za-z0-9])<JA|EN>-(\d{3})(?!\d)",
            "audits": audits, "final_acceptance": {"file_count": len(files), "files": files},
            "session_finding_ids": {k: {"count": len(v), "ids": v} for k, v in sess.items()}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["write"])
    ap.add_argument("--inputs", default=DEFAULT_INPUTS)
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    m = build(a.inputs)
    bad = [k for k, v in m["audits"].items() if not v["ids_complete"]]
    if bad:
        print("incomplete ID range: " + ",".join(bad), file=sys.stderr)
        return 1
    Path(a.out).write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote %s" % a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
