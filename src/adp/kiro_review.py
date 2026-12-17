"""Phase 2 WP7.2-D: preview eligibility, Gate-Artifact hash binding and the private Human Review Package (synthetic only).

Three controls, all on the Phase 2 path. The AI-DLC Quality Gate (gate.py) and kiro_scope.run_gate_scoped are not changed.

1. Preview eligibility (`preview_eligibility`). Only the verdict PASS allows a preview. REVIEW is refused with GATE_REVIEW_REFUSED,
   BLOCK with GATE_BLOCK, a verdict that is not PASS / REVIEW / BLOCK with GATE_VERDICT_UNKNOWN, and a missing or malformed gate
   result with GATE_MISSING. PARTIAL_SCOPE_DECLARED is not looked at here: it can waive the two package level completeness checks
   inside kiro_scope.run_gate_scoped, and it never turns REVIEW or BLOCK into an allowed preview.
2. Gate-Artifact binding (`bind_gate`, `verify_binding`, `authorize_preview`). A gate result is bound to the exact artifact files it
   judged (sha256 over the canonical per file digests), the prompt generation, the evidence digest, the registry fingerprint and the
   PROCESS / PUBLISH / REDISTRIBUTE permission state of every source. Any difference is a refusal code. An equal hash proves that the
   bytes are the ones that were judged. It is never read as human approval, and no function here can produce an approval.
3. Human Review Package (`build_package`, `validate_package`, `write_package`). Produced for REVIEW and BLOCK too, as diagnostics for
   a human. It is private (never written inside the repository, never under site or data), `publishable` is false, the status is
   PENDING_HUMAN_REVIEW, and approval fields are refused by `validate_package`.

No network, no model. Nothing is written except by `write_package`, to a directory outside the repository.
"""
import hashlib
import json
import os
from datetime import date, datetime, timedelta, timezone

from . import kiro_approval as KAP
from . import kiro_view as KV
from . import permission_gate as PG
from .util import canonical_json, sha256_text

BINDING_SCHEMA = "adp-kiro-gate-binding/v1"
PACKAGE_SCHEMA = "adp-kiro-human-review-package/v1"
PACKAGE_STATE = "PENDING_HUMAN_REVIEW"
PACKAGE_FILE = "human-review-package.json"
PACKAGE_DIR = "private-review"
PERMISSION_STAGES = (PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE)
DEFAULT_VALIDITY_DAYS = 1

GATE_REVIEW_REFUSED = "GATE_REVIEW_REFUSED"
REFUSAL_CODES = ("GATE_REVIEW_REFUSED", "GATE_BLOCK", "GATE_VERDICT_UNKNOWN", "GATE_MISSING")
BINDING_CODES = ("BINDING_MISSING", "BINDING_MALFORMED", "BINDING_SELF_HASH_MISMATCH", "GATE_RESULT_MISMATCH", "ARTIFACT_HASH_MISMATCH",
                 "GATE_STALE", "PROMPT_GENERATION_MISMATCH", "EVIDENCE_MISMATCH", "REGISTRY_MISMATCH", "PERMISSION_REVOKED",
                 "PERMISSION_STATE_CHANGED", "APPROVAL_STALE")
FORBIDDEN_PACKAGE_KEYS = ("approval_token", "approved_by", "approved_at", "approved_record", "approval_id", "human_approved", "site_data",
                          "site_record")


class ReviewError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code
        self.detail = detail


# ------------------------------------------------------------------------------------------------ 1. preview eligibility
def preview_eligibility(gate_result):
    """{allowed, code}. allowed only for verdict PASS. Never reads scope_declaration (PARTIAL_SCOPE_DECLARED exempts nothing)."""
    if not isinstance(gate_result, dict) or not isinstance(gate_result.get("verdict"), str):
        return {"allowed": False, "code": "GATE_MISSING"}
    v = gate_result["verdict"]
    if v == "PASS":
        return {"allowed": True, "code": "PASS"}
    if v == "REVIEW":
        return {"allowed": False, "code": GATE_REVIEW_REFUSED}
    if v == "BLOCK":
        return {"allowed": False, "code": "GATE_BLOCK"}
    return {"allowed": False, "code": "GATE_VERDICT_UNKNOWN"}


# ------------------------------------------------------------------------------------------------ 2. gate artifact binding
def artifact_digest(files):
    """sha256 over {name: sha256(content)} for `files` (name -> str or bytes). Order independent, content and name sensitive."""
    if not isinstance(files, dict) or not files:
        raise ReviewError("ARTIFACT_EMPTY", "no artifact files to hash")
    d = {}
    for name, data in files.items():
        b = data.encode("utf-8") if isinstance(data, str) else data
        if not isinstance(b, bytes):
            raise ReviewError("ARTIFACT_MALFORMED", str(name))
        d[str(name)] = hashlib.sha256(b).hexdigest()
    return sha256_text(canonical_json(d))


def gate_result_digest(gate_result):
    return sha256_text(canonical_json(gate_result))


def permission_state(source_ids, registry, now):
    """{source_id: {STAGE: decision code}} for the stages a published preview needs, plus the ACQUIRE evidence reference."""
    out = {}
    for sid in sorted(set(source_ids)):
        st = {stage: PG.permit(sid, stage, registry, now).code for stage in PERMISSION_STAGES}
        st["ACQUIRE_EVIDENCE"] = KAP.permission_evidence_ref(registry, sid, now)
        out[sid] = st
    return out


def _day(now):
    d = now.astimezone(timezone.utc).date() if isinstance(now, datetime) else now
    if not isinstance(d, date):
        raise ReviewError("NOW_INVALID", "now must be a datetime")
    return d


def _seal(body):
    return dict(body, binding_sha256=sha256_text(canonical_json(body)))


def bind_gate(gate_result, artifact_files, *, prompt_generation, evidence_sha256, registry, source_ids, now,
              validity_days=DEFAULT_VALIDITY_DAYS, approvals=()):
    """Bind `gate_result` to the artifact and its context. approvals: [(budget, approval)] whose digests are recorded and re-verified."""
    if not isinstance(gate_result, dict) or "verdict" not in gate_result:
        raise ReviewError("GATE_MISSING")
    day = _day(now)
    body = {"schema_version": BINDING_SCHEMA, "synthetic": True, "verdict": gate_result["verdict"],
            "reason_codes": sorted(gate_result.get("reason_codes", [])), "gate_result_sha256": gate_result_digest(gate_result),
            "artifact_sha256": artifact_digest(artifact_files), "prompt_generation": prompt_generation, "evidence_sha256": evidence_sha256,
            "registry_fingerprint": KV.registry_fingerprint(registry, now), "permission_state": permission_state(source_ids, registry, now),
            "approval_digests": sorted(a["approval_id"] + ":" + KAP.budget_digest(b) for b, a in approvals),
            "bound_on": day.isoformat(), "valid_until": (day + timedelta(days=validity_days)).isoformat()}
    return _seal(body)


_BINDING_KEYS = {"schema_version", "synthetic", "verdict", "reason_codes", "gate_result_sha256", "artifact_sha256", "prompt_generation",
                 "evidence_sha256", "registry_fingerprint", "permission_state", "approval_digests", "bound_on", "valid_until",
                 "binding_sha256"}


def verify_binding(binding, gate_result, artifact_files, *, prompt_generation, evidence_sha256, registry, now, approvals=()):
    """Sorted refusal codes (empty list = the binding still holds). Never raises on bad input: it returns a code. A pass says the
    bytes, the context and the permissions are the ones that were judged. It says nothing about human approval."""
    if binding is None:
        return ["BINDING_MISSING"]
    if not isinstance(binding, dict) or set(binding) != _BINDING_KEYS or binding.get("schema_version") != BINDING_SCHEMA:
        return ["BINDING_MALFORMED"]
    body = {k: v for k, v in binding.items() if k != "binding_sha256"}
    if sha256_text(canonical_json(body)) != binding["binding_sha256"]:
        return ["BINDING_SELF_HASH_MISMATCH"]
    codes = set()
    try:
        day = _day(now)
        if gate_result_digest(gate_result) != binding["gate_result_sha256"] or \
                (isinstance(gate_result, dict) and gate_result.get("verdict") != binding["verdict"]):
            codes.add("GATE_RESULT_MISMATCH")
        if artifact_digest(artifact_files) != binding["artifact_sha256"]:
            codes.add("ARTIFACT_HASH_MISMATCH")
        if day > date.fromisoformat(binding["valid_until"]) or day < date.fromisoformat(binding["bound_on"]):
            codes.add("GATE_STALE")
        if prompt_generation != binding["prompt_generation"]:
            codes.add("PROMPT_GENERATION_MISMATCH")
        if evidence_sha256 != binding["evidence_sha256"]:
            codes.add("EVIDENCE_MISMATCH")
        fp = KV.registry_fingerprint(registry, now)
        if fp is None or fp != binding["registry_fingerprint"]:
            codes.add("REGISTRY_MISMATCH")
        now_state = permission_state(binding["permission_state"].keys(), registry, now)
        if any(c not in PG.ALLOWED_CODES for st in now_state.values() for k, c in st.items() if k in PERMISSION_STAGES):
            codes.add("PERMISSION_REVOKED")
        if now_state != binding["permission_state"]:
            codes.add("PERMISSION_STATE_CHANGED")
        got = []
        for b, a in approvals:
            try:
                KAP.verify_budget_approval(b, a, registry, now)
            except KAP.ApprovalError:
                codes.add("APPROVAL_STALE")
            try:
                got.append(a["approval_id"] + ":" + KAP.budget_digest(b))
            except (KeyError, TypeError, KAP.ApprovalError):
                codes.add("APPROVAL_STALE")
        if sorted(got) != binding["approval_digests"]:
            codes.add("APPROVAL_STALE")
    except (ReviewError, KeyError, TypeError, ValueError, AttributeError):
        codes.add("BINDING_MALFORMED")
    return sorted(codes)


def authorize_preview(gate_result, binding, artifact_files, **ctx):
    """The one decision a preview writer must ask: eligibility (PASS only) and an intact binding. Fail closed.
    Returns {allowed, codes}; codes lists every refusal. `allowed` is not an approval."""
    el = preview_eligibility(gate_result)
    codes = [] if el["allowed"] else [el["code"]]
    try:
        codes += verify_binding(binding, gate_result, artifact_files, **ctx)
    except Exception:  # fail closed: whatever went wrong, no preview
        codes.append("BINDING_MALFORMED")
    return {"allowed": not codes, "codes": sorted(set(codes))}


# ------------------------------------------------------------------------------------------------ 3. human review package
def _diagnostics(gate_result):
    if not isinstance(gate_result, dict):
        return []
    return [{"id": c.get("id"), "severity": c.get("severity"), "result": c.get("result"), "detail": c.get("detail"), "unit": c.get("unit")}
            for c in gate_result.get("checks", []) if isinstance(c, dict) and c.get("result") in ("FAILED", "WAIVED")]


def build_package(run_id, gate_result, *, binding=None, refusal_codes=(), artifact_sha256=None, items=(), revision_results=(),
                  parity=None, availability=(), source_ids=(), registry=None, now=None, notes=()):
    """Private Human Review Package (a plain dict). Contains diagnostics for a human; contains no approval and no site record."""
    pkg = {"schema_version": PACKAGE_SCHEMA, "synthetic": True, "data_origin": "SYNTHETIC", "run_id": run_id, "state": PACKAGE_STATE,
           "private": True, "publishable": False, "approval": None,
           "gate": {"verdict": gate_result.get("verdict") if isinstance(gate_result, dict) else None,
                    "reason_codes": sorted(gate_result.get("reason_codes", [])) if isinstance(gate_result, dict) else [],
                    "scope_state": ((gate_result or {}).get("scope_declaration") or {}).get("scope_state") if isinstance(gate_result, dict) else None,
                    "waived": ((gate_result or {}).get("scope_declaration") or {}).get("waived", []) if isinstance(gate_result, dict) else [],
                    "result_sha256": gate_result_digest(gate_result) if isinstance(gate_result, dict) else None},
           "preview_refusal_codes": sorted(refusal_codes), "diagnostics": _diagnostics(gate_result), "artifact_sha256": artifact_sha256,
           "binding": binding, "items": sorted(items, key=lambda x: str(x.get("update_id"))),
           "availability": sorted(availability, key=lambda x: str(x.get("update_id"))), "revision_results": list(revision_results),
           "parity": parity, "source_ids": sorted(set(source_ids)),
           "permission_state": permission_state(source_ids, registry, now) if registry is not None and source_ids and now else {},
           "review_checklist": ["confirm each SOURCE_FACT quote against the source", "confirm availability decisions (UNKNOWN is a valid answer)",
                               "review JA/EN parity beyond the structural stub", "decide each REVIEW or BLOCK reason code"],
           "notes": list(notes),
           "statement": "Same hash does not imply human approval. This package approves nothing and is not site data."}
    errs = validate_package(pkg)
    if errs:
        raise ReviewError("PACKAGE_INVALID", errs[0])
    return pkg


def _walk_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _walk_keys(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _walk_keys(v)


def validate_package(pkg):
    """List of problems (empty = valid). Refuses any approval field, a state other than PENDING_HUMAN_REVIEW and a publishable package."""
    if not isinstance(pkg, dict):
        return ["PACKAGE_MALFORMED"]
    errs = []
    if pkg.get("schema_version") != PACKAGE_SCHEMA:
        errs.append("PACKAGE_SCHEMA")
    if pkg.get("state") != PACKAGE_STATE:
        errs.append("PACKAGE_STATE_NOT_PENDING")
    if pkg.get("approval") is not None:
        errs.append("PACKAGE_HAS_APPROVAL")
    if pkg.get("private") is not True or pkg.get("publishable") is not False:
        errs.append("PACKAGE_NOT_PRIVATE")
    if pkg.get("data_origin") != "SYNTHETIC" or pkg.get("synthetic") is not True:
        errs.append("PACKAGE_NOT_SYNTHETIC")
    bad = sorted({k for k in _walk_keys(pkg) if k in FORBIDDEN_PACKAGE_KEYS})
    if bad:
        errs.append("PACKAGE_FORBIDDEN_KEYS:" + ",".join(bad))
    return errs


def _inside(path, base):
    path, base = os.path.realpath(path), os.path.realpath(base)
    return path == base or path.startswith(base + os.sep)


def write_package(out_dir, repo, pkg):
    """Write the package to <out_dir>/private-review/<run_id>/human-review-package.json. Refused inside the repository (so never under
    site/ or data/), for an invalid package, and for a run id that is not a plain name. Returns the path."""
    errs = validate_package(pkg)
    if errs:
        raise ReviewError("PACKAGE_INVALID", errs[0])
    rid = pkg.get("run_id")
    if not isinstance(rid, str) or not rid or rid in (".", "..") or any(c in rid for c in "/\\\0"):
        raise ReviewError("RUN_ID_INVALID", str(rid))
    d = os.path.join(out_dir, PACKAGE_DIR, rid)
    if _inside(d, repo) or _inside(repo, d):
        raise ReviewError("PACKAGE_PATH_INSIDE_REPO", d)
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, PACKAGE_FILE)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(pkg, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    return p
