"""Revision generation contract (Phase 1.1 semantic closure, WP3).

LEGACY, read-only (architecture simplification, Option B): no production path imports this module. New revisions are ordinary Git commits
reviewed in a PR. It stays only because the frozen legacy reader re-verifies the stored historical revision candidates with it.

A revision candidate is a limited edit of a parent record. This module is the only supported way to turn an edited record into a
candidate that can be shown for human review. It never bypasses a hash check; every step recomputes instead of trusting a stored value.

What `generate_revision` does:
  1. verifies the parent: its agent text still equals the digest it carries (the same check as the Quality Gate analysis.agentic check),
     and records the Parent Record Hash and the Parent Review Digest (adp.publish_check.approved_review_digest);
  2. recomputes the revised agent-text digest (adp.analysis.analysis_digest), stamps the CURRENT prompt contract generation, and sets
     source_metadata.content_revision (is_new_analysis false, reanalysis_run false, human_approved false, base_output_sha256 kept);
  3. derives the claim level before/after list by comparing parent and revision (it is computed, not supplied by the caller);
  4. runs the Candidate Gate (adp.candidate_gate.run_candidate_gate) on the result straight away. The gate is never weakened or skipped:
     a candidate whose verdict is BLOCK has `proceed` false and `write_revision` refuses to write it;
  5. seals a revision document: parent hashes, source commit, input digest, finding ids, claim ids, before/after, rationale, evidence refs,
     Generator Contract, Prompt Contract, Revision Hash, verification result and approval state.

Provenance: the candidate says how it came to be (content_revision.generation_path HAND_EDITED or AGENT_GENERATED) and the document says whether
anyone else checked it (independent_verification NONE/PENDING/VERIFIED, by whom, for which artifact hash). A hand edit carries the current
prompt stamp and a recomputed digest, so neither proves independence: `classify_provenance` reports `hand_edited_unverified` for it.

The revision never says the content is true and never carries an approval: approval_state is always CANDIDATE_UNAPPROVED, the record stays
REVIEW_REQUIRED, and an approval of the parent (an item of docs/approvals/registry.json is bound to the parent's Review Digest) does not
cover the revision because the revision has another Review Digest (`approval_covers`).
"""
import copy
import json
import os
import re
import tempfile

from . import analysis as AN
from . import candidate_gate as CG
from . import delivery as D
from . import generator_contracts as GC
from . import publish_check as PC
from . import quality as Q
from .util import canonical_json, sha256_text

SCHEMA = "adp-revision/1"
CONTRACT = "adp-revision-contract/1"
APPROVAL_STATE = "CANDIDATE_UNAPPROVED"
HAND_EDITED, AGENT_GENERATED = "HAND_EDITED", "AGENT_GENERATED"
GENERATION_PATHS = (HAND_EDITED, AGENT_GENERATED)
VERIFICATION_STATES = ("NONE", "PENDING", "VERIFIED")
FINDING_RE = re.compile(r"^[A-Z]{1,6}-\d{1,4}$")
HEX64, HEX40 = re.compile(r"^[0-9a-f]{64}$"), re.compile(r"^[0-9a-f]{40}$")
CLAIM_FIELDS = ("kind", "text", "evidence_refs", "scope", "basis", "basis_i18n", "unknown_reason", "checked_sources", "classification")


class RevisionError(ValueError):
    """Fail-closed refusal with a stable `code`."""

    def __init__(self, code, detail=""):
        self.code = code
        super().__init__("%s: %s" % (code, detail) if detail else code)


def artifact_sha256(rec):
    return D.record_artifact_sha256(rec)


def _analysis(rec):
    return (rec.get("source_metadata") or {}).get("analysis") or {}


def source_commit(rec):
    """The pinned source commit of the record: the tag commit of its provenance, else the one commit of its pinned references."""
    prov = (rec.get("source_metadata") or {}).get("provenance") or {}
    commits = {prov.get("tag_commit_sha")} if prov.get("tag_commit_sha") else set()
    commits |= {e["source_commit_sha"] for e in rec.get("evidence_references") or [] if e.get("source_commit_sha")}
    if len(commits) != 1 or not HEX40.match(next(iter(commits))):
        raise RevisionError("SOURCE_COMMIT_NOT_PINNED", "the record must name exactly one pinned source commit")
    return next(iter(commits))


def verify_parent(parent):
    """The parent's agent text equals its digest. A parent that fails is not a base for a revision."""
    a = _analysis(parent)
    if a.get("origin") != "AGENT_INFERENCE" or a.get("output_sha256") != AN.analysis_digest(parent):
        raise RevisionError("PARENT_HASH_MISMATCH", "%s: the parent's agent text differs from its output_sha256" % parent.get("update_id"))
    return {"parent_record_sha256": artifact_sha256(parent), "parent_review_digest": PC.approved_review_digest(parent),
            "parent_content_sha256": parent.get("content_sha256"), "parent_output_sha256": a["output_sha256"]}


def changes_between(parent, revised):
    """Claim level before/after list, computed from the two records: [{where, claim_id, field, before, after}]."""
    out = []
    pc = {c["claim_id"]: c for c in parent.get("claims") or []}
    rc = {c["claim_id"]: c for c in revised.get("claims") or []}
    for cid in sorted(set(pc) | set(rc)):
        if cid not in rc:
            out.append({"where": "claim", "claim_id": cid, "field": "claim", "before": pc[cid], "after": None})
        elif cid not in pc:
            out.append({"where": "claim", "claim_id": cid, "field": "claim", "before": None, "after": rc[cid]})
        else:
            for f in CLAIM_FIELDS:
                if pc[cid].get(f) != rc[cid].get(f):
                    out.append({"where": "claim", "claim_id": cid, "field": f, "before": pc[cid].get(f), "after": rc[cid].get(f)})
    for f in ("title", "summary"):
        if parent.get(f) != revised.get(f):
            out.append({"where": "record", "claim_id": None, "field": f, "before": parent.get(f), "after": revised.get(f)})
    pa, ra = _analysis(parent), _analysis(revised)
    for f in ("quick_summary", "sections"):
        if pa.get(f) != ra.get(f):
            out.append({"where": "analysis", "claim_id": None, "field": f, "before": pa.get(f), "after": ra.get(f)})
    return out


def _evidence_refs_of(revised, changes):
    """Evidence reference ids of the changed claims (after), plus the references added by the revision."""
    ids = set()
    for ch in changes:
        after = ch["after"]
        if ch["where"] == "claim" and ch["field"] == "claim" and isinstance(after, dict):
            ids |= set(after.get("evidence_refs") or [])
        elif ch["field"] == "evidence_refs":
            ids |= set(after or [])
        elif ch["where"] == "claim":
            c = next((c for c in revised["claims"] if c["claim_id"] == ch["claim_id"]), None)
            ids |= set((c or {}).get("evidence_refs") or [])
    return sorted(ids)


def _prompt_contract(rec):
    return GC.prompt_contract_stamp()


def _generator_contract():
    cur = GC.current_integration()
    return {"integration_generation": cur["generation"], "integration_fingerprint_sha256": cur["integration_fingerprint_sha256"],
            "bundle_generation": GC.BUNDLE_GENERATIONS[0]["generation"], "bundle_fingerprint_sha256": GC.BUNDLE_GENERATIONS[0]["fingerprint_sha256"],
            "quality_gate_ruleset_sha256": GC.quality_gate_ruleset_sha256(), "phase11_ruleset_sha256": GC.phase11_ruleset_sha256()}


def apply_revision_marker(parent, edited, finding_ids, kind="LIMITED_EDIT_OF_AGENT_OUTPUT", generation_path=HAND_EDITED):
    """Copy of `edited` with the revised digest recomputed, the CURRENT prompt contract stamped and the edit marker set. The digest of the
    unedited agent output (base_output_sha256) is kept from the edited record when it has one, else taken from the parent."""
    cand = copy.deepcopy(edited)
    sm = cand.setdefault("source_metadata", {})
    a = sm["analysis"]
    old_cr = sm.get("content_revision") if isinstance(sm.get("content_revision"), dict) else {}
    pa = _analysis(parent)
    base_out = old_cr.get("base_output_sha256") or ((parent.get("source_metadata") or {}).get("content_revision") or {}).get("base_output_sha256") or pa["output_sha256"]
    a["output_sha256"] = AN.analysis_digest(cand)
    a["prompt_contract"] = _prompt_contract(cand)
    cr = dict(old_cr)
    cr.update({"base_output_sha256": base_out, "revised_output_sha256": a["output_sha256"], "is_new_analysis": False, "reanalysis_run": False,
               "human_approved": False, "kind": cr.get("kind") or kind, "review_status": "REVIEW_REQUIRED", "generation_path": generation_path,
               "finding_ids": sorted(set(cr.get("finding_ids") or []) | set(finding_ids))})
    sm["content_revision"] = cr
    cand["review_status"] = "REVIEW_REQUIRED"
    cand.pop("approval", None)
    cand.pop("publication", None)
    return cand


def classify_provenance(cand, doc=None):
    """Provenance of a candidate, recomputed from the record (and the stored revision document, when given). Returns
    {"generation_path", "independent_verification", "classification", "problems"}. A current prompt stamp and a recomputed digest prove only
    that the text is consistent with itself; a hand edit passes both. So the class is `<path>_unverified` unless the revision document
    carries independent_verification VERIFIED by a named verifier, bound to this artifact's hash. A record that predates the
    generation_path field is treated as HAND_EDITED."""
    problems = []
    cr = (cand.get("source_metadata") or {}).get("content_revision")
    if not isinstance(cr, dict):
        return {"generation_path": None, "independent_verification": "NONE", "classification": "unclassified", "problems": ["CONTENT_REVISION_MISSING"]}
    path = cr.get("generation_path") or HAND_EDITED
    if path not in GENERATION_PATHS:
        problems.append("GENERATION_PATH_INVALID")
    elif path == AGENT_GENERATED and cr.get("revised_output_sha256") != cr.get("base_output_sha256"):
        # the edit marker records a diff against the unedited agent output: the agent did not write this text
        problems.append("GENERATION_PATH_FORGED")
    iv = (doc or {}).get("independent_verification") if isinstance(doc, dict) else None
    state = "NONE"
    if iv is not None:
        state = iv.get("state") if isinstance(iv, dict) else None
        if state not in VERIFICATION_STATES:
            problems.append("INDEPENDENT_VERIFICATION_INVALID")
            state = "NONE"
        elif state == "VERIFIED" and (not str(iv.get("by") or "").strip() or iv.get("verified_artifact_sha256") != artifact_sha256(cand)):
            problems.append("INDEPENDENT_VERIFICATION_INVALID")
            state = "NONE"
    label = "hand_edited" if path == HAND_EDITED else "agent_generated"
    return {"generation_path": path, "independent_verification": state,
            "classification": label + ("_verified" if state == "VERIFIED" else "_unverified"), "problems": problems}


def _plan_for(records, package):
    """Plan of a gate run over the given records (all NEW), built from the records themselves."""
    from datetime import datetime, timezone
    cands = [{"update_id": r["update_id"], "content_sha256": r["content_sha256"], "canonical_key": r["canonical_key"],
              "source_ids": sorted({s["source_id"] for s in r.get("source_references") or [] if s.get("source_id")}), "decision": "NEW",
              "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}} for r in records]
    required = sorted({sid for c in cands for sid in c["source_ids"]})
    counts = {"candidates": len(cands), "new": len(cands), "content_update": 0, "unchanged": 0, "pending": 0, "excluded": 0, "to_process": len(cands)}
    from .plan import derive_outcome
    gen = datetime(2026, 12, 9, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"schema_version": "adp-plan/v1", "package": package, "session_id": "revision-contract", "generated_at": gen, "synthetic": False,
            "package_state": "COMPLETE",
            "source_completeness": {"required": [{"source_id": sid, "status": "OK", "inventory_count": len(cands)} for sid in required], "auxiliary": []},
            "candidates": cands, "limits": {"max_updates_per_session": max(len(cands), 1), "deferred": []},
            "outcome": derive_outcome("COMPLETE", ["OK"], counts), "counts": counts}


def run_gate_on(records, reg, now=None, package=None):
    """Candidate Gate over a run directory that holds `records` (bound gate result). The Gate configuration is the default one."""
    from .util import write_json
    package = package or records[0]["package"]
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "updates"))
        write_json(os.path.join(td, "plan.json"), _plan_for(records, package))
        for r in records:
            write_json(os.path.join(td, "updates", r["update_id"] + ".json"), r)
        return CG.run_candidate_gate(td, reg, None, None, None, now)


def _verification(gate_res, uid, artifact):
    mine = [c for c in gate_res["checks"] if c.get("update_id") in (uid, None)]
    failed = [c for c in mine if c["result"] == "FAILED" and c["severity"] != "WARNING"]
    verdict = "BLOCK" if any(c["severity"] == "BLOCK" for c in failed) else ("REVIEW" if failed else "PASS")
    return {"gate": CG.CANDIDATE_GATE_VERSION, "verdict": verdict, "run_verdict": gate_res["verdict"],
            "blocking_checks": sorted({c["id"] for c in failed if c["severity"] == "BLOCK"}),
            "review_checks": sorted({c["id"] for c in failed if c["severity"] == "REVIEW"}),
            "gate_result_sha256": gate_res["binding"]["result_sha256"], "artifact_sha256": artifact}


def seal(doc):
    doc = dict(doc)
    doc.pop("revision_hash", None)
    doc["revision_hash"] = sha256_text(canonical_json(doc))
    return doc


def generate_revision(parent, edited, finding_ids, rationale, reg, now=None, input_manifest_sha256=None, gate_result=None,
                      generation_path=HAND_EDITED):
    """Returns {"candidate", "revision", "proceed", "gate_result"}. `rationale`: {finding_id: text}. `gate_result`: a bound gate result for the
    candidate (so a batch is judged once); it is verified against the candidate's artifact hash, never trusted."""
    if not finding_ids or any(not FINDING_RE.match(f) for f in finding_ids):
        raise RevisionError("FINDING_ID_INVALID", "finding ids like D-001 are required")
    if set(rationale or {}) != set(finding_ids) or any(not str(v).strip() for v in rationale.values()):
        raise RevisionError("RATIONALE_MISSING", "one non-empty rationale per finding id is required")
    if parent.get("update_id") != edited.get("update_id"):
        raise RevisionError("UPDATE_ID_MISMATCH")
    pinfo = verify_parent(parent)
    if generation_path not in GENERATION_PATHS:
        raise RevisionError("GENERATION_PATH_INVALID")
    cand = apply_revision_marker(parent, edited, finding_ids, generation_path=generation_path)
    prov = classify_provenance(cand)
    if prov["problems"]:
        raise RevisionError(prov["problems"][0], "the edited record differs from the unedited agent output, so it cannot be AGENT_GENERATED")
    a = _analysis(cand)
    if not HEX64.match(a.get("input_sha256") or ""):
        raise RevisionError("INPUT_DIGEST_MISSING")
    if input_manifest_sha256 is not None and not HEX64.match(input_manifest_sha256):
        raise RevisionError("INPUT_MANIFEST_HASH_INVALID")
    changes = changes_between(parent, cand)
    if not changes:
        raise RevisionError("NO_CHANGE", "the edited record equals its parent")
    art = artifact_sha256(cand)
    if gate_result is None:
        gate_result = run_gate_on([cand], reg, now)
    prob = D.gate_binding_problem(gate_result, cand["update_id"], cand["content_sha256"],
                                  {"data/updates/%s/%s/data.json" % (cand["update_id"], cand["content_sha256"][:8]):
                                   json.dumps(cand).encode("utf-8")})
    if prob:
        raise RevisionError(prob, "the gate result does not belong to this candidate")
    ver = _verification(gate_result, cand["update_id"], art)
    doc = seal({
        "schema": SCHEMA, "contract": CONTRACT, "update_id": cand["update_id"], "package": cand.get("package"), **pinfo,
        "source_commit": source_commit(cand), "input": {"input_sha256": a["input_sha256"], "input_manifest_sha256": input_manifest_sha256},
        "finding_ids": sorted(finding_ids), "rationale": {k: rationale[k] for k in sorted(rationale)},
        "claim_ids": sorted({c["claim_id"] for c in changes if c["claim_id"]}), "changes": changes,
        "evidence_refs": _evidence_refs_of(cand, changes), "generator_contract": _generator_contract(),
        "prompt_contract": a["prompt_contract"], "revised_output_sha256": a["output_sha256"], "artifact_sha256": art,
        "generation_path": prov["generation_path"], "independent_verification": {"state": "NONE", "by": None, "verified_artifact_sha256": None},
        "provenance_class": prov["classification"],
        "verification": ver, "approval_state": APPROVAL_STATE, "is_new_analysis": False})
    return {"candidate": cand, "revision": doc, "proceed": ver["verdict"] in ("PASS", "REVIEW"), "gate_result": gate_result}


def verify_revision(doc, parent, cand, gate_result=None):
    """Problems (list of codes) of a stored revision against its parent and candidate. Everything is recomputed."""
    bad = []
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA:
        return ["REVISION_SCHEMA"]
    if sha256_text(canonical_json({k: v for k, v in doc.items() if k != "revision_hash"})) != doc.get("revision_hash"):
        bad.append("REVISION_HASH_MISMATCH")
    try:
        pinfo = verify_parent(parent)
        if any(doc.get(k) != v for k, v in pinfo.items()):
            bad.append("PARENT_BINDING_MISMATCH")
    except RevisionError as e:
        bad.append(e.code)
    if doc.get("artifact_sha256") != artifact_sha256(cand) or (doc.get("verification") or {}).get("artifact_sha256") != artifact_sha256(cand):
        bad.append("ARTIFACT_HASH_MISMATCH")
    a = _analysis(cand)
    if a.get("output_sha256") != AN.analysis_digest(cand) or doc.get("revised_output_sha256") != a.get("output_sha256"):
        bad.append("REVISED_DIGEST_MISMATCH")
    if a.get("prompt_contract") != doc.get("prompt_contract") or doc.get("prompt_contract") != _safe_stamp():
        bad.append("PROMPT_CONTRACT_STALE")
    if doc.get("generator_contract") != _generator_contract():
        bad.append("GENERATOR_CONTRACT_STALE")
    if Q.edit_marker_problems(cand):
        bad.append("EDIT_MARKER_INVALID")
    prov = classify_provenance(cand, doc)
    bad += prov["problems"]
    if "generation_path" in doc and doc["generation_path"] != prov["generation_path"]:
        bad.append("GENERATION_PATH_MISMATCH")
    if "provenance_class" in doc and doc["provenance_class"] != prov["classification"]:
        bad.append("PROVENANCE_CLASS_MISMATCH")
    if doc.get("changes") != changes_between(parent, cand):
        bad.append("CHANGES_MISMATCH")
    if doc.get("approval_state") != APPROVAL_STATE or cand.get("review_status") != "REVIEW_REQUIRED" or "approval" in cand:
        bad.append("APPROVAL_STATE_INVALID")
    if gate_result is not None:
        art = ((gate_result.get("binding") or {}).get("artifacts") or {}).get(cand.get("update_id")) or {}
        if art.get("record_sha256") != artifact_sha256(cand) or (doc.get("verification") or {}).get("gate_result_sha256") != (gate_result.get("binding") or {}).get("result_sha256"):
            bad.append("GATE_RESULT_NOT_FOR_ARTIFACT")
    return bad


def _safe_stamp():
    try:
        return GC.prompt_contract_stamp()
    except GC.ContractError:
        return None


def approval_covers(cand, approved_items):
    """True when a registered approval covers this exact record: its (update_id, Review Digest) is an item of the approval. An approval of
    the parent never covers a revision, because the revision has another Review Digest. approved_items: {(update_id, review_digest)}."""
    return (cand.get("update_id"), PC.approved_review_digest(cand)) in set(approved_items)


def write_revision(out_dir, result):
    """Writes record.candidate.json and revision.json of a revision that may proceed. A BLOCK candidate is never written."""
    if not result["proceed"]:
        raise RevisionError("BLOCK_DOES_NOT_PROCEED", ", ".join(result["revision"]["verification"]["blocking_checks"]))
    d = os.path.join(out_dir, result["candidate"]["update_id"])
    os.makedirs(d, exist_ok=True)
    for name, obj in (("record.candidate.json", result["candidate"]), ("revision.json", result["revision"])):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return d
