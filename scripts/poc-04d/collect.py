#!/usr/bin/env python3
"""Deterministic source collector (POC-04D). Standard library only, no LLM.

Fetches two fixed official sources, extracts structured fields from the HTML
elements / GitHub Releases JSON, and writes them to a private run directory
outside the repository. Fields that cannot be read are left null, never guessed.
External content is stored as data and never executed or interpreted.

Exit codes: 0 all sources collected, 1 collection failure, 2 usage error.
"""
import argparse
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adp_common as C  # noqa: E402

COLLECTOR_VERSION = "poc-04d-1"
UA = "agentic-dev-pulse-collector/" + COLLECTOR_VERSION
TARGETS = [
    {"kind": "kiro_changelog", "url": "https://kiro.dev/changelog/cli/3-8-1/"},
    {"kind": "github_release", "repo": "awslabs/aidlc-workflows", "tag": "v2.11.6-preview.20261206.1",
     "api_base": "https://api.github.com"},
]


# Sibling of the repository (outside any git work tree). /tmp and /dev/shm are wiped
# between commands in the Cloud Session sandbox and /projects is otherwise read-only.
DEFAULT_RUN_ROOT = os.path.join(os.path.dirname(os.path.abspath(os.path.join(C.HERE, "..", ".."))), ".adp-private-runs")


class CollectError(Exception):
    def __init__(self, kind, message, **extra):
        super().__init__("%s: %s" % (kind, message))
        self.kind = kind
        self.message = message
        self.extra = extra


# ---------------------------------------------------------------- HTTP

def http_get(url, timeout=20.0, max_bytes=5_000_000, accept=None):
    headers = {"User-Agent": UA}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise CollectError("invalid_response", "body exceeds %d bytes" % max_bytes)
            return {
                "status": r.status,
                "final_url": r.geturl(),
                "etag": r.headers.get("ETag"),
                "last_modified": r.headers.get("Last-Modified"),
                "content_type": r.headers.get("Content-Type"),
                "charset": r.headers.get_content_charset(),
                "body": body,
            }
    except urllib.error.HTTPError as e:
        raise CollectError("http_error", "HTTP %d for %s" % (e.code, url), status=e.code)
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)) or "timed out" in str(e.reason):
            raise CollectError("timeout", "timed out: %s" % url)
        raise CollectError("network_error", "%s: %s" % (url, e.reason))
    except (socket.timeout, TimeoutError):
        raise CollectError("timeout", "timed out: %s" % url)
    except OSError as e:
        raise CollectError("network_error", "%s: %s" % (url, e))
    except Exception as e:  # http.client errors (bad status line etc.)
        if isinstance(e, CollectError):
            raise
        raise CollectError("invalid_response", "%s: %s" % (url, e))


def decode(resp):
    try:
        return resp["body"].decode(resp["charset"] or "utf-8")
    except (UnicodeDecodeError, LookupError):
        raise CollectError("invalid_response", "body is not decodable text")


# ---------------------------------------------------------------- dates

def parse_date(text):
    """Return a date_info dict or None. Never invents a time of day."""
    if not text:
        return None
    t = text.strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t):
        try:
            datetime.strptime(t, "%Y-%m-%d")
            return {"value": t, "precision": "day"}
        except ValueError:
            return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T[0-9:.]+(Z|[+-]\d{2}:?\d{2})", t):
        try:
            dt = datetime.fromisoformat(t.replace("Z", "+00:00"))
            return {"value": dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "precision": "second"}
        except ValueError:
            return None
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return {"value": datetime.strptime(t, fmt).strftime("%Y-%m-%d"), "precision": "day"}
        except ValueError:
            pass
    return None


# ---------------------------------------------------------------- Kiro changelog HTML

BLOCK_TAGS = {"p", "li", "ul", "ol", "br", "h2", "h3", "h4", "pre", "div", "tr"}
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:[-.][0-9A-Za-z.]+)?$")


class _KiroParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.canonical = None
        self.og_title = None
        self.categories = None
        self.article_depth = 0
        self.seen_article = False
        self.div_depth = 0
        self.body_marker = None
        self.body_parts = []
        self.in_time = False
        self.time_parts, self.time_attr = [], None
        self.in_h1 = False
        self.h1_parts = []
        self.h1_done = False
        self.in_span = False
        self.span_parts = []
        self.badges = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag in ("script", "style"):
            self.skip += 1
        if tag == "link" and "canonical" in a.get("rel", "").split():
            self.canonical = a.get("href") or None
        if tag == "meta" and a.get("property") == "og:title":
            self.og_title = a.get("content")
        if tag == "span" and "data-page-context" in a:
            self.categories = a.get("data-content-categories")
        if tag == "article":
            self.article_depth += 1
            self.seen_article = True
        if not self.article_depth:
            return
        if tag == "div":
            self.div_depth += 1
            if self.body_marker is None and "changelog" in a.get("class", "").split():
                self.body_marker = self.div_depth
        in_body = self.body_marker is not None
        if tag == "time" and not in_body and not self.time_parts:
            self.in_time, self.time_attr = True, a.get("datetime") or None
        if tag == "h1" and not self.h1_done and not in_body:
            self.in_h1 = True
        if tag == "span" and not in_body and "hidden" not in a and not self.in_h1:
            self.in_span, self.span_parts = True, []
        if in_body and tag in BLOCK_TAGS:
            self.body_parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1
        if not self.article_depth:
            return
        if tag == "article":
            self.article_depth -= 1
        if tag == "time":
            self.in_time = False
        if tag == "h1" and self.in_h1:
            self.in_h1, self.h1_done = False, True
        if tag == "span" and self.in_span:
            self.in_span = False
            text = "".join(self.span_parts).strip()
            if text:
                self.badges.append(text)
        if tag == "div":
            if self.body_marker is not None and self.div_depth == self.body_marker:
                self.body_marker = -1  # closed; keep first body only
            self.div_depth -= 1
        if self.body_marker is not None and self.body_marker > 0 and tag in BLOCK_TAGS:
            self.body_parts.append("\n")

    def handle_data(self, data):
        if self.skip or not self.article_depth:
            return
        if self.in_time:
            self.time_parts.append(data)
        elif self.in_h1:
            self.h1_parts.append(data)
        elif self.in_span:
            self.span_parts.append(data)
        if self.body_marker is not None and self.body_marker > 0:
            self.body_parts.append(data)


def _normalize_text(parts):
    text = "".join(parts).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in text.split("\n")]
    out, blank = [], False
    for ln in lines:
        if ln:
            out.append(ln)
            blank = False
        elif not blank and out:
            out.append("")
            blank = True
    return "\n".join(out).strip()


# Some pages render collapsed sections (accordions) on the client: the HTML has empty hidden regions and the
# section content exists only in the embedded Next.js flight payload (self.__next_f.push([1,"..."])).
# The payload is data: it is only parsed as JSON and walked, never executed.
_RSC_PUSH_RE = re.compile(r"self\.__next_f\.push\((\[.*?\])\)\s*</script>", re.S)
_RSC_ROW_RE = re.compile(r"^([0-9a-f]+):([\[{\"].*)$")
_RSC_REF_RE = re.compile(r"^\$L([0-9a-f]+)$")
_RSC_BLOCK = {"p", "li", "ul", "ol", "br", "h1", "h2", "h3", "h4", "h5", "pre", "div", "tr", "blockquote"}
_RSC_MAX_DEPTH = 100


def _rsc_rows(html):
    chunks = []
    for m in _RSC_PUSH_RE.finditer(html):
        try:
            arr = json.loads(m.group(1))
        except ValueError:
            continue
        if isinstance(arr, list) and len(arr) == 2 and arr[0] == 1 and isinstance(arr[1], str):
            chunks.append(arr[1])
    rows = {}
    for line in "".join(chunks).split("\n"):
        m = _RSC_ROW_RE.match(line)
        if not m:
            continue
        try:
            rows[m.group(1)] = json.loads(m.group(2))
        except ValueError:
            continue
    return rows


def _rsc_is_element(node):
    return isinstance(node, list) and len(node) == 4 and node[0] == "$" and isinstance(node[1], str) and isinstance(node[3], dict)


def _rsc_find_body(node, depth=0):
    """First element that is a div whose class list contains 'changelog' (same rule as the DOM parser)."""
    if depth > _RSC_MAX_DEPTH:
        return None
    if _rsc_is_element(node):
        props = node[3]
        if node[1] == "div" and "changelog" in str(props.get("className", "")).split():
            return node
        return _rsc_find_body(props.get("children"), depth + 1)
    if isinstance(node, list):
        for x in node:
            found = _rsc_find_body(x, depth + 1)
            if found is not None:
                return found
    return None


def _rsc_render(node, rows, parts, active, depth=0):
    if depth > _RSC_MAX_DEPTH:
        return
    if isinstance(node, str):
        m = _RSC_REF_RE.match(node)
        if m:
            rid = m.group(1)
            if rid in rows and rid not in active:
                active.add(rid)
                _rsc_render(rows[rid], rows, parts, active, depth + 1)
                active.discard(rid)
        elif not node.startswith("$"):
            parts.append(node)
        return
    if _rsc_is_element(node):
        tag, props = node[1], node[3]
        if tag in ("script", "style"):
            return
        block = tag in _RSC_BLOCK
        if tag.startswith("$") and isinstance(props.get("title"), str):
            parts.extend(["\n", props["title"], "\n"])  # collapsible section: its title is the section heading
            block = True
        if block:
            parts.append("\n")
        if tag == "li":
            parts.append("- ")
        _rsc_render(props.get("children"), rows, parts, active, depth + 1)
        if block:
            parts.append("\n")
        return
    if isinstance(node, list):
        for x in node:
            _rsc_render(x, rows, parts, active, depth + 1)


def _rsc_changelog_text(html):
    """Body text of the changelog article from the embedded payload, or None when it is absent or unusable."""
    rows = _rsc_rows(html)
    for row in rows.values():
        body = _rsc_find_body(row)
        if body is not None:
            parts = []
            _rsc_render(body[3].get("children"), rows, parts, set())
            return _normalize_text(parts) or None
    return None


def _empty_collapsed_regions(html):
    """Count hidden, empty role=region containers: content that a server-rendered DOM walk cannot see."""
    n = 0
    for m in re.finditer(r"<div\b([^>]*)></div>", html):
        attrs = m.group(1)
        if 'role="region"' in attrs and re.search(r"\shidden(?:=|\s|$)", attrs):
            n += 1
    return n


def parse_kiro_changelog(html, registry):
    """Extract structured fields from a Kiro changelog page. Raises CollectError."""
    p = _KiroParser()
    try:
        p.feed(html)
        p.close()
    except Exception as e:
        raise CollectError("invalid_response", "HTML could not be parsed: %s" % e)
    if not p.seen_article:
        raise CollectError("missing_required_element", "no <article> element")
    title = " ".join("".join(p.h1_parts).split())
    if not title:
        raise CollectError("missing_required_element", "no <h1> title inside <article>")
    text = _normalize_text(p.body_parts)
    if not text:
        raise CollectError("missing_required_element", "no changelog body (div.changelog) text")
    warnings = []
    empty_regions = _empty_collapsed_regions(html)
    rsc_text = _rsc_changelog_text(html) if empty_regions else None
    if rsc_text:
        # Use the payload body only if every line of the DOM body is contained in it (consistency check).
        flat = " ".join(rsc_text.split())
        if all(" ".join(ln.split()) in flat for ln in text.split("\n") if ln.strip()):
            text = rsc_text
            warnings.append("body_from_embedded_payload")
        else:
            warnings.append("embedded_payload_differs_from_dom")
            rsc_text = None
    if empty_regions and not rsc_text:
        warnings.append("collapsed_sections_without_content:%d" % empty_regions)
    published = None
    raw_time = " ".join("".join(p.time_parts).split())
    if p.time_attr:
        published = parse_date(p.time_attr)
        if published:
            published["source"] = "html:article>time[datetime]"
    if published is None and raw_time:
        published = parse_date(raw_time)
        if published:
            published["source"] = "html:article>time(text)"
        else:
            warnings.append("published_date_unparsed:%r" % raw_time[:40])
    if published is None and not raw_time and not p.time_attr:
        warnings.append("published_date_missing")
    if p.og_title and p.og_title.strip() != title:
        warnings.append("title_differs_from_og_title")
    badge = next((b for b in p.badges if SEMVER_RE.match(b)), None)
    allowed = registry["products"]["Kiro"]["categories"]
    primary, related, unknown_cats = None, [], []
    for raw in [c.strip() for c in (p.categories or "").split(",") if c.strip()]:
        canon = next((c for c in allowed if c.lower() == raw.lower()), None)
        if canon is None:
            unknown_cats.append(raw)
        elif primary is None:
            primary = canon
        elif canon != primary and canon not in related:
            related.append(canon)
    if not p.categories:
        warnings.append("category_missing")
    for c in unknown_cats:
        warnings.append("category_not_in_registry:%s" % c)
    return {
        "title": title, "text": text, "published_date": published, "version_badge": badge,
        "canonical_url": p.canonical, "primary_category": primary, "related_categories": related,
        "warnings": warnings,
    }


def collect_kiro_changelog(url, registry, timeout=20.0, retrieved_at=None):
    resp = http_get(url, timeout=timeout, accept="text/html")
    html = decode(resp)
    parsed = parse_kiro_changelog(html, registry)
    path = urllib.parse.urlparse(url).path
    m = re.search(r"/changelog/((?:[a-z0-9-]+/)*?)(\d+(?:-\d+)+)/?$", path)
    key_m = re.search(r"/changelog/(.+?)/?$", path)
    if not key_m:
        raise CollectError("unsupported_url", "path has no /changelog/ segment: %s" % path)
    version = m.group(2).replace("-", ".") if m else None
    if parsed["version_badge"] and version and parsed["version_badge"] != version:
        raise CollectError("version_mismatch", "page badge %s != URL %s" % (parsed["version_badge"], version))
    version = version or parsed["version_badge"]
    uid = C.make_update_id("Kiro", "changelog_page", key_m.group(1).replace("/", "-"), registry)
    src = {
        "update_id": uid, "product": "Kiro", "source_type": "changelog_page",
        "source_url": url, "title": parsed["title"], "version": version,
        "primary_category": parsed["primary_category"], "related_categories": parsed["related_categories"],
        "published_date": parsed["published_date"],
        "updated_date": None,  # the page exposes no article update date
        "release_status": "unknown",  # page states no release status; "(Preview)" in a title is feature-level
        "release_status_basis": "not_stated_on_page",
        "related_prs": [], "source_commit": None, "canonical_url": parsed["canonical_url"],
        "warnings": parsed["warnings"], "text": parsed["text"],
        "source_metadata": {"canonical_url": parsed["canonical_url"], "etag": resp["etag"],
                            "last_modified": resp["last_modified"], "related_prs": [], "source_commit": None},
    }
    return src, resp


# ---------------------------------------------------------------- GitHub release JSON

def collect_github_release(repo, tag, registry, api_base="https://api.github.com", timeout=20.0):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or not re.fullmatch(r"[\w.+-]+", tag):
        raise CollectError("unsupported_url", "bad repo/tag")
    url = "%s/repos/%s/releases/tags/%s" % (api_base.rstrip("/"), repo, urllib.parse.quote(tag))
    resp = http_get(url, timeout=timeout, accept="application/vnd.github+json")
    try:
        d = json.loads(decode(resp))
    except json.JSONDecodeError as e:
        raise CollectError("invalid_response", "release JSON invalid: %s" % e)
    if not isinstance(d, dict):
        raise CollectError("invalid_response", "release JSON is not an object")
    for k, t in (("tag_name", str), ("html_url", str), ("published_at", str), ("body", (str, type(None))),
                 ("prerelease", bool), ("draft", bool)):
        if not isinstance(d.get(k), t):
            raise CollectError("invalid_response", "release field %s missing or wrong type" % k)
    if d["tag_name"] != tag:
        raise CollectError("invalid_response", "tag mismatch: %s != %s" % (d["tag_name"], tag))
    if d["draft"]:
        raise CollectError("invalid_response", "release is a draft")
    pub = parse_date(d["published_at"])
    if pub is None:
        raise CollectError("invalid_response", "published_at not parseable")
    pub["source"] = "api:published_at"
    upd = parse_date(d["updated_at"]) if isinstance(d.get("updated_at"), str) else None
    if upd:
        upd["source"] = "api:updated_at"
    body = d["body"] or ""
    prs = []
    for n in re.findall(r"(?<![\w&])#(\d{1,7})\b", body):
        if n not in prs:
            prs.append(n)
    cm = re.search(r"Source commit:\s*[\w./-]+@([0-9a-f]{40})\b", body)
    commit = cm.group(1) if cm else None
    warnings = [] if commit else ["source_commit_not_found_in_body"]
    uid = C.make_update_id("AI-DLC", "github_release", tag, registry)
    src = {
        "update_id": uid, "product": "AI-DLC", "source_type": "github_release",
        "source_url": d["html_url"], "title": d.get("name") or tag, "version": tag[1:] if tag.startswith("v") else tag,
        "primary_category": None, "related_categories": [],
        "published_date": pub, "updated_date": upd,
        "release_status": "prerelease" if d["prerelease"] else "stable",
        "release_status_basis": "api:prerelease=%s" % str(d["prerelease"]).lower(),
        "related_prs": prs, "source_commit": commit, "canonical_url": d["html_url"],
        "warnings": warnings, "text": body,
        "source_metadata": {"canonical_url": d["html_url"], "etag": resp["etag"],
                            "last_modified": resp["last_modified"], "related_prs": prs, "source_commit": commit,
                            "api_url": url, "target_commitish": d.get("target_commitish"),
                            "created_at": d.get("created_at")},
    }
    return src, resp


# ---------------------------------------------------------------- run orchestration

def _finish(src, resp, run_id, now):
    src.update({
        "schema": "adp-source/v1", "run_id": run_id, "retrieved_at": C.iso(now),
        "content_sha256": C.sha256_text(src["text"]),
        "http": {"status": resp["status"], "final_url": resp["final_url"], "content_type": resp["content_type"],
                 "etag": resp["etag"], "last_modified": resp["last_modified"],
                 "raw_sha256": C.sha256_bytes(resp["body"]), "raw_bytes": len(resp["body"])},
    })
    return src


def collect_run(run_root, run_id, targets, timeout=20.0, public_out=None, registry=None, log=print):
    if not C.RUN_ID_RE.match(run_id):
        raise ValueError("invalid run_id: %r" % run_id)
    registry = registry or C.load_registry()
    C.ensure_outside_repo(run_root)
    os.makedirs(run_root, mode=0o700, exist_ok=True)
    run_dir = os.path.join(run_root, run_id)
    os.mkdir(run_dir, 0o700)  # fails if the run id already exists: no silent reuse
    os.mkdir(os.path.join(run_dir, "raw"), 0o700)
    created = C.utc_now()
    entries, failures, summaries = [], [], []
    for t in targets:
        label = t.get("url") or "%s@%s" % (t.get("repo"), t.get("tag"))
        try:
            if t["kind"] == "kiro_changelog":
                src, resp = collect_kiro_changelog(t["url"], registry, timeout)
            elif t["kind"] == "github_release":
                src, resp = collect_github_release(t["repo"], t["tag"], registry, t.get("api_base", "https://api.github.com"), timeout)
            else:
                raise CollectError("unsupported_url", "unknown target kind %r" % t["kind"])
        except CollectError as e:
            failures.append({"target": label, "kind": e.kind, "message": e.message})
            log("FAILED %s -> %s" % (label, e))
            continue
        src = _finish(src, resp, run_id, C.utc_now())
        uid = src["update_id"]
        raw_path = os.path.join(run_dir, "raw", uid + ".raw")
        src_path = os.path.join(run_dir, "source-%s.json" % uid)
        with open(raw_path, "wb") as f:
            f.write(resp["body"])
        C.write_json(src_path, src)
        for pth in (raw_path, src_path):
            os.chmod(pth, 0o400)  # guards against accidental writes only; same user can undo it
        entries.append({"update_id": uid, "source_file": os.path.basename(src_path),
                        "source_file_sha256": C.sha256_file(src_path), "raw_file": "raw/%s.raw" % uid,
                        "raw_sha256": src["http"]["raw_sha256"], "content_sha256": src["content_sha256"],
                        "source_url": src["source_url"], "retrieved_at": src["retrieved_at"]})
        summaries.append({k: src[k] for k in (
            "update_id", "product", "source_type", "source_url", "canonical_url", "title", "version",
            "primary_category", "related_categories", "published_date", "updated_date", "retrieved_at",
            "release_status", "release_status_basis", "related_prs", "source_commit", "content_sha256", "warnings")})
        summaries[-1]["http"] = {k: src["http"][k] for k in ("status", "etag", "last_modified", "content_type", "raw_sha256", "raw_bytes")}
        summaries[-1]["text_chars"] = len(src["text"])
        log("OK %s -> %s" % (label, uid))
    run = {"schema": "adp-run/v1", "run_id": run_id, "created_at": C.iso(created),
           "collector": {"name": "collect.py", "version": COLLECTOR_VERSION, "python": sys.version.split()[0]},
           "status": "complete" if not failures and entries else "partial",
           "sources": entries, "failures": failures}
    run_path = os.path.join(run_dir, "run.json")
    C.write_json(run_path, run)
    os.chmod(run_path, 0o400)
    manifest = C.sha256_file(run_path)
    if public_out:
        C.write_json(public_out, {"schema": "adp-collected-summary/v1", "run_id": run_id,
                                  "collector_version": COLLECTOR_VERSION, "manifest_sha256": manifest,
                                  "note": "Metadata only. Source text and raw HTTP bodies stay in the private run directory.",
                                  "sources": summaries, "failures": failures})
    return {"run_dir": run_dir, "manifest_sha256": manifest, "ok": not failures and bool(entries)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run-root", default=os.environ.get("ADP_RUN_ROOT", DEFAULT_RUN_ROOT))
    ap.add_argument("--run-id")
    ap.add_argument("--public-out")
    ap.add_argument("--timeout", type=float, default=20.0)
    args = ap.parse_args(argv)
    run_id = args.run_id or C.new_run_id()
    try:
        r = collect_run(args.run_root, run_id, TARGETS, args.timeout, args.public_out)
    except (ValueError, OSError) as e:
        print("USAGE/ENV ERROR: %s" % e, file=sys.stderr)
        return 2
    print("RUN_ID=%s" % run_id)
    print("RUN_DIR=%s" % r["run_dir"])
    print("MANIFEST_SHA256=%s" % r["manifest_sha256"])
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
