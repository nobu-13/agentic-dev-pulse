"""Phase 2 WP3: entry model, permission-gated acquisition and the RSS 2.0 / Atom 1.0 parsers.

Everything here works on injected bytes/text or an injected fake transport. There is no network code. Every acquisition
path (`acquire`) calls the WP2 permission gate (ACQUIRE stage) before anything is read, and refuses unless PERMITTED.
The parsers follow the RSS 2.0 and Atom 1.0 (RFC 4287) specifications. No Kiro specific feed format is assumed or
confirmed; real Kiro sources are denied by the gate and never reached.
"""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from html.parser import HTMLParser
from email.utils import parsedate_to_datetime
from typing import Optional, Tuple
from urllib.parse import urljoin, urlsplit

from . import permission_gate as gate
from .adapters import AdapterError
from .util import canonical_json, normalize_text, sha256_text, slug

MAX_BYTES = 1024 * 1024
MAX_ENTRIES = 1000
_DTD_RE = re.compile(rb"<!\s*(DOCTYPE|ENTITY|ELEMENT|ATTLIST|NOTATION)", re.I)
_SCHEMES = ("http", "https")


@dataclass
class Entry:
    """One update entry as seen by one source, before identity resolution."""
    source_id: str
    kind: str  # rss, atom, html, github
    title: str
    url: str
    guid: Optional[str] = None
    anchor: Optional[str] = None
    url_scope: str = "entry"  # "entry": the URL belongs to this entry. "page": a shared page (never an entry by itself)
    date: Optional[str] = None  # YYYY-MM-DD as stated by the source
    version: Optional[str] = None
    labels: Tuple[str, ...] = ()  # source-declared categories, kept verbatim
    text: str = field(default="", repr=False)
    has_body: bool = True  # False when only a feed summary is known
    product: str = "unclassified"
    products: Tuple[str, ...] = ()
    related_items: Tuple[str, ...] = ()
    class_reason: str = "NOT_CLASSIFIED"

    @property
    def title_slug(self):
        return slug(normalize_text(self.title))

    @property
    def ref(self):
        """Stable reference for this entry observation (used by the review queue). It excludes the content, so a
        reviewer decision about identity survives an edit of the entry text (the edit is reported as CONTENT_UPDATE)."""
        return sha256_text(canonical_json([self.source_id, self.kind, self.guid, self.url, self.anchor, self.date,
                                           self.version, self.title_slug]))[:12]

    @property
    def content_sha256(self):
        return sha256_text(canonical_json({"title": normalize_text(self.title), "text": plain_text(self.text)}))

    def with_(self, **kw):
        return replace(self, **kw)


class _Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style")
        self.parts.append(" ")

    def handle_endtag(self, tag):
        self.skip -= bool(self.skip and tag in ("script", "style"))
        self.parts.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def plain_text(text):
    """Entry text without markup, so the same entry in RSS (escaped HTML) and Atom or HTML (plain) hashes alike."""
    p = _Plain()
    p.feed(text or "")
    p.close()
    return " ".join("".join(p.parts).split())  # whitespace is not content either


def acquire(source_id, registry=None, now=None):
    """The single acquisition door. Raises AdapterError unless the WP2 gate says PERMITTED for ACQUIRE."""
    d = gate.acquire_allowed(source_id, registry, now)
    if not d:
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_" + d.code)
    return d


def _to_bytes(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    if not isinstance(data, (bytes, bytearray)):
        raise AdapterError("PARSE_ERROR", "INPUT_TYPE")
    return bytes(data)


def check_input(data, max_bytes=MAX_BYTES):
    data = _to_bytes(data)
    if len(data) > max_bytes:
        raise AdapterError("PARSE_ERROR", "INPUT_TOO_LARGE")
    if data[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\x00" in data[:4]:
        raise AdapterError("PARSE_ERROR", "ENCODING_NOT_ALLOWED")  # only UTF-8 is read
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise AdapterError("PARSE_ERROR", "ENCODING_NOT_ALLOWED")
    return data


def day(value):
    """Reduce an ISO 8601 or RFC 822 date to YYYY-MM-DD, or None when it cannot be read."""
    if not isinstance(value, str) or not value.strip():
        return None
    v = value.strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", v)
    if m:
        return m.group(1)
    try:
        return parsedate_to_datetime(v).date().isoformat()
    except (TypeError, ValueError, IndexError):
        return None


def safe_url(base, link):
    """Absolute http(s) URL or None. Other schemes (javascript:, file:, data:) are never accepted."""
    if not isinstance(link, str) or not link.strip():
        return None
    u = urljoin(base, link.strip()) if base else link.strip()
    return u if urlsplit(u).scheme.lower() in _SCHEMES and urlsplit(u).netloc else None


def _split_anchor(url):
    """(url, fragment or None). The fragment is kept as the entry anchor so entries on one page stay distinct."""
    frag = urlsplit(url).fragment
    return url, (frag or None)


def _local(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _text(el):
    return "".join(el.itertext()).strip() if el is not None else ""


def parse_feed(data, source_id, base_url=None, max_bytes=MAX_BYTES):
    """Parse RSS 2.0 or Atom 1.0 bytes into Entry objects. DTDs and entity declarations are rejected before parsing."""
    data = check_input(data, max_bytes)
    if _DTD_RE.search(data):
        raise AdapterError("PARSE_ERROR", "DTD_NOT_ALLOWED")
    try:
        root = ET.fromstring(data)
    except ET.ParseError:
        raise AdapterError("PARSE_ERROR", "INVALID_XML")
    kind = _local(root.tag)
    if kind == "rss":
        items = [i for ch in root if _local(ch.tag) == "channel" for i in ch if _local(i.tag) == "item"]
        parser = _rss_entry
    elif kind == "feed":
        items = [i for i in root if _local(i.tag) == "entry"]
        parser = _atom_entry
    else:
        raise AdapterError("PARSE_ERROR", "NOT_A_FEED")
    if len(items) > MAX_ENTRIES:
        raise AdapterError("PARSE_ERROR", "TOO_MANY_ENTRIES")
    if kind == "feed":
        base_url = _atom_base(root, base_url)
    return [parser(it, source_id, base_url) for it in items]


def _atom_base(root, base_url):
    return root.get("{http://www.w3.org/XML/1998/namespace}base") or base_url


def _rss_entry(it, source_id, base):
    f, cats = {}, []
    for ch in it:
        n = _local(ch.tag)
        if n == "category":
            cats.append(_text(ch))
        elif n in ("title", "link", "guid", "pubDate", "description"):
            f.setdefault(n, _text(ch))
    url = safe_url(base, f.get("link"))
    if not url or not f.get("title"):
        raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE")
    url, anchor = _split_anchor(url)
    return Entry(source_id, "rss", f["title"], url, guid=f.get("guid") or None, anchor=anchor, date=day(f.get("pubDate")),
                 labels=tuple(c for c in cats if c), text=f.get("description", ""), has_body=False)


def _atom_entry(it, source_id, base):
    f, cats, link = {}, [], None
    for ch in it:
        n = _local(ch.tag)
        if n == "category":
            if ch.get("term"):
                cats.append(ch.get("term"))
        elif n == "link":
            if ch.get("rel", "alternate") == "alternate" and link is None:
                link = ch.get("href")
        elif n in ("title", "id", "published", "updated", "summary", "content"):
            f.setdefault(n, _text(ch))
    url = safe_url(base, link)
    if not url or not f.get("title"):
        raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE")
    body = f.get("content")
    url, anchor = _split_anchor(url)
    return Entry(source_id, "atom", f["title"], url, guid=f.get("id") or None, anchor=anchor,
                 date=day(f.get("published") or f.get("updated")), labels=tuple(c for c in cats if c),
                 text=body or f.get("summary", ""), has_body=bool(body))


def registry_source(source_id, registry, now=None):
    """The registry's own record for `source_id`. Endpoints are never taken from a caller supplied dict."""
    from .registry import Registry
    reg = registry if isinstance(registry, Registry) else (Registry(registry, now=now) if isinstance(registry, dict) else Registry.load(registry, now=now))
    return reg.get(source_id)


def endpoints_of(source_id, registry, now=None):
    return list(registry_source(source_id, registry, now)["endpoints"])


class FeedAdapter:
    """RSS/Atom adapter for Phase 2. `transport(endpoint) -> bytes` is injected (a fake in tests). No default transport."""

    def __init__(self, transport):
        self.transport = transport

    def fetch(self, source_id, registry=None, now=None):
        acquire(source_id, registry, now)  # gate first; nothing below runs when denied
        out = []
        for ep in endpoints_of(source_id, registry, now):
            out += parse_feed(self.transport(ep), source_id, base_url=ep)
        return out
