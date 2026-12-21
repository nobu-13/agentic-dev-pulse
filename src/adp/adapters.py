"""Adapters: fetch and parse one source into candidates. No network code lives here except GhApiClient.

Every request goes through EndpointGuard, which rejects anything outside the registry `endpoints`.
Raw and normalized text stay on the Candidate object (in memory) and are written only by PrivateStore.
"""
import base64
import json
import re
import subprocess
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import timezone
from typing import Optional
from urllib.parse import urlsplit

from .util import canonical_json, canonical_key, make_update_id, normalize_text, sha256_bytes, sha256_text


def assert_read_only_args(args):
    """READ_ONLY_POLICY guard for a command line about to be run. Raises AdapterError(CLIENT_REFUSED) for any `git push`
    and for any `gh api` call whose method is not GET (an explicit --method or -X other than GET, or request fields
    such as -f/-F/--input, which make gh switch to POST). It is application code only: it cannot stop anything run
    outside adp.cli, and it is not a platform permission."""
    args = [str(a) for a in args]
    if "push" in args and args and args[0] in ("git", "git.exe"):
        raise AdapterError("CLIENT_REFUSED", "READ_ONLY_POLICY")
    if args[:2] == ["gh", "api"]:
        refuse = AdapterError("CLIENT_REFUSED", "READ_ONLY_POLICY")
        i = 2
        while i < len(args):
            a = args[i]
            i += 1
            if a == "--":
                break
            if a.startswith("--"):
                name, eq, val = a.partition("=")
                if name in ("--field", "--raw-field", "--input"):
                    raise refuse
                if name == "--method":
                    if not eq:
                        val, i = (args[i] if i < len(args) else ""), i + 1
                    if val.upper() != "GET":
                        raise refuse
            elif a.startswith("-") and len(a) > 1:
                # short option cluster, e.g. -X POST, -XPOST, -fa=b, -Fa=b, -ifa=b. Value-taking options end the scan.
                for j, ch in enumerate(a[1:], 1):
                    if ch in "fF":
                        raise refuse
                    if ch == "X":
                        val = a[j + 1:]
                        if not val:
                            val, i = (args[i] if i < len(args) else ""), i + 1
                        if val.upper() != "GET":
                            raise refuse
                        break
                    if ch in "HqtpR":
                        break
    return args


def read_only_runner(runner):
    """Wrap a runner so that it can only ever receive read-only command lines (assert_read_only_args)."""
    def guarded(args):
        return runner(assert_read_only_args(args))
    return guarded


class AdapterError(Exception):
    """kind: ENDPOINT_NOT_ALLOWED, HTTP_ERROR, ACCESS_RESTRICTED, PARSE_ERROR, NETWORK, CLIENT_REFUSED, SOURCE_NOT_ALLOWED."""

    def __init__(self, kind, message_code, http_status=None):
        super().__init__("%s/%s" % (kind, message_code))
        self.kind, self.message_code, self.http_status = kind, message_code, http_status
        self.resume = None  # for 403/429: when requests may resume (Retry-After or x-ratelimit-reset), else None


@dataclass
class Response:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)

    def json(self):
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise AdapterError("PARSE_ERROR", "INVALID_JSON", self.status)


@dataclass
class Candidate:
    update_id: str
    kind: str
    source_id: str
    canonical_key: str
    url: str
    title: str
    version: Optional[str]
    published: Optional[str]
    content_sha256: str
    raw_sha256: Optional[str]
    release_status: str = "unknown"
    origin: str = "AUTO"
    http_status: Optional[int] = None
    text: str = field(default="", repr=False)  # private: never serialized into public outputs
    commit_sha: Optional[str] = None  # tag candidates: the commit the tag points to (from the tags API)

    def public(self):
        """Identifiers and hashes only."""
        return {"update_id": self.update_id, "kind": self.kind, "source_id": self.source_id,
                "canonical_key": self.canonical_key, "url": self.url, "version": self.version,
                "published": self.published, "content_sha256": self.content_sha256,
                "release_status": self.release_status, "origin": self.origin}


# Inventory scope of one fetched source. Only the first two may support a NO_UPDATES conclusion.
EXHAUSTIVE_SCOPES = ("COMPLETE_HISTORY", "INCREMENTAL_REACHED_KNOWN")
SCOPES = EXHAUSTIVE_SCOPES + ("LIMITED", "INCOMPLETE")
_SCOPE_RANK = {"COMPLETE_HISTORY": 0, "INCREMENTAL_REACHED_KNOWN": 1, "LIMITED": 2, "INCOMPLETE": 3}


@dataclass
class AdapterResult:
    source_id: str
    candidates: list
    requests: list
    scope: str = "COMPLETE_HISTORY"
    pages: int = 0


class AdapterPartial(AdapterError):
    """A paged fetch failed after some pages were read. `partial` holds what was read (scope INCOMPLETE).
    The source counts as FAILED, so the package can never conclude NO_UPDATES from it."""

    def __init__(self, kind, message_code, http_status, partial):
        super().__init__(kind, message_code, http_status)
        self.partial = partial


API_HOST = "api.github.com"


def next_link(headers):
    """Returns the rel="next" URL of a GitHub Link header as a relative REST path, or None."""
    link = {str(k).lower(): v for k, v in (headers or {}).items()}.get("link")
    if not link:
        return None
    for part in link.split(","):
        m = re.match(r'\s*<([^>]+)>\s*;\s*rel="next"', part)
        if m:
            u = urlsplit(m.group(1))
            if u.scheme != "https" or (u.hostname or "").lower() != API_HOST:
                raise AdapterError("PARSE_ERROR", "BAD_NEXT_LINK")
            return u.path.lstrip("/") + ("?" + u.query if u.query else "")
    return None


def rebase_next(link, endpoint):
    """GitHub may answer with /repositories/<id>/<name>?page=N for a repos/<owner>/<repo>/<name> request.
    Accept only that form or the same path, and keep the registry path: only the query (the cursor) is taken."""
    path, _, query = link.partition("?")
    base = _path_only(endpoint)
    last = base.rsplit("/", 1)[-1]
    if path != base and not re.match(r"^repositories/\d+/%s$" % re.escape(last), path):
        raise AdapterError("ENDPOINT_NOT_ALLOWED", "NEXT_LINK_OUTSIDE_ENDPOINT")
    return base + ("?" + query if query else "")


def _rate_remaining(headers):
    v = {str(k).lower(): x for k, x in (headers or {}).items()}.get("x-ratelimit-remaining")
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


DEFAULT_MIN_INTERVAL_S = 1
MUTATING_MIN_INTERVAL_S = 1  # GitHub best practice: wait at least one second between mutating requests (POST, PATCH, PUT, DELETE)


def resume_info(headers, now_epoch):
    """When a 403/429 allows requests again, from Retry-After (seconds or an HTTP date) or x-ratelimit-reset (epoch seconds).
    Returns {"resume_at_epoch", "source"} or {"resume_at_epoch": None, "source": "UNKNOWN"}. Never guesses a time."""
    h = {str(k).lower(): v for k, v in (headers or {}).items()}
    ra = h.get("retry-after")
    if ra is not None:
        try:
            return {"resume_at_epoch": int(now_epoch) + max(0, int(str(ra).strip())), "source": "retry-after"}
        except ValueError:
            try:
                from email.utils import parsedate_to_datetime
                dt = parsedate_to_datetime(str(ra))
                if dt.tzinfo is None:  # '-0000' or no zone means UTC, never the local time zone
                    dt = dt.replace(tzinfo=timezone.utc)
                return {"resume_at_epoch": int(dt.timestamp()), "source": "retry-after"}
            except (TypeError, ValueError):
                pass
    rs = h.get("x-ratelimit-reset")
    try:
        return {"resume_at_epoch": int(str(rs).strip()), "source": "x-ratelimit-reset"}
    except (TypeError, ValueError):
        return {"resume_at_epoch": None, "source": "UNKNOWN"}


class MutatingPacer:
    """Spacing for mutating requests (create branch, commit, pull request). Test-only helper: nothing in this repository performs
    a real delivery with it. wait() sleeps until min_interval_s has passed since the previous mutating request."""

    def __init__(self, min_interval_s=MUTATING_MIN_INTERVAL_S, clock=time.monotonic, sleep=time.sleep):
        self.min_interval_s, self.clock, self.sleep, self._last = min_interval_s, clock, sleep, None

    def wait(self):
        if self._last is not None:
            gap = self.min_interval_s - (self.clock() - self._last)
            if gap > 0:
                self.sleep(gap)
        self._last = self.clock()


def pace_client(client, min_interval_s=DEFAULT_MIN_INTERVAL_S):
    """Wait before the next request when the client can pace itself (GhApiClient). Synthetic test clients cannot and never wait."""
    pace = getattr(client, "pace", None)
    if callable(pace):
        pace(min_interval_s)


def get_all_pages(client, endpoint, max_pages=20):
    """Read-only helper for lists (used by remote state). Returns the concatenated JSON lists.
    Any failure or a hit page cap raises AdapterError: callers must never treat a truncated list as complete."""
    out, nxt, pages = [], endpoint + ("&" if "?" in endpoint else "?") + "per_page=100", 0
    while nxt:
        pace_client(client)
        resp = client.get(nxt)
        if resp.status != 200:
            raise AdapterError("HTTP_ERROR" if resp.status not in (403, 429) else "ACCESS_RESTRICTED",
                               "HTTP_%d" % resp.status, resp.status)
        data = resp.json()
        if not isinstance(data, list):
            raise AdapterError("PARSE_ERROR", "EXPECTED_LIST", resp.status)
        out += data
        pages += 1
        nxt = next_link(resp.headers)
        if nxt and pages >= max_pages:
            raise AdapterError("HTTP_ERROR", "PAGE_CAP_REACHED")
        if nxt and _rate_remaining(resp.headers) == 0:
            raise AdapterError("ACCESS_RESTRICTED", "RATE_LIMIT_EXHAUSTED", resp.status)
    return out


def _path_only(endpoint):
    return endpoint.split("?", 1)[0].split("#", 1)[0]


class EndpointGuard:
    """Wraps a client. Only exact registry endpoints (query string ignored) may be requested."""

    def __init__(self, client, source):
        self.client, self.source = client, source
        self.allowed = {_path_only(e) for e in source["endpoints"]}
        self.requests = []
        self.restricted = None  # set by the first 403/429: {"status", "resume_at_epoch", "source"}; no request is made after it
        self.max_requests = source["rate_limit"]["self_imposed"]["max_requests_per_run"]
        self.min_interval_s = source["rate_limit"]["self_imposed"].get("min_interval_s", 0)

    def budget_exhausted(self):
        """True when the client owns a request budget and nothing is left of it."""
        rem = getattr(self.client, "budget_remaining", None)
        left = rem() if rem is not None else None
        return left is not None and left <= 0

    def get(self, endpoint):
        if _path_only(endpoint) not in self.allowed:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", "ENDPOINT_NOT_IN_REGISTRY")
        if self.restricted:
            err = AdapterError("ACCESS_RESTRICTED", "STOPPED_AFTER_HTTP_%d" % self.restricted["status"], self.restricted["status"])
            err.resume = self.restricted
            raise err
        if len(self.requests) >= self.max_requests:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXCEEDED")
        pre = getattr(self.client, "check_budget", None)  # a client that owns a request budget refuses BEFORE the request is recorded
        if pre is not None:
            pre(endpoint)
        self.requests.append(_path_only(endpoint))
        pace_client(self.client, self.min_interval_s)  # production clients wait here; synthetic test clients have no pace() and do not wait
        resp = self.client.get(endpoint)
        if resp.status in (403, 429):
            self.restricted = {"status": resp.status, **resume_info(resp.headers, time.time())}
            err = AdapterError("ACCESS_RESTRICTED", "HTTP_%d" % resp.status, resp.status)
            err.resume = self.restricted
            raise err
        if resp.status >= 400 or resp.status < 200:
            raise AdapterError("HTTP_ERROR", "HTTP_%d" % resp.status, resp.status)
        return resp


class GhApiClient:
    """Production client: `gh api` REST only (GET). GraphQL is refused. The runner is injectable for tests."""

    CONDITIONAL_HEADERS = ("if-none-match", "if-modified-since")  # the only request headers a caller may add (WP8-B conditional GET)

    def __init__(self, runner=None, include_headers=False, clock=time.monotonic, sleep=time.sleep, diagnostics=None):
        """include_headers=True adds `gh api -i` so Link and x-ratelimit-* headers reach the paginator.
        clock and sleep are injectable so the registry `min_interval_s` can be tested without waiting.
        diagnostics (optional, default None = no change): called as diagnostics(status, headers, body, stderr) for every failed call (gh exit code not 0)
        before the body is dropped, so a caller can keep a scrubbed 403/429 diagnostic. It never changes the returned Response."""
        self.runner = read_only_runner(runner or self._run)
        self.include_headers = include_headers
        self.diagnostics = diagnostics
        self.clock, self.sleep, self._last = clock, sleep, None

    def pace(self, min_interval_s):
        """Wait until at least `min_interval_s` seconds have passed since the previous request finished (serial requests only)."""
        if self._last is not None and min_interval_s and min_interval_s > 0:
            wait = min_interval_s - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)

    @staticmethod
    def _run(args, input=None):
        p = subprocess.run(args, capture_output=True, timeout=60, input=input)
        return p.returncode, p.stdout, p.stderr

    def get(self, endpoint, request_headers=None):
        """request_headers (optional, default None = the unchanged command line): a dict limited to If-None-Match and If-Modified-Since, sent as `-H`.
        Any other header, or a value with a control character, is refused (CLIENT_REFUSED). Credentials can never be passed this way."""
        ep = endpoint.lstrip("/")
        if "graphql" in ep.lower() or ep.startswith("http") or ".." in ep or not re.match(r"^[A-Za-z0-9._/%?=&-]+$", ep):
            raise AdapterError("CLIENT_REFUSED", "ONLY_REST_PATHS")
        extra = []
        for k, v in (request_headers or {}).items():
            if not isinstance(k, str) or not isinstance(v, str) or k.lower() not in self.CONDITIONAL_HEADERS or not v or re.search(r"[\x00-\x1f\x7f]", v):
                raise AdapterError("CLIENT_REFUSED", "HEADER_NOT_ALLOWED")
            extra += ["-H", "%s: %s" % (k, v)]
        args = ["gh", "api", "--method", "GET"] + (["-i"] if self.include_headers else []) + extra + [ep]
        try:
            code, out, err = self.runner(args)
        finally:
            self._last = self.clock()
        status, headers, body = 200, {}, out
        if self.include_headers and out.startswith(b"HTTP/"):
            status, headers, body = self._split(out)
        if code == 0:
            return Response(status if self.include_headers and status else 200, body, headers)
        m = re.search(rb"HTTP (\d{3})", err or b"")
        status = int(m.group(1)) if m else (status if status != 200 else 0)
        if status == 0:
            raise AdapterError("NETWORK", "GH_API_FAILED")
        if self.diagnostics is not None:
            self.diagnostics(status, headers, body, err)
        return Response(status, b"", headers)

    @staticmethod
    def _split(out):
        head, _, body = out.partition(b"\r\n\r\n")
        if not _:
            head, _, body = out.partition(b"\n\n")
        lines = head.decode("latin-1").splitlines()
        m = re.match(r"HTTP/\S+\s+(\d{3})", lines[0])
        headers = {}
        for ln in lines[1:]:
            k, sep, v = ln.partition(":")
            if sep:
                headers[k.strip().lower()] = v.strip()
        return (int(m.group(1)) if m else 0), headers, body


# ----------------------------------------------------------------------- GitHub

PRERELEASE_TAG_RE = re.compile(r"^v?\d+(\.\d+){1,3}-[0-9A-Za-z][0-9A-Za-z.-]*$")
# Wider form for packages that opt in (Kiro): PEP 440 style suffixes (v1.0.0a0, 1.0.0rc1) and a name prefix (kirocrew-client-v1.0.0a0).
PRERELEASE_TAG_RE_WIDE = re.compile(r"^(?:[A-Za-z][0-9A-Za-z._-]*-)?v?\d+(\.\d+){1,3}(?:-[0-9A-Za-z][0-9A-Za-z.-]*|(?:a|b|rc)\d+)$")


WIDE_TAG_PACKAGES = ("kiro",)  # AI-DLC keeps the narrow form so its inventory and plans do not change


def _not_modified(resp):
    """A 304 carries no data. The adapters keep no previous result, so a 304 is a stop, never a normal completion."""
    if resp.status == 304:
        raise AdapterError("HTTP_ERROR", "NOT_MODIFIED_NO_PREVIOUS_DATA", 304)


def _day(ts):
    return ts[:10] if isinstance(ts, str) and re.match(r"^\d{4}-\d{2}-\d{2}", ts) else None


class GitHubAdapter:
    """Parses GitHub REST list/content responses. Release bodies and issue text are never read."""

    def __init__(self, client, mode="initial", max_pages=10, known_ids=None, per_page=None, tag_pages=None):
        """mode initial: read every page up to max_pages. mode incremental: read /releases newest first and stop at
        the first page that contains an already published update_id (known_ids). Tags have no date order in the
        API, so tags are always read in full up to max_pages, unless tag_pages caps them (the first Pilot reads the latest tags page only;
        the result is then LIMITED, never a complete history)."""
        if mode not in ("initial", "incremental"):
            raise ValueError("mode must be initial or incremental")
        if not isinstance(max_pages, int) or max_pages < 1:
            raise ValueError("max_pages must be a positive integer")
        if per_page is not None and not (isinstance(per_page, int) and 1 <= per_page <= 100):
            raise ValueError("per_page must be 1..100 or None (GitHub default of 30)")
        self.client, self.mode, self.max_pages, self.per_page = client, mode, max_pages, per_page
        self.known_ids = set(known_ids or ())
        if tag_pages is not None and not (isinstance(tag_pages, int) and not isinstance(tag_pages, bool) and tag_pages >= 1):
            raise ValueError("tag_pages must be a positive integer or None")
        self.tag_pages = tag_pages

    def fetch(self, source):
        guard = EndpointGuard(self.client, source)
        cands, seen, scope, pages = [], set(), "COMPLETE_HISTORY", 0

        def add(items):
            for c in items:
                k = (c.update_id, c.content_sha256)  # identical repeats collapse; a changed hash stays visible
                if k not in seen:
                    seen.add(k)
                    cands.append(c)

        def partial(e):
            return AdapterPartial(e.kind, e.message_code, e.http_status,
                                  AdapterResult(source["source_id"], list(cands), list(guard.requests), "INCOMPLETE", pages))

        for ep in source["endpoints"]:
            p = _path_only(ep)
            repo = "/".join(p.split("/")[1:3])
            try:
                if p.endswith("/tags") or p.endswith("/releases"):
                    parse = self._tags if p.endswith("/tags") else self._releases
                    stop = self.mode == "incremental" and p.endswith("/releases")
                    items, sc, n = self._paged(guard, source, ep, repo, parse, stop,
                                               self.tag_pages if p.endswith("/tags") else None)
                    add(items)
                    pages += n
                    if _SCOPE_RANK[sc] > _SCOPE_RANK[scope]:
                        scope = sc
                elif "/contents/" in p:
                    resp = guard.get(ep)
                    _not_modified(resp)
                    add([self._file(source, repo, p, resp)])
                    pages += 1
                else:
                    raise AdapterError("PARSE_ERROR", "UNSUPPORTED_ENDPOINT_SHAPE")
            except AdapterPartial as e:
                add(e.partial.candidates)
                pages += e.partial.pages
                raise partial(e)
            except AdapterError as e:
                if pages or cands:
                    raise partial(e)
                raise
        return AdapterResult(source["source_id"], cands, list(guard.requests), scope, pages)

    def _paged(self, guard, source, ep, repo, parse, stop_at_known, page_cap=None):
        """Follows Link rel=next. Returns (candidates, scope, pages)."""
        out, pages = [], 0
        nxt = ep
        if self.per_page and "per_page=" not in ep:
            nxt = ep + ("&" if "?" in ep else "?") + "per_page=%d" % self.per_page
        while True:
            try:
                resp = guard.get(nxt)
                _not_modified(resp)
                page = parse(source, repo, resp)
            except AdapterError as e:
                if pages == 0:
                    raise
                raise AdapterPartial(e.kind, e.message_code, e.http_status,
                                     AdapterResult(source["source_id"], out, [], "INCOMPLETE", pages))
            pages += 1
            out += page
            try:
                link = next_link(resp.headers)
                link = rebase_next(link, ep) if link else None
            except AdapterError as e:  # a next page exists but cannot be followed safely: the read is incomplete
                raise AdapterPartial(e.kind, e.message_code, e.http_status,
                                     AdapterResult(source["source_id"], out, [], "INCOMPLETE", pages))
            if link is None:
                return out, "COMPLETE_HISTORY", pages
            if stop_at_known and any(c.update_id in self.known_ids for c in page):
                return out, "INCREMENTAL_REACHED_KNOWN", pages
            if pages >= self.max_pages or (page_cap is not None and pages >= page_cap) or len(guard.requests) >= guard.max_requests or guard.budget_exhausted():
                return out, "LIMITED", pages
            if _rate_remaining(resp.headers) == 0:
                raise AdapterPartial("ACCESS_RESTRICTED", "RATE_LIMIT_EXHAUSTED", resp.status,
                                     AdapterResult(source["source_id"], out, [], "INCOMPLETE", pages))
            nxt = link

    def _tags(self, source, repo, resp):
        data = resp.json()
        if not isinstance(data, list):
            raise AdapterError("PARSE_ERROR", "EXPECTED_LIST", resp.status)
        out = []
        for t in data:
            try:
                name, sha = t["name"], t["commit"]["sha"]
            except (KeyError, TypeError):
                raise AdapterError("PARSE_ERROR", "TAG_SHAPE", resp.status)
            url = "https://github.com/%s/releases/tag/%s" % (repo, name)
            h = sha256_text(canonical_json({"name": name, "commit": sha}))
            # A semver pre-release suffix (v1.2.3-rc.1, -preview.2026...) marks a tag-only prerelease (INFERENCE from the name).
            rx = PRERELEASE_TAG_RE_WIDE if source["package_id"] in WIDE_TAG_PACKAGES else PRERELEASE_TAG_RE
            status = "prerelease" if rx.match(name) else "unknown"
            out.append(Candidate(make_update_id(source["package_id"], "tag", name), "tag", source["source_id"],
                                 canonical_key(url), url, name, name, None, h, sha256_bytes(resp.body), status,
                                 "AUTO", resp.status, commit_sha=sha if re.match(r"^[0-9a-f]{40}$", str(sha)) else None))
        return out

    def _releases(self, source, repo, resp):
        data = resp.json()
        if not isinstance(data, list):
            raise AdapterError("PARSE_ERROR", "EXPECTED_LIST", resp.status)
        out = []
        for r in data:
            try:
                tag = r["tag_name"]
                url = r["html_url"]
                draft, pre = bool(r.get("draft")), bool(r.get("prerelease"))
            except (KeyError, TypeError):
                raise AdapterError("PARSE_ERROR", "RELEASE_SHAPE", resp.status)
            meta = {"tag_name": tag, "published_at": r.get("published_at"), "prerelease": pre, "draft": draft, "html_url": url}
            status = "draft" if draft else ("prerelease" if pre else "stable")
            out.append(Candidate(make_update_id(source["package_id"], "release", tag), "release", source["source_id"],
                                 canonical_key(url), url, r.get("name") or tag, tag, _day(r.get("published_at")),
                                 sha256_text(canonical_json(meta)), sha256_bytes(resp.body), status, "AUTO", resp.status))
        return out

    def _file(self, source, repo, path, resp):
        d = resp.json()
        try:
            raw = base64.b64decode(d["content"])
            text = normalize_text(raw.decode("utf-8"))
            html_url = d["html_url"]
            name = d["path"]
        except (KeyError, TypeError, ValueError):
            raise AdapterError("PARSE_ERROR", "FILE_SHAPE", resp.status)
        return Candidate(make_update_id(source["package_id"], "file", name), "file", source["source_id"],
                         canonical_key(html_url), html_url, name, None, None, sha256_text(text), sha256_bytes(raw),
                         "unknown", "AUTO", resp.status, text)


# ----------------------------------------------------------------------- manual

class ManualAdapter:
    """Human-entered entries. origin=MANUAL. No network. Allowed only where the registry permits manual registration."""

    def __init__(self, entries):
        self.entries = entries

    def fetch(self, source):
        if not source["manual_registration"]["allowed"]:
            raise AdapterError("SOURCE_NOT_ALLOWED", "MANUAL_NOT_ALLOWED")
        out = []
        for e in self.entries:
            try:
                url, title, text = e["url"], e["title"], e["text"]
            except KeyError:
                raise AdapterError("PARSE_ERROR", "MANUAL_ENTRY_SHAPE")
            if not re.match(r"^https?://", url):
                raise AdapterError("PARSE_ERROR", "MANUAL_URL")
            norm = normalize_text(text)
            key = e.get("key") or urlsplit(url).path
            out.append(Candidate(make_update_id(source["package_id"], "manual", key), "manual", source["source_id"],
                                 canonical_key(url), url, title, e.get("version"), e.get("published"),
                                 sha256_text(norm), None, e.get("release_status", "unknown"), "MANUAL", None, norm))
        return AdapterResult(source["source_id"], out, [])


# ----------------------------------------------------------------------- feed (synthetic only)

SYNTHETIC_HOST_SUFFIXES = (".invalid", ".example", ".test")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


class FeedAdapter:
    """RSS 2.0 and Atom parser. SYNTHETIC ONLY in Phase 1: refuses any endpoint whose host is not a reserved
    synthetic host, so it cannot be pointed at a real site (the Kiro official feeds stay disabled)."""

    def __init__(self, client):
        self.client = client

    def fetch(self, source):
        for ep in source["endpoints"]:
            host = (urlsplit(ep).hostname or "").lower()
            if not host.endswith(SYNTHETIC_HOST_SUFFIXES):
                raise AdapterError("SOURCE_NOT_ALLOWED", "FEED_ADAPTER_SYNTHETIC_ONLY")
        guard = EndpointGuard(self.client, source)
        cands = []
        for ep in source["endpoints"]:
            resp = guard.get(ep)
            cands += self._parse(source, resp)
        return AdapterResult(source["source_id"], cands, list(guard.requests))

    def _parse(self, source, resp):
        body = resp.body
        if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
            raise AdapterError("PARSE_ERROR", "DTD_NOT_ALLOWED", resp.status)
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            raise AdapterError("PARSE_ERROR", "INVALID_XML", resp.status)
        kind = _local(root.tag)
        if kind == "rss":
            items = [i for ch in root for i in ch if _local(i.tag) == "item"]
        elif kind == "feed":
            items = [i for i in root if _local(i.tag) == "entry"]
        else:
            raise AdapterError("PARSE_ERROR", "NOT_A_FEED", resp.status)
        out = []
        for it in items:
            f = {}
            for ch in it:
                n = _local(ch.tag)
                if n == "link":
                    f.setdefault("link", ch.get("href") or (ch.text or "").strip())
                elif n in ("title", "guid", "id", "pubDate", "updated", "published", "description", "summary"):
                    f[n] = (ch.text or "").strip()
            link = f.get("link")
            if not link or not re.match(r"^https?://", link) or not f.get("title"):
                raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE", resp.status)
            text = normalize_text(f.get("description") or f.get("summary") or "")
            key = urlsplit(link).path
            date = f.get("published") or f.get("updated") or f.get("pubDate")
            out.append(Candidate(make_update_id(source["package_id"], "feed", key), "feed", source["source_id"],
                                 canonical_key(link), link, f["title"], None, _day(date),
                                 sha256_text(canonical_json({"title": f["title"], "text": text})),
                                 sha256_bytes(body), "unknown", "AUTO", resp.status, text))
        return out
