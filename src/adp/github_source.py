"""WP8-B: a product-neutral, GET-only GitHub REST client for source acquisition through the `gh` CLI (GitHubSourceClient).

It wraps `adapters.GhApiClient` (always `gh api --method GET -i <repos/...>`) and gives the shared adapters and the product CLI the same surface as
the product CLI's transport client: get, pace, budget_remaining, check_budget, stopped, stop_detail, requests, count_state_client. It imports no product
module. Nothing here reads, passes or stores a token or an Authorization header: `gh` owns its own credentials (and, in the sandbox, a wrapper
sets them); the child environment is the caller's environment unchanged except for the GH_* switches named in PopenRunner.

What the client accepts: relative `repos/<owner>/<repo>/(tags|releases|contents/<path>)[?query]` endpoints only (and, when `endpoints` is given, only
those). Absolute URLs, other hosts, GraphQL, `..`, a leading `/`, any method but GET and any request header but If-None-Match / If-Modified-Since are refused.

BUDGET (docs/design/phase-2/wp8b-gh-behavior-findings.md, FEAT-001): `gh` follows 301/302/307/308 by itself, so one `gh api` invocation can send
more than one HTTP request, and `-i` shows only the final response. The only place where each hop is visible is `GH_DEBUG=api` on stderr, which also
dumps headers and bodies. So the production runner (PopenRunner) does this:

- It runs gh with GH_DEBUG=api through subprocess.Popen and reads stderr as a stream. It counts ONLY the lines that start with `* Request to`. It never
  stores or prints the stderr text. What it keeps from stderr is the count and, for a failed call, the single `gh: <message> (HTTP nnn)` line,
  scrubbed (net_transport._diag_text) and cut to 300 characters.
- On the SECOND `* Request to` line (an internal redirect hop) it kills the process at once.
- The client refuses to start an invocation unless budget remaining >= RESERVE_PER_INVOCATION (3: one request plus the second, in-flight redirect hop
  plus one more hop of margin). It
  takes 1 from the shared net_transport.Budget BEFORE the process starts (conservative: counted even if gh fails to start) and 1 more for every
  further hop the runner observed. Any observed redirect (a second request line, a killed process or a 3xx status) is a STOP: `stopped` gets
  code REDIRECT_OBSERVED, it is persisted by the Run State helper (close_run) like a 403/429 (BLOCKED_ACCESS, code REDIRECT_OBSERVED) and nothing more is sent.

LAUNCH CAP: the caller may give `max_launches` (1..9, validated for the neutral client; the Pilot 1 script defaults to 5: tags page 1, releases page 1, CHANGELOG.md, README.md and
at most one extra next page). The launch after the cap is refused BEFORE it starts with ENDPOINT_NOT_ALLOWED / LAUNCH_CAP_REACHED (the run is INCOMPLETE).
Charge-before-launch accounting makes the worst case computable: a redirect on launch i stops the run, so earlier launches are plain 1-request calls and
the total is (i - 1) + 2 + d, where d is the number of extra round trips the local kill is late after the 2nd request line (see worst_case_requests).

MECHANISMS (not a bound): no invocation starts without room for three requests; every observed request is counted;
the first observed redirect stops the run and its persisted stop blocks every later process until a human acknowledges it.
NOT GUARANTEED (residual, cannot be proven from the client): (1) the in-flight hop: gh writes the `* Request to` line of hop 2 before it sends hop 2, so
hop 2 can already be on the wire when the process is killed (this is why 3 are reserved); (2) the kill takes some microseconds to milliseconds, a third
hop needs a full round trip of hop 2, so a third request needs the kill to be slower than a network round trip: assumed not to happen, not provable;
(3) the Go redirect hop limit is UNKNOWN (findings row 18), it does not matter while the kill happens at hop 2; (4) hops of a gateway between gh and
GitHub (the sandbox host) are not observable from the client; (5) a plain injected runner (tests) has no hop counter, it is counted as 1 per
invocation and only a 3xx status in `-i` output can reveal a redirect. Consequence: the stop threshold of 10 source-acquisition requests is an observed-count
threshold, not a guaranteed hard upper bound. With reserve 3, at most 8 invocations fit into a budget of 10 (the launch cap of a command is tighter).

Budget contract (BUDGET_GUARANTEE): see the constant. The Pilot 1 script accepts at most 5 launches; the product commands (--launch-cap of the plan, analysis-prepare and run commands) accept 1 to MAX_LAUNCH_CAP (9) and
the Pilot 2 proposal is 8 in all; the contract and the worst case bound above are stated for a cap of 8 or less only. No hard upper bound on HTTP requests is claimed.

Response minimization happens right after receipt (`minimize`): release and tag lists, contents entries and the content of only CHANGELOG.md and
README.md survive; everything else (release body, assets, author, reactions, ...) is dropped. Unknown shapes are refused, never passed on.

Conditional GET: `etags` {endpoint: ETag} (kept in the existing Run State of the product, key `source_etags`) are sent as If-None-Match. A 304 is a
counted request; the Response has status 304 and an empty body (the caller keeps its previous result) and the endpoint is listed in `unchanged`.
"""
import json
import os
import re
import subprocess
import threading
import time
from urllib.parse import urlsplit

from . import adapters as A
from . import net_transport as NT

RESERVE_PER_INVOCATION = 3
LAUNCH_CAP_REACHED = "LAUNCH_CAP_REACHED"
MAX_LAUNCH_CAP = 9
BUDGET_CONTRACT = (  # one short line each (the Pilot report limits a string to 300 characters); stated for a launch cap of 8 or less
    "gh api launches: capped by the caller per command (Pilot 1: 5; Pilot 2 proposal: 8 in all), enforced before each launch",
    "intended source requests: one per launch (Pilot 2 proposal: about 7 launches in the collect and bundle commands together)",
    "HTTP requests are counted as observed client\u2192gateway hops (GH_DEBUG request lines)",
    "HTTP request stop threshold: the request budget of the run (Pilot 1: 10; Pilot 2 proposal: 20); no new launch when remaining is below the reservation of 3",
    "redirect detected: immediate stop (REDIRECT_OBSERVED, persisted)",
    "automatic retry: none by the wrapper/client; gh 2.95.0 showed no retry in local probes against a fake server (observed, not verified on the real gateway)",
    "gateway-internal traffic: UNVERIFIED and not counted",
    "the wrapper's local telemetry ping (curl POST to 127.0.0.1:8083 per gh launch) is not a source request and is not counted",
    "a strict hard upper bound on HTTP requests is NOT guaranteed (a redirect race could add hops before the kill lands)",
)
BUDGET_GUARANTEE = "Budget contract (launch cap 8 or less): " + "; ".join(BUDGET_CONTRACT) + "."
REDIRECT_OBSERVED = "REDIRECT_OBSERVED"
REST_SHAPE = re.compile(r"^repos/[A-Za-z0-9][A-Za-z0-9._-]*/[A-Za-z0-9._-]+/(?:tags|releases|contents/[A-Za-z0-9._/-]+)(?:\?[A-Za-z0-9._=&-]*)?$")
CONTENT_FILES = ("CHANGELOG.md", "README.md")  # the only files whose content is kept
RELEASE_KEYS = ("tag_name", "name", "published_at", "prerelease", "draft", "html_url")
FILE_KEYS = ("name", "path", "sha", "size", "type", "encoding", "html_url")
KEEP_HEADERS = ("link", "etag", "retry-after", "content-type", "x-ratelimit-limit", "x-ratelimit-remaining", "x-ratelimit-reset", "x-ratelimit-resource",
                "x-ratelimit-used", "x-github-request-id", "server", "via")
ETAG_RE = re.compile(r'^(?:W/)?"[\x21\x23-\x7e]{1,100}"$')
_REQUEST_LINE = re.compile(rb"^\* Request to ")
_REQUEST_TARGET = re.compile(rb"^\* Request to (\S{1,2000})")
_STATUS_LINE = re.compile(rb"^< HTTP/\S+ (\d{3})\b")
_GH_ERROR_LINE = re.compile(rb"^gh: (.{0,300}?) ?\(HTTP (\d{3})\)\s*$")


def redirect_diagnostic(first_target, second_target, status):
    """Minimal, redacted diagnostic of an observed redirect hop (diagnostics only, gh cannot be told not to follow, so nothing is enforced here).
    `first_target` and `second_target` are the raw targets of the 1st and 2nd `* Request to` lines (bytes or None), `status` the int of the `< HTTP/x nnn`
    line that preceded the 2nd one (or None). Keeps scheme, host, port and path only: userinfo, query and fragment are dropped, text is scrubbed and cut.
    classification: SAME_HOST, CROSS_HOST, NON_HTTPS or UNKNOWN (the real Gateway debug format is not known; anything not parseable is UNKNOWN)."""
    def parse(raw):
        try:
            u = urlsplit(raw.decode("latin-1")) if raw else None
            if u is None or not u.scheme or not u.hostname:
                return None
            return u.scheme.lower(), u.hostname.lower(), u.port, u.path
        except ValueError:
            return None
    second, first = parse(second_target), parse(first_target)
    out = {"http_status": status if type(status) is int and 100 <= status <= 599 else None, "target": None, "classification": "UNKNOWN"}
    if second is None:
        return out
    scheme, host, port, path = second
    netloc = host + (":%d" % port if port else "")
    out["target"] = NT._diag_text("%s://%s%s" % (scheme[:10], netloc, path), 200)
    if scheme != "https":
        out["classification"] = "NON_HTTPS"
    elif first is not None:
        out["classification"] = "SAME_HOST" if (first[1], first[2]) == (host, port) else "CROSS_HOST"
    return out


def validate_launch_cap(n):
    """The launch cap as an int in 1..MAX_LAUNCH_CAP, else NetError(CONFIG_INVALID). None means no cap."""
    if n is None:
        return None
    if type(n) is not int or not 1 <= n <= MAX_LAUNCH_CAP:
        raise NT.NetError("CONFIG_INVALID", "max_launches must be an integer from 1 to %d" % MAX_LAUNCH_CAP)
    return n


def worst_case_requests(max_launches, redirect_launch, kill_delay_rtt=0):
    """Most client->Gateway requests when the redirect is seen on launch `redirect_launch` (1-based) and the kill is `kill_delay_rtt` round trips late:
    earlier launches send 1 request each, the redirect launch sends its 2 observed requests plus the late ones, and the stop prevents any later launch."""
    if not 1 <= redirect_launch <= max_launches:
        raise ValueError("redirect_launch outside the launch cap")
    return (redirect_launch - 1) + 2 + kill_delay_rtt


def is_rest_endpoint(endpoint):
    return isinstance(endpoint, str) and REST_SHAPE.fullmatch(endpoint) is not None


def _path_only(endpoint):
    return endpoint.split("?", 1)[0]


def _kind(endpoint):
    p = _path_only(endpoint).split("/")
    return p[3] if len(p) > 3 else None


class PopenRunner:
    """The production gh runner: GH_DEBUG=api through an injectable Popen, stderr streamed and reduced to a hop count (see the module text).
    Call it as runner(args) -> (code, stdout, scrubbed_stderr). After a call `hops` (observed `* Request to` lines), `killed` (killed because of a
    second request line or the deadline) and `last_status` (status of the gh error line, if any) describe that call."""

    def __init__(self, popen=None, timeout=60, max_bytes=2_000_000, env=None):
        self.popen, self.timeout, self.max_bytes, self.env = popen, timeout, max_bytes, env
        self.hops, self.killed, self.last_status, self.redirect = 0, False, None, None

    def _env(self):
        e = dict(os.environ if self.env is None else self.env)
        e.update({"GH_DEBUG": "api", "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1", "NO_COLOR": "1", "GH_PAGER": "cat", "PAGER": "cat"})
        return e

    def __call__(self, args):
        popen = self.popen or subprocess.Popen  # looked up at call time: tests block subprocess.Popen
        self.hops, self.killed, self.last_status, self.redirect = 0, False, None, None
        proc = popen(list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, env=self._env())
        lock = threading.Lock()
        state = {"hops": 0, "err": None, "status": None, "first": None, "second": None}

        def kill():
            with lock:
                self.killed = True
            try:
                proc.kill()
            except OSError:
                pass

        def watch():  # the only reader of stderr: counts request lines, keeps one scrubbed error line, drops everything else
            try:
                for line in iter(proc.stderr.readline, b""):
                    if _REQUEST_LINE.match(line):
                        with lock:
                            state["hops"] += 1
                            second = state["hops"] >= 2
                            m = _REQUEST_TARGET.match(line)
                            if state["hops"] == 1:
                                state["first"] = m.group(1) if m else None
                            elif state["hops"] == 2:
                                state["second"] = m.group(1) if m else None
                        if second:
                            kill()
                    elif _STATUS_LINE.match(line):
                        with lock:
                            state["status"] = int(_STATUS_LINE.match(line).group(1))  # status only, the rest of a header block is dropped
                    elif state["err"] is None:
                        m = _GH_ERROR_LINE.match(line[:2000])
                        if m:
                            state["err"] = (m.group(1), int(m.group(2)))
            except (OSError, ValueError):
                pass

        t = threading.Thread(target=watch, daemon=True)
        t.start()
        timer = threading.Timer(self.timeout, kill)
        timer.daemon = True
        timer.start()
        too_big = False
        try:
            out = proc.stdout.read(self.max_bytes + 1)
            if len(out) > self.max_bytes:
                too_big = True
                kill()
            try:
                code = proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                kill()
                code = proc.wait(timeout=5)
        finally:
            timer.cancel()
            t.join(timeout=5)
            for f in (proc.stdout, proc.stderr):
                try:
                    f.close()
                except (OSError, ValueError, AttributeError):
                    pass
        self.hops = state["hops"]
        if self.hops >= 2:
            self.redirect = redirect_diagnostic(state["first"], state["second"], state["status"])
        err = b""
        if state["err"]:
            msg, st = state["err"]
            self.last_status = st
            err = ("gh: %s (HTTP %d)" % (NT._diag_text(msg.decode("latin-1"), 300), st)).encode("latin-1", "replace")
        if too_big:
            raise A.AdapterError("NETWORK", "RESPONSE_TOO_LARGE")
        return code, out, err


class CountingClient:
    """Counts the GET requests made through `inner` (own repository state reads: a measured state_check figure, no transport)."""

    def __init__(self, inner):
        self.inner, self.requests = inner, 0

    def get(self, endpoint):
        self.requests += 1
        return self.inner.get(endpoint)

    def __getattr__(self, name):
        return getattr(self.inner, name)


def minimize(endpoint, body):
    """The reduced JSON bytes of a 200 body for a REST endpoint. Raises AdapterError(PARSE_ERROR) for a body that is not the expected shape."""
    kind = _kind(endpoint)
    try:
        data = json.loads(body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise A.AdapterError("PARSE_ERROR", "NOT_JSON")
    if kind == "contents":
        def one(x, with_content):
            o = {k: x[k] for k in FILE_KEYS if k in x}
            if with_content and "content" in x and isinstance(x.get("path"), str) and x["path"].rsplit("/", 1)[-1] in CONTENT_FILES:
                o["content"] = x["content"]
            if "content" not in o:
                o.pop("encoding", None)
            return o
        if isinstance(data, dict):
            out = one(data, True)
        elif isinstance(data, list) and all(isinstance(x, dict) for x in data):
            out = [one(x, False) for x in data]
        else:
            raise A.AdapterError("PARSE_ERROR", "UNEXPECTED_SHAPE")
    elif kind in ("tags", "releases"):
        if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
            raise A.AdapterError("PARSE_ERROR", "EXPECTED_LIST")
        if kind == "tags":
            out = []
            for x in data:
                o = {"name": x["name"]} if "name" in x else {}
                if isinstance(x.get("commit"), dict) and "sha" in x["commit"]:
                    o["commit"] = {"sha": x["commit"]["sha"]}
                out.append(o)
        else:
            out = [{k: x[k] for k in RELEASE_KEYS if k in x} for x in data]
    else:
        raise A.AdapterError("PARSE_ERROR", "UNKNOWN_SHAPE")
    return json.dumps(out, separators=(",", ":"), sort_keys=True).encode("utf-8")


class GitHubSourceClient:
    """See the module text. `budget` is a net_transport.Budget (shared with the other clients). `runner(args) -> (code, out, err)` is injectable
    (default PopenRunner). `endpoints` limits the allowed endpoints (path only, query ignored); None allows any REST shape. `permit(endpoint)` is an optional
    callable that returns a truthy decision or raises/returns a falsy object with `.code` (the Permission Gate of the product). `etags` is {endpoint: ETag}."""

    def __init__(self, budget, runner=None, endpoints=None, permit=None, etags=None, clock=time.time, mono=time.monotonic, sleep=time.sleep, max_launches=None):
        if not isinstance(budget, NT.Budget):
            raise NT.NetError("CONFIG_INVALID", "budget must be a Budget")
        self.budget = budget
        self.max_launches, self.launches = validate_launch_cap(max_launches), 0
        self.runner = runner if runner is not None else PopenRunner()
        self.allowed = None if endpoints is None else frozenset(_path_only(e) for e in endpoints)
        if self.allowed is not None and not all(is_rest_endpoint(e) for e in self.allowed):
            raise NT.NetError("CONFIG_INVALID", "endpoints must be relative repos/ REST endpoints")
        self.permit, self.clock = permit, clock
        self.etags = {k: v for k, v in (etags or {}).items() if isinstance(k, str) and isinstance(v, str) and ETAG_RE.match(v)}
        self.unchanged = []
        self.requests = []
        self.stopped = None
        self.stop_detail = None
        self._state_counters = []
        self._diag = None
        self._gh = A.GhApiClient(runner=self.runner, include_headers=True, clock=mono, sleep=sleep, diagnostics=self._on_failure)

    # -- TransportClient surface ------------------------------------------------------------------------------------------------------------
    def count_state_client(self, inner):
        c = CountingClient(inner)
        self._state_counters.append(c)
        return c

    @property
    def state_check_requests(self):
        return sum(c.requests for c in self._state_counters)

    def budget_remaining(self):
        return self.budget.remaining()

    def pace(self, min_interval_s):
        self._gh.pace(min_interval_s)

    def _stop_error(self):
        s = self.stopped
        err = A.AdapterError("ACCESS_RESTRICTED", "STOPPED_AFTER_%s" % (s.get("code") or "HTTP_%d" % s["status"]), s.get("status"))
        err.resume = s
        return err

    def check_budget(self, endpoint):
        if self.stopped:
            raise self._stop_error()
        if self.budget.remaining() < RESERVE_PER_INVOCATION:
            raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXHAUSTED")
        if self.max_launches is not None and self.launches >= self.max_launches:
            raise A.AdapterError("ENDPOINT_NOT_ALLOWED", LAUNCH_CAP_REACHED)

    # -- request -----------------------------------------------------------------------------------------------------------------------------
    def _check_endpoint(self, endpoint):
        if not isinstance(endpoint, str) or not REST_SHAPE.fullmatch(endpoint) or ".." in endpoint or "graphql" in endpoint.lower():
            raise A.AdapterError("CLIENT_REFUSED", "ONLY_REST_PATHS")
        if self.allowed is not None and _path_only(endpoint) not in self.allowed:
            raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "ENDPOINT_NOT_IN_REGISTRY")

    def _on_failure(self, status, headers, body, err):
        self._diag = (status, headers, body, err)

    def _stop(self, status, headers, endpoint, code=None, diagnostic=None):
        if code:
            self.stopped = {"status": status, "code": code, "resume_at_epoch": None, "source": "UNKNOWN"}
        else:
            self.stopped = {"status": status, **A.resume_info(headers, self.clock())}
        self.stop_detail = {"url": endpoint, "retry_after": (headers or {}).get("retry-after"), "diagnostic": diagnostic}
        err = A.AdapterError("ACCESS_RESTRICTED", code or "HTTP_%d" % status, status)
        err.resume = self.stopped
        return err

    def get(self, endpoint):
        self._check_endpoint(endpoint)
        if self.stopped:
            raise self._stop_error()
        if self.permit is not None:
            d = self.permit(endpoint)
            if not d:
                raise A.AdapterError("ENDPOINT_NOT_ALLOWED", getattr(d, "code", "PERMISSION_DENIED"))
        self.check_budget(endpoint)
        self.budget.used += 1  # counted BEFORE the process starts
        self.launches += 1
        self.requests.append(endpoint)
        hdrs = {"If-None-Match": self.etags[endpoint]} if endpoint in self.etags else None
        self._diag = None
        resp, failure = None, None
        try:
            resp = self._gh.get(endpoint, hdrs)
        except A.AdapterError as e:
            failure = e
        hops = getattr(self.runner, "hops", None)  # a plain injected runner has no hop counter: 1 request per invocation, counted above
        if isinstance(hops, int) and hops > 1:
            self.budget.used += hops - 1  # every further observed hop is a real request
        redirected = bool(getattr(self.runner, "killed", False)) or (isinstance(hops, int) and hops > 1)
        if resp is not None and 300 <= resp.status < 400 and resp.status != 304:
            redirected = True
        if redirected:
            status = resp.status if resp is not None and 300 <= resp.status < 400 else None
            diag = getattr(self.runner, "redirect", None)
            diag = dict(diag) if isinstance(diag, dict) else {"http_status": None, "target": None, "classification": "UNKNOWN"}
            if diag.get("http_status") is None:
                diag["http_status"] = status
            err = self._stop(status, resp.headers if resp is not None else {}, endpoint, REDIRECT_OBSERVED)
            self.stop_detail["redirect"] = diag  # status, redacted target and classification only; persisted as block.redirect
            raise err
        if failure is not None:
            raise failure
        headers = {k: v for k, v in resp.headers.items() if k in KEEP_HEADERS}
        if resp.status in (403, 429):
            status, h, body, err = self._diag or (resp.status, resp.headers, b"", b"")
            diag = NT.safe_diagnostic(resp.status, h, body)
            if "message" not in diag:  # the body is not always shown by gh: the scrubbed `gh: <message> (HTTP nnn)` line is the fallback
                m = _GH_ERROR_LINE.match((err or b"").strip())
                if m:
                    diag["message"] = NT._diag_text(m.group(1).decode("latin-1"), 300)
            raise self._stop(resp.status, resp.headers, endpoint, None, diag)
        if resp.status == 304:
            self.unchanged.append(endpoint)
            return A.Response(304, b"", headers)
        if resp.status == 200:
            etag = resp.headers.get("etag")
            if etag and ETAG_RE.match(etag):
                self.etags[endpoint] = etag
            return A.Response(200, minimize(endpoint, resp.body), headers)
        return A.Response(resp.status, b"", headers)
