"""Phase 2 WP7.2-A/B: GitHub metadata collection, conditional GET, update detection and collection trace for the Kiro pipeline.

Synthetic only. Every request goes through kiro_feed.request (ACQUIRE gate re-checked per request, exact registry endpoint, issued
synthetic transport). The existing adapters.GitHubAdapter is reused for parsing and pagination (metadata only: tags, release metadata,
fixed path file metadata; no release notes, README or implementation bodies are read). The AI-DLC GhApiClient is never used here.
There is no real transport, DNS or TLS in this module.

collect_github(...)  -> Collection. `complete` is True only when the adapter scope is COMPLETE_HISTORY or INCREMENTAL_REACHED_KNOWN.
    A stop (403/429, timeout, invalid Link, cap, cycle, revoked permission, redirect, oversize, wrong content type) gives
    complete=False, stop_code, and a `resume` record. The adapter keeps no cursor, so a resumed collection walks from the first page
    again, but `replay` ({request url: (status, body, headers)} of pages already fetched in the same run, taken from
    Collection.responses) answers those requests from memory after the ACQUIRE gate was re-checked: no page is requested twice.
    WP7.2 completion: kiro_dryrun step 4 calls this function for GITHUB_API sources (the same path as the Feed and HTML sources);
    `record_entries` turns the observations into entries with metadata-only text for normalization and the gate.
fetch_conditional(...) -> Fetched. 304 is reused only with a verified pin, a request that carried validators, no body, a response
    validator that does not contradict the pin, and a cached body whose hash equals the pin.
detect_updates(prior, observations, ...) -> UpdateReport. Reuses the existing decision names NEW, UNCHANGED, CONTENT_UPDATE (kiro_dryrun)
    and adds METADATA_CHANGED, DUPLICATE, IDENTITY_AMBIGUOUS and the report state COLLECTION_INCOMPLETE. Nothing is ever removed
    from `prior`, so a partial collection cannot make a record disappear. No update means agents_required is False.
compare_versions(a, b) -> -1, 0, 1 or None (UNKNOWN). No string comparison of versions.
build_trace / save_trace / load_trace: traceability record for one collection (append only file, tamper and symlink checks).
"""
import json
import os
import re
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone

from . import kiro_backfill as KB
from . import kiro_dedupe as D
from . import kiro_feed as KF
from . import kiro_html as KH
from . import kiro_pinning as KP
from . import kiro_release as KRL
from . import kiro_transport as T
from .adapters import EXHAUSTIVE_SCOPES, AdapterError, AdapterPartial, GitHubAdapter, resume_info
from .kiro_feed import Entry
from .util import canonical_json, iso, sha256_text

MAX_BODY_BYTES = 1024 * 1024
JSON_TYPES = ("application/json",)
PIN_HOST = "https://github-api.example/"  # reserved host used only to give relative API paths a pin URL; never requested
COLLECTION_INCOMPLETE = "COLLECTION_INCOMPLETE"
NEW, UNCHANGED, CONTENT_UPDATE = "NEW", "UNCHANGED", "CONTENT_UPDATE"  # same names as kiro_dryrun decisions
METADATA_CHANGED, DUPLICATE, IDENTITY_AMBIGUOUS = "METADATA_CHANGED", "DUPLICATE", "IDENTITY_AMBIGUOUS"
STATUSES = (NEW, UNCHANGED, CONTENT_UPDATE, METADATA_CHANGED, DUPLICATE, IDENTITY_AMBIGUOUS)
ACTIONABLE = (NEW, CONTENT_UPDATE)  # these (and only these) require Agent A/B
CONTENT_KINDS = ("tag", "file")  # a moved tag commit or a changed file is content; release flags and dates are metadata
TRACE_SCHEMA = "adp-kiro-collection-trace/v1"
_CT_RE = re.compile(r"^\s*([a-z0-9.+-]+/[a-z0-9.+-]+)\s*(;.*)?$", re.I)


BUDGET_EXCEEDED = "REQUEST_BUDGET_EXCEEDED"


class RequestBudget:
    """Request Budget of one collection (optionally shared by threads). `used` is cumulative: a resumed collection starts with the
    requests already issued. reserve() is atomic, so concurrent collections sharing one budget can never issue more than `limit`."""

    def __init__(self, limit, used=0):
        if not (isinstance(limit, int) and not isinstance(limit, bool) and limit >= 0 and isinstance(used, int) and used >= 0):
            raise CollectError("BUDGET_INVALID", "limit and used must be non-negative integers")
        self.limit, self.used, self._lock = limit, used, threading.Lock()

    def remaining(self):
        with self._lock:
            return max(0, self.limit - self.used)

    def reserve(self):
        with self._lock:
            if self.used >= self.limit:
                return False
            self.used += 1
            return True

    def release(self):
        with self._lock:
            self.used = max(0, self.used - 1)


class CollectError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code, self.detail = code, detail


def _path_only(url):
    return url.split("?", 1)[0]


def pin_url(endpoint):
    """https URL without query for a pin. Relative API paths get the reserved PIN_HOST (a label only)."""
    if "://" in endpoint:
        return endpoint.split("#", 1)[0].split("?", 1)[0]
    return PIN_HOST + _path_only(endpoint).lstrip("/")


def _lower(headers):
    return {str(k).lower(): v for k, v in (headers or {}).items()}


def check_response(resp, max_bytes=MAX_BODY_BYTES, content_types=JSON_TYPES):
    """Transport contract on one response. Redirects are refused (never followed). 403/429/4xx/5xx are left to the caller."""
    st = getattr(resp, "status", None)
    if isinstance(st, int) and 300 <= st <= 399 and st != 304:
        raise AdapterError("HTTP_ERROR", "REDIRECT_REFUSED", st)
    if st == 304 or not (isinstance(st, int) and 200 <= st <= 299):
        return resp
    body = getattr(resp, "body", b"")
    if not isinstance(body, (bytes, bytearray)) or len(body) > max_bytes:
        raise AdapterError("PARSE_ERROR", "RESPONSE_TOO_LARGE", st)
    ct = _lower(getattr(resp, "headers", None)).get("content-type")
    m = _CT_RE.match(ct) if isinstance(ct, str) else None
    if not m:
        raise AdapterError("PARSE_ERROR", "CONTENT_TYPE_MISSING", st)
    if m.group(1).lower() not in content_types:
        raise AdapterError("PARSE_ERROR", "CONTENT_TYPE_NOT_ALLOWED", st)
    return resp


@dataclass
class Fetched:
    status: int
    body: bytes
    pin: dict
    reused: bool = False
    headers: dict = field(default_factory=dict)


def fetch_conditional(plan, transport, url, registry, now=None, *, pin=None, cached_body=None, max_bytes=MAX_BODY_BYTES,
                      content_types=JSON_TYPES):
    """One GET, conditional when `pin` carries validators. Returns Fetched (200 with a new pin, or 304 reused with the cached body)."""
    headers = {}
    if pin is not None:
        errs = KP.verify_pin(pin)
        if errs:
            raise CollectError("PIN_INVALID", errs[0][0])
        if pin["source_id"] != plan.source_id or pin["url"] != pin_url(url):
            raise CollectError("PIN_MISMATCH", "pin is for another source or url")
        headers = KP.conditional_headers(pin)
    resp = check_response(KF.request(plan, transport, url, registry, now, via="get", headers=headers or None), max_bytes, content_types)
    rh = _lower(resp.headers)
    if resp.status == 304:
        if not headers:
            raise CollectError("UNSOLICITED_304", "no conditional request was sent")
        if resp.body:
            raise CollectError("NOT_MODIFIED_WITH_BODY")
        for name, key in (("etag", "etag"), ("last-modified", "last_modified")):
            if name in rh and rh[name] != pin.get(key):
                raise CollectError("PIN_MISMATCH_ON_304", name)
        if cached_body is None or not KP.verify_body(pin, cached_body):
            raise CollectError("CACHED_BODY_MISMATCH", "the cached body does not match the pin")
        return Fetched(304, bytes(cached_body), pin, True, {"content-type": "application/json"})
    if resp.status != 200:
        kind = "ACCESS_RESTRICTED" if resp.status in (403, 429) else "HTTP_ERROR"
        raise AdapterError(kind, "HTTP_%s" % resp.status, resp.status)
    try:
        new = KP.pin_response(plan.source_id, pin_url(url), resp.body, now or datetime.now(timezone.utc),
                              etag=rh.get("etag"), last_modified=rh.get("last-modified"))
    except KP.KiroPinError as e:
        raise CollectError("VALIDATOR_INVALID", str(e))
    return Fetched(200, bytes(resp.body), new, False, dict(resp.headers))


class _Reply:
    __slots__ = ("status", "body", "headers")

    def __init__(self, status, body, headers):
        self.status, self.body, self.headers = status, body, headers

    def json(self):
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise AdapterError("PARSE_ERROR", "INVALID_JSON", self.status)


class _CheckedClient:
    """Client for GitHubAdapter: gate and transport via kiro_feed.request, response contract, cycle detection, single document 304."""

    def __init__(self, plan, transport, registry, now, max_bytes, conditional, replay=None, budget=None):
        self.plan, self.transport, self.registry, self.now = plan, transport, registry, now
        self.budget, self.issued = budget, 0  # `issued`: requests of this run that reached the transport (304, 403, 429 and failures too)
        self.max_bytes, self.conditional = max_bytes, conditional or {}
        self.seen, self.pins, self.bodies, self.reused, self.restricted = set(), {}, {}, [], None
        self.replay, self.replayed, self.responses, self.restricted_headers = replay or {}, [], [], None

    def budget_remaining(self):
        return None if self.budget is None else self.budget.remaining()

    def check_budget(self, endpoint):
        """Pre-check called by the adapter guard before a request is recorded. A replayed page needs no request."""
        if self.budget is not None and endpoint not in self.replay and self.budget.remaining() <= 0:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", BUDGET_EXCEEDED)

    def _issue(self, fn):
        """Reserve one unit of the budget BEFORE the call. The unit stays spent whatever the answer is. It is given back only when the
        gate refused before the transport was touched (a synthetic transport with a `calls` list shows that)."""
        if self.budget is not None and not self.budget.reserve():
            raise AdapterError("ENDPOINT_NOT_ALLOWED", BUDGET_EXCEEDED)
        count = lambda: len(self.transport.calls) if isinstance(getattr(self.transport, "calls", None), list) else None  # noqa: E731
        before = count()  # `calls` is a copy on every read, so it is read again after the call
        try:
            return fn()
        finally:
            after = count()
            if before is not None and after == before:
                if self.budget is not None:
                    self.budget.release()
            else:
                self.issued += (after - before) if before is not None else 1

    def get(self, endpoint):
        if endpoint in self.seen:
            raise AdapterError("PARSE_ERROR", "CYCLIC_PAGINATION")
        self.seen.add(endpoint)
        path = _path_only(endpoint)
        if endpoint in self.replay:  # fetched earlier in the same run: no second request, but the gate is checked again
            KF.check_plan(self.plan, self.registry, self.now)
            T.require_synthetic(self.transport)
            st, body, hdr = self.replay[endpoint]
            self.replayed.append(endpoint)
            self.responses.append({"url": endpoint, "status": st, "body": bytes(body), "headers": dict(hdr)})
            return _Reply(st, bytes(body), dict(hdr))
        if path in self.conditional and not path.endswith(("/tags", "/releases")):
            c = self.conditional[path]
            f = self._issue(lambda: fetch_conditional(self.plan, self.transport, endpoint, self.registry, self.now, pin=c.get("pin"),
                                                      cached_body=c.get("body"), max_bytes=self.max_bytes))
            self.pins[path], self.bodies[path] = f.pin, f.body
            if f.reused:
                self.reused.append(path)
            self.responses.append({"url": endpoint, "status": 200, "body": f.body, "headers": dict(f.headers), "reused_304": f.reused})
            return _Reply(200, f.body, f.headers)
        resp = check_response(self._issue(lambda: KF.request(self.plan, self.transport, endpoint, self.registry, self.now, via="get")),
                              self.max_bytes)
        if resp.status in (403, 429):  # the adapter guard stops here; keep when requests may resume (from `now`, never the wall clock)
            self.restricted = resume_info(resp.headers, int(self.now.timestamp()) if self.now else 0)
            self.restricted_headers = _lower(resp.headers)
        elif resp.status == 200:
            self.responses.append({"url": endpoint, "status": 200, "body": bytes(resp.body), "headers": dict(resp.headers)})
        return resp


@dataclass
class Collection:
    source_id: str
    entries: list
    observations: list
    scope: str
    complete: bool
    stop_code: str = None
    http_status: int = None
    resume: dict = None
    stop_kind: str = None  # AdapterError kind of the stop (SOURCE_NOT_ALLOWED, ACCESS_RESTRICTED, HTTP_ERROR, PARSE_ERROR, ...)
    requests: list = field(default_factory=list)
    pages: int = 0
    pins: dict = field(default_factory=dict)
    bodies: dict = field(default_factory=dict)
    reused_304: list = field(default_factory=list)
    responses: list = field(default_factory=list)  # every 200 answer in request order: {url, status, body, headers[, reused_304]}
    replayed: list = field(default_factory=list)  # request urls answered from `replay` (no transport call)
    requests_issued: int = 0  # cumulative requests that reached the transport (including those of the resume record)
    block: dict = None  # 403/429: {"status", "headers"} (lower case header names), for the Retry-After rule of the caller


def _observations(cands):
    out = []
    for c in cands:
        e = Entry(c.source_id, "github", c.title, c.url, guid=None, url_scope="entry", date=c.published,
                  version=c.version or KH._tag_version(c.title), text="", has_body=False)
        out.append({"key": D.entry_key(e), "ref": e.ref, "kind": c.kind, "fingerprint": c.content_sha256, "meta": _meta(c),
                    "fingerprint_class": "CONTENT" if c.kind in CONTENT_KINDS else "METADATA",
                    "title_sha256": e.content_sha256, "entry": e})
    return out


def _meta(c):
    """Metadata of one candidate for record_entries: no release notes, no README, no implementation body. `statements` are the
    explicit `Release status:` sentences of a fixed path file (the only text of a file that is kept)."""
    m = {"update_id": c.update_id, "title": c.title, "version": c.version, "published": c.published, "url": c.url,
         "release_flag": c.release_status if c.kind == "release" else None, "commit_sha": c.commit_sha}
    if c.kind == "file":
        m["file_sha256"] = c.content_sha256
        m["statements"] = KRL.scoped_statements(c.text)
    return m


def collect_github(source_id, transport, registry=None, now=None, *, mode="initial", max_pages=10, known_ids=None, per_page=None,
                   max_bytes=MAX_BODY_BYTES, resume=None, conditional=None, replay=None, request_budget=None):
    """Collect tag, release and fixed path file metadata of one registered GitHub source. Gate denial raises AdapterError
    (SOURCE_NOT_ALLOWED): that is a refusal, not a collection. Every other stop returns a Collection with complete=False.
    request_budget: None (only the registry cap), an int (total cap; the requests_issued of `resume` are already spent) or a shared
    RequestBudget. It is enforced BEFORE each request: nothing left means no request, the stop is REQUEST_BUDGET_EXCEEDED (complete=False)
    and the pagination ends when the budget does. The effective page cap is min(max_pages, remaining)."""
    plan = KF.plan_acquire(source_id, registry, now)
    T.require_synthetic(transport)
    if resume is not None:
        if resume.get("source_id") != source_id:
            raise CollectError("RESUME_MISMATCH", "resume record is for another source")
        at = resume.get("resume_at_epoch")
        if at is None:
            if not resume.get("allow_unknown_time"):
                raise CollectError("RESUME_TIME_UNKNOWN", "no Retry-After or reset time; a human must allow the retry")
        elif now is None or now.timestamp() < at:
            raise CollectError("RESUME_TOO_EARLY", "not before epoch %s" % at)
    prior = int(resume.get("requests_issued") or 0) if resume is not None else 0
    budget = request_budget if isinstance(request_budget, RequestBudget) else (
        None if request_budget is None else RequestBudget(request_budget, prior))
    if budget is not None:
        max_pages = max(1, min(max_pages, budget.remaining())) if budget.remaining() > 0 else max_pages
    client = _CheckedClient(plan, transport, registry, now, max_bytes, conditional, replay, budget)
    adapter = GitHubAdapter(client, mode=mode, max_pages=max_pages, known_ids=known_ids, per_page=per_page)
    res, err = None, None
    try:
        res = adapter.fetch(plan.source)
    except AdapterPartial as e:
        res, err = e.partial, e
    except AdapterError as e:
        err = e
    except CollectError as e:  # a 304 that is not consistent with its pin, an invalid validator: stop, never reuse
        err = AdapterError("PARSE_ERROR", e.code)
    except (TimeoutError, ConnectionError) as e:
        err = AdapterError("HTTP_ERROR", "TRANSPORT_" + type(e).__name__.upper())
    except (OSError, T.TransportError, KB.Interrupted) as e:  # a transport fault is a stop with the pages read so far kept in `responses`
        err = AdapterError("HTTP_ERROR", "TRANSPORT_" + type(e).__name__.upper())
    cands = res.candidates if res else []
    obs = _observations(cands)
    scope = res.scope if res and err is None else "INCOMPLETE"
    complete = err is None and scope in EXHAUSTIVE_SCOPES
    col = Collection(source_id, [o["entry"] for o in obs], obs, scope, complete, requests=list(res.requests) if res else [],
                     pages=res.pages if res else 0, pins=client.pins, bodies=client.bodies, reused_304=client.reused,
                     responses=client.responses, replayed=client.replayed, requests_issued=prior + client.issued)
    if err is not None:
        col.stop_code, col.http_status, col.stop_kind = err.message_code, err.http_status, err.kind
        r = getattr(err, "resume", None) or (client.restricted if err.http_status in (403, 429) else None) or {}
        col.resume = {"source_id": source_id, "stop_code": err.message_code, "resume_at_epoch": r.get("resume_at_epoch"),
                      "resume_source": r.get("source", "UNKNOWN"), "restart": "FROM_FIRST_PAGE", "pages_read": col.pages,
                      "requests_issued": col.requests_issued}
        if err.http_status in (403, 429) and client.restricted_headers is not None:
            col.block = {"status": err.http_status, "headers": client.restricted_headers}
    elif not complete:
        col.stop_code = "SCOPE_" + scope  # LIMITED by max_pages or the request cap: not exhaustive
    return col


def request_pin_url(url):
    """https pin URL (no query) of one request. A page request keeps its query as a path label so every page has its own pin."""
    base = pin_url(url)
    q = url.split("?", 1)[1] if "?" in url else ""
    return base + "/query/" + re.sub(r"[^A-Za-z0-9._-]", "_", q) if q else base


def _sentences(kind, m):
    if kind == "tag":
        return ["GitHub tag %s points to commit %s." % (m["title"], m["commit_sha"] or "unknown")]
    if kind == "release":
        out = ["GitHub release %s, published %s." % (m["version"] or m["title"], m["published"] or "unknown")]
        flag = m["release_flag"]  # only an explicit flag of the release is a statement; a plain published release says nothing
        if flag in ("prerelease", "draft"):
            out.append("Release status: %s." % flag)
        return out
    return ["GitHub file %s, sha256 %s." % (m["title"], m["file_sha256"])] + list(m.get("statements") or [])


def record_entries(collection, product="unclassified"):
    """Entries for normalization (kiro_dryrun step 5) from a Collection. Metadata only: the text is composed from tag name, commit,
    release flags and dates, and file path and hash. A `Release status:` sentence appears only for an explicit prerelease or draft
    flag of a release, or as a statement of a fixed path file that names a version (kind `github-file`, never a record by itself:
    it is evidence for the release_status of the records it names). Tag and release of one key share one combined text, so a moved
    tag changes the record content. `product` is the division the source is configured for (never guessed)."""
    by_key = {}
    for o in collection.observations:
        if o["kind"] != "file":
            by_key.setdefault(o["key"], {})[o["kind"]] = o["meta"]
    out = []
    for o in collection.observations:
        e = o["entry"]
        if o["kind"] == "file":
            out.append(e.with_(kind="github-file", text=" ".join(_sentences("file", o["meta"])), product=product))
            continue
        text = " ".join(dict.fromkeys(x for k in sorted(by_key[o["key"]]) for x in _sentences(k, by_key[o["key"]][k])))
        out.append(e.with_(text=text, has_body=False, product=product))
    return out


def merge_resumed(first, second):
    """Observations of a stopped collection plus the resumed one. Complete only when the resumed one is. Same key and kind with a
    different fingerprint stays two observations (detect_updates then reports IDENTITY_AMBIGUOUS)."""
    seen, out = set(), []
    for o in list(first.observations) + list(second.observations):
        k = (o["key"], o["kind"], o["fingerprint"])
        if k not in seen:
            seen.add(k)
            out.append(o)
    return Collection(second.source_id, [o["entry"] for o in out], out, second.scope, second.complete, second.stop_code,
                      second.http_status, second.resume, second.requests, second.pages,
                      requests_issued=second.requests_issued)


# ------------------------------------------------------------------------------------------------- update detection

@dataclass
class UpdateReport:
    items: list
    counts: dict
    outcome: str
    complete: bool
    agents_required: bool
    next_prior: dict


def empty_prior():
    return {}


def detect_updates(prior, observations, *, complete, blocked_refs=()):
    """prior: {key: {"title_sha256", "kinds": {kind: fingerprint}}} (from a former report's next_prior). observations: as in
    Collection.observations. complete: Collection.complete. blocked_refs: Entry.refs the review queue holds (identity undecided).
    Returns UpdateReport. `outcome` is NO_UPDATES only for a complete collection where every item is UNCHANGED or DUPLICATE."""
    if not isinstance(complete, bool):
        raise CollectError("COMPLETE_FLAG_INVALID")
    blocked = set(blocked_refs)
    groups, order = {}, []
    for o in observations:
        if o["key"] not in groups:
            groups[o["key"]] = []
            order.append(o["key"])
        groups[o["key"]].append(o)
    items, nxt = [], {k: {"title_sha256": v["title_sha256"], "kinds": dict(v["kinds"])} for k, v in (prior or {}).items()}
    for key in sorted(order):
        obs = groups[key]
        by_kind, status, dup = {}, None, False
        for o in obs:
            if o["kind"] in by_kind:
                if by_kind[o["kind"]]["fingerprint"] == o["fingerprint"]:
                    dup = True
                else:
                    status = IDENTITY_AMBIGUOUS  # one key and kind, two different states: never picked, never merged
            else:
                by_kind[o["kind"]] = o
        if status is None and any(o["ref"] in blocked for o in obs):
            status = IDENTITY_AMBIGUOUS
        old = (prior or {}).get(key)
        if status is None:
            if old is None:
                status = NEW
            else:
                content = metadata = False
                for kind, o in by_kind.items():
                    was = old["kinds"].get(kind)
                    if was is None:
                        metadata = True  # a new kind for a known key (for example a release for an existing tag)
                    elif was != o["fingerprint"]:
                        content, metadata = content or o["fingerprint_class"] == "CONTENT", metadata or o["fingerprint_class"] == "METADATA"
                if any(o["title_sha256"] != old["title_sha256"] for o in by_kind.values()):
                    content = True
                status = CONTENT_UPDATE if content else METADATA_CHANGED if metadata else (DUPLICATE if dup else UNCHANGED)
        items.append({"key": key, "status": status, "kinds": sorted(by_kind), "duplicate_copies": dup})
        if status not in (IDENTITY_AMBIGUOUS,):  # an ambiguous key is not recorded: nothing is learned from it
            first = next(iter(by_kind.values()))
            merged = dict((old or {}).get("kinds", {}))
            merged.update({k: o["fingerprint"] for k, o in by_kind.items()})
            nxt[key] = {"title_sha256": first["title_sha256"], "kinds": merged}
    counts = {s: sum(1 for i in items if i["status"] == s) for s in STATUSES}
    actionable = any(i["status"] in ACTIONABLE for i in items)
    if not complete:
        outcome = COLLECTION_INCOMPLETE  # never NO_UPDATES, whatever was or was not found
    elif actionable:
        outcome = "UPDATES"
    elif counts[IDENTITY_AMBIGUOUS]:
        outcome = IDENTITY_AMBIGUOUS
    elif counts[METADATA_CHANGED]:
        outcome = METADATA_CHANGED
    else:
        outcome = "NO_UPDATES"
    return UpdateReport(items, counts, outcome, complete, actionable, nxt)


# ------------------------------------------------------------------------------------------------------- versions

_VER_RE = re.compile(r"^v?(\d+)\.(\d+)(?:\.(\d+))?(?:-([0-9A-Za-z][0-9A-Za-z.-]*))?$")


def _parse_version(v):
    m = _VER_RE.match(v.strip()) if isinstance(v, str) else None
    if not m:
        return None
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)), m.group(4)


def compare_versions(a, b):
    """-1, 0, 1, or None when the order is UNKNOWN (unparseable input, or two different pre-release labels, which are not
    ordered here). Numeric parts compare as integers; a pre-release is lower than its release. Never a string comparison."""
    pa, pb = _parse_version(a), _parse_version(b)
    if pa is None or pb is None:
        return None
    (na, ra), (nb, rb) = pa, pb
    if na != nb:
        return -1 if na < nb else 1
    if ra == rb:
        return 0
    if ra is None:
        return 1
    if rb is None:
        return -1
    return None


def latest_version(versions):
    """Highest version among those with a known order against every other one, or None when UNKNOWN. UNKNOWN is preserved, not guessed."""
    vs = list(versions)
    for v in vs:
        if all(v is w or compare_versions(v, w) in (0, 1) for w in vs):
            return v
    return None


# ----------------------------------------------------------------------------------------------------- trace file

def build_trace(collection, *, run_id, generated_at, manifest_sha256=None, identity_map_sha256=None, report=None):
    """Traceability record of one collection: source, requests, pagination result, pins, and links to the manifest and identity map."""
    if isinstance(generated_at, datetime):
        generated_at = iso(generated_at)
    t = {"schema_version": TRACE_SCHEMA, "run_id": run_id, "generated_at": generated_at, "source_id": collection.source_id,
         "requests": list(collection.requests), "pages": collection.pages, "scope": collection.scope,
         "complete": collection.complete, "stop_code": collection.stop_code, "resume": collection.resume,
         "reused_304": sorted(collection.reused_304), "pins": [collection.pins[k] for k in sorted(collection.pins)],
         "manifest_sha256": manifest_sha256, "identity_map_sha256": identity_map_sha256,
         "outcome": report.outcome if report else None, "counts": report.counts if report else None,
         "agents_required": report.agents_required if report else None, "data_origin": "SYNTHETIC"}
    t["trace_sha256"] = sha256_text(canonical_json({k: v for k, v in t.items() if k != "trace_sha256"}))
    return t


def verify_trace(t):
    """[(code, detail)]. Complete=True with a stop_code, a non-exhaustive scope or a resume record is refused."""
    errs = []
    if not isinstance(t, dict) or t.get("schema_version") != TRACE_SCHEMA:
        return [("TRACE_SCHEMA", "schema_version")]
    if t.get("trace_sha256") != sha256_text(canonical_json({k: v for k, v in t.items() if k != "trace_sha256"})):
        errs.append(("TRACE_SHA256", "trace_sha256"))
    if t.get("complete") is True and (t.get("stop_code") or t.get("scope") not in EXHAUSTIVE_SCOPES or t.get("resume")):
        errs.append(("TRACE_COMPLETE_CONTRADICTION", "complete with a stop, a limited scope or a resume record"))
    if t.get("complete") is False and t.get("outcome") == "NO_UPDATES":
        errs.append(("TRACE_INCOMPLETE_NO_UPDATES", "outcome"))
    for p in t.get("pins") or []:
        for code, d in KP.verify_pin(p):
            errs.append((code, d))
    return errs


def _check_trace_path(path):
    if not isinstance(path, str) or not path or "\x00" in path:
        raise CollectError("TRACE_PATH_INVALID")
    parts = os.path.abspath(path)
    cur = os.path.dirname(parts)
    while cur and cur != os.path.dirname(cur):
        if os.path.islink(cur):
            raise CollectError("TRACE_PATH_SYMLINK", cur)
        cur = os.path.dirname(cur)
    if os.path.islink(path):
        raise CollectError("TRACE_PATH_SYMLINK", path)
    return parts


def save_trace(path, trace):
    """Atomic write of a verified trace. An existing file is never overwritten with different content (append only): the same
    content is accepted (rerun), different content raises TRACE_EXISTS_DIFFERENT. Symlinks anywhere in the path are refused."""
    errs = verify_trace(trace)
    if errs:
        raise CollectError(errs[0][0], errs[0][1])
    real = _check_trace_path(path)
    text = json.dumps(trace, indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    if os.path.exists(real):
        if load_trace(real) != trace:
            raise CollectError("TRACE_EXISTS_DIFFERENT", real)
        return real
    d = os.path.dirname(real)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", suffix=".json", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, real)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise
    return real


def load_trace(path):
    real = _check_trace_path(path)
    try:
        with open(real, encoding="utf-8") as f:
            t = json.load(f)
    except (OSError, ValueError):
        raise CollectError("TRACE_CORRUPT", "unreadable")
    errs = verify_trace(t)
    if errs:
        raise CollectError(errs[0][0], errs[0][1])
    return t
