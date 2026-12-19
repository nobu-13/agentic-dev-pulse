"""Phase 2 WP3: entry model, permission-gated acquisition and the RSS 2.0 / Atom 1.0 parsers.

Everything here works on injected bytes/text or an injected synthetic transport (kiro_transport). There is no network code.
Every acquisition path calls the WP2 permission gate (ACQUIRE stage) before anything is read, and refuses unless PERMITTED.
WP7.1: `plan_acquire` decides ACQUIRE and captures the source's registry endpoints in the same step (an AcquirePlan). `request`
is the only function that hands a URL to a transport: it requires an issued plan, the same registry object, a URL from the plan's
endpoints, an unchanged registry record that is still PERMITTED, and a transport accepted by kiro_transport.require_synthetic.
The parsers follow the RSS 2.0 and Atom 1.0 (RFC 4287) specifications. No Kiro specific feed format is assumed or
confirmed; real Kiro sources are denied by the gate and never reached.
"""
import copy
import re
import weakref
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field, replace
from types import MappingProxyType
from html.parser import HTMLParser
from email.utils import parsedate_to_datetime
from typing import Optional, Tuple
from urllib.parse import urljoin, urlsplit

from . import kiro_transport as T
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


def _resolve_registry(registry, now=None):
    from .registry import Registry, RegistryError
    try:
        if isinstance(registry, Registry):
            return registry
        if isinstance(registry, dict):
            return Registry(registry, now=now)
        return Registry.load(registry, now=now)
    except (RegistryError, OSError, ValueError, KeyError, TypeError):
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_REGISTRY_INVALID")


def registry_source(source_id, registry, now=None):
    """The registry's own record for `source_id`. Endpoints are never taken from a caller supplied dict."""
    return _resolve_registry(registry, now).get(source_id)


def endpoints_of(source_id, registry, now=None):
    return list(registry_source(source_id, registry, now)["endpoints"])


def _fingerprint(record):
    return sha256_text(canonical_json(record))


_PLAN_KEY = object()
_PLANS = {}  # id(plan) -> weakref, plans issued by plan_acquire


class AcquirePlan:
    """An ACQUIRE decision and the endpoint set it was made for, captured together from one registry record snapshot.
    Only `plan_acquire` issues plans; a plan built any other way is refused by `request`."""
    __slots__ = ("_v", "__weakref__")

    def __init__(self, key, **v):
        if key is not _PLAN_KEY:
            raise AdapterError("SOURCE_NOT_ALLOWED", "PLAN_NOT_ISSUED")
        object.__setattr__(self, "_v", MappingProxyType(v))

    def __setattr__(self, name, value):
        raise AttributeError("AcquirePlan is read only")

    def __reduce_ex__(self, protocol):
        raise TypeError("an AcquirePlan cannot be copied")

    source_id = property(lambda self: self._v["source_id"])
    decision = property(lambda self: self._v["decision"])
    endpoints = property(lambda self: self._v["endpoints"])
    fingerprint = property(lambda self: self._v["fingerprint"])
    source = property(lambda self: copy.deepcopy(self._v["source"]))  # a copy: the snapshot itself never changes
    registry = property(lambda self: self._v["registry"])


def acquire(source_id, registry=None, now=None):
    """The single acquisition door. Raises AdapterError unless the WP2 gate says PERMITTED for ACQUIRE."""
    d = gate.acquire_allowed(source_id, registry, now)
    if not d:
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_" + d.code)
    return d


def plan_acquire(source_id, registry=None, now=None):
    """Gate ACQUIRE and capture the endpoints of the same record. Raises AdapterError(SOURCE_NOT_ALLOWED, GATE_<code>) when denied.
    registry: a Registry, a registry document (dict), a path, or None (repository sources.json). The plan keeps the argument itself;
    `request` must be given that same object and re-resolves it, so a mutated dict or Registry, or a changed file, is detected."""
    reg = _resolve_registry(registry, now)
    acquire(source_id, reg, now)
    snap = copy.deepcopy(reg.get(source_id))
    d = gate.evaluate(snap, gate.STAGE_ACQUIRE, now)  # decided again on the very snapshot whose endpoints are used
    if not d:
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_" + d.code)
    eps = snap.get("endpoints")
    if not isinstance(eps, list) or not all(isinstance(e, str) for e in eps):
        raise AdapterError("SOURCE_NOT_ALLOWED", "GATE_EVIDENCE_MALFORMED")
    plan = AcquirePlan(_PLAN_KEY, source_id=source_id, decision=d, endpoints=tuple(eps), fingerprint=_fingerprint(snap),
                       source=snap, registry=registry)
    pid = id(plan)
    _PLANS[pid] = weakref.ref(plan, lambda r, pid=pid: _PLANS.pop(pid, None) if _PLANS.get(pid) is r else None)
    return plan


def _path_only(url):
    return url.split("?", 1)[0] if "://" not in url else url


def check_plan(plan, registry, now=None):
    """Re-check before a request: an issued plan, the same registry object, still PERMITTED, record unchanged since the decision."""
    ref = _PLANS.get(id(plan)) if type(plan) is AcquirePlan else None
    if ref is None or ref() is not plan:
        raise AdapterError("SOURCE_NOT_ALLOWED", "PLAN_NOT_ISSUED")
    if registry is not plan.registry:
        raise AdapterError("SOURCE_NOT_ALLOWED", "REGISTRY_REPLACED")
    live = _resolve_registry(registry, now)
    acquire(plan.source_id, live, now)
    if _fingerprint(live.get(plan.source_id)) != plan.fingerprint:
        raise AdapterError("SOURCE_NOT_ALLOWED", "REGISTRY_CHANGED")
    return plan


def request(plan, transport, url, registry, now=None, via="call", headers=None):
    """The only path from a Kiro adapter to a transport. Every refusal happens before the transport is touched."""
    check_plan(plan, registry, now)
    T.require_synthetic(transport)
    if not isinstance(url, str) or _path_only(url) not in {_path_only(e) for e in plan.endpoints}:
        raise AdapterError("SOURCE_NOT_ALLOWED", "TARGET_NOT_IN_ENDPOINTS")
    if headers:  # only conditional requests carry headers; the call shape for every other caller is unchanged
        return transport.get(url, headers) if via == "get" else transport(url, headers)
    return transport.get(url) if via == "get" else transport(url)


def response_body(resp):
    """Bytes of a 200 response. Any other status is an HTTP_ERROR (403/429 ACCESS_RESTRICTED); nothing is parsed."""
    status = getattr(resp, "status", None)
    if status != 200:
        kind = "ACCESS_RESTRICTED" if status in (403, 429) else "HTTP_ERROR"
        raise AdapterError(kind, "HTTP_%s" % status, status if isinstance(status, int) else None)
    return resp.body


class FeedAdapter:
    """RSS/Atom adapter for Phase 2. The transport must be a kiro_transport.synthetic_transport(...) (no default, no real network).
    Real network transports do not exist and cannot be passed until a human-approved mechanism exists (WP8 / H-1)."""

    def __init__(self, transport):
        self.transport = T.require_synthetic(transport)

    def fetch(self, source_id, registry=None, now=None):
        plan = plan_acquire(source_id, registry, now)  # gate first; nothing below runs when denied
        T.require_synthetic(self.transport)
        out = []
        for ep in plan.endpoints:
            out += parse_feed(response_body(request(plan, self.transport, ep, plan.registry, now)), source_id, base_url=ep)
        return out
