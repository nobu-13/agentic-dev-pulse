"""WP9: the adapter of the kiro.dev collection targets (changelog Markdown indexes, changelog feed, blog feed).

It reads only the registry endpoints of its source through the EndpointGuard (so every request passes the injected client: in production the
TransportClient over net_transport.NetTransport and its Permission Gate, budget and 403/429 stop). One candidate per entry:

- kind `changelog` (update id `kiro-changelog-<product>-<entry>`) for kiro.dev/changelog/<product>/<entry>, kind `blog` (`kiro-blog-<slug>`) for kiro.dev/blog/<slug>.
- `url` is the per-entry Markdown page (the evidence page kiro.dev publishes as a .md twin of the entry); `canonical_key` is the entry page without `.md`.
- The content hash (Origin Hash) covers only fields every route of the same entry shares (entry key, product, title, day), so the Markdown index and the feed
  produce the same candidate. No body text is read at plan time: the index lines and feed items are metadata. Entries without a version (Models, General, ...) are
  candidates as well.
Never a permission statement: the sources are collection targets (collection-first); the Permission Gate decides each request.

WP10: the per-entry Markdown page of an entry is the evidence text of its analysis. `KiroWebAdapter.fetch_entry` reads ONE such page through the injected client
(in production the TransportClient: the registry field `entry_pages` of the source lists the allowed https prefix, and every GET passes the same Permission Gate,
request budget and 403/429 stop as the index). `build_entry_input` turns the page into the Input Bundle of adp.agentic (same schema, `changelog_section` holds
the entry lines with source_kind WEB, no commit and no blob).
"""
import re
from collections import namedtuple
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from . import agentic as AG
from .adapters import AdapterError, AdapterPartial, AdapterResult, Candidate, EndpointGuard, _day, _local
from .util import canonical_json, canonical_key, iso, make_update_id, sha256_bytes, sha256_text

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


EntryPage = namedtuple("EntryPage", "url text status raw_sha256 content_sha256 first_line")
ENTRY_MAX_PER_PROCESS = 25  # one backfill batch (the registry field entry_pages.max_per_run is the documented value; a test pins equality)
_ENTRY_PATH = re.compile(r"^/(?:changelog|blog)/[A-Za-z0-9._/-]+\.md$")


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

    def fetch_entry(self, url):
        """The per-entry Markdown page of one entry (EntryPage). Raises AdapterError for a URL that is not an https kiro.dev changelog or blog `.md` page, a 403/429
        (ACCESS_RESTRICTED, the transport has already stopped), any other HTTP error, a body that is not UTF-8 or has no title heading. One request; the client
        owns the budget and the Permission Gate. A process reads at most ENTRY_MAX_PER_PROCESS pages."""
        p = urlsplit(url)
        if p.scheme != "https" or (p.hostname or "").lower() != HOST or p.query or p.fragment or ".." in p.path or not _ENTRY_PATH.match(p.path):
            raise AdapterError("SOURCE_NOT_ALLOWED", "KIRO_WEB_ENTRY_URL")
        entry_key(url)  # raises PARSE_ERROR ENTRY_SHAPE unless the path is /changelog/<entry> or /blog/<slug>
        self._entries = getattr(self, "_entries", 0) + 1
        if self._entries > ENTRY_MAX_PER_PROCESS:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", "ENTRY_PAGE_LIMIT")
        pre = getattr(self.client, "check_budget", None)
        if pre is not None:
            pre(url)
        resp = self.client.get(url)
        if resp.status in (403, 429):
            err = AdapterError("ACCESS_RESTRICTED", "HTTP_%d" % resp.status, resp.status)
            raise err
        if resp.status != 200:
            raise AdapterError("HTTP_ERROR", "HTTP_%d" % resp.status, resp.status)
        try:
            text = resp.body.decode("utf-8").replace("\r\n", "\n")
        except UnicodeDecodeError:
            raise AdapterError("PARSE_ERROR", "NOT_UTF8", resp.status)
        lines = text.split("\n")
        first = next((i for i, ln in enumerate(lines) if ln.startswith("# ")), None)  # the preface (documentation index blockquote) is skipped
        if first is None:
            raise AdapterError("PARSE_ERROR", "ENTRY_NO_TITLE", resp.status)
        return EntryPage(url, text, resp.status, sha256_bytes(resp.body), sha256_text(text), first)

    def entry_input(self, m, decision, reg, collection, now, package_cfg, quality, max_input_chars=None):
        """The Input Bundle of one entry (agentic.prepare calls this): reads its per-entry page, then `build_entry_input`. An HTTP error or an unparsable page gives a
        bundle without a section; any other AdapterError (budget, 403/429, refused endpoint) is raised."""
        try:
            page = self.fetch_entry(m.candidate.url)
        except AdapterError as e:
            if e.kind not in ("HTTP_ERROR", "PARSE_ERROR"):
                raise
            page = None
        return build_entry_input(m, decision, reg, collection, now, package_cfg, quality, page, max_input_chars)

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


def build_entry_input(m, decision, reg, collection, now, package_cfg, quality, page, max_input_chars=None):
    """The Input Bundle (adp.agentic schema) of one kiro.dev entry from its fetched Markdown page. Same keys as agentic.build_analysis_input: the entry lines are
    `changelog_section.chunks` (whole lines, locator `ENTRY.md:section-...`, source_kind WEB, no commit or blob), e1 and e2 are metadata lines written by the
    pipeline (e2 is a status line, never a quote of the source). `page` is None when the page could not be read: the bundle then has no section and the only valid
    analysis is INSUFFICIENT_SOURCES."""
    c = m.candidate
    kind, key, html = entry_key(c.url)
    sids = sorted(set(m.source_ids))
    limit = min([quality.get("quote_limit_chars", 200)] + [reg.get(s)["project_policy"]["quote_limit_chars"] for s in sids])
    day = c.published or None
    status = "kiro.dev %s entry; product=%s; version=%s; published=%s (collected metadata, not a text of the entry)" % (
        kind, category_of(c), c.version or "none", day or "unknown")
    ev = [{"ref_id": "e1", "locator": "web-entry-metadata:title", "source_id": c.source_id, "url": html, "excerpt": c.title[:limit],
           "source_kind": "WEB", "retrieved_at": iso(now), "content_sha256": c.content_sha256},
          {"ref_id": "e2", "locator": "web-entry-metadata:status-and-date", "source_id": c.source_id, "url": html, "excerpt": status[:limit],
           "source_kind": "WEB", "retrieved_at": iso(now), "content_sha256": c.content_sha256}]
    constraints, chunks, cov = [], [], None
    meta = {"found": False, "total_lines": 0, "split": False, "chunks": chunks, "source_id": c.source_id,
            "source_content_sha256": page.content_sha256 if page else None, "url": html, "source_label": "entry", "source_kind": "WEB",
            "path": urlsplit(c.url).path.lstrip("/") if page else None, "retrieved_at": iso(now), "commit_sha": None, "blob_sha": None, "repo": None, "section_range": None,
            "analyzed_range": None, "unanalyzed_ranges": [], "constraints": constraints, "truncated": False}
    if page is not None:
        lines = page.text.split("\n")
        sec = lines[page.first_line:]
        total = min(max_input_chars or AG.MAX_INPUT_CHARS, AG.MAX_INPUT_CHARS_CEILING)
        chunks[:], cov = AG.build_chunks(sec, page.first_line, max_total=total, max_chunks=AG.MAX_CHUNKS_RAISED if max_input_chars else None)
        for ch in chunks:
            for ln in ch["lines"]:
                ln["locator"] = ln["locator"].replace("CHANGELOG.md:", "ENTRY.md:", 1)
        meta.update(found=bool(sec), total_lines=len(sec), split=cov["split"], truncated=bool(cov["unanalyzed_ranges"]), unanalyzed_ranges=cov["unanalyzed_ranges"],
                    section_range={"first_line": page.first_line + 1, "last_line": len(lines), "nonblank_lines": cov["nonblank_lines"], "chars": cov["total_chars"]},
                    analyzed_range=({"first_line": chunks[0]["first_line"], "last_line": chunks[-1]["last_line"], "lines": cov["analyzed_lines"],
                                     "chars": cov["analyzed_chars"]} if chunks else None))
        constraints.append("Lines are whole. No line is cut. Quotes in evidence stay within %d chars." % limit)
        if cov["unanalyzed_ranges"]:
            constraints.append("Part of the entry page is outside the input budget and is NOT analyzed.")
    else:
        constraints.append("The per-entry Markdown page could not be read. The entry text is not used.")
    srefs = [{"source_id": sid, "role": reg.get(sid)["role"], "url": c.url, "retrieved_at": iso(now), "http_status": c.http_status, "raw_sha256": c.raw_sha256,
              "content_sha256": c.content_sha256, "origin": c.origin} for sid in sids]
    if page is not None:
        srefs.append({"source_id": c.source_id, "role": reg.get(c.source_id)["role"], "url": page.url, "retrieved_at": iso(now), "http_status": page.status,
                      "raw_sha256": page.raw_sha256, "content_sha256": page.content_sha256, "origin": "AUTO", "path": meta["path"]})
    catalog = [{"label": "entry-metadata", "source_kind": "WEB", "source_id": c.source_id, "url": html}]
    if page is not None:
        catalog.append({"label": "entry", "source_kind": "WEB", "source_id": c.source_id, "path": meta["path"], "url": page.url})
    name = package_cfg.get("display_name", package_cfg["id"])
    cat = category_of(c)
    ver = c.version
    title_en = "%s %s %s" % (name, cat.upper() if cat in ("ide", "cli") else cat.capitalize(), ver) if ver else "%s: %s" % (name, c.title)
    return {
        "schema_version": AG.INPUT_SCHEMA, "update_id": c.update_id, "package": package_cfg["id"], "product": package_cfg["product"],
        "repository": package_cfg.get("repository", package_cfg["id"]), "prepared_at": iso(now), "prompt_version": AG.PROMPT_VERSION,
        "quote_limit_chars": limit, "allowed_source_ids": sids, "release_notes_body_used": False, "synthetic": False,
        "output_schema": "schemas/agentic-analysis.schema.json",
        "candidate": {"kind": c.kind, "version": c.version, "title": c.title, "published": day, "release_status": "unknown", "url": c.url,
                      "canonical_key": c.canonical_key, "content_sha256": c.content_sha256, "source_ids": list(m.source_ids)},
        "plan_decision": {k: decision[k] for k in ("decision", "previous_content_sha256") if k in decision},
        "provenance": {"repository": None, "tag": None, "tag_commit_sha": None, "pin_status": "WEB_PAGE" if page is not None else "UNPINNED",
                       "pin_problem": None if page is not None else "the per-entry page was not read"},
        "source_catalog": catalog, "supplements": [], "changelog_section": meta, "evidence_candidates": ev,
        "record_seed": {"title": {"en": title_en, "ja": title_en}, "source_type": "blog_post" if kind == "blog" else "changelog_page",
                        "source_references": srefs, "collection": collection.collection_block()},
    }
