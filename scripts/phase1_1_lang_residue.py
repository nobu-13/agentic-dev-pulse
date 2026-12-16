#!/usr/bin/env python3
"""Count English prose in Japanese output (read only). Usage: python3 scripts/phase1_1_lang_residue.py [--json] [--dist site/dist/ja]

Scans (1) the approved site data for {en, ja} pairs and (2) the rendered JA pages when a build exists. Prints counts by root cause and field.
"""
import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from adp import lang_residue as L  # noqa: E402


def collect(root=ROOT, dist=None):
    hits, docs = [], []
    for f in sorted(glob.glob(str(root / "data/site-data/updates/*.json"))) + [str(root / "data/site-data/index.json")]:
        p = Path(f)
        if p.exists():
            doc = json.loads(p.read_text(encoding="utf-8"))
            docs.append(doc)
            hits += L.scan_localized(doc, "data/site-data/" + p.name)
    d = Path(dist) if dist else root / "site/dist/ja"
    if d.is_dir():
        pages = {str(p.relative_to(d)): p.read_text(encoding="utf-8") for p in d.rglob("*.html")}
        hits += L.scan_html_pages(pages, L.data_string_origins(docs))
    return hits


def main(argv):
    dist = argv[argv.index("--dist") + 1] if "--dist" in argv else None
    hits = collect(dist=dist)
    s = L.summarize(hits)
    if "--json" in argv:
        print(json.dumps({"summary": s, "hits": hits}, ensure_ascii=False, indent=1))
    else:
        print("unmarked English prose", s["total"], "| marked English fallback (lang=en, labelled)", s["marked_english_fallback"])
        for k, v in s["by_root_cause"].items():
            print("  %-32s %d" % (k, v))
        for k, v in s["by_field"].items():
            print("  %-60s %d" % (k, v))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
