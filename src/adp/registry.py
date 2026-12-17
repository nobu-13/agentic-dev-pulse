"""Source Registry: loads sources.json and enforces the invariants of source-eligibility.md section 6.2."""
import os
import re
from datetime import date

from . import schema
from .util import REPO_ROOT, read_json

REGISTRY_PATH = REPO_ROOT / "sources.json"
FORBIDDEN_BASIS = {"ROBOTS_TXT", "FEED_EXISTS", "NON_COMMERCIAL", "ACCESS_SUCCEEDED"}
# Bases that can ground a permission. HUMAN_DECISION (risk acceptance), NO_RESTRICTION_FOUND and NONE never can on their own.
PERMITTING_BASIS = frozenset({"LICENSE", "SERVICE_TERMS", "WRITTEN_PERMISSION"})
PERMISSIONS = ("automation_permission", "processing_permission", "publication_permission", "redistribution_permission")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
STAGES = ("collect", "process", "publish")
# Collection-first classification (docs/design/phase-2/collection-policy.md). Product-neutral and separate from `enabled`.
SCOPES = ("IN_SCOPE", "OUT_OF_SCOPE")


def source_scope(source):
    """IN_SCOPE or OUT_OF_SCOPE. The explicit classification wins. An entry without one is derived: OUT_OF_SCOPE when the entry
    is EXCLUDED or its mvp_adoption is OUT_OF_SCOPE, otherwise IN_SCOPE. Scope never changes `enabled` and enabled never implies scope."""
    cls = source.get("classification") if isinstance(source, dict) else None
    if isinstance(cls, dict) and cls.get("scope") in SCOPES:
        return cls["scope"]
    if source.get("eligibility_status") == "EXCLUDED" or source.get("mvp_adoption") == "OUT_OF_SCOPE":
        return "OUT_OF_SCOPE"
    return "IN_SCOPE"


_PILOT_FIELDS = ("enabled", "enabled_by", "enabled_at", "verified_by", "verified_at")
PILOT_OVERLAY = {"path": None}  # WP8-B Pilot 1: a runtime-only overlay of sources.json for one package. Set only in process by scripts/wp8b_pilot1.py (set_pilot_overlay); no environment variable or CLI flag reaches it


def set_pilot_overlay(path):
    """In-process switch for Registry.load_for_package (None clears it). Not reachable from the command line or the environment."""
    PILOT_OVERLAY["path"] = path


class RegistryError(ValueError):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join("%s: %s" % (c, d) for c, d in self.errors[:10]))


def _today(now):
    if now is None:
        from .util import utc_now
        now = utc_now()
    return now.date() if hasattr(now, "date") else now


def validate_registry(doc, now=None):
    """Return a list of (code, detail). Empty means the registry is valid."""
    errs = []
    for e in schema.validate(doc, "sources.schema.json"):
        errs.append(("SCHEMA", e))
    if errs:
        return errs
    seen = set()
    ids = {s["source_id"] for s in doc["sources"]}
    for cid in sorted(doc.get("classifications") or {}):
        if cid not in ids:
            errs.append(("CLASSIFICATION_UNKNOWN_SOURCE", cid))
    for s in doc["sources"]:
        sid = s["source_id"]
        if sid in (doc.get("classifications") or {}) and "classification" not in s:
            s = dict(s, classification=doc["classifications"][sid])  # validated as if merged; the entry itself is not changed here
        if sid in seen:
            errs.append(("DUPLICATE_SOURCE_ID", sid))
        seen.add(sid)
        for p in PERMISSIONS:
            for b in s[p]["basis"]:
                if b in FORBIDDEN_BASIS:
                    errs.append(("FORBIDDEN_BASIS", "%s.%s.%s" % (sid, p, b)))
            if EMAIL_RE.search(s[p]["evidence"] or ""):
                errs.append(("EMAIL_IN_EVIDENCE", "%s.%s" % (sid, p)))
            if s[p]["state"] == "GRANTED" and (not s[p]["basis"] or s[p]["basis"] == ["NONE"]):
                errs.append(("GRANTED_WITHOUT_BASIS", "%s.%s" % (sid, p)))
            # Finding no restriction is not a grant. Enforced for entries that carry a final_eligibility record; older entries keep
            # their stored record (they are disabled and are re-evaluated before any use).
            if "final_eligibility" in s and s[p]["state"] == "GRANTED" and s[p]["basis"] and set(s[p]["basis"]) == {"NO_RESTRICTION_FOUND"}:
                errs.append(("GRANTED_ON_NO_RESTRICTION_ONLY", "%s.%s" % (sid, p)))
        if s["eligibility_status"] != "ELIGIBLE" and s["enabled"]:
            errs.append(("ENABLED_NOT_ELIGIBLE", sid))
        cls = s.get("classification")
        if s["enabled"]:
            # Collection-first entries (with a classification) need only that automation is not known to be prohibited.
            ok_states = ("GRANTED", "NOT_APPLICABLE", "UNCONFIRMED", "CONDITIONAL") if cls is not None else ("GRANTED", "NOT_APPLICABLE")
            if s["automation_permission"]["state"] not in ok_states:
                errs.append(("ENABLED_WITHOUT_AUTOMATION_PERMISSION", sid))
            if cls is not None and cls["prohibition_review"] != "RESOLVED":
                # A structured field, not free text: an open "does a prohibition apply" question (prohibition_review OPEN) must be
                # answered and recorded (known_prohibitions entries, then RESOLVED) by a human before the source is enabled.
                errs.append(("ENABLED_WITH_OPEN_PROHIBITION_QUESTION", sid))
            due = s["reeval_due"]
            if not due:
                errs.append(("ENABLED_WITHOUT_REEVAL_DUE", sid))
            if not s["verified_by"] or not s["verified_at"]:
                errs.append(("ENABLED_UNVERIFIED", sid))
            if not s["enabled_by"] or not s["enabled_at"]:
                errs.append(("ENABLED_WITHOUT_HUMAN_RECORD", sid))
        fe = s.get("final_eligibility")
        if fe is not None:
            if s["enabled"] and fe["proposal_status"] != "HUMAN_REVIEWED":
                errs.append(("FINAL_ELIGIBILITY_UNREVIEWED_ENABLED", sid))
            if s["enabled"] and "approval" not in fe:
                errs.append(("ENABLED_WITHOUT_APPROVAL_RECORD", sid))
            paths = fe.get("use_scope_paths")
            pins = fe.get("use_scope_pins")
            if pins is not None:  # exact (path, commit, blob) allowlist: every pin lies inside the exact paths, every path has a pin
                pin_paths = {p["path"] for p in pins}
                if paths is None or pin_paths != set(paths):
                    errs.append(("PINS_DIFFER_FROM_USE_SCOPE_PATHS", sid))
                if len({(p["path"], p["commit"]) for p in pins}) != len(pins):
                    errs.append(("DUPLICATE_PIN", sid))
                for p in pins:
                    if p["license"]["spdx"] in ("", "UNKNOWN", "NONE"):
                        errs.append(("PIN_WITHOUT_LICENSE", "%s: %s@%s" % (sid, p["path"], p["commit"][:8])))
            if paths is not None:  # every contents endpoint must lie inside the declared exact paths
                for e in s["endpoints"]:
                    m = re.match(r"^repos/[^/]+/[^/]+/contents/(.+)$", e.split("?", 1)[0])
                    if m and m.group(1) not in paths:
                        errs.append(("ENDPOINT_OUTSIDE_USE_SCOPE", "%s: %s" % (sid, e)))
        for st, rec in (s.get("permission_evidence") or {}).items():  # WP2 optional field; legacy entries carry none
            where = "%s.permission_evidence.%s" % (sid, st)
            if not isinstance(rec, dict):  # the schema already rejects this; kept so a malformed record is an error, never a crash
                errs.append(("PERMISSION_EVIDENCE_MALFORMED", where))
                continue
            dates = {}
            for k in ("confirmed_at", "expires_at", "revoked_at"):
                v = rec.get(k)
                if v is None:
                    continue
                try:
                    dates[k] = date.fromisoformat(v)
                except (ValueError, TypeError):
                    errs.append(("PERMISSION_EVIDENCE_BAD_DATE", "%s.%s" % (where, k)))
            scope = rec.get("scope")
            if not isinstance(scope, list):
                errs.append(("PERMISSION_EVIDENCE_MALFORMED", "%s.scope" % where))
                scope = []
            if st not in scope:
                errs.append(("PERMISSION_EVIDENCE_SCOPE_STAGE_MISSING", where))
            if "confirmed_at" in dates and "expires_at" in dates and dates["expires_at"] < dates["confirmed_at"]:
                errs.append(("PERMISSION_EVIDENCE_EXPIRES_BEFORE_CONFIRMED", where))
            if rec.get("revoked") and not rec.get("revoked_at"):
                errs.append(("PERMISSION_EVIDENCE_REVOKED_WITHOUT_DATE", where))
        if s["method"] != "MANUAL" and not s["endpoints"]:
            errs.append(("NO_ENDPOINTS", sid))
    return errs


class Registry:
    def __init__(self, doc, now=None):
        errs = validate_registry(doc, now)
        if errs:
            raise RegistryError(errs)
        # Collection-first classification lives in the top-level `classifications` map, so the shipped entries stay byte-identical.
        # Registry.get / sources() return each entry with its classification merged in (a copy; `doc` itself is not changed).
        cmap = doc.get("classifications") or {}
        self.doc = doc
        self._entries = [dict(s, classification=cmap[s["source_id"]]) if "classification" not in s and s["source_id"] in cmap else s
                         for s in doc["sources"]]
        self._by_id = {s["source_id"]: s for s in self._entries}

    @classmethod
    def load(cls, path=None, now=None):
        return cls(read_json(path or REGISTRY_PATH), now)

    @classmethod
    def load_with_overlay(cls, package, state_root, now=None, overlay=None):
        """Registry.load(now), except when a pilot overlay is set (PILOT_OVERLAY, or the `overlay` argument): then that overlay file, for `package` only. The overlay is accepted only when
        the state root is a real path outside the repository, the overlay file is outside the repository, and the overlay equals the shipped sources.json
        except that the enablement record (`enabled`, `enabled_by`, `enabled_at`, `verified_by`, `verified_at`) of sources of `package` differs. A change to any other field, to any other package, or a missing/extra source is refused (ValueError),
        so the overlay can only switch sources of that package on for the run; every Permission Gate and check_stage rule still applies to the overlay unchanged."""
        path = overlay or PILOT_OVERLAY["path"]
        if not path:
            return cls.load(now=now)
        repo = os.path.realpath(str(REPO_ROOT))

        def outside(p):
            r = os.path.realpath(p)
            return r != repo and not r.startswith(repo + os.sep)
        if not state_root or not outside(str(state_root)):
            raise ValueError("PILOT_REGISTRY_REFUSED: the state root must be given and lie outside the repository")
        if not os.path.isabs(path) or not outside(path) or not os.path.isfile(path):
            raise ValueError("PILOT_REGISTRY_REFUSED: the overlay must be an existing absolute file path outside the repository")
        overlay, shipped = read_json(path), read_json(REGISTRY_PATH)
        if not isinstance(overlay, dict) or set(overlay) != set(shipped) or overlay.get("classifications") != shipped.get("classifications") \
                or overlay.get("schema_version") != shipped.get("schema_version"):
            raise ValueError("PILOT_REGISTRY_REFUSED: the overlay differs from sources.json outside the sources list")
        ov, sh = overlay.get("sources"), shipped["sources"]
        if not isinstance(ov, list) or [s.get("source_id") if isinstance(s, dict) else None for s in ov] != [s["source_id"] for s in sh]:
            raise ValueError("PILOT_REGISTRY_REFUSED: the overlay source list differs from sources.json")
        for o, s in zip(ov, sh):
            if o == s:
                continue
            if s["package_id"] != package or {k: v for k, v in o.items() if k not in _PILOT_FIELDS} != {k: v for k, v in s.items() if k not in _PILOT_FIELDS}:
                raise ValueError("PILOT_REGISTRY_REFUSED: %s differs from sources.json in more than the enablement record of a source of the package" % s["source_id"])
        return cls(overlay, now)

    def get(self, source_id):
        try:
            return self._by_id[source_id]
        except KeyError:
            raise KeyError("unknown source_id: %s" % source_id)

    def has(self, source_id):
        return source_id in self._by_id

    def sources(self, package_id=None, role=None):
        return [s for s in self._entries
                if (package_id is None or s["package_id"] == package_id) and (role is None or s["role"] == role)]

    def packages(self):
        return sorted({s["package_id"] for s in self.doc["sources"]})


_STAGE_NAME = {"collect": "ACQUIRE", "process": "PROCESS", "publish": "PUBLISH"}


def _iso(v):
    try:
        return date.fromisoformat(v) if isinstance(v, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", v) else None
    except ValueError:
        return None


def expired_time_limited_grant(rec, today):
    """True when `rec` is an explicit time-limited grant whose validity period has lapsed: a permitting basis (LICENSE, SERVICE_TERMS,
    WRITTEN_PERMISSION) with a confirmed_at and an expires_at that are valid dates (confirmed_at <= expires_at < today). A record without
    a permitting basis, or without a valid period, is only a confirmation that has gone stale (see stale_evidence)."""
    if not isinstance(rec, dict) or not isinstance(rec.get("basis"), list) or not PERMITTING_BASIS.intersection(rec["basis"]):
        return False
    confirmed, expires = _iso(rec.get("confirmed_at")), _iso(rec.get("expires_at"))
    return confirmed is not None and expires is not None and confirmed <= expires < today


def stale_evidence(rec, today):
    """True when the record carries a valid expires_at that has passed. Whatever it is, the conditions recorded on the source stay binding."""
    expires = _iso(rec.get("expires_at")) if isinstance(rec, dict) else None
    return expires is not None and expires < today


def conditions_met(source):
    return all(isinstance(c, dict) and c.get("satisfied") is True for c in source.get("conditions") or [])


def evidence_stop(source, pstage, now=None):
    """A recorded permission_evidence record for `pstage` (ACQUIRE/PROCESS/PUBLISH/REDISTRIBUTE) that is a known restriction, else None.
    Revoked or malformed evidence stops the stage, and so does an expired explicit time-limited grant (EVIDENCE_EXPIRED).
    A stale confirmation without a time-limited grant is not a stop here (it only means no valid permission is on record), and neither
    is a missing record. The conditions recorded on the source stay binding for a stale record (_check_stage_collection_first)."""
    ev = source.get("permission_evidence")
    rec = ev.get(pstage) if isinstance(ev, dict) else None
    if rec is None:
        return None
    if not isinstance(rec, dict) or not isinstance(rec.get("basis"), list) or not isinstance(rec.get("revoked"), bool):
        return "EVIDENCE_MALFORMED"
    if rec["revoked"] or rec.get("revoked_at"):
        return "EVIDENCE_REVOKED"
    if expired_time_limited_grant(rec, _today(now)):
        return "EVIDENCE_EXPIRED"
    return None


def _check_stage_collection_first(source, stage, now):
    """check_stage for an entry that carries a classification (collection-first). Stops only on a known restriction: disabled, out of
    scope, not eligible, overdue re-evaluation, a recorded known prohibition, or a NOT_GRANTED state. An UNCONFIRMED or CONDITIONAL
    permission is not a stop reason, and it is not a grant either: nothing here writes or infers a GRANTED state."""
    # A disabled source is refused for every NEW stage run (collect, process, publish). An article already published while the source
    # was enabled is not touched here: its continued display is judged by permission_gate.display_allowed, a separate question.
    if not source["enabled"]:
        return False, "SOURCE_DISABLED"
    if stage == "collect":
        if source_scope(source) != "IN_SCOPE":
            return False, "OUT_OF_SCOPE"
        if source["eligibility_status"] != "ELIGIBLE":
            return False, "NOT_ELIGIBLE"
        due = source["reeval_due"]
        if not due or date.fromisoformat(due) < _today(now):
            return False, "REEVAL_OVERDUE"
    elif source_scope(source) != "IN_SCOPE":
        return False, "OUT_OF_SCOPE"
    for pro in source["classification"]["known_prohibitions"]:
        if _STAGE_NAME[stage] in pro["stages"]:
            return False, "KNOWN_PROHIBITION"
    stop = evidence_stop(source, _STAGE_NAME[stage], now)
    if stop:
        return False, stop
    ev = source.get("permission_evidence")
    if stale_evidence(ev.get(_STAGE_NAME[stage]) if isinstance(ev, dict) else None, _today(now)) and not conditions_met(source):
        return False, "CONDITIONS_UNSATISFIED"
    key = "automation_permission" if stage == "collect" else ("processing_permission" if stage == "process" else "publication_permission")
    if source[key]["state"] == "NOT_GRANTED" or (stage != "collect" and source[key]["state"] == "NOT_APPLICABLE"):
        return False, "AUTOMATION_PERMISSION_MISSING" if stage == "collect" else "%s_NOT_GRANTED" % stage.upper()
    return True, None


def check_stage(source, stage, now=None):
    """Per-stage permission gate. Returns (ok, reason_code). Permissions are never inferred from each other.
    Entries with a classification follow the collection-first policy (_check_stage_collection_first); entries without one keep the
    permission-first rules below unchanged."""
    if stage not in STAGES:
        raise ValueError("unknown stage %r" % stage)
    if isinstance(source.get("classification"), dict) and not (stage == "collect" and source["method"] == "MANUAL"):
        return _check_stage_collection_first(source, stage, now)
    if stage == "collect":
        if source["method"] == "MANUAL":
            return (True, None) if source["automation_permission"]["state"] == "NOT_APPLICABLE" else (False, "AUTOMATION_NOT_APPLICABLE_REQUIRED")
        if not source["enabled"]:
            return False, "SOURCE_DISABLED"
        if source["eligibility_status"] != "ELIGIBLE":
            return False, "NOT_ELIGIBLE"
        if source["automation_permission"]["state"] not in ("GRANTED", "NOT_APPLICABLE"):
            return False, "AUTOMATION_PERMISSION_MISSING"
        due = source["reeval_due"]
        if not due or date.fromisoformat(due) < _today(now):
            return False, "REEVAL_OVERDUE"
        return True, None
    key = "processing_permission" if stage == "process" else "publication_permission"
    if source[key]["state"] != "GRANTED":
        return False, "%s_NOT_GRANTED" % stage.upper()
    return True, None


def check_manual(source):
    if not source["manual_registration"]["allowed"]:
        return False, "MANUAL_NOT_ALLOWED"
    return True, None
