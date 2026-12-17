"""Phase 2 WP6 Kiro run state: checkpoint, resume, idempotency and duplicate run prevention.

This module is separate from the AI-DLC run state (run_state.py, backfill.py, scheduled.py), which it does not import.
It writes only two files below a caller supplied Kiro state root: kiro-run-state.json and kiro-run.lock.
Synthetic use only in Phase 2; nothing here performs I/O other than local files.
"""
import hashlib
import json
import os
import re
import tempfile
from collections import namedtuple
from datetime import timedelta

from .util import canonical_json, iso, parse_iso

SCHEMA = "adp-kiro-run-state/v1"
PACKAGE = "kiro"
STATE_FILE = "kiro-run-state.json"
LOCK_FILE = "kiro-run.lock"
ROOT_PREFIX = "kiro-"
FORBIDDEN_ROOTS = ("data", "docs/evidence/phase-0", "docs/evidence/phase-1")
FOREIGN_STATE_NAMES = ("state.json", "backfill-state.json")
STATUSES = ("PENDING", "IN_PROGRESS", "BATCH_DONE", "COMPLETE", "INTERRUPTED", "BLOCKED_ACCESS", "BLOCKED_GATE",
            "BUDGET_EXHAUSTED", "FAILED")
LOCK_TTL_SECONDS = 6 * 3600
_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")


class KiroRunStateError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def check_root(state_root, repo_root=None):
    """The root must be a directory named kiro-*, outside data/ and the frozen evidence trees."""
    if not isinstance(state_root, (str, os.PathLike)) or not str(state_root):
        raise KiroRunStateError("STATE_ROOT_INVALID")
    real = os.path.realpath(os.fspath(state_root))
    if not os.path.basename(real).startswith(ROOT_PREFIX):
        raise KiroRunStateError("STATE_ROOT_NOT_KIRO", "last path component must start with kiro-")
    if repo_root is None:
        repo_root = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    for foreign in FOREIGN_STATE_NAMES:  # an AI-DLC state tree is never a Kiro state root
        if os.path.exists(os.path.join(real, foreign)):
            raise KiroRunStateError("STATE_ROOT_FOREIGN", foreign)
    for bad in FORBIDDEN_ROOTS:
        base = os.path.realpath(os.path.join(repo_root, bad))
        if real == base or real.startswith(base + os.sep):
            raise KiroRunStateError("STATE_ROOT_FORBIDDEN", bad)
    return real


def idempotency_key(source_id, url, budget_id):
    return hashlib.sha256(canonical_json([PACKAGE, source_id, url, budget_id]).encode("utf-8")).hexdigest()


def new_state(budget_id, source_id, now):
    return {"schema": SCHEMA, "package": PACKAGE, "budget_id": budget_id, "source_id": source_id, "status": "PENDING",
            "created": iso(now), "updated": iso(now), "sessions": 0, "requests_total": 0, "requests_session": 0,
            "pages": {}, "in_flight": None, "seen": {}, "pending_analysis": [], "block": None, "last_request": None}


def _digest(state):
    body = {k: v for k, v in state.items() if k != "state_sha256"}
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest()


def _write_atomic(path, data):
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(data)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def save(root, state, now):
    if state.get("status") not in STATUSES:
        raise KiroRunStateError("STATE_INVALID", "status")
    state["updated"] = iso(now)
    state["state_sha256"] = _digest(state)
    os.makedirs(root, exist_ok=True)
    _write_atomic(os.path.join(root, STATE_FILE), json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def load(root):
    """The saved state, or None when there is none. A damaged file is an error, never a fresh start."""
    path = os.path.join(root, STATE_FILE)
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        raise KiroRunStateError("STATE_CORRUPT", "unreadable")
    if not isinstance(st, dict) or st.get("schema") != SCHEMA or st.get("package") != PACKAGE:
        raise KiroRunStateError("STATE_CORRUPT", "schema or package")
    if st.get("status") not in STATUSES or st.get("state_sha256") != _digest(st):
        raise KiroRunStateError("STATE_CORRUPT", "digest or status")
    for k in ("pages", "seen"):
        if not isinstance(st.get(k), dict):
            raise KiroRunStateError("STATE_CORRUPT", k)
    pend = st.get("pending_analysis", [])  # absent in states written before the review fix
    if not isinstance(pend, list) or not all(isinstance(k, str) for k in pend):
        raise KiroRunStateError("STATE_CORRUPT", "pending_analysis")
    st.setdefault("pending_analysis", [])
    done = st.get("analysed", {})  # absent in states written before WP7.1-D
    if not isinstance(done, dict) or not all(isinstance(k, str) and (v is None or isinstance(v, str)) for k, v in done.items()):
        raise KiroRunStateError("STATE_CORRUPT", "analysed")
    rb = st.get("request_budget")  # absent in states written before the single Run budget
    if rb is not None and (type(rb) is not int or rb < 0):
        raise KiroRunStateError("STATE_CORRUPT", "request_budget")
    rc = st.get("requests_by_class")  # absent in states written before the request classes
    if rc is not None and (not isinstance(rc, dict) or not all(k in ("source_acquisition", "state_check", "delivery") and (v == "NOT_MEASURED" or (type(v) is int and v >= 0))
                                                                for k, v in rc.items())):
        raise KiroRunStateError("STATE_CORRUPT", "requests_by_class")
    return st


def acquire_lock(root, run_id, now, ttl_seconds=LOCK_TTL_SECONDS):
    """Exclusive create. A second run is DUPLICATE_RUN; a lock older than the TTL is STALE_LOCK and also refuses."""
    if not isinstance(run_id, str) or not _ID_RE.match(run_id):
        raise KiroRunStateError("RUN_ID_INVALID")
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, LOCK_FILE)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        try:
            with open(path, encoding="utf-8") as f:
                held = json.load(f)
            age = now - parse_iso(held["acquired"])
            stale = age > timedelta(seconds=ttl_seconds)
        except (OSError, ValueError, KeyError, TypeError):
            stale = True
        raise KiroRunStateError("STALE_LOCK" if stale else "DUPLICATE_RUN", path)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"run_id": run_id, "acquired": iso(now), "package": PACKAGE}, f, sort_keys=True)
    return path


def release_lock(root, run_id):
    path = os.path.join(root, LOCK_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            held = json.load(f)
    except (OSError, ValueError):
        return False
    if held.get("run_id") != run_id:
        return False
    os.unlink(path)
    return True


# ------------------------------------------------------------------------- WP7.1-D: seen / analysed consistency and recovery
#
# `seen` (key -> content sha256) records what a session accepted, `pending_analysis` what is still owed to analysis, and
# `analysed` (key -> content sha256 at analysis time, written by kiro_backfill when `analyze` returned) what was analysed.
# States written before review round 1 have no `pending_analysis`; keys capped there were never analysed. States written
# before WP7.1-D have no `analysed` record, so every seen key that is not pending is reported SEEN_NOT_ANALYSED: re-analysis
# is preferred over a silent loss, and a human confirms before apply_recovery (runbook).

Finding = namedtuple("Finding", "code key detail")
CONSISTENCY_CODES = ("STATE_DIGEST_INVALID", "STATE_SHAPE_INVALID", "SEEN_NOT_ANALYSED", "ANALYSED_NOT_SEEN", "DIGEST_MISMATCH",
                     "PENDING_NOT_SEEN", "PENDING_DUPLICATE", "PAGE_KEY_NOT_SEEN")
RECOVERABLE_CODES = frozenset({"SEEN_NOT_ANALYSED", "DIGEST_MISMATCH"})


def digest_valid(state):
    """True when state_sha256 matches the content. A legacy state returned by load() carries the default
    `pending_analysis: []` that was not in the saved content, so that form is checked as well."""
    if not isinstance(state, dict) or not isinstance(state.get("state_sha256"), str):
        return False
    if state["state_sha256"] == _digest(state):
        return True
    return state.get("pending_analysis") == [] and \
        state["state_sha256"] == _digest({k: v for k, v in state.items() if k != "pending_analysis"})


def check_consistency(state):
    """Findings (sorted) about the seen, pending and analysed records of a state dict. Never raises; an empty list is consistent."""
    if not digest_valid(state):
        return [Finding("STATE_DIGEST_INVALID", None, "state_sha256 does not match the content")]
    seen, pend, done, pages = state.get("seen"), state.get("pending_analysis", []), state.get("analysed", {}), state.get("pages")
    if not (isinstance(seen, dict) and isinstance(pend, list) and isinstance(done, dict) and isinstance(pages, dict)):
        return [Finding("STATE_SHAPE_INVALID", None, "seen, pending_analysis, analysed or pages")]
    legacy = "analysed" not in state
    out, pset = [], set()
    for k in pend:
        if k in pset:
            out.append(Finding("PENDING_DUPLICATE", k, ""))
        pset.add(k)
        if k not in seen:
            out.append(Finding("PENDING_NOT_SEEN", k, ""))
    for k, h in seen.items():
        if k in done:
            if done[k] != h:
                out.append(Finding("DIGEST_MISMATCH", k, "analysed content differs from seen content"))
        elif k not in pset:
            out.append(Finding("SEEN_NOT_ANALYSED", k, "legacy state without analysed record" if legacy else ""))
    for k in done:
        if k not in seen:
            out.append(Finding("ANALYSED_NOT_SEEN", k, ""))
    for url, p in pages.items():
        for k in (p.get("entry_keys") or []) if isinstance(p, dict) else []:
            if k not in seen:
                out.append(Finding("PAGE_KEY_NOT_SEEN", k, url))
    return sorted(out, key=lambda f: (f.code, f.key or "", f.detail))


def plan_recovery(state):
    """Keys to re-queue for analysis (sorted). Raises RECOVERY_REQUIRES_HUMAN when the digest is invalid or any finding is not
    one that re-queuing can fix. Nothing is ever removed: recovery only appends to pending_analysis."""
    findings = check_consistency(state)
    human = [f for f in findings if f.code not in RECOVERABLE_CODES]
    if human:
        raise KiroRunStateError("RECOVERY_REQUIRES_HUMAN", ", ".join(sorted({f.code for f in human})))
    pend = set(state.get("pending_analysis", []))
    return sorted({f.key for f in findings if f.key not in pend})


def apply_recovery(root, state, now, run_id="kiro-recovery-1"):
    """Re-queue the keys of plan_recovery under the run lock, append a `recovery_log` entry and save atomically.

    `state` is the state the operator reviewed (or None to use the saved one); it must be the saved state (same digest),
    else RECOVERY_STATE_CHANGED. Idempotent: when nothing needs re-queuing nothing is written. Returns (state, requeued keys)."""
    root = check_root(root)
    if state is not None and not digest_valid(state):
        raise KiroRunStateError("RECOVERY_REQUIRES_HUMAN", "STATE_DIGEST_INVALID")
    acquire_lock(root, run_id, now)
    try:
        try:
            disk = load(root)
        except KiroRunStateError as e:
            raise KiroRunStateError("RECOVERY_REQUIRES_HUMAN", e.code)
        if disk is None:
            raise KiroRunStateError("RECOVERY_NO_STATE")
        if state is not None and state["state_sha256"] != disk["state_sha256"]:
            raise KiroRunStateError("RECOVERY_STATE_CHANGED", "the saved state differs from the reviewed state")
        keys = plan_recovery(disk)
        if not keys:
            return disk, []
        codes = sorted({f.code for f in check_consistency(disk)})
        before = disk["state_sha256"]
        disk["pending_analysis"] = list(disk.get("pending_analysis", [])) + keys
        disk.setdefault("recovery_log", []).append({"at": iso(now), "run_id": run_id, "action": "REQUEUE_FOR_ANALYSIS",
                                                    "requeued": keys, "finding_codes": codes, "state_sha256_before": before})
        save(root, disk, now)
        return disk, keys
    finally:
        release_lock(root, run_id)
