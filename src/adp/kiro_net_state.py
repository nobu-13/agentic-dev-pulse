"""WP8-A: keeps a 403/429 stop and the cumulative request count of a NetTransport run in the EXISTING Kiro run state (kiro_run_state).

This module imports no transport module: it reads `transport.budget.used`, `transport.stopped` and `transport.stop_detail` by name, so a
NetTransport (net_transport.py) can be passed in without the Kiro modules importing it.

No new file format, ledger or receipt is added. The stop is the state's own `status = BLOCKED_ACCESS` with the same `block` record that
kiro_backfill writes (`code`, `url`, `status`, `retry_after`, `blocked_at`), and `requests_total` carries the run's request count.
Because the state is a file under the caller's `kiro-*` state root, the stop survives a process restart:

- `open_run` refuses (ACCESS_RESTRICTED, resume info from Retry-After) while the saved state is BLOCKED_ACCESS. Only the existing human
  acknowledgement (`kiro_backfill.acknowledge`, which also enforces the same-day and Retry-After rules) clears it. Nothing here retries.
- `open_run` returns the saved `requests_total` as the starting `used` of a `net_transport.Budget(max_requests, used)`, so the budget is
  cumulative over restarts and is checked before each request by NetTransport.
- `close_run` writes the count and, when the transport stopped, the BLOCKED_ACCESS record. Call it in a `finally`.
"""
from . import kiro_run_state as RS
from .util import iso


class RunStopped(RS.KiroRunStateError):
    """The saved state is a 403/429 stop (code ACCESS_RESTRICTED). `resume` has status, resume_at_epoch and source."""

    def __init__(self, detail, resume):
        super().__init__("ACCESS_RESTRICTED", detail)
        self.resume = resume


def _utc(now):
    from datetime import timezone
    return now if now.tzinfo else now.replace(tzinfo=timezone.utc)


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
    if st["status"] == "BLOCKED_ACCESS":
        blk = st.get("block") or {}
        raise RunStopped("saved stop HTTP %s; human acknowledgement required" % blk.get("status"),
                         {"status": blk.get("status"), "resume_at_epoch": blk.get("resume_at_epoch"), "source": blk.get("resume_source", "UNKNOWN")})
    return root, st, min(int(st.get("requests_total", 0)), max_requests)


def resume_after_acknowledgement(root, now):
    """The human acknowledgement (kiro_backfill.acknowledge_block) leaves the state INTERRUPTED, which the Kiro pipeline treats as an incomplete run. When that
    state is exactly an acknowledged 403/429 stop that was not resumed yet, the next run moves it to IN_PROGRESS once (recorded as `resumed_at` in the
    block history), so the acknowledgement really lets kiro-run start again. Any other INTERRUPTED state is left alone. Returns True when it changed the state."""
    now = _utc(now)
    st = RS.load(root)
    if not st or st["status"] != "INTERRUPTED" or st.get("block") is not None:
        return False
    hist = st.get("block_history") or []
    last = hist[-1] if hist else None
    if not isinstance(last, dict) or not str(last.get("code", "")).startswith("HTTP_") or not last.get("acknowledged_at") or last.get("resumed_at"):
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
    state["requests_total"] = transport.budget.used
    if transport.stopped:
        d = transport.stop_detail or {}
        state["status"] = "BLOCKED_ACCESS"
        state["block"] = {"code": "HTTP_%d" % transport.stopped["status"], "url": d.get("url"), "status": transport.stopped["status"],
                          "retry_after": d.get("retry_after"), "blocked_at": iso(now),
                          "resume_at_epoch": transport.stopped.get("resume_at_epoch"), "resume_source": transport.stopped.get("source")}
        state["last_request"] = iso(now)
    elif state["status"] in ("PENDING", "INTERRUPTED"):
        state["status"] = "IN_PROGRESS"
    run_id = "net-run-1"
    RS.acquire_lock(root, run_id, now)
    try:
        RS.save(root, state, now)
    finally:
        RS.release_lock(root, run_id)
    return state
