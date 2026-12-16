#!/usr/bin/env python3
"""Check an official build (ADP_REQUIRE_PUBLISHED=1, ADP_SITE_DATA=../data/site-data) page by page. Read only, prints JSON to stdout.

Usage: python3 scripts/phase1_1_official_build_pages.py DIST_DIR [--base /agentic-dev-pulse/]
DIST_DIR is served by a local HTTP server below --base. For every approved record in data/site-data/updates the EN page
(BASE updates/ID/) and the JA page (BASE ja/updates/ID/) must answer 200, contain the record's approved title or version and
carry body text in <main>. Text that exists only in an unapproved candidate (docs/evidence/phase-1.1/content-quality-hardening/
candidates/*/record.candidate.json) must not appear anywhere in the build. Exit 1 on any failure.
"""
import functools
import html
import http.server
import json
import re
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "site-data" / "updates"
CAND = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening" / "candidates"
MIN_BODY_CHARS = 200


def texts(obj, lang=None):
    """All strings below obj; with lang, only {en, ja} leaves of that language plus plain strings."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        if lang and set(obj) == {"en", "ja"}:
            if isinstance(obj[lang], str):
                yield obj[lang]
            return
        for v in obj.values():
            yield from texts(v, lang)
    elif isinstance(obj, list):
        for v in obj:
            yield from texts(v, lang)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def main_text(page):
    m = re.search(r"<main\b[^>]*>(.*?)</main>", page, re.S)
    body = m.group(1) if m else ""
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.S)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", body)))


def serve(dist, base):
    root = Path(dist).resolve()

    class H(http.server.SimpleHTTPRequestHandler):
        def translate_path(self, path):
            path = path.split("?", 1)[0]
            if not path.startswith(base):
                return str(root / "__outside_base__")
            return super().translate_path("/" + path[len(base):])

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, ""


def main(argv):
    if not argv:
        sys.exit(__doc__)
    dist = Path(argv[0])
    base = argv[argv.index("--base") + 1] if "--base" in argv else "/"
    srv = serve(dist, base)
    origin = "http://127.0.0.1:%d%s" % (srv.server_address[1], base)
    rows, fails = [], []
    all_html = norm(html.unescape(" ".join(p.read_text(encoding="utf-8") for p in sorted(dist.rglob("*.html")))))
    for f in sorted(DATA.glob("*.json")):
        rec_doc = json.loads(f.read_text(encoding="utf-8"))
        uid = f.stem
        rec = rec_doc.get("record") or rec_doc.get("metadata_only_record")
        for lang, path in (("en", "updates/%s/" % uid), ("ja", "ja/updates/%s/" % uid)):
            status, page = get(origin + path)
            body = main_text(page)
            title = rec.get("title", {}).get(lang) if isinstance(rec.get("title"), dict) else None
            marker = norm(title) if title else rec["version"]
            row = {"update_id": uid, "lang": lang, "url": base + path, "status": status, "main_chars": len(body),
                   "marker": marker[:80], "marker_found": marker in body}
            if status != 200 or len(body) < MIN_BODY_CHARS or marker not in body:
                fails.append(row)
            rows.append(row)
    leaked = []
    for c in sorted(CAND.glob("*/record.candidate.json")):
        uid = c.parent.name
        # a candidate sentence that is part of a longer approved string is approved text, so compare against the joined text
        approved = "\n".join(norm(t) for t in texts(json.loads((DATA / (uid + ".json")).read_text(encoding="utf-8"))))
        for t in texts(json.loads(c.read_text(encoding="utf-8"))):
            t = norm(t)
            if len(t) >= 40 and t not in approved and t in all_html:
                leaked.append({"update_id": uid, "text": t[:120]})
    srv.shutdown()
    html_pages = sorted(p.relative_to(dist).as_posix() for p in dist.rglob("*.html"))
    out = {"dist_html_pages": len(html_pages), "approved_records": len(list(DATA.glob("*.json"))), "page_checks": len(rows),
           "page_failures": fails, "candidate_only_text_in_build": leaked, "pages": html_pages, "checks": rows}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 1 if fails or leaked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
