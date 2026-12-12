"""Phase 2 WP6 Kiro Backfill execution mechanism (machinery only; it is never run against a real source here).

Design: docs/design/phase-2/wp6/design.md. Every request passes the WP2 ACQUIRE gate first. The transport is injected,
must be marked `simulated = True`, and there is no default transport and no network import in this module.
HTTP 403 and 429 stop the whole backfill without a retry. State is Kiro specific (kiro_run_state) and is separate from
the AI-DLC run state. No model call exists here: `analyze` is an injected callable that is skipped when nothing is new.
"""
import re
import time
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from . import kiro_run_state as RS
from .adapters import AdapterError
from .kiro_dedupe import entry_key
from .kiro_feed import acquire, endpoints_of, parse_feed
from .util import iso, sha256_bytes

BUDGET_FIELDS = ("budget_id", "source_id", "pages", "max_requests_total", "max_requests_per_session", "max_pages",
                 "batch_size", "max_sessions", "min_delay_seconds", "max_retries", "max_analysis_per_session",
                 "approver", "approved_on", "expires_on", "terms_ref")
_INT_FIELDS = ("max_requests_total", "max_requests_per_session", "max_pages", "batch_size", "max_sessions",
               "min_delay_seconds", "max_retries", "max_analysis_per_session")
# Hard ceilings and floors, applied in addition to the approved values. Phase 2 safety limits, not a legal or contractual figure.
BUDGET_LIMITS = {"max_requests_total": (1, 1000), "max_requests_per_session": (1, 100), "max_pages": (1, 100), "batch_size": (1, 50),
                 "max_sessions": (1, 100), "min_delay_seconds": (1, 3600), "max_retries": (0, 5), "max_analysis_per_session": (0, 100)}
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_BLOCKING = ("BLOCKED_ACCESS", "FAILED")
_FAR_FUTURE = datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
RETRYABLE_STATUS = frozenset({500, 502, 503, 504})


class BackfillError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


class Interrupted(Exception):
    """Simulated interruption raised by a test transport (a KeyboardInterrupt is handled the same way)."""


@dataclass
class Response:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)


def validate_budget(b):
    if not isinstance(b, dict):
        raise BackfillError("BUDGET_INVALID", "not an object")
    extra = sorted(set(b) - set(BUDGET_FIELDS))
    missing = [k for k in BUDGET_FIELDS if k not in b]
    if extra or missing:
        raise BackfillError("BUDGET_INVALID", "unknown %s missing %s" % (extra, missing))
    for k in _INT_FIELDS:
        if not isinstance(b[k], int) or isinstance(b[k], bool) or b[k] < 0:
            raise BackfillError("BUDGET_INVALID", k)
    for k in ("max_requests_total", "max_requests_per_session", "max_pages", "batch_size", "max_sessions"):
        if b[k] < 1:
            raise BackfillError("BUDGET_INVALID", k)
    for k, (lo, hi) in BUDGET_LIMITS.items():
        if not lo <= b[k] <= hi:
            raise BackfillError("BUDGET_INVALID", "%s must be between %d and %d" % (k, lo, hi))
    for k in ("budget_id", "source_id", "approver", "terms_ref"):
        if not isinstance(b[k], str) or not b[k].strip():
            raise BackfillError("BUDGET_INVALID", k)
    for k in ("approved_on", "expires_on"):
        if not isinstance(b[k], str) or not _DATE_RE.match(b[k]):
            raise BackfillError("BUDGET_INVALID", k)
    try:
        approved, expires = date.fromisoformat(b["approved_on"]), date.fromisoformat(b["expires_on"])
    except ValueError:
        raise BackfillError("BUDGET_INVALID", "approved_on or expires_on is not a calendar date")
    if approved > expires:
        raise BackfillError("BUDGET_INVALID", "approved_on is after expires_on")
    pages = b["pages"]
    if (not isinstance(pages, list) or not pages or len(set(pages)) != len(pages)
            or not all(isinstance(p, str) and p.startswith("https://") for p in pages)):
        raise BackfillError("BUDGET_INVALID", "pages")
    if len(pages) > b["max_pages"]:
        raise BackfillError("BUDGET_INVALID", "pages exceed max_pages")
    return b


def _utc(dt):
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _stop(state, status, code, detail=None):
    state["status"] = status
    state["block"] = dict(detail or {}, code=code)
    return code


def _result(state, root, new_keys, analyze, budget, code, now):
    """Analysis input is the persisted `pending_analysis` list, so keys that were capped, belonged to a stopped session,
    or met a failing `analyze` are offered again. A key leaves the list only after `analyze` returned for it."""
    pages = state["pages"]
    done = sum(1 for p in pages.values() if p["status"] == "DONE")
    owed = list(state["pending_analysis"])
    called, error = False, None
    if code is None and not new_keys and not owed and state["status"] in ("BATCH_DONE", "COMPLETE"):
        outcome, ai = "NO_UPDATES", "SKIPPED"
    elif owed:
        take = owed[:budget["max_analysis_per_session"]]
        outcome, ai = "UPDATES_FOUND", "NOT_REQUESTED"
        if take and analyze is not None and state["status"] in ("BATCH_DONE", "COMPLETE"):
            try:
                analyze(list(take))
            except Exception as e:  # the keys stay pending in the saved state and are offered again
                ai, error = "FAILED", type(e).__name__
            else:
                called, ai = True, "REQUESTED"
                state["pending_analysis"] = [k for k in owed if k not in set(take)]
                RS.save(root, state, now)
    else:
        outcome, ai = "STOPPED", "SKIPPED"
    return {"status": state["status"], "stop_code": code, "state_root": root, "requests_session": state["requests_session"],
            "requests_total": state["requests_total"], "pages_done": done, "pages_total": len(budget["pages"]),
            "new_entry_keys": list(new_keys), "pending_analysis": list(state["pending_analysis"]), "outcome": outcome,
            "ai_analysis": ai, "analyze_called": called, "analyze_error": error, "completeness": "NOT_ASSERTED"}


def _retry_after_until(block):
    """Earliest time a blocked access may be acknowledged according to Retry-After, or None when absent or not a delay at all
    (then only the same-UTC-day rule applies and a human reads the header). A numeric or date value that is too large to represent
    is not "no constraint": it returns _FAR_FUTURE, so acknowledgement is refused (fail closed)."""
    raw, at = block.get("retry_after"), block.get("blocked_at")
    if raw is None or not at:
        return None
    start = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    raw = str(raw).strip()
    numeric = raw.isascii() and raw.isdigit()
    try:
        if numeric:
            return start + timedelta(seconds=int(raw))
        return _utc(parsedate_to_datetime(raw))
    except OverflowError:
        return _FAR_FUTURE
    except (TypeError, ValueError):
        return _FAR_FUTURE if numeric else None  # an ASCII digit string that int() or datetime cannot hold is huge, not garbage


def acknowledge_block(state_root, approver, now, run_id="kiro-ack-1"):
    """Human decision that lets a backfill stopped by 403, 429 or a failure start again. The record stays in the state.
    For 403 and 429 it is refused on the UTC day of the block and before a parsable Retry-After has passed."""
    root = RS.check_root(state_root)
    if not isinstance(approver, str) or not approver.strip():
        raise BackfillError("APPROVER_REQUIRED")
    RS.acquire_lock(root, run_id, _utc(now))
    try:
        st = RS.load(root)
        if st is None or st["status"] not in _BLOCKING:
            raise BackfillError("NOT_BLOCKED")
        blk = st["block"] or {}
        if st["status"] == "BLOCKED_ACCESS":  # runbook rule: no rerun the same day, and not before Retry-After
            at = blk.get("blocked_at") or st.get("last_request")
            if at and at[:10] >= _utc(now).strftime("%Y-%m-%d"):
                raise BackfillError("ACK_TOO_EARLY", "same UTC day as the block")
            until = _retry_after_until(blk)
            if until is not None and _utc(now) < until:
                raise BackfillError("ACK_TOO_EARLY", "Retry-After until %s" % iso(until))
        st.setdefault("block_history", []).append(dict(st["block"] or {}, acknowledged_by=approver, acknowledged_at=iso(_utc(now))))
        st["block"], st["status"], st["in_flight"] = None, "INTERRUPTED", None
        RS.save(root, st, _utc(now))
        return st
    finally:
        RS.release_lock(root, run_id)


def run_backfill(state_root, budget, registry, transport, now, run_id="kiro-run-1", parse=None, analyze=None,
                 clock=None, sleep=None):
    """One session: at most batch_size pages. Returns a result dict; refusals before any state change raise."""
    validate_budget(budget)
    root = RS.check_root(state_root)
    if getattr(transport, "simulated", False) is not True:
        raise BackfillError("TRANSPORT_NOT_SIMULATED", "only an injected simulated transport is accepted in Phase 2")
    clock = clock or (lambda: now)
    sleep = sleep or time.sleep
    parse = parse or (lambda body, source_id, url: parse_feed(body, source_id, base_url=url))
    RS.acquire_lock(root, run_id, _utc(clock()))
    try:
        return _session(root, budget, registry, transport, clock, sleep, parse, analyze)
    finally:
        RS.release_lock(root, run_id)


def _session(root, budget, registry, transport, clock, sleep, parse, analyze):
    sid, bid = budget["source_id"], budget["budget_id"]
    st = RS.load(root) or RS.new_state(bid, sid, _utc(clock()))
    if st["budget_id"] != bid or st["source_id"] != sid:
        raise BackfillError("STATE_BUDGET_MISMATCH")
    if st["status"] in _BLOCKING:
        raise BackfillError("HUMAN_DECISION_REQUIRED", st["status"])
    if st["status"] == "COMPLETE":
        return _result(st, root, [], analyze, budget, None, _utc(clock()))  # idempotent: nothing is requested again
    today = _utc(clock()).strftime("%Y-%m-%d")
    if today < budget["approved_on"]:
        raise BackfillError("BUDGET_NOT_YET_APPROVED", budget["approved_on"])
    if today > budget["expires_on"]:
        return _finish(root, st, budget, clock, [], analyze, _stop(st, "BUDGET_EXHAUSTED", "BUDGET_EXPIRED"))
    if st["sessions"] >= budget["max_sessions"]:
        return _finish(root, st, budget, clock, [], analyze, _stop(st, "BUDGET_EXHAUSTED", "MAX_SESSIONS"))
    st["sessions"] += 1
    st["requests_session"], st["status"], st["block"] = 0, "IN_PROGRESS", None
    RS.save(root, st, _utc(clock()))
    new_keys, code, processed = [], None, 0
    for url in budget["pages"]:
        if st["pages"].get(url, {}).get("status") == "DONE":
            continue
        if processed >= budget["batch_size"]:
            break
        try:
            code = _fetch_page(root, st, budget, url, registry, transport, clock, sleep, parse, new_keys)
        except KeyboardInterrupt:  # state is saved with the page in flight, the lock is released by the caller, Ctrl-C goes on
            RS.save(root, st, _utc(clock()))
            raise
        if code == "INTERRUPTED":
            return _finish(root, st, budget, clock, new_keys, analyze, code)
        if code:
            break
        processed += 1
    if code is None:
        left = [u for u in budget["pages"] if st["pages"].get(u, {}).get("status") != "DONE"]
        st["status"] = "BATCH_DONE" if left else "COMPLETE"
    return _finish(root, st, budget, clock, new_keys, analyze, code)


def _finish(root, st, budget, clock, new_keys, analyze, code):
    st["in_flight"] = st["in_flight"] if code == "INTERRUPTED" else None
    RS.save(root, st, _utc(clock()))
    return _result(st, root, new_keys, analyze, budget, code, _utc(clock()))


def _fetch_page(root, st, budget, url, registry, transport, clock, sleep, parse, new_keys):
    sid = budget["source_id"]
    attempts = 0
    while True:
        now = _utc(clock())
        if st["requests_total"] >= budget["max_requests_total"]:
            return _stop(st, "BUDGET_EXHAUSTED", "REQUEST_LIMIT_TOTAL")
        if st["requests_session"] >= budget["max_requests_per_session"]:
            return _stop(st, "BUDGET_EXHAUSTED", "REQUEST_LIMIT_SESSION")
        try:
            acquire(sid, registry, now)  # the ACQUIRE gate, once per request, before anything else about the source is read
        except AdapterError as e:
            return _stop(st, "BLOCKED_GATE", e.message_code or e.kind, {"url": url})
        if url not in endpoints_of(sid, registry, now):
            return _stop(st, "FAILED", "URL_NOT_IN_REGISTRY", {"url": url})
        if st["last_request"]:
            waited = (now - datetime.strptime(st["last_request"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)).total_seconds()
            if waited < budget["min_delay_seconds"]:
                sleep(budget["min_delay_seconds"] - waited)
        st["in_flight"], st["last_request"] = url, iso(now)
        st["requests_total"] += 1
        st["requests_session"] += 1
        RS.save(root, st, now)  # the intent is recorded before the request
        attempts += 1
        try:
            resp = transport(url)
        except Interrupted:
            st["status"] = "INTERRUPTED"
            return "INTERRUPTED"
        except KeyboardInterrupt:
            st["status"] = "INTERRUPTED"
            raise
        except TimeoutError:
            if attempts <= budget["max_retries"]:
                continue
            return _stop(st, "FAILED", "TIMEOUT", {"url": url, "attempts": attempts})
        except Exception as e:  # a transport fault is a stop, never a silent skip
            return _stop(st, "FAILED", "TRANSPORT_ERROR", {"url": url, "error": type(e).__name__})
        status = getattr(resp, "status", None)
        if status in (403, 429):
            hdr = {str(k).lower(): v for k, v in (getattr(resp, "headers", None) or {}).items()}
            return _stop(st, "BLOCKED_ACCESS", "HTTP_%d" % status, {"url": url, "status": status, "retry_after": hdr.get("retry-after"), "blocked_at": iso(now)})
        if status in RETRYABLE_STATUS:
            if attempts <= budget["max_retries"]:
                continue
            return _stop(st, "FAILED", "HTTP_%d" % status, {"url": url, "attempts": attempts})
        if status != 200:
            return _stop(st, "FAILED", "HTTP_%s" % status, {"url": url})
        return _accept(st, root, url, resp, sid, parse, new_keys, now)


def _accept(st, root, url, resp, sid, parse, new_keys, now):
    body = resp.body if isinstance(resp.body, bytes) else str(resp.body).encode("utf-8")
    try:
        entries = parse(body, sid, url)
    except Exception as e:
        return _stop(st, "FAILED", "PARSE_ERROR", {"url": url, "error": getattr(e, "kind", type(e).__name__)})
    keys, found = [], {}
    for e in entries:
        k = entry_key(e)
        if k in found and found[k] != e.content_sha256:
            return _stop(st, "FAILED", "HASH_MISMATCH", {"url": url, "key": k})
        found[k] = e.content_sha256
    for k, h in found.items():
        if k in st["seen"] and st["seen"][k] != h:
            return _stop(st, "FAILED", "HASH_MISMATCH", {"url": url, "key": k})
    for k, h in found.items():
        keys.append(k)
        if k not in st["seen"]:
            new_keys.append(k)
            st["seen"][k] = h
            st["pending_analysis"].append(k)
    st["pages"][url] = {"status": "DONE", "body_sha256": sha256_bytes(body), "entry_keys": sorted(keys),
                        "idempotency_key": RS.idempotency_key(sid, url, st["budget_id"])}
    st["in_flight"] = None
    RS.save(root, st, now)  # checkpoint before the next request
    return None
