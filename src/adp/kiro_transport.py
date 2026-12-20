"""Phase 2 WP7.1: the transport boundary for Kiro acquisition. Only synthetic, in-memory transports exist.

A transport is accepted only when `require_synthetic(transport)` passes. It passes only for a `SyntheticTransport` instance that this
module's factory `synthetic_transport(...)` issued and still holds in its private issue table (object identity, not attributes):

- a function, lambda, bound method, `functools.partial`, a user class with `simulated = True`, a proxy that forwards attributes or
  fakes `__class__`, a copy or unpickled clone, and an object built with `SyntheticTransport.__new__` are all refused;
- subclassing SyntheticTransport is refused at class creation, and the exact type is checked as well;
- every fixture URL must be in a reserved synthetic namespace (RFC 2606 / RFC 6761): `*.example`, `*.invalid`, `*.test`,
  `example.com`, `example.net`, `example.org` and their subdomains. `localhost`, IP literals, userinfo and other hosts are refused.
  Relative GitHub API style keys (`repos/<owner>/<repo>/...`, the form registry GitHub endpoints use) are accepted only when the
  owner starts with `example` (project convention; there is no RFC for GitHub owners). The same check runs on every request.

There is no real network transport. This module imports no network module (socket, ssl, http, urllib, requests, subprocess, ...)
and never resolves or contacts a host; fixtures are answered from memory. A future real transport cannot be passed to the Kiro
adapters until a human-approved mechanism exists (WP8 / human decision H-1): adding one requires changing `require_synthetic`
itself, which is a reviewed code change, not a configuration or a parameter.

Call signature (compatible with kiro_feed / kiro_html adapters, adapters.GitHubAdapter and kiro_backfill._fetch_page):
    t = synthetic_transport({url: outcome | [outcome, ...]}, label="...")
    t(url)          -> SyntheticResponse(status, body, headers)  (or raises the scripted exception)
    t.get(endpoint) -> the same, client protocol used by adapters.GitHubAdapter (query string ignored for lookup)
    t.calls         -> list copy of the requested URLs in order
    t.simulated     -> True (read only, so the current kiro_backfill attribute check keeps working until it calls require_synthetic)
WP7.2 additions (all optional, existing calls are unchanged): t(url, headers) / t.get(endpoint, headers) record request headers (t.requests);
synthetic_transport(..., conditional=True) answers 304 without a body when a 200 fixture carries a matching ETag / Last-Modified and the
request has If-None-Match / If-Modified-Since; hook(url, call_number) runs after the request is recorded (test hook).
outcome: bytes or str (status 200), a response-like object with `status` (int) and optional `body`, `headers` (copied at creation),
or a BaseException instance (raised; e.g. TimeoutError(), kiro_backfill.Interrupted()). A list is consumed in order and its last
outcome repeats, as the WP6 test transport did. An unknown URL raises TransportError(TRANSPORT_FIXTURE_MISSING).
"""
import json
import re
import sys
import weakref
from types import BuiltinFunctionType, BuiltinMethodType, FunctionType, MappingProxyType, MethodType, ModuleType

TRANSPORT_NOT_SYNTHETIC = "TRANSPORT_NOT_SYNTHETIC"
TRANSPORT_FIXTURE_INVALID = "TRANSPORT_FIXTURE_INVALID"
TRANSPORT_FIXTURE_MISSING = "TRANSPORT_FIXTURE_MISSING"
TRANSPORT_CODES = (TRANSPORT_NOT_SYNTHETIC, TRANSPORT_FIXTURE_INVALID, TRANSPORT_FIXTURE_MISSING)

# Root names of modules that can reach a network or another process. An object whose defining module holds any of them is refused.
NETWORK_MODULES = frozenset({"socket", "ssl", "http", "urllib", "urllib3", "requests", "httpx", "aiohttp", "ftplib", "smtplib",
                             "poplib", "imaplib", "telnetlib", "xmlrpc", "asyncio", "subprocess", "selectors", "socketserver"})
RESERVED_EXACT = frozenset({"example.com", "example.net", "example.org"})
RESERVED_TLDS = ("example", "invalid", "test")

_URL_RE = re.compile(r"^(https?)://([^/?#]*)([/?#].*)?$")
_HOST_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$")
_REL_RE = re.compile(r"^repos/example[a-z0-9-]*/[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*(?:\?[A-Za-z0-9_=&.%-]*)?$")


class TransportError(Exception):
    """Refusal at the transport boundary. Not a ValueError, so the `except ValueError` blocks of the Kiro modules never catch it."""

    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code, self.detail = code, detail


def reserved_target(url):
    """True when `url` is an http(s) URL on a reserved synthetic host, or a relative `repos/example*/...` API path."""
    if not isinstance(url, str) or not url or url != url.strip():
        return False
    if "://" not in url:
        return bool(_REL_RE.match(url)) and ".." not in url.split("/")
    m = _URL_RE.match(url)
    if not m or "@" in m.group(2) or "\\" in url:
        return False
    host = m.group(2)
    if ":" in host:
        host, _, port = host.partition(":")
        if not port.isdigit():
            return False
    host = host.lower()
    if not _HOST_RE.match(host) or host.replace(".", "").isdigit():
        return False
    if host in RESERVED_EXACT or any(host.endswith("." + r) for r in RESERVED_EXACT):
        return True
    return any(host == t or host.endswith("." + t) for t in RESERVED_TLDS)


class SyntheticResponse:
    __slots__ = ("status", "body", "headers")

    def __init__(self, status, body=b"", headers=None):
        self.status, self.body, self.headers = status, body, dict(headers or {})

    def json(self):
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            from .adapters import AdapterError  # same error the adapters.Response gives (exception class only)
            raise AdapterError("PARSE_ERROR", "INVALID_JSON", self.status)

    def __repr__(self):
        return "SyntheticResponse(%r, %d bytes)" % (self.status, len(self.body))


def _outcome(v):
    if isinstance(v, BaseException):
        return v
    if isinstance(v, str):
        v = v.encode("utf-8")
    if isinstance(v, (bytes, bytearray)):
        return SyntheticResponse(200, bytes(v))
    status = getattr(v, "status", None)
    if type(status) is not int or not 100 <= status <= 599:
        raise TransportError(TRANSPORT_FIXTURE_INVALID, "outcome must be bytes, str, a response with an int status, or an exception")
    body = getattr(v, "body", b"")
    body = body.encode("utf-8") if isinstance(body, str) else body
    headers = getattr(v, "headers", None) or {}
    if not isinstance(body, (bytes, bytearray)) or not isinstance(headers, dict):
        raise TransportError(TRANSPORT_FIXTURE_INVALID, "body must be bytes or str, headers a dict")
    return SyntheticResponse(status, bytes(body), {str(k): str(x) for k, x in headers.items()})


_KEY = object()  # private construction token; only the factory passes it
_EXTRA = weakref.WeakKeyDictionary()  # transport -> {"requests", "hook", "conditional"} (WP7.2)
_ISSUED = {}  # id(transport) -> weakref; identity of issued transports


class SyntheticTransport:
    """In-memory transport. Create it only with `synthetic_transport(...)`. Subclassing is refused."""
    __slots__ = ("_fixtures", "_cursor", "_calls", "_label", "__weakref__")

    def __init_subclass__(cls, **kw):
        raise TypeError("%s: SyntheticTransport cannot be subclassed" % TRANSPORT_NOT_SYNTHETIC)

    def __init__(self, key, fixtures, label, hook=None, conditional=False):
        if key is not _KEY:
            raise TransportError(TRANSPORT_NOT_SYNTHETIC, "use kiro_transport.synthetic_transport(...)")
        object.__setattr__(self, "_fixtures", fixtures)
        object.__setattr__(self, "_cursor", {})
        object.__setattr__(self, "_calls", [])
        object.__setattr__(self, "_label", label)
        _EXTRA[self] = {"requests": [], "hook": hook, "conditional": bool(conditional)}  # side table: the slot set is pinned by tests

    def __setattr__(self, name, value):
        raise AttributeError("SyntheticTransport is read only")

    def __delattr__(self, name):
        raise AttributeError("SyntheticTransport is read only")

    def __reduce_ex__(self, protocol):
        raise TypeError("%s: a SyntheticTransport cannot be copied or pickled" % TRANSPORT_NOT_SYNTHETIC)

    def __copy__(self):
        raise TypeError("%s: a SyntheticTransport cannot be copied" % TRANSPORT_NOT_SYNTHETIC)

    def __deepcopy__(self, memo):
        raise TypeError("%s: a SyntheticTransport cannot be copied" % TRANSPORT_NOT_SYNTHETIC)

    @property
    def simulated(self):
        return True

    @property
    def label(self):
        return self._label

    @property
    def calls(self):
        return list(self._calls)

    @property
    def requests(self):
        """WP7.2: (url, request headers) per request in order. Headers are a copy; the list is a copy."""
        return [(u, dict(h)) for u, h in _EXTRA[self]["requests"]]

    @property
    def urls(self):
        return tuple(self._fixtures)

    def __call__(self, url, headers=None):
        require_synthetic(self)
        if not reserved_target(url):
            raise TransportError(TRANSPORT_NOT_SYNTHETIC, "target is not in a reserved synthetic namespace")
        if headers is not None and (not isinstance(headers, dict) or not all(isinstance(k, str) and isinstance(v, str)
                                                                              for k, v in headers.items())):
            raise TransportError(TRANSPORT_FIXTURE_INVALID, "request headers must be a dict of str to str")
        self._calls.append(url)
        extra = _EXTRA[self]
        extra["requests"].append((url, dict(headers or {})))
        key = url if url in self._fixtures else (url.split("?", 1)[0] if "://" not in url else None)
        outs = self._fixtures.get(key) if key is not None else None
        if outs is None:
            raise TransportError(TRANSPORT_FIXTURE_MISSING, "no synthetic fixture for this URL")
        i = self._cursor.get(key, 0)
        self._cursor[key] = min(i + 1, len(outs) - 1)
        o = outs[i]
        if extra["hook"] is not None:
            extra["hook"](url, len(self._calls))  # test hook (e.g. revoke a permission between two pages); in memory only
        if isinstance(o, BaseException):
            raise o
        if extra["conditional"] and o.status == 200 and headers:
            h = {k.lower(): v for k, v in o.headers.items()}
            q = {k.lower(): v for k, v in headers.items()}
            # RFC 9110: If-None-Match wins over If-Modified-Since. A matching validator answers 304 without a body.
            hit = (q["if-none-match"] == h.get("etag")) if "if-none-match" in q else (
                "if-modified-since" in q and q["if-modified-since"] == h.get("last-modified"))
            if hit:
                return SyntheticResponse(304, b"", {k: v for k, v in o.headers.items() if k.lower() in ("etag", "last-modified")})
        return SyntheticResponse(o.status, o.body, o.headers)

    def get(self, endpoint, headers=None):
        return self(endpoint, headers)

    def __repr__(self):
        return "SyntheticTransport(label=%r, %d fixtures)" % (self._label, len(self._fixtures))


def synthetic_transport(fixtures, *, label, hook=None, conditional=False):
    """The only way to obtain a transport the Kiro adapters accept. fixtures: {url: outcome or [outcome, ...]} (see module doc)."""
    if not isinstance(label, str) or not label.strip():
        raise TransportError(TRANSPORT_FIXTURE_INVALID, "label is required")
    if not isinstance(fixtures, dict):
        raise TransportError(TRANSPORT_FIXTURE_INVALID, "fixtures must be a dict")
    table = {}
    for url, v in fixtures.items():
        if not reserved_target(url):
            raise TransportError(TRANSPORT_NOT_SYNTHETIC, "fixture host is not in a reserved synthetic namespace: %r" % (str(url)[:80],))
        seq = list(v) if isinstance(v, (list, tuple)) else [v]
        if not seq:
            raise TransportError(TRANSPORT_FIXTURE_INVALID, "empty outcome list")
        table[url] = tuple(_outcome(o) for o in seq)
    if hook is not None and not callable(hook):
        raise TransportError(TRANSPORT_FIXTURE_INVALID, "hook must be callable")
    t = SyntheticTransport(_KEY, MappingProxyType(table), label, hook, conditional)
    tid = id(t)
    _ISSUED[tid] = weakref.ref(t, lambda r, tid=tid: _ISSUED.pop(tid, None) if _ISSUED.get(tid) is r else None)
    return t


def _networked_module(mod):
    if not isinstance(mod, ModuleType):
        return True  # unknown origin: refused
    for v in vars(mod).values():
        name = v.__name__ if isinstance(v, ModuleType) else getattr(v, "__module__", None) if callable(v) else None
        if isinstance(name, str) and name.split(".", 1)[0] in NETWORK_MODULES:
            return True
    return False


def require_synthetic(transport):
    """Returns `transport` when it is an issued SyntheticTransport, else raises TransportError(TRANSPORT_NOT_SYNTHETIC)."""
    if isinstance(transport, (FunctionType, MethodType, BuiltinFunctionType, BuiltinMethodType)):
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "a function or method is not a synthetic transport")
    if type(transport) is not SyntheticTransport:  # type() is not fooled by a __class__ property or a proxy
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "not issued by synthetic_transport()")
    ref = _ISSUED.get(id(transport))
    if ref is None or ref() is not transport:
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "not issued by synthetic_transport()")
    if _networked_module(sys.modules.get(type(transport).__module__)):
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "transport module imports a network module")
    try:
        fixtures = object.__getattribute__(transport, "_fixtures")
    except AttributeError:
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "not initialised")
    if not isinstance(fixtures, MappingProxyType) or not all(reserved_target(u) for u in fixtures):
        raise TransportError(TRANSPORT_NOT_SYNTHETIC, "fixture host is not in a reserved synthetic namespace")
    return transport


def is_synthetic(transport):
    try:
        require_synthetic(transport)
    except TransportError:
        return False
    return True
