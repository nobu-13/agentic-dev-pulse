#!/usr/bin/env python3
"""Generate the Phase 1.1 evidence ledger candidate and append new evidence entries. Never edits registered entries.

  register --commit C [--base-commit M]   one time: write docs/evidence/ledgers/phase-1.1.json and a CANDIDATE trust anchor
                                          from the tree of commit C (exclusive create; refuses if either file exists)
  append                                  add entries for unlisted files under docs/evidence/phase-1.1/ (only `entries` grows)

Neither command approves anything: the anchor is written as CANDIDATE_UNAPPROVED with every approval field null.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from adp import evidence_integrity as E  # noqa: E402
from _evidence_write import replace_atomic, write_evidence  # noqa: E402


def git(root, *args):
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if p.returncode != 0:
        sys.exit("git %s failed: %s" % (" ".join(args), p.stderr.decode()[:200]))
    return p.stdout


def register(root, commit):
    root = Path(root)
    commit = git(root, "rev-parse", "--verify", commit + "^{commit}").decode().strip()
    tree = E._ls_tree(str(root), commit, "docs/evidence/phase-1.1")
    if not tree:
        sys.exit("no Phase 1.1 evidence at %s" % commit)
    entries = {}
    for path, (sha, mode, typ) in sorted(tree.items()):
        if mode != "100644" or typ != "blob":
            sys.exit("refused: %s is %s %s (only 100644 blobs can be registered)" % (path, mode, typ))
        probs = E.path_problems(path, E.P11_ROOT, legacy=True)
        if probs:
            sys.exit("refused: %s: %s (a human decides; nothing was dropped or renamed)" % (path, probs[0]))
        entries[path] = sha
    computed = E.subtree_id(entries, E.P11_ROOT)
    real = git(root, "rev-parse", "%s:docs/evidence/phase-1.1" % commit).decode().strip()
    if computed != real:
        sys.exit("refused: computed tree %s != git tree %s" % (computed, real))
    frozen = {}
    for k in ("phase-0", "phase-1"):
        sub = E._ls_tree(str(root), commit, "docs/evidence/" + k)
        frozen[k] = {"tree": git(root, "rev-parse", "%s:docs/evidence/%s" % (commit, k)).decode().strip(), "file_count": len(sub)}
        if E.subtree_id({p: v[0] for p, v in sub.items()}, "docs/evidence/%s/" % k, {p: v[1] for p, v in sub.items()}) != frozen[k]["tree"]:
            sys.exit("refused: computed tree of %s differs from git" % k)
    ledger = {"schema": E.LEDGER_V2, "phase": "phase-1.1", "root": E.P11_ROOT, "entries": {},
              "registration": {"source_commit": commit, "main_commit": None, "tree": computed, "file_count": len(entries), "entries": entries}}
    anchor = {"schema": E.ANCHOR_SCHEMA, "status": "CANDIDATE_UNAPPROVED", "frozen": frozen,
              "phase11": {"ledger_path": E.P11_LEDGER, "registration_tree": computed, "registration_file_count": len(entries), "source_commit": commit},
              "approval": {"approved_by": None, "approved_at": None, "record": None, "main_commit": None}}
    write_exclusive(root, root / E.P11_LEDGER, E.canonical_json(ledger))
    write_exclusive(root, root / E.ANCHOR_PATH, E.canonical_json(anchor))
    print("registered %d files, tree %s; anchor is CANDIDATE_UNAPPROVED (human approval pending)" % (len(entries), computed))


def write_exclusive(root, path, text):
    if path.exists() or path.is_symlink():
        sys.exit("refused: %s exists (registration happens once)" % path.relative_to(root))
    write_evidence(path, text)


def append(root):
    root = Path(root)
    lp = root / E.P11_LEDGER
    if not lp.is_file() or lp.is_symlink():
        sys.exit("ledger missing")
    raw = lp.read_bytes()
    probs, flat, reg = E.parse_ledger(raw, E.P11_LEDGER)
    if probs:
        sys.exit("ledger invalid: %s" % probs[0])
    res = E.Result(True)
    files = E.scan_tree(str(root), "docs/evidence/phase-1.1", res)
    if res.violations:
        sys.exit("refused: %s" % res.lines()[0])
    new = {}
    for rel, (ap, mode) in sorted(files.items()):
        if rel in flat:
            continue
        data = Path(ap).read_bytes()
        pp = E.path_problems(rel, E.P11_ROOT) + E.content_problems(rel, data) + (["executable bit"] if mode != "100644" else [])
        if pp:
            sys.exit("refused: %s: %s" % (rel, pp[0]))
        new[rel] = E.blob_sha(data)
    if not new:
        print("nothing to append")
        return
    import json
    doc = json.loads(raw)
    doc["entries"].update(new)
    replace_atomic(lp, E.canonical_json(doc))  # the ledger itself is the one file that is rewritten, only by growing `entries`
    print("appended %d entries" % len(new))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("register")
    r.add_argument("--commit", required=True)
    sub.add_parser("append")
    ap.add_argument("--root", default=str(ROOT), help="repository root (default: this repository)")
    a = ap.parse_args(argv)
    register(a.root, a.commit) if a.cmd == "register" else append(a.root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
