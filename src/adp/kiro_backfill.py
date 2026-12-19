"""Phase 2 WP6 Kiro Backfill execution mechanism (machinery only; it is never run against a real source here).

Design: docs/design/phase-2/wp6/design.md. Every request passes the WP2 ACQUIRE gate first. The transport is injected,
must be accepted by kiro_transport.require_synthetic (an issued synthetic_transport; checked at session start and again right
before each request), and there is no default transport and no network import in this module.
HTTP 403 and 429 stop the whole backfill without a retry. State is Kiro specific (kiro_run_state) and is separate from
the AI-DLC run state. No model call exists here: `analyze` is an injected callable that is skipped when nothing is new.
WP7.1-D: a session needs a verified approval record (kiro_approval) bound to the exact budget, and Retry-After is parsed
per RFC 9110 with invalid values failing closed (parse_retry_after).
"""
import re
import time
from collections import namedtuple
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone

from . import kiro_approval as AP
from . import kiro_run_state as RS
from . import kiro_transport as KT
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
                done_map = state.setdefault("analysed", {})
                for k in take:  # the content hash that was analysed; check_consistency compares it with `seen`
                    done_map[k] = state["seen"].get(k)
                RS.save(root, state, now)
    else:
        outcome, ai = "STOPPED", "SKIPPED"
    return {"status": state["status"], "stop_code": code, "state_root": root, "requests_session": state["requests_session"],
            "requests_total": state["requests_total"], "pages_done": done, "pages_total": len(budget["pages"]),
            "new_entry_keys": list(new_keys), "pending_analysis": list(state["pending_analysis"]), "outcome": outcome,
            "ai_analysis": ai, "analyze_called": called, "analyze_error": error, "completeness": "NOT_ASSERTED"}


RetryAfter = namedtuple("RetryAfter", "kind until")
RETRY_AFTER_KINDS = ("ABSENT", "DELAY_SECONDS", "IMF_FIXDATE", "RFC850_DATE", "ASCTIME_DATE", "INVALID")
_DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_LONG_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_TIME = r"([0-9]{2}):([0-9]{2}):([0-9]{2})"
_MON = "(%s)" % "|".join(_MONTHS)
_IMF_RE = re.compile(r"(%s), ([0-9]{2}) %s ([0-9]{4}) %s GMT" % ("|".join(_DAYS), _MON, _TIME))
_RFC850_RE = re.compile(r"(%s), ([0-9]{2})-%s-([0-9]{2}) %s GMT" % ("|".join(_LONG_DAYS), _MON, _TIME))
_ASCTIME_RE = re.compile(r"(%s) %s ([0-9 ][0-9]) %s ([0-9]{4})" % ("|".join(_DAYS), _MON, _TIME))
_MAX_DELAY_DIGITS = 11  # more than about 3000 years of seconds is treated as far future without converting the string


def _http_date(weekday, day, month, year, hh, mm, ss):
    """A calendar-valid UTC datetime whose weekday matches, else None. Second 60 (leap second) counts as the next second."""
    try:
        h, m, s = int(hh), int(mm), int(ss)
        if h > 23 or m > 59 or s > 60:
            return None
        dt = datetime(int(year), _MONTHS.index(month) + 1, int(day), h, m, min(s, 59), tzinfo=timezone.utc)
    except ValueError:
        return None
    if dt.weekday() != weekday:
        return None
    return dt + timedelta(seconds=1) if s == 60 else dt


def parse_retry_after(raw, reference):
    """Parse a Retry-After value per RFC 9110 section 10.2.3 relative to `reference` (the time of the blocked response).

    Returns RetryAfter(kind, until). `until` is the earliest time a retry is allowed, or None only when the header is absent.
    - delay-seconds: 1*DIGIT, ASCII digits only. More than _MAX_DELAY_DIGITS digits, or a value that overflows, is far future.
    - HTTP-date: IMF-fixdate (case sensitive, GMT, weekday must match the date). The two obsolete forms that RFC 9110 section
      5.6.7 requires recipients to accept are accepted too: RFC 850 (two digit year; a year more than 50 years after the
      reference year is taken as the previous century) and asctime. A date in the past gives an `until` before the reference,
      which means the Retry-After constraint is already satisfied.
    - Only leading and trailing SP and HTAB (OWS) are trimmed. Anything else (empty, signs, decimals, non ASCII digits, other
      whitespace, unknown text, a non string value) is INVALID and gives _FAR_FUTURE: fail closed, never "no constraint".
    """
    if raw is None:
        return RetryAfter("ABSENT", None)
    if not isinstance(raw, str) or not isinstance(reference, datetime):
        return RetryAfter("INVALID", _FAR_FUTURE)
    ref = _utc(reference)
    v = raw.strip(" \t")
    if v and v.isascii() and v.isdigit():
        if len(v.lstrip("0")) > _MAX_DELAY_DIGITS:
            return RetryAfter("DELAY_SECONDS", _FAR_FUTURE)
        try:
            return RetryAfter("DELAY_SECONDS", ref + timedelta(seconds=int(v)))
        except OverflowError:
            return RetryAfter("DELAY_SECONDS", _FAR_FUTURE)
    m = _IMF_RE.fullmatch(v)
    if m:
        dt = _http_date(_DAYS.index(m.group(1)), m.group(2), m.group(3), m.group(4), *m.group(5, 6, 7))
        return RetryAfter("IMF_FIXDATE", dt) if dt else RetryAfter("INVALID", _FAR_FUTURE)
    m = _RFC850_RE.fullmatch(v)
    if m:
        yy = int(m.group(4))
        year = ref.year - ref.year % 100 + yy
        if year > ref.year + 50:
            year -= 100
        dt = _http_date(_LONG_DAYS.index(m.group(1)), m.group(2), m.group(3), year, *m.group(5, 6, 7))
        return RetryAfter("RFC850_DATE", dt) if dt else RetryAfter("INVALID", _FAR_FUTURE)
    m = _ASCTIME_RE.fullmatch(v)
    if m:
        dt = _http_date(_DAYS.index(m.group(1)), m.group(3).strip(), m.group(2), m.group(7), *m.group(4, 5, 6))
        return RetryAfter("ASCTIME_DATE", dt) if dt else RetryAfter("INVALID", _FAR_FUTURE)
    return RetryAfter("INVALID", _FAR_FUTURE)


def _retry_after_until(block):
    """Earliest time a blocked access may be acknowledged according to Retry-After, or None when the header was absent (then
    only the same-UTC-day rule applies). A present but invalid or huge value returns _FAR_FUTURE (acknowledgement refused).
    A present value without a usable block time also fails closed."""
    raw, at = block.get("retry_after"), block.get("blocked_at")
    if raw is None:
        return None
    try:
        start = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError):
        return _FAR_FUTURE
    return parse_retry_after(raw, start).until


def acknowledge_block(state_root, approver, now, run_id="kiro-ack-1", approval_ref=None, change_note=None):
    """Human decision that lets a backfill stopped by 403, 429 or a failure start again. The record stays in the state.
    For 403 and 429 it is refused on the UTC day of the block and before Retry-After has passed (parse_retry_after). A present
    Retry-After that is not a valid delay is far future, so the acknowledgement is refused (see the runbook for the human path).
    A REDIRECT_OBSERVED stop additionally needs `approval_ref` (human approval reference) and `change_note` (what changed that relates to the cause); both are
    recorded in the block history. They are ignored for other stops."""
    root = RS.check_root(state_root)
    if not isinstance(approver, str) or not approver.strip():
        raise BackfillError("APPROVER_REQUIRED")
    RS.acquire_lock(root, run_id, _utc(now))
    try:
        st = RS.load(root)
        if st is None or st["status"] not in _BLOCKING:
            raise BackfillError("NOT_BLOCKED")
        blk = st["block"] or {}
        extra = {}
        if blk.get("code") == "REDIRECT_OBSERVED":
            ref, note = (approval_ref or "").strip() if isinstance(approval_ref, str) else "", (change_note or "").strip() if isinstance(change_note, str) else ""
            if not ref:
                raise BackfillError("APPROVAL_REF_REQUIRED", "a redirect stop needs a human approval reference")
            if not note:
                raise BackfillError("CHANGE_NOTE_REQUIRED", "a redirect stop needs a note on the cause-related change")
            extra = {"approval_ref": ref[:200], "change_note": note[:500]}
        if st["status"] == "BLOCKED_ACCESS":  # runbook rule: no rerun the same day, and not before Retry-After
            at = blk.get("blocked_at") or st.get("last_request")
            if at and at[:10] >= _utc(now).strftime("%Y-%m-%d"):
                raise BackfillError("ACK_TOO_EARLY", "same UTC day as the block")
            until = _retry_after_until(blk)
            if until is not None and _utc(now) < until:
                if until == _FAR_FUTURE:
                    raise BackfillError("ACK_TOO_EARLY", "Retry-After invalid, huge or without block time (fail closed)")
                raise BackfillError("ACK_TOO_EARLY", "Retry-After until %s" % iso(until))
        st.setdefault("block_history", []).append(dict(st["block"] or {}, acknowledged_by=approver, acknowledged_at=iso(_utc(now)), **extra))
        st["block"], st["status"], st["in_flight"] = None, "INTERRUPTED", None
        RS.save(root, st, _utc(now))
        return st
    finally:
        RS.release_lock(root, run_id)


def verify_approval(budget, approval, registry, now):
    """kiro_approval.verify_budget_approval with its code re-raised as a BackfillError. `approval` is a record (dict), a path
    to a JSON record, or None (APPROVAL_MISSING)."""
    try:
        if approval is not None and not isinstance(approval, dict):
            approval = AP.load_approval(approval)
        return AP.verify_budget_approval(budget, approval, registry, _utc(now))
    except AP.ApprovalError as e:
        raise BackfillError(e.code, e.detail)


def run_backfill(state_root, budget, registry, transport, now, run_id="kiro-run-1", parse=None, analyze=None,
                 clock=None, sleep=None, approval=None):
    """One session: at most batch_size pages. Returns a result dict; refusals before any state change raise.

    `approval` (adp-kiro-backfill-approval/v1 record or its path) is required: it is verified against this exact budget, the
    registry evidence and the ACQUIRE gate before the lock is taken and before any request (APPROVAL_* codes)."""
    validate_budget(budget)
    root = RS.check_root(state_root)
    try:
        KT.require_synthetic(transport)  # identity check of an issued synthetic transport, not an attribute
    except KT.TransportError as e:
        raise BackfillError("TRANSPORT_NOT_SIMULATED", e.code)
    clock = clock or (lambda: now)
    sleep = sleep or time.sleep
    parse = parse or (lambda body, source_id, url: parse_feed(body, source_id, base_url=url))
    verified = verify_approval(budget, approval, registry, clock())
    RS.acquire_lock(root, run_id, _utc(clock()))
    try:
        return _session(root, budget, registry, transport, clock, sleep, parse, analyze, verified)
    finally:
        RS.release_lock(root, run_id)


def _session(root, budget, registry, transport, clock, sleep, parse, analyze, verified):
    sid, bid = budget["source_id"], budget["budget_id"]
    st = RS.load(root) or RS.new_state(bid, sid, _utc(clock()))
    if st["budget_id"] != bid or st["source_id"] != sid:
        raise BackfillError("STATE_BUDGET_MISMATCH")
    st["approval"] = {k: verified[k] for k in ("approval_id", "budget_digest", "verified_at")}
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
        try:
            KT.require_synthetic(transport)  # again right before the request; a refusal is a recorded stop, not a silent skip
        except KT.TransportError as e:
            return _stop(st, "FAILED", "TRANSPORT_NOT_SIMULATED", {"url": url, "error": e.code})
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
