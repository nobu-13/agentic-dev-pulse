"""Permission gate, collection-first (Phase 2 WP8a). Four stages are decided independently.

Stages: ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE. Result states: PERMITTED, PROHIBITED, UNCONFIRMED, NOT_APPLICABLE.

Collection-first policy (docs/design/phase-2/collection-policy.md). For ACQUIRE, PROCESS and PUBLISH a source that is enabled,
IN_SCOPE and clear of every known restriction is allowed even when no individual permission is recorded. The absence of a
permission is not a stop reason. It is also never recorded as a grant: such a decision has allowed=True, state UNCONFIRMED and code
COLLECTABLE_PERMISSION_UNCONFIRMED, and `detail` names the strict reason no permission is on record. Only code PERMITTED means a
valid per-stage permission_evidence record exists. Stops are known restrictions only: disabled source, OUT_OF_SCOPE
classification, recorded known_prohibitions, a NOT_GRANTED / NOT_APPLICABLE stage state, robots DISALLOWED (ACQUIRE), unsatisfied
recorded conditions (also on a stale confirmation), revoked or malformed evidence, an expired explicit time-limited grant
(EVIDENCE_EXPIRED: permitting basis with a lapsed confirmed_at..expires_at period), a forbidden basis, an ineligible source and an overdue re-evaluation.
REDISTRIBUTE is not covered by collection-first: acquiring, processing or publishing never implies redistribution, so
REDISTRIBUTE keeps the strict rule (a registry GRANTED state plus a valid per-stage evidence record; everything else denies).
Endpoint limits, transport safety, request budget and the 403/429 stop live in net_transport and are unchanged.
The existing registry.check_stage is not changed and is not used here.

Entry point for other Phase 2 modules (adapters in WP3 and later): acquire_allowed / process_allowed / publish_allowed /
redistribute_allowed, or permit(source_id, stage, registry). Each returns a Decision, which is truthy only when allowed.
See docs/design/phase-2/wp2/design.md and truth-table.md.
"""
import re
from collections import namedtuple
from datetime import date

from .registry import (PERMISSIONS, FORBIDDEN_BASIS, PERMITTING_BASIS, Registry, RegistryError, source_scope, expired_time_limited_grant,
                       stale_evidence, conditions_met)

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

# PERMITTING_BASIS (imported from registry): bases that can ground a permission. HUMAN_DECISION, NO_RESTRICTION_FOUND and NONE never can alone.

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
    "SOURCE_OUT_OF_SCOPE": PROHIBITED,
    "KNOWN_PROHIBITION": PROHIBITED,
    "COLLECTABLE_PERMISSION_UNCONFIRMED": UNCONFIRMED,
}
# Allowed without a recorded permission. The decision is truthy but its state stays UNCONFIRMED: it is never a grant.
COLLECTABLE_CODE = "COLLECTABLE_PERMISSION_UNCONFIRMED"
ALLOWED_CODES = (ALLOWED_CODE, COLLECTABLE_CODE)
DENIAL_CODES = tuple(c for c in CODE_STATE if c not in ALLOWED_CODES)
# Collection-first stages. REDISTRIBUTE is deliberately absent.
COLLECTION_FIRST_STAGES = (STAGE_ACQUIRE, STAGE_PROCESS, STAGE_PUBLISH)
# Strict denials that are known restrictions (or unusable records) and therefore still stop a collection-first stage.
# Every other strict denial means only that no valid permission is on record, and does not stop collection.
KNOWN_RESTRICTION_CODES = frozenset({"STATE_NOT_APPLICABLE", "STATE_NOT_GRANTED", "CONDITIONS_UNSATISFIED", "ROBOTS_DISALLOWED",
                                     "FORBIDDEN_BASIS", "EVIDENCE_REVOKED", "EVIDENCE_MALFORMED", "EVIDENCE_EXPIRED"})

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


def evaluate(source, stage, now=None, collection_first=True, existing_display=False):
    """Decide one stage for one registry entry (a dict). Never raises for bad input; every failure is a denial.
    collection_first=False is the permission-first reading (`evaluate_strict`): allowed only when a valid permission is on record."""
    sid = source.get("source_id") if isinstance(source, dict) else None
    if stage not in STAGES:
        return _deny("UNKNOWN_STAGE", stage if isinstance(stage, str) else None, sid, repr(stage))
    if not isinstance(source, dict):
        return _deny("SOURCE_UNREGISTERED", stage, None)
    try:
        return _evaluate(source, stage, _today(now), sid, collection_first, existing_display)
    except (KeyError, TypeError, AttributeError, ValueError) as e:  # malformed entry: fail closed
        return _deny("EVIDENCE_MALFORMED", stage, sid, type(e).__name__)


def _evaluate(source, stage, today, sid, collection_first=True, existing_display=False):
    if source.get("enabled") is not True and not existing_display:
        return _deny("SOURCE_DISABLED", stage, sid)
    if source.get("eligibility_status") != "ELIGIBLE":
        return _deny("SOURCE_NOT_ELIGIBLE", stage, sid)
    if source_scope(source) != "IN_SCOPE":
        return _deny("SOURCE_OUT_OF_SCOPE", stage, sid)
    due = _parse(source.get("reeval_due"))
    if not existing_display and (due is None or due < today):
        return _deny("REEVAL_OVERDUE", stage, sid)
    for pro in (source.get("classification") or {}).get("known_prohibitions") or []:
        if stage in pro["stages"]:
            return _deny("KNOWN_PROHIBITION", stage, sid, pro["text"])
    if not collection_first or stage not in COLLECTION_FIRST_STAGES:
        ev = source.get("permission_evidence")
        rec = ev.get(stage) if isinstance(ev, dict) else None
        if collection_first and expired_time_limited_grant(rec, today) and not (isinstance(rec.get("revoked"), bool) and (rec["revoked"] or rec.get("revoked_at"))):
            return _deny("EVIDENCE_EXPIRED", stage, sid)  # reported first, whatever the registry state says
        return _strict(source, stage, today, sid)
    # Collection-first: robots and revoked evidence are checked first because they are known restrictions even where the
    # registry state is UNCONFIRMED (the strict path would stop at the state and never reach them).
    if stage == STAGE_ACQUIRE and source.get("robots_status") == "DISALLOWED":
        return _deny("ROBOTS_DISALLOWED", stage, sid)
    if FORBIDDEN_BASIS.intersection(source[STAGE_PERMISSION_KEY[stage]].get("basis") or []):
        return _deny("FORBIDDEN_BASIS", stage, sid)
    evidence = source.get("permission_evidence")
    rec = evidence.get(stage) if isinstance(evidence, dict) else None
    if evidence is not None and not isinstance(evidence, (dict, list)):
        return _deny("EVIDENCE_MALFORMED", stage, sid)
    if stage in (evidence if isinstance(evidence, dict) else ()):  # a record that is present must be well formed; an absent one is not a stop reason
        if not isinstance(rec, dict) or not isinstance(rec.get("basis"), list) or not isinstance(rec.get("scope"), list) \
                or not isinstance(rec.get("revoked"), bool):
            return _deny("EVIDENCE_MALFORMED", stage, sid)
        if rec["revoked"] or rec.get("revoked_at"):
            return _deny("EVIDENCE_REVOKED", stage, sid)
    if expired_time_limited_grant(rec, today):
        # An explicit time-limited grant whose validity period has lapsed is refused (A3). It is not downgraded to UNCONFIRMED.
        return _deny("EVIDENCE_EXPIRED", stage, sid)
    if stale_evidence(rec, today) and not conditions_met(source):
        # A stale confirmation (no explicit time-limited grant) is only "no permission on record" (UNCONFIRMED, collectable). The limits
        # recorded with it do not lapse with it: a recorded condition that is not satisfied still stops the stage, whatever the state says.
        return _deny("CONDITIONS_UNSATISFIED", stage, sid, "EVIDENCE_STALE")
    strict = _strict(source, stage, today, sid)
    if strict.allowed or strict.code in KNOWN_RESTRICTION_CODES:
        return strict
    return Decision(True, UNCONFIRMED, COLLECTABLE_CODE, stage, sid, strict.code)


def _strict(source, stage, today, sid):
    """The permission-first decision: allowed only with a registry GRANTED state and a valid per-stage evidence record."""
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


def display_allowed(source, now=None, stage=STAGE_PUBLISH):
    """May an article that was ALREADY published keep being displayed? This is not the question "may this source be processed or published
    now" (evaluate / publish_allowed), and it is the single rule behind the REAL view (publish_check and the view builder; mirrored in site product-view.ts).
    The source being disabled or its re-evaluation date being overdue stops new processing but not the display of a record that was published
    while the source was enabled. Everything that is a known restriction at the PUBLISH stage still stops it: not ELIGIBLE, OUT_OF_SCOPE, a
    recorded PUBLISH prohibition, NOT_GRANTED, unmet conditions, forbidden basis, revoked or malformed evidence, an expired explicit time-limited grant.
    A GRANTED publication state is accepted as before. Otherwise the collection-first outcome (state UNCONFIRMED) is accepted and is never
    rewritten to GRANTED, provided the prohibition question of the source is RESOLVED. Returns a Decision."""
    d = evaluate(source, stage, now, existing_display=True)
    if d.allowed and d.code == COLLECTABLE_CODE and ((source.get("classification") or {}).get("prohibition_review") != "RESOLVED"):
        return _deny("KNOWN_PROHIBITION", stage, d.source_id, "prohibition_review is not RESOLVED")
    return d


def display_decision(source_id, registry=None, stage=STAGE_PUBLISH, now=None):
    """display_allowed for a registry source id (registry as in `permit`). Unknown source or invalid registry is a denial."""
    try:
        registry = Registry.load(now=now) if registry is None else registry if isinstance(registry, Registry) \
            else Registry(registry, now=now) if isinstance(registry, dict) else Registry.load(registry, now=now)
    except (RegistryError, OSError, ValueError, KeyError, TypeError):
        return _deny("REGISTRY_INVALID", stage, source_id)
    if not isinstance(source_id, str) or not registry.has(source_id):
        return _deny("SOURCE_UNREGISTERED", stage, source_id if isinstance(source_id, str) else None)
    return display_allowed(registry.get(source_id), now, stage)


def evaluate_strict(source, stage, now=None):
    """Permission-on-record reading of one stage: PERMITTED only with a registry GRANTED state and a valid per-stage evidence record.
    It answers "is a permission recorded", not "may the stage run". Use it to report evidence status. Never use it to record a grant."""
    return evaluate(source, stage, now, collection_first=False)


def permit_strict(source_id, stage, registry=None, now=None):
    return permit(source_id, stage, registry, now, collection_first=False)


def permit(source_id, stage, registry=None, now=None, collection_first=True):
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
    return evaluate(registry.get(source_id), stage, now, collection_first)


def acquire_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_ACQUIRE, registry, now)


def process_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_PROCESS, registry, now)


def publish_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_PUBLISH, registry, now)


def redistribute_allowed(source_id, registry=None, now=None):
    return permit(source_id, STAGE_REDISTRIBUTE, registry, now)
