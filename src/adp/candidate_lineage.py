"""Canonical candidate lineage (Phase 1.1 final defect closure, C3).

LEGACY, read-only (architecture simplification, Option B): no production path imports this module; it documents and re-checks the stored
historical candidate sets. New work does not use a lineage; Git history and the PR are the lineage.

Several candidate sets exist for the same approved update. This module decides, from the repository content only (never from a directory name,
a modification time or the order of a list), which one is the single formal review candidate of each update_id, and checks that decision.

What is measured, per candidate: update_id, Version, source_commit, Parent Record Hash, Parent Review Digest, Parent Content Hash, Record Hash,
Review Digest, Revision Hash, Content Hash, Evidence Hash, stamped generation_id, the generation it is verified against, the revision reason,
the finding ids it carries, the independent verification state and the approval state.

How the line is decided:
  * the Crew candidates are the base (human decision). A closure candidate declares its base in its closure summary (`base`, or the key
    `closure_delta_vs_crew_candidate` for the first batch). The declared delta is recomputed from the two records; any difference that is not
    declared is a lineage break.
  * the head of the base chain is the canonical candidate only if every change an ancestor made is still present in it (claim level), and every
    changed claim keeps its kind (FACT / INFERENCE / UNKNOWN), its evidence references, its AWS impact class and both languages.
  * a candidate that is not in the base chain (the earlier revision-candidates) is SUPERSEDED only if the finding ids it carries are carried by the
    canonical candidate and no fixed finding regressed in the Crew finding status. Otherwise the update is CONFLICT_UNRESOLVED with the reason.
Nothing is rewritten and no article is regenerated. The module reads the repository; it writes nothing.
"""
import hashlib
import json
import os

from . import aws_impact as AWS
from . import generator_contracts as GC
from . import legacy_verification as LV
from . import publish_check as PC
from . import revision_contract as RC
from .util import canonical_json, sha256_text

SCHEMA = "adp-canonical-candidate-registry/1"
CANONICAL, HISTORICAL, SUPERSEDED = "CANONICAL_REVIEW_CANDIDATE", "HISTORICAL_REVISION", "SUPERSEDED"
MIGRATION_REQUIRED, REVALIDATION_REQUIRED, CONFLICT = "MIGRATION_REQUIRED", "REVALIDATION_REQUIRED", "CONFLICT_UNRESOLVED"
STATES = (CANONICAL, HISTORICAL, SUPERSEDED, MIGRATION_REQUIRED, REVALIDATION_REQUIRED, CONFLICT)
CREW, REV, R1, R2, META = "crew-candidates", "revision-candidates", "closure-r1", "closure-r2", LV.METADATA_ONLY_SET
CLOSURE_SUMMARY = {R1: "docs/ops/phase-1.1-closure-revision-candidates/closure-summary.json",
                   R2: "docs/ops/phase-1.1-closure-revision-candidates-r2/closure-summary.json"}
BASE_NAMES = {"crew": CREW, "batch1": R1}  # the names a closure summary uses for its base
FIXED_STATUSES = ("CANDIDATE_FIXED", "INDEPENDENTLY_VERIFIED")
DERIVED_PATHS = ("analysis.output_sha256", "analysis.sections", "content_revision.")  # follow from a text change; fix ids are checked on the revision documents
CODES = ("DUPLICATE_CANONICAL", "NO_CANONICAL", "STALE_CANDIDATE_CHOSEN", "PARENT_HASH_MISMATCH", "REVISION_HASH_MISMATCH", "LOST_FIXED_FINDING",
         "WRONG_SUPERSEDED", "FORGED_GENERATION", "OVERWRITTEN_EVIDENCE", "REUSED_OLD_APPROVAL", "UNDECLARED_DELTA", "CLAIM_QUALITY_LOST", "BAD_STATE",
         "CONFLICT_WITHOUT_REASON")


def _read(root, rel):
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return json.load(f)


def approved_records(root=None):
    """{update_id: registered approved record} from data/updates (read only; merge-gated content updates are not parents)."""
    root = root or LV.ROOT
    out = {}
    for p in PC.registered_revision_paths(os.path.join(root, "data")):
        with open(p, encoding="utf-8") as f:
            r = json.load(f)
        out[r["update_id"]] = r
    return out


def approved_items(approved):
    """{(update_id, Review Digest)} of the approved technical records: what an approval can cover. Metadata-only records have no review digest."""
    return {(u, PC.approved_review_digest(r)) for u, r in approved.items() if r.get("record_kind") != "METADATA_ONLY"}


def _claims(rec):
    return {c["claim_id"]: c for c in rec.get("claims") or []}


def changed_paths(base, rec):
    """Where `rec` differs from `base`, as paths: claims[id] (added or removed), claims[id].field, summary.en, title.ja, analysis.<k>,
    content_revision.<k>, evidence_references[ref_id] and top level keys."""
    out = set()
    bc, rc = _claims(base), _claims(rec)
    for cid in set(bc) | set(rc):
        if cid not in bc or cid not in rc:
            out.add("claims[%s]" % cid)
        else:
            out |= {"claims[%s].%s" % (cid, f) for f in set(bc[cid]) | set(rc[cid]) if bc[cid].get(f) != rc[cid].get(f)}
    be = {e.get("ref_id"): e for e in base.get("evidence_references") or []}
    re_ = {e.get("ref_id"): e for e in rec.get("evidence_references") or []}
    out |= {"evidence_references[%s]" % k for k in set(be) | set(re_) if be.get(k) != re_.get(k)}
    for k in set(base) | set(rec):
        if k in ("claims", "evidence_references", "source_metadata"):
            continue
        a, b = base.get(k), rec.get(k)
        if isinstance(a, dict) and isinstance(b, dict) and k in ("title", "summary"):
            out |= {"%s.%s" % (k, s) for s in set(a) | set(b) if a.get(s) != b.get(s)}
        elif a != b:
            out.add(k)
    sa, sb = (base.get("source_metadata") or {}), (rec.get("source_metadata") or {})
    for sub in ("analysis", "content_revision"):
        a, b = sa.get(sub) or {}, sb.get(sub) or {}
        out |= {"%s.%s" % (sub, k) for k in set(a) | set(b) if a.get(k) != b.get(k)}
    out |= {"source_metadata.%s" % k for k in set(sa) | set(sb) if k not in ("analysis", "content_revision") and sa.get(k) != sb.get(k)}
    return out


def _derived(path):
    return path.startswith(DERIVED_PATHS)


def _norm_declared(field):
    """Declared closure delta field -> the path form of changed_paths (claims[id].text.en -> claims[id].text)."""
    if field.startswith("claims["):
        head, sep, rest = field.partition("].")
        return head + "]" + ("." + rest.split(".")[0] if sep else "") if sep else field
    return field


def declared_delta(row):
    return {_norm_declared(d["field"]) for d in row.get("delta_vs_base") or row.get("closure_delta_vs_crew_candidate") or []}


def _stamp_generation(cand):
    return ((((cand.get("source_metadata") or {}).get("analysis") or {}).get("prompt_contract")) or {}).get("generation")


def _cr_ids(rec):
    """Finding ids a record lists in source_metadata.content_revision (for an approved record: the Phase 1 integrated fixes it already carries)."""
    return set(((rec.get("source_metadata") or {}).get("content_revision") or {}).get("finding_ids") or [])


def _file_sha256(root, rel):
    if not rel or not os.path.isfile(os.path.join(root, rel)):
        return None
    with open(os.path.join(root, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def baseline_file_hashes(baseline):
    """{(set, update_id): {"record": sha256, "revision": sha256}} from docs/ops/phase-1.1-final-defect-closure/baseline.json (file SHA-256, taken before this work)."""
    names = {"phase-1.1-crew-candidates": CREW, "phase-1.1-revision-candidates": REV, "phase-1.1-closure-revision-candidates": R1,
             "phase-1.1-closure-revision-candidates-r2": R2}
    out = {}
    for d, v in baseline["candidate_hashes"].items():
        for uid, files in v["candidates"].items():
            if "record.candidate.json" not in files:
                continue  # the Metadata-only directory is hashed per candidate file, not as an update
            out[(names[d], uid)] = {"record": files.get("record.candidate.json"), "revision": files.get("revision.json")}
    return out


def measure(root=None):
    """Everything the lineage decision needs, measured from the repository files. Returns a dict that holds the parsed objects under `objects`
    ({(set, update_id): (record, revision doc)}) so that the checker can recompute hashes."""
    root = root or LV.ROOT
    approved = approved_records(root)
    objects, descs = {}, {}
    summaries = {sid: {r["update_id"]: r for r in _read(root, p)["revisions"]} for sid, p in CLOSURE_SUMMARY.items()}
    entries = LV.load_registry(os.path.join(root, "src", "adp", "legacy_verification_registry.json"))
    for sid in LV.SETS:
        for uid, path, cand, doc in LV.load_set(sid, root):
            b = LV.binding_of(cand, doc, sid)
            meta = sid == META
            d = {"set": sid, "update_id": uid, "path": path, "version": cand.get("version"), "source_commit": b["source_commit"],
                 "generation_id": b["generation_id"], "record_hash": b["record_hash"], "review_digest": b["review_digest"],
                 "revision_hash": b["revision_hash"], "content_sha256": b["content_sha256"], "evidence_hash": b["evidence_hash"],
                 "evidence_dir_sha256": None if meta else LV.evidence_dir_hash(sid, uid, root),
                 "record_file_sha256": _file_sha256(root, path), "revision_file_sha256": None if meta else _file_sha256(root, os.path.join(os.path.dirname(path), "revision.json")),
                 "review_status": cand.get("review_status"), "approval_state": cand.get("approval_state") or (doc or {}).get("approval_state")}
            if meta:
                d.update(parent_record_hash=None, parent_review_digest=None, parent_content_sha256=cand.get("parent_content_sha256"),
                         revision_reason=cand.get("unanalyzed_reason", {}).get("code"), finding_ids=sorted(cand.get("finding_ids") or []),
                         independent_verification="NOT_APPLICABLE", declared_base=None)
            else:
                ind = (doc.get("independent_verification") or {}).get("state")
                row = summaries.get(sid, {}).get(uid)
                if sid == R1:
                    base = CREW
                elif sid == R2:
                    base = BASE_NAMES[row["base"]]
                else:
                    base = None
                d.update(parent_record_hash=doc.get("parent_record_sha256"), parent_review_digest=doc.get("parent_review_digest"),
                         parent_content_sha256=doc.get("parent_content_sha256"), finding_ids=sorted((set(doc.get("finding_ids") or []) | _cr_ids(cand)) - _cr_ids(approved.get(uid) or {})),
                         inherited_phase1_finding_ids=sorted(_cr_ids(cand) & _cr_ids(approved.get(uid) or {})),
                         revision_finding_ids=sorted(doc.get("finding_ids") or []), revision_reason={k: sha256_text(canonical_json(v)) for k, v in sorted((doc.get("rationale") or {}).items())},
                         independent_verification=ind, provenance_class=doc.get("provenance_class"), declared_base=base,
                         declared_delta=sorted(declared_delta(row)) if row else None)
            descs.setdefault(uid, {})[sid] = d
            objects[(sid, uid)] = (cand, doc)
    for uid, ds in descs.items():
        if CREW in ds and REV in ds:
            prev = (objects[(CREW, uid)][0].get("source_metadata") or {}).get("content_revision", {}).get("previous_candidate") or {}
            ok = prev.get("artifact_sha256") == ds[REV]["record_hash"] and prev.get("revision_hash") == ds[REV]["revision_hash"]
            ds[CREW]["previous_candidate_binding"] = "VERIFIED" if ok else "MISMATCH"
            ds[CREW]["declared_base"] = REV if ok else None
    ap = {}
    for uid, r in approved.items():
        meta = r.get("record_kind") == "METADATA_ONLY"
        ap[uid] = {"update_id": uid, "version": r.get("version"), "kind": "METADATA_ONLY" if meta else "TECHNICAL", "content_sha256": r.get("content_sha256"),
                   "record_hash": None if meta else RC.artifact_sha256(r), "review_digest": None if meta else PC.approved_review_digest(r),
                   "schema_version": r.get("schema_version"), "review_status": r.get("review_status"),
                   "phase1_finding_ids": sorted(_cr_ids(r))}
    status = _read(root, "docs/ops/phase-1.1-crew-candidates/finding-status.crew.json")["findings"]
    prior = _read(root, "docs/ops/phase-1.1-semantic/finding-status.json")["findings"]
    index = _read(root, "docs/ops/phase-1.1-crew-candidates/index.json")
    return {"root": root, "descs": descs, "objects": objects, "approved": ap, "approved_records": approved, "legacy_entries": entries,
            "crew_findings": status, "prior_findings": prior, "crew_index": index, "approved_items": approved_items(approved)}


def _chain(descs):
    """Base chain of the line that starts at the Crew candidate: [crew, ..., head] by the declared bases."""
    if CREW not in descs:
        return []
    chain = [CREW]
    while True:
        kids = [s for s, d in descs.items() if d.get("declared_base") == chain[-1] and s not in chain]
        if len(kids) != 1:
            return chain + (["?"] if kids else [])
        chain.append(kids[0])


def lineage(descs):
    """[REV (when the Crew candidate binds it as previous_candidate), CREW, ..., head]; '?' marks an ambiguous successor."""
    chain = _chain(descs)
    if chain and descs[CREW].get("declared_base") == REV and REV in descs:
        return [REV] + chain
    return chain


def claim_preservation(m, uid, base_set, head_set):
    """Claim level comparison of `head` against `base`: undeclared differences, and for every changed claim whether kind, evidence references,
    AWS impact class and both languages hold."""
    (b, _), (h, _) = m["objects"][(base_set, uid)], m["objects"][(head_set, uid)]
    paths = changed_paths(b, h)
    declared = set(m["descs"][uid][head_set].get("declared_delta") or [])
    undeclared = sorted(p for p in paths - declared if not _derived(p))
    quality = []
    bc, hc = _claims(b), _claims(h)
    for cid in sorted(set(bc) & set(hc)):
        if bc[cid] == hc[cid]:
            continue
        x, y = bc[cid], hc[cid]
        if x.get("kind") != y.get("kind"):
            quality.append("%s: kind %s -> %s" % (cid, x.get("kind"), y.get("kind")))
        if not set(x.get("evidence_refs") or []) <= set(y.get("evidence_refs") or []):
            quality.append("%s: evidence_refs lost" % cid)
        if AWS.declared_class(x) != AWS.declared_class(y):
            quality.append("%s: AWS impact class changed" % cid)
        t = y.get("text") or {}
        if not (isinstance(t.get("en"), str) and t["en"].strip() and isinstance(t.get("ja"), str) and t["ja"].strip()):
            quality.append("%s: EN/JA text missing" % cid)
    for cid in sorted(set(bc) - set(hc)):
        quality.append("%s: claim removed" % cid)
    changed_claims = sorted({p.split("]")[0][len("claims["):] for p in paths if p.startswith("claims[")})
    return {"base": base_set, "head": head_set, "changed_paths": sorted(paths), "changed_claims": changed_claims,
            "undeclared": undeclared, "quality_problems": quality}


def _value(rec, path):
    """The value of a changed_paths path in a record (None when absent)."""
    if path.startswith("claims["):
        cid, _, f = path[len("claims["):].partition("]")
        c = _claims(rec).get(cid)
        return c if not f else (c or {}).get(f.lstrip("."))
    if path.startswith("evidence_references["):
        ref = path[len("evidence_references["):-1]
        return next((e for e in rec.get("evidence_references") or [] if e.get("ref_id") == ref), None)
    sub, _, k = path.partition(".")
    if sub in ("analysis", "content_revision"):
        return ((rec.get("source_metadata") or {}).get(sub) or {}).get(k)
    if k:
        return (rec.get(sub) or {}).get(k)
    return rec.get(path)


def lost_fixes(m, uid, chain):
    """Changes an ancestor made against its own base that the head no longer carries (and that no later declared delta changes again)."""
    lost = []
    hrec = m["objects"][(chain[-1], uid)][0]
    for i in range(1, len(chain) - 1):
        anc, base = chain[i], chain[i - 1]
        arec, brec = m["objects"][(anc, uid)][0], m["objects"][(base, uid)][0]
        later = set()
        for s in chain[i + 1:]:
            later |= set(m["descs"][uid][s].get("declared_delta") or [])
        for p in sorted(changed_paths(brec, arec)):
            if _derived(p) or p in later:
                continue
            if _value(arec, p) != _value(hrec, p):
                lost.append({"ancestor": anc, "path": p})
    for anc in chain[:-1]:
        gone = sorted(set(m["descs"][uid][anc]["finding_ids"]) - set(m["descs"][uid][chain[-1]]["finding_ids"]))
        if gone:
            lost.append({"ancestor": anc, "finding_ids": gone})
    return lost


def finding_history(m, uid):
    """Finding fix history of one update: the prior status (semantic finding-status), the Crew status, and whether a fixed finding regressed."""
    prior = {f["finding_id"]: f for f in m["prior_findings"] if f.get("update_id") == uid}
    crew = {f["finding_id"]: f for f in m["crew_findings"] if f.get("update_id") == uid}
    rows, regressed = [], []
    for fid in sorted(set(prior) | set(crew)):
        p, c = prior.get(fid), crew.get(fid)
        rows.append({"finding_id": fid, "prior_status": p and p["status"], "crew_status": c and c["crew_status"],
                     "severity": (c or p).get("severity")})
        if p and p["status"] == "CANDIDATE_FIXED" and not (c and c["crew_status"] in FIXED_STATUSES):
            regressed.append(fid)
    return {"rows": rows, "regressed": regressed}


def _carry(m, uid, rev_set, head_set):
    """Whether the earlier revision-candidates' fixes are carried: every finding id of their revision is in the head's revision and no finding that was
    CANDIDATE_FIXED before the Crew run regressed."""
    missing = sorted(set(m["descs"][uid][rev_set]["finding_ids"]) - set(m["descs"][uid][head_set]["finding_ids"]))
    regressed = finding_history(m, uid)["regressed"]
    return {"missing_finding_ids": missing, "regressed_findings": regressed, "holds": not missing and not regressed}


def build(m):
    """The registry document (without the current contract fields, see revalidation_row)."""
    updates = []
    approved = m["approved"]
    for uid in sorted(approved):
        descs = m["descs"].get(uid, {})
        ap = approved[uid]
        e = {"update_id": uid, "kind": ap["kind"], "approved_parent": ap, "candidates": [], "conflict": None, "canonical_set": None}
        if ap["kind"] == "METADATA_ONLY":
            d = dict(descs[META], state=CANONICAL, role="Metadata-only candidate (schema adp-closure-metadata-only-candidate/1), not a technical analysis")
            c, _ = m["objects"][(META, uid)]
            d["metadata_only"] = {"schema": c.get("schema"), "record_kind": c.get("record_kind"), "analysis_state": c.get("analysis_state"),
                                  "parent_content_matches_approved": c.get("parent_content_sha256") == ap["content_sha256"],
                                  "carries_NA-013": "NA-013" in (c.get("finding_ids") or []),
                                  "follow_up_changelog_pinned": bool((c.get("follow_up_changelog") or {}).get("commit")),
                                  "approved_schema": ap["schema_version"]}
            e["candidates"], e["canonical_set"] = [d], META
            updates.append(e)
            continue
        chain = _chain(descs)
        problems = []
        if "?" in chain:
            problems.append("more than one candidate declares %s as its base" % chain[-2])
        if descs.get(CREW, {}).get("previous_candidate_binding") == "MISMATCH":
            problems.append("the Crew candidate names a previous_candidate that is not the stored revision-candidates artifact")
        base_ok = [x for x in chain[1:] if x != "?"]
        preservation = [claim_preservation(m, uid, descs[x]["declared_base"], x) for x in base_ok]
        for p in preservation:
            if p["undeclared"]:
                problems.append("%s differs from %s beyond its declared delta: %s" % (p["head"], p["base"], ", ".join(p["undeclared"])))
            if p["quality_problems"]:
                problems.append("%s: %s" % (p["head"], "; ".join(p["quality_problems"])))
        lost = lost_fixes(m, uid, chain) if "?" not in chain else []
        if lost:
            problems.append("fixes of an ancestor are missing in the head: %s" % lost)
        head = chain[-1]
        carry = _carry(m, uid, REV, head) if REV in descs and "?" not in chain else None
        if carry and not carry["holds"]:
            problems.append("the earlier revision-candidates carry fixes the head does not: %s %s" % (carry["missing_finding_ids"], carry["regressed_findings"]))
        full = lineage(descs)
        for sid, d in sorted(descs.items()):
            d = dict(d)
            if problems:
                d.update(state=CONFLICT, role="lineage not established")
            elif sid == head:
                d.update(state=CANONICAL, role="head of the lineage %s" % " > ".join(full))
            elif sid in full:
                d.update(state=HISTORICAL, role="ancestor in the lineage; its fixes are carried by %s" % head, carried_by=head)
                if sid == REV:
                    d["carry_check"] = carry
            else:
                d.update(state=CONFLICT, role="not in the lineage of the Crew candidates")
                problems.append("%s is not connected to the Crew line" % sid)
            e["candidates"].append(d)
        if problems:
            e["conflict"] = "; ".join(problems)
            for d in e["candidates"]:
                d["state"] = CONFLICT
        else:
            e["canonical_set"] = head
        e["lineage"] = full
        e["phase1_fix_labels"] = {"approved_parent_ids": ap["phase1_finding_ids"], "labelled_in_canonical": descs[head]["inherited_phase1_finding_ids"],
                                  "not_labelled_in_canonical": sorted(set(ap["phase1_finding_ids"]) - set(descs[head]["inherited_phase1_finding_ids"])),
                                  "note": "labels only: the Crew regeneration lists its own finding ids. Whether the text still carries those Phase 1 fixes was judged by the Crew review "
                                          "(open_review_fails empty, review_fail_count 0), not by this tool; the human reviewer sees it per claim"}
        e["claim_preservation"] = preservation
        e["finding_fix_history"] = finding_history(m, uid)
        if len(chain) > 1 and "?" not in chain:
            c0, h0 = descs[CREW], descs[head]
            e["independent_verification_change"] = {"crew": c0["independent_verification"], "head": h0["independent_verification"],
                                                    "provenance_crew": c0.get("provenance_class"), "provenance_head": h0.get("provenance_class"),
                                                    "note": "the closure edits are limited hand edits of Crew output; the changed claims need a new independent review"}
        updates.append(e)
    for e in updates:
        for d in e["candidates"]:
            d.pop("declared_delta", None)
    counts = {s: sum(1 for e in updates for d in e["candidates"] if d["state"] == s) for s in STATES}
    return {"schema": SCHEMA, "rule": "exactly one CANONICAL_REVIEW_CANDIDATE per update_id, or CONFLICT_UNRESOLVED with a reason; decided from repository content only",
            "human_decision": "lineage starts from the Crew candidates and is not unconditionally final: a later candidate is canonical only if every Crew fix is preserved",
            "counts": counts, "updates": updates}


def revalidation_row(m, e):
    """Current contract view of the canonical candidate (measurement only; nothing is restamped). The generation is never rewritten."""
    uid, sid = e["update_id"], e["canonical_set"]
    cur = GC.current_prompt_contract()["generation"]
    d = next(c for c in e["candidates"] if c["set"] == sid) if sid else None
    if d is None:
        return {"update_id": uid, "state": CONFLICT, "reason": e["conflict"]}
    cand, doc = m["objects"][(sid, uid)]
    row = {"update_id": uid, "set": sid, "path": d["path"], "original_generation": d["generation_id"], "current_generation": cur,
           "independent_verification": d["independent_verification"], "approval_state": d["approval_state"], "review_status": cand.get("review_status")}
    if sid == META:
        row.update(verification_generation=LV.NOT_APPLICABLE, current_contract_state="NOT_APPLICABLE",
                   reason="Metadata-only: no analysis stamp, Review Digest or Revision Hash; the prompt contract does not apply")
        return row
    entry = LV.lookup(LV.binding_of(cand, doc, sid), m["legacy_entries"])
    row["verification_generation"] = entry["generation_id"]
    row["generation_time_problems"] = LV.verify_legacy_revision(cand, doc, m["approved_records"][uid], sid, m["legacy_entries"])
    return row


def check(doc, m, baseline_hashes=None):
    """Problems [(code, update_id, detail)] of a registry document against the measured repository state. Empty means the registry holds."""
    bad = []

    def add(code, uid, detail):
        bad.append((code, uid, detail))

    for e in doc["updates"]:
        uid = e["update_id"]
        descs = m["descs"].get(uid, {})
        canon = [c for c in e["candidates"] if c["state"] == CANONICAL]
        if any(c["state"] not in STATES for c in e["candidates"]):
            add("BAD_STATE", uid, "unknown candidate state")
        if e.get("conflict"):
            if not str(e["conflict"]).strip():
                add("CONFLICT_WITHOUT_REASON", uid, "")
            if canon:
                add("DUPLICATE_CANONICAL", uid, "an update marked CONFLICT_UNRESOLVED also names a canonical candidate")
        elif len(canon) > 1:
            add("DUPLICATE_CANONICAL", uid, "%d candidates are CANONICAL_REVIEW_CANDIDATE: %s" % (len(canon), [c["set"] for c in canon]))
        elif not canon:
            add("NO_CANONICAL", uid, "")
        for c in e["candidates"]:
            meas = descs.get(c["set"])
            if meas is None:
                add("OVERWRITTEN_EVIDENCE", uid, "%s is not in the repository" % c["set"])
                continue
            for k in ("record_hash", "revision_hash", "content_sha256", "review_digest", "evidence_hash", "evidence_dir_sha256", "source_commit"):
                if c.get(k) != meas.get(k):
                    add("OVERWRITTEN_EVIDENCE", uid, "%s %s: registry %s, repository %s" % (c["set"], k, str(c.get(k))[:12], str(meas.get(k))[:12]))
            if c.get("generation_id") != meas["generation_id"]:
                add("FORGED_GENERATION", uid, "%s: registry says %s, the stamp says %s" % (c["set"], c.get("generation_id"), meas["generation_id"]))
        for sid, meas in descs.items():
            cand, rdoc = m["objects"][(sid, uid)]
            if sid == META:
                continue
            if rdoc.get("parent_record_sha256") != m["approved"][uid]["record_hash"] or rdoc.get("parent_review_digest") != m["approved"][uid]["review_digest"] \
                    or rdoc.get("parent_content_sha256") != m["approved"][uid]["content_sha256"]:
                add("PARENT_HASH_MISMATCH", uid, "%s does not name the approved parent record" % sid)
            if sha256_text(canonical_json({k: v for k, v in rdoc.items() if k != "revision_hash"})) != rdoc.get("revision_hash"):
                add("REVISION_HASH_MISMATCH", uid, "%s: revision_hash is not the hash of its document" % sid)
            entry = None
            try:
                entry = LV.lookup(LV.binding_of(cand, rdoc, sid), m["legacy_entries"])
            except LV.LegacyError:
                pass
            stamp = _stamp_generation(cand)
            if entry is None or entry["generation_id"] != stamp or rdoc.get("prompt_contract", {}).get("generation") != stamp:
                add("FORGED_GENERATION", uid, "%s: stamp %s is not the generation this artifact was registered under" % (sid, stamp))
        sets = [c["set"] for c in canon]
        if sets and not e.get("conflict"):
            s = sets[0]
            newer = [x for x, d in descs.items() if d.get("declared_base") == s]
            if newer:
                add("STALE_CANDIDATE_CHOSEN", uid, "%s is the base of %s" % (s, newer))
            chain = _chain(descs)
            if chain and chain[-1] != s and s != META:
                add("STALE_CANDIDATE_CHOSEN", uid, "the head of the base chain is %s, not %s" % (chain[-1], s))
            if "?" not in chain and s != META:
                lost = lost_fixes(m, uid, chain)
                if lost:
                    add("LOST_FIXED_FINDING", uid, "%s" % lost)
                for p in [claim_preservation(m, uid, descs[x]["declared_base"], x) for x in chain[1:]]:
                    if p["undeclared"]:
                        add("UNDECLARED_DELTA", uid, "%s: %s" % (p["head"], p["undeclared"]))
                    if p["quality_problems"]:
                        add("CLAIM_QUALITY_LOST", uid, "%s: %s" % (p["head"], p["quality_problems"]))
                if REV in descs and not _carry(m, uid, REV, s)["holds"]:
                    add("LOST_FIXED_FINDING", uid, "the earlier revision-candidates carry findings the canonical candidate does not")
            if descs.get(CREW, {}).get("previous_candidate_binding") == "MISMATCH":
                add("PARENT_HASH_MISMATCH", uid, "the Crew candidate's previous_candidate does not match the stored revision-candidates artifact")
            if s != META:
                cand, rdoc = m["objects"][(s, uid)]
                if (cand.get("update_id"), PC.approved_review_digest(cand)) in m["approved_items"] or cand.get("review_status") != "REVIEW_REQUIRED" \
                        or "approval" in cand or rdoc.get("approval_state") != "CANDIDATE_UNAPPROVED":
                    add("REUSED_OLD_APPROVAL", uid, "the canonical candidate is, or claims to be, approved")
        full = lineage(descs)
        for c in e["candidates"]:
            if c["state"] == SUPERSEDED and (c["set"] in full or c.get("superseded_by") not in descs):
                add("WRONG_SUPERSEDED", uid, "%s is marked SUPERSEDED but is in the lineage of the canonical candidate (or has no successor)" % c["set"])
            if c["state"] == HISTORICAL and c["set"] not in full:
                add("WRONG_SUPERSEDED", uid, "%s is marked HISTORICAL_REVISION but is not an ancestor" % c["set"])
    if baseline_hashes:
        for (sid, uid), want in baseline_hashes.items():
            d = m["descs"].get(uid, {}).get(sid)
            if d is None or want["record"] != d["record_file_sha256"] or want["revision"] != d["revision_file_sha256"]:
                add("OVERWRITTEN_EVIDENCE", uid, "%s differs from the baseline file hash" % sid)
    return bad


def revalidate(m, doc, reg):
    """C4: the canonical line judged by the CURRENT contract, as measurement rows (new artifacts). Nothing is restamped or rewritten: the stored
    generation stays the original generation, the verification generation is the one the legacy registry binds the artifact to, and the current
    Candidate Gate runs on the candidate as stored and on an in-memory copy that carries the current stamp (a measurement of the migration effect)."""
    rows = []
    for e in doc["updates"]:
        row = revalidation_row(m, e)
        sid = e["canonical_set"]
        if sid and sid != META:
            cand, rdoc = m["objects"][(sid, e["update_id"])]
            eff, moved = LV.stamp_migration_effect(cand, rdoc)
            stored = LV.current_gate_causes([(e["update_id"], cand)], reg)[e["update_id"]]
            restamped = LV.current_gate_causes([(e["update_id"], moved)], reg)[e["update_id"]]
            row.update(current_gate_as_stored={"verdict": stored["verdict"], "block_check_ids": [c["id"] for c in stored["block_checks"]]},
                       current_gate_with_current_stamp_in_memory={"verdict": restamped["verdict"], "block_check_ids": [c["id"] for c in restamped["block_checks"]]},
                       stamp_effect=eff,
                       hashes={"record_hash": RC.artifact_sha256(cand), "review_digest": PC.approved_review_digest(cand),
                               "revision_hash": rdoc["revision_hash"], "content_sha256": cand["content_sha256"]})
            if restamped["block_checks"]:
                row["current_contract_state"] = CONFLICT
                row["reason"] = "BLOCK under the current contract even with the current stamp: %s" % ", ".join(c["id"] for c in restamped["block_checks"])
            elif "content_sha256" in eff["changed"]:
                row["current_contract_state"] = MIGRATION_REQUIRED
            else:
                row["current_contract_state"] = REVALIDATION_REQUIRED
        elif sid == META:
            cand, _ = m["objects"][(sid, e["update_id"])]
            row["hashes"] = {"record_hash": cand["candidate_hash"], "content_sha256": row.get("content_sha256")}
        rows.append(row)
    return rows
