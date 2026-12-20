"""WP8-A: a guarded HTTPS transport for allowlisted sources. It is a separate module from the synthetic transport boundary.

`NetTransport` never opens a connection itself. It calls an `opener(method, url, headers, timeout, max_bytes)` that returns
`(status, headers, body)` and never follows redirects. Tests inject a fake opener. `https_opener` is the only code that touches the
network (stdlib http.client and socket; `socket` is imported lazily and no connection is made at import) and the explicit CLI collection path builds its GitHub client from `NetTransport` over this opener.

Rules enforced before and around every request (each redirect hop and each page is a request):
- HTTPS only, port 443 only, no userinfo, no fragment, no IP literal, no localhost or internal names, no control characters;
- the URL (query ignored) must equal one allowlisted endpoint, and every allowlisted endpoint must be one of the registry source's
  own `endpoints` (the registry is the ceiling; the caller can only narrow it); redirect targets and pagination links are re-validated the same way;
- the Permission Gate must return PERMITTED for ACQUIRE for the source, checked again for every request;
- a request budget (cumulative, resumable through `Budget.state()` / `Budget.from_state()`) is checked BEFORE the request, so a request that
  exceeds it is never made;
- timeout, response size limit and content-type allowlist; 304 is returned as is (conditional GET headers pass through);
- 403/429 is a safe stop: no further request is made, and the resume time comes from Retry-After or x-ratelimit-reset;
- the default opener refuses hosts that resolve to any non-public address.
- GitHub REST endpoints in the registry are relative (`repos/<owner>/<repo>/tags|releases|contents/...`). They are resolved only against
  the fixed trusted base `https://api.github.com/`, only for that REST shape, and only to endpoints the registry source lists;
  any other form (absolute URL, `..`, encoded traversal, GraphQL, other paths) is refused. Release, tag and file responses are reduced
  to the metadata the adapters use before they are returned: a release `body`, `assets`, author data and the like never leave this module;
- https_opener (built by `make_https_opener`) resolves the host once, refuses unless EVERY address is public (loopback, link-local, private,
  multicast, reserved, unspecified, shared 100.64/10, IPv4-mapped, 6to4, Teredo, NAT64 are refused), connects to that validated address
  (so DNS rebinding cannot change the target), checks the peer address, verifies the certificate against the host name with SNI, and enforces a
  total deadline over connect, headers and the whole body in addition to the per-operation timeout.
ACQUIRE alone never allows later stages: `require_stage` checks PROCESS, PUBLISH or REDISTRIBUTE on their own.
"""
import http.client
import ipaddress
import re
import time
from urllib.parse import urljoin, urlsplit

from . import __version__
from . import permission_gate as PG
from .adapters import AdapterError, Response, resume_info

CODES = ("URL_INVALID", "URL_NOT_HTTPS", "URL_INTERNAL", "URL_NOT_ALLOWED", "PERMISSION_DENIED", "BUDGET_EXHAUSTED",
         "REDIRECT_LIMIT", "REDIRECT_REJECTED", "RESPONSE_TOO_LARGE", "CONTENT_TYPE_REJECTED", "TIMEOUT", "NETWORK",
         "ACCESS_RESTRICTED", "PAGE_LIMIT", "OPENER_INVALID", "CONFIG_INVALID", "RESPONSE_INVALID", "PEER_MISMATCH")
DEFAULT_TYPES = ("application/json", "application/xml", "text/xml", "application/atom+xml", "application/rss+xml", "text/html",
                 "text/markdown")
_CTRL = re.compile(r"[\x00-\x20\x7f\\]")
_LINK_NEXT = re.compile(r'<([^>]+)>\s*;\s*rel="?next"?', re.I)


API_BASE = "https://api.github.com/"
USER_AGENT = "agentic-dev-pulse/%s (+https://github.com/nobu-13/agentic-dev-pulse)" % __version__
API_ACCEPT = "application/vnd.github+json"
API_VERSION = "2022-11-28"
_REST_SHAPE = re.compile(r"^repos/[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+/(?:tags|releases|contents/[A-Za-z0-9._/-]+)(?:\?[A-Za-z0-9._=&-]*)?$")


_DIAG_HEADERS = ("x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset", "x-ratelimit-resource", "x-ratelimit-used", "retry-after",
                 "x-github-request-id", "content-type", "server", "via")
_CREDENTIAL_HEADERS = ("authorization", "cookie", "proxy-authorization")
_DIAG_VALUE_MAX, _DIAG_TEXT_MAX, _DIAG_BODY_PARSE_MAX = 100, 300, 65536
_DIAG_CTRL = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_DIAG_SECRET = re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bBearer\s+\S{8,}|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _diag_text(v, limit):
    """Control characters removed, token-like and e-mail-like text replaced, cut to `limit` characters."""
    return _DIAG_SECRET.sub("[redacted]", _DIAG_CTRL.sub(" ", str(v))).strip()[:limit]


def safe_diagnostic(status, headers, body):
    """Minimal diagnostic of a 403/429 response for the Run State and the redacted report. Only the whitelisted headers (each cut to 100 chars), and from the
    body only a JSON `message` and `documentation_url` (each cut to 300 chars) are kept. A body that is not a JSON object (HTML, text, too large) is reduced
    to its size. Set-Cookie, Authorization, every other header and the full body are never kept."""
    import json
    rh = {str(k).lower(): v for k, v in dict(headers or {}).items()}
    out = {"status": status}
    for k in _DIAG_HEADERS:
        if k in rh:
            out[k] = _diag_text(rh[k], _DIAG_VALUE_MAX)
    body = b"" if body is None else bytes(body)
    out["body_bytes"] = len(body)
    data = None
    if 0 < len(body) <= _DIAG_BODY_PARSE_MAX:
        try:
            data = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError):
            data = None
    if isinstance(data, dict):
        for k in ("message", "documentation_url"):
            if isinstance(data.get(k), str):
                out[k] = _diag_text(data[k], _DIAG_TEXT_MAX)
    return out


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


def resolve_endpoint(endpoint):
    """Absolute https URL for a registry style relative GitHub REST path, resolved only against API_BASE. Absolute https URLs pass
    through unchanged (check_url judges them). Anything else that is not a plain REST path of the allowed shape raises URL_INVALID."""
    if not isinstance(endpoint, str) or not endpoint:
        raise NetError("URL_INVALID", "empty endpoint")
    if "://" in endpoint:
        return endpoint
    ep = endpoint
    path = ep.split("?", 1)[0]
    if ".." in ep or "//" in ep or any(seg == "." for seg in path.split("/")) or not _REST_SHAPE.match(ep):
        raise NetError("URL_INVALID", "not an allowed relative REST path")  # shape: no %, no GraphQL, no absolute or other paths
    return API_BASE + ep


def _allow_key(url):
    key, _ = check_url(resolve_endpoint(url))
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


_TAG_KEYS = ("name",)
_RELEASE_KEYS = ("tag_name", "name", "html_url", "draft", "prerelease", "published_at")
_FILE_KEYS = ("name", "path", "sha", "size", "type", "encoding", "content", "html_url")


_CONTENTS_PATH = re.compile(r"^/?repos/[^/]+/[^/]+/contents/")
_LIST_PATH = re.compile(r"^/?repos/[^/]+/[^/]+/(tags|releases)/?$")


def _body_kind(path):
    """'contents', 'tags', 'releases' or None. The contents shape is decided by the position of `contents`, never by the last path segment."""
    if _CONTENTS_PATH.match(path):
        return "contents"
    m = _LIST_PATH.match(path)
    return m.group(1) if m else None


def _github_metadata(path, body):
    """Reduces a GitHub list or content response to the fields the adapters use. A release `body`, `assets`, `author`, `body_html`
    and every other field are dropped before the data leaves the transport. Unknown shapes are refused, never passed on."""
    import json
    kind = _body_kind(path)
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise NetError("RESPONSE_INVALID", "not JSON")
    if kind == "contents":  # tested FIRST: a file or directory named `tags` or `releases` below contents/ is a file, not a tag or release list
        if isinstance(data, dict):
            out = {k: data[k] for k in _FILE_KEYS if k in data}
        elif isinstance(data, list) and all(isinstance(x, dict) for x in data):  # a directory listing: entries without content
            out = [{k: x[k] for k in _FILE_KEYS if k in x and k not in ("content", "encoding")} for x in data]
        else:
            raise NetError("RESPONSE_INVALID", "expected an object or a list of objects")
    elif kind in ("tags", "releases"):
        if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
            raise NetError("RESPONSE_INVALID", "expected a list of objects")
        if kind == "tags":
            out = [{**{k: x[k] for k in _TAG_KEYS if k in x},
                    **({"commit": {"sha": x["commit"]["sha"]}} if isinstance(x.get("commit"), dict) and "sha" in x["commit"] else {})} for x in data]
        else:
            out = [{k: x[k] for k in _RELEASE_KEYS if k in x} for x in data]
    else:
        raise NetError("RESPONSE_INVALID", "unknown api.github.com response shape")  # never pass an unreduced body on (a release body could be in it)
    return json.dumps(out, separators=(",", ":"), sort_keys=True).encode("utf-8")


class NetTransport:
    """Call signature matches the other clients: t(url, headers=None) and t.get(url, headers=None) return adapters.Response."""

    def __init__(self, source_id, registry, endpoints, opener, budget, *, now=None, timeout=10, max_bytes=2_000_000,
                 content_types=DEFAULT_TYPES, max_redirects=3, clock=time.time, entry_prefixes=()):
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
        # WP10: registry `entry_pages` of a source (https prefix of per-entry Markdown pages). One page is one GET that passes the same guard, Permission Gate and Budget.
        self.entry_prefixes = tuple(entry_prefixes or ())
        for pre in self.entry_prefixes:
            k, _ = check_url(pre)
            if not pre.endswith("/") or k != pre:
                raise NetError("CONFIG_INVALID", "entry prefix must be a normalized https URL ending in /")
        if self.entry_prefixes and reg_keys is not None and not self._registry_entry_prefixes(registry, source_id) >= set(self.entry_prefixes):
            raise NetError("CONFIG_INVALID", "entry prefix is not an entry_pages prefix of the registry source")
        self.content_types = tuple(t.lower() for t in content_types)
        self.stopped = None  # {"status", "resume_at_epoch", "source"} after a 403/429
        self.stop_detail = None  # {"url", "retry_after", "diagnostic"} of that response, for net_state.persist_stop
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
                pass  # not a valid https URL or an allowed REST path: it can never be fetched by this transport
        return frozenset(keys)

    @staticmethod
    def _registry_entry_prefixes(registry, source_id):
        try:
            return {registry.get(source_id)["entry_pages"]["url_prefix"]}
        except (KeyError, AttributeError, TypeError):
            return set()

    def is_entry_url(self, url):
        """True for an https `<prefix><path>.md` page below one of this transport's entry prefixes (no query, no fragment, no `..`)."""
        try:
            key, parts = check_url(resolve_endpoint(url))
        except NetError:
            return False
        if parts.query or parts.fragment or ".." in key:
            return False
        return any(key.startswith(pre) and key.endswith(".md") and len(key) > len(pre) + 3 for pre in self.entry_prefixes)

    def _permitted(self, url):
        return _allow_key(url) in self.allowed or self.is_entry_url(url)

    def requests_left(self):
        return self.budget.remaining()

    def get(self, url, headers=None):
        return self(url, headers)

    @staticmethod
    def _request_headers(url, hdrs):
        """The caller's headers (conditional GET etc.) plus the default identification of every hop and page. The User-Agent is always ours (the caller cannot blank
        or replace it); Authorization, Cookie and Proxy-Authorization are dropped on every hop, the first included; Accept and the API version are set for api.github.com unless the caller chose them. No credential header is ever added here."""
        out = {k: v for k, v in hdrs.items() if k.lower() not in ("user-agent",) + _CREDENTIAL_HEADERS}
        out["User-Agent"] = USER_AGENT
        if urlsplit(url).hostname == "api.github.com":
            low = {k.lower() for k in out}
            if "accept" not in low:
                out["Accept"] = API_ACCEPT
            if "x-github-api-version" not in low:
                out["X-GitHub-Api-Version"] = API_VERSION
        return out

    def _guard(self, url):
        if self.stopped:
            err = NetError("ACCESS_RESTRICTED", "stopped after HTTP %d" % self.stopped["status"])
            err.resume = self.stopped
            raise err
        if not self._permitted(url):
            raise NetError("URL_NOT_ALLOWED", "not an allowlisted endpoint")
        d = PG.acquire_allowed(self.source_id, self.registry, self.now)
        if not d:
            raise NetError("PERMISSION_DENIED", d.code)
        self.budget.take()  # before the request; raises when nothing is left

    def __call__(self, url, headers=None):
        if headers is not None and not (isinstance(headers, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in headers.items())):
            raise NetError("CONFIG_INVALID", "headers must be a dict of str to str")
        hdrs = dict(headers or {})
        url = resolve_endpoint(url)  # relative registry endpoints become API_BASE URLs; absolute ones are unchanged
        for hop in range(self.max_redirects + 1):
            self._guard(url)
            self.requests.append(url)
            try:
                out = self.opener("GET", url, self._request_headers(url, hdrs), self.timeout, self.max_bytes)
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
                self.stop_detail = {"url": url, "retry_after": rh.get("retry-after"), "diagnostic": safe_diagnostic(status, rh, body)}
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
                    if not self._permitted(url):
                        raise NetError("URL_NOT_ALLOWED", "redirect target")
                except NetError as e:
                    raise NetError("REDIRECT_REJECTED", e.code)
                hdrs = {k: v for k, v in hdrs.items() if k.lower() not in _CREDENTIAL_HEADERS}
                continue
            if len(body) > self.max_bytes:
                raise NetError("RESPONSE_TOO_LARGE", "over %d bytes" % self.max_bytes)
            if 200 <= status < 300 and body:
                ctype = rh.get("content-type", "").split(";", 1)[0].strip().lower()
                if ctype not in self.content_types:
                    raise NetError("CONTENT_TYPE_REJECTED", ctype or "missing")
            if status == 200 and body and urlsplit(url).hostname == "api.github.com":
                body = _github_metadata(urlsplit(url).path, body)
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


def public_address(ip):
    """True only for a globally routable unicast address. IPv4-mapped, 6to4 and Teredo forms are judged by the IPv4 they carry."""
    if isinstance(ip, str):
        ip = ipaddress.ip_address(ip.split("%")[0])
    if ip.version == 6:
        for emb in (ip.ipv4_mapped, ip.sixtofour, ip.teredo[1] if ip.teredo else None):
            if emb is not None and not public_address(emb):
                return False
        if ip in ipaddress.ip_network("64:ff9b::/96") or ip in ipaddress.ip_network("64:ff9b:1::/48"):
            return False  # NAT64 can reach private IPv4 space
    # is_global is False for loopback, link-local, private (incl. 240/4), unspecified, reserved and shared 100.64/10 addresses
    return ip.is_global and not ip.is_multicast


def _default_resolve(host):
    import socket
    return [i[4][0] for i in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)]


def _default_connect(ip, port, timeout):
    import socket
    return socket.create_connection((ip, port), timeout)


def _select_wait(sock, want_write, timeout):
    import select
    (select.select([], [sock], [], timeout) if want_write else select.select([sock], [], [], timeout))


def make_https_opener(resolve=None, connect=None, context=None, clock=time.monotonic, total_timeout=30, wait=None):
    """Builds an opener(method, url, headers, timeout, max_bytes). `resolve(host) -> [ip str]`, `connect(ip, port, timeout) -> socket`
    and `context` (an ssl.SSLContext, default ssl.create_default_context(), which verifies certificate and host name) can be replaced by
    synthetic ones in tests. The host is resolved ONCE per request; all addresses must be public; the socket goes to a validated
    address and the peer address is compared; the deadline `total_timeout` covers connect, handshake (driven non-blocking, `wait(sock, want_write, timeout)`
    replaceable in tests), headers and body."""
    resolve, connect, wait = resolve or _default_resolve, connect or _default_connect, wait or _select_wait

    def opener(method, url, headers, timeout, max_bytes):
        import ssl
        p = urlsplit(url)
        host = p.hostname
        deadline = clock() + total_timeout

        def left():
            r = deadline - clock()
            if r <= 0:
                raise TimeoutError("total deadline exceeded")
            return min(r, timeout)

        addrs = [str(ipaddress.ip_address(a.split("%")[0])) for a in resolve(host)]
        if not addrs or not all(public_address(a) for a in addrs):
            raise NetError("URL_INTERNAL", "host resolves to a non-public address")
        ctx = context or ssl.create_default_context()
        if ctx.verify_mode != ssl.CERT_REQUIRED or not ctx.check_hostname:
            raise NetError("CONFIG_INVALID", "certificate verification must stay enabled")
        raw, last = None, None
        for ip in addrs:  # only addresses that passed the check above are ever connected to
            try:
                raw = connect(ip, 443, left())
            except OSError as e:
                last = e
                continue
            peer = raw.getpeername()[0] if hasattr(raw, "getpeername") else ip
            if str(ipaddress.ip_address(peer.split("%")[0])) != ip:
                raw.close()
                raise NetError("PEER_MISMATCH", "connected address differs from the validated address")
            break
        if raw is None:
            raise last or OSError("no address")
        try:
            sock = ctx.wrap_socket(raw, server_hostname=host, do_handshake_on_connect=False)  # SNI and certificate check against the host name
            sock.settimeout(0.0)  # non-blocking: the handshake is driven below, under the total deadline
            while True:
                try:
                    sock.do_handshake()
                    break
                except ssl.SSLWantReadError:
                    wait(sock, False, left())  # left() raises TimeoutError once the total deadline has passed
                except ssl.SSLWantWriteError:
                    wait(sock, True, left())
        except BaseException:
            raw.close()
            raise

        class Conn(http.client.HTTPSConnection):
            def connect(self):
                self.sock = sock

        conn = Conn(host, 443, timeout=timeout, context=ctx)
        try:
            sock.settimeout(left())
            conn.request(method, (p.path or "/") + ("?" + p.query if p.query else ""), headers=headers)
            sock.settimeout(left())
            r = conn.getresponse()
            chunks, got = [], 0
            while got < max_bytes + 1:
                sock.settimeout(left())
                c = r.read1(min(8192, max_bytes + 1 - got))  # one receive per call, so the deadline is checked between receives
                if not c:
                    break
                chunks.append(c)
                got += len(c)
            return r.status, dict(r.getheaders()), b"".join(chunks)
        finally:
            conn.close()

    return opener


https_opener = make_https_opener()
