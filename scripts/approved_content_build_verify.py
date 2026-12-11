#!/usr/bin/env python3
"""Approved content registration WP5: production-equivalent local build and checks of its output (one-off).

Builds the site twice with the environment of `.github/workflows/deploy-pages.yml` (ADP_BASE, ADP_SITE_URL, ADP_REQUIRE_PUBLISHED=1,
ADP_SITE_DATA=../data/site-data) into site/dist-test/ (git-ignored, never uploaded):
  prod-fake-id  with the fake measurement ID G-FAKETEST01 (analytics armed, consent-gated)
  prod-no-id    without a measurement ID (analytics off)
Any real measurement ID from the shell is removed from the environment first. Nothing is deployed and no network request is
made by the checks (the static HTML is read from disk). Output: production-build-results.json in the evidence directory.
Usage: python3 scripts/approved_content_build_verify.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
from html import unescape

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SITE = os.path.join(ROOT, "site")
EVD = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration")
BASE = "/agentic-dev-pulse/"
ORIGIN = "https://nobu-13.github.io"
FAKE_ID = "G-FAKETEST01"
REPO = "awslabs/aidlc-workflows"
GOOGLE = ("googletagmanager.com", "google-analytics.com", "gtag/js")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def build(name, ga_id):
    out = os.path.join(SITE, "dist-test", name)
    shutil.rmtree(out, ignore_errors=True)
    env = {k: v for k, v in os.environ.items() if k not in ("PUBLIC_GA_MEASUREMENT_ID", "ADP_PREVIEW_DEPLOY", "ADP_STRICT")}
    env.update(ASTRO_TELEMETRY_DISABLED="1", HOME=os.environ.get("TMPDIR", "/tmp"), ADP_BASE=BASE, ADP_SITE_URL=ORIGIN,
               ADP_REQUIRE_PUBLISHED="1", ADP_SITE_DATA="../data/site-data", ADP_OUT_DIR=out)
    if ga_id:
        env["PUBLIC_GA_MEASUREMENT_ID"] = ga_id
    p = subprocess.run(["npm", "run", "build"], cwd=SITE, env=env, capture_output=True, text=True)
    return out, p.returncode, (p.stdout + p.stderr)[-2000:]


def pages(out):
    res = {}
    for b, _, fs in os.walk(out):
        for f in fs:
            if f.endswith(".html"):
                p = os.path.join(b, f)
                res["/" + os.path.relpath(p, out).replace(os.sep, "/")] = open(p, encoding="utf-8").read()
    return res


def refs(html):
    return [unescape(m) for m in re.findall(r'\s(?:href|src)="([^"]*)"', html)]


def resolve(out, ref):
    if ref.startswith(ORIGIN):
        ref = ref[len(ORIGIN):] or "/"
    if re.match(r"^[a-z][a-z0-9+.-]*:", ref, re.I) or ref.startswith("//") or ref.startswith("#") or not ref:
        return None
    clean = ref.split("#")[0].split("?")[0]
    if not clean.startswith(BASE.rstrip("/")):
        return False
    rel = clean[len(BASE.rstrip("/")):].lstrip("/")
    if rel == "" or rel.endswith("/"):
        rel += "index.html"
    p = os.path.join(out, rel)
    return os.path.isfile(p) or os.path.isfile(p + ".html") or os.path.isfile(os.path.join(p, "index.html"))


def check(out, armed):
    pg = pages(out)
    idx = rj(os.path.join(ROOT, "data/site-data/index.json"))
    items = idx["items"]
    r = {}
    missing = [i["update_id"] for i in items for lang in ("", "ja/")
               if "/%supdates/%s/index.html" % (lang, i["update_id"]) not in pg]
    r["detail_pages_en_ja"] = {"expected": 2 * len(items), "missing": missing, "ok": not missing}
    langs = {p: (re.search(r'<html lang="([a-z]+)"', h) or [None, None])[1] for p, h in pg.items()}
    bad_lang = [p for p, l in langs.items() if l != ("ja" if p.startswith("/ja/") else "en")]
    r["html_lang"] = {"bad": bad_lang, "ok": not bad_lang}
    banners = sorted({p for p, h in pg.items() if "data-banner=" in h})
    r["no_preview_banner"] = {"pages_with_banner": banners, "ok": not banners}
    # Tag-only: reader link is the fixed commit of the tag, the identifier releases/tag URL is never a link
    tag_bad = []
    for i in items:
        if i.get("release_classification") == "TAG_ONLY" and i.get("record_kind") != "METADATA_ONLY":
            sha = i["reader_source"]["commit_sha"]
            for lang, txt in (("", "no GitHub Release exists"), ("ja/", "GitHub Release はありません")):
                h = pg["/%supdates/%s/index.html" % (lang, i["update_id"])]
                hrefs = refs(h)
                if "https://github.com/%s/commit/%s" % (REPO, sha) not in hrefs:
                    tag_bad.append((i["update_id"], lang, "commit link missing"))
                if any("/releases/tag/" in x for x in hrefs):
                    tag_bad.append((i["update_id"], lang, "releases/tag link present"))
                if txt not in h:
                    tag_bad.append((i["update_id"], lang, "wording missing"))
    r["tag_only"] = {"count": sum(1 for i in items if i.get("release_classification") == "TAG_ONLY" and i.get("record_kind") != "METADATA_ONLY"),
                     "problems": tag_bad, "ok": not tag_bad}
    mo_bad = []
    for i in items:
        if i.get("record_kind") == "METADATA_ONLY":
            for lang, txt in (("", "No analysis."), ("ja/", "分析なし。")):
                h = pg["/%supdates/%s/index.html" % (lang, i["update_id"])]
                if txt not in h:
                    mo_bad.append((i["update_id"], lang))
                if i["source_url"] not in refs(h):
                    mo_bad.append((i["update_id"], lang, "official source link missing"))
    r["metadata_only"] = {"count": sum(1 for i in items if i.get("record_kind") == "METADATA_ONLY"), "problems": mo_bad, "ok": not mo_bad}
    ev_bad = []
    for i in items:
        if i.get("record_kind") == "METADATA_ONLY":
            continue
        d = rj(os.path.join(ROOT, "data/site-data/updates", i["update_id"] + ".json"))
        urls = {e["url"] for e in d["record"]["evidence_references"] if e.get("url")}
        for lang in ("", "ja/"):
            h = pg["/%supdates/%s/index.html" % (lang, i["update_id"])]
            got = set(refs(h))
            if not urls or not urls <= got:
                ev_bad.append((i["update_id"], lang, len(urls - got)))
    r["evidence_links"] = {"analyzed_pages_checked": 2 * sum(1 for i in items if i.get("record_kind") != "METADATA_ONLY"), "problems": ev_bad, "ok": not ev_bad}
    lst = {lang: pg["/%supdates/index.html" % lang] for lang in ("", "ja/")}
    r["search_filter_pages"] = {
        lang or "en": {"cards": len(re.findall(r"data-update-id=", h)), "search_input": 'id="f-search"' in h,
                       "filters": sorted(set(re.findall(r'<select name="([a-z]+)"', h))), "pager": 'class="pager"' in h}
        for lang, h in lst.items()}
    r["search_filter_pages"]["ok"] = all(v["cards"] == len(items) and v["search_input"] and v["pager"] for k, v in r["search_filter_pages"].items() if k != "ok")
    r["search_filter_pages"]["note"] = "static markup only; client-side filtering and paging behaviour need a real browser (browser-acceptance.md)"
    pv = {lang or "en": pg["/%sprivacy/index.html" % lang] for lang in ("", "ja/")}
    r["privacy"] = {k: {"mentions_google_analytics": "Google Analytics" in h, "settings_control": "data-adp-consent" in h or "adp-consent" in h}
                    for k, h in pv.items()}
    canon_bad = []
    for p, h in pg.items():
        m = re.search(r'<link rel="canonical" href="([^"]+)"', h)
        want = ORIGIN + BASE.rstrip("/") + (p[: -len("index.html")] if p.endswith("/index.html") else p)
        if p == "/404.html":
            continue
        if not m or m.group(1) != want:
            canon_bad.append((p, m.group(1) if m else None))
    r["canonical"] = {"pages": len(pg) - 1, "problems": canon_bad, "ok": not canon_bad}
    broken = sorted({(p, x) for p, h in pg.items() for x in refs(h) if resolve(out, x) is False})
    r["internal_links"] = {"broken": [list(b) for b in broken[:50]], "count_broken": len(broken), "ok": not broken}
    r["sitemap"] = {"present": any(f.startswith("sitemap") for f in os.listdir(out)),
                    "note": "the site has no sitemap integration (no sitemap in astro.config.mjs or package.json); not added in this task"}
    google = sorted({p for p, h in pg.items() if any(g in h for g in GOOGLE)})
    bundle = os.path.join(out, "adp-analytics.js")
    all_text = "".join(open(os.path.join(b, f), encoding="utf-8", errors="replace").read() for b, _, fs in os.walk(out) for f in fs
                       if f.endswith((".html", ".js", ".css", ".json", ".xml", ".txt")))
    r["analytics"] = {
        "armed_expected": armed, "bundle_present": os.path.isfile(bundle),
        "consent_bar_pages": sum(1 for h in pg.values() if "data-adp-consent" in h), "pages": len(pg),
        "google_url_in_static_html": google,
        "fake_id_in_output": FAKE_ID in all_text, "only_fake_or_no_id": not re.search(r"G-(?!FAKETEST01)[A-Z0-9]{6,}", all_text),
    }
    a = r["analytics"]
    a["ok"] = (not google and a["only_fake_or_no_id"] and (a["bundle_present"] and a["consent_bar_pages"] > 0 and a["fake_id_in_output"]
                                                            if armed else not a["bundle_present"] and a["consent_bar_pages"] == 0 and not a["fake_id_in_output"]))
    r["pages_total"] = len(pg)
    return r


def main():
    pc = subprocess.run([sys.executable, "-m", "adp.cli", "publish-check"], cwd=ROOT, capture_output=True, text=True,
                        env=dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src")))
    res = {"schema": "adp-production-build-results/v1", "publish_check": {"exit": pc.returncode, "out": pc.stdout.strip()},
           "environment": {"ADP_BASE": BASE, "ADP_SITE_URL": ORIGIN, "ADP_REQUIRE_PUBLISHED": "1", "ADP_SITE_DATA": "../data/site-data",
                           "PUBLIC_GA_MEASUREMENT_ID": {"prod-fake-id": FAKE_ID, "prod-no-id": "unset"}},
           "builds": {}}
    for name, gid in (("prod-fake-id", FAKE_ID), ("prod-no-id", None)):
        out, code, log = build(name, gid)
        entry = {"exit": code, "log_tail": log[-600:]}
        if code == 0:
            entry["checks"] = check(out, armed=bool(gid))
        res["builds"][name] = entry
    with open(os.path.join(EVD, "production-build-results.json"), "w", encoding="utf-8") as f:
        f.write(json.dumps(res, indent=2, ensure_ascii=False, sort_keys=True) + "\n")
    for name, e in res["builds"].items():
        print(name, "exit", e["exit"])
        for k, v in (e.get("checks") or {}).items():
            if isinstance(v, dict) and "ok" in v:
                print("  ", k, v["ok"])
            elif k in ("sitemap", "privacy"):
                print("  ", k, json.dumps(v, ensure_ascii=False)[:200])
    return 0


if __name__ == "__main__":
    sys.exit(main())
