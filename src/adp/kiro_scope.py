"""Phase 2 WP4: scoped declaration, PARTIAL_SCOPE_DECLARED, coverage report, publication contract, scoped gate wrapper.

Implements docs/design/phase-2/wp1-1/completeness-design.md sections 3 to 6 (see docs/design/phase-2/wp4/design.md).
Two measures are kept apart: completeness of the approved scope, and coverage of the whole product. A declaration never
enables a source, never changes the Quality Gate (src/adp/gate.py is not edited, LOCKED_BLOCK is unchanged) and never
turns a partial package into COMPLETE. `run_gate_scoped` runs the unchanged gate first and may only mark two package level
completeness findings as WAIVED, under all the conditions below. Any doubt leaves the gate result as it is (fail closed).

Approval provenance (known limit): `declaration_digest` and `approve()` detect edits after approval. They do not authenticate
the approver, because `approved_by` is a free string and the digest is computed from the declaration itself. A declaration
must therefore be loaded only from a reviewed committed path (the approval workflow is an open human decision). Do not accept
a declaration from a request, a plan or any caller controlled input.
"""
import contextlib
import os
import re
import sys
from datetime import date

from . import gate as G
from . import kiro_division as KD
from . import permission_gate as PG
from . import schema
from .adapters import EXHAUSTIVE_SCOPES
from .util import REPO_ROOT, canonical_json, read_json, sha256_text

DECLARATION_SCHEMA = "adp-kiro-scope-declaration/v1"
DECLARATION_SCHEMA_FILE = "kiro-scope-declaration.schema.json"
POLICY_SCHEMA = "adp-kiro-scope-policy/v1"
POLICY_SCHEMA_FILE = "kiro-scope-policy.schema.json"
POLICY_APPROVED, POLICY_PROPOSAL = "APPROVED", "PROPOSAL_NOT_APPROVED"
EVALUATION_SCHEMA = "adp-kiro-scope-evaluation/v1"
CONTRACT_SCHEMA = "adp-kiro-publication-contract/v1"
PARTIAL_SCOPE_DECLARED = "PARTIAL_SCOPE_DECLARED"
NO_DECLARATION, DECLARATION_INVALID = "NO_DECLARATION", "DECLARATION_INVALID"
UNSUPPORTED_REASONS = ("NO_SOURCE", "TERMS_UNCONFIRMED", "CLASS_UNKNOWN", "NOT_YET_BUILT")
WINDOW_BASES = ("APPROVED_BACKFILL", "INCREMENTAL_FROM_BASELINE")  # a feed alone never proves a window (backfill-design.md)
REQUIRED_STAGES = (PG.STAGE_ACQUIRE, PG.STAGE_PROCESS, PG.STAGE_PUBLISH)
COVERED, NOT_COVERED, UNSUPPORTED_DECLARED, UNKNOWN = "COVERED", "NOT_COVERED", "UNSUPPORTED_DECLARED", "UNKNOWN"
NOT_COMPLETE_SENTENCE = "This list is not a complete record of Kiro changes."
WAIVER = "PARTIAL_SCOPE_DECLARED"
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_PARTIAL_DETAIL = "package_state=COLLECTION_PARTIAL"
_RECORDS_DETAIL = "records present although package_state=COLLECTION_PARTIAL"


def _d(v):
    try:
        return date.fromisoformat(v) if isinstance(v, str) and _DATE_RE.match(v) else None
    except ValueError:
        return None


def _day(now):
    if now is None:
        from .util import utc_now
        now = utc_now()
    return now.date() if hasattr(now, "date") else now


# ------------------------------------------------------------------------------------------------- declaration

def _base_blocks(report):
    """Reason string when the overall collection state forbids a scoped declaration, else None.

    Overall COLLECTION_PARTIAL alone does not block: it is what a package with divisions that have no source (NOT_COVERED, declared
    unsupported) always reports, and the Quality Gate waiver does not turn it into COMPLETE or PASS. What does block: a base state other
    than COMPLETE or COLLECTION_PARTIAL (no healthy required source, or nothing enabled), and a package wide REQUIRED source that is not OK
    (it cannot be attributed to a division). A failed or truncated required source inside an approved division makes that division not
    COMPLETE, which blocks through IN_SCOPE_NOT_COMPLETE."""
    base = report["base_package_state"]
    if base == "COMPLETE":
        return None
    if base != "COLLECTION_PARTIAL":
        return "base package state %s: a source failure or partial source is not waivable" % base
    bad = sorted(s for s, v in report.get("package_wide_sources", {}).items() if v.get("role") == "REQUIRED" and v.get("status") != "OK")
    if bad:
        return "package wide required source not OK: %s" % ",".join(bad)[:80]
    return None


def declaration_digest(decl):
    """SHA-256 of the canonical JSON of everything except `digest` and `approval`."""
    return sha256_text(canonical_json({k: v for k, v in decl.items() if k not in ("digest", "approval")}))


def approve(decl, approved_by, approved_at):
    """Test and tooling helper: sets the digest and binds an approval to it. A human decision is still needed in real use."""
    out = {k: v for k, v in decl.items() if k not in ("digest", "approval")}
    out["digest"] = declaration_digest(out)
    out["approval"] = {"approved_by": approved_by, "approved_at": approved_at, "digest": out["digest"]}
    return out


def _report_shape_ok(report):
    if not isinstance(report, dict) or not isinstance(report.get("divisions"), dict) or not isinstance(report.get("base_package_state"), str):
        return False
    if not isinstance(report.get("package_wide_sources", {}), dict):
        return False
    return all(isinstance(d, dict) and isinstance(d.get("sources"), dict) and isinstance(d.get("collection_state"), str)
               and all(isinstance(v, dict) and "status" in v for v in d["sources"].values()) for d in report["divisions"].values())


# Test seam only (WP7.1). There is no module global to assign: the replacement lives in a closure and is reachable only through the
# context manager `_testing_permit(fn)`, which refuses (TestHookError TEST_HOOK_OUTSIDE_PYTEST) unless pytest is imported AND a pytest
# test is running (PYTEST_CURRENT_TEST). The same condition is checked again each time the hook would be used, so a hook left active
# outside a test fails closed instead of permitting. `_testing_permit(None)` pushes "use the real gate" (nested real-gate tests).
# Residual risk: in-process Python can always monkeypatch this module (for example replace `_permit_fn` or PG.permit); this seam
# only removes the accidental and single-assignment paths. A test pins that nothing outside tests/ references it.
TEST_HOOK_OUTSIDE_PYTEST, TEST_HOOK_INVALID = "TEST_HOOK_OUTSIDE_PYTEST", "TEST_HOOK_INVALID"
TEST_HOOK_CODES = (TEST_HOOK_OUTSIDE_PYTEST, TEST_HOOK_INVALID)


class TestHookError(RuntimeError):
    """Not a ValueError/KeyError/TypeError/OSError, so none of this module's fail-closed `except` blocks turns it into a result."""
    __test__ = False  # not a pytest test class

    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def _make_test_hook():
    stack, uses = [], []

    def in_pytest():
        return "pytest" in sys.modules and bool(os.environ.get("PYTEST_CURRENT_TEST"))

    @contextlib.contextmanager
    def testing_permit(fn):
        if not in_pytest():
            raise TestHookError(TEST_HOOK_OUTSIDE_PYTEST, "the permit test hook is usable only inside a running pytest test")
        if fn is not None and not callable(fn):
            raise TestHookError(TEST_HOOK_INVALID, "hook must be callable or None")
        stack.append(fn)
        uses.append(os.environ.get("PYTEST_CURRENT_TEST", "")[:200])
        try:
            yield
        finally:
            stack.pop()

    def active():
        if not stack:
            return None
        if not in_pytest():
            raise TestHookError(TEST_HOOK_OUTSIDE_PYTEST, "a permit test hook is active outside a running pytest test")
        return stack[-1]

    return testing_permit, active, lambda: len(uses)


_testing_permit, _active_test_hook, _testing_permit_uses = _make_test_hook()
del _make_test_hook


def _permit_fn(reg, now):
    hook = _active_test_hook()
    if hook is not None:
        return hook
    return lambda sid, stage: PG.permit(sid, stage, reg, now)


def validate_declaration(decl, report, reg=None, now=None):
    """Returns [(code, detail)] (empty means valid). `report` is the adp-division-report/v1 of the same package."""
    if not isinstance(decl, dict):
        return [("DECLARATION_SHAPE", "not an object")]
    errs = [("DECLARATION_SCHEMA", e) for e in schema.validate(decl, DECLARATION_SCHEMA_FILE)]
    if errs or report is None:
        return errs or [("REPORT_MISSING", "no division report")]
    if not _report_shape_ok(report):
        return [("REPORT_SHAPE", "division report is malformed")]
    permit = _permit_fn(reg, now)
    divs = report["divisions"]
    universe = set(KD.ITEMS) | set(divs)

    # approval, digest, expiry
    if decl["digest"] != declaration_digest(decl):
        errs.append(("DIGEST_MISMATCH", "declaration changed after the digest was set"))
    ap = decl.get("approval")
    if not isinstance(ap, dict) or not ap.get("approved_by", "").strip():
        errs.append(("APPROVAL_MISSING", "approval with approved_by is required"))
    elif ap.get("digest") != declaration_digest(decl):
        errs.append(("APPROVAL_DIGEST_MISMATCH", "approval is bound to another digest"))
    today = _day(now)
    until, declared = _d(decl["valid_until"]), _d(decl["declared_at"])
    if until is None or declared is None or until < declared:
        errs.append(("DECLARATION_DATES", "declared_at and valid_until must be dates, valid_until not before declared_at"))
    elif until < today:
        errs.append(("DECLARATION_EXPIRED", "valid_until %s" % decl["valid_until"]))

    # package snapshot: a new division or source needs re-approval
    snap = {k: sorted(v) for k, v in decl["package_snapshot"].items()}
    cur = {k: sorted(v["sources"]) for k, v in divs.items()}
    if snap != cur:
        errs.append(("PACKAGE_CHANGED", "divisions or sources differ from the approved snapshot"))
    why = _base_blocks(report)
    if why:
        errs.append(("BASE_NOT_COMPLETE", why))

    # partition of items
    approved = [a["division"] for a in decl["approved_scope"]]
    unsupported = [u["item"] for u in decl["declared_unsupported"]]
    seen = {}
    for item in sorted(set(approved)) + unsupported:
        seen[item] = seen.get(item, 0) + 1
    for item, n in sorted(seen.items()):
        if item not in universe:
            errs.append(("ITEM_UNKNOWN", item[:40]))
        elif n > 1:
            errs.append(("ITEM_DUPLICATED", item))
    for item in sorted(universe - set(seen)):
        errs.append(("ITEM_OMITTED", item))
    for u in decl["declared_unsupported"]:
        if u["reason_code"] not in UNSUPPORTED_REASONS:
            errs.append(("UNSUPPORTED_REASON", "%s: %s" % (u["item"], u["reason_code"][:40])))
        if _d(u["review_date"]) is None:
            errs.append(("UNSUPPORTED_REVIEW_DATE", u["item"]))

    # approved scope
    per_div = {}
    for a in decl["approved_scope"]:
        div, sid, w = a["division"], a["source_id"], a["window"]
        per_div.setdefault(div, set()).add(sid)
        if div not in divs:
            errs.append(("ITEM_NOT_A_DIVISION", div))
            continue
        if divs[div]["collection_state"] != "COMPLETE":
            errs.append(("IN_SCOPE_NOT_COMPLETE", "%s: %s" % (div, divs[div]["collection_state"])))
        src = divs[div]["sources"].get(sid)
        if src is None:
            errs.append(("SOURCE_NOT_IN_DIVISION", "%s: %s" % (div, sid)))
            continue
        if src["status"] != "OK":
            errs.append(("SOURCE_NOT_OK", "%s: %s %s" % (div, sid, src["status"])))
        for st in REQUIRED_STAGES:
            dec = permit(sid, st)
            if not getattr(dec, "allowed", False):
                errs.append(("SOURCE_PERMISSION_NOT_PERMITTED", "%s %s: %s" % (sid, st, getattr(dec, "code", "DENIED"))))
        if w["basis"] not in WINDOW_BASES:
            errs.append(("WINDOW_BASIS_INVALID", "%s: %s" % (sid, w["basis"][:40])))
        wf, wt = _d(w["from"]), _d(w["to"])
        if wf is None or wt is None or wf > wt:
            errs.append(("WINDOW_INVALID", sid))
    for div, sids in sorted(per_div.items()):
        # Every required source of the division is named. An AUXILIARY source (an alternate path, or a disabled optional source) may be left
        # out; one that is named must be OK (SOURCE_NOT_OK above). A record that uses an unnamed source is out of scope (records_in_scope).
        if div in divs and not {s for s, v in divs[div]["sources"].items() if v.get("role") != "AUXILIARY"} <= sids:
            errs.append(("SOURCE_OMITTED", "%s: approved scope must name every required source of the division" % div))
    return errs


# ----------------------------------------------------------------------------------------------- evaluation

def evaluate_scope(decl, report, reg=None, now=None):
    """Scope state and the separate scope completeness and product coverage measures."""
    errs = [] if decl is None else validate_declaration(decl, report, reg, now)
    if not _report_shape_ok(report):
        report = None
    valid = decl is not None and not errs
    divs = (report or {}).get("divisions", {})
    universe = [i for i in KD.ITEMS] + sorted(set(divs) - set(KD.ITEMS))
    approved = {a["division"] for a in decl["approved_scope"]} if valid else set()
    unsupported = {u["item"] for u in decl["declared_unsupported"]} if valid else set()
    items = {}
    for i in universe:
        if i in unsupported:
            items[i] = UNSUPPORTED_DECLARED
        elif i in divs:
            items[i] = COVERED if divs[i]["collection_state"] == "COMPLETE" else NOT_COVERED
        else:
            items[i] = UNKNOWN
    counts = {s: sum(1 for v in items.values() if v == s) for s in (COVERED, NOT_COVERED, UNSUPPORTED_DECLARED, UNKNOWN)}
    state = NO_DECLARATION if decl is None else (PARTIAL_SCOPE_DECLARED if valid else DECLARATION_INVALID)
    if valid:
        scope = "COMPLETE" if all(divs[i]["collection_state"] == "COMPLETE" for i in approved) else "NOT_COMPLETE"
    else:
        scope = "NOT_DECLARED"
    base_state = (report or {}).get("package_state", "NOT_ENABLED")
    # Only a valid declaration with at least one declared unsupported item changes the label, and only to a non-COMPLETE state.
    package_state = PARTIAL_SCOPE_DECLARED if valid and unsupported else base_state
    return {"schema_version": EVALUATION_SCHEMA, "scope_state": state, "package_state": package_state,
            "base_package_state": base_state, "errors": [list(e) for e in errs],
            "scope_completeness": {"state": scope, "approved_items": sorted(approved)},
            "product_coverage": {"items": items, "counts": counts,
                                 "all_products_complete": bool(universe) and all(v == COVERED for v in items.values())
                                 and bool((report or {}).get("package_complete"))},
            "declaration_digest": decl.get("digest") if valid else None}


def verify_coverage_report(coverage, decl):
    """A declared unsupported item must never appear as COVERED (completeness-design.md section 3, condition 5)."""
    declared = {u["item"] for u in decl.get("declared_unsupported", [])}
    errs = [("DECLARED_ITEM_COUNTED_COVERED", i) for i in sorted(declared) if coverage["items"].get(i) == COVERED]
    n = sum(1 for v in coverage["items"].values() if v == COVERED)
    if coverage["counts"].get(COVERED) != n:
        errs.append(("COVERED_COUNT_MISMATCH", "%s vs %s" % (coverage["counts"].get(COVERED), n)))
    if coverage.get("all_products_complete") and any(v != COVERED for v in coverage["items"].values()):
        errs.append(("ALL_COMPLETE_WITH_UNCOVERED_ITEM", "all_products_complete is true"))
    return errs


# ---------------------------------------------------------------------------------- public statement, contract

def public_statement(decl):
    """Data for the public statement (WP7 renders it). Built from an approved declaration only."""
    return {"approved_scope": [{"division": a["division"], "source_id": a["source_id"], "window": dict(a["window"])}
                               for a in decl["approved_scope"]],
            "declared_unsupported": [{"item": u["item"], "reason_code": u["reason_code"], "review_date": u["review_date"]}
                                     for u in decl["declared_unsupported"]],
            "declared_at": decl["declared_at"], "valid_until": decl["valid_until"], "statement_ref": decl["public_statement_ref"],
            "sentence": NOT_COMPLETE_SENTENCE}


def publication_contract(evaluation, decl):
    """Explicit contract for publishing partial scope. `allowed` only says the package level completeness check may be
    waived; every other Quality Gate check still applies."""
    ok = evaluation["scope_state"] == PARTIAL_SCOPE_DECLARED
    return {"schema_version": CONTRACT_SCHEMA, "allowed": ok, "package_state": evaluation["package_state"],
            "waivable_checks": ["completeness.partial", "completeness.failed (records present although COLLECTION_PARTIAL)"] if ok else [],
            "all_other_checks_apply": True, "locked_checks_unchanged": True,
            "requires": ["valid approved declaration loaded from a reviewed committed path (approval is not authenticated by the code)", "base package state COMPLETE (no source failure)", "every record division and date in approved scope, derived from the records and plan on disk",
                         "public statement shown next to the data", "run through run_gate_scoped, never through a flag in plan.json"],
            "public_statement": public_statement(decl) if ok else None}


def records_in_scope(run_dir, plan, decl, report):
    """Scope of every record, derived from the run on disk. Returns [(code, detail)].

    A record's sources come from its own `source_references` and from its plan candidate `source_ids`; its division comes
    from the division report (the owner of each source). Every one of those sources must be approved, and the record's
    published date must be inside the window of each of them. Nothing is read from the caller. A record that cannot be read,
    has no plan candidate or has no source is out of scope."""
    errs = []
    approved = {}
    for a in decl["approved_scope"]:
        approved[a["source_id"]] = (a["division"], a["window"])
    owner = {s: did for did, d in report["divisions"].items() for s in d["sources"]}
    cands = {}
    for c in plan["candidates"]:
        if isinstance(c, dict) and isinstance(c.get("update_id"), str):
            cands[c["update_id"]] = c

    def sources_ok(sids, who):
        if not isinstance(sids, list) or not sids:
            return [("RECORD_OUT_OF_SCOPE", "%s: no source" % who)]
        bad = [x for x in sids if not isinstance(x, str) or x not in approved or owner.get(x) != approved[x][0]]
        return [("RECORD_OUT_OF_SCOPE", "%s: source not approved" % who)] if bad else []

    for c in plan["candidates"]:  # a candidate with an unapproved source blocks even without a record file
        errs += sources_ok(c.get("source_ids") if isinstance(c, dict) else None, "candidate")
    upd = os.path.join(os.path.abspath(run_dir), "updates")
    stems = [f[:-5] for f in sorted(os.listdir(upd)) if f.endswith(".json")] if os.path.isdir(upd) else []
    for uid in stems:
        try:
            rec = read_json(os.path.join(upd, uid + ".json"))
        except (OSError, ValueError):
            errs.append(("RECORD_UNREADABLE", uid))
            continue
        refs = rec.get("source_references") if isinstance(rec, dict) else None
        sids = [r.get("source_id") if isinstance(r, dict) else None for r in refs] if isinstance(refs, list) else None
        found = sources_ok(sids, uid)
        if uid not in cands or rec.get("update_id") != uid:
            found.append(("RECORD_OUT_OF_SCOPE", "%s: not in plan" % uid))
        else:
            found += sources_ok(cands[uid].get("source_ids"), uid)
        if found:
            errs += [(c, "%s" % d) for c, d in found]
            continue
        pd = rec.get("published_date")
        d = _d(pd.get("value") if isinstance(pd, dict) else None)
        for sid in set(sids) | set(cands[uid]["source_ids"]):
            w = approved[sid][1]
            if d is None or not _d(w["from"]) <= d <= _d(w["to"]):
                errs.append(("RECORD_OUT_OF_WINDOW", uid))
                break
    return errs


def report_matches_plan(plan, report, decl):
    """The report must describe the run on disk: same sources with the same status, and the same package state. Returns a
    reason string or None."""
    req = {r["source_id"]: r for r in plan["source_completeness"]["required"]}
    for r in plan["source_completeness"].get("auxiliary", []):
        if isinstance(r, dict) and isinstance(r.get("source_id"), str):
            req.setdefault(r["source_id"], r)
    rep = {}
    for d in report["divisions"].values():
        if any(s in rep for s in d["sources"]):
            return "REPORT_SOURCE_IN_MULTIPLE_DIVISIONS"  # a source belongs to exactly one division (WP4 review v2 minor 1)
        rep.update({s: v["status"] for s, v in d["sources"].items()})
    pkg = report.get("package_wide_sources", {})
    if any(s in rep for s in pkg):
        return "REPORT_SOURCE_IN_DIVISION_AND_PACKAGE_WIDE"  # a source is either in one division or package wide, never both
    rep.update({s: v["status"] for s, v in pkg.items()})
    if set(req) != set(rep) or any(req[s]["status"] != rep[s] for s in req):
        return "REPORT_NOT_FOR_THIS_RUN"
    if report.get("package_state") != plan.get("package_state") or _base_blocks(report):
        return "REPORT_NOT_FOR_THIS_RUN"
    return None


# ------------------------------------------------------------------------------------------------ scoped gate

DECLARATION_FILE = "scope-declaration.json"
_PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")


def _make_declaration_seam():
    """Test seam for the committed declaration (same guard as the permit hook): usable only while a pytest test runs, checked again on use."""
    stack = []

    def in_pytest():
        return "pytest" in sys.modules and bool(os.environ.get("PYTEST_CURRENT_TEST"))

    @contextlib.contextmanager
    def testing_declaration(decl):
        if not in_pytest():
            raise TestHookError(TEST_HOOK_OUTSIDE_PYTEST, "the declaration test seam is usable only inside a running pytest test")
        if not isinstance(decl, dict):
            raise TestHookError(TEST_HOOK_INVALID, "declaration must be an object")
        stack.append(canonical_json(decl))
        try:
            yield
        finally:
            stack.pop()

    def active():
        if not stack:
            return None
        if not in_pytest():
            raise TestHookError(TEST_HOOK_OUTSIDE_PYTEST, "a declaration test seam is active outside a running pytest test")
        import json
        return json.loads(stack[-1])

    return testing_declaration, active


_testing_declaration, _active_test_declaration = _make_declaration_seam()
del _make_declaration_seam


def committed_declaration(package):
    """The approved scope declaration of a package, loaded only from the reviewed committed path packages/<package>/scope-declaration.json.
    None when there is none (the shipped state: no human has approved a Kiro scope yet). An unreadable file gives {} (an invalid declaration,
    so no waiver). Never read from a run directory, a plan or a request."""
    if not isinstance(package, str) or not _PACKAGE_RE.match(package):
        return None
    seam = _active_test_declaration()
    if seam is not None:
        return seam if seam.get("package") == package else None
    p = os.path.join(str(REPO_ROOT), "packages", package, DECLARATION_FILE)
    if not os.path.isfile(p):
        return None
    try:
        d = read_json(p)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


# ---------------------------------------------------------------------------------- base policy (WP8b B2)
# A human approves a base policy once: package, divisions, sources, collection windows and the declared unsupported items. The declaration
# of each run is generated from it and verified against the actual fetch results by validate_declaration, so no per-run human approval is
# needed. Generation copies the approved policy and nothing else: it reads no report and no fetch result, so it can never widen the scope.
# A new division, a new source or an unnamed required source in the run makes validate_declaration fail (PACKAGE_CHANGED, ITEM_OMITTED,
# SOURCE_OMITTED) until a human approves a new policy. The approval is as unauthenticated as a declaration approval (see the module docstring).

POLICY_FILE = "scope-policy.json"  # the proposal packages/<package>/scope-policy.proposal.json is never read by the pipeline


def policy_digest(policy):
    """SHA-256 of the canonical JSON of everything except `digest` and `approval`."""
    return sha256_text(canonical_json({k: v for k, v in policy.items() if k not in ("digest", "approval")}))


def approve_policy(policy, approved_by, approved_at):
    """Test and tooling helper: marks the policy APPROVED, sets the digest and binds an approval to it. Real use needs a real human decision."""
    out = {k: v for k, v in policy.items() if k not in ("digest", "approval")}
    out["status"] = POLICY_APPROVED
    out["digest"] = policy_digest(out)
    out["approval"] = {"approved_by": approved_by, "approved_at": approved_at, "digest": out["digest"]}
    return out


def validate_policy(policy, now=None):
    """Returns [(code, detail)]: shape, approval status, digest, approver, dates. Does not look at any run (see validate_declaration)."""
    if not isinstance(policy, dict):
        return [("POLICY_SHAPE", "not an object")]
    errs = [("POLICY_SCHEMA", e) for e in schema.validate(policy, POLICY_SCHEMA_FILE)]
    if errs:
        return errs
    if policy["status"] != POLICY_APPROVED:
        errs.append(("POLICY_NOT_APPROVED", "status %s" % policy["status"]))
    ap = policy.get("approval")
    if policy.get("digest") != policy_digest(policy):
        errs.append(("POLICY_DIGEST_MISMATCH", "policy changed after the digest was set or no digest"))
    if not isinstance(ap, dict) or not str(ap.get("approved_by", "")).strip():
        errs.append(("POLICY_APPROVAL_MISSING", "approval with approved_by is required"))
    elif ap.get("digest") != policy_digest(policy):
        errs.append(("POLICY_APPROVAL_DIGEST_MISMATCH", "approval is bound to another digest"))
    until, declared = _d(policy["valid_until"]), _d(policy["declared_at"])
    if until is None or declared is None or until < declared:
        errs.append(("POLICY_DATES", "declared_at and valid_until must be dates, valid_until not before declared_at"))
    elif until < _day(now):
        errs.append(("POLICY_EXPIRED", "valid_until %s" % policy["valid_until"]))
    return errs


def generate_declaration(policy, now=None):
    """(declaration, errors). The per-run scope declaration derived from an approved policy. The result is exactly the approved scope, with
    the policy's snapshot (not the run's), so validate_declaration compares it with what the run actually found. On any policy error the
    declaration is None. The approval block names the policy's approver and is bound to the generated digest; derived_from_policy names the
    policy digest."""
    errs = validate_policy(policy, now)
    if errs:
        return None, errs
    decl = {"schema_version": DECLARATION_SCHEMA, "package": policy["package"], "declared_at": policy["declared_at"], "valid_until": policy["valid_until"],
            "package_snapshot": {k: sorted(v) for k, v in policy["package_snapshot"].items()},
            "approved_scope": [{"division": a["division"], "source_id": a["source_id"], "window": dict(a["window"])} for a in policy["approved_scope"]],
            "declared_unsupported": [dict(u) for u in policy["declared_unsupported"]],
            "public_statement_ref": policy["public_statement_ref"], "derived_from_policy": policy["digest"]}
    decl["digest"] = declaration_digest(decl)
    decl["approval"] = {"approved_by": policy["approval"]["approved_by"], "approved_at": policy["approval"]["approved_at"], "digest": decl["digest"]}
    return decl, []


def committed_policy(package):
    """The approved base policy of a package, loaded only from packages/<package>/scope-policy.json (never the .proposal.json file, never a
    run directory). None when there is none (the shipped state). An unreadable file gives {} (an invalid policy, so no declaration)."""
    if not isinstance(package, str) or not _PACKAGE_RE.match(package):
        return None
    p = os.path.join(str(REPO_ROOT), "packages", package, POLICY_FILE)
    if not os.path.isfile(p):
        return None
    try:
        d = read_json(p)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def declaration_for_package(package, now=None):
    """The declaration the gate uses: a committed per-run declaration when one exists (unchanged behavior), else one generated from the
    committed approved policy, else None (no waiver). A policy that is present but not valid gives {} (invalid declaration, no waiver)."""
    decl = committed_declaration(package)
    if decl is not None:
        return decl
    policy = committed_policy(package)
    if policy is None:
        return None
    decl, errs = generate_declaration(policy, now)
    return decl if not errs else {}


def run_division_report(run_dir):
    """The adp-division-report/v1 the run wrote next to its gate directory (<out>/prepare-summary.json `divisions`, gate directory <out>/run).
    It is not trusted on its own: report_matches_plan binds it to the plan of the run. None when absent or malformed."""
    p = os.path.join(os.path.dirname(os.path.abspath(run_dir)), "prepare-summary.json")
    try:
        rep = read_json(p).get("divisions")
    except (OSError, ValueError, AttributeError):
        return None
    return rep if _report_shape_ok(rep) else None


def gate_for_run(run_dir, reg, config=None, published=None, open_prs=None, now=None):
    """The Quality Gate of a run directory. Without a committed declaration or an approved committed scope policy for the plan's package this is exactly gate.run_gate. With one,
    run_gate_scoped: the unchanged gate first, then at most the two package level completeness waivers under every condition of
    _not_waivable (valid approved declaration, required sources of the approved divisions healthy and exhaustive, report bound to the
    plan, every record in the approved scope and window). Overall COLLECTION_PARTIAL is never turned into COMPLETE."""
    try:
        pkg = read_json(os.path.join(os.path.abspath(run_dir), "plan.json")).get("package")
    except (OSError, ValueError, AttributeError):
        pkg = None
    decl = declaration_for_package(pkg, now)
    if decl is None:
        return G.run_gate(run_dir, reg, config, published, open_prs, now)
    return run_gate_scoped(run_dir, reg, decl, run_division_report(run_dir), config, published, open_prs, now)


def _verdict(checks):
    failed = [c for c in checks if c["result"] == "FAILED" and c["severity"] != G.WARNING]
    if any(c["severity"] == G.BLOCK for c in failed):
        return "BLOCK"
    return "REVIEW" if failed else "PASS"


def run_gate_scoped(run_dir, reg, decl, report, config=None, published=None, open_prs=None, now=None):
    """The unchanged gate, then at most two package level waivers. Without a declaration the gate result is returned as is."""
    res = G.run_gate(run_dir, reg, config, published, open_prs, now)
    if decl is None:
        return res
    ev = evaluate_scope(decl, report, reg, now)
    info = {"scope_state": ev["scope_state"], "applied": False, "waived": [], "reason": None,
            "declaration_digest": decl.get("digest") if isinstance(decl, dict) else None, "scope_errors": ev["errors"]}
    # Scope is derived from the run on disk and the report is bound to it: no caller supplied record scope.
    out = dict(res)
    out["scope_declaration"] = info
    reason = _not_waivable(run_dir, ev, decl, report)
    if reason:
        info["reason"] = reason
        return out
    checks = [dict(c) for c in res["checks"]]
    for c in checks:
        if c["result"] == "FAILED" and ((c["id"] == "completeness.partial" and c["detail"] == _PARTIAL_DETAIL) or
                                        (c["id"] == "completeness.failed" and c["detail"] == _RECORDS_DETAIL)):
            c["result"], c["waiver"] = "WAIVED", WAIVER
            info["waived"].append(c["id"])
    info["applied"] = bool(info["waived"])
    out["checks"] = checks
    out["verdict"] = _verdict(checks)
    out["reason_codes"] = sorted({c["id"] for c in checks if c["result"] == "FAILED" and c["severity"] != G.WARNING})
    return out


def _plan_shape_ok(plan):
    if not isinstance(plan, dict) or not isinstance(plan.get("candidates"), list):
        return False
    sc = plan.get("source_completeness")
    if not isinstance(sc, dict) or not isinstance(sc.get("required"), list):
        return False
    return all(isinstance(r, dict) and isinstance(r.get("source_id"), str) and "status" in r for r in sc["required"])


def _not_waivable(run_dir, ev, decl, report):
    """Returns a reason string when the waiver must not apply, or None. Never raises on a malformed plan."""
    if ev["scope_state"] != PARTIAL_SCOPE_DECLARED:
        return "DECLARATION_NOT_VALID"
    try:
        plan = read_json(os.path.join(os.path.abspath(run_dir), "plan.json"))
    except (OSError, ValueError):
        return "PLAN_UNREADABLE"
    if not _plan_shape_ok(plan):
        return "PLAN_UNREADABLE"
    if plan.get("package") != decl["package"]:
        return "PACKAGE_MISMATCH"
    if plan.get("package_state") != "COLLECTION_PARTIAL":
        return "PLAN_STATE_NOT_PARTIAL"
    req = plan["source_completeness"]["required"]
    if not req:
        return "REQUIRED_SOURCE_NOT_HEALTHY"
    # A required source must be healthy and exhaustive when it belongs to an approved division or is package wide. A required source of a
    # division declared unsupported is not part of the approved scope (its division is NOT_COVERED or not COMPLETE in the report).
    owner = {s: d for d, v in report["divisions"].items() for s in v["sources"]}
    approved_divs = {a["division"] for a in decl["approved_scope"]}
    for r in req:
        if owner.get(r["source_id"]) not in approved_divs and r["source_id"] in owner:
            continue
        if r["status"] != "OK" or (r.get("scope") is not None and r["scope"] not in EXHAUSTIVE_SCOPES):
            return "REQUIRED_SOURCE_NOT_HEALTHY"
    if not any(r["status"] == "OK" for r in req):
        return "REQUIRED_SOURCE_NOT_HEALTHY"
    known = {s for d in report["divisions"].values() for s in d["sources"]} | set(report.get("package_wide_sources", {}))
    if any(r["source_id"] not in known for r in req):
        return "PLAN_SOURCE_UNKNOWN_TO_REPORT"
    why = report_matches_plan(plan, report, decl)
    if why:
        return why
    # An approved source is a source of this run: a required one, or an auxiliary one the report shows OK (validate_declaration SOURCE_NOT_OK).
    ids = {r["source_id"] for r in req} | {r.get("source_id") for r in plan["source_completeness"].get("auxiliary") or [] if isinstance(r, dict)}
    if any(a["source_id"] not in ids for a in decl["approved_scope"]):
        return "APPROVED_SOURCE_NOT_IN_PLAN"
    try:
        if records_in_scope(run_dir, plan, decl, report):
            return "RECORD_OUT_OF_SCOPE"
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return "RECORD_OUT_OF_SCOPE"
    return None
