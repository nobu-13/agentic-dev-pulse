"""Phase 2 WP7.1-E: synthetic end-to-end dry run of the Kiro information pipeline. SYNTHETIC FIXTURES ONLY.

`run_dry(fixtures_dir, out_dir, *, now, run_id, registry=None, state=None)` connects the Kiro modules in a fixed order and records
every step in a step log (STEPS below). It is not the production CLI (adp.cli has no subcommand for it), it is not scheduled, it has
no publish flag and it never writes into the repository: every artifact goes below `out_dir`, which must resolve under the system
temp directory and outside the repository. There is no network: the only transport is kiro_transport.synthetic_transport built
from fixture files, every host is a reserved synthetic host, and this module imports no network module.

Refusals. A refused gate is never turned into success. Each refusal stops the run at the step that refused (`stop` in the result,
status STOPPED in the step log, NOT_RUN for the following content steps) and no later artifact is written for that run. Steps 16
(run state) and 17 (evidence) still run so the stop is recorded. Refusals before anything can be recorded (an output directory
inside the repository or outside the temp directory, a production ADP_KIRO_VIEW) raise DryRunError and write nothing.
Partial output is never produced: one refused source refuses the whole run.

Permission stages are checked where the operation happens (never pre-computed for later use):
    ACQUIRE       kiro_feed.plan_acquire (step 2) and kiro_feed.request before every request (step 4)
    PROCESS       before normalization (step 5), kiro_scope.validate_declaration (step 11), kiro_analysis.build_input (step 12),
                  kiro_view.build_view (step 14)
    PUBLISH       kiro_scope.validate_declaration (step 11), kiro_view.build_view (step 14), before the preview is written (step 15)
    REDISTRIBUTE  every member source of each record and kiro_analysis.render (step 14), kiro_view.build_view (step 14)
The real permission gate (permission_gate) is used throughout; the kiro_scope test hook is never used here.

Fixtures (all paths relative to fixtures_dir, never outside it). `dryrun.json` (top-level "synthetic": true) names:
    registry.json    {"synthetic": true, "registry": <adp-sources/v1 document>}
    declaration.json {"synthetic": true, "declaration": <approved adp-kiro-scope-declaration/v1>}
    budgets.json     {"synthetic": true, "budgets": [<kiro_backfill budget, one per source>]}
    approvals.json   {"synthetic": true, "approvals": [<adp-kiro-backfill-approval/v1, bound to each budget>]}
    divisions        division config (adp.division.evaluate) for package "kiro"
    limits           {"max_updates_per_run": int}
    transport        {url: [outcome, ...]}; outcome {"file": rel, "status": 200, "headers": {...}} | {"status": int} |
                     {"raise": "TimeoutError" | "ConnectionError" | "Interrupted"}
Registry source ids must not exist in the repository sources.json and must not start with "kiro-"; every endpoint must be a
reserved synthetic target (kiro_transport.reserved_target). Supported methods: OFFICIAL_FEED (RSS/Atom), PERMITTED_WEB (HTML) and
GITHUB_API (WP7.2 completion, Track B). A GITHUB_API source goes through the same steps 2 to 17 as the others; only the acquisition of
step 4 differs: it calls kiro_collect.collect_github (the existing GitHub adapter, metadata only, no AI-DLC production client, no network), so
tags, release metadata and fixed path file metadata, Link pagination, conditional GET (If-None-Match / If-Modified-Since, 304),
403/429 with Retry-After and rate limit stops come from the one collection module. Its registry endpoints are relative API paths
(`repos/example-org/example-repo/tags|releases|contents/<file>`), its budget `pages` are the https pin URLs of those endpoints
(kiro_collect.pin_url), and its transport fixture keys are the relative paths (the query string is ignored for the lookup, so the
outcomes of one path are the pages in order). Optional `"availability_products": {division: name}` makes step 12 pass the product name to the analysis (a GA or Preview claim must
then name exactly that product). Optional `"conditional": true` in dryrun.json makes the synthetic transport answer 304
for a matching validator. Every request is pinned (manifest input url = kiro_collect.request_pin_url). A file endpoint (`contents/`) is
evidence only: its `Release status: <label> (product: <p>; version: <v>)` sentences feed kiro_release.derive for the record of that
version and the file never becomes a record. A stop keeps the pages read so far in the run state; resuming the same run_id answers them
from the state (kiro_collect `replay`), so no page is requested twice. There is no retry for a GITHUB_API source (a 5xx or timeout is a
resumable stop).

Output layout below out_dir:
    kiro-run/                   kiro_run_state root (lock, kiro-run-state.json) and bodies/<sha256>.body (acquired synthetic bodies)
    kiro-identity/              kiro-identity-map.json (kiro_identity)
    kiro-analysis/<record_id>/  bundle, agent-a, agent-b, analysis, comparison, view.en, view.ja (latest analysis of the record)
    runs/<run_id>/              inventory.json, input-manifest.json, scope-evaluation.json, gate-run/, gate-result.json
    preview/<run_id>/kiro-view.synthetic.json   (data_origin SYNTHETIC; never under site/)
    evidence/<run_id>.<n>.json  run summary: step log, sha256 of every artifact written, counts (never docs/evidence)

Run state and idempotency. One lock per out_dir (DUPLICATE_RUN). A run that stops during acquisition with a resumable cause
(transport exception, 5xx after retries) is INTERRUPTED; calling run_dry again with the same run_id resumes: pages done in that
run are not requested again (their bodies are read back and checked against their sha256). 403/429 is BLOCKED_ACCESS and needs a
human decision (HUMAN_DECISION_REQUIRED). A completed run_id cannot be run again (RUN_ID_ALREADY_COMPLETE). Records whose
content is unchanged since their last analysis are not analysed again (analysis suppressed); their stored analysis and views are
re-checked (digests, JA/EN pair, re-render) before use. `seen` / `analysed` are committed only when a run completes.
Pins: a pin whose body is unchanged (kiro_pinning.compare UNCHANGED) keeps its first fetched_at, and the manifest generated_at is
the latest pin time, so an identical re-run writes byte-identical inventory, manifest, analysis and preview files.

Gate enforcement (WP7.2 completion): only a PASS gate verdict reaches analysis and the preview. `_enforce_gate` (step 11) and
`_authorize_preview` (inside `_write_preview`, the only preview writer, right before the write) are the one mechanism; there is no
switch. REVIEW, BLOCK, an unknown verdict, a missing gate result, a stale result, or a change of the gate artifacts, the manifest or the
prompt generation after the gate all refuse the preview. A refusal still writes the gate result, the run evidence and a private Human
Review Package (private-review/, never a preview). release_status of a record comes only from an explicit source statement
(kiro_release); without one it is unknown and the gate says REVIEW.

Known limits: min_delay_seconds of a budget is not applied (synthetic clock, no sleeping); the AI-DLC Quality Gate sees
collection-level records (pipeline_stage COLLECTED) because it runs before analysis (step order 11 then 12); the analysis is
checked by kiro_analysis.validate_analysis, check_rendered_pair and kiro_view.build_view instead. Agents are the deterministic
stubs of kiro_analysis; Python never calls a model.
"""
import argparse
import json
import os
import sys
import tempfile
import types
from datetime import datetime, timezone

from . import collection as C
from . import division as DV
from . import generator_contracts as GC
from . import kiro_analysis as KA
from . import kiro_backfill as KB
from . import kiro_collect as KC
from . import kiro_dedupe as D
from . import kiro_division as KD
from . import kiro_feed as KF
from . import kiro_html as KH
from . import kiro_identity as KI
from . import kiro_pinning as KP
from . import kiro_release as KRL
from . import kiro_revision_compat as RC
from . import kiro_review as KR
from . import kiro_run_state as RS
from . import kiro_scope as KS
from . import kiro_update_detect as UD
from . import kiro_transport as KT
from . import kiro_view as KV
from . import permission_gate as PG
from . import schema
from .adapters import AdapterError
from .plan import derive_outcome
from .registry import REGISTRY_PATH, Registry, RegistryError
from .util import REPO_ROOT, canonical_json, canonical_key, iso, read_json, sha256_bytes, sha256_text

RESULT_SCHEMA = "adp-kiro-dryrun-result/v1"
EVIDENCE_SCHEMA = "adp-kiro-dryrun-evidence/v1"
FIXTURES_SCHEMA = "adp-kiro-dryrun-fixtures/v1"
PACKAGE = "kiro"
FIXTURES_FILE = "dryrun.json"
PREVIEW_FILE = "kiro-view.synthetic.json"
JA_TITLE_PREFIX = "合成データ（未翻訳）："
METHOD_PARSER = {"OFFICIAL_FEED": "feed", "PERMITTED_WEB": "html", "GITHUB_API": "github"}
GITHUB_KEEP_HEADERS = ("content-type", "link", "etag", "last-modified", "x-ratelimit-remaining", "x-ratelimit-reset", "retry-after")
RAISABLE = {"TimeoutError": lambda: TimeoutError("synthetic timeout"), "ConnectionError": lambda: ConnectionError("synthetic"),
            "Interrupted": lambda: KB.Interrupted("synthetic interruption")}
RETRYABLE_STATUS = KB.RETRYABLE_STATUS
FORBIDDEN_REPO_DIRS = ("data", "docs", "site", "packages")

STEPS = (
    (1, "registry_load", "kiro_dryrun (fixtures) + registry.Registry"),
    (2, "permission_gate", "kiro_feed.plan_acquire + kiro_backfill.validate_budget + kiro_approval.verify_budget_approval"),
    (3, "synthetic_transport", "kiro_transport.synthetic_transport"),
    (4, "adapters", "kiro_feed.request + kiro_feed.parse_feed / kiro_html.parse_html"),
    (5, "normalization", "permission_gate.process_allowed + kiro_dedupe.prepare"),
    (6, "dedupe", "kiro_identity.resolve_and_assign (kiro_dedupe.resolve)"),
    (7, "identity_map", "kiro_identity.save_map"),
    (8, "pinning", "kiro_pinning.pin_response + compare"),
    (9, "inventory", "kiro_division.build_inventory + verify_inventory + kiro-inventory.schema.json"),
    (10, "input_manifest", "kiro_pinning.build_manifest + verify_manifest (kiro-input-manifest.schema.json)"),
    (11, "quality_gate", "kiro_view.evaluate_scope + kiro_scope.publication_contract + kiro_scope.run_gate_scoped"),
    (12, "agents", "kiro_analysis.build_input + stub_agent A/B"),
    (13, "integration", "kiro_analysis.integrate + validate_analysis"),
    (14, "views", "kiro_analysis.render en/ja + check_rendered_pair + kiro_view.build_view"),
    (15, "preview", "permission_gate.publish_allowed + preview file below out_dir/preview"),
    (16, "run_state", "kiro_run_state lock / load / save / check_consistency"),
    (17, "evidence", "evidence file below out_dir/evidence"),
)
STEP_NAMES = {n: name for n, name, _ in STEPS}


class DryRunError(Exception):
    """Refusal before anything can be recorded (nothing is written). Not a ValueError."""

    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code, self.detail = code, detail


class _Stop(Exception):
    def __init__(self, step, code, detail="", status="BLOCKED_GATE", block=None):
        super().__init__(code)
        self.step, self.code, self.detail, self.status = step, code, str(detail)[:500], status
        self.block = dict(block or {})  # extra fields for the state block (403 / 429: status, retry_after, blocked_at)


# ------------------------------------------------------------------------------------------------------------- paths

def _real(p):
    return os.path.realpath(os.fspath(p))


def _inside(path, base):
    return path == base or path.startswith(base.rstrip(os.sep) + os.sep)


def check_out_dir(out_dir, repo_root=None):
    """The output directory must resolve (symlinks followed) under the system temp directory and entirely outside the repository."""
    if not isinstance(out_dir, (str, os.PathLike)) or not os.fspath(out_dir):
        raise DryRunError("OUT_DIR_INVALID", "an output directory is required")
    real = _real(out_dir)
    repo = _real(repo_root if repo_root is not None else REPO_ROOT)
    tmp = _real(tempfile.gettempdir())
    if _inside(real, repo) or _inside(repo, real):
        raise DryRunError("OUT_DIR_IN_REPO", "the output directory resolves into the repository")
    if not _inside(real, tmp) or real == tmp:
        raise DryRunError("OUT_DIR_NOT_TEMP", "the output directory must be below the system temp directory")
    if os.path.exists(real) and not os.path.isdir(real):
        raise DryRunError("OUT_DIR_INVALID", "not a directory")
    return real


def check_environment(env=None, repo_root=None):
    """ADP_KIRO_VIEW must not point into the repository's production trees (site/, data/, docs/, packages/)."""
    env = os.environ if env is None else env
    v = env.get("ADP_KIRO_VIEW")
    if v:
        repo = _real(repo_root if repo_root is not None else REPO_ROOT)
        real = _real(v)
        if any(_inside(real, os.path.join(repo, d)) for d in FORBIDDEN_REPO_DIRS):
            raise DryRunError("ENV_PRODUCTION_VIEW", "ADP_KIRO_VIEW points into the repository production tree")


def _fixture_path(fixtures_dir, rel):
    if not isinstance(rel, str) or not rel or os.path.isabs(rel) or ".." in rel.replace("\\", "/").split("/"):
        raise _Stop(1, "FIXTURE_PATH_INVALID", rel, "FAILED")
    p = _real(os.path.join(fixtures_dir, rel))
    if not _inside(p, fixtures_dir) or not os.path.isfile(p):
        raise _Stop(1, "FIXTURE_PATH_INVALID", rel, "FAILED")
    return p


def _load_marked(fixtures_dir, rel, key):
    try:
        doc = read_json(_fixture_path(fixtures_dir, rel))
    except (OSError, ValueError) as e:
        raise _Stop(1, "FIXTURE_UNREADABLE", "%s: %s" % (rel, type(e).__name__), "FAILED")
    if not isinstance(doc, dict) or doc.get("synthetic") is not True:
        raise _Stop(1, "FIXTURE_NOT_SYNTHETIC", rel, "FAILED")
    if key not in doc:
        raise _Stop(1, "FIXTURE_SHAPE", "%s: %s missing" % (rel, key), "FAILED")
    return doc[key]


def _dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def _repo_source_ids():
    try:
        return {s["source_id"] for s in read_json(REGISTRY_PATH)["sources"]}
    except (OSError, ValueError, KeyError, TypeError):
        raise _Stop(1, "REPO_REGISTRY_UNREADABLE", "cannot compare with the repository registry", "FAILED")


# ----------------------------------------------------------------------------------------------------------- context

class _Run:
    def __init__(self, fixtures_dir, out_dir, now, run_id, state_root):
        self.fixtures_dir, self.out, self.now, self.run_id = fixtures_dir, out_dir, now, run_id
        self.at = iso(now)
        self.state_root = state_root
        self.repo = _real(REPO_ROOT)
        self.artifacts = {}
        self.steps = {}
        self.calls = []
        self.counts = {}
        self.info = {}
        self.preview_authorized = False  # set only inside `_write_preview`, after `_authorize_preview` allowed the write

    def path(self, rel):
        p = _real(os.path.join(self.out, rel))
        if not _inside(p, self.out) or _inside(p, self.repo):
            raise DryRunError("ARTIFACT_PATH_INVALID", rel)
        return p

    def write(self, rel, data, record=True):
        if rel.replace(os.sep, "/").startswith("preview/") and not self.preview_authorized:
            raise DryRunError("PREVIEW_WRITE_UNAUTHORIZED", rel)  # the one preview writer is `_write_preview`
        p = self.path(rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=os.path.dirname(p))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            os.replace(tmp, p)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise
        if record:
            self.artifacts[rel.replace(os.sep, "/")] = sha256_bytes(data)
        return p

    def log(self, step, status="OK", **detail):
        self.steps[step] = dict({"step": step, "name": STEP_NAMES[step], "module": dict((n, m) for n, _, m in STEPS)[step],
                                 "status": status}, **detail)


# ------------------------------------------------------------------------------------------------------------- steps

def _step1(r, registry):
    fx = r.fixtures_dir
    try:
        doc = read_json(_fixture_path(fx, FIXTURES_FILE))
    except (OSError, ValueError):
        raise _Stop(1, "FIXTURE_UNREADABLE", FIXTURES_FILE, "FAILED")
    if not isinstance(doc, dict) or doc.get("synthetic") is not True:
        raise _Stop(1, "FIXTURE_NOT_SYNTHETIC", FIXTURES_FILE, "FAILED")
    if doc.get("schema_version") != FIXTURES_SCHEMA or doc.get("package") != PACKAGE:
        raise _Stop(1, "FIXTURE_SHAPE", "schema_version or package", "FAILED")
    for k in ("registry", "declaration", "budgets", "approvals", "divisions", "transport", "limits"):
        if k not in doc:
            raise _Stop(1, "FIXTURE_SHAPE", "%s missing" % k, "FAILED")
    if registry is None:
        rdoc = _load_marked(fx, doc["registry"], "registry")
        try:
            registry = Registry(rdoc, now=r.now)
        except (RegistryError, KeyError, TypeError, ValueError) as e:
            raise _Stop(1, "REGISTRY_INVALID", str(e)[:200], "FAILED")
    elif isinstance(registry, dict):
        try:
            registry = Registry(registry, now=r.now)
        except (RegistryError, KeyError, TypeError, ValueError) as e:
            raise _Stop(1, "REGISTRY_INVALID", str(e)[:200], "FAILED")
    elif not isinstance(registry, Registry):
        raise _Stop(1, "REGISTRY_INVALID", "a Registry or a registry document is required", "FAILED")
    sources = registry.doc["sources"]
    if not sources:
        raise _Stop(1, "REGISTRY_EMPTY", "", "FAILED")
    real_ids = _repo_source_ids()
    for s in sources:
        sid = s["source_id"]
        if sid in real_ids or sid.startswith("kiro-"):
            raise _Stop(1, "REAL_SOURCE_ID", sid, "FAILED")
        if s["method"] not in METHOD_PARSER:
            raise _Stop(1, "METHOD_NOT_SUPPORTED", "%s %s" % (sid, s["method"]), "FAILED")
        for ep in s["endpoints"]:
            if not KT.reserved_target(ep):
                raise _Stop(1, "ENDPOINT_NOT_RESERVED", sid, "FAILED")
    decl = _load_marked(fx, doc["declaration"], "declaration")
    budgets = _load_marked(fx, doc["budgets"], "budgets")
    approvals = _load_marked(fx, doc["approvals"], "approvals")
    if not isinstance(budgets, list) or not isinstance(approvals, list) or not isinstance(decl, dict):
        raise _Stop(1, "FIXTURE_SHAPE", "budgets, approvals or declaration", "FAILED")
    if decl.get("package") != PACKAGE:
        raise _Stop(1, "FIXTURE_SHAPE", "declaration package", "FAILED")
    by_src = {}
    for b in budgets:
        try:
            KB.validate_budget(b)
        except KB.BackfillError as e:
            raise _Stop(1, e.code, str(e)[:200], "FAILED")
        if b["source_id"] in by_src:
            raise _Stop(1, "BUDGET_DUPLICATE", b["source_id"], "FAILED")
        by_src[b["source_id"]] = b
    cfg = doc["divisions"]
    try:
        div_sources = {s for d in cfg["divisions"].values() for s in d["source_ids"]} | set(cfg.get("package_wide_source_ids", []))
    except (KeyError, TypeError, AttributeError):
        raise _Stop(1, "FIXTURE_SHAPE", "divisions", "FAILED")
    reg_ids = {s["source_id"] for s in sources}
    if div_sources != reg_ids:
        raise _Stop(1, "DIVISION_CONFIG_MISMATCH", "every registry source must be in exactly the division config", "FAILED")
    lim = doc["limits"].get("max_updates_per_run") if isinstance(doc["limits"], dict) else None
    if not isinstance(lim, int) or isinstance(lim, bool) or not 1 <= lim <= 1000:
        raise _Stop(1, "FIXTURE_SHAPE", "limits.max_updates_per_run", "FAILED")
    if not isinstance(doc["transport"], dict):
        raise _Stop(1, "FIXTURE_SHAPE", "transport", "FAILED")
    r.registry, r.decl, r.budgets, r.approvals, r.cfg, r.limit, r.fixtures = registry, decl, by_src, approvals, cfg, lim, doc
    r.division_of = {sid: div for div, d in cfg["divisions"].items() for sid in d["source_ids"]}
    r.log(1, sources=sorted(reg_ids), registry_fingerprint=KV.registry_fingerprint(registry, r.now),
          declaration_digest=decl.get("digest"), real_ids_checked=len(real_ids))


def _step2(r, st):
    plans = {}
    for s in sorted(r.registry.doc["sources"], key=lambda s: s["source_id"]):
        sid = s["source_id"]
        try:
            plans[sid] = KF.plan_acquire(sid, r.registry, r.now)  # the ACQUIRE gate; nothing about the source is read before it
        except AdapterError as e:
            raise _Stop(2, e.message_code or e.kind, "%s ACQUIRE refused" % sid)
    approved = {}
    for sid, plan in sorted(plans.items()):
        b = r.budgets.get(sid)
        if b is None:
            raise _Stop(2, "BUDGET_MISSING", sid)
        want = [KC.pin_url(e) for e in plan.endpoints] if plan.source["method"] == "GITHUB_API" else list(plan.endpoints)
        if sorted(b["pages"]) != sorted(want):
            raise _Stop(2, "BUDGET_PAGES_MISMATCH", sid)
        day = r.now.strftime("%Y-%m-%d")
        if day < b["approved_on"]:
            raise _Stop(2, "BUDGET_NOT_YET_APPROVED", sid)
        if day > b["expires_on"]:
            raise _Stop(2, "BUDGET_EXPIRED", sid, "BUDGET_EXHAUSTED")
        appr = [a for a in r.approvals if isinstance(a, dict) and a.get("budget_id") == b["budget_id"]]
        if len(appr) != 1:
            raise _Stop(2, "APPROVAL_MISSING", sid)
        try:
            approved[sid] = KB.verify_approval(b, appr[0], r.registry, r.now)
        except KB.BackfillError as e:
            raise _Stop(2, e.code, "%s %s" % (sid, str(e)[:200]))
        cnt = st["dryrun"]["budgets"].setdefault(b["budget_id"], {"requests_total": 0, "sessions": 0})
        if cnt["sessions"] >= b["max_sessions"]:
            raise _Stop(2, "MAX_SESSIONS", sid, "BUDGET_EXHAUSTED")
    for sid in plans:
        st["dryrun"]["budgets"][r.budgets[sid]["budget_id"]]["sessions"] += 1
    r.plans = plans
    r.session = {sid: 0 for sid in plans}
    r.log(2, acquire={sid: p.decision.code for sid, p in sorted(plans.items())},
          approvals={sid: a["approval_id"] for sid, a in sorted(approved.items())})


def _outcome(r, spec):
    if not isinstance(spec, dict):
        raise _Stop(3, "TRANSPORT_FIXTURE_INVALID", "outcome must be an object", "FAILED")
    if "raise" in spec:
        mk = RAISABLE.get(spec["raise"])
        if mk is None:
            raise _Stop(3, "TRANSPORT_FIXTURE_INVALID", "raise", "FAILED")
        return mk()
    status = spec.get("status", 200)
    body = b""
    if "file" in spec:
        with open(_fixture_path(r.fixtures_dir, spec["file"]), "rb") as f:
            body = f.read()
    return KB.Response(status, body, dict(spec.get("headers") or {}))


def _step3(r):
    table = {}
    for url, outs in sorted(r.fixtures["transport"].items()):
        seq = outs if isinstance(outs, list) else [outs]
        table[url] = [_outcome(r, o) for o in seq]
    try:
        r.transport = KT.synthetic_transport(table, label="kiro-dryrun-" + r.run_id, conditional=r.fixtures.get("conditional") is True)
        KT.require_synthetic(r.transport)
    except KT.TransportError as e:
        raise _Stop(3, e.code, e.detail, "FAILED")
    r.log(3, fixture_urls=sorted(table), label=r.transport.label)


def _parse(method, body, sid, url):
    if METHOD_PARSER[method] == "feed":
        return KF.parse_feed(body, sid, base_url=url)
    return KH.parse_html(body, sid, url)


def _header(headers, name):
    return next((v for k, v in (headers or {}).items() if str(k).lower() == name.lower()), None)


def _fetch(r, st, sid, plan, url):
    b = r.budgets[sid]
    cnt = st["dryrun"]["budgets"][b["budget_id"]]
    attempts = 0
    while True:
        if cnt["requests_total"] >= b["max_requests_total"]:
            raise _Stop(4, "REQUEST_LIMIT_TOTAL", "%s %s" % (sid, url), "BUDGET_EXHAUSTED")
        if r.session[sid] >= b["max_requests_per_session"]:
            raise _Stop(4, "REQUEST_LIMIT_SESSION", "%s %s" % (sid, url), "BUDGET_EXHAUSTED")
        try:  # pre-check so a refused request is never counted; kiro_feed.request repeats every check before the transport call
            KF.check_plan(plan, r.registry, r.now)
            KT.require_synthetic(r.transport)
        except AdapterError as e:
            raise _Stop(4, e.message_code or e.kind, "%s ACQUIRE refused at request" % sid)
        except KT.TransportError as e:
            raise _Stop(4, e.code, url, "FAILED")
        cnt["requests_total"] += 1
        r.session[sid] += 1
        attempts += 1
        st["in_flight"], st["last_request"] = url, r.at
        RS.save(r.state_root, st, r.now)  # intent recorded before the request
        try:
            resp = KF.request(plan, r.transport, url, r.registry, r.now)
        except AdapterError as e:
            raise _Stop(4, e.message_code or e.kind, "%s %s" % (sid, url))
        except KT.TransportError as e:
            raise _Stop(4, "TRANSPORT_ERROR", "%s %s" % (url, e.code), "INTERRUPTED")
        except TimeoutError:
            if attempts <= b["max_retries"]:
                continue
            raise _Stop(4, "TIMEOUT", "%s after %d attempts" % (url, attempts), "INTERRUPTED")
        except (OSError, KB.Interrupted) as e:  # a transport fault is a recorded stop, never a skip. No broad handler here: an
            # unexpected exception propagates (the state stays IN_PROGRESS and resumable) instead of hiding a gate refusal
            raise _Stop(4, "TRANSPORT_ERROR", "%s %s" % (url, type(e).__name__), "INTERRUPTED")
        status = getattr(resp, "status", None)
        if status in (403, 429):  # XR-2 v1 Minor 2: the same block fields as kiro_backfill._fetch_page, so acknowledge_block applies
            # the Retry-After rule (raw header value, case-insensitive name) and not only the same-UTC-day rule
            hdr = {str(k).lower(): v for k, v in (getattr(resp, "headers", None) or {}).items()}
            raise _Stop(4, "HTTP_%d" % status, url, "BLOCKED_ACCESS",
                        {"url": url, "status": status, "retry_after": hdr.get("retry-after"), "blocked_at": r.at})
        if status in RETRYABLE_STATUS:
            if attempts <= b["max_retries"]:
                continue
            raise _Stop(4, "HTTP_%d" % status, "%s after %d attempts" % (url, attempts), "INTERRUPTED")
        if status != 200:
            raise _Stop(4, "HTTP_%s" % status, url, "FAILED")
        return resp


def _github_replay(r, st, sid):
    """{request url: (status, body, headers)} of the pages this run already fetched for `sid` (read back from the run state)."""
    out = {}
    for url, done in sorted(st["pages"].items()):
        if not (isinstance(done, dict) and done.get("source_id") == sid and done.get("status") == "DONE" and done.get("run_id") == r.run_id
                and done.get("request_url") == url):
            continue
        try:
            with open(os.path.join(r.state_root, "bodies", done["body_sha256"] + ".body"), "rb") as f:
                body = f.read()
        except OSError:
            raise _Stop(4, "STATE_BODY_MISSING", url, "FAILED")
        if sha256_bytes(body) != done["body_sha256"]:
            raise _Stop(4, "STATE_BODY_MISMATCH", url, "FAILED")
        out[url] = (200, body, done.get("headers") or {})
    return out


def _github_conditional(r, st, plan):
    """Conditional GET inputs: the verified pin of the last complete run and its cached body, for fixed path file endpoints only."""
    try:
        prev = _previous_manifest(r, st)
    except _Stop:
        prev = None  # step 8 refuses a bad previous manifest; here it only means no conditional request
    old = {(p["source_id"], p["url"]): p for p in (prev or {}).get("inputs", [])}
    cond = {}
    for ep in plan.endpoints:
        path = ep.split("?", 1)[0]
        pin = old.get((plan.source_id, KC.pin_url(ep)))
        if "/contents/" not in path or pin is None or not (pin.get("etag") or pin.get("last_modified")):
            continue
        try:
            with open(os.path.join(r.state_root, "bodies", pin["content_sha256"] + ".body"), "rb") as f:
                cond[path] = {"pin": pin, "body": f.read()}
        except OSError:
            continue
    return cond


def _github_save(r, st, sid, b, col):
    """Pages read so far go into the run state (also when the collection stopped), so a resume does not request them again."""
    bodies = os.path.join(r.state_root, "bodies")
    os.makedirs(bodies, exist_ok=True)
    for resp in col.responses:
        url, body = resp["url"], resp["body"]
        sha = sha256_bytes(body)
        old = st["pages"].get(url)
        if isinstance(old, dict) and old.get("status") == "DONE" and old.get("run_id") == r.run_id and old.get("body_sha256") == sha:
            continue  # answered from the state: keep the first fetch time
        with open(os.path.join(bodies, sha + ".body"), "wb") as f:
            f.write(body)
        hdr = {k: v for k, v in ((str(k).lower(), v) for k, v in resp["headers"].items()) if k in GITHUB_KEEP_HEADERS}
        pin = col.pins.get(url.split("?", 1)[0]) if resp.get("reused_304") else None
        if pin is not None:  # a 304 keeps the validators of the verified pin
            hdr.update({k: v for k, v in (("etag", pin.get("etag")), ("last-modified", pin.get("last_modified"))) if v})
        st["pages"][url] = {"status": "DONE", "run_id": r.run_id, "source_id": sid, "body_sha256": sha, "fetched_at": r.at,
                            "etag": hdr.get("etag"), "last_modified": hdr.get("last-modified"), "http_status": 200,
                            "request_url": url, "headers": hdr, "not_modified": bool(resp.get("reused_304")),
                            "idempotency_key": RS.idempotency_key(sid, url, b["budget_id"])}


def _github_stop(r, plan, col):
    """The _Stop of an incomplete collection. 403/429 and an exhausted rate limit need a human decision, a transport fault or a 5xx can
    resume, a gate refusal is a gate stop, anything else (parse error, redirect, 4xx, cap) fails. A limited scope is never complete."""
    code, st_, kind = col.stop_code or "COLLECTION_INCOMPLETE", col.http_status, col.stop_kind
    url = col.requests[-1] if col.requests else plan.endpoints[0]
    if col.block or code == "RATE_LIMIT_EXHAUSTED":  # the Retry-After rule of acknowledge_block needs the raw header value
        hdr = (col.block or {}).get("headers") or {}
        return _Stop(4, "HTTP_%d" % st_ if col.block else code, url, "BLOCKED_ACCESS",
                     {"url": url, "status": st_ if col.block else None, "retry_after": hdr.get("retry-after"), "blocked_at": r.at})
    if kind == "SOURCE_NOT_ALLOWED":
        return _Stop(4, code, "%s ACQUIRE refused during collection" % plan.source_id)
    if code.startswith("TRANSPORT_") or (kind == "HTTP_ERROR" and isinstance(st_, int) and st_ >= 500):
        return _Stop(4, code, "%s %s" % (plan.source_id, url), "INTERRUPTED")
    if code == KC.BUDGET_EXCEEDED:  # the Request Budget ended the read before any further request was issued
        return _Stop(4, code, "%s: the approved request budget is used up; the collection is incomplete" % plan.source_id, "BUDGET_EXHAUSTED")
    if kind is None:  # SCOPE_LIMITED: the page limit of the budget ended an exhaustive read
        return _Stop(4, code, "%s: the read is not exhaustive (page limit of the approved budget)" % plan.source_id, "BUDGET_EXHAUSTED")
    return _Stop(4, code, "%s %s" % (plan.source_id, url), "FAILED")


def _github_acquire(r, st, sid, plan):
    """Step 4 for a GITHUB_API source: kiro_collect.collect_github (no second collector). Returns (entries, pages)."""
    b = r.budgets[sid]
    cnt = st["dryrun"]["budgets"][b["budget_id"]]
    left = min(b["max_requests_total"] - cnt["requests_total"], b["max_requests_per_session"] - r.session[sid])
    if left <= 0:
        raise _Stop(4, "REQUEST_LIMIT_TOTAL" if b["max_requests_total"] <= cnt["requests_total"] else "REQUEST_LIMIT_SESSION", sid,
                    "BUDGET_EXHAUSTED")
    before = len(r.transport.calls)
    col = None
    try:  # the Request Budget is enforced inside the collection BEFORE each request; `left` already holds the cumulative consumption
        col = KC.collect_github(sid, r.transport, r.registry, r.now, mode="initial", max_pages=max(1, min(b["max_pages"], left)),
                                replay=_github_replay(r, st, sid), conditional=_github_conditional(r, st, plan),
                                request_budget=KC.RequestBudget(left))
    except AdapterError as e:
        raise _Stop(4, e.message_code or e.kind, "%s ACQUIRE refused" % sid)
    except KT.TransportError as e:
        raise _Stop(4, e.code, sid, "FAILED")
    except KC.CollectError as e:
        raise _Stop(4, e.code, sid, "FAILED")
    finally:  # every request that reached the transport is consumption, whatever its outcome or whether the collection raised
        made = len(r.transport.calls) - before
        cnt["requests_total"] += made
        r.session[sid] += made
    st["last_request"] = r.at
    _github_save(r, st, sid, b, col)
    if made > left:
        raise _Stop(4, "REQUEST_LIMIT_SESSION", "%s %d > %d" % (sid, made, left), "BUDGET_EXHAUSTED")
    if not col.complete:
        stop = _github_stop(r, plan, col)
        RS.save(r.state_root, st, r.now)  # the pages read so far stay in the state
        raise stop
    pages = {}
    for resp in col.responses:
        done = st["pages"][resp["url"]]
        pages[KC.request_pin_url(resp["url"])] = (sid, resp["body"], dict(done, resumed=resp["url"] in col.replayed))
    st["in_flight"] = None
    RS.save(r.state_root, st, r.now)
    r.github[sid] = {"scope": col.scope, "pages": col.pages, "replayed": sorted(col.replayed), "not_modified": sorted(col.reused_304),
                     "requests": made, "observations": len(col.observations)}
    return KC.record_entries(col, r.division_of.get(sid, "unclassified")), pages


def _step4(r, st):
    raw, pages = [], {}
    r.github = {}
    for sid, plan in sorted(r.plans.items()):
        method = plan.source["method"]
        b = r.budgets[sid]
        if len(plan.endpoints) > b["batch_size"]:
            raise _Stop(4, "BATCH_LIMIT", sid, "BUDGET_EXHAUSTED")
        if method == "GITHUB_API":
            entries, got = _github_acquire(r, st, sid, plan)
            raw += entries
            pages.update(got)
            continue
        for url in plan.endpoints:
            done = st["pages"].get(url)
            if done and done.get("status") == "DONE" and done.get("run_id") == r.run_id:  # resume: no second request
                try:
                    with open(os.path.join(r.state_root, "bodies", done["body_sha256"] + ".body"), "rb") as f:
                        body = f.read()
                except OSError:
                    raise _Stop(4, "STATE_BODY_MISSING", url, "FAILED")
                if sha256_bytes(body) != done["body_sha256"]:
                    raise _Stop(4, "STATE_BODY_MISMATCH", url, "FAILED")
                page = dict(done, resumed=True)
            else:
                resp = _fetch(r, st, sid, plan, url)
                body = KF.response_body(resp)
                page = {"status": "DONE", "run_id": r.run_id, "source_id": sid, "body_sha256": sha256_bytes(body),
                        "fetched_at": r.at, "etag": _header(resp.headers, "ETag"),
                        "last_modified": _header(resp.headers, "Last-Modified"), "http_status": 200,
                        "idempotency_key": RS.idempotency_key(sid, url, b["budget_id"])}
            try:
                entries = _parse(method, body, sid, url)
            except AdapterError as e:
                raise _Stop(4, "PARSE_ERROR", "%s %s" % (url, e.message_code or e.kind), "FAILED")
            if not page.get("resumed"):
                bodies = os.path.join(r.state_root, "bodies")
                os.makedirs(bodies, exist_ok=True)
                with open(os.path.join(bodies, page["body_sha256"] + ".body"), "wb") as f:
                    f.write(body)
                st["pages"][url] = {k: v for k, v in page.items() if k != "resumed"}
                st["in_flight"] = None
                RS.save(r.state_root, st, r.now)  # checkpoint before the next request
            pages[url] = (sid, body, page)
            raw += entries
    r.raw, r.pages = raw, pages
    r.counts["entries"] = len(raw)
    r.log(4, requests=list(r.transport.calls), pages={u: p[2]["body_sha256"] for u, p in sorted(pages.items())},
          resumed=sorted(u for u, p in pages.items() if p[2].get("resumed")), entries=len(raw), github=r.github)


def _step5(r):
    for sid in sorted({e.source_id for e in r.raw}):
        dec = PG.process_allowed(sid, r.registry, r.now)
        if not dec:
            raise _Stop(5, "PROCESS_NOT_PERMITTED", "%s %s" % (sid, dec.code))
    r.file_entries = [e for e in r.raw if e.kind == "github-file"]  # evidence for release_status, never a record of its own
    r.raw = [e for e in r.raw if e.kind != "github-file"]
    r.prepared = [_fold_file_evidence(r, D.prepare(e)) for e in KD.stable_order(r.raw)]
    by_div = {}
    for e in r.prepared:
        by_div[e.product] = by_div.get(e.product, 0) + 1
    r.log(5, entries=len(r.prepared), by_division=dict(sorted(by_div.items())))


def _fold_file_evidence(r, e):
    """A GitHub entry whose version a fixed path file states a release status for carries a note of that statement in its text (without
    the statement form itself, so kiro_release still reads the file as the source). A changed statement then changes the record content
    and the record is gated and analysed again; it can never keep a release_status the file no longer states."""
    if e.kind != "github" or not e.version:
        return e
    notes = ["%s: %s" % (f.title, s.replace("Release status:", "release status =").rstrip("."))
             for f in r.file_entries for s in KRL.sentences_for(f.text, e.product, e.version)]
    return e.with_(text=e.text + " Evidence file " + "; ".join(notes) + ".") if notes else e


def _map_path(r):
    return os.path.join(r.out, "kiro-identity", KI.MAP_FILE)


def _step6(r):
    try:
        old = KI.load_map(_map_path(r))
        res, recs, new_map, report = KI.resolve_and_assign(r.prepared, old, run_id=r.run_id, at=r.at)
    except (KI.IdentityMapError, ValueError) as e:
        raise _Stop(6, getattr(e, "code", "DEDUPE_ERROR"), str(e)[:200], "FAILED")
    open_items = res.queue.open_items()
    prov = [x.record_id for x in recs if KI.FLAG_PROVISIONAL in x.flags]
    if open_items or prov:
        raise _Stop(6, "DEDUPE_REVIEW_REQUIRED", "%d open review pair(s), %d provisional record(s)" % (len(open_items), len(prov)))
    r.resolution, r.records, r.new_map, r.id_report = res, recs, new_map, report
    r.counts["records"] = len(recs)
    r.log(6, records=[x.record_id for x in recs], members={x.record_id: len(x.members) for x in recs},
          id_counts=report["counts"])


def _step7(r):
    try:
        KI.save_map(_map_path(r), r.new_map)
    except KI.IdentityMapError as e:
        raise _Stop(7, e.code, str(e)[:200], "FAILED")
    with open(_map_path(r), "rb") as f:
        data = f.read()
    r.artifacts["kiro-identity/" + KI.MAP_FILE] = sha256_bytes(data)
    r.log(7, map_sha256=r.new_map["map_sha256"], id_changes=r.id_report["id_changes"])


def _previous_manifest(r, st):
    last = st["dryrun"].get("last_complete_run")
    if not last:
        return None
    p = os.path.join(r.out, "runs", last, "input-manifest.json")
    try:
        with open(p, "rb") as f:
            data = f.read()
    except OSError:
        raise _Stop(8, "PREVIOUS_MANIFEST_MISSING", last, "FAILED")
    try:
        m = json.loads(data.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        raise _Stop(8, "PREVIOUS_MANIFEST_INVALID", "unreadable", "FAILED")
    errs = KP.verify_manifest(m) if isinstance(m, dict) else [("MANIFEST_SCHEMA", "not an object")]
    if errs:  # malformed: schema, pin, order or self hash
        raise _Stop(8, "PREVIOUS_MANIFEST_INVALID", "%s %s" % errs[0], "FAILED")
    if sha256_bytes(data) != st["dryrun"].get("last_manifest_sha256"):  # well formed but not the file that run wrote
        raise _Stop(8, "PREVIOUS_MANIFEST_TAMPERED", "file digest differs from the run state record", "FAILED")
    return m


def _step8(r, st):
    prev = _previous_manifest(r, st)
    old = {(p["source_id"], p["url"]): p for p in (prev or {}).get("inputs", [])}
    pins, changes = [], {}
    for url, (sid, body, page) in sorted(r.pages.items()):
        try:
            pin = KP.pin_response(sid, url, body, page["fetched_at"], etag=page.get("etag"), last_modified=page.get("last_modified"))
        except KP.KiroPinError as e:
            raise _Stop(8, "PIN_INVALID", "%s %s" % (url, e), "FAILED")
        o = old.get((sid, url))
        change = KP.compare(o, pin) if o else "NEW"
        if change == KP.UNCHANGED:
            pin = o  # the first time this exact content and validators were seen
        pins.append(pin)
        changes[url] = change
    r.pins = pins
    r.page_classes = {u: c for u, c in ((u, UD.page_class(ch)) for u, ch in changes.items()) if c}  # validators only: no reanalysis
    r.log(8, changes=changes, previous_manifest=st["dryrun"].get("last_complete_run"))


def _step9(r):
    try:
        inv, inv_res = KD.build_inventory(PACKAGE, r.raw, pins=r.pins)
    except ValueError as e:
        raise _Stop(9, "INVENTORY_ERROR", str(e)[:200], "FAILED")
    mapping = {row["stateless_id"]: row["record_id"] for row in r.id_report["records"]}
    if {x.record_id for x in inv_res.records} != set(mapping):
        raise _Stop(9, "INVENTORY_RESOLUTION_MISMATCH", "inventory and identity resolution differ", "FAILED")
    rows = [dict(row, record_id=mapping[row["record_id"]]) for row in inv["records"]]
    inv = dict(inv, records=sorted(rows, key=lambda x: x["record_id"]))
    inv.pop("inventory_sha256")
    inv["inventory_sha256"] = sha256_text(canonical_json(inv))
    errs = KD.verify_inventory(inv) + [("INVENTORY_SCHEMA", e) for e in schema.validate(inv, "kiro-inventory.schema.json")]
    if errs:
        raise _Stop(9, errs[0][0], errs[0][1], "FAILED")
    if not all(x["publishable"] for x in inv["records"]):
        raise _Stop(9, "INVENTORY_NOT_PUBLISHABLE", "a record is in review", "FAILED")
    r.inventory = inv
    r.write("runs/%s/inventory.json" % r.run_id, _dump(inv))
    r.log(9, inventory_sha256=inv["inventory_sha256"], counts=inv["counts"])


def _step10(r):
    gen = max(p["fetched_at"] for p in r.pins)
    try:
        m = KP.build_manifest(PACKAGE, r.pins, gen)
    except KP.KiroPinError as e:
        raise _Stop(10, "MANIFEST_INVALID", str(e), "FAILED")
    errs = KP.verify_manifest(m)
    if errs:
        raise _Stop(10, errs[0][0], errs[0][1], "FAILED")
    rel = "runs/%s/input-manifest.json" % r.run_id
    p = r.write(rel, _dump(m))
    with open(p, "rb") as f:  # what is on disk is what the later steps and the next run rely on
        back = json.loads(f.read().decode("utf-8"))
    if back != m or KP.verify_manifest(back):
        raise _Stop(10, "MANIFEST_READBACK_MISMATCH", rel, "FAILED")
    r.manifest = m
    r.log(10, manifest_sha256=m["manifest_sha256"], inputs=len(m["inputs"]))


def _report(r):
    outs = []
    per_src = {}
    for e in r.raw:
        per_src[e.source_id] = per_src.get(e.source_id, 0) + 1
    for sid in sorted(r.plans):
        outs.append(C.SourceOutcome(sid, "REQUIRED", "OK", per_src.get(sid, 0), pages=len(r.plans[sid].endpoints)))
    col = C.CollectionResult(PACKAGE, C.completeness(outs), outs, [], {})
    return DV.evaluate(r.cfg, col, r.registry)


def _release_of(r, rec):
    """release_status of one record decided from an explicit source statement (kiro_release); unknown without one."""
    body = next((m for m in rec.members if m.has_body), rec.members[0])
    at_by_src = {p[0]: p[2]["fetched_at"] for u, p in r.pages.items()}
    members = list(rec.members)
    for f in getattr(r, "file_entries", []):  # a fixed path file counts only for the record whose product and version it names
        text = " ".join(KRL.sentences_for(f.text, rec.product, body.version))
        if text:
            members.append(types.SimpleNamespace(source_id=f.source_id, url=f.url, text=text))
    return KRL.derive(members, rec.product, body.version, at_by_src)


def _scope_sha256(r, rec):
    """Digest of the approved scope entries that name a member source of the record (the Evidence Scope the analysis relies on)."""
    sids = {m.source_id for m in rec.members}
    rows = [a for a in (r.decl or {}).get("approved_scope", []) if isinstance(a, dict) and a.get("source_id") in sids]
    return sha256_text(canonical_json(sorted(rows, key=canonical_json)))


def _observe(r, rec):
    rel = _release_of(r, rec)
    basis = {k: v for k, v in (rel["basis"] or {}).items() if k != "confirmed_at"} or None  # the retrieval time is not evidence content
    evidence = {"release_status": rel["release_status"], "code": rel["code"], "basis": basis}
    return UD.observe(rec, _bundle_sources(rec), _availability_product(r, rec), _scope_sha256(r, rec), evidence)


def _detect_updates(r, st, analysed):
    """Track C. Every record gets an observation (per source normalized hashes, analytic metadata, evidence, analysis input hash) and a
    revision hash (kiro_update_detect.revision_hash) that replaces the single body hash as the record content hash of the run
    (`r.rev`): plan candidates, gate records, `analysed`, `seen` and the analysis store index all use it. The decision is NEW without an
    analysed hash, UNCHANGED when the analysed hash is the revision hash, CONTENT_UPDATE otherwise. The comparison with the observation
    of the last COMPLETE run names the change classes; REVIEW (sources conflict, undecidable) stops before the Agents (0 Agent runs).
    Legacy state (an analysed body hash and no observation): when the analysed hash is the record's body hash the record is UNCHANGED and
    the revision hash becomes its baseline at commit (BASELINE_RECORDED); nothing else is migrated."""
    old = st["dryrun"].get("observed", {})
    r.observed, r.update_detection, r.rev, r.migrated = {}, {}, {}, {}
    decisions, prev = {}, {}
    for rec in r.records:
        rid = rec.record_id
        cur = _observe(r, rec)
        rev = UD.revision_hash(cur)
        r.observed[rid], r.rev[rid] = cur, rev
        det = UD.detect(old.get(rid), cur)
        p = analysed.get(rid)
        if p is None:
            d = "NEW"
        elif p == rev:
            d = "UNCHANGED"
        elif rid not in old and p == rec.content_sha256:
            d = "UNCHANGED"
            r.migrated[rid] = p
        else:
            d = "CONTENT_UPDATE"
        decisions[rid], prev[rid] = d, p
        det["decision"], det["revision_sha256"] = d, rev
        r.update_detection[rid] = det
        if det["action"] == UD.REVIEW:
            raise _Stop(11, "UPDATE_REVIEW_REQUIRED", "%s %s: %s" % (rid, ",".join(det["classes"]), det["reason"]))
    r.removed_records = sorted(set(old) - set(r.observed))  # reported, never deleted (SOURCE_REMOVED at record level)
    return decisions, prev


def _record_v2(r, rec, decision, prev):
    body = next((m for m in rec.members if m.has_body), rec.members[0])
    rel = _release_of(r, rec)
    fetched = {u: p[2]["fetched_at"] for u, p in r.pages.items()}
    raw_by_src = {p[0]: p[2]["body_sha256"] for u, p in r.pages.items()}
    at_by_src = {p[0]: fetched[u] for u, p in r.pages.items()}
    refs, seen = [], set()
    for m in rec.members:
        if (m.source_id, m.url) in seen:
            continue
        seen.add((m.source_id, m.url))
        refs.append({"source_id": m.source_id, "role": "REQUIRED", "url": m.url, "retrieved_at": at_by_src[m.source_id],
                     "http_status": 200, "raw_sha256": raw_by_src[m.source_id], "content_sha256": m.content_sha256, "origin": "AUTO"})
    dates = sorted(m.date for m in rec.members if m.date)
    title = KA._norm(body.title)
    rec_v2 = {
        "schema_version": "adp-update-record/v2", "package": PACKAGE, "update_id": rec.record_id, "product": "Kiro (synthetic) " + rec.product,
        "canonical_key": canonical_key(body.url), "title": {"en": title, "ja": JA_TITLE_PREFIX + title},
        "summary": {"en": "Synthetic Kiro entry seen in %d source(s). Analysis is kept in the Kiro analysis document." % len(refs),
                    "ja": "合成データの Kiro 項目です（出典 %d 件）。分析は Kiro 分析文書にあります。" % len(refs)},
        "primary_category": None, "related_categories": [], "version": body.version, "release_status": rel["release_status"],
        "published_date": {"value": dates[0], "precision": "day", "source": "source-stated"} if dates else None,
        "updated_date": None, "retrieved_at": max(x["retrieved_at"] for x in refs), "source_url": body.url, "source_type": "changelog_page",
        "source_metadata": {"synthetic": True, "kiro_record_flags": list(rec.flags), "release_status_basis": rel["basis"],
                            "release_status_code": rel["code"], "kiro_body_sha256": rec.content_sha256,
                            "kiro_update_classes": r.update_detection[rec.record_id]["classes"]},
        "content_sha256": r.rev[rec.record_id],
        "claims": [], "flagged_claims": [], "evidence_references": [], "source_references": refs,
        "collection": {"status": "COLLECTION_PARTIAL", "failures": [], "auxiliary_failures": [], "disabled_sources": []},
        "analysis_level": 1, "pipeline_stage": "COLLECTED", "review_status": "REVIEW_REQUIRED",
        "discussion": {"key": rec.record_id, "discussion_id": None, "url": None}, "synthetic": True}
    if decision == "CONTENT_UPDATE":
        rec_v2["supersedes_content_sha256"] = prev
    return rec_v2


def _step11(r, st):
    report = _report(r)
    ev = KV.evaluate_scope(r.decl, report, r.registry, r.now)  # the real permission gate; bound to this registry object
    r.write("runs/%s/scope-evaluation.json" % r.run_id, _dump(ev))
    if ev["scope_state"] != KS.PARTIAL_SCOPE_DECLARED:
        e = ev["errors"][0] if ev["errors"] else ["NO_DECLARATION", ""]
        raise _Stop(11, "SCOPE_DECLARATION_INVALID", "%s %s" % (e[0], e[1]))
    cov = KS.verify_coverage_report(ev["product_coverage"], r.decl)
    if cov:
        raise _Stop(11, cov[0][0], cov[0][1])
    contract = KS.publication_contract(ev, r.decl)
    if not contract["allowed"]:
        raise _Stop(11, "PUBLICATION_CONTRACT_REFUSED", ev["scope_state"])
    analysed = st.get("analysed", {})
    decisions, prev = _detect_updates(r, st, analysed)  # per source hashes: a change only RSS or HTML shows is not NO_UPDATES (Track C)
    todo = [x for x in r.records if decisions[x.record_id] != "UNCHANGED"]
    if len(todo) > r.limit:
        raise _Stop(11, "SESSION_LIMIT_EXCEEDED", "%d > %d" % (len(todo), r.limit), "BUDGET_EXHAUSTED")
    cands = []
    for rec in r.records:
        d = decisions[rec.record_id]
        body = next((m for m in rec.members if m.has_body), rec.members[0])
        c = {"update_id": rec.record_id, "content_sha256": r.rev[rec.record_id], "canonical_key": canonical_key(body.url),
             "source_ids": sorted({m.source_id for m in rec.members}), "decision": d,
             "dedupe": {"published": d == "CONTENT_UPDATE", "open_pr": None, "orphan_branch": None}}
        if d == "CONTENT_UPDATE":
            c["previous_content_sha256"] = prev[rec.record_id]
        cands.append(c)
    counts = {"candidates": len(cands)}
    for k, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"), ("pending", "PENDING"),
                   ("excluded", "EXCLUDED")):
        counts[k] = sum(1 for c in cands if c["decision"] == dec)
    counts["to_process"] = counts["new"] + counts["content_update"]
    req = [{"source_id": sid, "status": v["status"], "inventory_count": sum(1 for e in r.raw if e.source_id == sid)}
           for sid, v in sorted({s: v for d in report["divisions"].values() for s, v in d["sources"].items()}.items())]
    plan = {"schema_version": "adp-plan/v1", "package": PACKAGE, "session_id": "kiro-dryrun", "generated_at": r.manifest["generated_at"],
            "synthetic": True, "package_state": report["package_state"], "source_completeness": {"required": req, "auxiliary": []},
            "candidates": cands, "limits": {"max_updates_per_session": r.limit, "deferred": []},
            "outcome": derive_outcome(report["package_state"], [x["status"] for x in req], counts), "counts": counts}
    gdir = "runs/%s/gate-run" % r.run_id
    r.write(gdir + "/plan.json", _dump(plan))
    os.makedirs(r.path(gdir + "/updates"), exist_ok=True)
    for rec in todo:
        r.write("%s/updates/%s.json" % (gdir, rec.record_id), _dump(_record_v2(r, rec, decisions[rec.record_id], prev[rec.record_id])))
    res = KS.run_gate_scoped(r.path(gdir), r.registry, r.decl, report, None, None, None, r.now)
    res = KRL.overlay_gate(res, _release_contradictions(r))  # a contradiction between sources is a BLOCK the record cannot show
    r.write("runs/%s/gate-result.json" % r.run_id, _dump(res))
    files = _gate_files(r.path(gdir))
    _enforce_gate(r, res, files, 11)  # PASS or a stop: the same function guards the preview write at step 15
    _review_package(r, 11, res, files, [], decl=r.decl)  # private checklist for the PASS case too (never a preview, never site data)
    r.gate_res, r.gate_dir, r.gate_binding = res, gdir, KR.bind_gate(
        res, files, prompt_generation=PROMPT_GENERATION, evidence_sha256=r.manifest["manifest_sha256"], registry=r.registry,
        source_ids=_scope_source_ids(r.decl), now=r.now)
    r.evaluation, r.decisions, r.todo = ev, decisions, todo
    r.counts.update(new=counts["new"], content_update=counts["content_update"], unchanged=counts["unchanged"])
    r.log(11, verdict=res["verdict"], reason_codes=res["reason_codes"], scope_state=ev["scope_state"],
          waived=(res.get("scope_declaration") or {}).get("waived", []), decisions=decisions,
          registry_fingerprint=ev[KV.REGISTRY_FINGERPRINT_KEY])


# the analysis contract generation the gate result was made for: the Kiro schemas plus the main generator_contracts prompt contract generation
PROMPT_GENERATION = "%s|%s|%s" % (KA.SCHEMA, KA.INPUT_SCHEMA, GC.current_prompt_contract()["generation"])


def _scope_source_ids(decl):
    return sorted({a["source_id"] for a in (decl or {}).get("approved_scope", []) if isinstance(a, dict) and "source_id" in a})


def _gate_files(gdir):
    """{relative path: bytes} of every file under the gate run directory (the artifact the gate judged)."""
    out = {}
    for root, _, names in os.walk(gdir):
        for n in names:
            with open(os.path.join(root, n), "rb") as f:
                out[os.path.relpath(os.path.join(root, n), gdir).replace(os.sep, "/")] = f.read()
    return out


def _release_contradictions(r):
    return {x.record_id: _release_of(r, x)["detail"] for x in r.records if _release_of(r, x)["code"] == KRL.CONTRADICTION}


def _review_package(r, step, res, files, codes, decl=None):
    """Private Human Review Package for a refused gate (diagnostics only, state PENDING_HUMAN_REVIEW, never site data). It lives under
    private-review/, is not a preview and is never public data. A package problem is logged and never turns into a preview."""
    try:
        art = KR.artifact_digest(files) if files else None
        pkg = KR.build_package(r.run_id, res, refusal_codes=codes, artifact_sha256=art, source_ids=_scope_source_ids(decl),
                               registry=r.registry, now=r.now,
                               notes=[("gate verdict PASS; this package is the review checklist for the synthetic preview, it approves nothing"
                                       if not codes else
                                       "preview refused at step %d; no analysis and no preview were produced" % step if step == 11
                                       else "preview refused at step %d; no preview was produced" % step)])
        r.write("%s/%s/%s" % (KR.PACKAGE_DIR, r.run_id, KR.PACKAGE_FILE), _dump(pkg))
        if codes:
            r.log(step, "REFUSED", review_package="%s/%s/%s" % (KR.PACKAGE_DIR, r.run_id, KR.PACKAGE_FILE))
    except KR.ReviewError as e:
        if codes:
            r.log(step, "REFUSED", review_package_error=e.code)


def _enforce_gate(r, res, files, step):
    """The one gate enforcement (WP7.2 completion). Only the verdict PASS continues: REVIEW is GATE_REVIEW_REFUSED, BLOCK is GATE_BLOCK,
    an unknown verdict is GATE_VERDICT_UNKNOWN, a missing or malformed result is GATE_MISSING. PARTIAL_SCOPE_DECLARED never exempts
    (kiro_review.preview_eligibility does not read it). There is no switch. A refusal writes a private Human Review Package and raises."""
    elig = KR.preview_eligibility(res)
    if not elig["allowed"]:
        _review_package(r, step, res, files, [elig["code"]], decl=r.decl)
        raise _Stop(step, elig["code"], ",".join(res.get("reason_codes", [])) if isinstance(res, dict) else "")


def _authorize_preview(r):
    """Immediately before the preview write: the gate result must be PASS and still bound to the files on disk now (artifact hashes),
    the manifest on disk, the prompt generation, the registry and the permissions. Anything else raises _Stop. Nothing is swallowed."""
    gate_res, binding = getattr(r, "gate_res", None), getattr(r, "gate_binding", None)
    gdir = getattr(r, "gate_dir", None)
    if gdir is None or not isinstance(gate_res, dict):
        files, codes = {}, ["GATE_MISSING"]
    else:
        files = _gate_files(r.path(gdir))
        if not any(n.startswith("updates/") for n in files):  # a gate over zero update files judged nothing: it authorizes no preview
            raise _Stop(15, "PREVIEW_BINDING_REFUSED", "GATE_NO_UPDATE_FILES")
        try:  # the manifest and the gate result as stored on disk are what the binding speaks for
            with open(r.path("runs/%s/input-manifest.json" % r.run_id), "rb") as f:
                disk_manifest = json.loads(f.read().decode("utf-8"))
            with open(r.path("runs/%s/gate-result.json" % r.run_id), "rb") as f:
                disk_gate = json.loads(f.read().decode("utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            disk_manifest, disk_gate = None, None
        ev = disk_manifest.get("manifest_sha256") if isinstance(disk_manifest, dict) and not KP.verify_manifest(disk_manifest) else None
        ctx = dict(prompt_generation=PROMPT_GENERATION, evidence_sha256=ev, registry=r.registry, now=r.now)
        codes = KR.authorize_preview(gate_res, binding, files, **ctx)["codes"]
        if disk_gate != gate_res:
            codes = sorted(set(codes) | {"GATE_RESULT_MISMATCH"})
    if codes:
        if isinstance(gate_res, dict):
            _review_package(r, 15, gate_res, files, codes, decl=r.decl)
        raise _Stop(15, "PREVIEW_BINDING_REFUSED" if gate_res is not None else "GATE_MISSING", ",".join(codes))


def _write_preview(r, rel, data):
    """The only writer of preview files. `_authorize_preview` runs here, right before the write, so no caller can skip it."""
    _authorize_preview(r)
    r.preview_authorized = True
    try:
        return r.write(rel, data)
    finally:
        r.preview_authorized = False


def _store(rid):
    return "kiro-analysis/%s" % rid


def _bundle_sources(rec):
    """One source per distinct text, members in canonical order. Copies of one text in RSS, Atom and HTML would give one quote
    under several anchors (QUOTE_DUPLICATED), and build_input refuses a repeated source id. The record still lists every member
    source, and PROCESS / PUBLISH are checked for every member source (steps 5 and 15)."""
    out, seen_src, seen_text = [], set(), set()
    for m in rec.members:
        text = KF.plain_text(m.text)
        if m.source_id in seen_src or text in seen_text:
            continue
        seen_src.add(m.source_id)
        seen_text.add(text)
        out.append({"source_id": m.source_id, "locator": m.url, "text": text})
    return out


def _availability_product(r, rec):
    """Product name for the availability subject check (kiro_analysis.assess_availability product=), from the optional fixture key
    `availability_products` {division: product name}. None (no check, the WP7.1 behaviour) when the fixtures do not name one."""
    names = r.fixtures.get("availability_products")
    return names.get(rec.product) if isinstance(names, dict) else None


def _step12(r):
    cap = min(b["max_analysis_per_session"] for b in r.budgets.values())
    if len(r.todo) > cap:
        raise _Stop(12, "ANALYSIS_BUDGET_EXCEEDED", "%d > %d" % (len(r.todo), cap), "BUDGET_EXHAUSTED")
    r.fresh = {}
    for rec in r.todo:
        try:
            bundle = KA.build_input(rec.record_id, _bundle_sources(rec), r.registry, r.now,  # PROCESS gate at the call site
                                    product=_availability_product(r, rec))
        except KA.AnalysisError as e:
            raise _Stop(12, str(e).split(":", 1)[0], str(e))
        a, b = KA.stub_agent("A", bundle), KA.stub_agent("B", bundle)
        r.fresh[rec.record_id] = {"bundle": bundle, "agent-a": a, "agent-b": b}
    r.log(12, analysed=sorted(r.fresh), suppressed=sorted(x.record_id for x in r.records if x.record_id not in r.fresh))


REANALYSIS_DIR = "reanalysis"  # fixtures_dir/reanalysis/<record id>.json: {"synthetic": true, "record": ..., "artifact": ...}


def _claims_of(analysis):
    """Claims of one integrated analysis document in the revision compatibility shape (id, type, English text)."""
    out = []
    for x in analysis.get("statements", []):
        t = x.get("text")
        out.append({"id": str(x["id"]), "type": x["type"], "text": t.get("en", "") if isinstance(t, dict) else str(t or "")})
    return out


PROMPT_GENERATION_UNRECORDED = "UNRECORDED_PROMPT_GENERATION"  # stands for a stored analysis whose prompt generation is missing or invalid


def _stored_prompt_generation(entry):
    """Prompt generation recorded with a stored analysis (analysis index entry). A missing, empty or non-string value is never read as
    the current generation: it becomes a sentinel that differs from it, so the revision is classified PROMPT_CHANGED (fail closed)."""
    g = entry.get("prompt_generation") if isinstance(entry, dict) else None
    return g if isinstance(g, str) and g.strip() else PROMPT_GENERATION_UNRECORDED


def _revision_state(rid, claims, obs, prompt_generation=None):
    # The prompt generation of the previous state is the one recorded with the stored analysis (analysis index), not the current constant,
    # so a prompt generation change is classified PROMPT_CHANGED and needs an independent reanalysis. The current state uses the constant.
    return {"schema_version": RC.INPUT_SCHEMA, "synthetic": True, "record_id": rid, "claims": claims, "scope_sha256": obs["scope_sha256"],
            "evidence_sha256": obs["evidence_sha256"], "prompt_generation": PROMPT_GENERATION if prompt_generation is None else prompt_generation,
            "origin": "AGENT_ANALYSIS", "analysis_input_sha256": obs["input_sha256"]}


def _reanalysis_supplied(r, rid):
    """(record, artifact) from the fixture directory, or (None, None). Anything unreadable is treated as not supplied."""
    p = os.path.join(r.fixtures_dir, REANALYSIS_DIR, rid + ".json")
    if _inside(_real(p), r.fixtures_dir) and os.path.isfile(p):
        try:
            doc = read_json(p)
        except (OSError, ValueError):
            return None, None
        if isinstance(doc, dict) and doc.get("synthetic") is True:
            return doc.get("record"), doc.get("artifact")
    return None, None


def _verify_revisions(r, st):
    """Every analysed record goes through `classify_revision` before any preview. A record that needs an independent reanalysis (a claim,
    evidence or prompt change, see kiro_revision_compat) must come with a reanalysis record AND its artifact, and the record is verified
    by `verify_reanalysis_record` (hashes recomputed from the artifact). There is no bypass and no flag: a missing, forged, tampered or stale
    record stops the run (REVISION_REANALYSIS_UNVERIFIED). A record that verifies is hash bound only: with no approved trust anchor the
    independence stays BLOCKED_NO_TRUST_ANCHOR, so the run stops too (REVISION_INDEPENDENCE_BLOCKED). The self asserted boolean is never set."""
    old, index = st["dryrun"].get("observed", {}), st["dryrun"].get("analysis", {})
    results = {}
    for rid in sorted(r.fresh):
        cur = _revision_state(rid, _claims_of(r.fresh[rid]["analysis"]), r.observed[rid])
        prev = None
        if r.decisions.get(rid) == "CONTENT_UPDATE":
            if rid not in old or rid not in index:
                raise _Stop(13, "REVISION_PREVIOUS_UNAVAILABLE", rid, "FAILED")  # no previous state to compare: cannot be classified
            prev = _revision_state(rid, _claims_of(_read_store(r, rid, index[rid])["analysis"]), old[rid],
                                   _stored_prompt_generation(index[rid]))
        record, artifact = _reanalysis_supplied(r, rid)
        try:
            res = RC.classify_revision(prev, cur, record, artifact, require_binding=True)
        except RC.CompatError as e:
            raise _Stop(13, "REVISION_CLASSIFICATION_FAILED", "%s %s" % (rid, e.code), "FAILED")
        results[rid] = res
        if not res["awaiting_independent_reanalysis"]:
            continue
        rr = res["reanalysis_record"]
        if rr["status"] != "HASH_BOUND":
            codes = rr["codes"] or ["REANALYSIS_RECORD_ABSENT"]
            raise _Stop(13, "REVISION_REANALYSIS_UNVERIFIED", "%s %s: %s" % (rid, ",".join(res["scenarios"]), ",".join(codes)))
        raise _Stop(13, "REVISION_INDEPENDENCE_BLOCKED", "%s %s" % (rid, res["independence_blocker"]))
    return {rid: {"scenarios": x["scenarios"], "independence": x["independence"]} for rid, x in results.items()}


def _step13(r, st):
    for rid, docs in sorted(r.fresh.items()):
        final, comparison = KA.integrate(docs["agent-a"], docs["agent-b"], docs["bundle"])
        errs = KA.validate_analysis(final, docs["bundle"])
        if errs:
            raise _Stop(13, "ANALYSIS_INVALID", "%s %s %s" % (rid, errs[0][0], errs[0][1]), "FAILED")
        docs["analysis"], docs["comparison"] = final, comparison
    r.log(13, integrated=sorted(r.fresh), revisions=_verify_revisions(r, st))


def _read_store(r, rid, index):
    files = (index or {}).get("files")
    if not isinstance(files, dict):
        raise _Stop(14, "ANALYSIS_STORE_MISSING", rid, "FAILED")
    docs = {}
    for name in ("bundle", "agent-a", "agent-b", "analysis", "comparison", "view.en", "view.ja"):
        p = r.path("%s/%s.json" % (_store(rid), name))
        try:
            with open(p, "rb") as f:
                data = f.read()
            docs[name] = json.loads(data.decode("utf-8"))
        except (OSError, ValueError, UnicodeDecodeError):
            raise _Stop(14, "ANALYSIS_STORE_MISSING", "%s %s" % (rid, name), "FAILED")
        docs[name + ":sha256"] = sha256_bytes(data)
    pair = KA.check_rendered_pair(docs["view.en"], docs["view.ja"])  # the stored JA/EN pair, as a separate check
    if pair:
        raise _Stop(14, "VIEW_PAIR_INCONSISTENT", "%s %s" % (rid, pair[0][0]), "FAILED")
    for name in ("bundle", "agent-a", "agent-b", "analysis", "comparison", "view.en", "view.ja"):
        if files.get(name) != docs[name + ":sha256"]:
            raise _Stop(14, "ANALYSIS_STORE_TAMPERED", "%s %s" % (rid, name), "FAILED")
    return docs


def _step14(r, st):
    index = st["dryrun"].get("analysis", {})
    entries, new_index = [], {}
    for rec in r.records:
        rid = rec.record_id
        if rid in r.fresh:
            docs = r.fresh[rid]
        else:
            if index.get(rid, {}).get("content_sha256") not in (r.rev[rid], r.migrated.get(rid, r.rev[rid])):
                raise _Stop(14, "ANALYSIS_STORE_STALE", rid, "FAILED")
            if _stored_prompt_generation(index[rid]) != PROMPT_GENERATION:  # an analysis made under another prompt generation is not reused
                raise _Stop(14, "ANALYSIS_PROMPT_GENERATION_STALE", "%s %s != %s" % (rid, _stored_prompt_generation(index[rid]), PROMPT_GENERATION),
                            "FAILED")
            docs = _read_store(r, rid, index[rid])
        for sid in sorted({m.source_id for m in rec.members}):  # a quote may be the text of any member copy: all must allow it
            dec = PG.redistribute_allowed(sid, r.registry, r.now)
            if not dec:
                raise _Stop(14, "REDISTRIBUTE_NOT_PERMITTED", "%s %s" % (sid, dec.code))
        try:
            en = KA.render(docs["analysis"], "en", r.registry, r.now)  # REDISTRIBUTE gate at the call site
            ja = KA.render(docs["analysis"], "ja", r.registry, r.now)
        except KA.AnalysisError as e:
            raise _Stop(14, str(e).split(":", 1)[0], str(e))
        pair = KA.check_rendered_pair(en, ja)
        if pair:
            raise _Stop(14, "VIEW_PAIR_INCONSISTENT", "%s %s" % (rid, pair[0][0]), "FAILED")
        if rid not in r.fresh and (docs["view.en"] != en or docs["view.ja"] != ja):
            raise _Stop(14, "VIEW_STALE", rid, "FAILED")
        docs["view.en"], docs["view.ja"] = en, ja
        body = next((m for m in rec.members if m.has_body), rec.members[0])
        dates = sorted(m.date for m in rec.members if m.date)
        if not dates:
            raise _Stop(14, "RECORD_DATE_MISSING", rid, "FAILED")
        title = KA._norm(body.title)
        entries.append({"update_id": rid, "division": rec.product, "published_date": dates[0],
                        "title": {"en": title, "ja": JA_TITLE_PREFIX + title},
                        "source": {"label": "Synthetic source (not real): %s" % body.source_id, "url": body.url},
                        "analysis": docs["analysis"], "bundle": docs["bundle"]})
        new_index[rid] = docs
    try:
        view = KV.build_view(r.evaluation, r.decl, entries, r.registry, synthetic=True, now=r.now)  # the same registry object
    except KV.ViewError as e:
        raise _Stop(14, str(e).split(":", 1)[0], str(e))
    for rid, docs in sorted(new_index.items()):
        if rid in r.fresh:
            files = {}
            for name in ("bundle", "agent-a", "agent-b", "analysis", "comparison", "view.en", "view.ja"):
                data = _dump(docs[name])
                r.write("%s/%s.json" % (_store(rid), name), data)
                files[name] = sha256_bytes(data)
            r.store_index[rid] = {"content_sha256": r.rev[rid], "files": files, "prompt_generation": PROMPT_GENERATION}
        else:
            r.store_index[rid] = dict(index[rid], content_sha256=r.rev[rid])  # equal, or the legacy body hash migrated to the baseline
    r.view = view
    r.last_preview = st["dryrun"].get("last_preview")
    r.log(14, items=len(view["items"]), pairs_checked=len(entries), view_sha256=sha256_text(canonical_json(view)))


def _step15(r):
    rec_by = {x.record_id: x for x in r.records}
    for it in r.view["items"]:  # PUBLISH at the publication call site: every member source and every quoted source
        sids = {a["source_id"] for a in it["anchors"]} | {m.source_id for m in rec_by[it["update_id"]].members}
        for sid in sorted(sids):
            dec = PG.publish_allowed(sid, r.registry, r.now)
            if not dec:
                raise _Stop(15, "PUBLISH_NOT_PERMITTED", "%s %s" % (sid, dec.code))
    if r.view.get("data_origin") != "SYNTHETIC":
        raise _Stop(15, "PREVIEW_NOT_SYNTHETIC", "", "FAILED")
    data = _dump(r.view)
    r.preview_sha256, r.preview_reused = sha256_bytes(data), False
    if not r.fresh:  # NO_UPDATES (Track D): no Agent run, no new article, no new preview. An existing preview is reused, never regenerated
        last = getattr(r, "last_preview", None)
        if last is None:
            r.log(15, preview=None, preview_reused=False, detail="no update and no earlier preview: nothing was written")
            return
        try:
            with open(r.path(last["path"]), "rb") as f:
                same_file = sha256_bytes(f.read()) == last["view_sha256"]
        except (OSError, KeyError, TypeError):
            same_file = False
        if not same_file or last["view_sha256"] != r.preview_sha256:
            # permission, scope or evidence changed what the view says, but no update exists to analyse and gate: a human decides
            raise _Stop(15, "PREVIEW_CHANGED_WITHOUT_UPDATE", "the view differs from the preview of run %s" % last.get("run_id"))
        r.preview, r.preview_reused = last["path"], True
        r.log(15, preview=r.preview, preview_reused=True, new_previews=0, items=len(r.view["items"]))
        return
    rel = "preview/%s/%s" % (r.run_id, PREVIEW_FILE)
    p = _write_preview(r, rel, data)
    if _inside(p, r.repo):
        raise DryRunError("ARTIFACT_PATH_INVALID", rel)
    r.preview = rel
    r.log(15, preview=rel, data_origin=r.view["data_origin"], items=len(r.view["items"]))


# -------------------------------------------------------------------------------------------------------------- main

def _start_state(r):
    st = RS.load(r.state_root)  # a damaged state is an error, never a fresh start
    if st is None:
        st = RS.new_state("kiro-dryrun", "syn-dryrun", r.now)
    st.setdefault("analysed", {})
    st.setdefault("dryrun", {})
    st["dryrun"].setdefault("budgets", {})
    st["dryrun"].setdefault("analysis", {})
    st["dryrun"].setdefault("runs", {})
    if st["status"] == "BLOCKED_ACCESS":
        raise _Stop(16, "HUMAN_DECISION_REQUIRED", (st.get("block") or {}).get("code", ""), "BLOCKED_ACCESS")
    runs = st["dryrun"]["runs"]
    prev = runs.get(r.run_id)
    if prev and prev.get("status") == "COMPLETE":
        raise _Stop(16, "RUN_ID_ALREADY_COMPLETE", r.run_id, "COMPLETE")
    r.resumed = bool(prev) and prev.get("status") in ("INTERRUPTED", "IN_PROGRESS")
    runs.setdefault(r.run_id, {"started": r.at, "attempts": 0})
    runs[r.run_id]["attempts"] += 1
    runs[r.run_id]["status"] = "IN_PROGRESS"
    st["status"], st["block"], st["requests_session"] = "IN_PROGRESS", None, 0
    st["sessions"] += 1
    RS.save(r.state_root, st, r.now)
    return st


def _commit(r, st):
    st["seen"] = {x.record_id: r.rev[x.record_id] for x in r.records} | {k: v for k, v in st["seen"].items() if k not in {x.record_id for x in r.records}}
    for rid in list(r.fresh) + list(r.migrated):
        st["analysed"][rid] = st["seen"][rid]
    st["pending_analysis"] = []
    st["dryrun"]["analysis"] = dict(st["dryrun"]["analysis"], **r.store_index)
    st["dryrun"]["observed"] = dict(st["dryrun"].get("observed", {}), **r.observed)
    st["dryrun"]["last_complete_run"] = r.run_id
    if r.preview and getattr(r, "preview_sha256", None) and not getattr(r, "preview_reused", False):  # a NEW preview; a reused one stays as recorded
        st["dryrun"]["last_preview"] = {"path": r.preview, "view_sha256": r.preview_sha256, "run_id": r.run_id}
    st["dryrun"]["last_manifest_sha256"] = r.artifacts["runs/%s/input-manifest.json" % r.run_id]


def run_dry(fixtures_dir, out_dir, *, now, run_id, registry=None, state=None, strict_preview=True):
    """Run the synthetic pipeline once. Returns the result dict (see `_result`). Raises DryRunError only when nothing can be
    recorded (output directory, environment, run id or time invalid). `registry`: None (the fixture registry), a Registry or a
    registry document; its source ids are checked like the fixture registry. `state`: optional Kiro run state root (a kiro-*
    directory below out_dir); default out_dir/kiro-run.
    Only a PASS gate verdict reaches analysis and preview (`_enforce_gate`, `_authorize_preview`): REVIEW stops with
    GATE_REVIEW_REFUSED, BLOCK, an unknown verdict and a missing gate result are refused too, and a preview is only written while the gate
    result is still bound to the artifact, manifest and prompt generation. `strict_preview` is kept for callers of WP7.2-D: True is
    the only accepted value and changes nothing; False raises DryRunError STRICT_PREVIEW_REQUIRED (there is no opt-out)."""
    if strict_preview is not True:
        raise DryRunError("STRICT_PREVIEW_REQUIRED", "the REVIEW refusal cannot be disabled")
    check_environment()
    out = check_out_dir(out_dir)
    if not isinstance(now, datetime) or now.tzinfo is None:
        raise DryRunError("NOW_INVALID", "a timezone-aware datetime is required")
    now = now.astimezone(timezone.utc).replace(microsecond=0)
    if not isinstance(run_id, str) or not RS._ID_RE.match(run_id):
        raise DryRunError("RUN_ID_INVALID")
    fx = _real(fixtures_dir)
    if not os.path.isdir(fx):
        raise DryRunError("FIXTURES_INVALID", "not a directory")
    os.makedirs(out, exist_ok=True)
    state_root = os.path.join(out, "kiro-run") if state is None else _real(state)
    if not _inside(state_root, out) or state_root == out:
        raise DryRunError("STATE_ROOT_INVALID", "the run state root must be below out_dir")
    try:
        RS.check_root(state_root)
    except RS.KiroRunStateError as e:
        raise DryRunError(e.code)
    r = _Run(fx, out, now, run_id, state_root)
    r.store_index, r.fresh, r.preview, r.resumed = {}, {}, None, False
    stop, st, locked = None, None, False
    try:
        try:
            _step1(r, registry)
            try:
                RS.acquire_lock(state_root, run_id, now)
                locked = True
                st = _start_state(r)
            except RS.KiroRunStateError as e:
                raise _Stop(16, e.code, str(e)[:200], "FAILED")
            _step2(r, st)
            _step3(r)
            _step4(r, st)
            _step5(r)
            _step6(r)
            _step7(r)
            _step8(r, st)
            _step9(r)
            _step10(r)
            _step11(r, st)
            _step12(r)
            _step13(r, st)
            _step14(r, st)
            _step15(r)
        except _Stop as s:
            stop = s
            r.log(s.step, "STOPPED", code=s.code, detail=s.detail)
        r.calls = list(r.transport.calls) if hasattr(r, "transport") else []
        if st is not None:
            _finish_state(r, st, stop)
        elif stop is None or stop.step != 16:
            r.log(16, "NOT_RUN", detail="refused before the run state was opened")
    except KeyboardInterrupt:
        if st is not None:
            st["status"] = "INTERRUPTED"
            st["dryrun"]["runs"][run_id]["status"] = "INTERRUPTED"
            RS.save(state_root, st, now)
        raise
    finally:
        if locked:
            RS.release_lock(state_root, run_id)
    for n, name, mod in STEPS[:15]:
        if n not in r.steps:
            r.log(n, "NOT_RUN")
    return _evidence(r, stop)


def run_publication_candidate(fixtures_dir, out_dir, **kw):
    """WP7.2-E: the Phase 2 simulated publication candidate path. Since the completion work `run_dry` enforces the same contract, so
    this is a thin alias kept for existing callers. `strict_preview=False` is refused by `run_dry`."""
    return run_dry(fixtures_dir, out_dir, **kw)


def _finish_state(r, st, stop):
    run = st["dryrun"]["runs"][r.run_id]
    if stop is None:
        _commit(r, st)
        st["status"], st["in_flight"] = "COMPLETE", None
        run.update(status="COMPLETE", finished=r.at)
    else:
        status = stop.status if stop.status in RS.STATUSES and stop.status != "COMPLETE" else "BLOCKED_GATE"
        if stop.step == 16 and stop.code == "RUN_ID_ALREADY_COMPLETE":
            r.log(16, "STOPPED", code=stop.code, detail=stop.detail)
            return
        st["status"] = status
        st["block"] = dict(stop.block, code=stop.code, step=stop.step, detail=stop.detail, at=r.at)
        if status != "INTERRUPTED":
            st["in_flight"] = None
        run.update(status="INTERRUPTED" if status == "INTERRUPTED" else "STOPPED", stop_code=stop.code, stop_step=stop.step)
    RS.save(r.state_root, st, r.now)
    findings = RS.check_consistency(RS.load(r.state_root))
    if stop is not None and stop.step == 16:
        return
    if findings:
        r.log(16, "STOPPED", code="STATE_INCONSISTENT", detail=", ".join(sorted({f.code for f in findings})))
        return
    r.log(16, state_status=st["status"], lock="held for the run and released", resumed=r.resumed,
          seen=len(st["seen"]), analysed=len(st["analysed"]), pending_analysis=len(st["pending_analysis"]),
          state_sha256=st["state_sha256"])


def _evidence(r, stop):
    s16 = r.steps.get(16, {})
    if stop is None and s16.get("status") == "STOPPED":
        stop = _Stop(16, s16["code"], s16.get("detail", ""), "FAILED")
    outcome = "COMPLETED" if stop is None else ("INTERRUPTED" if stop.status == "INTERRUPTED" else "REFUSED")
    analysed = sorted(r.fresh) if stop is None or stop.step > 13 else []
    records = [x.record_id for x in getattr(r, "records", [])]
    summary = {
        "schema_version": EVIDENCE_SCHEMA, "data_origin": "SYNTHETIC", "run_id": r.run_id, "at": r.at, "outcome": outcome,
        "update_outcome": None if stop is not None else ("UPDATES_FOUND" if analysed else "NO_UPDATES"),
        "stop": None if stop is None else {"step": stop.step, "name": STEP_NAMES[stop.step], "code": stop.code,
                                           "detail": stop.detail, "state_status": stop.status},
        "steps": [], "artifacts": dict(sorted(r.artifacts.items())), "counts": dict(sorted(r.counts.items())),
        "record_ids": records, "decisions": getattr(r, "decisions", {}), "analysed": analysed,
        "update_detection": {"records": getattr(r, "update_detection", {}), "pages": getattr(r, "page_classes", {}),
                             "removed_records": getattr(r, "removed_records", []),
                             "run_class": None if stop is None else UD.stop_class(stop.step, stop.code, stop.status)},
        "suppressed": sorted(x for x in records if x not in r.fresh) if stop is None else [],
        "transport_calls": list(r.calls), "preview": r.preview, "preview_reused": bool(getattr(r, "preview_reused", False)),
        "new_previews": 1 if (r.preview and not getattr(r, "preview_reused", False)) else 0, "identity_report": getattr(r, "id_report", None)}
    ev_dir = r.path("evidence")
    os.makedirs(ev_dir, exist_ok=True)
    n = 1 + sum(1 for f in os.listdir(ev_dir) if f.startswith(r.run_id + ".") and f.endswith(".json"))
    rel = "evidence/%s.%d.json" % (r.run_id, n)
    r.log(17, evidence=rel, artifacts=len(r.artifacts))
    summary["steps"] = [r.steps[n] for n, _, _ in STEPS]
    data = _dump(summary)
    r.write(rel, data, record=False)
    result = dict(summary, schema_version=RESULT_SCHEMA, out_dir=r.out, evidence=rel, evidence_sha256=sha256_bytes(data))
    return result


def _parse_now(v):
    try:
        return datetime.strptime(v, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise argparse.ArgumentTypeError("now must be YYYY-MM-DDTHH:MM:SSZ")


def main(argv=None):
    """`python3 -m adp.kiro_dryrun --fixtures <dir> --out <tmpdir> [--run-id ID] [--now TS]`. No publish option exists."""
    ap = argparse.ArgumentParser(prog="python3 -m adp.kiro_dryrun", description="Synthetic Kiro pipeline dry run (no network, no publication).")
    ap.add_argument("--fixtures", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--run-id", default="kiro-dryrun-1")
    ap.add_argument("--strict-preview", action="store_true", help="accepted for compatibility; a preview is always refused unless the gate verdict is PASS")
    ap.add_argument("--now", type=_parse_now, default=None)
    a = ap.parse_args(argv)
    try:
        res = run_dry(a.fixtures, a.out, now=a.now or datetime.now(timezone.utc), run_id=a.run_id)
    except DryRunError as e:
        print(json.dumps({"outcome": "REFUSED", "code": e.code, "detail": e.detail}))
        return 2
    print(json.dumps({k: res[k] for k in ("outcome", "stop", "update_outcome", "record_ids", "analysed", "preview", "evidence")},
                     ensure_ascii=False, sort_keys=True))
    return 0 if res["outcome"] == "COMPLETED" else 1


if __name__ == "__main__":
    sys.exit(main())
