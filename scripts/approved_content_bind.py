#!/usr/bin/env python3
"""Approved content registration WP1: Approval Binding (read only, one-off).

Binds the human approval of 2026-12-12 (stated by the project owner, see
docs/evidence/phase-1/approved-content-registration/human-approval-record.md) to the exact 34 candidate records of the latest Human
Review Package at the approval target HEAD. This script decides nothing: it does not approve, reject or select a candidate. It only
recomputes hashes from committed files and compares them with the package the human approved. Any mismatch is reported and the
exit code is 1, so registration (WP2) must not start.

Inputs (all committed at the approval target HEAD):
  docs/evidence/phase-1/final-publication-readiness/human-review-package.md   (pointer table the human approved)
  docs/evidence/phase-1/integrated-content-improvement/review-package/index.md
  docs/evidence/phase-1/integrated-content-improvement/candidates/<v>/record.json
  docs/evidence/phase-1/integrated-content-improvement/independent-re-review/results.json
  docs/evidence/phase-1/integrated-content-improvement/wp7/offline-verification.json

Output: docs/evidence/phase-1/approved-content-registration/approval-manifest.json (deterministic, no clock).
Usage: python3 scripts/approved_content_bind.py [--check]
"""
import argparse
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import metadata_only as MO  # noqa: E402
from adp.publish_check import review_digest  # noqa: E402
from adp.util import sha256_text  # noqa: E402

APPROVAL_TARGET_HEAD = "cbbaa0a01367e494cf1a5603d8486521b2f5565f"
ICI = "docs/evidence/phase-1/integrated-content-improvement"
POINTER = "docs/evidence/phase-1/final-publication-readiness/human-review-package.md"
PKG_INDEX = ICI + "/review-package/index.md"
RE_REVIEW = ICI + "/independent-re-review/results.json"
OFFLINE = ICI + "/wp7/offline-verification.json"
OUT = "docs/evidence/phase-1/approved-content-registration/approval-manifest.json"
EXPECTED = {"RELEASE": 17, "TAG_ONLY": 10, "METADATA_ONLY": 7}
HEX64 = re.compile(r"`([0-9a-f]{64})`")


def _have_commit(head):
    return subprocess.run(["git", "cat-file", "-e", head + "^{commit}"], cwd=ROOT, capture_output=True).returncode == 0


def git_show(path):
    """File content at the approval target HEAD. In a shallow clone without that commit (CI checkout) the working tree file is
    used instead; the committed manifest pins its SHA-256 (record_git_blob_sha256, pointer_sha256, index_sha256), so --check still
    fails when the file differs from the approved one."""
    if not _have_commit(APPROVAL_TARGET_HEAD):
        return read(path)
    return subprocess.run(["git", "show", "%s:%s" % (APPROVAL_TARGET_HEAD, path)], cwd=ROOT, check=True,
                          capture_output=True).stdout.decode("utf-8")


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def table_rows(text):
    """Rows of the markdown table whose first cell is a version (v...): {version: (cells, [64-hex tokens])}."""
    rows = {}
    for line in text.splitlines():
        if not line.startswith("| v"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        rows[cells[0]] = (cells, HEX64.findall(line))
    return rows


def build():
    problems = []
    # Approval target: the committed files at the approval target HEAD must equal the working tree.
    for p in (POINTER, PKG_INDEX, RE_REVIEW, OFFLINE):
        if git_show(p) != read(p):
            problems.append("WORKTREE_DIFFERS_FROM_APPROVAL_HEAD: " + p)
    pointer = table_rows(git_show(POINTER))
    index = table_rows(git_show(PKG_INDEX))
    rr = json.loads(git_show(RE_REVIEW))["versions"]
    off = {r["version"]: r for r in json.loads(git_show(OFFLINE))["rows"]}

    items = []
    for v in sorted(off, key=lambda s: tuple(int(x) for x in s.lstrip("v").split("."))):
        row = off[v]
        rec_path = "%s/candidates/%s/record.json" % (ICI, v)
        rec_text = git_show(rec_path)
        if rec_text != read(rec_path):
            problems.append("WORKTREE_DIFFERS_FROM_APPROVAL_HEAD: " + rec_path)
        rec = json.loads(rec_text)
        mo = rec.get("record_kind") == "METADATA_ONLY"
        kind = "METADATA_ONLY" if mo else ("TAG_ONLY" if row.get("tag_only") else "RELEASE")
        record_hash = rec["content_sha256"]
        digest = review_digest(rec)
        if mo:
            commit = rec["commit_sha"]
            if MO.content_hash(rec) != record_hash:
                problems.append("%s: METADATA_ONLY_CONTENT_HASH_NOT_REPRODUCED" % v)
        else:
            commits = sorted({s.get("tag_commit_sha") or s.get("commit_sha") for s in rec["source_references"]
                              if s.get("tag_commit_sha") or s.get("commit_sha")})
            commit = commits[0] if len(commits) == 1 else commits
            if len(commits) != 1:
                problems.append("%s: SOURCE_COMMIT_NOT_UNIQUE %s" % (v, commits))
        if row.get("fixed_commit") and row["fixed_commit"] != commit:
            problems.append("%s: FIXED_COMMIT_MISMATCH record %s offline %s" % (v, commit, row["fixed_commit"]))
        p_cells, p_hex = pointer.get(v, ([], []))
        i_cells, i_hex = index.get(v, ([], []))
        r = rr.get(v) or {}
        stale = r.get("reviewed_review_digest") != digest
        checks = {
            "in_approved_pointer_table": v in pointer,
            "pointer_record_hash_match": p_hex[:1] == [record_hash],
            "pointer_review_digest_match": p_hex[1:2] == [digest],
            "pointer_stale_column_no": bool(p_cells) and p_cells[-1] == "no",
            "package_index_record_hash_match": record_hash in i_hex,
            "package_index_review_digest_match": digest in i_hex,
            "re_review_pass": r.get("result") in ("PASS", "PASS_WITH_NOTES"),
            "re_review_digest_current": not stale,
            "version_matches_update": rec["version"] == v,
            "review_status_review_required": rec.get("review_status") == "REVIEW_REQUIRED",
            "no_existing_human_review": "human_review" not in rec and "approval" not in rec,
            "not_synthetic": rec.get("synthetic", False) is False,
        }
        for k, ok in checks.items():
            if not ok:
                problems.append("%s: %s" % (v, k))
        items.append({
            "version": v, "kind": kind, "update_id": rec["update_id"], "record_kind": "METADATA_ONLY" if mo else "ANALYZED",
            "record_path": rec_path, "record_git_blob_sha256": sha256_text(rec_text),
            "record_hash": record_hash, "review_digest": digest, "source_commit": commit,
            "source_url": rec["official_source"]["url"] if mo else rec["source_url"],
            "re_review": {"result": r.get("result"), "reviewed_review_digest": r.get("reviewed_review_digest"),
                          "reviewer": r.get("reviewer"), "model": r.get("model", "UNKNOWN")},
            "stale": stale, "checks": checks,
        })

    counts = {k: sum(1 for i in items if i["kind"] == k) for k in EXPECTED}
    if counts != EXPECTED:
        problems.append("KIND_COUNTS %s expected %s" % (counts, EXPECTED))
    if set(pointer) != {i["version"] for i in items}:
        problems.append("POINTER_VERSION_SET_DIFFERS")
    for field in ("version", "update_id", "review_digest"):
        vals = [i[field] for i in items]
        if len(set(vals)) != len(vals):
            problems.append("DUPLICATE_" + field.upper())
    return {
        "schema": "adp-approval-manifest/v1",
        "note": ("Binding of the human approval to the exact records. Generated deterministically by scripts/approved_content_bind.py. "
                 "This file is not an approval and was not written by the approver; the approval itself is described in human-approval-record.md."),
        "approval_target_head": APPROVAL_TARGET_HEAD,
        "approved_package": {"pointer": POINTER, "pointer_sha256": sha256_text(git_show(POINTER)),
                             "index": PKG_INDEX, "index_sha256": sha256_text(git_show(PKG_INDEX))},
        "summary": {"total": len(items), "counts": counts, "stale": sum(i["stale"] for i in items),
                    "problems": len(problems), "result": "BOUND" if not problems else "MISMATCH"},
        "problems": problems,
        "items": items,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="fail if the committed manifest differs from a fresh build")
    a = ap.parse_args()
    doc = build()
    text = json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    out = os.path.join(ROOT, OUT)
    if a.check:
        same = os.path.exists(out) and read(OUT) == text
        print("manifest up to date:", same, "| result:", doc["summary"]["result"])
        return 0 if same and not doc["problems"] else 1
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(text)
    print(json.dumps(doc["summary"]), *doc["problems"], sep="\n")
    return 0 if not doc["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
