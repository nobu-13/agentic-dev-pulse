"""WP8-A: a guarded HTTPS transport for allowlisted sources. It is a separate module from the synthetic transport boundary.

`NetTransport` never opens a connection itself. It calls an `opener(method, url, headers, timeout, max_bytes)` that returns
`(status, headers, body)` and never follows redirects. Tests inject a fake opener. `https_opener` is the only code that touches the
network (stdlib http.client and socket; `socket` is imported lazily and no connection is made at import) and nothing in the repo wires it to a registered source yet.

Rules enforced before and around every request (each redirect hop and each page is a request):
- HTTPS only, port 443 only, no userinfo, no fragment, no IP literal, no localhost or internal names, no control characters;
- the URL (query ignored) must equal one allowlisted endpoint, and every allowlisted endpoint must be one of the registry source's
  own `endpoints` (the registry is the ceiling; the caller can only narrow it); redirect targets and pagination links are re-validated the same way;
- the Permission Gate must return PERMITTED for ACQUIRE for the source, checked again for every request;
- a request budget (cumulative, resumable through `Budget.state()` / `Budget.from_state()`) is checked BEFORE the request, so a request that
  exceeds it is never made;
- timeout, response size limit and content-type allowlist; 304 is returned as is (conditional GET headers pass through);
- 403/429 is a safe stop: no further request is made, and the resume time comes from Retry-After or x-ratelimit-reset;
- the default opener refuses hosts that resolve to private, loopback, link-local, reserved or multicast addresses.
ACQUIRE alone never allows later stages: `require_stage` checks PROCESS, PUBLISH or REDISTRIBUTE on their own.
"""
import http.client
import ipaddress
import re
import time
from urllib.parse import urljoin, urlsplit

from . import permission_gate as PG
from .adapters import AdapterError, Response, resume_info

CODES = ("URL_INVALID", "URL_NOT_HTTPS", "URL_INTERNAL", "URL_NOT_ALLOWED", "PERMISSION_DENIED", "BUDGET_EXHAUSTED",
         "REDIRECT_LIMIT", "REDIRECT_REJECTED", "RESPONSE_TOO_LARGE", "CONTENT_TYPE_REJECTED", "TIMEOUT", "NETWORK",
         "ACCESS_RESTRICTED", "PAGE_LIMIT", "OPENER_INVALID", "CONFIG_INVALID")
DEFAULT_TYPES = ("application/json", "application/xml", "text/xml", "application/atom+xml", "application/rss+xml", "text/html")
_CTRL = re.compile(r"[\x00-\x20\x7f\\]")
_LINK_NEXT = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?', re.I)


class NetError(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code, self.detail = code, detail
        self.resume = None


def _internal_host(host):
    h = host.strip("[]").lower().rstrip(".")
    if h in ("localhost", "") or h.endswith((".localhost", ".local", ".internal", ".lan", ".home", ".corp")) or "." not in h:
        return True
    try:
        ipaddress.ip_address(h)
    except ValueError:
        return h.replace(".", "").isdigit()  # numeric-looking host (decimal or partial IPv4 form)
    return True  # any IP literal is refused


def check_url(url):
    """Returns (normalized url without query/fragment for matching, parts). Raises NetError. No network and no resolution."""
    if not isinstance(url, str) or not url or _CTRL.search(url):
        raise NetError("URL_INVALID", "empty or contains control characters, spaces or backslashes")
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError:
        raise NetError("URL_INVALID", "unparseable")
    if p.scheme.lower() != "https":
        raise NetError("URL_NOT_HTTPS", "only https is allowed")
    if not p.hostname or p.username is not None or p.password is not None or "@" in p.netloc:
        raise NetError("URL_INVALID", "host missing or userinfo present")
    if p.fragment:
        raise NetError("URL_INVALID", "fragment not allowed")
    if port not in (None, 443):
        raise NetError("URL_INVALID", "port not allowed")
    if _internal_host(p.hostname):
        raise NetError("URL_INTERNAL", "internal name or IP literal")
    return "https://%s%s" % (p.hostname.lower(), p.path or "/"), p


def _allow_key(url):
    key, _ = check_url(url)
    return key


class Budget:
    """Cumulative request budget. `state()` returns a plain dict to persist; `from_state` resumes it."""

    def __init__(self, max_requests, used=0):
        if type(max_requests) is not int or max_requests < 0 or type(used) is not int or used < 0:
            raise NetError("CONFIG_INVALID", "budget must be non-negative ints")
        self.max_requests, self.used = max_requests, used

    @classmethod
    def from_state(cls, st):
        return cls(st["max_requests"], st["used"])

    def state(self):
        return {"max_requests": self.max_requests, "used": self.used}

    def remaining(self):
        return self.max_requests - self.used

    def take(self):
        if self.remaining() <= 0:
            raise NetError("BUDGET_EXHAUSTED", "no request left; none was made")
        self.used += 1


class NetTransport:
    """Call signature matches the other clients: t(url, headers=None) and t.get(url, headers=None) return adapters.Response."""

    def __init__(self, source_id, registry, endpoints, opener, budget, *, now=None, timeout=10, max_bytes=2_000_000,
                 content_types=DEFAULT_TYPES, max_redirects=3, clock=time.time):
        if not callable(opener):
            raise NetError("OPENER_INVALID", "opener must be callable")
        if not isinstance(endpoints, (list, tuple)) or not endpoints:
            raise NetError("CONFIG_INVALID", "endpoints must be a non-empty list")
        if not isinstance(budget, Budget):
            raise NetError("CONFIG_INVALID", "budget must be a Budget")
        self.source_id, self.registry, self.opener, self.budget, self.now = source_id, registry, opener, budget, now
        self.allowed = frozenset(_allow_key(e) for e in endpoints)
        reg_keys = self._registry_keys(registry, source_id)
        if reg_keys is not None and not self.allowed <= reg_keys:
            raise NetError("CONFIG_INVALID", "endpoint is not an endpoint of the registry source")
        self.timeout, self.max_bytes, self.max_redirects, self.clock = timeout, max_bytes, max_redirects, clock
        self.content_types = tuple(t.lower() for t in content_types)
        self.stopped = None  # {"status", "resume_at_epoch", "source"} after a 403/429
        self.requests = []  # urls actually passed to the opener

    @staticmethod
    def _registry_keys(registry, source_id):
        """Match keys of the registry source's https endpoints. None when the source is unknown (the Permission Gate then denies every request)."""
        try:
            eps = registry.get(source_id)["endpoints"]
        except (KeyError, AttributeError, TypeError):
            return None
        keys = set()
        for e in eps:
            try:
                keys.add(_allow_key(e))
            except NetError:
                pass  # not a valid https URL (for example a GitHub API path): it can never be fetched by this transport
        return frozenset(keys)

    def requests_left(self):
        return self.budget.remaining()

    def get(self, url, headers=None):
        return self(url, headers)

    def _guard(self, url):
        if self.stopped:
            err = NetError("ACCESS_RESTRICTED", "stopped after HTTP %d" % self.stopped["status"])
            err.resume = self.stopped
            raise err
        if _allow_key(url) not in self.allowed:
            raise NetError("URL_NOT_ALLOWED", "not an allowlisted endpoint")
        d = PG.acquire_allowed(self.source_id, self.registry, self.now)
        if not d:
            raise NetError("PERMISSION_DENIED", d.code)
        self.budget.take()  # before the request; raises when nothing is left

    def __call__(self, url, headers=None):
        if headers is not None and not (isinstance(headers, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in headers.items())):
            raise NetError("CONFIG_INVALID", "headers must be a dict of str to str")
        hdrs = dict(headers or {})
        for hop in range(self.max_redirects + 1):
            self._guard(url)
            self.requests.append(url)
            try:
                out = self.opener("GET", url, dict(hdrs), self.timeout, self.max_bytes)
            except TimeoutError:
                raise NetError("TIMEOUT", "request timed out")
            except (OSError, http.client.HTTPException) as e:
                raise NetError("NETWORK", type(e).__name__)
            try:
                status, rh, body = out
                rh = {str(k).lower(): str(v) for k, v in dict(rh or {}).items()}
                body = b"" if body is None else bytes(body)
                assert type(status) is int
            except (TypeError, ValueError, AssertionError):
                raise NetError("OPENER_INVALID", "opener must return (int status, headers, body)")
            if status in (403, 429):
                self.stopped = {"status": status, **resume_info(rh, self.clock())}
                err = NetError("ACCESS_RESTRICTED", "HTTP %d" % status)
                err.resume = self.stopped
                raise err
            if status in (301, 302, 303, 307, 308):
                loc = rh.get("location")
                if not loc:
                    raise NetError("REDIRECT_REJECTED", "no Location")
                if hop >= self.max_redirects:
                    raise NetError("REDIRECT_LIMIT", "too many redirects")
                try:
                    url = urljoin(url, loc)
                    if _allow_key(url) not in self.allowed:
                        raise NetError("URL_NOT_ALLOWED", "redirect target")
                except NetError as e:
                    raise NetError("REDIRECT_REJECTED", e.code)
                hdrs = {k: v for k, v in hdrs.items() if k.lower() not in ("authorization", "cookie")}
                continue
            if len(body) > self.max_bytes:
                raise NetError("RESPONSE_TOO_LARGE", "over %d bytes" % self.max_bytes)
            if 200 <= status < 300 and body:
                ctype = rh.get("content-type", "").split(";", 1)[0].strip().lower()
                if ctype not in self.content_types:
                    raise NetError("CONTENT_TYPE_REJECTED", ctype or "missing")
            return Response(status, body, rh)
        raise NetError("REDIRECT_LIMIT", "too many redirects")

    def pages(self, url, headers=None, max_pages=10):
        """Follows rel="next" Link headers. Every next URL passes the same checks as any request. Returns the list of responses."""
        out = []
        while url:
            if len(out) >= max_pages:
                raise NetError("PAGE_LIMIT", "more pages than max_pages")
            r = self(url, headers)
            out.append(r)
            m = _LINK_NEXT.search(r.headers.get("link", ""))
            url = urljoin(url, m.group(1)) if m and r.status == 200 else None
        return out


def conditional_headers(etag=None, last_modified=None):
    h = {}
    if etag:
        h["If-None-Match"] = etag
    if last_modified:
        h["If-Modified-Since"] = last_modified
    return h


def to_adapter_error(e):
    """Maps a NetError to the AdapterError the adapters already handle (403/429 keeps its resume info)."""
    kind = "ACCESS_RESTRICTED" if e.code == "ACCESS_RESTRICTED" else "ENDPOINT_NOT_ALLOWED" if e.code in (
        "URL_NOT_ALLOWED", "PERMISSION_DENIED", "BUDGET_EXHAUSTED") else "NETWORK"
    err = AdapterError(kind, e.code, e.resume["status"] if e.resume else None)
    err.resume = e.resume
    return err


def require_stage(source_id, stage, registry, now=None):
    """Downstream stage check. Raises NetError(PERMISSION_DENIED) unless that stage itself is PERMITTED (no inheritance from ACQUIRE)."""
    d = PG.permit(source_id, stage, registry, now)
    if not d:
        raise NetError("PERMISSION_DENIED", "%s:%s" % (stage, d.code))
    return d


def https_opener(method, url, headers, timeout, max_bytes):
    """The only network code. Refuses hosts resolving to non-global addresses, never follows redirects, reads at most max_bytes + 1."""
    import socket
    p = urlsplit(url)
    for info in socket.getaddrinfo(p.hostname, 443, type=socket.SOCK_STREAM):
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise NetError("URL_INTERNAL", "host resolves to a non-global address")
    conn = http.client.HTTPSConnection(p.hostname, 443, timeout=timeout)
    try:
        conn.request(method, (p.path or "/") + ("?" + p.query if p.query else ""), headers=headers)
        r = conn.getresponse()
        return r.status, dict(r.getheaders()), r.read(max_bytes + 1)
    finally:
        conn.close()
