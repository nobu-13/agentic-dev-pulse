#!/usr/bin/env python3
"""WP8-B Pilot 1 driver: Kiro Crew only, three GitHub sources, SOURCE-ACQUISITION budget 10, one manual run, no retry, no Agent, no analysis, no delivery.

    python3 scripts/wp8b_pilot1.py PILOT_DIR --expect-head <40 hex HEAD> --previous-pilot-dir OLD_PILOT_DIR --approval-ref REF --confirm-pilot1 [--with-kiro-run]

A re-run must name the earlier stopped Pilot (--previous-pilot-dir, read only, never written) and a human approval reference (--approval-ref, recorded in the
report). It is refused before any request when the earlier stop is not released by time: a Retry-After or rate-limit reset in the future, or an unknown resume
time and the UTC day of the block is not over (the rule of kiro_backfill.acknowledge_block).

PILOT_DIR must be NEW or empty, outside the repository and outside any git work tree. It receives (all created here):
  clone/                isolated local clone (no network) at the pinned HEAD; cwd of the run
  overlay/              runtime-only registry overlay (the three Crew sources enabled; NEVER committed; production sources.json is untouched)
  kiro-pilot1-state/    Kiro Run State (the common --state-root; budget 10 and a 403/429 stop live here)
  private/              raw (reduced) responses and CLI logs, mode 0700, never committed
  out/                  plan.json, plan-summary.json and the REDACTED report (pilot1-report.json / .md); only the report may be committed

The Pilot is an explicit MANUAL run: `plan` has no --scheduled-definition and `kiro-run` gets --manual-run, so the Scheduled Task product-parameter enforcement
(`scheduled_params.enforce`, state root <WORK>/kiro-state, composed prompt additions) does not apply; the pilot passes its own state root and --request-budget 10, the
same value as docs/ops/scheduled-task-parameters/kiro.json. A scheduled run never uses this script.

The collection itself is the production CLI (`adp.cli plan`, optionally `kiro-run`) with the production Registry, Permission Gate, NetTransport and Run State. The
only addition is the overlay hook adp.registry.set_pilot_overlay (read by Registry.load_with_overlay, in process only), which accepts an overlay that differs from sources.json only in
the enablement record of Kiro sources and only when the state root lies outside the repository. `run_pilot` takes an injectable gh runner and git runner for the
synthetic tests (tests/adp/test_adp_wp8b_pilot1.py) and an injectable gh runner; the command line always uses the real `gh` runner.

TRANSPORT (WP8-B, docs/design/phase-2/wp8b-github-transport-decision.md): the three Crew sources are GitHub API sources, so they are read through the GitHub path
(`gh api --method GET`, github_source.GitHubSourceClient, hop-bounded budget, a redirect stops the run). `plan` and `kiro-run` get use_gh and the gh runner by an in
process wrapper of kiro_cli.plan_client / kiro_cli.run (restored afterwards). Every gh call goes through the Recorder (endpoint allowlist, cap, reduced private copy).
The old direct HTTPS 403 cause is still UNKNOWN on this path and the authenticity of the Gateway to GitHub is UNVERIFIED; this is not a bypass of that 403.
ACCESS-SCOPE CONFIRMATION = the first source request returns 200 or 304 (no 403/404). 403, 404, 429 or any observed redirect stops the run at once; it is
reported as an access-scope or limit result, never retried. `--state-check` (`gh api rate_limit`) is NOT used in Pilot 1: that read would bypass hop
detection, the budget and the persisted stop, so run_pilot refuses it (STATE_CHECK_NOT_ALLOWED) before anything else.
LAUNCH CAP: at most LAUNCH_CAP (5: tags page 1, releases page 1, CHANGELOG.md, README.md, at most one extra next page) gh launches; the next one is refused
before it starts (LAUNCH_CAP_REACHED, reported INCOMPLETE). The caller may set it (--launch-cap, 1..5, hard maximum 5: LAUNCH_CAP_INVALID above 5). BUDGET_CONTRACT (github_source) is recorded in the report
as `budget_guarantee`. The report counts gh LAUNCHES (not observed hops); URLs are the logical GitHub endpoint, the transport is gh via the Kiro gateway.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import adapters as A  # noqa: E402
from adp import cli as CLI  # noqa: E402
from adp import github_source as GS  # noqa: E402
from adp import net_transport as NT  # noqa: E402
from adp import registry as REG  # noqa: E402
from adp.util import iso, read_json, utc_now  # noqa: E402

KC = importlib.import_module("adp.kiro_cli")  # the explicit Kiro entry; reached by name, like the lazy hook of adp.cli (no static import of a Kiro module)

SCHEMA = "adp-wp8b-pilot1-report/v1"
NOT_MEASURED = "NOT_MEASURED"
STATE_FILE = "kiro-run-state.json"  # written by the production Kiro Run State below the state root
PILOT_SOURCES = ("kiro-crew-git-tags", "kiro-crew-release-meta", "kiro-crew-git-files")
REQUEST_BUDGET = 10
LAUNCH_CAP = 5  # tags page 1, releases page 1, CHANGELOG.md, README.md, at most one extra next page
PILOT_MAX_LAUNCH_CAP = 5  # the Pilot hard maximum of gh launches; the budget contract (BUDGET_GUARANTEE) is stated for this cap only
TRANSPORT_NOTE = "gh via Kiro gateway (actual host is the gateway)"
SESSION_CAP = 3  # docs/ops/scheduled-tasks/kiro.json
REPO_PATH = "repos/kirodotdev/KiroCrew"
ALLOWED_PATHS = ("/%s/tags" % REPO_PATH, "/%s/releases" % REPO_PATH, "/%s/contents/CHANGELOG.md" % REPO_PATH, "/%s/contents/README.md" % REPO_PATH)
SUBDIRS = ("clone", "overlay", "kiro-pilot1-state", "private", "out")
TOKEN_ENVS = ("GITHUB_TOKEN", "GH_TOKEN", "GITHUB_PAT")
OVERLAY_MARK = "PILOT1-RUNTIME-OVERLAY (not a production enablement; never committed)"
FORBIDDEN_KEYS = frozenset({"body", "body_html", "assets", "author", "content", "token", "authorization", "headers", "raw"})
MAX_STRING = 300
TOKEN_LIKE = re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,}|\bBearer\s+\S{8,}")
VERSION_ONLY = re.compile(r"^[vV]?\d+(\.\d+)*([-+.][0-9A-Za-z.]+)?$")
APPROVAL_REF_MAX = 200
CHANGE_NOTE_MAX = 500
LIVE_CHECKS_NEEDED = (
    "GitHub terms for automated GET of public repository metadata: read live 2026-12-17, no prohibition (docs/ops/wp8b-pilot1-terms-check.md section 5). AUP section 7 on publication is open (human decision), not a Pilot 1 condition",
    "kirodotdev/KiroCrew public and Apache-2.0: page reachable 2026-12-17, license VERIFIED 2026-12-08 (terms-check record). A metadata lookup would count against the 10 requests, so this run makes none",
    "License scope: Apache-2.0 covers repository files only. API responses and Release object bodies are not covered; third-party text inside files was not reviewed",
)


class PilotRefused(Exception):
    """A pre-run check failed. Nothing was requested."""

    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail) if detail else code)
        self.code = code


# ---------------------------------------------------------------- helpers
def git_out(args, cwd):
    p = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, check=False)
    if p.returncode != 0:
        raise PilotRefused("GIT_FAILED", "git %s" % args[0])
    return p.stdout


def _real(p):
    return os.path.realpath(os.fspath(p))


def inside(path, base):
    p, b = _real(path), _real(base)
    return p == b or p.startswith(b + os.sep)


def in_git_worktree(path):
    """True when `path` or an ancestor holds a .git entry (it is inside a git work tree)."""
    p = _real(path)
    while True:
        if os.path.exists(os.path.join(p, ".git")):
            return True
        parent = os.path.dirname(p)
        if parent == p:
            return False
        p = parent


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def ensure_private_dir(path):
    os.makedirs(path, mode=0o700, exist_ok=True)
    os.chmod(path, 0o700)
    if stat.S_IMODE(os.stat(path).st_mode) != 0o700:
        raise PilotRefused("PRIVATE_DIR_MODE", "private dir is not mode 0700")


def write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data, sort_keys=True))


# ---------------------------------------------------------------- pre-run checks (fail closed)
PROBE_TOKEN = "ghp_PREFLIGHTPROBE0123456789abcdef"


def check_tokens_not_printed(env):
    """Proves, before any request, that a token cannot reach a file this script writes. Three probes, each raising PilotRefused("TOKEN_LEAK_CHECK_FAILED"):
    (1) walk_redaction rejects a report string holding the probe token and every token present in `env`;
    (2) a Recorder fed a request with Authorization / Cookie headers carrying those tokens writes nothing containing them (private files checked);
    (3) the production opener (net_transport.https_opener) has no code path that sets an Authorization header."""
    import inspect
    import tempfile
    tokens = [PROBE_TOKEN] + [v for v in (env.get(k) for k in TOKEN_ENVS) if v]

    def fail(why):
        raise PilotRefused("TOKEN_LEAK_CHECK_FAILED", why)

    for t in tokens:
        for probe in ("x%sy" % t, "Bearer " + t):
            try:
                walk_redaction({"note": probe}, tokens)
            except ValueError:
                continue
            fail("the report redactor accepts a token value")
        try:
            walk_redaction({"authorization": "x"}, tokens)
        except ValueError:
            continue
        fail("the report redactor accepts an authorization key")
    if re.search(r"authorization|bearer", inspect.getsource(NT.https_opener), re.I):
        fail("the production opener handles an Authorization header")
    tmp = tempfile.mkdtemp(prefix="pilot1-token-probe-")
    try:
        hdrs = {"Authorization": "Bearer " + " ".join(tokens), "Cookie": "s=" + tokens[0], "Accept": "application/json"}
        probe = Recorder(lambda m, u, h, t_, mb: (200, {"content-type": "application/json"}, b"[]"), tmp)
        probe("GET", "https://api.github.com/%s/tags" % REPO_PATH, hdrs, 1, 1024)
        seen = ""
        for d, _, fs in os.walk(tmp):
            for f in fs:
                with open(os.path.join(d, f), "rb") as fh:
                    seen += fh.read().decode("utf-8", "replace")
        if not os.listdir(tmp):
            fail("the recorder probe wrote no file, so nothing was checked")
        if any(t in seen for t in tokens) or "Bearer" in seen:
            fail("the recorder wrote a credential to disk")
    finally:
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


def _previous_stop(previous_dir):
    """The saved 403/429 or REDIRECT_OBSERVED stop of an earlier Pilot, read only. Returns the block dict (an active block, or the last acknowledged HTTP block from block_history)."""
    st = _load(os.path.join(previous_dir, "kiro-pilot1-state", STATE_FILE))
    if not isinstance(st, dict):
        raise PilotRefused("PREVIOUS_STATE_UNREADABLE", "the earlier Pilot's Run State cannot be read")
    blk = st.get("block")
    if not isinstance(blk, dict):
        hist = st.get("block_history")
        blk = hist[-1] if isinstance(hist, list) and hist and isinstance(hist[-1], dict) else None
    code = str((blk or {}).get("code", ""))
    if not blk or not (code.startswith("HTTP_") or code == "REDIRECT_OBSERVED"):
        raise PilotRefused("PREVIOUS_NOT_STOPPED", "the earlier Pilot has no saved 403/429 or REDIRECT_OBSERVED stop; this script re-runs only after such a stop")
    return blk


def check_rerun(previous_dir, approval_ref, pilot_dir, now, change_note=None):
    """Refuses (before any request) a re-run that does not name the earlier stop, has no human approval reference, or starts before the stop is released by time.
    Reads the earlier directory only. Returns the record that goes into the report."""
    if not isinstance(previous_dir, str) or not previous_dir.strip():
        raise PilotRefused("PREVIOUS_PILOT_REQUIRED", "--previous-pilot-dir must name the earlier stopped Pilot")
    ref = approval_ref.strip() if isinstance(approval_ref, str) else ""
    if not ref:
        raise PilotRefused("APPROVAL_REF_REQUIRED", "--approval-ref must be a non-empty human approval reference")
    if len(ref) > APPROVAL_REF_MAX or re.search(r"[\x00-\x1f\x7f]", ref) or TOKEN_LIKE.search(ref):
        raise PilotRefused("APPROVAL_REF_INVALID", "the approval reference is too long, has control characters or looks like a token")
    if inside(previous_dir, pilot_dir) or inside(pilot_dir, previous_dir):
        raise PilotRefused("PREVIOUS_PILOT_SAME_DIR", "the earlier Pilot directory must be a different, unrelated directory")
    blk = _previous_stop(_real(previous_dir))
    note = None
    if blk.get("code") == "REDIRECT_OBSERVED":  # a redirect stop needs a recorded note on the cause-related change; a new directory alone is not enough
        note = change_note.strip() if isinstance(change_note, str) else ""
        if not note:
            raise PilotRefused("CHANGE_NOTE_REQUIRED", "--change-note must describe the cause-related change after a REDIRECT_OBSERVED stop")
        if len(note) > CHANGE_NOTE_MAX or re.search(r"[\x00-\x1f\x7f]", note) or TOKEN_LIKE.search(note):
            raise PilotRefused("CHANGE_NOTE_INVALID", "the change note is too long, has control characters or looks like a token")
    epoch = blk.get("resume_at_epoch")
    if type(epoch) is int:
        if now.timestamp() < epoch:
            raise PilotRefused("PREVIOUS_STOP_NOT_RELEASED", "Retry-After or the rate-limit reset of the earlier stop is still in the future")
    else:
        at = blk.get("blocked_at")
        if not isinstance(at, str) or at[:10] >= now.strftime("%Y-%m-%d"):
            raise PilotRefused("PREVIOUS_STOP_NOT_RELEASED", "the earlier stop has no known resume time and its UTC day is not over")
    return {"previous_stop_code": blk.get("code"), "previous_blocked_at": blk.get("blocked_at"), "previous_resume_at_epoch": epoch if type(epoch) is int else None,
            "approval_ref": ref, "change_note": note, "previous_state_modified": False}


def preflight(repo, pilot_dir, expect_head, request_budget, env, git=git_out, launch_cap=LAUNCH_CAP):
    """Returns the list of passed check names and the production sources.json sha256. Raises PilotRefused on the first failure; nothing is created yet."""
    done = []

    def ok(name):
        done.append(name)

    if not (isinstance(expect_head, str) and re.fullmatch(r"[0-9a-f]{40}", expect_head)):
        raise PilotRefused("HEAD_NOT_PINNED", "--expect-head must be the full 40 hex commit id")
    if git(["rev-parse", "HEAD"], repo).strip() != expect_head:
        raise PilotRefused("HEAD_MISMATCH", "repository HEAD is not the pinned commit")
    ok("head_pinned")
    if git(["status", "--porcelain"], repo).strip():
        raise PilotRefused("TREE_NOT_CLEAN", "the repository work tree has changes")
    ok("tree_clean")
    if request_budget != REQUEST_BUDGET or type(request_budget) is not int:
        raise PilotRefused("BUDGET_NOT_10", "the request budget must be exactly %d" % REQUEST_BUDGET)
    ok("budget_exactly_10")
    try:
        GS.validate_launch_cap(launch_cap)
        if launch_cap is not None and launch_cap > PILOT_MAX_LAUNCH_CAP:
            raise NT.NetError("CONFIG_INVALID", "launch cap above the Pilot maximum")
    except NT.NetError:
        raise PilotRefused("LAUNCH_CAP_INVALID", "the launch cap must be an integer from 1 to %d" % PILOT_MAX_LAUNCH_CAP)
    if launch_cap is None:
        raise PilotRefused("LAUNCH_CAP_INVALID", "the launch cap is required in Pilot 1")
    ok("launch_cap_%d" % launch_cap)
    if inside(pilot_dir, repo) or inside(repo, pilot_dir):
        raise PilotRefused("PILOT_DIR_IN_REPO", "the pilot directory must be outside the repository")
    if in_git_worktree(pilot_dir):
        raise PilotRefused("PILOT_DIR_IN_WORKTREE", "the pilot directory must not be inside any git work tree")
    if os.path.exists(pilot_dir) and os.listdir(pilot_dir):
        raise PilotRefused("PILOT_DIR_NOT_EMPTY", "the pilot directory must be new or empty (one manual run)")
    ok("pilot_dir_isolated")
    if env.get("ADP_ENABLE_REMOTE_WRITES") == "1":
        raise PilotRefused("REMOTE_WRITES_ENABLED", "ADP_ENABLE_REMOTE_WRITES=1 must not be set for a collection pilot")
    ok("remote_writes_off")
    check_tokens_not_printed(env)  # raises PilotRefused; a real probe of the redactor, the recorder and the opener (see its docstring)
    ok("tokens_not_printed")
    if REG.PILOT_OVERLAY["path"] is not None:
        raise PilotRefused("OVERLAY_PRESET", "a pilot overlay is already set in this process")
    shipped = os.path.join(repo, "sources.json")
    doc = read_json(shipped)
    enabled = sorted(s["source_id"] for s in doc["sources"] if s["enabled"] is True)
    kiro_enabled = [s for s in doc["sources"] if s["package_id"] == "kiro" and s["enabled"] is True]
    if kiro_enabled:
        raise PilotRefused("PRODUCTION_KIRO_ENABLED", "production sources.json has an enabled Kiro source")
    ok("production_kiro_sources_disabled (%d enabled sources in total, all AI-DLC)" % len(enabled))
    return done, sha256_file(shipped)


def make_overlay(repo, overlay_path, now):
    """Writes the pilot-only overlay (mode 0600): sources.json with exactly the three Crew sources enabled. Returns the set of enabled Kiro source ids."""
    doc = copy.deepcopy(read_json(os.path.join(repo, "sources.json")))
    for s in doc["sources"]:
        if s["source_id"] in PILOT_SOURCES:
            s.update(enabled=True, enabled_by=OVERLAY_MARK, enabled_at=now.date().isoformat(), verified_by=OVERLAY_MARK, verified_at=now.date().isoformat())
    kiro_on = sorted(s["source_id"] for s in doc["sources"] if s["package_id"] == "kiro" and s["enabled"] is True)
    if kiro_on != sorted(PILOT_SOURCES):
        raise PilotRefused("OVERLAY_SOURCES", "the overlay must enable exactly the three pilot sources")
    os.makedirs(os.path.dirname(overlay_path), exist_ok=True)
    write_private(overlay_path, json.dumps(doc, indent=1, sort_keys=True))
    return kiro_on


# ---------------------------------------------------------------- the metered, recording opener
class Recorder:
    """Wraps the opener. It enforces the endpoint allowlist and stops at the 10-request threshold a second time (not a strict bound; the transport already does), keeps request metadata for
    the report, and writes the REDUCED response (never a raw Release body: the same reduction the transport applies) to the private directory. After any
    stop (endpoint mismatch, TLS or transport failure, invalid response, 403/429, budget) it refuses every further request: no retry, no alternate route."""

    def __init__(self, inner, private_dir, limit=REQUEST_BUDGET, clock=time.monotonic):
        self.inner, self.dir, self.limit, self.clock = inner, private_dir, limit, clock
        self.events, self.stop, self.reduced, self.diagnostic = [], None, {}, None

    def _stop(self, code):
        if self.stop is None:
            self.stop = code

    def __call__(self, method, url, headers, timeout, max_bytes):
        from urllib.parse import urlsplit
        if self.stop is not None:
            raise OSError("pilot stop already set: %s" % self.stop)
        parts = urlsplit(url)
        if method != "GET" or parts.scheme != "https" or parts.hostname != "api.github.com" or parts.path not in ALLOWED_PATHS:
            self._stop("ENDPOINT_MISMATCH")
            raise OSError("ENDPOINT_MISMATCH")
        if len(self.events) >= self.limit:
            self._stop("BUDGET_EXHAUSTED")
            raise OSError("BUDGET_EXHAUSTED")
        t0 = self.clock()
        ev = {"path": parts.path, "n": len(self.events) + 1, "status": None, "ms": None, "next_link": False, "bytes": None}
        self.events.append(ev)
        try:
            status, rh, body = self.inner(method, url, dict(headers), timeout, max_bytes)
        except OSError as e:
            ev["ms"] = int((self.clock() - t0) * 1000)
            name = type(e).__name__
            self._stop("TLS_FAILURE" if "SSL" in name or "Certificate" in name or "TLS" in str(e).upper() else "TRANSPORT_FAILURE")
            raise
        ev["ms"] = int((self.clock() - t0) * 1000)
        ev["status"] = status
        low = {str(k).lower(): str(v) for k, v in dict(rh or {}).items()}
        body = b"" if body is None else bytes(body)
        ev["bytes"] = len(body)
        ev["next_link"] = 'rel="next"' in low.get("link", "")
        if status in (403, 429):
            self._stop("HTTP_%d" % status)
            self.diagnostic = NT.safe_diagnostic(status, low, body)  # whitelisted headers and a short JSON message only; never the body, cookies or credentials
        elif status == 304:
            pass  # access-scope confirmation too: conditional GET, nothing new to reduce
        elif status != 200:
            self._stop("HTTP_%d" % status)
        else:
            try:
                red = NT._github_metadata(parts.path, body)  # the reduction of the transport: a Release body, assets and author never reach the disk
                self.reduced.setdefault(parts.path, []).append(json.loads(red.decode("utf-8")))
                write_private(os.path.join(self.dir, "raw-%02d.json" % ev["n"]), {"logical_endpoint": url, "transport": TRANSPORT_NOTE, "status": status, "link": low.get("link"),
                                                                                 "content_type": low.get("content-type"), "body_reduced": json.loads(red.decode("utf-8"))})
            except NT.NetError:
                self._stop("INVALID_RESPONSE")
        return status, rh, body


class GhRecorder:
    """The gh runner the pilot hands to the GitHub path. It parses the endpoint of `gh api --method GET [-i] [-H ..] <endpoint>`, passes the call through the
    Recorder (allowlist, cap, reduced private copy, stop) whose inner opener runs the inner runner (production: github_source.PopenRunner), and returns the inner
    (code, stdout, stderr) unchanged. It exposes the inner hops/killed so the client keeps counting every observed hop. After any Recorder stop the inner runner is
    never called again."""

    def __init__(self, inner, recorder):
        self.inner, self.rec, self._last, self._args = inner, recorder, None, []

    def __getattr__(self, name):  # hops, killed, last_status of the inner runner (AttributeError for a plain runner: the client then counts 1 per call)
        if name in ("inner", "rec", "_last", "_args"):
            raise AttributeError(name)
        return getattr(self.inner, name)

    def _opener(self, method, url, headers, timeout, max_bytes):
        code, out, err = self._last = self.inner(self._args)
        status, rh, body = 0, {}, b""
        if out.startswith(b"HTTP/"):
            status, rh, body = A.GhApiClient._split(out)
        if code != 0:
            m = re.search(rb"HTTP (\d{3})", err or b"")
            status = int(m.group(1)) if m else status
        hops = getattr(self.inner, "hops", None)
        if getattr(self.inner, "killed", False) or (isinstance(hops, int) and hops > 1) or (300 <= status < 400 and status != 304):
            self.rec._stop("REDIRECT_OBSERVED")
            red = getattr(self.inner, "redirect", None)  # read only: status, redacted target and classification built by github_source.PopenRunner
            if isinstance(red, dict) and self.rec.diagnostic is None:
                self.rec.diagnostic = {"redirect": {k: red.get(k) for k in ("http_status", "target", "classification")}}
            raise OSError("REDIRECT_OBSERVED")
        if status == 0:
            self.rec._stop("TRANSPORT_FAILURE")
            raise OSError("gh failed without an HTTP status")
        return status, rh, body

    def __call__(self, args):
        self._args, self._last = list(args), None
        ep = self._args[-1] if self._args else ""
        self.rec.inner = self._opener
        try:
            self.rec("GET", "https://api.github.com/" + ep.lstrip("/").split("?")[0], {}, 1, 1 << 30)
        except OSError:
            if self._last is not None and self.rec.stop == "REDIRECT_OBSERVED":
                return self._last
            return 1, b"", b"pilot stop"  # the client raises a NETWORK AdapterError; the stop code is kept by the recorder
        return self._last


# ---------------------------------------------------------------- redacted report
def walk_redaction(obj, forbidden_values=(), path="$"):
    """Raises ValueError when the report holds a forbidden key, a long string, or a forbidden value (a token or a raw sentinel). Used on every report before it is written."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in FORBIDDEN_KEYS:
                raise ValueError("REDACTION: forbidden key %s at %s" % (k, path))
            walk_redaction(v, forbidden_values, "%s.%s" % (path, k))
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            walk_redaction(v, forbidden_values, "%s[%d]" % (path, i))
    elif isinstance(obj, str):
        if len(obj) > MAX_STRING:
            raise ValueError("REDACTION: long string at %s" % path)
        if TOKEN_LIKE.search(obj):
            raise ValueError("REDACTION: token-like value at %s" % path)
        for fv in forbidden_values:
            if fv and fv in obj:
                raise ValueError("REDACTION: forbidden value at %s" % path)


def usage_report(state):
    """The usage_report fields of the saved Run State (same names as kiro_net_state.usage_report; this script imports no kiro_* module). A class that the state did
    not measure is NOT_MEASURED. This driver starts no agent, so agent_launches is a measured 0; credits are not measured."""
    saved = (state or {}).get("requests_by_class")
    saved = saved if isinstance(saved, dict) else {}

    def cls(name):
        v = saved.get(name)
        return v if type(v) is int and v >= 0 else NOT_MEASURED
    return {"source_acquisition_hard_limit": (state or {}).get("request_budget", NOT_MEASURED), "source_acquisition_requests": cls("source_acquisition"),
            "state_check_requests": cls("state_check"), "delivery_requests": cls("delivery"), "agent_launches": 0, "credits": NOT_MEASURED,
            "limit_applies_to": "source_acquisition"}


def _e4(report):
    """E4 articleability checklist from METADATA only (no raw text was read). A text judgement is never claimed: it is NOT_DETERMINED."""
    cands = report["identity"]["new_candidates"]
    files = report["files"]
    cl = files.get("CHANGELOG.md", {})
    rel = report["release_metadata"]
    return {
        "basis": "metadata only; no raw text read; a human text review is a separate step",
        "technical_change_identifiable": "MET_BY_METADATA" if cands and cl.get("retrieved") else "NOT_MET",
        "evidence_fixable": "MET_BY_METADATA" if cands and report["origin_hash"]["all_sha256_hex"] and report["origin_hash"]["count"] >= cands else "NOT_MET",
        "developer_impact_analyzable": "NOT_DETERMINED_NO_TEXT_REVIEW" if cl.get("retrieved") else "NOT_MET",
        "not_version_only": "MET_BY_METADATA" if (cl.get("retrieved") or rel["non_version_only_names"] > 0) else "NOT_MET",
        "enough_for_ja_en": "NOT_DETERMINED_NO_TEXT_REVIEW",
    }


def build_report(*, head, now, started, ended, status, stop_reason, pre_checks, summary, plan, state, recorder, source_hash_before, source_hash_after,
                 production_clean, unexpected, kiro_run, steps, request_budget, diagnostic=None, rerun=None, state_check=None, launch_cap=LAUNCH_CAP):
    """Assembles the redacted report from the files and measured request records (never from a response body)."""
    ev = recorder.events
    comp = (plan or {}).get("source_completeness") or {}
    sc = {s["source_id"]: s for grp in ("required", "auxiliary") for s in comp.get(grp, []) if s["source_id"] in PILOT_SOURCES}
    path_source = {"/%s/tags" % REPO_PATH: "kiro-crew-git-tags", "/%s/releases" % REPO_PATH: "kiro-crew-release-meta",
                   "/%s/contents/CHANGELOG.md" % REPO_PATH: "kiro-crew-git-files", "/%s/contents/README.md" % REPO_PATH: "kiro-crew-git-files"}
    per = {sid: {"source_id": sid, "status": sc.get(sid, {}).get("status", "NOT_REPORTED"), "scope": sc.get(sid, {}).get("scope", "NOT_REPORTED"),
                 "inventory_count": sc.get(sid, {}).get("inventory_count", 0), "requests": 0, "http_statuses": [], "pages": 0, "next_link_seen": False}
           for sid in PILOT_SOURCES}
    for e in ev:
        p = per[path_source[e["path"]]]
        p["requests"] += 1
        p["http_statuses"].append(e["status"])
        p["pages"] += 1 if e["status"] == 200 else 0
        p["next_link_seen"] = p["next_link_seen"] or e["next_link"]
    tags = {t["name"] for r in recorder.reduced.get("/%s/tags" % REPO_PATH, []) for t in r if isinstance(t, dict) and "name" in t}
    rels = [x for r in recorder.reduced.get("/%s/releases" % REPO_PATH, []) for x in r if isinstance(x, dict)]
    rel_tags = {x.get("tag_name") for x in rels if x.get("tag_name")}
    t_ok, r_ok = per["kiro-crew-git-tags"]["status"] == "OK", per["kiro-crew-release-meta"]["status"] == "OK"
    corr = "NOT_DETERMINED" if not (t_ok and r_ok) else ("MATCH" if tags == rel_tags else "MISMATCH")
    files = {}
    for fname in ("CHANGELOG.md", "README.md"):
        evs = [e for e in ev if e["path"].endswith("/" + fname)]
        red = [x for r in recorder.reduced.get("/%s/contents/%s" % (REPO_PATH, fname), []) for x in ([r] if isinstance(r, dict) else r)]
        files[fname] = {"requested": bool(evs), "http_status": evs[0]["status"] if evs else None, "retrieved": bool(evs and evs[0]["status"] == 200 and red),
                        "size_bytes": red[0].get("size") if red and isinstance(red[0].get("size"), int) else None}
    cands = (plan or {}).get("candidates") or []
    by_dec, reasons, keys = {}, {}, []
    for c in cands:
        by_dec[c["decision"]] = by_dec.get(c["decision"], 0) + 1
        if c.get("reason_code"):
            reasons[c["reason_code"]] = reasons.get(c["reason_code"], 0) + 1
        keys.append(c.get("canonical_key"))
    new = [c for c in cands if c["decision"] in ("NEW", "CONTENT_UPDATE")]
    hashes = sorted(c["content_sha256"] for c in cands if isinstance(c.get("content_sha256"), str))
    hex_ok = bool(hashes) and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes)
    names = [x.get("name") or "" for x in rels]
    crew = ((summary or {}).get("divisions") or {}).get("divisions", {}).get("crew", {})
    st = state or {}
    usage = usage_report(st)
    rep = {
        "schema_version": SCHEMA, "generated_at": iso(now), "head": head, "package": "kiro", "pilot": "WP8-B Pilot 1",
        "status": status, "stop_reason": stop_reason,
        "scope": {"sources": list(PILOT_SOURCES), "files": ["CHANGELOG.md", "README.md"], "not_collected": ["kiro.dev changelog", "RSS/Atom", "blog", "docs", "Release body"]},
        "manual_runs": 1, "automatic_retries": 0, "articles_analysed": 0, "agent_launches": 0, "candidate_prs": 0, "delivery": "NONE",
        "pre_run_checks_passed": list(pre_checks),
        "requests": {"source_acquisition_limit": request_budget, "source_acquisition_requests": len(ev), "counting_basis": "gh launches (one per gh invocation; not observed hops)",
                     "gh_launches": len(ev), "launch_cap": launch_cap, "state_recorded_total": st.get("requests_total"),
                     "per_source": {sid: per[sid]["requests"] for sid in PILOT_SOURCES}, "budget_expanded": False},
        "sources": [per[sid] for sid in PILOT_SOURCES],
        "pagination": {"max_pages_per_endpoint": 10, "per_page": 100, "next_link_seen": any(e["next_link"] for e in ev), "pages_fetched": sum(1 for e in ev if e["status"] == 200)},
        "tags_vs_release_metadata": {"tags": len(tags), "releases": len(rels), "matched": len(tags & rel_tags), "correspondence": corr,
                                     "tags_without_release": sorted(tags - rel_tags)[:50], "releases_without_tag": sorted(rel_tags - tags)[:50]},
        "release_metadata": {"stable": sum(1 for x in rels if not x.get("prerelease") and not x.get("draft")), "prerelease": sum(1 for x in rels if x.get("prerelease")),
                             "draft": sum(1 for x in rels if x.get("draft")), "non_version_only_names": sum(1 for n in names if n and not VERSION_ONLY.match(n)),
                             "release_body_collected": False},
        "files": files,
        "identity": {"candidates": len(cands), "by_decision": by_dec, "reason_codes": reasons, "new_candidates": len(new),
                     "distinct_canonical_keys": len(set(keys)), "duplicate_canonical_key_groups": len(keys) - len(set(keys)),
                     "dedup_excluded": sum(v for k, v in by_dec.items() if k == "EXCLUDED")},
        "origin_hash": {"count": len(hashes), "all_sha256_hex": hex_ok, "digest": hashlib.sha256("\n".join(hashes).encode()).hexdigest() if hashes else None},
        "crew_division": {"package_state": (plan or {}).get("package_state"), "collection_state": crew.get("collection_state"), "review_eligible": crew.get("review_eligible"),
                          "blocking_divisions": ((summary or {}).get("divisions") or {}).get("blocking_divisions"), "publishable_updates": sum(1 for v in ((summary or {}).get("update_review") or {}).values() if v.get("publishable")),
                          "judgement": "Crew only; package stays COLLECTION_PARTIAL (ide, cli, web, powers have no source); not a whole-Kiro coverage claim"},
        "timings": {"elapsed_s": round(max(0.0, (ended - started).total_seconds()), 3), "request_ms": [e["ms"] for e in ev]},
        "usage_report": usage,
        "steps": steps,
        "kiro_run": kiro_run,
        "invariants": {"production_sources_json_sha256_before": source_hash_before, "production_sources_json_sha256_after": source_hash_after,
                       "production_sources_json_unchanged": source_hash_before == source_hash_after and production_clean, "unexpected_writes": unexpected},
        "live_checks_still_needed": list(LIVE_CHECKS_NEEDED),
        "no_alternate_route_after_403_429": True,
        "stop_diagnostic": diagnostic,
        "rerun": rerun,
        "budget_guarantee": list(GS.BUDGET_CONTRACT),
        "transport": {"path": "gh api (GitHubSourceClient)", "note": TRANSPORT_NOTE, "endpoints": "logical GitHub REST endpoints (repos/...); the actual host is the gateway",
                      "state_check": state_check or {"performed": False},
                      "access_scope_confirmation": _access_scope(ev), "direct_https_403_cause": "UNKNOWN", "gateway_authenticity": "UNVERIFIED"},
    }
    rep["e4_articleability"] = _e4({"identity": rep["identity"], "files": files, "origin_hash": rep["origin_hash"], "release_metadata": rep["release_metadata"]})
    return rep


def _access_scope(ev):
    """CONFIRMED when the first source request returned 200/304; DENIED_OR_LIMITED when it returned 403/404/429 or no status; NOT_REQUESTED without a request."""
    if not ev:
        return "NOT_REQUESTED"
    return "CONFIRMED" if ev[0]["status"] in (200, 304) else "DENIED_OR_LIMITED"


def render_markdown(r):
    L = ["# WP8-B Pilot 1 report (redacted, metadata only)", "",
         "- status: **%s**; stop reason: **%s**; HEAD `%s`; generated %s" % (r["status"], r["stop_reason"] or "NONE", r["head"], r["generated_at"]),
         "- source-acquisition gh launches: %d of %d (launch cap %s; counted per launch, not per observed hop; per source: %s); budget expanded: no; automatic retries: 0" % (
             r["requests"]["source_acquisition_requests"], r["requests"]["source_acquisition_limit"], r["requests"]["launch_cap"],
             ", ".join("%s=%d" % kv for kv in r["requests"]["per_source"].items())),
         "- articles analysed: 0; agent launches: %s; credits: %s; Candidate PR: 0; delivery: none" % (r["usage_report"]["agent_launches"], r["usage_report"]["credits"]),
         "", "| source | status | scope | inventory | requests | HTTP |", "|---|---|---|---|---|---|"]
    for s in r["sources"]:
        L.append("| %s | %s | %s | %s | %d | %s |" % (s["source_id"], s["status"], s["scope"], s["inventory_count"], s["requests"], ",".join(str(x) for x in s["http_statuses"]) or "-"))
    t = r["tags_vs_release_metadata"]
    L += ["", "- pagination: pages fetched %d, next link seen: %s" % (r["pagination"]["pages_fetched"], r["pagination"]["next_link_seen"]),
          "- tags vs release metadata: tags %d, releases %d, matched %d, **%s**" % (t["tags"], t["releases"], t["matched"], t["correspondence"]),
          "- release status: stable %d, prerelease %d, draft %d (release body not collected)" % (r["release_metadata"]["stable"], r["release_metadata"]["prerelease"], r["release_metadata"]["draft"]),
          "- CHANGELOG.md: retrieved=%s (HTTP %s, %s bytes); README.md: retrieved=%s (HTTP %s, %s bytes)" % (
              r["files"]["CHANGELOG.md"]["retrieved"], r["files"]["CHANGELOG.md"]["http_status"], r["files"]["CHANGELOG.md"]["size_bytes"],
              r["files"]["README.md"]["retrieved"], r["files"]["README.md"]["http_status"], r["files"]["README.md"]["size_bytes"]),
          "- identity: %d candidates, %d new, decisions %s, reasons %s, distinct canonical keys %d" % (
              r["identity"]["candidates"], r["identity"]["new_candidates"], json.dumps(r["identity"]["by_decision"], sort_keys=True),
              json.dumps(r["identity"]["reason_codes"], sort_keys=True), r["identity"]["distinct_canonical_keys"]),
          "- origin hashes: %d (all sha256 hex: %s), digest `%s`" % (r["origin_hash"]["count"], r["origin_hash"]["all_sha256_hex"], r["origin_hash"]["digest"]),
          "- Crew division: %s" % json.dumps(r["crew_division"], sort_keys=True),
          "- budget contract: %s" % "; ".join(r["budget_guarantee"]),
          "- timings: %s s total; per request ms %s" % (r["timings"]["elapsed_s"], r["timings"]["request_ms"]),
          "- E4 (%s): %s" % (r["e4_articleability"]["basis"], ", ".join("%s=%s" % (k, v) for k, v in r["e4_articleability"].items() if k != "basis")),
          "- invariants: sources.json unchanged=%s; unexpected writes=%s" % (r["invariants"]["production_sources_json_unchanged"], r["invariants"]["unexpected_writes"] or "none"),
          "- stop diagnostic: %s" % (json.dumps(r["stop_diagnostic"], sort_keys=True) if r.get("stop_diagnostic") else "none"),
          "- transport: %s" % json.dumps(r["transport"], sort_keys=True),
          "- re-run: %s" % (json.dumps(r["rerun"], sort_keys=True) if r.get("rerun") else "none (first run)"),
          "", "## Live checks still needed"] + ["- %s" % x for x in r["live_checks_still_needed"]]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- the run
def _cli(argv, log_path):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            rc = CLI.main(argv)
        except SystemExit as e:
            rc = e.code if isinstance(e.code, int) else 2
    write_private(log_path, "rc=%s\n--- stdout\n%s\n--- stderr\n%s\n" % (rc, out.getvalue(), err.getvalue()))
    return rc, err.getvalue()


def _clone(repo, dest, head, git):
    git(["clone", "--quiet", "--no-hardlinks", repo, dest], os.path.dirname(dest))
    git(["checkout", "--quiet", "--detach", head], dest)


def run_pilot(repo, pilot_dir, expect_head, *, gh_runner=None, with_kiro_run=False, state_check=False, request_budget=REQUEST_BUDGET, launch_cap=LAUNCH_CAP, env=None, git=git_out, clone=None, clock=utc_now,
              previous_pilot_dir=None, approval_ref=None, change_note=None):
    """Runs Pilot 1 once. Returns the redacted report dict (also written to out/pilot1-report.json and .md). Raises PilotRefused before any request when a pre-run
    check fails. `gh_runner` (default: the production github_source.PopenRunner) and `git`/`clone` are injected only by the synthetic tests. The three Crew
    sources always use the GitHub path (use_gh). `state_check` must stay False (STATE_CHECK_NOT_ALLOWED). `launch_cap` (default 5, 1..5) is the most gh launches."""
    if state_check:  # `gh api rate_limit` would bypass hop detection, the budget and the persisted stop: not used in Pilot 1
        raise PilotRefused("STATE_CHECK_NOT_ALLOWED", "--state-check is not used in Pilot 1 (it would bypass hop detection, the budget and the persisted stop)")
    env = dict(os.environ if env is None else env)
    repo, pilot_dir = _real(repo), os.path.abspath(pilot_dir)
    rerun = check_rerun(previous_pilot_dir, approval_ref, pilot_dir, clock(), change_note)  # every real execution is a re-run after the saved 403 stop: never skipped
    checks, hash_before = preflight(repo, pilot_dir, expect_head, request_budget, env, git, launch_cap)
    checks.append("rerun_guard_previous_stop_released_and_approval_ref_present")
    now = clock()
    os.makedirs(pilot_dir, exist_ok=True)
    paths = {d: os.path.join(pilot_dir, d) for d in SUBDIRS}
    ensure_private_dir(paths["private"])
    if in_git_worktree(paths["private"]) or inside(paths["private"], repo):
        raise PilotRefused("PRIVATE_DIR_IN_WORKTREE", "the private directory must be outside the repository and any git work tree")
    checks.append("private_dir_outside_repo_mode_0700")
    for d in ("overlay", "out"):
        os.makedirs(paths[d], exist_ok=True)
    (clone or _clone)(repo, paths["clone"], expect_head, git)
    if git(["rev-parse", "HEAD"], paths["clone"]).strip() != expect_head or sha256_file(os.path.join(paths["clone"], "sources.json")) != hash_before:
        raise PilotRefused("CLONE_MISMATCH", "the isolated clone is not the pinned commit")
    checks.append("isolated_clone_at_pinned_head")
    overlay_path = os.path.join(paths["overlay"], "sources.pilot.json")
    enabled = make_overlay(repo, overlay_path, now)
    checks.append("overlay_enables_only_%s" % "+".join(enabled))
    tokens = [v for v in (env.get(k) for k in TOKEN_ENVS) if v]  # read only to prove they never reach the report; the production opener sends no credential
    REG.set_pilot_overlay(overlay_path)
    rec = Recorder(None, paths["private"])
    runner = GhRecorder(gh_runner or GS.PopenRunner(), rec)
    real_plan_client, real_run, cwd = KC.plan_client, KC.run, os.getcwd()
    KC.plan_client = lambda a_, reg_, now_, *x, **k: real_plan_client(a_, reg_, now_, *x, **dict(k, use_gh=True, gh_runner=runner, gh_max_launches=launch_cap))  # the GitHub path for the Crew sources
    KC.run = lambda a_, vt_, *x, **k: real_run(a_, vt_, *x, **dict(k, use_gh=True, gh_runner=runner, gh_max_launches=launch_cap))
    started, steps, plan_rc, err_text, kiro_run = clock(), [], None, "", None
    out_plan, state_root = os.path.join(paths["out"], "plan"), paths["kiro-pilot1-state"]
    try:
        os.chdir(paths["clone"])
        plan_rc, err_text = _cli(["plan", "--package", "kiro", "--out", out_plan, "--state-root", state_root, "--request-budget", str(request_budget),
                                  "--session-cap", str(SESSION_CAP), "--data-dir", os.path.join(paths["clone"], "data")], os.path.join(paths["private"], "cli-plan.log"))
        steps.append({"step": "plan", "exit_code": plan_rc})
        stopped_now = rec.stop is not None or _state_block(state_root) is not None
        if with_kiro_run and plan_rc == 0 and not stopped_now and os.path.exists(os.path.join(out_plan, "plan.json")):
            out_run = os.path.join(paths["out"], "kiro-run")
            rc2, _ = _cli(["kiro-run", "--plan", os.path.join(out_plan, "plan.json"), "--state-root", state_root, "--scheduled-definition",
                           os.path.join("docs", "ops", "scheduled-tasks", "kiro.json"), "--manual-run", "--mode", "DRY_RUN", "--request-budget", str(request_budget),
                           "--agent-launches", "0", "--out", out_run], os.path.join(paths["private"], "cli-kiro-run.log"))
            steps.append({"step": "kiro-run", "exit_code": rc2})
            kiro_run = _kiro_run_meta(out_run)
    finally:
        os.chdir(cwd)
        KC.plan_client, KC.run = real_plan_client, real_run
        REG.set_pilot_overlay(None)
    ended = clock()
    plan = _load(os.path.join(out_plan, "plan.json"))
    summary = _load(os.path.join(out_plan, "plan-summary.json"))
    state = _load(os.path.join(state_root, STATE_FILE))
    hash_after = sha256_file(os.path.join(repo, "sources.json"))
    production_clean = not git(["status", "--porcelain"], repo).strip() and git(["rev-parse", "HEAD"], repo).strip() == expect_head
    unexpected = _unexpected_writes(pilot_dir, paths, git)
    if hash_after != hash_before:
        unexpected.append("production sources.json changed")
    if not production_clean:
        unexpected.append("production repository work tree or HEAD changed")
    status, reason = _judge(rec, state, plan, request_budget, plan_rc, err_text, unexpected, launch_cap)
    rep = build_report(head=expect_head, now=now, started=started, ended=ended, status=status, stop_reason=reason, pre_checks=checks, summary=summary, plan=plan, state=state,
                       recorder=rec, source_hash_before=hash_before, source_hash_after=hash_after, production_clean=production_clean, unexpected=unexpected,
                       kiro_run=kiro_run, steps=steps, request_budget=request_budget, launch_cap=launch_cap,
                       diagnostic=rec.diagnostic or ((state or {}).get("block") or {}).get("diagnostic"), rerun=rerun)
    walk_redaction(rep, tokens)
    write_private(os.path.join(paths["out"], "pilot1-report.json"), json.dumps(rep, indent=1, sort_keys=True))
    write_private(os.path.join(paths["out"], "pilot1-report.md"), render_markdown(rep))
    return rep


def _load(path):
    try:
        return read_json(path)
    except (OSError, ValueError):
        return None


def _state_block(state_root):
    st = _load(os.path.join(state_root, STATE_FILE))
    return (st or {}).get("block")


def _kiro_run_meta(out_run):
    r = _load(os.path.join(out_run, "kiro-run.json")) or {}
    return {"outcome": r.get("outcome"), "stop_codes": r.get("stop_codes"), "targets_prepared_for_later_analysis": len(r.get("analyses") or []),
            "requests_in_bundle_stage": r.get("requests_in_bundle_stage"), "analysis_performed": False, "note": "inputs only; no Agent was started"}


def _unexpected_writes(pilot_dir, paths, git):
    out = []
    extra = sorted(set(os.listdir(pilot_dir)) - set(SUBDIRS))
    if extra:
        out.append("unexpected entries in the pilot directory: %s" % ",".join(extra))
    if os.path.isdir(paths["clone"]) and git(["status", "--porcelain"], paths["clone"]).strip():
        out.append("the isolated clone changed")
    return out


def _judge(rec, state, plan, budget, plan_rc, err_text, unexpected, launch_cap=None):
    """(status, stop_reason). STOPPED: a stop condition (E5) fired. INCOMPLETE: no stop but the three sources did not all complete (the budget is never expanded).
    COMPLETE: all three sources OK with an exhaustive scope. Priority: unexpected write, recorder stop (endpoint, TLS, transport, 403/429, invalid), saved block, budget."""
    if unexpected:
        return "STOPPED", "UNEXPECTED_WRITE"
    if rec.stop:
        return "STOPPED", "BUDGET_EXHAUSTED" if rec.stop == "BUDGET_EXHAUSTED" else rec.stop
    block = (state or {}).get("block")
    if block:
        return "STOPPED", str(block.get("code") or "ACCESS_RESTRICTED")
    if plan_rc not in (0, None) or plan is None:
        return "STOPPED", "PLAN_REFUSED"
    comp = plan.get("source_completeness") or {}
    sc = {s["source_id"]: s for grp in ("required", "auxiliary") for s in comp.get(grp, [])}
    # The tags source is read as the latest page only (no full tag history), so LIMITED is its expected scope when a next page exists.
    ok_scopes = {sid: ("COMPLETE_HISTORY", "COMPLETE", "LIMITED") if sid == "kiro-crew-git-tags" else ("COMPLETE_HISTORY", "COMPLETE") for sid in PILOT_SOURCES}
    bad = [sid for sid in PILOT_SOURCES if sc.get(sid, {}).get("status") != "OK" or sc.get(sid, {}).get("scope") not in ok_scopes[sid]]
    if bad:
        used = len(rec.events)
        anomaly = bool(err_text.strip()) or any(e.get("status") != 200 for e in rec.events)  # a failure other than the budget: it is the first stop reason
        spent = used > budget - GS.RESERVE_PER_INVOCATION  # no invocation starts without room for one request plus one in-flight redirect hop
        # LAUNCH_CAP_REACHED only when the cap was the reason no further launch happened: a refusal was recorded, or the cap was used up while the last page
        # still announced a next page. Any other incomplete collection (missing endpoint, source failure) keeps its own reason.
        refused = GS.LAUNCH_CAP_REACHED in err_text or GS.LAUNCH_CAP_REACHED in json.dumps(comp, sort_keys=True)
        pending = bool(rec.events) and rec.events[-1].get("next_link") is True
        capped = launch_cap is not None and (refused or (used >= launch_cap and pending))
        why = "BUDGET_EXHAUSTED" if spent else GS.LAUNCH_CAP_REACHED
        if (spent or capped) and not anomaly:
            return "INCOMPLETE", why
        if spent or capped:
            return "STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE (secondary: %s)" % why
        return "STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE"
    return "COMPLETE", None


def main(argv=None):
    ap = argparse.ArgumentParser(description="WP8-B Pilot 1 driver (one manual run; GitHub path via gh api; no retry)")
    ap.add_argument("pilot_dir")
    ap.add_argument("--expect-head", required=True)
    ap.add_argument("--repo", default=ROOT)
    ap.add_argument("--request-budget", type=int, default=REQUEST_BUDGET)
    ap.add_argument("--previous-pilot-dir", required=True, help="the earlier stopped Pilot directory (read only); a re-run cannot start without naming the old stop")
    ap.add_argument("--approval-ref", required=True, help="non-empty human approval reference for this re-run; recorded in the report")
    ap.add_argument("--change-note", default=None, help="required after a REDIRECT_OBSERVED stop: a short note on the cause-related change (recorded in the report)")
    ap.add_argument("--with-kiro-run", action="store_true", help="also run `kiro-run` DRY_RUN (builds analysis inputs: its extra requests share the budget of 10)")
    ap.add_argument("--state-check", action="store_true", help="REFUSED in Pilot 1 (STATE_CHECK_NOT_ALLOWED): gh api rate_limit would bypass hop detection, the budget and the persisted stop")
    ap.add_argument("--launch-cap", type=int, default=LAUNCH_CAP, help="most gh launches (1..5, hard maximum 5, default 5)")
    ap.add_argument("--confirm-pilot1", action="store_true", help="required: this runs `gh api` GET requests against api.github.com")
    a = ap.parse_args(argv)
    if not a.confirm_pilot1:
        print("refused: pass --confirm-pilot1 to send the Pilot 1 requests", file=sys.stderr)
        return 2
    try:
        rep = run_pilot(a.repo, a.pilot_dir, a.expect_head, with_kiro_run=a.with_kiro_run, state_check=a.state_check, request_budget=a.request_budget, launch_cap=a.launch_cap,
                        previous_pilot_dir=a.previous_pilot_dir, approval_ref=a.approval_ref, change_note=a.change_note)
    except PilotRefused as e:
        print("pilot refused before any request: %s" % e, file=sys.stderr)
        return 2
    print("pilot1 status=%s stop_reason=%s requests=%d report=%s" % (rep["status"], rep["stop_reason"] or "NONE", rep["requests"]["source_acquisition_requests"],
                                                                   os.path.join(os.path.abspath(a.pilot_dir), "out", "pilot1-report.md")))
    return 0 if rep["status"] == "COMPLETE" else 1


if __name__ == "__main__":
    sys.exit(main())
