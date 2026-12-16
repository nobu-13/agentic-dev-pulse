"""Language-neutral semantic structure of a claim (Phase 1.1 semantic closure, WP5).

A semantic item says what one claim asserts, as a list of propositions. Each proposition has a role (FACT, INFERENCE, UNKNOWN or SCOPE_NOTE),
and its English and Japanese wording is written from that meaning, not translated from the other language and not appended to old text. The claim text
of both languages, the claim kind and its evidence are generated from the item (`apply_item`), so the two languages cannot drift apart in structure.

Checks (`validate_item`), none of which can be switched off:
  * the base text hash: the item names the hash of the claim text it replaces, so an item written for another text is refused (STALE_BASE);
  * a FACT claim holds only FACT and SCOPE_NOTE propositions and needs evidence references that exist in the record; advice goes into its own
    INFERENCE claim (`split`), never into a FACT claim;
  * an INFERENCE claim needs a basis in both languages; an UNKNOWN claim needs an allowed unknown_reason and checked sources;
  * a new text may not be the old text plus an appended sentence (MECHANICAL_APPEND) and may not contain known templated caveats;
  * a proposition may not copy a sentence of another claim of the record unless the base claim already had it (TRANSPLANT);
  * Japanese is written in です・ます (adp.ja_register);
  * an official check records the source file, the pinned commit and lines, and a result of CONFIRMED or NOT_CONFIRMABLE.
"""
import copy
import re

from . import ja_register as JR
from . import quality as Q
from .util import canonical_json, sha256_text

SCHEMA = "adp-semantic-claims/1"
ROLES = ("FACT", "INFERENCE", "UNKNOWN", "SCOPE_NOTE")
CLAIM_ID_RE = re.compile(r"^[a-z]+(-[a-z]+)*-[0-9]+$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")
# Templated caveat sentences that earlier mechanical edits appended to claim ends (audit findings A-001, B-003, B-001).
TEMPLATED = (
    "This link to AWS is the article's inference; the CHANGELOG does not mention AWS.",
    "この関連付けは記事の推論であり、CHANGELOG は AWS に言及していない。",
    "The content is general CI behavior, not AWS-specific.",
)
CHECK_RESULTS = ("CONFIRMED", "NOT_CONFIRMABLE")


def text_sha256(text):
    return sha256_text(canonical_json({"en": text.get("en"), "ja": text.get("ja")}))


def render(props):
    """Claim text of both languages from the propositions: English joined with a space, Japanese joined directly."""
    return {"en": " ".join(p["en"].strip() for p in props), "ja": "".join(p["ja"].strip() for p in props)}


def derive_kind(props):
    roles = {p["role"] for p in props}
    if "INFERENCE" in roles:
        return "INFERENCE"
    if roles == {"UNKNOWN"} or roles == {"UNKNOWN", "SCOPE_NOTE"}:
        return "UNKNOWN"
    return "FACT"


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.。])\s*", text or "") if len(s.strip()) >= 30]


def is_mechanical_append(before, after):
    """True when `after` is `before` with more text added at its end (in either language)."""
    for lang in ("en", "ja"):
        b, a = (before or {}).get(lang) or "", (after or {}).get(lang) or ""
        if b and len(a) > len(b) and a.startswith(b.rstrip()):
            return True
    return False


def _claims(rec):
    return {c["claim_id"]: c for c in rec.get("claims") or []}


def validate_item(item, rec):
    """Problems (list of codes with detail) of one item against the record it will be applied to. Empty list means it can be applied."""
    out = []
    uid = item.get("update_id")
    if uid != rec.get("update_id"):
        return ["UPDATE_ID_MISMATCH: %s vs %s" % (uid, rec.get("update_id"))]
    if not item.get("findings"):
        out.append("FINDINGS_MISSING")
    oc = item.get("official_check") or {}
    if oc.get("result") not in CHECK_RESULTS or not HEX40.match(oc.get("commit") or "") or not oc.get("source") or not oc.get("lines"):
        out.append("OFFICIAL_CHECK_INVALID")
    have = _claims(rec)
    base = have.get(item.get("claim_id"))
    if base is None:
        return out + ["BASE_CLAIM_MISSING: %s" % item.get("claim_id")]
    if item.get("before_text_sha256") != text_sha256(base["text"]):
        return out + ["STALE_BASE: %s" % item["claim_id"]]
    refs = {e["ref_id"] for e in rec.get("evidence_references") or []}
    others = [c for cid, c in have.items() if cid != item["claim_id"] and cid not in {x["claim_id"] for x in item.get("claims") or []}]
    for cl in item.get("claims") or []:
        cid = cl.get("claim_id")
        where = "%s/%s" % (uid, cid)
        props = cl.get("propositions") or []
        seen_ids = set()
        if not CLAIM_ID_RE.match(cid or ""):
            out.append("CLAIM_ID_INVALID: %s" % where)
        if cl.get("new") and cid in have:
            out.append("NEW_CLAIM_ID_EXISTS: %s" % where)
        if not cl.get("new") and cid not in have:
            out.append("CLAIM_MISSING: %s" % where)
        if not props:
            out.append("NO_PROPOSITIONS: %s" % where)
            continue
        for p in props:
            pid = "%s#%s" % (where, p.get("id"))
            if p.get("id") in seen_ids or not p.get("id"):
                out.append("PROPOSITION_ID_INVALID: %s" % pid)
            seen_ids.add(p.get("id"))
            if p.get("role") not in ROLES:
                out.append("ROLE_INVALID: %s" % pid)
            if not (p.get("en") or "").strip() or not (p.get("ja") or "").strip():
                out.append("LANGUAGE_MISSING: %s" % pid)
                continue
            if not p["ja"].strip().endswith("。"):
                out.append("JA_SENTENCE_END: %s" % pid)
            plain = JR.plain_sentences(p["ja"])
            if plain:
                out.append("JA_REGISTER_PLAIN: %s: %s" % (pid, plain[0][:40]))
            for t in TEMPLATED:
                if t in p["en"] or t in p["ja"]:
                    out.append("TEMPLATED_CAVEAT: %s" % pid)
            for lang in ("en", "ja"):
                for s in _sentences(p[lang]):
                    if s not in (base["text"].get(lang) or "") and any(s in (c["text"].get(lang) or "") for c in others):
                        out.append("TRANSPLANT: %s (%s)" % (pid, lang))
                        break
        text = render(props)
        kind = derive_kind(props)
        if cl.get("kind") != kind:
            out.append("KIND_MISMATCH: %s declares %s, propositions give %s" % (where, cl.get("kind"), kind))
        roles = {p.get("role") for p in props}
        if cl.get("kind") == "FACT":
            if roles - {"FACT", "SCOPE_NOTE"}:
                out.append("FACT_CLAIM_HOLDS_NON_FACT: %s (split the advice into its own claim)" % where)
            ev = cl.get("evidence_refs") or []
            if not ev or set(ev) - refs:
                out.append("FACT_EVIDENCE_INVALID: %s" % where)
        elif cl.get("kind") == "INFERENCE":
            bi = cl.get("basis_i18n") or {}
            if not (bi.get("en") or "").strip() or not (bi.get("ja") or "").strip():
                out.append("INFERENCE_BASIS_MISSING: %s" % where)
            if set(cl.get("evidence_refs") or []) - refs:
                out.append("EVIDENCE_UNKNOWN_REF: %s" % where)
        elif cl.get("kind") == "UNKNOWN":
            if cl.get("unknown_reason") not in Q.UNKNOWN_REASONS or not cl.get("checked_sources"):
                out.append("UNKNOWN_REASON_MISSING: %s" % where)
        if not cl.get("new") and cid == item["claim_id"] and is_mechanical_append(base["text"], text):
            out.append("MECHANICAL_APPEND: %s" % where)
    return out


def validate_record_edits(doc, rec):
    out = []
    uid = rec.get("update_id")
    for e in doc.get("record_edits") or []:
        if e.get("update_id") != uid:
            continue
        cur = rec.get(e.get("field"))
        if e.get("field") not in ("title", "summary") or not isinstance(cur, dict):
            out.append("RECORD_FIELD_INVALID: %s/%s" % (uid, e.get("field")))
        elif e.get("before_text_sha256") != text_sha256(cur):
            out.append("STALE_BASE: %s/%s" % (uid, e["field"]))
        elif is_mechanical_append(cur, e):
            out.append("MECHANICAL_APPEND: %s/%s" % (uid, e["field"]))
        elif JR.plain_sentences(e.get("ja", "")) and e["field"] == "summary":
            out.append("JA_REGISTER_PLAIN: %s/%s" % (uid, e["field"]))
        if not e.get("findings"):
            out.append("FINDINGS_MISSING: %s/%s" % (uid, e.get("field")))
    for e in doc.get("quick_summary_edits") or []:
        if e.get("update_id") != uid:
            continue
        qs = (((rec.get("source_metadata") or {}).get("analysis") or {}).get("quick_summary")) or []
        hit = [q for q in qs if q.get("claim_ids") == e.get("claim_ids")]
        if len(hit) != 1:
            out.append("QUICK_SUMMARY_NOT_FOUND: %s/%s" % (uid, e.get("claim_ids")))
        elif e.get("before_text_sha256") != text_sha256(hit[0]["text"]):
            out.append("STALE_BASE: %s/quick_summary" % uid)
        elif JR.plain_sentences(e.get("ja", "")):
            out.append("JA_REGISTER_PLAIN: %s/quick_summary" % uid)
    return out


def _apply_claim(rec, item, cl):
    claims = rec["claims"]
    text = render(cl["propositions"])
    if cl.get("new"):
        anchor = item["claim_id"]
        tpl = copy.deepcopy(next(c for c in claims if c["claim_id"] == anchor))
        for k in ("basis", "basis_i18n", "unknown_reason", "checked_sources", "contextual", "classification"):
            tpl.pop(k, None)
        new = tpl
        new["claim_id"] = cl["claim_id"]
        idx = next(i for i, c in enumerate(claims) if c["claim_id"] == anchor)
        claims.insert(idx + 1, new)
        sections = ((rec.get("source_metadata") or {}).get("analysis") or {}).get("sections") or {}
        for lst in sections.values():
            if anchor in lst and cl["claim_id"] not in lst:
                lst.insert(lst.index(anchor) + 1, cl["claim_id"])
        claim = new
    else:
        claim = next(c for c in claims if c["claim_id"] == cl["claim_id"])
    claim["text"] = text
    claim["kind"] = cl["kind"]
    claim["evidence_refs"] = list(cl.get("evidence_refs") or [])
    for k in ("classification", "basis", "basis_i18n", "unknown_reason", "checked_sources"):
        if k in cl:
            claim[k] = copy.deepcopy(cl[k])
        elif k in claim and k in ("unknown_reason", "checked_sources") and cl["kind"] != "UNKNOWN":
            del claim[k]
    if cl["kind"] == "FACT":
        claim.pop("basis", None)
        claim.pop("basis_i18n", None)


def apply_item(rec, item):
    """Apply one validated item to `rec` (in place). Refuses an item that does not validate."""
    bad = validate_item(item, rec)
    if bad:
        raise ValueError("semantic item %s/%s refused: %s" % (item.get("update_id"), item.get("claim_id"), "; ".join(bad)))
    for cl in item["claims"]:
        _apply_claim(rec, item, cl)
    return rec


def apply_all(rec, doc):
    """Apply every item, record edit and quick summary edit of `doc` that belongs to this record. Order is the file order."""
    uid = rec["update_id"]
    for item in doc.get("items") or []:
        if item["update_id"] == uid:
            apply_item(rec, item)
    bad = validate_record_edits(doc, rec)
    if bad:
        raise ValueError("semantic edits refused: " + "; ".join(bad))
    for e in doc.get("record_edits") or []:
        if e["update_id"] == uid:
            rec[e["field"]] = {"en": e["en"], "ja": e["ja"]}
    for e in doc.get("quick_summary_edits") or []:
        if e["update_id"] == uid:
            for q in rec["source_metadata"]["analysis"]["quick_summary"]:
                if q.get("claim_ids") == e["claim_ids"]:
                    q["text"] = {"en": e["en"], "ja": e["ja"]}
    return rec


def finding_status(doc):
    """{finding_id: status} from the status table of the document."""
    return {s["finding_id"]: s for s in doc.get("finding_status") or []}
