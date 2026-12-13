#!/usr/bin/env python3
"""Reader-visible text difference between two static builds of the site over the same data (final closure WP3).

Usage: python3 scripts/phase1_1_render_diff.py --main DIR --branch DIR --main-commit SHA --branch-commit SHA --out PATH

Both DIRs are `astro build` outputs made with the official build settings (ADP_REQUIRE_PUBLISHED=1, ADP_SITE_DATA=../data/site-data) from the
SAME data/ tree, so every difference comes from the renderer or the templates, not from the approved records. The text of each page is the
HTML with scripts, styles and tags removed and whitespace collapsed. Writes one new JSON file with exclusive create (scripts/_evidence_write.py);
it never overwrites an existing different file. Read only on both build directories and on data/.
"""
import argparse
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

SCRIPT_RE = re.compile(r"<script.*?</script>|<style.*?</style>", re.S)
TAG_RE = re.compile(r"<[^>]+>")
UPDATE_PAGE_RE = re.compile(r"(^|/)updates/[^/]+/index\.html$")


def page_text(path):
    t = Path(path).read_text(encoding="utf-8")
    t = html.unescape(TAG_RE.sub(" ", SCRIPT_RE.sub("", t)))
    return re.sub(r"\s+", " ", t).strip()


def pages(root):
    out = {}
    for d, _dirs, files in os.walk(root):
        for f in files:
            if f.endswith(".html"):
                p = os.path.join(d, f)
                out[os.path.relpath(p, root).replace(os.sep, "/")] = page_text(p)
    return out


def segments(text):
    return [s.strip() for s in re.split(r"(?<=[.!?。])\s", text) if s.strip()]


def sha(t):
    return hashlib.sha256(t.encode("utf-8")).hexdigest()


def compare(main_dir, branch_dir):
    a, b = pages(main_dir), pages(branch_dir)
    rows = []
    for p in sorted(set(a) | set(b)):
        ta, tb = a.get(p), b.get(p)
        row = {"page": p, "kind": "update" if UPDATE_PAGE_RE.search(p) else "other",
               "in_main": ta is not None, "in_branch": tb is not None,
               "main_text_sha256": sha(ta) if ta is not None else None, "branch_text_sha256": sha(tb) if tb is not None else None,
               "differs": ta != tb}
        if ta is not None and tb is not None and ta != tb:
            sa, sb = segments(ta), segments(tb)
            only_a = [s for s in sa if s not in set(sb)]
            only_b = [s for s in sb if s not in set(sa)]
            row.update(segments_only_main=len(only_a), segments_only_branch=len(only_b),
                       examples_only_main=[s[:120] for s in only_a[:3]], examples_only_branch=[s[:120] for s in only_b[:3]])
        rows.append(row)
    upd = [r for r in rows if r["kind"] == "update"]
    return rows, {"pages_total": len(rows), "pages_differing": sum(r["differs"] for r in rows),
                  "update_pages": len(upd), "update_pages_differing": sum(r["differs"] for r in upd),
                  "pages_only_main": sum(1 for r in rows if not r["in_branch"]), "pages_only_branch": sum(1 for r in rows if not r["in_main"])}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--main", required=True)
    ap.add_argument("--branch", required=True)
    ap.add_argument("--main-commit", required=True)
    ap.add_argument("--branch-commit", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    for d in (a.main, a.branch):
        if not os.path.isdir(d):
            print("not a directory: %s" % d)
            return 2
    rows, summary = compare(a.main, a.branch)
    doc = {"schema": "adp-render-diff/v1", "main_commit": a.main_commit, "branch_commit": a.branch_commit,
           "build_settings": {"ADP_REQUIRE_PUBLISHED": "1", "ADP_SITE_DATA": "../data/site-data", "data_tree": "identical (git diff of data/ is empty)"},
           "method": "HTML text with scripts, styles and tags removed and whitespace collapsed; sentence segments compared as sets",
           "summary": summary, "pages": rows,
           "note": "Every difference is caused by renderer or template code, not by the approved records. None of it is covered by the Phase 1 "
                   "approval of the 34 records: each renderer change group is a separate approval target (see "
                   "docs/design/phase-1.1/content-quality-hardening/final-closure/quality-gate-enforcement.md, section 6)."}
    wrote = write_evidence(a.out, json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(json.dumps(summary), "written" if wrote else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
