"""WP8-A final, Tracks B to E: the explicit Kiro entry of the common CLI (`python3 -m adp.cli kiro-run`). Connected, but disabled.

adp.cli imports this module lazily, only inside the kiro-run branch (and the package=kiro branch of run-targets-verify). No default AI-DLC
command imports a kiro_* module (tests/adp/test_adp_kiro_cli_isolation.py proves it in a clean subprocess).

kiro-run chains the shared steps for package kiro, from files and the injected GitHub client: plan.json -> Decision (adp.kiro_pipeline.prepare_run,
which uses run_state.decide) -> Permission Gate (PROCESS) -> the shared bundle builder (adp.agentic.prepare with the decision's origin hashes) ->
a target sidecar per bundle (origin hash, re-analysis target hash, prompt generation) -> run-targets-verify (the shared cli check plus Kiro
checks) -> delivery plan. A RESUME item is restored from the committed run state (stored manifest -> bundle rebuild -> adp.run_state.restore).
Agent A, Agent B and the Integration Agent are never started here: the Scheduled Task starts them, and a failed launch is a safe stop
(adp.dual). `deliver` is the Draft PR contract of the Kiro path (PUBLISH permission, Delivery Gate for EXECUTE, adp.delivery_run with the
Candidate Gate). `build_report` renders the 14 items of the WP-OPS-07 report; an unmeasured value is NOT_MEASURED, never invented.
There is no stub bundle and no stub agent in this module. Default mode DRY_RUN; EXECUTE is refused while a Kiro source is disabled (the shipped
state). Exit codes: 0 ok (including NO_UPDATES and a carry-over), 1 stopped (stop code, permission refusal, targets mismatch, bundle failure),
2 invalid input or refused EXECUTE.
"""
import argparse
import json
import os
import sys
import time

from . import adapters as A
from . import agentic as AG
from . import backfill as BF
from . import backfill_kiro as BK
from . import delivery as D
from . import delivery_run as DR
from . import github_source as GS
from . import input_manifest as IM
from . import kiro_net_state as NS
from . import kiro_pipeline as KP
from . import kiro_run_state as KRS
from . import kiro_scope as KS
from . import kiro_web as KW
from . import limits as LIM
from . import net_transport as NT
from . import permission_gate as PG
from . import pipeline as PL
from . import run_state as RS
from . import trust as TR
from .package import load_package, run_view
from .registry import Registry
from .util import iso, read_json, sha256_bytes, utc_now, write_json

PERMISSION_REFUSED = "PERMISSION_REFUSED"
BUNDLE_FAILED = "BUNDLE_BUILD_FAILED"
RESTORE_FAILED = "RESUME_RESTORE_FAILED"
DELIVERY_GATE_BLOCKED = "DELIVERY_GATE_BLOCKED"
PLAN_BINDING_REFUSED = "PLAN_BINDING_REFUSED"
ACCESS_RESTRICTED = "ACCESS_RESTRICTED"
NET_SOURCE_ID, NET_BUDGET_ID = "kiro-pipeline", "kiro-run-1"  # the ids kiro_pipeline writes into the Kiro run state; the transport state shares that one file
DEFAULT_REQUEST_BUDGET = 40  # the SOURCE-ACQUISITION hard limit of the Run, not a limit on all requests (docs/ops/scheduled-task-parameters/kiro.json: a full plan costs 16 source requests, the Pilot 1 cap of 10 was too small). ONE number kept in the Kiro Run State by the first process; a later process cannot change it (BUDGET_CONFLICT), and --request-budget absent means the stored one
WEB_METHODS = ("OFFICIAL_FEED", "PERMITTED_WEB")  # kiro.dev sources read by kiro_web.KiroWebAdapter through the same NetTransport and Permission Gate
TARGET_DIR = "kiro-target"
TARGET_SCHEMA = "adp-kiro-target/v1"
KP_REPO = "kirodotdev/KiroCrew"
DEFINITION = os.path.join("docs", "ops", "scheduled-tasks", "kiro.json")
NOT_MEASURED = "NOT_MEASURED"
REPORT_KEYS = ("TARGET_SHA", "OUTCOME", "NEW_UPDATES_DETECTED", "DEDUPED_EXCLUDED", "ANALYZED_IDS", "CARRIED_OVER_IDS", "QUALITY_GATE",
               "CANDIDATE_GATE", "DRAFT_PR_URLS", "CI", "ELAPSED_TIME", "API_REQUESTS", "CREDITS", "REMAINING_ISSUES")
OUTCOMES = ("SUCCESS_DRAFT_PR_READY", "CI_PENDING", "CI_FAILED", "NO_UPDATES", "FAILED", "INCOMPLETE")
FAILURE_CODES = ("FAILED_SHA_MISMATCH", "FAILED_REPO_MISMATCH", "FAILED_PREFLIGHT", "NOT_ENABLED", "FAILED_REMOTE_STATE", "COLLECTION_FAILED",
                 "FAILED_SUBAGENT_UNAVAILABLE", "FAILED_AGENT_A", "FAILED_AGENT_B", "FAILED_VERIFICATION", "FAILED_INTEGRATION",
                 "FAILED_VALIDATION", "TEMPLATE_ONLY_RESULT", "FAILED_DELIVERY", "FAILED_TRUST", "FAILED_HANDOFF")  # docs/ops/scheduled-tasks/README.md


def scope_source_ids(plan, registry):
    """Kiro sources in scope: the plan's own source_ids (all must be Kiro sources) or the ENABLED Kiro sources of the registry (a disabled source is not read,
    so it needs no permission; with none enabled the scope is empty and every stage is refused, which is the shipped state)."""
    kiro = sorted(s["source_id"] for s in registry.sources() if s["package_id"] == KP.PACKAGE)
    named = plan.get("source_ids")
    if isinstance(named, list) and named:
        if not all(isinstance(i, str) and i in kiro for i in named):
            raise KP.PipelineError("SOURCE_NOT_KIRO", "plan.source_ids names a source that is not a Kiro source")
        return sorted(set(named))
    return sorted(s["source_id"] for s in registry.sources() if s["package_id"] == KP.PACKAGE and s.get("enabled") is True)


def permission_refusals(source_ids, stage, registry, now):
    """[{source_id, stage, code}] for each source the Permission Gate does not PERMIT for the stage. Empty scope is a refusal."""
    if not source_ids:
        return [{"source_id": None, "stage": stage, "code": "NO_KIRO_SOURCE"}]
    out = []
    for sid in source_ids:
        d = PG.permit(sid, stage, registry, now)
        if not d:
            out.append({"source_id": sid, "stage": stage, "code": d.code})
    return out


def origin_of(c):
    """The source-derived content hash of a plan candidate: kiro_origin_content_sha256 once it was re-targeted, else its own content_sha256."""
    return c.get("kiro_origin_content_sha256") or c.get("content_sha256")


def extra_target_checks(decision, plan, targets, max_analyses=None, only=None):
    """Kiro-only problems for run-targets-verify: id namespace, at most MAX_ANALYSES targets, and the origin hash kept apart from the target hash.
    The target hash of a re-analysis must equal target_hash(origin, current generation); a candidate without an origin is its own target."""
    problems = []
    ids = sorted(set(targets["analyze"]) | set(targets["resume"]))
    for uid in ids:
        if not uid.startswith(KP.ID_PREFIX):
            problems.append("%s is not in the %s namespace" % (uid, KP.ID_PREFIX))
    mx = max_analyses or KP.MAX_ANALYSES  # WP10: a human-started backfill batch raises the maximum (backfill_kiro.BATCH_MAX at most); never for a scheduled run
    if len(ids) > mx:
        problems.append("%d targets exceed the Kiro maximum %d" % (len(ids), mx))
    if only is not None and not set(ids) <= set(only):
        problems.append("targets outside the backfill batch: %s" % ", ".join(sorted(set(ids) - set(only))[:5]))
    by_id = {c.get("update_id"): c for c in plan.get("candidates") or [] if isinstance(c, dict)}
    for uid in ids:
        c = by_id.get(uid) or {}
        origin = c.get("kiro_origin_content_sha256")
        if origin is not None and origin != c.get("content_sha256") and c.get("content_sha256") != KP.target_hash(origin, KP.current_generation()):
            problems.append("%s: the target hash is not bound to its origin hash and the current prompt generation" % uid)
    return problems


def target_record(uid, bundle, origin, target, generation):
    """The sidecar of one bundle. The bundle itself stays exactly what the shared builder wrote (its candidate.content_sha256 is the ORIGIN hash and the
    Reproducible Input Manifest reproduces it); the sidecar says which run-state target the bundle answers and under which prompt generation."""
    return {"schema_version": TARGET_SCHEMA, "update_id": uid, "origin_content_sha256": origin, "target_sha256": target,
            "prompt_generation": generation, "input_bundle_sha256": AG.input_sha256(bundle)}


def bundle_problems(uid, expected_sha, bundle, sidecar_path, plan):
    """Kiro check of one prepared bundle for run-targets-verify (replaces the shared candidate-hash comparison). expected_sha is the hash the decision
    approved (the target). Returns a list of problem texts."""
    try:
        side = read_json(sidecar_path)
    except (OSError, ValueError):
        return ["bundle of %s has no readable Kiro target sidecar" % uid]
    if not isinstance(side, dict) or side.get("schema_version") != TARGET_SCHEMA or side.get("update_id") != uid:
        return ["Kiro target sidecar of %s is malformed" % uid]
    out = []
    origin, target = side.get("origin_content_sha256"), side.get("target_sha256")
    if target != expected_sha:
        out.append("bundle of %s answers another target than the decision" % uid)
    if (bundle.get("candidate") or {}).get("content_sha256") != origin:
        out.append("bundle of %s: the candidate hash is not the origin hash of the sidecar" % uid)
    if side.get("input_bundle_sha256") != AG.input_sha256(bundle):
        out.append("bundle of %s changed after its sidecar was written" % uid)
    if origin != target and (side.get("prompt_generation") != KP.current_generation() or target != KP.target_hash(origin, side.get("prompt_generation"))):
        out.append("bundle of %s: the target hash is not bound to its origin hash and the current prompt generation" % uid)
    cand = next((c for c in (plan.get("candidates") or []) if isinstance(c, dict) and c.get("update_id") == uid), None)
    if cand is None or origin_of(cand) != origin:
        out.append("bundle of %s: the origin hash differs from the plan's candidate" % uid)
    return out


class CountingClient:
    """Counts the GET requests that the shared collectors make through the injected client (a measured API_REQUESTS value, never an estimate)."""

    def __init__(self, inner):
        self.inner, self.requests = inner, 0

    def get(self, endpoint):
        self.requests += 1
        return self.inner.get(endpoint)

    def __getattr__(self, name):
        return getattr(self.inner, name)


class TransportClient:
    """The GitHub client of the real kiro-run path: a GET-only client the shared adapters accept, backed by `net_transport.NetTransport` (HTTPS only, pinned IP,
    total deadline, Permission Gate per request, response reduction). It replaces the `gh` subprocess client, which a Scheduled Task cannot rely on under the
    subprocess guard and which cannot persist a 403/429 stop or hold a cumulative budget.

    One NetTransport per Kiro GitHub source in scope, all sharing ONE `net_transport.Budget` (cumulative: it starts at the saved requests_total). An endpoint is
    routed to the first source that lists it. `check_budget` (called by adapters.EndpointGuard BEFORE a request is recorded) and `Budget.take` (inside the
    transport, before the opener) refuse once the budget is spent, so a request over the budget is never made. After a 403/429 `stopped` is set and nothing more is sent.
    `opener` is injected by tests; the default is the pinned `net_transport.https_opener`. No automatic retry exists."""

    def __init__(self, registry, source_ids, budget, now, opener=None, clock=time.time, mono=time.monotonic, sleep=time.sleep, github=None):
        """github (optional, default None = unchanged): a `github_source.GitHubSourceClient` (see `make_github_client`) that takes over the GITHUB_API sources with
        relative `repos/` endpoints (routing by source type); it must share `budget`. The other sources still use NetTransport."""
        self.budget = budget
        self._state_counters = []
        self.transports, self._route = [], {}
        self.github = github
        self.budget_exhausted = False  # set when a request was refused because the source budget had no room (REQUEST_BUDGET_EXHAUSTED)
        self._mono, self._sleep, self._last = mono, sleep, None
        opener = opener or NT.https_opener
        for sid in source_ids:
            src = registry.get(sid)
            if src.get("method") not in ("GITHUB_API",) + WEB_METHODS:
                continue
            eps = []
            for e in src["endpoints"]:
                try:
                    NT.resolve_endpoint(e)
                except NT.NetError:
                    continue  # not a REST shape the transport can ever fetch (for example a bare repository path)
                eps.append(e)
            if github is not None:
                for e in eps:
                    if GS.is_rest_endpoint(e):
                        self._route.setdefault(A._path_only(e), github)
                eps = [e for e in eps if not GS.is_rest_endpoint(e)]
            if not eps:
                continue
            pages = src.get("entry_pages") or {}  # WP10: per-entry Markdown pages below one https prefix (one GET each, same Permission Gate and Budget)
            t = NT.NetTransport(sid, registry, eps, opener, budget, now=now, clock=clock, entry_prefixes=[pages["url_prefix"]] if pages.get("url_prefix") else ())
            self.transports.append(t)
            for e in eps:
                self._route.setdefault(A._path_only(e), t)

    def _all(self):
        return self.transports + ([self.github] if self.github is not None else [])

    @property
    def stopped(self):
        return next((t.stopped for t in self._all() if t.stopped), None)

    @property
    def stop_detail(self):
        return next((t.stop_detail for t in self._all() if t.stopped), None)

    @property
    def requests(self):
        return sum(len(t.requests) for t in self._all())

    @property
    def etags(self):
        return self.github.etags if self.github is not None else {}

    def count_state_client(self, inner):
        """Wraps the client of the OWN repository state reads (open PRs, branches, published data) so that those requests are counted as `state_check`, apart
        from the source acquisition requests of this transport. Not routed through the transport: it only counts."""
        c = CountingClient(inner)
        self._state_counters.append(c)
        return c

    @property
    def state_check_requests(self):
        return sum(c.requests for c in self._state_counters)

    def budget_remaining(self):
        return self.budget.remaining()

    def _stop_error(self):
        err = A.AdapterError("ACCESS_RESTRICTED", "STOPPED_AFTER_%s" % (self.stopped.get("code") or "HTTP_%d" % self.stopped["status"]), self.stopped["status"])
        err.resume = self.stopped
        return err

    def _transport_for(self, endpoint):
        """The transport of a registry endpoint, else the one whose entry_pages prefix covers a per-entry Markdown URL, else None."""
        t = self._route.get(A._path_only(endpoint))
        if t is None:
            t = next((x for x in self.transports if x.is_entry_url(endpoint)), None)
        return t

    def check_budget(self, endpoint):
        if self.stopped:
            raise self._stop_error()
        t = self._transport_for(endpoint)
        need = GS.RESERVE_PER_INVOCATION if t is not None and t is self.github else 1  # a gh invocation needs room for one redirect hop as well
        if self.budget.remaining() < need:
            self.budget_exhausted = True
            raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXHAUSTED")
        if t is not None and t is self.github:
            self.github.check_budget(endpoint)  # the launch cap of the gh client (LAUNCH_CAP_REACHED)

    def pace(self, min_interval_s):
        if self._last is not None and min_interval_s and min_interval_s > 0:
            wait = min_interval_s - (self._mono() - self._last)
            if wait > 0:
                self._sleep(wait)

    def get(self, endpoint):
        t = self._transport_for(endpoint)
        if t is None:
            raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "NO_TRANSPORT_FOR_ENDPOINT")
        if self.stopped:
            raise self._stop_error()
        try:
            return t.get(endpoint) if t is self.github else t(endpoint)
        except NT.NetError as e:
            raise NT.to_adapter_error(e)
        finally:
            self._last = self._mono()


def make_github_client(registry, source_ids, budget, now, runner=None, etags=None, max_launches=None):
    """The `gh` based GitHub client for the GITHUB_API sources in scope (relative `repos/` endpoints only), sharing `budget`. Each request passes the Permission
    Gate ACQUIRE of the source that lists the endpoint. `runner` is injected by tests; the default is the streaming `github_source.PopenRunner`. Returns None
    when no source in scope has such an endpoint."""
    owner = {}
    for sid in source_ids:
        src = registry.get(sid)
        if src.get("method") == "GITHUB_API":
            for e in src["endpoints"]:
                if GS.is_rest_endpoint(e):
                    owner.setdefault(A._path_only(e), sid)
    if not owner:
        return None
    return GS.GitHubSourceClient(budget, runner, sorted(owner), lambda ep: PG.acquire_allowed(owner[A._path_only(ep)], registry, now), etags,
                                max_launches=max_launches)


def _adapters(registry, client, tag_pages=1):
    """GitHub adapters of the package. `tag_pages` is the package `initial_tag_pages` (default 1: the latest tags page only, the Pilot setting);
    a backfill raises it in package.json to read older tags."""
    out = PL.github_adapters(registry, KP.PACKAGE, client, "initial", 10, set(), tag_pages=tag_pages)
    for s in registry.sources(KP.PACKAGE):  # WP9: the kiro.dev Markdown indexes and feeds (a disabled source is skipped by the collector before its adapter is used)
        if s["method"] in WEB_METHODS and s.get("enabled") is True:
            out[s["source_id"]] = KW.KiroWebAdapter(client)
    return out


def _write_sidecar(dirpath, uid, bundle, c, generation):
    d = os.path.join(dirpath, TARGET_DIR)
    os.makedirs(d, exist_ok=True)
    write_json(os.path.join(d, uid + ".json"), target_record(uid, bundle, origin_of(c), c["content_sha256"], generation))


def build_bundles(derived, decision, out_dir, generation, registry, now, state_root, client, loader, cap, backfill=False, max_input_chars=None):
    """The real bundle builder: adp.agentic.prepare (collection, plan, pinned CHANGELOG, bundle) with the exact origin hash of every target, so a
    candidate that changed after the decision is refused. ANALYZE items go to out/analyze, each RESUME item to out/resume/<id> and is then restored
    from the committed run state. Returns {"analyze": [...], "resume": [...]}. Raises AG.AgenticError, A.AdapterError, IM.ManifestError or RS.RunStateError."""
    by_id = {c["update_id"]: c for c in derived["candidates"]}
    items = [it for it in decision["items"] if it["needs_ai"]]
    analyze = [it["update_id"] for it in items if it["action"] == "ANALYZE"]
    resume = [it["update_id"] for it in items if it["action"] != "ANALYZE"]
    cfg, gate_cfg = loader(KP.PACKAGE, registry)
    cfg = run_view(cfg, backfill)  # a human-started backfill batch reads the backfill tags pages, a scheduled run the daily ones
    adapters = _adapters(registry, client, cfg.get("initial_tag_pages") or 1)
    runs_root = os.path.join(state_root, KP.RUNS_SUBDIR)

    def prepare(dirpath, ids):
        AG.prepare(registry, cfg, gate_cfg, adapters, now, dirpath, select=ids, session_cap=cap, published={}, open_prs=set(),
                   orphan_branches=set(), expected_hashes={u: origin_of(by_id[u]) for u in ids}, max_input_chars=max_input_chars)

    done = {"analyze": [], "resume": []}
    if analyze:
        d = os.path.join(out_dir, "analyze")
        prepare(d, analyze)
        for uid in analyze:
            _write_sidecar(d, uid, read_json(os.path.join(d, "analysis-input", uid + ".json")), by_id[uid], generation)
            done["analyze"].append(uid)
    for uid in resume:
        d = os.path.join(out_dir, "resume", uid)
        prepare(d, [uid])
        stored = read_json(os.path.join(RS.item_dir(runs_root, KP.PACKAGE, uid, by_id[uid]["content_sha256"]), RS.ARTIFACTS["manifest"]))
        bundle, _rep = IM.rebuild_bundle(stored, client, registry, cfg, gate_cfg, now)  # the stored manifest, not a fresh fetch time, fixes the bundle hash
        write_json(os.path.join(d, "analysis-input", uid + ".json"), bundle)
        RS.restore(runs_root, KP.PACKAGE, uid, by_id[uid]["content_sha256"], d, now)
        _write_sidecar(d, uid, bundle, by_id[uid], generation)
        done["resume"].append(uid)
    return done


def delivery_state_keys(plan):
    """{update_id: run-state key} of the re-analysed candidates of a derived plan. The state of a re-analysis lives under the target hash; the record, the
    branch and the data path keep the origin hash."""
    return {c["update_id"]: c["content_sha256"] for c in (plan.get("candidates") or [])
            if isinstance(c, dict) and c.get("record_content_sha256") and c["record_content_sha256"] != c.get("content_sha256")}


def write_delivery_plan(ids, out_dir):
    """Dry-run delivery plan: at most MAX_DELIVERIES Draft PR, never executed here. `deliver` is the delivery contract itself."""
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "kiro-delivery-plan.json"), {
        "schema_version": "adp-kiro-delivery-plan/v1", "package": KP.PACKAGE, "mode": "DRY_RUN", "draft_pr": True,
        "requires_permission": PG.STAGE_PUBLISH, "update_ids": ids})


def plan_binding_problems(run_dir, plan):
    """Reason codes when the run directory is not the analysis the kiro-plan.json (the plan the decision was bound to) asked for: a delivered record must belong to a
    candidate of the plan, carry its ORIGIN hash and have been prepared for exactly the plan's target hash under the CURRENT prompt generation (the target sidecar).
    An old analysis directory therefore never delivers under a newer plan."""
    by_id = {c["update_id"]: c for c in (plan.get("candidates") or []) if isinstance(c, dict)}
    out = []
    try:
        _summ, accepted = DR.load_accepted(run_dir)
    except (OSError, ValueError):
        return ["RUN_DIR_UNREADABLE"]
    for uid, rec in accepted:
        c = by_id.get(uid)
        if c is None:
            out.append("NOT_IN_PLAN:%s" % uid)
            continue
        if not isinstance(rec, dict) or rec.get("content_sha256") != origin_of(c):
            out.append("RECORD_HASH_IS_NOT_THE_ORIGIN:%s" % uid)
        try:
            side = read_json(os.path.join(run_dir, TARGET_DIR, uid + ".json"))
        except (OSError, ValueError):
            out.append("TARGET_SIDECAR_MISSING:%s" % uid)
            continue
        if side.get("target_sha256") != c["content_sha256"] or side.get("origin_content_sha256") != origin_of(c):
            out.append("ANALYSIS_NOT_FOR_THIS_PLAN:%s" % uid)
        elif side.get("prompt_generation") != KP.current_generation():
            out.append("ANALYSIS_PROMPT_GENERATION_STALE:%s" % uid)
    return out


def quality_gate(run_dir, reg, config=None, published=None, open_prs=None, now=None):
    """The Quality Gate of the Kiro path (dual-ingest and deliver for package kiro): adp.kiro_scope.gate_for_run. It is adp.gate.run_gate unless a
    reviewed, committed scope declaration exists (packages/kiro/scope-declaration.json, none is committed); with one, run_gate first and then only the
    package level completeness waivers of run_gate_scoped. The package state stays COLLECTION_PARTIAL."""
    return KS.gate_for_run(run_dir, reg, config, published, open_prs, now)


def deliver(run_dir, registry, now, remote, *, kiro_plan, published=None, open_prs=(), execute=False, base_tip=None, state_dir=None,
            scope=None, loader=load_package, definition=None, repo=None, repo_dir=".", env=None, runner=None, net_state_root=None, now_state=None):
    """The Draft PR delivery contract of the Kiro path (Scheduled Task step 14). Order: PUBLISH permission for every Kiro source in scope (a Draft PR is a
    publication step; refused without it) -> binding of the run directory to the kiro-plan.json (origin hash, target sidecar, current generation) -> Delivery
    Gate for EXECUTE (trust.evaluate_delivery_gate: Runtime Gate, --execute, ADP_ENABLE_REMOTE_WRITES=1, expect-dual; `runner` = {"run":..., "api":...}
    replaces only the git and gh calls, never the verdict) -> adp.delivery_run.run_delivery (Quality Gate result re-check, Candidate Gate, dual evidence
    required, branch and data path from the ORIGIN hash, run state files from the target key) -> a Draft PR on the remote.
    Returns {"state": ..., "reason_codes": [...], "delivery": run_delivery result or None}. Nothing is written when the state is not DELIVERY_OK."""
    scope = scope if scope is not None else scope_source_ids({}, registry)
    refusals = permission_refusals(scope, PG.STAGE_PUBLISH, registry, now)
    if refusals:
        return {"state": PERMISSION_REFUSED, "reason_codes": sorted({r["code"] for r in refusals}), "delivery": None, "refusals": refusals}
    problems = plan_binding_problems(run_dir, kiro_plan)
    if problems:
        return {"state": PLAN_BINDING_REFUSED, "reason_codes": problems, "delivery": None}
    if execute:
        definition = definition if definition is not None else read_json(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), DEFINITION))
        gate = TR.evaluate_delivery_gate(definition, repo or TR.TRACKER_SLUG, repo_dir, True, (env if env is not None else os.environ).get(D.WRITE_ENV), True,
                                         **(runner or {}))
        if gate["verdict"] != TR.DELIVERY_PASS:
            return {"state": DELIVERY_GATE_BLOCKED, "reason_codes": list(gate["reasons"]), "delivery": None, "gate": gate}
    _cfg, gate_cfg = loader(KP.PACKAGE, registry)
    res = DR.run_delivery(registry, gate_cfg, run_dir, now, remote, published or {}, set(open_prs or ()), execute=execute, base_tip=base_tip,
                          expect_dual=True, state_dir=state_dir, package=KP.PACKAGE, state_keys=delivery_state_keys(kiro_plan), quality_gate=quality_gate)
    ok = res["overall"] in ("DELIVERED", "DRY_RUN_OK", "PENDING")
    calls = getattr(remote, "api_calls", None)
    if net_state_root and type(calls) is int and not isinstance(calls, bool):  # delivery requests are recorded only when the remote really counted them
        NS.record_class(KRS.check_root(net_state_root), NS.DELIVERY, calls, now_state or now)
    return {"state": "DELIVERY_OK" if ok else "DELIVERY_FAILED", "reason_codes": sorted({r["reason_code"] for r in res["results"] if r.get("reason_code")}),
            "delivery": res}


def deliver_guard(a, registry, now):
    """The Kiro checks of the generic `cli deliver --package kiro` command (lazy hook of adp.cli._deliver). Returns [] or a list of reason codes; any reason refuses
    the command before the remote state is read and before anything is written, in dry run and with --execute alike. `registry` is the registry as shipped on disk:
    `--local-enable` never reaches it. Order: PUBLISH permission for every Kiro source in scope -> --state-keys-plan is required and must be the kiro-plan.json of
    the analysis (a Kiro plan, readable) -> the run directory must be bound to that plan (origin hash, target sidecar, current prompt generation)."""
    refusals = permission_refusals(scope_source_ids({}, registry), PG.STAGE_PUBLISH, registry, now)
    if refusals:
        return sorted({"PUBLISH_%s" % r["code"] for r in refusals})
    if getattr(a, "execute", False) and getattr(a, "local_enable", False):
        return ["LOCAL_ENABLE_NOT_ALLOWED_FOR_EXECUTE"]
    if not getattr(a, "expect_dual", False):
        return ["EXPECT_DUAL_REQUIRED"]  # the Kiro contract delivers only records with verified dual evidence
    path = getattr(a, "state_keys_plan", None)
    if not path:
        return ["KIRO_PLAN_REQUIRED"]
    try:
        plan = read_json(path)
        KP.check_identity(plan)
    except (OSError, ValueError, KP.PipelineError):
        return ["KIRO_PLAN_INVALID"]
    out = plan_binding_problems(a.out, plan)
    for d in getattr(a, "also_out", None) or ():  # --batch --also-out: every further run directory is bound to the same plan
        out += plan_binding_problems(d, plan)
    return out


def derive_outcome(*, failure_code=None, nothing_to_do=False, pr_created=False, ci=None, incomplete=False):
    """The OUTCOME value of the report (run-prompt.md): exactly one of OUTCOMES. A failure code must be one of the documented FAILURE_CODES."""
    if failure_code is not None:
        if failure_code not in FAILURE_CODES:
            raise ValueError("unknown failure code %r" % (failure_code,))
        return "FAILED (%s)" % failure_code
    if incomplete:
        return "INCOMPLETE"
    if nothing_to_do:
        return "NO_UPDATES"
    if pr_created:
        return {"CI_PASSED": "SUCCESS_DRAFT_PR_READY", "CI_FAILED": "CI_FAILED"}.get(ci, "CI_PENDING")
    return "INCOMPLETE"


def build_report(plan=None, decision=None, *, target_sha=None, outcome=None, analyzed=(), carried=(), quality_gate=None, candidate_gate=None,
                 pr_urls=(), ci=None, started_at=None, ended_at=None, api_requests=None, credits=None, remaining=()):
    """The 14 items of the WP-OPS-07 final report, current names and meaning (docs/ops/scheduled-tasks/run-prompt.md). Returns an ordered dict of strings.
    A value that was not measured is NOT_MEASURED (QUALITY_GATE and CANDIDATE_GATE: NOT_RUN when the gate did not run). Nothing is estimated and no
    API_REQUESTS or CREDITS value is made up: they are shown only when the caller passes a measured value."""
    cands = [c for c in ((plan or {}).get("candidates") or []) if isinstance(c, dict)]
    todo = [c for c in cands if c.get("decision") in ("NEW", "CONTENT_UPDATE")]
    skipped = [it for it in ((decision or {}).get("items") or []) if str(it.get("action", "")).startswith("SKIP_")]
    excluded = [c for c in cands if c.get("decision") not in ("NEW", "CONTENT_UPDATE") or (c.get("dedupe") or {}).get("published")
                or (c.get("dedupe") or {}).get("open_pr") or (c.get("dedupe") or {}).get("orphan_branch")]
    elapsed = NOT_MEASURED
    if started_at is not None and ended_at is not None:
        elapsed = "%ds" % max(0, int((ended_at - started_at).total_seconds()))
    out = {
        "TARGET_SHA": target_sha if isinstance(target_sha, str) and target_sha else NOT_MEASURED,
        "OUTCOME": outcome or NOT_MEASURED,
        "NEW_UPDATES_DETECTED": str(len(todo)) if plan is not None else NOT_MEASURED,
        "DEDUPED_EXCLUDED": str(len({c.get("update_id") for c in excluded} | {it.get("update_id") for it in skipped})) if plan is not None else NOT_MEASURED,
        "ANALYZED_IDS": ",".join(analyzed) or "NONE",
        "CARRIED_OVER_IDS": ",".join(carried) or "NONE",
        "QUALITY_GATE": quality_gate or "NOT_RUN",
        "CANDIDATE_GATE": candidate_gate or "NOT_RUN",
        "DRAFT_PR_URLS": ",".join(pr_urls) or "NONE",
        "CI": ci or NOT_MEASURED,
        "ELAPSED_TIME": elapsed,
        "API_REQUESTS": str(api_requests) if isinstance(api_requests, int) and not isinstance(api_requests, bool) and api_requests >= 0 else NOT_MEASURED,
        "CREDITS": str(credits) if credits not in (None, "") else NOT_MEASURED,
        "REMAINING_ISSUES": "; ".join(remaining) or "NONE",
    }
    assert tuple(out) == REPORT_KEYS
    return out


def render_report(report):
    """One item per line, `NAME: value`, in the fixed order."""
    return "".join("%s: %s\n" % (k, report[k]) for k in REPORT_KEYS)


def _net_ids(state_root):
    """(source_id, budget_id) of the saved Kiro run state, or the pipeline's own ids when there is none, so the transport state and the pipeline state are one file."""
    st = KRS.load(KRS.check_root(state_root))
    return (st["source_id"], st["budget_id"]) if st else (NET_SOURCE_ID, NET_BUDGET_ID)


def _refuse_stopped(a, stop, now, measured_clock):
    """The saved state is a 403/429 stop: nothing is planned, requested or analysed until a human acknowledges it (kiro_backfill.acknowledge). Exit 1."""
    os.makedirs(a.out, exist_ok=True)
    final = build_report(None, None, outcome=derive_outcome(failure_code="COLLECTION_FAILED"), remaining=[ACCESS_RESTRICTED])
    write_json(os.path.join(a.out, "kiro-run.json"), {"schema_version": "adp-kiro-pipeline/v1", "package": KP.PACKAGE, "outcome": "STOPPED", "reason": ACCESS_RESTRICTED,
                                                        "stop_codes": [ACCESS_RESTRICTED], "access_stop": stop.resume, "requests_in_bundle_stage": 0, "report": final})
    with open(os.path.join(a.out, "kiro-report.txt"), "w", encoding="utf-8") as f:
        f.write(render_report(final))
    print("kiro-run refused: %s (resume_at_epoch=%s via %s). Nothing was requested." % (stop, stop.resume.get("resume_at_epoch"), stop.resume.get("source")), file=sys.stderr)
    return 1


def _net_init(a, max_requests):
    ids = _net_ids(a.state_root)
    return {"source_id": ids[0], "budget_id": ids[1], "max_requests": max_requests}


def request_scopes(state_root):
    """The measured and NOT_MEASURED request scopes of the saved Run State (NS.class_report), or all NOT_MEASURED when there is no state."""
    return NS.class_report(KRS.load(KRS.check_root(state_root)) or {})


def _persist_net(a, client, now):
    """Writes the request count and, after a 403/429, the BLOCKED_ACCESS stop into the existing Kiro run state (kiro_net_state.close_run). A fresh read, so the
    pipeline's own save of this run is kept."""
    root = KRS.check_root(a.state_root)
    st = KRS.load(root) or KRS.new_state(NET_BUDGET_ID, NET_SOURCE_ID, now)
    NS.close_run(root, st, client, now)


def plan_client(a, registry, now, opener=None, use_gh=False, gh_runner=None, gh_max_launches=None):
    """The GitHub client of `adp.cli plan --package kiro`: the same TransportClient as kiro-run (cumulative budget, Permission Gate ACQUIRE per request, pinned
    IP, response reduction, persisted 403/429 stop). Returns (client, finish). `finish()` MUST be called in a finally: it writes the request count and a
    403/429 stop into the Kiro run state (nothing is written when no request was made). Raises NS.RunStopped when the saved state is a stop (nothing is
    requested), KRS.KiroRunStateError/NT.NetError/ValueError on an unusable state root or budget."""
    if not getattr(a, "state_root", None):
        raise ValueError("--state-root is required for package kiro (the request budget and a 403/429 stop are kept there)")
    max_requests = NS.resolve_budget(a.state_root, getattr(a, "request_budget", None), DEFAULT_REQUEST_BUDGET)
    net_ids = _net_ids(a.state_root)
    root, _st, used = NS.open_run(a.state_root, net_ids[0], net_ids[1], max_requests, now)  # a saved 403/429 stop or a conflicting budget refuses here, before any request
    NS.resume_after_acknowledgement(root, now)
    scope = sorted(s["source_id"] for s in registry.sources() if s["package_id"] == KP.PACKAGE and s.get("enabled") is True)
    budget = NT.Budget(max_requests, used)
    # etags None: no conditional GET on a collection path that restores no previous result (a 304 would be NOT_MODIFIED_NO_PREVIOUS_DATA); the ETag mechanism itself is kept
    github = make_github_client(registry, scope, budget, now, gh_runner, None, max_launches=gh_max_launches) if use_gh or gh_runner else None
    client = TransportClient(registry, scope, budget, now, opener, github=github)

    def finish():
        if client.requests or client.stopped:
            _persist_net(a, client, now)
        if client.state_check_requests:  # own-repository reads, counted apart from the source requests (a measured count, never a guess)
            NS.record_class(KRS.check_root(a.state_root), NS.STATE_CHECK, client.state_check_requests, now, _net_init(a, max_requests))
    return client, finish


def _scopes_or_none(a):
    try:
        return request_scopes(a.state_root)
    except (KRS.KiroRunStateError, OSError):
        return None


def _usage_or_none(a):
    """NS.usage_report of the saved Run State with the agent launch count and credits that the caller measured (--agent-launches, --credits), else NOT_MEASURED."""
    try:
        st = KRS.load(KRS.check_root(a.state_root)) or {}
    except (KRS.KiroRunStateError, OSError):
        return None
    return NS.usage_report(st, getattr(a, "agent_launches", None), getattr(a, "credits", None))


def inventory(a, now, registry=None, opener=None, gh_runner=None):
    """`kiro-inventory`: the Kiro backfill inventory snapshot of one plan.json. The Crew CHANGELOG.md is read ONCE through the metered client (the same Run State, request
    budget, Permission Gate and 403/429 stop as `plan`), or from --changelog-file (offline). Writes kiro-backfill-inventory.json and kiro-backfill-inventory.md to
    --out-dir. Exit 0 (COMPLETE), 1 (INCOMPLETE: problems listed), 2 (refused or could not start)."""
    try:
        registry = registry or Registry.load_with_overlay(KP.PACKAGE, a.state_root, now)
        plan = read_json(a.plan)
        text, meta = None, None
        if a.changelog_file:
            with open(a.changelog_file, encoding="utf-8") as f:
                text, meta = f.read(), {"source": "FILE", "path": os.path.basename(a.changelog_file)}
        else:
            client, finish = plan_client(a, registry, now, opener=opener, use_gh=True, gh_runner=gh_runner, gh_max_launches=getattr(a, "launch_cap", None))
            try:
                ep = "repos/%s/contents/%s" % (KP_REPO, BK.CHANGELOG_PATH)
                resp = A.EndpointGuard(client, next(s for s in registry.sources(KP.PACKAGE) if ep in s["endpoints"])).get(ep)
                text, meta = BK.decode_contents(resp.body)
                meta["source"] = "GITHUB_CONTENTS_API at the default branch"
            finally:
                finish()
        with open(a.plan, "rb") as f:
            plan_sha = sha256_bytes(f.read())
        snap = BK.build_inventory(plan, plan_sha, now, text, meta, a.runs_root)
    except NS.RunStopped as e:
        return _refuse_stopped(a, e, now, False)
    except (A.AdapterError, NT.NetError, KRS.KiroRunStateError, BF.BackfillError, ValueError, OSError, KeyError, StopIteration) as e:
        print("kiro-inventory refused: %s" % str(e)[:200], file=sys.stderr)
        return 2
    os.makedirs(a.out_dir, exist_ok=True)
    write_json(os.path.join(a.out_dir, "kiro-backfill-inventory.json"), snap)
    with open(os.path.join(a.out_dir, "kiro-backfill-inventory.md"), "w", encoding="utf-8") as f:
        f.write(BK.render_report(snap))
    print("kiro-inventory status=%s candidates=%d crew_sections=%d %s" % (snap["status"], snap["counts"]["candidates"], snap["counts"]["crew_sections"], json.dumps(snap["counts"]["by_decision"], sort_keys=True)))
    return 0 if snap["status"] == "COMPLETE" else 1


def backfill_batch(a, plan):
    """(ids, hashes) of the manual backfill batch for kiro-run. Refused (KP.PipelineError) unless a human started it (--i-am-a-human-starting-a-historical-backfill) and
    this is a manual run, the batch file is valid and every batch id is still a NEW/CONTENT_UPDATE candidate of the plan with the same origin hash."""
    if not getattr(a, "human_start", False) or not getattr(a, "manual_run", False):
        raise KP.PipelineError("BACKFILL_NOT_HUMAN_STARTED", "--backfill-work-dir needs --manual-run and %s" % BF.HUMAN_START_FLAG)
    try:
        ids, hashes = BK.load_batch(a.backfill_work_dir)
    except BF.BackfillError as e:
        raise KP.PipelineError("BACKFILL_BATCH_INVALID", str(e))
    by_id = {c.get("update_id"): c for c in plan.get("candidates") or [] if isinstance(c, dict)}
    bad = [u for u in ids if (by_id.get(u) or {}).get("decision") not in ("NEW", "CONTENT_UPDATE") or origin_of(by_id[u]) != hashes[u]]
    if bad:
        raise KP.PipelineError("BACKFILL_BATCH_STALE", "not a NEW/CONTENT_UPDATE candidate of this plan with the batch hash: %s" % ", ".join(bad[:5]))
    return ids, hashes


def run(a, verify_targets, registry=None, now=None, client=None, loader=load_package, opener=None, use_gh=False, gh_runner=None, gh_max_launches=None):
    """verify_targets: the cli run-targets-verify function (Namespace -> exit code). registry, now, client (a GET-only GitHub client, default the
    `TransportClient` over `net_transport.https_opener`, created only when a bundle is really needed; `opener` replaces the network in tests) and loader (package config loader) are injected by tests.
    The real path (client None) enforces the cumulative request budget before each request, persists a 403/429 stop (with Retry-After) in the Kiro run state and
    refuses the next run until a human acknowledges it, and reports API_REQUESTS only from the requests the transport really made."""
    measured_clock = now is None  # an injected `now` is not the wall clock: the elapsed time is then not measured
    now = now or utc_now()
    started = now
    try:
        registry = registry or Registry.load_with_overlay(KP.PACKAGE, a.state_root, now)
        plan = read_json(a.plan)
        cap = LIM.cap_from_definition(read_json(a.scheduled_definition), KP.PACKAGE, KP.MAX_ANALYSES)
        KP.check_identity(plan)
        lim = plan.get("limits")
        if isinstance(lim, dict) and lim.get("effective_session_cap") not in (None, cap):
            raise KP.PipelineError("CAP_MISMATCH", "plan cap %r, definition %r" % (lim.get("effective_session_cap"), cap))
        plan = dict(plan, limits=dict(lim if isinstance(lim, dict) else {}, effective_session_cap=cap))
        batch_ids = None
        if getattr(a, "backfill_work_dir", None):  # WP10: a human-started manual backfill batch (backfill-init / backfill-run); the cap is the batch size, nothing else changes
            batch_ids, batch_hashes = backfill_batch(a, plan)
            cap = len(batch_ids)
            plan = dict(plan, limits=dict(plan["limits"], effective_session_cap=cap))
        scope = scope_source_ids(plan, registry)
        GS.validate_launch_cap(gh_max_launches)  # a bad cap is refused (exit 2) before any state or request
        max_requests = NS.resolve_budget(a.state_root, getattr(a, "request_budget", None), DEFAULT_REQUEST_BUDGET)
        net_ids = _net_ids(a.state_root)
        _root, _st, used = NS.open_run(a.state_root, net_ids[0], net_ids[1], max_requests, now)  # a saved 403/429 stop refuses here, before any plan or request
        budget = NT.Budget(max_requests, used)
        NS.resume_after_acknowledgement(_root, now)  # an acknowledged 403/429 stop lets this run start again (once)
        res = KP.prepare_run(plan, a.state_root, now, a.mode, a.open_pr_branch, registry, source_ids=scope,
                             max_analyses=BK.BATCH_MAX if batch_ids else None, only_ids=batch_ids)
    except NS.RunStopped as e:
        return _refuse_stopped(a, e, now, measured_clock)
    except (NT.NetError, KP.PipelineError, KRS.KiroRunStateError, RS.RunStateError, ValueError, OSError) as e:
        print("kiro-run refused: %s" % e, file=sys.stderr)
        return 2
    stops = list(res["stops"])
    refusals = []
    if res["analyses"]:
        refusals += permission_refusals(scope, PG.STAGE_PROCESS, registry, now)
    if res["delivery"]:
        refusals += permission_refusals(scope, PG.STAGE_PUBLISH, registry, now)  # a Draft PR is a publication step
    stop_codes = {s["code"] for s in stops}
    if refusals:
        stop_codes.add(PERMISSION_REFUSED)
        denied = {r["stage"] for r in refusals}
        if PG.STAGE_PROCESS in denied:
            res["analyses"] = []
        if PG.STAGE_PUBLISH in denied:
            res["delivery_carried_over"] = res["delivery_carried_over"] + res["delivery"]
            res["delivery"] = []
    os.makedirs(a.out, exist_ok=True)
    rc = 1 if stop_codes or res["outcome"] == "STOPPED" else 0
    if res["decision"] is not None:
        write_json(os.path.join(a.out, "kiro-run-decision.json"), res["decision"])
        write_json(os.path.join(a.out, "kiro-plan.json"), res["plan"])
    elif res["plan"] is not None:
        write_json(os.path.join(a.out, "kiro-plan.json"), res["plan"])
    prepared = {"analyze": [], "resume": []}
    requests, failure, tclient, access_stop = None, None, None, None
    if res["decision"] is not None and res["analyses"]:
        if client is None:
            # etags None: no conditional GET, see plan_client
            github = make_github_client(registry, scope, budget, now, gh_runner, None, max_launches=gh_max_launches) if use_gh or gh_runner else None
            tclient = TransportClient(registry, scope, budget, now, opener, github=github)
        counter = tclient or CountingClient(client)
        try:
            prepared = build_bundles(res["plan"], res["decision"], a.out, res["prompt_generation"], registry, now, a.state_root, counter, loader, cap, backfill=bool(batch_ids), max_input_chars=getattr(a, "max_input_chars", None))
        except RS.RunStateError as e:
            stop_codes.add(RESTORE_FAILED)
            failure, rc = "FAILED_VALIDATION", 1
            print("kiro-run: resume restore refused: %s" % e, file=sys.stderr)
        except (AG.AgenticError, A.AdapterError, IM.ManifestError, ValueError, OSError, KeyError) as e:
            stop_codes.add(BUNDLE_FAILED)
            failure, rc = "FAILED_VALIDATION" if isinstance(e, AG.AgenticError) else "FAILED_PREFLIGHT", 1
            print("kiro-run: bundle build refused: %s" % str(e)[:200], file=sys.stderr)
            if tclient is not None and tclient.budget_exhausted:
                print("kiro-run: the source request budget is exhausted (REQUEST_BUDGET_EXHAUSTED: %d of %d used); the collection was incomplete, nothing was analysed" % (budget.used, max_requests), file=sys.stderr)
        requests = counter.requests
        if tclient is not None:
            if tclient.requests or tclient.stopped:
                try:
                    _persist_net(a, tclient, now)
                except (KRS.KiroRunStateError, OSError) as e:
                    stop_codes.add("NET_STATE_NOT_SAVED")
                    failure, rc = failure or "FAILED_PREFLIGHT", 1
                    print("kiro-run: request state not saved: %s" % e, file=sys.stderr)
            if tclient.stopped:
                access_stop = dict(tclient.stopped, url=(tclient.stop_detail or {}).get("url"), retry_after=(tclient.stop_detail or {}).get("retry_after"))
                stop_codes.add(ACCESS_RESTRICTED)
                failure, rc = "COLLECTION_FAILED", 1
        if failure is None:
            ns = argparse.Namespace(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),
                                    scheduled_definition=a.scheduled_definition, analyze_dir=os.path.join(a.out, "analyze"),
                                    resume_root=os.path.join(a.out, "resume") if prepared["resume"] else None,
                                    backfill_work_dir=getattr(a, "backfill_work_dir", None), human_start=getattr(a, "human_start", False))
            if verify_targets(ns) != 0:
                stop_codes.add("TARGETS_VERIFY_FAILED")
                failure, rc = "FAILED_VALIDATION", 1
    if res["delivery"]:
        write_delivery_plan(res["delivery"], a.out)
    analysed = res["analyses"] if failure is None else []
    report = {k: v for k, v in res.items() if k not in ("decision", "plan")}
    nothing = res["outcome"] == "NO_UPDATES" or res.get("reason") == "OPEN_PR_CARRY_OVER" or (res["outcome"] == "NO_AI_ANALYSIS" and not res["delivery"])
    if "PERMISSION_REFUSED" in stop_codes:
        failure = failure or "FAILED_PREFLIGHT"
    if res["outcome"] == "STOPPED" and failure is None:
        failure = "COLLECTION_FAILED" if res.get("reason") == "INCOMPLETE_COLLECTION" else "FAILED_VALIDATION"
    if failure is None and (stop_codes - {KP.STALE}) and not nothing:  # STALE is handled by a re-plan under the current generation (new target), not a failure
        failure = "FAILED_VALIDATION"
    final = build_report(res["plan"] or plan, res["decision"], outcome=derive_outcome(failure_code=failure, nothing_to_do=nothing, incomplete=not nothing and not failure),
                         analyzed=analysed, carried=sorted(set(res["carried_over"]) | set(res["delivery_carried_over"])), started_at=started if measured_clock else None, ended_at=utc_now() if measured_clock else None,
                         remaining=sorted(stop_codes),
                         api_requests=None, credits=getattr(a, "credits", None))  # always NOT_MEASURED: the `plan` step's requests were made by another process, so this run cannot know the total (requests_total in kiro-run.json is the cumulative persisted count)
    report.update(requests_in_bundle_stage=requests, analyses=analysed, delivery=res["delivery"], permission_refusals=refusals, stop_codes=sorted(stop_codes),
                  prepared=prepared, scope_source_ids=scope, access_stop=access_stop, request_budget=max_requests,
                  requests_total=NS.total_with_source(KRS.load(KRS.check_root(a.state_root)) or {}, budget.used) if tclient is not None else None, report=final,
                  request_scopes=_scopes_or_none(a), usage_report=_usage_or_none(a))
    write_json(os.path.join(a.out, "kiro-run.json"), report)
    with open(os.path.join(a.out, "kiro-report.txt"), "w", encoding="utf-8") as f:
        f.write(render_report(final))
    print("kiro-run mode=%s outcome=%s analyses=%d delivery=%d stops=%s" % (
        res["mode"], res["outcome"], len(analysed), len(res["delivery"]), ",".join(sorted(stop_codes)) or "NONE"))
    return rc
