"""Phase 2 WP7.2-C: analysis / revision compatibility adapter and JA/EN claim parity checks (synthetic, structural, no model).

This is a Phase 2 specific module. It does NOT adopt the Phase 1.1 `adp-revision/1` contract and it never ingests a Phase 1.1
revision candidate: an input that carries a Phase 1.1 schema marker is refused (PHASE11_CANDIDATE_NOT_INGESTED). The input shape is
`adp-kiro-revision-compat-input/v1`, defined here, and every input must say `synthetic: true`.

`classify_revision(previous, current)` maps the pair of two synthetic analysis states onto revision scenarios:
NEW, CORRECTION_CANDIDATE, CLAIM_ADDED, CLAIM_REMOVED, CLAIM_TYPE_CHANGED, CLAIM_TEXT_CHANGED, SCOPE_CHANGED, EVIDENCE_CHANGED,
PROMPT_CHANGED, HAND_EDIT. Any scenario except NEW and UNCHANGED sets `awaiting_independent_reanalysis` until the input says an
independent reanalysis exists (the boolean `independent_reanalysis` is exactly true) and the current analysis is not a hand edit. The flag is
SELF-ASSERTED by the input: this module does not tie it to a distinct analysis hash or record id, so a later stage must verify it.
A hand edit is a scenario even as a first analysis (previous is None). The result is always `CANDIDATE_UNAPPROVED` with
`approval: None`: nothing here approves content, and an equal hash is never read as approval.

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
STATE_KEYS = {"schema_version", "synthetic", "record_id", "claims", "scope_sha256", "evidence_sha256", "prompt_generation", "origin",
              "independent_reanalysis"}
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
    for k in ("scope_sha256", "evidence_sha256", "prompt_generation", "record_id"):
        if not isinstance(doc.get(k), str) or not doc[k]:
            raise CompatError("INPUT_MALFORMED", "%s: %s" % (label, k))
    return {c["id"]: c for c in claims}


def classify_revision(previous, current):
    """previous: input state or None (first analysis). current: input state. Returns the compatibility result (no I/O)."""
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
    reanalysed = current.get("independent_reanalysis") is True and current["origin"] == "AGENT_ANALYSIS"
    awaiting = needs and not reanalysed
    return {"schema_version": RESULT_SCHEMA, "synthetic": True, "record_id": current["record_id"], "scenarios": scen, "details": details,
            "state": CANDIDATE_STATE, "approval": None, "awaiting_independent_reanalysis": awaiting,
            "phase11_contract": "NOT_ADOPTED", "current_sha256": sha256_text(canonical_json(current))}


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
