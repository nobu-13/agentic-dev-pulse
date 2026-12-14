"""Phase 2 WP7.2-C: analysis / revision compatibility adapter and JA/EN claim parity checks (synthetic, structural, no model).

This is a Phase 2 specific module. It does NOT adopt the Phase 1.1 `adp-revision/1` contract and it never ingests a Phase 1.1
revision candidate: an input that carries a Phase 1.1 schema marker is refused (PHASE11_CANDIDATE_NOT_INGESTED). The input shape is
`adp-kiro-revision-compat-input/v1`, defined here, and every input must say `synthetic: true`.

`classify_revision(previous, current)` maps the pair of two synthetic analysis states onto revision scenarios:
NEW, CORRECTION_CANDIDATE, CLAIM_ADDED, CLAIM_REMOVED, CLAIM_TYPE_CHANGED, CLAIM_TEXT_CHANGED, SCOPE_CHANGED, EVIDENCE_CHANGED,
PROMPT_CHANGED, HAND_EDIT. Any scenario except NEW and UNCHANGED sets `awaiting_independent_reanalysis`, and nothing in this module clears
it (FEAT-004, Track D). The input boolean `independent_reanalysis` is still accepted as a boolean (a non-boolean is malformed) but it is
SELF-ASSERTED and ignored: it never changes `awaiting_independent_reanalysis` or `independence`. What a caller can supply instead is a
reanalysis record (`adp-kiro-reanalysis-record/v1`, see `verify_reanalysis_record`) bound by hash to the record id, previous and current
revision hashes, analysis input hash, evidence hash, prompt contract version and reanalysis artifact hash. A record that verifies proves
HASH BINDING only (`independence: HASH_BOUND_INDEPENDENCE_UNPROVEN`): the reviewer identity is a self-reported string, there is no trust
anchor and no human approval mechanism in this module, so independence stays `BLOCKED_NO_TRUST_ANCHOR`. A record that does not verify is
reported with its rejection codes. A hand edit is a scenario even as a first analysis (previous is None). The result is always
`CANDIDATE_UNAPPROVED` with `approval: None`: nothing here approves content, and an equal hash is never read as approval.

`check_claim_parity` is a STRUCTURAL STUB. It compares what can be compared without understanding language: numbers, versions,
product names, regions, plans, negation, the UNKNOWN type and the fact / insight type of one claim pair. It cannot judge whether a
translation is faithful. A pass is not a translation review (NOT_EXECUTED: human bilingual review).
"""
import re
import unicodedata

from . import kiro_analysis as KA
from .util import canonical_json, sha256_text

INPUT_SCHEMA = "adp-kiro-revision-compat-input/v1"
RESULT_SCHEMA = "adp-kiro-revision-compat/v1"
PHASE11_SCHEMA_MARKERS = ("adp-revision/1", "adp-revision/v1")
CANDIDATE_STATE = "CANDIDATE_UNAPPROVED"
SCENARIOS = ("NEW", "UNCHANGED", "CORRECTION_CANDIDATE", "CLAIM_ADDED", "CLAIM_REMOVED", "CLAIM_TYPE_CHANGED", "CLAIM_TEXT_CHANGED",
             "SCOPE_CHANGED", "EVIDENCE_CHANGED", "PROMPT_CHANGED", "HAND_EDIT")
ORIGINS = ("AGENT_ANALYSIS", "HAND_EDIT")
RECORD_SCHEMA = "adp-kiro-reanalysis-record/v1"
NO_PREVIOUS = "0" * 64  # previous_revision_sha256 of a first analysis
VERDICTS = ("CONFIRMED", "CHANGES_REQUESTED", "REJECTED")
INDEPENDENCE_BLOCKED = "BLOCKED_NO_TRUST_ANCHOR"
INDEPENDENCE_NOT_APPLICABLE = "NOT_APPLICABLE"
INDEPENDENCE_NOT_PROVEN = "NOT_PROVEN"
INDEPENDENCE_HASH_BOUND = "HASH_BOUND_INDEPENDENCE_UNPROVEN"
RECORD_KEYS = {"schema_version", "synthetic", "record_id", "previous_revision_sha256", "current_revision_sha256", "analysis_input_sha256",
               "evidence_sha256", "prompt_contract_version", "reanalysis_artifact_sha256", "reviewer", "verdict", "record_sha256"}
REVIEWER_KEYS = {"identity", "claim"}
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
STATE_KEYS = {"schema_version", "synthetic", "record_id", "claims", "scope_sha256", "evidence_sha256", "prompt_generation", "origin",
              "independent_reanalysis", "analysis_input_sha256"}
CLAIM_KEYS = {"id", "type", "text"}


class CompatError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code
        self.detail = detail


def _state(doc, label):
    if not isinstance(doc, dict):
        raise CompatError("INPUT_MALFORMED", label)
    marker = doc.get("schema_version", doc.get("schema"))
    if marker in PHASE11_SCHEMA_MARKERS or any(k in doc for k in ("content_revision", "is_new_analysis", "prompt_contract_stamp")):
        raise CompatError("PHASE11_CANDIDATE_NOT_INGESTED", label)
    if marker != INPUT_SCHEMA:
        raise CompatError("INPUT_SCHEMA_UNKNOWN", "%s: %r" % (label, marker))
    if doc.get("synthetic") is not True:
        raise CompatError("INPUT_NOT_SYNTHETIC", label)
    if set(doc) - STATE_KEYS:
        raise CompatError("INPUT_UNKNOWN_KEYS", "%s: %s" % (label, sorted(set(doc) - STATE_KEYS)))
    if doc.get("origin") not in ORIGINS:
        raise CompatError("INPUT_ORIGIN_INVALID", label)
    claims = doc.get("claims")
    if not isinstance(claims, list):
        raise CompatError("INPUT_MALFORMED", "%s: claims" % label)
    seen = set()
    for c in claims:
        if not isinstance(c, dict) or set(c) != CLAIM_KEYS or c["type"] not in KA.TYPES or not isinstance(c["id"], str) \
                or not isinstance(c["text"], str):
            raise CompatError("INPUT_MALFORMED", "%s: claim" % label)
        if c["id"] in seen:
            raise CompatError("INPUT_MALFORMED", "%s: duplicate claim id %s" % (label, c["id"]))
        seen.add(c["id"])
    if "independent_reanalysis" in doc and not isinstance(doc["independent_reanalysis"], bool):
        raise CompatError("INPUT_MALFORMED", "%s: independent_reanalysis must be a boolean" % label)
    if "analysis_input_sha256" in doc and not (isinstance(doc["analysis_input_sha256"], str) and _HEX64.match(doc["analysis_input_sha256"])):
        raise CompatError("INPUT_MALFORMED", "%s: analysis_input_sha256" % label)
    for k in ("scope_sha256", "evidence_sha256", "prompt_generation", "record_id"):
        if not isinstance(doc.get(k), str) or not doc[k]:
            raise CompatError("INPUT_MALFORMED", "%s: %s" % (label, k))
    return {c["id"]: c for c in claims}


def revision_sha256(state):
    """Revision hash of one input state. The self-asserted boolean is not part of the revision (it is ignored), so a record bound to this
    hash cannot be made stale or valid by flipping the flag."""
    return sha256_text(canonical_json({k: v for k, v in state.items() if k != "independent_reanalysis"}))


def reanalysis_record_sha256(record):
    return sha256_text(canonical_json({k: v for k, v in record.items() if k != "record_sha256"}))


def make_reanalysis_record(previous, current, *, reviewer_identity, verdict, reanalysis_artifact_sha256, analysis_input_sha256=None):
    """Synthetic helper that BINDS the hashes of two states into a record (fixtures and tests). It proves nothing about who reanalysed or
    whether the artifact exists: the reviewer is recorded as SELF_REPORTED and the hashes are copied from the states."""
    rec = {"schema_version": RECORD_SCHEMA, "synthetic": True, "record_id": current["record_id"],
           "previous_revision_sha256": NO_PREVIOUS if previous is None else revision_sha256(previous),
           "current_revision_sha256": revision_sha256(current),
           "analysis_input_sha256": analysis_input_sha256 or current.get("analysis_input_sha256"),
           "evidence_sha256": current["evidence_sha256"], "prompt_contract_version": current["prompt_generation"],
           "reanalysis_artifact_sha256": reanalysis_artifact_sha256,
           "reviewer": {"identity": reviewer_identity, "claim": "SELF_REPORTED"}, "verdict": verdict}
    rec["record_sha256"] = reanalysis_record_sha256(rec)
    return rec


ARTIFACT_BINDING = (("record_id", "record_id"), ("previous_revision_sha256", "previous_revision_sha256"),
                    ("current_revision_sha256", "current_revision_sha256"), ("analysis_input_sha256", "analysis_input_sha256"),
                    ("evidence_sha256", "evidence_sha256"), ("prompt_contract_version", "prompt_contract_version"))


def verify_reanalysis_record(record, previous, current, artifact=None, require_binding=False):
    """Returns a sorted list of rejection codes (empty: the record is hash bound to exactly this record id and this pair of revisions).
    An empty list is NOT a proof of independence: the reviewer is self-reported and there is no trust anchor (see module doc).
    `previous`/`current` are validated input states (previous may be None); `artifact`, when given, is the object whose canonical JSON
    must hash to reanalysis_artifact_sha256. The artifact is MANDATORY (ARTIFACT_MISSING): a 64 hex string in the record proves nothing until
    it is recomputed from the actual artifact. An artifact that names a record id, revision, analysis input, evidence or prompt generation
    must name the ones of this pair (ARTIFACT_STALE: reuse of an artifact made for another revision). `require_binding` (the pipeline) also
    demands that the artifact names all of them (ARTIFACT_UNBOUND)."""
    _state(current, "current")
    if previous is not None:
        _state(previous, "previous")
    if not isinstance(record, dict):
        return ["RECORD_MALFORMED"]
    codes = set()
    if record.get("schema_version") != RECORD_SCHEMA or record.get("synthetic") is not True or set(record) - RECORD_KEYS \
            or RECORD_KEYS - set(record):
        codes.add("RECORD_MALFORMED")
    for k in ("previous_revision_sha256", "current_revision_sha256", "analysis_input_sha256", "reanalysis_artifact_sha256",
              "record_sha256"):
        if not (isinstance(record.get(k), str) and _HEX64.match(record[k])):
            codes.add("RECORD_MALFORMED")
    if not all(isinstance(record.get(k), str) and record[k] for k in ("prompt_contract_version", "record_id", "evidence_sha256")):
        codes.add("RECORD_MALFORMED")
    rv = record.get("reviewer")
    if not isinstance(rv, dict) or set(rv) != REVIEWER_KEYS or not isinstance(rv.get("identity"), str) or not rv["identity"].strip():
        codes.add("REVIEWER_MALFORMED")
    elif rv.get("claim") != "SELF_REPORTED":
        codes.add("REVIEWER_CLAIM_UNSUPPORTED")  # a claim of verified identity or independence has no anchor to rest on
    if record.get("verdict") not in VERDICTS:
        codes.add("VERDICT_INVALID")
    if codes & {"RECORD_MALFORMED"}:
        return sorted(codes)
    if record["record_sha256"] != reanalysis_record_sha256(record):
        codes.add("RECORD_HASH_MISMATCH")
    if record["record_id"] != current["record_id"]:
        codes.add("RECORD_ID_MISMATCH")
    if previous is not None and previous["record_id"] != current["record_id"]:
        codes.add("PREVIOUS_RECORD_ID_MISMATCH")  # a hash-bound previous state of another record is not this record's previous revision
    want_prev = NO_PREVIOUS if previous is None else revision_sha256(previous)
    if record["previous_revision_sha256"] != want_prev:
        codes.add("STALE_PREVIOUS_REVISION")
    if record["current_revision_sha256"] != revision_sha256(current):
        codes.add("STALE_CURRENT_REVISION")
    if current.get("analysis_input_sha256") is None:
        codes.add("ANALYSIS_INPUT_UNBOUND")
    elif record["analysis_input_sha256"] != current["analysis_input_sha256"]:
        codes.add("ANALYSIS_INPUT_MISMATCH")
    if record["evidence_sha256"] != current["evidence_sha256"]:
        codes.add("EVIDENCE_MISMATCH")
    if record["prompt_contract_version"] != current["prompt_generation"]:
        codes.add("PROMPT_CONTRACT_MISMATCH")
    if record["reanalysis_artifact_sha256"] in (want_prev, record["current_revision_sha256"]):
        codes.add("ARTIFACT_NOT_DISTINCT")  # the artifact is the previous or the current analysis itself, not a separate reanalysis
    if artifact is None:
        codes.add("ARTIFACT_MISSING")
    else:
        try:
            if sha256_text(canonical_json(artifact)) != record["reanalysis_artifact_sha256"]:
                codes.add("ARTIFACT_HASH_MISMATCH")
        except (TypeError, ValueError):
            codes.add("ARTIFACT_HASH_MISMATCH")
        if not isinstance(artifact, dict):
            codes.add("ARTIFACT_UNBOUND")
        else:
            for ak, rk in ARTIFACT_BINDING:
                if ak not in artifact:
                    if require_binding:
                        codes.add("ARTIFACT_UNBOUND")
                elif artifact[ak] != record[rk]:
                    codes.add("ARTIFACT_STALE")
    if current["origin"] != "AGENT_ANALYSIS":
        codes.add("HAND_EDIT_NOT_REANALYSIS")
    return sorted(codes)


# Field correspondence between the Phase 1.1 `adp-revision/1` document (read only, never ingested) and the reanalysis record.
PHASE11_FIELD_MAP = (
    ("update_id", "record_id"),
    ("parent_record_sha256", "previous_revision_sha256"),
    ("revision_hash", "current_revision_sha256"),
    ("input.input_sha256", "analysis_input_sha256"),
    ("prompt_contract.generation", "prompt_contract_version"),
    ("artifact_sha256", "reanalysis_artifact_sha256"),
    ("independent_verification.by", "reviewer.identity"),
    ("independent_verification.state", "verdict"),
)
PHASE11_UNMAPPED = ("evidence_sha256",)  # adp-revision/1 lists evidence_refs ids, not one evidence digest


_MISSING = object()


def _dig(doc, path):
    for part in path.split("."):
        if not isinstance(doc, dict) or part not in doc:
            return _MISSING
        doc = doc[part]
    return doc


def phase11_compat(doc):
    """Read only comparison of one Phase 1.1 `adp-revision/1` document with the reanalysis record contract. Returns
    {schema, ingested: False, mapped: {record field: the Phase 1.1 key exists}, null_fields, unmapped, independence}. Nothing is converted or stored, and the Phase 1.1
    contract is not changed. A Phase 1.1 `independent_verification` of state VERIFIED names a verifier (`by`) and an artifact hash: here
    that is a self-reported name bound to a hash, so it maps to HASH_BOUND at most and never to proven independence."""
    if not isinstance(doc, dict) or doc.get("schema") not in PHASE11_SCHEMA_MARKERS:
        raise CompatError("PHASE11_SCHEMA_UNKNOWN", repr((doc or {}).get("schema") if isinstance(doc, dict) else None))
    mapped = {ours: _dig(doc, theirs) is not _MISSING for theirs, ours in PHASE11_FIELD_MAP}
    nulls = sorted(ours for theirs, ours in PHASE11_FIELD_MAP if _dig(doc, theirs) is None)
    iv = doc.get("independent_verification") if isinstance(doc.get("independent_verification"), dict) else {}
    return {"schema": doc["schema"], "ingested": False, "mapped": mapped, "null_fields": nulls, "unmapped": list(PHASE11_UNMAPPED),
            "approval_state": doc.get("approval_state"), "phase11_verification_state": iv.get("state"),
            "independence": INDEPENDENCE_NOT_PROVEN if iv.get("state") != "VERIFIED" else INDEPENDENCE_HASH_BOUND,
            "independence_verified": False}


def classify_revision(previous, current, reanalysis_record=None, artifact=None, require_binding=False):
    """previous: input state or None (first analysis). current: input state. reanalysis_record: optional `adp-kiro-reanalysis-record/v1`.
    Returns the compatibility result (no I/O)."""
    cur = _state(current, "current")
    scen, details = [], {}
    if previous is None:
        scen.append("NEW")
        if current["origin"] == "HAND_EDIT":
            scen.append("HAND_EDIT")
        prev = {}
    else:
        prev = _state(previous, "previous")
        if previous["record_id"] != current["record_id"]:
            raise CompatError("RECORD_ID_MISMATCH", "%s != %s" % (previous["record_id"], current["record_id"]))
        added, removed = sorted(set(cur) - set(prev)), sorted(set(prev) - set(cur))
        retyped = sorted(i for i in set(cur) & set(prev) if cur[i]["type"] != prev[i]["type"])
        edited = sorted(i for i in set(cur) & set(prev) if cur[i]["type"] == prev[i]["type"] and cur[i]["text"] != prev[i]["text"])
        for name, ids in (("CLAIM_ADDED", added), ("CLAIM_REMOVED", removed), ("CLAIM_TYPE_CHANGED", retyped), ("CLAIM_TEXT_CHANGED", edited)):
            if ids:
                scen.append(name)
                details[name] = ids
        for name, key in (("SCOPE_CHANGED", "scope_sha256"), ("EVIDENCE_CHANGED", "evidence_sha256"), ("PROMPT_CHANGED", "prompt_generation")):
            if previous[key] != current[key]:
                scen.append(name)
        if current["origin"] == "HAND_EDIT":
            scen.append("HAND_EDIT")
        if scen:
            if any(s in scen for s in ("CLAIM_REMOVED", "CLAIM_TYPE_CHANGED", "CLAIM_TEXT_CHANGED", "CLAIM_ADDED", "EVIDENCE_CHANGED")) or "HAND_EDIT" in scen:
                scen.insert(0, "CORRECTION_CANDIDATE")
        else:
            scen.append("UNCHANGED")
    needs = bool(scen) and not set(scen) <= {"NEW", "UNCHANGED"}
    awaiting = needs  # never cleared here: neither the boolean nor a hash bound record proves an independent reanalysis
    record = {"status": "ABSENT", "codes": []}
    if reanalysis_record is not None:
        codes = verify_reanalysis_record(reanalysis_record, None if previous is None else previous, current, artifact, require_binding) if needs \
            else ["REANALYSIS_NOT_REQUIRED"]
        record = {"status": "REJECTED" if codes else ("HASH_BOUND" if reanalysis_record["verdict"] == "CONFIRMED" else "HASH_BOUND_NOT_CONFIRMED"),
                  "codes": codes}
    independence = INDEPENDENCE_NOT_APPLICABLE if not needs else (
        INDEPENDENCE_HASH_BOUND if record["status"] == "HASH_BOUND" else INDEPENDENCE_NOT_PROVEN)
    return {"schema_version": RESULT_SCHEMA, "synthetic": True, "record_id": current["record_id"], "scenarios": scen, "details": details,
            "state": CANDIDATE_STATE, "approval": None, "awaiting_independent_reanalysis": awaiting,
            "phase11_contract": "NOT_ADOPTED", "current_sha256": sha256_text(canonical_json(current)),
            "revision_sha256": revision_sha256(current), "reanalysis_record": record, "independence": independence,
            "independence_verified": False, "independence_blocker": INDEPENDENCE_BLOCKED if needs else None,
            "self_asserted_flag": {"value": current.get("independent_reanalysis"), "effect": "IGNORED"}}


# ------------------------------------------------------------------------------------------------ JA / EN parity (stub)
PARITY_LABEL = "STRUCTURAL_STUB"
PLAN_WORDS = ("free", "pro", "pro+", "power", "team", "business", "enterprise")
REGION_WORDS = {"tokyo": "東京", "japan": "日本", "us": "米国", "eu": "EU", "europe": "欧州", "asia": "アジア"}
JA_NEG_RE = re.compile(r"ない|ません|ず(?:に)?|未|不可|なし|ではなく|できません|されていません|していません|ありません|無し")
JA_REVERSE_NEG_RE = re.compile(r"ないわけではない|ないとは限らない")


def _nums(text):
    return sorted(KA.NUM_RE.findall(unicodedata.normalize("NFKC", text)))


def _words(text, vocab):
    low = unicodedata.normalize("NFKC", text).lower()
    return {w for w in vocab if re.search(r"(?<![\w+])" + re.escape(w) + r"(?![\w+])", low)}


def check_claim_parity(en, ja, en_type, ja_type, products=("Kiro",)):
    """Structural comparison of one claim in two languages. Returns a sorted list of mismatch codes (empty = no structural mismatch).
    Label: STRUCTURAL_STUB. It does not judge translation quality."""
    out = set()
    if en_type != ja_type:
        out.add("TYPE_MISMATCH")
        if "UNKNOWN" in (en_type, ja_type):
            out.add("UNKNOWN_MISMATCH")
        if {en_type, ja_type} & {"SOURCE_FACT"} and {en_type, ja_type} & {"TECHNICAL_INTERPRETATION", "ORIGINAL_INSIGHT"}:
            out.add("FACT_INSIGHT_MISMATCH")
    if _nums(en) != _nums(ja):
        out.add("NUMBER_MISMATCH")
    en_v = sorted(m for m in KA.VERSION_RE.findall(unicodedata.normalize("NFKC", en)))
    ja_v = sorted(m for m in KA.VERSION_RE.findall(unicodedata.normalize("NFKC", ja)))
    if [v.lstrip("v") for v in en_v] != [v.lstrip("v") for v in ja_v]:
        out.add("VERSION_MISMATCH")
    if _words(en, [p.lower() for p in products]) != _words(ja, [p.lower() for p in products]):
        out.add("PRODUCT_MISMATCH")
    if _words(en, PLAN_WORDS) != _words(ja, PLAN_WORDS):
        out.add("PLAN_MISMATCH")
    en_reg = set(KA.REGION_RE.findall(en.lower())) | {k for k in REGION_WORDS if re.search(r"\b" + k + r"\b", en.lower())}
    ja_reg = set(KA.REGION_RE.findall(ja.lower())) | {k for k, v in REGION_WORDS.items() if v in ja or re.search(r"\b" + k + r"\b", ja.lower())}
    if en_reg != ja_reg:
        out.add("REGION_MISMATCH")
    en_neg = bool(KA.NEGATION_RE.search(en)) or bool(re.search(r"\bno\b|\bunavailable\b", en, re.I))
    ja_neg = bool(JA_NEG_RE.search(ja)) and not JA_REVERSE_NEG_RE.search(ja)
    if en_neg != ja_neg:
        out.add("NEGATION_MISMATCH")
    return sorted(out)


def check_pairs(pairs, products=("Kiro",)):
    """pairs: [{id, en, ja, en_type, ja_type}]. Returns {label, ok, mismatches: {id: [codes]}}."""
    bad = {}
    for p in pairs:
        codes = check_claim_parity(p["en"], p["ja"], p["en_type"], p["ja_type"], products)
        if codes:
            bad[p["id"]] = codes
    return {"label": PARITY_LABEL, "ok": not bad, "mismatches": bad, "translation_review": "NOT_EXECUTED"}
