"""Phase 2 WP3: HTML adapter and GitHub adapter reuse.

The HTML structure parsed here is a SYNTHETIC convention for tests (`<article id=...>` with a heading, `<time datetime>`
and paragraphs). It is not a statement about any real page. Anchors are taken only when the page states an id.
Acquisition goes through the WP2 gate. Scripts, styles and comments are ignored; no resource is ever loaded.
WP7.1: every request goes through kiro_feed.plan_acquire / kiro_feed.request, so the gate is decided first, the transport (or the
GitHub client) must be a kiro_transport.synthetic_transport(...), and only the endpoints captured with the decision are requested.
"""
from html.parser import HTMLParser

from . import kiro_transport as T
from .adapters import AdapterError, GitHubAdapter
from .kiro_feed import (MAX_BYTES, MAX_ENTRIES, Entry, check_input, day, plan_acquire, request, response_body, safe_url)
from .util import normalize_text

_SKIP = ("script", "style", "template")
_HEADINGS = ("h1", "h2", "h3", "h4")


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.entries, self.cur, self.depth, self.skip, self.cap = [], None, 0, 0, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in _SKIP:
            self.skip += 1
        if tag == "article":
            if self.cur is None:
                self.cur = {"id": a.get("id") or None, "product": a.get("data-product"), "title": "", "date": None,
                            "version": a.get("data-version"), "labels": [], "text": [], "link": None}
            self.depth += 1
        elif self.cur is not None and not self.skip:
            if tag in _HEADINGS and not self.cur["title"]:
                self.cap = "title"
            elif tag == "time" and self.cur["date"] is None:
                self.cur["date"] = a.get("datetime")
            elif tag == "a" and self.cur["link"] is None and a.get("rel") == "bookmark":
                self.cur["link"] = a.get("href")
            elif tag == "span" and "label" in (a.get("class") or "").split():
                self.cap = "label"
            elif tag == "p":
                self.cap = "text"

    def handle_endtag(self, tag):
        if tag in _SKIP and self.skip:
            self.skip -= 1
        if tag == "article" and self.cur is not None:
            self.depth -= 1
            if self.depth == 0:
                self.entries.append(self.cur)
                self.cur = None
        if tag in _HEADINGS or tag in ("span", "p"):
            self.cap = None

    def handle_data(self, data):
        if self.cur is None or self.skip or not self.cap:
            return
        if self.cap == "title":
            self.cur["title"] += data
        elif self.cap == "label":
            self.cur["labels"].append(data.strip())
        elif self.cap == "text":
            self.cur["text"].append(data)


def parse_html(data, source_id, page_url, max_bytes=MAX_BYTES):
    """Parse a synthetic changelog-style page into Entry objects. url_scope is "page" unless an entry link is stated."""
    data = check_input(data, max_bytes)
    page = safe_url(None, page_url)
    if not page:
        raise AdapterError("PARSE_ERROR", "PAGE_URL")
    p = _Page()
    p.feed(data.decode("utf-8-sig"))
    p.close()
    if len(p.entries) > MAX_ENTRIES:
        raise AdapterError("PARSE_ERROR", "TOO_MANY_ENTRIES")
    out = []
    for e in p.entries:
        title = normalize_text(e["title"])
        if not title:
            raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE")
        own = safe_url(page, e["link"])
        out.append(Entry(source_id, "html", title, own or page, guid=None, anchor=e["id"],
                         url_scope="entry" if own else "page", date=day(e["date"]), version=e["version"],
                         labels=tuple(l for l in e["labels"] if l), text="\n\n".join(normalize_text(t) for t in e["text"]),
                         has_body=True, product=e["product"] or "unclassified"))
    return out


class HtmlAdapter:
    """Synthetic HTML adapter. The transport must be a kiro_transport.synthetic_transport(...); real transports do not exist and
    cannot be passed until a human-approved mechanism exists (WP8 / H-1)."""

    def __init__(self, transport):
        self.transport = T.require_synthetic(transport)

    def fetch(self, source_id, registry=None, now=None):
        plan = plan_acquire(source_id, registry, now)  # gate first; nothing below runs when denied
        T.require_synthetic(self.transport)
        out = []
        for ep in plan.endpoints:
            out += parse_html(response_body(request(plan, self.transport, ep, plan.registry, now)), source_id, ep)
        return out


class _PlanClient:
    """Client handed to GitHubAdapter: every get() goes through kiro_feed.request (plan, registry, endpoint and transport checks)."""
    __slots__ = ("_plan", "_client", "_registry", "_now")

    def __init__(self, plan, client, registry, now):
        self._plan, self._client, self._registry, self._now = plan, client, registry, now

    def get(self, endpoint):
        return request(self._plan, self._client, endpoint, self._registry, self._now, via="get")


def github_entries(source, client, registry=None, now=None, **kw):
    """Reuse the existing GitHubAdapter (metadata only) and convert its candidates. The ACQUIRE gate runs first.
    The gate is decided for the registry record and the fetch uses that same record: endpoints in the caller's dict
    are never used, and a dict whose endpoints differ from the registry's is refused. `client` must be a
    kiro_transport.synthetic_transport(...) (GitHub API paths `repos/example*/...` as fixture keys)."""
    sid = source.get("source_id") if isinstance(source, dict) else None
    if not isinstance(sid, str):
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_SOURCE_ID_REQUIRED")
    plan = plan_acquire(sid, registry, now)
    if "endpoints" in source and list(source["endpoints"]) != list(plan.endpoints):
        raise AdapterError("SOURCE_NOT_ALLOWED", "SOURCE_ENDPOINTS_MISMATCH")
    T.require_synthetic(client)
    res = GitHubAdapter(_PlanClient(plan, client, plan.registry, now), **kw).fetch(plan.source)
    return [Entry(c.source_id, "github", c.title, c.url, guid=None, url_scope="entry", date=c.published,
                  version=c.version or _tag_version(c.title), text="", has_body=False) for c in res.candidates]


def _tag_version(title):
    return title if title and title[:1] in "vV0123456789" else None
