"""WP8-A: keeps a 403/429 stop and the cumulative request count of a NetTransport run in the EXISTING Kiro run state (kiro_run_state).

This module imports no transport module: it reads `transport.budget.used`, `transport.stopped` and `transport.stop_detail` by name, so a
NetTransport (net_transport.py) can be passed in without the Kiro modules importing it.

No new file format, ledger or receipt is added. The stop is the state's own `status = BLOCKED_ACCESS` with the same `block` record that
kiro_backfill writes (`code`, `url`, `status`, `retry_after`, `blocked_at`), and `requests_total` carries the run's request count (the sum of the measured classes).
Because the state is a file under the caller's `kiro-*` state root, the stop survives a process restart:

- `open_run` refuses (ACCESS_RESTRICTED, resume info from Retry-After) while the saved state is BLOCKED_ACCESS. Only the existing human
  acknowledgement (`kiro_backfill.acknowledge`, which also enforces the same-day and Retry-After rules) clears it. Nothing here retries.
- `open_run` returns the saved `source_acquisition` count as the starting `used` of a `net_transport.Budget(max_requests, used)`, so the source
  budget is cumulative over restarts and is checked before each request by NetTransport. `state_check` and `delivery` counts are never part of it.
  Only a legacy state with no class measured at all (written before the classes existed) starts from its unclassified `requests_total`.
- The Run budget is the SOURCE-ACQUISITION hard limit (Pilot 1: 10). It is NOT a limit on all requests: it is the most that the transport sends to the
  Kiro source repositories, and `state_check`, `delivery`, agent launches and credits are separate figures (see `usage_report`). It is stored as ONE number in the Run State (`request_budget`). It is fixed by the first process that sends a request (close_run) and cannot be
  changed by a later CLI process: a different `--request-budget` is refused (BUDGET_CONFLICT); an absent one means "the stored budget".
- Requests are counted in three classes (`requests_by_class`): `source_acquisition` (the NetTransport, measured here), `state_check` (own
  repository REST reads) and `delivery` (own repository delivery calls). A class nobody measured is the string NOT_MEASURED, never 0.
  `requests_total` is the sum of the measured classes (reporting only); the transport starts its source count from `source_acquisition` alone, so
  recorded state_check and delivery requests leave the source budget untouched. Only the transport checks the limit BEFORE a request: no source request is
  sent once it is reached. state_check and delivery counts are recorded after the fact by `record_class` and are never stopped.
- `close_run` writes the count and, when the transport stopped, the BLOCKED_ACCESS record. Call it in a `finally`.
"""
from . import kiro_run_state as RS
from .util import iso


NOT_MEASURED = "NOT_MEASURED"
SOURCE_ACQUISITION, STATE_CHECK, DELIVERY = "source_acquisition", "state_check", "delivery"
CLASSES = (SOURCE_ACQUISITION, STATE_CHECK, DELIVERY)


class RunStopped(RS.KiroRunStateError):
    """The saved state is a 403/429 stop (code ACCESS_RESTRICTED). `resume` has status, resume_at_epoch and source."""

    def __init__(self, detail, resume):
        super().__init__("ACCESS_RESTRICTED", detail)
        self.resume = resume


def _utc(now):
    from datetime import timezone
    return now if now.tzinfo else now.replace(tzinfo=timezone.utc)


def _classes(state):
    """{class: int or NOT_MEASURED} of a state. A state written before the classes existed has its whole count as an unclassified total: every class is NOT_MEASURED."""
    saved = state.get("requests_by_class")
    out = {c: NOT_MEASURED for c in CLASSES}
    if isinstance(saved, dict):
        for c in CLASSES:
            v = saved.get(c)
            if type(v) is int and v >= 0:
                out[c] = v
    return out


def class_report(state):
    """The measured and NOT_MEASURED scopes of the request count of a state (what kiro-run.json shows). `total` is a number only when every class is
    measured, else NOT_MEASURED: a partial sum is never presented as the total. `recorded_total` is the persisted requests_total (what the budget uses)."""
    cl = _classes(state or {})
    measured = [v for v in cl.values() if v != NOT_MEASURED]
    total = sum(measured) if len(measured) == len(CLASSES) else NOT_MEASURED
    return {"by_class": cl, "measured_scopes": [c for c in CLASSES if cl[c] != NOT_MEASURED],
            "not_measured_scopes": [c for c in CLASSES if cl[c] == NOT_MEASURED], "total": total,
            "recorded_total": int((state or {}).get("requests_total", 0)), "request_budget": (state or {}).get("request_budget", NOT_MEASURED)}


def usage_report(state, agent_launches=None, credits=None):
    """The separate figures of a run (kiro-run.json `usage_report`). The request budget is the source-acquisition hard limit only. `state_check` and
    `delivery` are counted apart. `agent_launches` and `credits` are measured only when the caller passes a measured value, else NOT_MEASURED (never 0,
    never an estimate). Nothing is summed into a total here: a total is `class_report(...)["total"]` and only when every class is measured."""
    cr = class_report(state)
    def num(v, kinds):  # a measured, non-negative number of the right type, else NOT_MEASURED
        return v if type(v) in kinds and v >= 0 else NOT_MEASURED
    return {"source_acquisition_hard_limit": cr["request_budget"],
            "source_acquisition_requests": cr["by_class"][SOURCE_ACQUISITION],
            "state_check_requests": cr["by_class"][STATE_CHECK],
            "delivery_requests": cr["by_class"][DELIVERY],
            "agent_launches": num(agent_launches, (int,)),
            "credits": num(credits, (int, float)),
            "limit_applies_to": SOURCE_ACQUISITION}


def etags_of(state):
    """{endpoint: ETag} saved by close_run (key `source_etags`), or {} (no state, an older state or a malformed value)."""
    v = (state or {}).get("source_etags")
    return {k: e for k, e in v.items() if isinstance(k, str) and isinstance(e, str)} if isinstance(v, dict) else {}


def resolve_budget(state_root, requested, default):
    """The Run budget a process may use: the stored one when `requested` is None, else `requested` (open_run refuses a different stored budget).
    With no stored budget the default applies."""
    st = RS.load(RS.check_root(state_root))
    stored = (st or {}).get("request_budget")
    if requested is None:
        return stored if type(stored) is int else default
    return requested


def source_used(state):
    """The source-acquisition requests already made (the starting `used` of the source budget). state_check and delivery are not included. A legacy state
    where no class is measured has only an unclassified `requests_total`, which is then all treated as source requests."""
    cl = _classes(state)
    if cl[SOURCE_ACQUISITION] != NOT_MEASURED:
        return cl[SOURCE_ACQUISITION]
    if all(v == NOT_MEASURED for v in cl.values()):
        return int(state.get("requests_total", 0))
    return 0


def total_with_source(state, source_used_now):
    """The reporting total: `source_used_now` plus the measured state_check and delivery counts of `state`."""
    cl = _classes(state)
    return source_used_now + sum(v for c, v in cl.items() if c != SOURCE_ACQUISITION and v != NOT_MEASURED)


def open_run(state_root, source_id, budget_id, max_requests, now):
    """Returns (root, state, used). `used` is the cumulative request count to pass as `Budget(max_requests, used)`. Raises RunStopped when
    the saved state is a 403/429 stop."""
    root = RS.check_root(state_root)
    now = _utc(now)
    st = RS.load(root)
    if st is None:
        st = RS.new_state(budget_id, source_id, now)
    elif st["source_id"] != source_id or st["budget_id"] != budget_id:
        raise RS.KiroRunStateError("STATE_FOREIGN", "saved state belongs to another source or budget")
    stored = st.get("request_budget")
    if stored is not None and stored != max_requests:
        raise RS.KiroRunStateError("BUDGET_CONFLICT", "the Run budget stored in the Run State is %s; a later process cannot change it to %s" % (stored, max_requests))
    st["request_budget"] = max_requests  # persisted by the first close_run or record_class (a process that sent no request writes no file)
    if st["status"] == "BLOCKED_ACCESS":
        blk = st.get("block") or {}
        raise RunStopped("saved stop HTTP %s; human acknowledgement required" % blk.get("status"),
                         {"status": blk.get("status"), "resume_at_epoch": blk.get("resume_at_epoch"), "source": blk.get("resume_source", "UNKNOWN")})
    return root, st, min(source_used(st), max_requests)


def resume_after_acknowledgement(root, now):
    """The human acknowledgement (kiro_backfill.acknowledge_block) leaves the state INTERRUPTED, which the Kiro pipeline treats as an incomplete run. When that
    state is exactly an acknowledged 403/429 stop (or a REDIRECT_OBSERVED stop acknowledged with an approval reference and a change note) that was not resumed yet, the next run moves it to IN_PROGRESS once (recorded as `resumed_at` in the
    block history), so the acknowledgement really lets kiro-run start again. Any other INTERRUPTED state is left alone. Returns True when it changed the state."""
    now = _utc(now)
    st = RS.load(root)
    if not st or st["status"] != "INTERRUPTED" or st.get("block") is not None:
        return False
    hist = st.get("block_history") or []
    last = hist[-1] if hist else None
    if not isinstance(last, dict) or not last.get("acknowledged_at") or last.get("resumed_at"):
        return False
    code = str(last.get("code", ""))
    if code == "REDIRECT_OBSERVED":  # a redirect stop is rerun only with a human approval reference and a cause-related change note
        if not (str(last.get("approval_ref") or "").strip() and str(last.get("change_note") or "").strip()):
            return False
    elif not code.startswith("HTTP_"):
        return False
    run_id = "net-run-1"
    RS.acquire_lock(root, run_id, now)
    try:
        st = RS.load(root)
        st["block_history"][-1]["resumed_at"] = iso(now)
        st["status"] = "IN_PROGRESS"
        RS.save(root, st, now)
    finally:
        RS.release_lock(root, run_id)
    return True


def close_run(root, state, transport, now):
    """Persists the cumulative request count and, after a 403/429, the stop. Takes the existing run lock for the write."""
    now = _utc(now)
    stored = state.get("request_budget")
    if stored is not None and stored != transport.budget.max_requests:
        raise RS.KiroRunStateError("BUDGET_CONFLICT", "the Run budget stored in the Run State is %s; a later process cannot change it" % stored)
    state["request_budget"] = transport.budget.max_requests
    cl = _classes(state)
    cl[SOURCE_ACQUISITION] = transport.budget.used  # budget.used started at the saved source count (open_run), so it is the source count
    state["requests_by_class"] = cl
    state["requests_total"] = sum(v for v in cl.values() if v != NOT_MEASURED)
    if transport.stopped:
        d = transport.stop_detail or {}
        state["status"] = "BLOCKED_ACCESS"
        state["block"] = {"code": transport.stopped.get("code") or "HTTP_%d" % transport.stopped["status"], "url": d.get("url"), "status": transport.stopped["status"],
                          "retry_after": d.get("retry_after"), "blocked_at": iso(now),
                          "resume_at_epoch": transport.stopped.get("resume_at_epoch"), "resume_source": transport.stopped.get("source")}
        if isinstance(d.get("redirect"), dict):
            state["block"]["redirect"] = {k: d["redirect"].get(k) for k in ("http_status", "target", "classification")}  # redacted, no headers or tokens
        if d.get("diagnostic"):
            state["block"]["diagnostic"] = d["diagnostic"]  # whitelisted headers and a short JSON message only (net_transport.safe_diagnostic)
        state["last_request"] = iso(now)
    elif state["status"] in ("PENDING", "INTERRUPTED"):
        state["status"] = "IN_PROGRESS"
    etags = getattr(transport, "etags", None)  # WP8-B: ETags of the gh client (GitHubSourceClient) for conditional GET; plain strings only, no new file
    if isinstance(etags, dict) and etags:
        state["source_etags"] = {k: v for k, v in sorted(etags.items()) if isinstance(k, str) and isinstance(v, str)}
    run_id = "net-run-1"
    RS.acquire_lock(root, run_id, now)
    try:
        RS.save(root, state, now)
    finally:
        RS.release_lock(root, run_id)
    return state


def record_class(root, request_class, count, now, init=None):
    """Adds `count` measured requests of `state_check` or `delivery` (a tool that really counted them) to the saved state and to requests_total, so the
    Run budget of later processes sees them. Only a measured int is recorded (a measured 0 is a real 0; an unmeasured class stays NOT_MEASURED because
    nobody calls this). `init` = {"source_id", "budget_id", "max_requests"} creates the state when no source request was made yet. Takes the existing
    run lock. Raises BUDGET_CONFLICT when `init` names another budget than the stored one. Returns the state."""
    if request_class not in (STATE_CHECK, DELIVERY):
        raise RS.KiroRunStateError("CLASS_INVALID", "only state_check and delivery are recorded here")
    if type(count) is not int or count < 0:
        raise RS.KiroRunStateError("COUNT_INVALID", "a measured request count is a non-negative int")
    now = _utc(now)
    run_id = "net-run-1"
    RS.acquire_lock(root, run_id, now)
    try:
        st = RS.load(root)
        if st is None:
            if not init:
                raise RS.KiroRunStateError("STATE_MISSING", "no Run State to record into")
            st = RS.new_state(init["budget_id"], init["source_id"], now)
        if init and st.get("request_budget") not in (None, init["max_requests"]):
            raise RS.KiroRunStateError("BUDGET_CONFLICT", "the Run budget stored in the Run State is %s" % st["request_budget"])
        if init:
            st["request_budget"] = init["max_requests"]
        cl = _classes(st)
        cl[request_class] = (0 if cl[request_class] == NOT_MEASURED else cl[request_class]) + count
        st["requests_by_class"] = cl
        st["requests_total"] = int(st.get("requests_total", 0)) + count
        RS.save(root, st, now)
    finally:
        RS.release_lock(root, run_id)
    return st
