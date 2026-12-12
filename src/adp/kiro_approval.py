"""Phase 2 WP7.1-D Kiro backfill budget approval record (adp-kiro-backfill-approval/v1).

A Kiro backfill budget used to carry its own approver, date and terms reference. That is self-attested. This module adds a
separate approval record that is bound to one exact budget and to the registry permission evidence of the source:

- `budget_digest` is the sha256 of the canonical JSON of the budget without its self-attested approval fields
  (BUDGET_APPROVAL_FIELDS). Any other change to the budget (pages, limits, ids, terms reference) invalidates the approval.
- `permission_evidence_ref` is a digest of the source's ACQUIRE permission state and ACQUIRE evidence record in the registry.
  A change to that evidence (renewal, revocation, new basis) invalidates the approval.
- the ACQUIRE stage must be PERMITTED by the real gate (`permission_gate.acquire_allowed`) at verification time.

The record is not a signature: whoever can write the record can write a matching one. It makes the approval explicit,
reviewable and bound to what was approved; the human review of the record itself stays a procedural step (runbook).
Synthetic use only in Phase 2. No network, no model, no file writes.
"""
import json
import re
from datetime import date, datetime, timezone

from . import permission_gate as PG
from .registry import Registry, RegistryError
from .schema import validate as schema_validate
from .util import canonical_json, iso, sha256_text

SCHEMA_VERSION = "adp-kiro-backfill-approval/v1"
SCHEMA_FILE = "kiro-backfill-approval.schema.json"
FIELDS = ("schema_version", "approval_id", "budget_id", "budget_digest", "source_id", "approved_by", "approved_at",
          "expires_on", "permission_evidence_ref")
# Fields of the budget that the approval record replaces. They are excluded from the digest; everything else is bound.
BUDGET_APPROVAL_FIELDS = ("approver", "approved_on", "expires_on")
EVIDENCE_STAGE = PG.STAGE_ACQUIRE
EVIDENCE_REF_PREFIX = "acquire-evidence:sha256:"

CODES = ("APPROVAL_MISSING", "APPROVAL_MALFORMED", "APPROVAL_SOURCE_MISMATCH", "APPROVAL_DIGEST_MISMATCH",
         "APPROVAL_NOT_YET_VALID", "APPROVAL_EXPIRED", "APPROVAL_GATE_DENIED", "APPROVAL_EVIDENCE_MISMATCH")

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,79}$")
_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class ApprovalError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code
        self.detail = detail


def budget_digest(budget):
    """sha256 hex of the canonical JSON of the budget without BUDGET_APPROVAL_FIELDS."""
    if not isinstance(budget, dict):
        raise ApprovalError("APPROVAL_MALFORMED", "budget is not an object")
    return sha256_text(canonical_json({k: v for k, v in budget.items() if k not in BUDGET_APPROVAL_FIELDS}))


def _registry(registry, now):
    if isinstance(registry, Registry):
        return registry
    if registry is None:
        return Registry.load(now=now)
    if isinstance(registry, dict):
        return Registry(registry, now=now)
    return Registry.load(registry, now=now)


def permission_evidence_ref(registry, source_id, now=None):
    """Reference to the ACQUIRE permission state and evidence record of the source, or None when the registry cannot be read,
    the source is unknown or it has no ACQUIRE evidence record. None never matches an approval."""
    try:
        src = _registry(registry, now).get(source_id)
        body = {"stage": EVIDENCE_STAGE, "permission": src[PG.STAGE_PERMISSION_KEY[EVIDENCE_STAGE]],
                "evidence": src["permission_evidence"][EVIDENCE_STAGE]}
    except (RegistryError, OSError, ValueError, KeyError, TypeError):
        return None
    return EVIDENCE_REF_PREFIX + sha256_text(canonical_json(body))


def load_approval(path):
    """Read an approval record from a JSON file. An unreadable file is APPROVAL_MALFORMED, a missing one APPROVAL_MISSING."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise ApprovalError("APPROVAL_MISSING", "file not found")
    except (OSError, ValueError):
        raise ApprovalError("APPROVAL_MALFORMED", "unreadable")


def _shape(approval):
    if not isinstance(approval, dict):
        raise ApprovalError("APPROVAL_MALFORMED", "not an object")
    errs = schema_validate(approval, SCHEMA_FILE)
    if errs:
        raise ApprovalError("APPROVAL_MALFORMED", errs[0])
    # the schema validator is a subset implementation; the checks that decide are repeated here
    if set(approval) != set(FIELDS) or approval["schema_version"] != SCHEMA_VERSION:
        raise ApprovalError("APPROVAL_MALFORMED", "fields")
    for k in FIELDS:
        if not isinstance(approval[k], str) or not approval[k].strip():
            raise ApprovalError("APPROVAL_MALFORMED", k)
    if not _ID_RE.match(approval["approval_id"]) or not _HEX_RE.match(approval["budget_digest"]):
        raise ApprovalError("APPROVAL_MALFORMED", "approval_id or budget_digest")
    if not approval["permission_evidence_ref"].startswith(EVIDENCE_REF_PREFIX) or \
            not _HEX_RE.match(approval["permission_evidence_ref"][len(EVIDENCE_REF_PREFIX):]):
        raise ApprovalError("APPROVAL_MALFORMED", "permission_evidence_ref")
    if not _TS_RE.match(approval["approved_at"]) or not _DATE_RE.match(approval["expires_on"]):
        raise ApprovalError("APPROVAL_MALFORMED", "approved_at or expires_on")
    try:
        at = datetime.strptime(approval["approved_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        exp = date.fromisoformat(approval["expires_on"])
    except ValueError:
        raise ApprovalError("APPROVAL_MALFORMED", "approved_at or expires_on is not a calendar value")
    if at.date() > exp:
        raise ApprovalError("APPROVAL_MALFORMED", "approved_at is after expires_on")
    return at, exp


def verify_budget_approval(budget, approval, registry, now):
    """Raise ApprovalError (code in CODES) unless `approval` approves exactly `budget` for its source at `now`.

    Order: missing, shape, source, budget id and digest, validity window (approved_at <= now, now's UTC date <= expires_on),
    the ACQUIRE gate (PERMITTED via permission_gate.acquire_allowed), then the evidence reference. Returns a summary dict."""
    if approval is None:
        raise ApprovalError("APPROVAL_MISSING")
    if now is None or not isinstance(now, datetime):
        raise ApprovalError("APPROVAL_MALFORMED", "now must be a datetime")
    now = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
    at, exp = _shape(approval)
    digest = budget_digest(budget)
    if approval["source_id"] != budget.get("source_id"):
        raise ApprovalError("APPROVAL_SOURCE_MISMATCH", "approval source differs from budget source")
    if approval["budget_id"] != budget.get("budget_id"):
        raise ApprovalError("APPROVAL_DIGEST_MISMATCH", "budget_id")
    if approval["budget_digest"] != digest:
        raise ApprovalError("APPROVAL_DIGEST_MISMATCH", "the budget changed after approval")
    if now < at:
        raise ApprovalError("APPROVAL_NOT_YET_VALID", approval["approved_at"])
    if now.date() > exp:
        raise ApprovalError("APPROVAL_EXPIRED", approval["expires_on"])
    decision = PG.acquire_allowed(approval["source_id"], registry, now)
    if not decision:
        raise ApprovalError("APPROVAL_GATE_DENIED", decision.code)
    ref = permission_evidence_ref(registry, approval["source_id"], now)
    if ref is None or ref != approval["permission_evidence_ref"]:
        raise ApprovalError("APPROVAL_EVIDENCE_MISMATCH", "registry ACQUIRE evidence differs from the approved reference")
    return {"approval_id": approval["approval_id"], "budget_id": approval["budget_id"], "budget_digest": digest,
            "approved_by": approval["approved_by"], "expires_on": approval["expires_on"], "gate_code": decision.code,
            "verified_at": iso(now)}
