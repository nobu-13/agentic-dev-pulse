"""Phase 2 WP3: HTML adapter and GitHub adapter reuse.

The HTML structure parsed here is a SYNTHETIC convention for tests (`<article id=...>` with a heading, `<time datetime>`
and paragraphs). It is not a statement about any real page. Anchors are taken only when the page states an id.
Acquisition goes through the WP2 gate. Scripts, styles and comments are ignored; no resource is ever loaded.
"""
from html.parser import HTMLParser

from .adapters import AdapterError, GitHubAdapter
from .kiro_feed import MAX_BYTES, MAX_ENTRIES, Entry, acquire, check_input, day, endpoints_of, safe_url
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
    p.feed(data.decode("utf-8"))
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
    def __init__(self, transport):
        self.transport = transport

    def fetch(self, source_id, registry=None, now=None):
        acquire(source_id, registry, now)
        out = []
        for ep in endpoints_of(source_id, registry, now):
            out += parse_html(self.transport(ep), source_id, ep)
        return out


def github_entries(source, client, registry=None, now=None, **kw):
    """Reuse the existing GitHubAdapter (metadata only) and convert its candidates. The ACQUIRE gate runs first."""
    acquire(source["source_id"], registry, now)
    res = GitHubAdapter(client, **kw).fetch(source)
    return [Entry(c.source_id, "github", c.title, c.url, guid=None, url_scope="entry", date=c.published,
                  version=c.version or _tag_version(c.title), text="", has_body=False) for c in res.candidates]


def _tag_version(title):
    return title if title and title[:1] in "vV0123456789" else None
