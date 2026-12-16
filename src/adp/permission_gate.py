"""Phase 2 WP2 permission gate. Four stages are decided independently and the gate fails closed.

Stages: ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE. Result states: PERMITTED, PROHIBITED, UNCONFIRMED, NOT_APPLICABLE.
Only PERMITTED allows an operation. NOT_APPLICABLE is a statement that a stage does not apply; it never allows anything.
The existing registry.check_stage is not changed and is not used here. This gate is stricter: a registry state of
GRANTED is necessary but not sufficient, because a per-stage permission_evidence record must also be valid.

Entry point for other Phase 2 modules (adapters in WP3 and later): acquire_allowed / process_allowed / publish_allowed /
redistribute_allowed, or permit(source_id, stage, registry). Each returns a Decision, which is truthy only when allowed.
See docs/design/phase-2/wp2/design.md and truth-table.md.
"""
import re
from collections import namedtuple
from datetime import date

from .registry import PERMISSIONS, FORBIDDEN_BASIS, Registry, RegistryError

STAGE_ACQUIRE, STAGE_PROCESS, STAGE_PUBLISH, STAGE_REDISTRIBUTE = "ACQUIRE", "PROCESS", "PUBLISH", "REDISTRIBUTE"
STAGES = (STAGE_ACQUIRE, STAGE_PROCESS, STAGE_PUBLISH, STAGE_REDISTRIBUTE)
STAGE_PERMISSION_KEY = dict(zip(STAGES, PERMISSIONS))

PERMITTED, PROHIBITED, UNCONFIRMED, NOT_APPLICABLE = "PERMITTED", "PROHIBITED", "UNCONFIRMED", "NOT_APPLICABLE"
STATES = (PERMITTED, PROHIBITED, UNCONFIRMED, NOT_APPLICABLE)

# Explicit documented mapping from the existing registry permission states. CONDITIONAL is UNCONFIRMED unless the
# source's recorded conditions are all satisfied, in which case it is treated like GRANTED (evidence is still required).
REGISTRY_STATE_MAP = {
    "GRANTED": PERMITTED,
    "NOT_GRANTED": PROHIBITED,
    "CONDITIONAL": UNCONFIRMED,
    "UNCONFIRMED": UNCONFIRMED,
    "NOT_APPLICABLE": NOT_APPLICABLE,
}

# Bases that can ground a permission. HUMAN_DECISION (risk acceptance), NO_RESTRICTION_FOUND and NONE never can on their own.
PERMITTING_BASIS = frozenset({"LICENSE", "SERVICE_TERMS", "WRITTEN_PERMISSION"})

ALLOWED_CODE = "PERMITTED"
# Stable machine-readable codes. Each maps to the result state it produces. The list is pinned by tests.
CODE_STATE = {
    "PERMITTED": PERMITTED,
    "UNKNOWN_STAGE": UNCONFIRMED,
    "REGISTRY_INVALID": UNCONFIRMED,
    "SOURCE_UNREGISTERED": UNCONFIRMED,
    "SOURCE_DISABLED": PROHIBITED,
    "SOURCE_NOT_ELIGIBLE": PROHIBITED,
    "REEVAL_OVERDUE": UNCONFIRMED,
    "STATE_NOT_APPLICABLE": NOT_APPLICABLE,
    "STATE_NOT_GRANTED": PROHIBITED,
    "STATE_UNCONFIRMED": UNCONFIRMED,
    "CONDITIONS_UNSATISFIED": UNCONFIRMED,
    "ROBOTS_DISALLOWED": PROHIBITED,
    "FORBIDDEN_BASIS": PROHIBITED,
    "EVIDENCE_MISSING": UNCONFIRMED,
    "EVIDENCE_MALFORMED": UNCONFIRMED,
    "EVIDENCE_REVOKED": PROHIBITED,
    "EVIDENCE_OUT_OF_SCOPE": PROHIBITED,
    "BASIS_MISSING": UNCONFIRMED,
    "BASIS_ROBOTS_OR_ENDPOINT_ONLY": UNCONFIRMED,
    "BASIS_HUMAN_DECISION_ONLY": UNCONFIRMED,
    "BASIS_INSUFFICIENT": UNCONFIRMED,
    "EVIDENCE_DATE_INVALID": UNCONFIRMED,
    "EVIDENCE_EXPIRY_MISSING": UNCONFIRMED,
    "EVIDENCE_EXPIRED": PROHIBITED,
}
DENIAL_CODES = tuple(c for c in CODE_STATE if c != ALLOWED_CODE)

Decision = namedtuple("Decision", "allowed state code stage source_id detail")
Decision.__bool__ = lambda self: bool(self.allowed)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _today(now):
    if now is None:
        from .util import utc_now
        now = utc_now()
    return now.date() if hasattr(now, "date") else now


def _deny(code, stage, source_id, detail=""):
    return Decision(False, CODE_STATE[code], code, stage, source_id, detail)


def _parse(v):
    if not isinstance(v, str) or not _DATE_RE.match(v):
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


def evaluate(source, stage, now=None):
    """Decide one stage for one registry entry (a dict). Never raises for bad input; every failure is a denial."""
    sid = source.get("source_id") if isinstance(source, dict) else None
    if stage not in STAGES:
        return _deny("UNKNOWN_STAGE", stage if isinstance(stage, str) else None, sid, repr(stage))
    if not isinstance(source, dict):
        return _deny("SOURCE_UNREGISTERED", stage, None)
    try:
        return _evaluate(source, stage, _today(now), sid)
    except (KeyError, TypeError, AttributeError, ValueError) as e:  # malformed entry: fail closed
        return _deny("EVIDENCE_MALFORMED", stage, sid, type(e).__name__)


def _evaluate(source, stage, today, sid):
    if source.get("enabled") is not True:
        return _deny("SOURCE_DISABLED", stage, sid)
    if source.get("eligibility_status") != "ELIGIBLE":
        return _deny("SOURCE_NOT_ELIGIBLE", stage, sid)
    due = _parse(source.get("reeval_due"))
    if due is None or due < today:
        return _deny("REEVAL_OVERDUE", stage, sid)
    perm = source[STAGE_PERMISSION_KEY[stage]]
    mapped = REGISTRY_STATE_MAP.get(perm["state"])
    if mapped == NOT_APPLICABLE:
        return _deny("STATE_NOT_APPLICABLE", stage, sid)
    if mapped == PROHIBITED:
        return _deny("STATE_NOT_GRANTED", stage, sid)
    if mapped is None or perm["state"] == "UNCONFIRMED":
        return _deny("STATE_UNCONFIRMED", stage, sid)
    if perm["state"] == "CONDITIONAL":
        conds = source.get("conditions")
        if not conds or not all(isinstance(c, dict) and c.get("satisfied") is True for c in conds):
            return _deny("CONDITIONS_UNSATISFIED", stage, sid)
    if stage == STAGE_ACQUIRE and source.get("robots_status") == "DISALLOWED":
        return _deny("ROBOTS_DISALLOWED", stage, sid)
    if FORBIDDEN_BASIS.intersection(perm.get("basis") or []):
        return _deny("FORBIDDEN_BASIS", stage, sid)
    # Evidence is looked up under this stage's key only. Another stage's record is never consulted (no inheritance).
    evidence = source.get("permission_evidence")
    if evidence is None or stage not in evidence:
        return _deny("EVIDENCE_MISSING", stage, sid)
    rec = evidence[stage]
    if not isinstance(rec, dict):
        return _deny("EVIDENCE_MALFORMED", stage, sid)
    basis = rec.get("basis")
    scope = rec.get("scope")
    if not isinstance(basis, list) or not isinstance(scope, list) or not isinstance(rec.get("revoked"), bool):
        return _deny("EVIDENCE_MALFORMED", stage, sid)
    if rec["revoked"] or rec.get("revoked_at"):
        return _deny("EVIDENCE_REVOKED", stage, sid)
    if stage not in scope:
        return _deny("EVIDENCE_OUT_OF_SCOPE", stage, sid)
    if FORBIDDEN_BASIS.intersection(basis):
        return _deny("FORBIDDEN_BASIS", stage, sid)
    if not PERMITTING_BASIS.intersection(basis):
        real = [b for b in basis if b != "NONE"]
        if not real:
            # Nothing recorded as basis. If robots or endpoint verification is all that exists, say so explicitly.
            if source.get("robots_status") == "ALLOWED" or source.get("endpoint_verified") is True:
                return _deny("BASIS_ROBOTS_OR_ENDPOINT_ONLY", stage, sid)
            return _deny("BASIS_MISSING", stage, sid)
        if "HUMAN_DECISION" in real:
            return _deny("BASIS_HUMAN_DECISION_ONLY", stage, sid)
        return _deny("BASIS_INSUFFICIENT", stage, sid)
    confirmed = _parse(rec.get("confirmed_at"))
    if confirmed is None or confirmed > today:
        return _deny("EVIDENCE_DATE_INVALID", stage, sid)
    if rec.get("expires_at") is None:
        return _deny("EVIDENCE_EXPIRY_MISSING", stage, sid)
    expires = _parse(rec["expires_at"])
    if expires is None or expires < confirmed:
        return _deny("EVIDENCE_DATE_INVALID", stage, sid)
    if expires < today:
        return _deny("EVIDENCE_EXPIRED", stage, sid)
    return Decision(True, PERMITTED, ALLOWED_CODE, stage, sid, "")


def permit(source_id, stage, registry=None, now=None):
    """Single entry function. registry: a Registry, a registry document (dict), a path, or None for the repo sources.json.
    An invalid registry, an unknown source and an unknown stage are all denials."""
    if stage not in STAGES:
        return _deny("UNKNOWN_STAGE", stage if isinstance(stage, str) else None, source_id, repr(stage))
    try:
        if registry is None:
            registry = Registry.load(now=now)
        elif isinstance(registry, dict):
            registry = Registry(registry, now=now)
        elif not isinstance(registry, Registry):
            registry = Registry.load(registry, now=now)
    except (RegistryError, OSError, ValueError, KeyError, TypeError):
        return _deny("REGISTRY_INVALID", stage, source_id)
    if not isinstance(source_id, str) or not registry.has(source_id):
        return _deny("SOURCE_UNREGISTERED", stage, source_id if isinstance(source_id, str) else None)
    return evaluate(registry.get(source_id), stage, now)


def acquire_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_ACQUIRE, registry, now)


def process_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_PROCESS, registry, now)


def publish_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_PUBLISH, registry, now)


def redistribute_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_REDISTRIBUTE, registry, now)
