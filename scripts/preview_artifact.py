#!/usr/bin/env python3
"""Assemble and inspect the SYNTHETIC preview Pages artifact (stdlib only).

  preview_artifact.py assemble --site-out <built site dir> --out <artifact dir> [--base /agentic-dev-pulse/preview/]
  preview_artifact.py inspect  --artifact <artifact dir> [--base /agentic-dev-pulse/preview/]

Artifact layout: preview/ (the built site), index.html (noindex notice), robots.txt, 404.html, .nojekyll.
inspect exits 1 and prints one line per violation ("VIOLATION [rule] detail") unless every rule passes.
This is a safety net for a human reviewer. It is not access control.
"""
import argparse
import html
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

DEFAULT_BASE = "/agentic-dev-pulse/preview/"
SITE_ORIGIN = "https://nobu-13.github.io"
ROOT_FILES = {"index.html", "robots.txt", "404.html", ".nojekyll", "preview"}
ROOT_MARKER = "data-adp-preview-root"
BANNER = 'data-banner="pages-preview"'
MAX_BYTES = 20 * 1024 * 1024
# Hosts a human has accepted. Any other host found in the built output is a violation so a person sees it.
ALLOWED_HOSTS = frozenset({
    "github.com",  # github.com/nobu-13/agentic-dev-pulse and registry source links
    "docs.github.com",
    "example.invalid",
    "kiro.dev",
    "aws.amazon.com",
    "awslabs.github.io",
    "nobu-13.github.io",  # canonical / alternate links of this site
})
FORBIDDEN_EXT = {".env", ".pem", ".key", ".map", ".py", ".sh", ".yml", ".yaml", ".md"}
FORBIDDEN_PARTS = {"data", ".git", "node_modules", "analysis-output", "raw", "run"}
FORBIDDEN_SUBPATH = "docs/evidence"
SECRET_PATTERNS = [
    re.compile(p) for p in (
        r"ghp_", r"github_pat_", r"gho_", r"AKIA[0-9A-Z]{16}", r"BEGIN .*PRIVATE KEY", r"xox[bp]-", r"Bearer ",
    )
]
FORBIDDEN_TEXT = ["giscus.app", "HUMAN_APPROVED", '"published": true', '"published":true']
ABS_PATH = re.compile(r"(?<![\w.\-/])/(?:projects|home|tmp|Users)/")
BINARY_EXT = {".woff", ".woff2", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".avif"}
ATTR = re.compile(r"""\b(href|src)\s*=\s*("([^"]*)"|'([^']*)')""", re.I)
NOINDEX = re.compile(r"""<meta\s+name=["']robots["']\s+content=["'][^"']*noindex""", re.I)

ROOT_INDEX = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive">
<title>SYNTHETIC PREVIEW | Agentic Dev Pulse</title>
</head>
<body data-adp-preview-root>
<main>
<h1>SYNTHETIC PREVIEW</h1>
<p>This is a preview of an unofficial site built only from synthetic sample data. It is not published content.</p>
<p lang="ja">これは合成サンプルデータのみで作成した、非公式サイトのプレビューです。公開コンテンツではありません。</p>
<p><a href="{base}">Open the preview (English)</a> / <a href="{base}ja/" lang="ja">プレビューを開く(日本語)</a></p>
</main>
</body>
</html>
"""


def _norm_base(base):
    if not base.startswith("/") or not base.endswith("/"):
        raise SystemExit("--base must start and end with /")
    return base


def assemble(site_out, out, base):
    base = _norm_base(base)
    site_out, out = Path(site_out).resolve(), Path(out).resolve()
    if not (site_out / "index.html").is_file():
        raise SystemExit(f"site output not found: {site_out}/index.html")
    dest = out / "preview"
    if site_out != dest:
        if dest.exists():
            shutil.rmtree(dest)
        out.mkdir(parents=True, exist_ok=True)
        shutil.copytree(site_out, dest)
    root_dir = base.rsplit("/", 2)[0] + "/"  # parent of the preview path, e.g. /agentic-dev-pulse/
    (out / "index.html").write_text(ROOT_INDEX.replace("{base}", base), encoding="utf-8")
    (out / "robots.txt").write_text(
        "# SYNTHETIC preview. A request to crawlers, not access control.\nUser-agent: *\nDisallow: /\n", encoding="utf-8")
    if not (dest / "404.html").is_file():
        raise SystemExit("built site has no 404.html")
    shutil.copyfile(dest / "404.html", out / "404.html")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"assembled {out} (base {base}, repo root {root_dir})")


def _is_text(p):
    return p.suffix.lower() not in BINARY_EXT


def _resolve(art, base, page, ref):
    """Return None when the internal reference resolves inside the artifact, else a reason string. None-skip for non-internal."""
    ref = html.unescape(ref.strip())
    if not ref or ref.startswith(("#", "mailto:", "tel:", "data:", "javascript:")):
        return None
    u = urlsplit(ref)
    if u.scheme or u.netloc:
        if f"{u.scheme}://{u.netloc}" != SITE_ORIGIN:
            return None
        path = u.path
    else:
        path = u.path
        if not path.startswith("/"):
            rel = (page.parent / unquote(path)).resolve()
            try:
                rel.relative_to(art.resolve())
            except ValueError:
                return "escapes artifact"
            return None if _exists(rel, path.endswith("/")) else "missing"
    repo_root = base.rsplit("/", 2)[0] + "/"
    if not path.startswith(repo_root):
        return "outside site base"
    target = (art / unquote(path[len(repo_root):])).resolve()
    try:
        target.relative_to(art.resolve())
    except ValueError:
        return "escapes artifact"
    return None if _exists(target, path.endswith("/")) else "missing"


def _exists(target, trailing_slash):
    if target.is_dir():
        return (target / "index.html").is_file()
    return target.is_file() and not trailing_slash


def inspect(art, base):
    art = Path(art)
    base = _norm_base(base)
    v = []  # (rule, detail)
    if not art.is_dir():
        print(f"VIOLATION [artifact-missing] {art}")
        return 1
    files = sorted(p for p in art.rglob("*") if p.is_file())
    rel = lambda p: p.relative_to(art).as_posix()  # noqa: E731
    total = sum(p.stat().st_size for p in files)
    hosts = set()

    names = {p.name for p in art.iterdir()}
    if names != ROOT_FILES:
        v.append(("root-files", f"expected {sorted(ROOT_FILES)} got {sorted(names)}"))
    if not (art / "preview").is_dir():
        v.append(("root-files", "preview/ missing"))
    root_index = art / "index.html"
    if root_index.is_file():
        txt = root_index.read_text(encoding="utf-8", errors="replace")
        if ROOT_MARKER not in txt:
            v.append(("root-marker", f"index.html lacks {ROOT_MARKER}"))
        if not NOINDEX.search(txt):
            v.append(("noindex", "index.html lacks noindex robots meta"))
        if "SYNTHETIC PREVIEW" not in txt:
            v.append(("root-marker", "index.html does not state SYNTHETIC PREVIEW"))
    robots = art / "robots.txt"
    if robots.is_file() and "Disallow: /" not in robots.read_text(encoding="utf-8", errors="replace"):
        v.append(("root-files", "robots.txt lacks Disallow: /"))
    if (art / "404.html").is_file() and (art / "preview" / "404.html").is_file():
        if (art / "404.html").read_bytes() != (art / "preview" / "404.html").read_bytes():
            v.append(("root-files", "404.html differs from preview/404.html"))

    if total > MAX_BYTES:
        v.append(("size", f"{total} bytes exceeds {MAX_BYTES}"))

    for p in files:
        r = rel(p)
        parts = r.split("/")
        if re.fullmatch(r"sitemap.*\.xml", p.name):
            v.append(("sitemap", r))
        if p.suffix.lower() in FORBIDDEN_EXT or p.name in {".env"}:
            v.append(("forbidden-extension", r))
        if FORBIDDEN_SUBPATH in r:
            v.append(("forbidden-path", f"{r} contains {FORBIDDEN_SUBPATH}"))
        bad = [x for x in parts if x in FORBIDDEN_PARTS]
        if bad:
            v.append(("forbidden-path", f"{r} contains {bad[0]}"))
        if not _is_text(p):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                v.append(("secret-pattern", f"{r} matches {pat.pattern}"))
        for s in FORBIDDEN_TEXT:
            if s in text:
                v.append(("forbidden-text", f"{r} contains {s}"))
        if ABS_PATH.search(text):
            v.append(("absolute-path", r))
        if p.suffix.lower() == ".html":
            _check_html(art, base, p, r, text, hosts, v)

    for h in sorted(hosts):
        if h not in ALLOWED_HOSTS:
            v.append(("host-allowlist", f"host not in allowlist: {h}"))

    v = sorted(set(v))
    print(f"files: {len(files)}")
    print(f"bytes: {total}")
    print(f"hosts: {', '.join(sorted(hosts)) or '(none)'}")
    for rule, detail in v:
        print(f"VIOLATION [{rule}] {detail}")
    print("RESULT: " + ("FAIL" if v else "PASS"))
    return 1 if v else 0


def _check_html(art, base, p, r, text, hosts, v):
    if r.startswith("preview/"):
        if BANNER not in text:
            v.append(("banner", f"{r} lacks {BANNER}"))
        if not NOINDEX.search(text):
            v.append(("noindex", f"{r} lacks noindex robots meta"))
    for m in ATTR.finditer(text):
        ref = html.unescape(m.group(3) if m.group(3) is not None else m.group(4)).strip()
        u = urlsplit(ref)
        if u.scheme in ("http", "https") or ref.startswith("//"):
            if u.scheme != "https":
                v.append(("external-scheme", f"{r} non-https reference {ref}"))
            if u.hostname:
                hosts.add(u.hostname)
        if not r.startswith("preview/"):
            continue
        why = _resolve(art, base, p, ref)
        if why:
            v.append(("internal-link", f"{r} -> {ref} ({why})"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("assemble")
    a.add_argument("--site-out", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--base", default=DEFAULT_BASE)
    i = sub.add_parser("inspect")
    i.add_argument("--artifact", required=True)
    i.add_argument("--base", default=DEFAULT_BASE)
    args = ap.parse_args(argv)
    if args.cmd == "assemble":
        assemble(args.site_out, args.out, args.base)
        return 0
    return inspect(args.artifact, args.base)


if __name__ == "__main__":
    sys.exit(main())
