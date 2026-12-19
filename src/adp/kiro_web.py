"""WP9: the adapter of the kiro.dev collection targets (changelog Markdown indexes, changelog feed, blog feed).

It reads only the registry endpoints of its source through the EndpointGuard (so every request passes the injected client: in production the
TransportClient over net_transport.NetTransport and its Permission Gate, budget and 403/429 stop). One candidate per entry:

- kind `changelog` (update id `kiro-changelog-<product>-<entry>`) for kiro.dev/changelog/<product>/<entry>, kind `blog` (`kiro-blog-<slug>`) for kiro.dev/blog/<slug>.
- `url` is the per-entry Markdown page (the evidence page kiro.dev publishes as a .md twin of the entry); `canonical_key` is the entry page without `.md`.
- The content hash (Origin Hash) covers only fields every route of the same entry shares (entry key, product, title, day), so the Markdown index and the feed
  produce the same candidate. No body text is read at plan time: the index lines and feed items are metadata. Entries without a version (Models, General, ...) are
  candidates as well.
Never a permission statement: the sources are collection targets (collection-first); the Permission Gate decides each request.
"""
import re
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from .adapters import AdapterError, AdapterPartial, AdapterResult, Candidate, EndpointGuard, _day, _local
from .util import canonical_json, canonical_key, make_update_id, sha256_bytes, sha256_text

HOST = "kiro.dev"
KINDS = ("changelog", "blog")
_ENTRY = re.compile(r"^- \[(?P<title>.+)\]\((?P<url>https://kiro\.dev/[^)\s]+\.md)\): (?P<label>.+?), released (?P<date>\d{4}-\d{2}-\d{2})")
_COUNT = re.compile(r"^Entries:\s*(\d+)", re.M)
_VERSION = re.compile(r"^\d+(?:\.\d+)+$")
POWERS = re.compile(r"\bpowers?\b", re.I)


def entry_key(url):
    """(kind, key, html_url) of a kiro.dev entry URL (with or without .md), or raises PARSE_ERROR ENTRY_SHAPE."""
    p = urlsplit(url)
    path = p.path[:-3] if p.path.endswith(".md") else p.path
    path = path.rstrip("/")
    if p.scheme != "https" or (p.hostname or "").lower() != HOST:
        raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE")
    for kind in KINDS:
        prefix = "/%s/" % kind
        if path.startswith(prefix) and len(path) > len(prefix):
            return kind, path[len(prefix):], "https://%s%s" % (HOST, path)
    raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE")


def _update_id(kind, key):
    slug_len = 119 - len("kiro-%s-" % kind)
    try:
        uid = make_update_id("kiro", kind, key)
    except ValueError:
        raise AdapterError("PARSE_ERROR", "ENTRY_ID")
    if len(uid) > 119:  # keep ids inside the update id pattern; the digest keeps them distinct
        uid = make_update_id("kiro", kind, key[:slug_len - 9] + "-" + sha256_text(key)[:8])
    return uid


def make_candidate(source, kind, key, html_url, title, product, version, day, status, raw_sha):
    """One candidate. Hash fields are the ones shared by every route of the entry."""
    h = sha256_text(canonical_json({"kind": kind, "key": key, "product": (product or "").lower(), "title": title, "day": day}))
    c = Candidate(_update_id(kind, key), kind, source["source_id"], canonical_key(html_url), html_url + ".md", title, version, day, h, raw_sha,
                  "unknown", "AUTO", status)
    return c


def category_of(c):
    """Product category of a candidate: ide, cli, web, models, crew, general, extensions, mobile, govcloud, blog (from the entry URL)."""
    kind, key, _ = entry_key(c.url)
    return "blog" if kind == "blog" else key.split("/", 1)[0] if "/" in key else "general"


def mentions_powers(title):
    return bool(POWERS.search(title or ""))


class KiroWebAdapter:
    """Markdown index (`.md`) and RSS/Atom feed reader for the kiro.dev sources of package kiro. Refuses any endpoint that is not an https kiro.dev
    `.md`, `.rss` or `.atom` URL. Index endpoints are read exhaustively (COMPLETE_HISTORY); a feed lists only the latest entries (LIMITED)."""

    def __init__(self, client):
        self.client = client

    def fetch(self, source):
        for ep in source["endpoints"]:
            p = urlsplit(ep)
            if p.scheme != "https" or (p.hostname or "").lower() != HOST or not p.path.endswith((".md", ".rss", ".atom")):
                raise AdapterError("SOURCE_NOT_ALLOWED", "KIRO_WEB_ENDPOINT_NOT_SUPPORTED")
        guard = EndpointGuard(self.client, source)
        cands, seen, scope = [], set(), "COMPLETE_HISTORY"

        def partial(e):
            return AdapterPartial(e.kind, e.message_code, e.http_status, AdapterResult(source["source_id"], list(cands), list(guard.requests), "INCOMPLETE", len(guard.requests)))

        for ep in source["endpoints"]:
            try:
                resp = guard.get(ep)
                items = self._parse_index(source, resp) if ep.endswith(".md") else self._parse_feed(source, resp)
            except AdapterError as e:
                if cands:
                    raise partial(e)
                raise
            if not ep.endswith(".md"):
                scope = "LIMITED"
            for c in items:
                k = (c.update_id, c.content_sha256)
                if k not in seen:
                    seen.add(k)
                    cands.append(c)
        return AdapterResult(source["source_id"], cands, list(guard.requests), scope, len(guard.requests))

    def _parse_index(self, source, resp):
        try:
            text = resp.body.decode("utf-8")
        except UnicodeDecodeError:
            raise AdapterError("PARSE_ERROR", "NOT_UTF8", resp.status)
        raw = sha256_bytes(resp.body)
        out, lines = [], [ln for ln in text.splitlines() if ln.startswith("- [")]
        for ln in lines:
            m = _ENTRY.match(ln)
            if not m:
                raise AdapterError("PARSE_ERROR", "INDEX_ENTRY_SHAPE", resp.status)
            kind, key, html = entry_key(m.group("url"))
            label = m.group("label").strip()
            words = label.split()
            version = words[-1] if len(words) > 1 and _VERSION.match(words[-1]) else None
            product = " ".join(words[:-1]) if version else label
            out.append(make_candidate(source, kind, key, html, m.group("title").strip(), product, version, m.group("date"), resp.status, raw))
        declared = _COUNT.search(text)
        if (not out and not declared) or (declared and int(declared.group(1)) != len(out)):  # an index that declares `Entries: 0` is a valid empty index
            raise AdapterError("PARSE_ERROR", "INDEX_COUNT_MISMATCH", resp.status)
        return out

    def _parse_feed(self, source, resp):
        body = resp.body
        if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
            raise AdapterError("PARSE_ERROR", "DTD_NOT_ALLOWED", resp.status)
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            raise AdapterError("PARSE_ERROR", "INVALID_XML", resp.status)
        tag = _local(root.tag)
        if tag == "rss":
            items = [i for ch in root for i in ch if _local(i.tag) == "item"]
        elif tag == "feed":
            items = [i for i in root if _local(i.tag) == "entry"]
        else:
            raise AdapterError("PARSE_ERROR", "NOT_A_FEED", resp.status)
        raw, out = sha256_bytes(body), []
        for it in items:
            f = {}
            for ch in it:
                n = _local(ch.tag)
                if n == "link":
                    f.setdefault("link", ch.get("href") or (ch.text or "").strip())
                elif n == "category":
                    f.setdefault("category", (ch.text or ch.get("term") or "").strip())
                elif n in ("title", "pubDate", "updated", "published"):
                    f[n] = (ch.text or "").strip()
            if not f.get("link") or not f.get("title"):
                raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE", resp.status)
            if urlsplit(f["link"]).fragment:
                continue  # a patch note anchored inside another entry page (#patch-3-11-1): the Markdown index lists it as its own entry
            kind, key, html = entry_key(f["link"])
            product, title = f.get("category") or None, f["title"]
            if product and title.lower().startswith(product.lower() + ": "):
                title = title[len(product) + 2:].strip()
            day = _day(f.get("published") or f.get("updated"))
            if day is None and f.get("pubDate"):
                try:
                    day = parsedate_to_datetime(f["pubDate"]).astimezone(timezone.utc).date().isoformat()
                except (TypeError, ValueError):
                    day = None
            if day is None:
                raise AdapterError("PARSE_ERROR", "ENTRY_DATE", resp.status)
            out.append(make_candidate(source, kind, key, html, title, product if kind == "changelog" else "", None, day, resp.status, raw))
        return out
