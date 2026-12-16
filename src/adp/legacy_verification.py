"""Closed legacy verification registry and revalidation of legacy candidates under the current contract.

Why this exists: the Phase 1.1 candidates were written and stamped under prompt-contract-v3-s. The CURRENT generation is prompt-contract-v3-u
(verification receipt step). A v3-s stamp is correctly refused by the Candidate Gate for new work. The stored candidates are historical evidence and are never
rewritten, so they need a generation-time verification that is

  * closed:    only the exact artifacts listed in `legacy_verification_registry.json` are verified. An entry binds update_id, source_commit,
               generation_id, record_hash, content_sha256, review_digest, revision_hash and evidence_hash. Every field must equal the value
               measured from the artifact; there are no wildcards, no prefixes and no "any" entry. An unlisted or altered artifact is refused.
  * historical: the legacy generation is verified against its pinned commit and Blob SHAs (adp.generator_contracts.verify_historical_generation),
               never against the prompt on disk. If the pin cannot be read the verification fails (closed).
  * isolated:  nothing in prepare, new generation, analyze-ingest, run-targets-verify, scheduled run or delivery imports this module (a test
               pins it). A successful verification returns problems only; it creates no CURRENT entry and no stamp.

Revalidation (`revalidate`) judges the legacy candidates by the CURRENT contract (the Candidate Gate as it is today) and writes the outcome as
new artifacts. It distinguishes the generation a candidate was produced under (its stamp, kept) from the verification generation (the one this
code verifies it against). Its measurement of what a stamp migration would change (Record Hash, Review Digest, Revision Hash) is computed on an
in-memory copy and written as a measurement; no candidate is restamped on disk.
"""
import copy
import hashlib
import json
import os

from . import generator_contracts as GC
from . import publish_check as PC
from . import revision_contract as RC
from .util import canonical_json, sha256_text

SCHEMA = "adp-legacy-verification-registry/1"
REGISTRY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "legacy_verification_registry.json")
BINDING_FIELDS = ("update_id", "source_commit", "generation_id", "record_hash", "content_sha256", "review_digest", "revision_hash", "evidence_hash")
HASH_FIELDS = ("record_hash", "content_sha256", "review_digest", "revision_hash", "evidence_hash")
NOT_APPLICABLE = "NOT_APPLICABLE"  # only for Metadata-only candidates: they carry no analysis stamp, review digest or revision
METADATA_ONLY_SET = "closure-r2-metadata-only"
SETS = ("crew-candidates", "revision-candidates", "closure-r1", "closure-r2", METADATA_ONLY_SET)
SET_DIRS = {"crew-candidates": "docs/ops/phase-1.1-crew-candidates", "revision-candidates": "docs/ops/phase-1.1-revision-candidates",
            "closure-r1": "docs/ops/phase-1.1-closure-revision-candidates", "closure-r2": "docs/ops/phase-1.1-closure-revision-candidates-r2",
            METADATA_ONLY_SET: "docs/ops/phase-1.1-closure-revision-candidates-r2/metadata-only"}
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class LegacyError(ValueError):
    def __init__(self, code, detail=""):
        self.code = code
        super().__init__("%s: %s" % (code, detail) if detail else code)


def _is_hash(v):
    return isinstance(v, str) and len(v) == 64 and all(c in "0123456789abcdef" for c in v)


def _is_commit(v):
    return isinstance(v, str) and len(v) == 40 and all(c in "0123456789abcdef" for c in v)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def evidence_hash(rec):
    """SHA-256 of the canonical evidence references of a record (what the claims are grounded in)."""
    return sha256_text(canonical_json(rec.get("evidence_references") or []))


def binding_of(cand, doc=None, set_id=None):
    """The 8-field binding measured from a candidate record and its revision document. Metadata-only candidates (set_id METADATA_ONLY_SET)
    have no stamp, review digest or revision: the record hash is their own candidate_hash."""
    if set_id == METADATA_ONLY_SET:
        return {"update_id": cand["update_id"], "source_commit": cand["own_tag_commit"]["commit"], "generation_id": NOT_APPLICABLE,
                "record_hash": cand["candidate_hash"], "content_sha256": sha256_text(canonical_json(cand)), "review_digest": NOT_APPLICABLE,
                "revision_hash": NOT_APPLICABLE, "evidence_hash": sha256_text(canonical_json({"own_tag_commit": cand["own_tag_commit"],
                                                                                          "follow_up_changelog": cand["follow_up_changelog"]}))}
    stamp = ((cand.get("source_metadata") or {}).get("analysis") or {}).get("prompt_contract") or {}
    return {"update_id": cand["update_id"], "source_commit": (doc or {}).get("source_commit") or "", "generation_id": stamp.get("generation") or "",
            "record_hash": RC.artifact_sha256(cand), "content_sha256": cand.get("content_sha256") or "",
            "review_digest": PC.approved_review_digest(cand), "revision_hash": (doc or {}).get("revision_hash") or "", "evidence_hash": evidence_hash(cand)}


def validate_registry(doc):
    """Structure of the closed registry. Raises LegacyError. Wildcards, blanks, unknown fields, duplicates and unknown sets are refused."""
    if not isinstance(doc, dict) or doc.get("schema") != SCHEMA or doc.get("closed") is not True:
        raise LegacyError("REGISTRY_INVALID", "schema or closed marker")
    entries = doc.get("entries")
    if not isinstance(entries, list) or not entries:
        raise LegacyError("REGISTRY_INVALID", "no entries")
    seen = set()
    for e in entries:
        if not isinstance(e, dict) or set(e) != set(BINDING_FIELDS) | {"set", "path"}:
            raise LegacyError("REGISTRY_INVALID", "entry fields")
        if e["set"] not in SETS or not isinstance(e["path"], str) or not e["path"]:
            raise LegacyError("REGISTRY_INVALID", "set or path")
        for k in BINDING_FIELDS:
            v = e[k]
            if not isinstance(v, str) or not v or any(ch in v for ch in "*?[]%") or v.strip() != v:
                raise LegacyError("REGISTRY_WILDCARD", "%s of %s is blank or a pattern" % (k, e.get("update_id")))
        meta = e["set"] == METADATA_ONLY_SET
        for k in HASH_FIELDS:
            if not (_is_hash(e[k]) or (meta and e[k] == NOT_APPLICABLE and k in ("review_digest", "revision_hash"))):
                raise LegacyError("REGISTRY_INVALID", "%s of %s is not a SHA-256" % (k, e["update_id"]))
        if not _is_commit(e["source_commit"]):
            raise LegacyError("REGISTRY_INVALID", "source_commit of %s" % e["update_id"])
        if e["generation_id"] != NOT_APPLICABLE and e["generation_id"] not in {p["generation"] for p in GC.PROMPT_CONTRACTS}:
            raise LegacyError("REGISTRY_INVALID", "generation_id of %s is not a registered generation" % e["update_id"])
        if e["generation_id"] != NOT_APPLICABLE and next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == e["generation_id"])["status"] != GC.LEGACY:
            raise LegacyError("REGISTRY_INVALID", "%s names the CURRENT generation; the registry covers legacy generations only" % e["update_id"])
        key = (e["set"], e["update_id"])
        if key in seen or e["path"] in seen:
            raise LegacyError("REGISTRY_INVALID", "duplicate entry %s" % (key,))
        seen.add(key)
        seen.add(e["path"])
    return entries


def load_registry(path=None):
    return validate_registry(_read(path or REGISTRY_PATH))


def lookup(binding, entries=None):
    """The registry entry whose 8 binding fields all equal `binding`. LegacyError LEGACY_NOT_REGISTERED otherwise (also for a changed artifact)."""
    entries = load_registry() if entries is None else entries
    for e in entries:
        if all(e[k] == binding.get(k) for k in BINDING_FIELDS):
            return e
    near = [e for e in entries if e["update_id"] == binding.get("update_id")]
    raise LegacyError("LEGACY_NOT_REGISTERED", "%s%s" % (str(binding.get("update_id"))[:60], " (an entry exists but a bound field differs)" if near else ""))


def verify_legacy_revision(cand, doc, parent, set_id, entries=None, repo=None, fixture_dir=None):
    """Generation-time verification of a stored legacy revision: the artifact must be registered exactly, its legacy generation must verify
    against its pinned commit, and the revision is re-verified (adp.revision_contract.verify_revision) against that generation. Returns the
    problem list ([] when it holds). Raises LegacyError / ContractError when unregistered or when the historical pin is unavailable."""
    entry = lookup(binding_of(cand, doc, set_id), entries)
    with GC.historical_verification(entry["generation_id"], repo, fixture_dir):
        return RC.verify_revision(doc, parent, cand)


def load_set(set_id, root=None):
    """[(update_id, path, candidate, revision doc or None)] of one candidate set as stored on disk."""
    root = root or ROOT
    base = os.path.join(root, SET_DIRS[set_id])
    out = []
    if set_id == METADATA_ONLY_SET:
        for fn in sorted(os.listdir(base)):
            if fn.endswith(".candidate.json"):
                c = _read(os.path.join(base, fn))
                out.append((c["update_id"], os.path.join(SET_DIRS[set_id], fn), c, None))
        return out
    for d in sorted(os.listdir(base)):
        rp = os.path.join(base, d, "record.candidate.json")
        if os.path.isfile(rp):
            vp = os.path.join(base, d, "revision.json")
            out.append((d, os.path.join(SET_DIRS[set_id], d, "record.candidate.json"), _read(rp), _read(vp) if os.path.isfile(vp) else None))
    return out


def evidence_dir_hash(set_id, uid, root=None):
    """SHA-256 over (relative file name, content SHA-256) of every file of the candidate directory: the evidence kept next to the record."""
    root = root or ROOT
    d = os.path.join(root, SET_DIRS[set_id], uid)
    rows = []
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            with open(os.path.join(d, fn), "rb") as f:
                rows.append([fn, hashlib.sha256(f.read()).hexdigest()])
    return sha256_text(canonical_json(rows))


def build_registry(root=None):
    """Registry document measured from the stored candidates (used once to create the data file; the file is then data, checked by tests)."""
    entries = []
    for sid in SETS:
        for uid, path, cand, doc in load_set(sid, root):
            b = binding_of(cand, doc, sid)
            entries.append(dict(b, set=sid, path=path))
    return {"schema": SCHEMA, "closed": True,
            "rule": "An artifact is verified under a legacy generation only if every one of the 8 binding fields equals the entry. No wildcard.",
            "entries": entries}


def stamp_migration_effect(cand, doc):
    """What replacing the legacy stamp by the CURRENT one would do to the hashes, computed on in-memory copies. Nothing is written."""
    cur = GC.prompt_contract_stamp(GC.current_prompt_contract())
    moved = copy.deepcopy(cand)
    moved["source_metadata"]["analysis"]["prompt_contract"] = cur
    before, after = binding_of(cand, doc), binding_of(moved, doc)
    eff = {"record_hash": [before["record_hash"], after["record_hash"]], "review_digest": [before["review_digest"], after["review_digest"]],
           "content_sha256": [before["content_sha256"], after["content_sha256"]]}
    if doc is not None:
        d2 = copy.deepcopy(doc)
        d2["prompt_contract"] = cur
        d2["artifact_sha256"] = after["record_hash"]
        d2.setdefault("verification", {})["artifact_sha256"] = after["record_hash"]
        d2.pop("revision_hash", None)
        eff["revision_hash"] = [doc.get("revision_hash"), sha256_text(canonical_json(d2))]
    eff["changed"] = sorted(k for k, v in eff.items() if v[0] != v[1])
    return eff, moved


def current_gate_causes(cands, reg):
    """Candidate Gate (the CURRENT contract) over each candidate on its own: {update_id: {"verdict", "block_checks": [{id, detail}]}}."""
    out = {}
    for uid, cand in cands:
        g = RC.run_gate_on([cand], reg)
        out[uid] = {"verdict": g["verdict"],
                    "block_checks": sorted(({"id": c["id"], "detail": c.get("detail", "")} for c in g["checks"]
                                            if c["result"] == "FAILED" and c["severity"] == "BLOCK"), key=lambda x: x["id"])}
    return out
