"""Crew readiness classification (Phase 1.1 crew readiness, WP2).

Reusable logic for the Crew handoff generator. It answers three questions from the revision documents only (no model call, no source read):

1. Which of the deterministic fixes (adp.reanalysis_triage DETERMINISTIC_SUFFICIENT) may be checked by sampling, and which need an
   evidence check of every item? A fix is sampled only when it is a pure style, notation or display change. Everything that can alter what
   a claim asserts is an all-item evidence check: technical meaning, FACT / INFERENCE / UNKNOWN, evidence references, applicability,
   safety, and hand-written technical claims (a claim rewritten from a semantic item, an INFERENCE basis written by hand, a removal).
2. Which items does a 20 percent sample cover? The draw is seeded and stratified by update, so it is reproducible.
   If the sample finds a technical defect, the fix class it came from switches to a check of every item (`escalate`).
3. Which Japanese plain-form sentences are real correction targets? Quotes, code, headings, noun endings and technical identifiers are
   excluded, and every exclusion is counted.

The module classifies; it never says a claim is true and never verifies the sample. Sample results come from a reviewer.
"""
import collections
import math
import random
import re
import unicodedata

from . import ja_register as JR
from . import reanalysis_triage as TR

EVIDENCE_CHECK_ALL = "EVIDENCE_CHECK_ALL"
STYLE_SAMPLE = "STYLE_SAMPLE_20PCT"
SAMPLE_RATE = 0.2
SAMPLE_SEED = "adp-phase1.1-crew-readiness-wp2-v1"

# Technical categories. A deterministic fix with any of these goes into the all-item evidence check.
TECHNICAL_MEANING = "TECHNICAL_MEANING_CHANGE"
KIND_STATE = "FACT_INFERENCE_UNKNOWN_CHANGE"
EVIDENCE_REF = "EVIDENCE_REF_CHANGE"
APPLICABILITY = "APPLICABILITY_CHANGE"
SAFETY = "SAFETY_CHANGE"
HAND_WRITTEN = "HAND_WRITTEN_TECHNICAL_CLAIM"
TECHNICAL_CATEGORIES = (TECHNICAL_MEANING, KIND_STATE, EVIDENCE_REF, APPLICABILITY, SAFETY, HAND_WRITTEN)

# Style classes (the "fix class" an escalation switches).
STYLE_REGISTER = "STYLE_REGISTER"      # plain form to desu/masu, whitespace, punctuation
STYLE_NOTATION = "STYLE_NOTATION"      # number or pronoun notation (ひとつ -> 1つ, あなた -> 利用者) on top of register

APPLICABILITY_PREFIXES = ("applicability-", "compatibility-", "constraints-")
SAFETY_PREFIXES = ("security-considerations-",)
SAFETY_WORDS = re.compile(r"approv|guard|security|safety|permission|credential|secret|risk|承認|ガード|セキュリティ|安全|権限|認証|リスク", re.I)
_ASCII_TOKEN = re.compile(r"[A-Za-z0-9_./#:\-]+")
_NOTATION_PAIRS = (("ひとつ", "1つ"), ("ふたつ", "2つ"), ("みっつ", "3つ"), ("あなた", "利用者"))
_DROP = re.compile(r"[\s、。,.()（）「」]")


def _notation(s):
    s = unicodedata.normalize("NFKC", s or "")
    for a, b in _NOTATION_PAIRS:
        s = s.replace(a, b)
    return s


def _register_only(s):
    return _DROP.sub("", JR.to_desu_masu(unicodedata.normalize("NFKC", s or ""))[0])


def _full(s):
    return _DROP.sub("", JR.to_desu_masu(_notation(s))[0])


def _tokens(s):
    return collections.Counter(_ASCII_TOKEN.findall(_notation(s)))


def ja_style_class(before, after):
    """STYLE_REGISTER / STYLE_NOTATION when the Japanese change is notation only, else None. ASCII identifiers, numbers and the wording
    must be equal after the normalization; any added, removed or replaced word (including a terminology change) is not style."""
    if _tokens(before) != _tokens(after):
        return None
    if _register_only(before) == _register_only(after):
        return STYLE_REGISTER
    if _full(before) == _full(after):
        return STYLE_NOTATION
    return None


def classify_deterministic(update_id, claim_id, changes, kind, triage_reasons):
    """changes: revision change entries of ONE claim. kind: the claim kind in the candidate. Returns a dict with the class, the technical
    categories (empty for a sampled style fix), the style class and a reason sentence."""
    by_field = {c["field"]: c for c in changes}
    fields = sorted(by_field)
    cats, style, why = [], None, []
    whole = by_field.get("claim")
    if whole is not None and whole["after"] is None:
        cats.append(TECHNICAL_MEANING)
        why.append("The claim was removed; whether the removal drops a true statement has to be checked against the pinned source.")
    if "SEMANTIC_ITEM_OFFICIAL_CHECK_CONFIRMED" in triage_reasons:
        cats += [HAND_WRITTEN, TECHNICAL_MEANING]
        why.append("English text was rewritten by hand from a semantic item; this was counted deterministic before and is a hand-written technical claim.")
    if {"basis", "basis_i18n", "unknown_reason", "checked_sources"} & set(fields):
        cats.append(KIND_STATE)
        why.append("The %s basis or unknown reason was written by hand; it is the stated ground of the claim kind." % kind)
        if kind == "INFERENCE":
            cats.append(HAND_WRITTEN)
    if "classification" in fields:
        cats.append(APPLICABILITY)
        why.append("The classification field changed.")
    for f in ("kind", "scope", "evidence_refs"):
        if f in by_field:
            cats.append({"kind": KIND_STATE, "scope": APPLICABILITY, "evidence_refs": EVIDENCE_REF}[f])
            why.append("%s changed." % f)
    t = by_field.get("text")
    if t is not None and t["before"] is not None and t["after"] is not None:
        if (t["before"] or {}).get("en") != (t["after"] or {}).get("en"):
            if TECHNICAL_MEANING not in cats:
                cats.append(TECHNICAL_MEANING)
            why.append("English text changed.")
        else:
            style = ja_style_class(t["before"].get("ja"), t["after"].get("ja"))
            if style is None:
                cats.append(TECHNICAL_MEANING)
                why.append("Japanese wording changed beyond register and notation (a word or condition was added, removed or replaced).")
    if cats:
        # applicability and safety are read from the claim topic: a change to such a claim is checked even when the edit looks small
        if claim_id.startswith(APPLICABILITY_PREFIXES) and APPLICABILITY not in cats:
            cats.append(APPLICABILITY)
            why.append("The claim states an applicability, compatibility or constraint condition.")
        if claim_id.startswith(SAFETY_PREFIXES) or SAFETY_WORDS.search(_claim_text(by_field)):
            if SAFETY not in cats:
                cats.append(SAFETY)
                why.append("The claim touches safety, approval, security or risk wording.")
        return {"update_id": update_id, "claim_id": claim_id, "triage_reasons": list(triage_reasons), "changed_fields": fields,
                "class": EVIDENCE_CHECK_ALL, "technical_categories": [c for c in TECHNICAL_CATEGORIES if c in cats],
                "style_class": None, "reason": " ".join(why)}
    return {"update_id": update_id, "claim_id": claim_id, "triage_reasons": list(triage_reasons), "changed_fields": fields,
            "class": STYLE_SAMPLE, "technical_categories": [], "style_class": style or STYLE_REGISTER,
            "reason": "Japanese %s change only: English text, kind, evidence and basis are unchanged and no word or identifier differs." %
                      ("register" if style == STYLE_REGISTER else "notation")}


def _claim_text(by_field):
    t = by_field.get("text") or {}
    side = t.get("before") or t.get("after") or {}
    return (side.get("en") or "") + " " + (side.get("ja") or "")


def draw_sample(rows, rate=SAMPLE_RATE, seed=SAMPLE_SEED):
    """Seeded sample of the STYLE_SAMPLE rows, stratified by update (ceil(rate * n) per update, so every update with a style fix is
    sampled at least once). Returns a set of (update_id, claim_id). Same input and seed give the same set."""
    by_update = collections.defaultdict(list)
    for r in rows:
        if r["class"] == STYLE_SAMPLE:
            by_update[r["update_id"]].append(r["claim_id"])
    out = set()
    for uid in sorted(by_update):
        ids = sorted(by_update[uid])
        k = math.ceil(len(ids) * rate)
        for cid in random.Random("%s:%s" % (seed, uid)).sample(ids, k):
            out.add((uid, cid))
    return out


def escalate(rows, sample, defects):
    """sample: set of (update_id, claim_id) drawn. defects: the subset the reviewer found technically defective. Every row of the style
    class of a defective sampled row switches to EVIDENCE_CHECK_ALL (the rule: a technical defect in the sample means 100 percent for
    that fix class). Returns (new rows, switched style classes)."""
    bad = set(defects)
    if not bad <= set(sample):
        raise ValueError("a defect must come from the drawn sample")
    classes = {r["style_class"] for r in rows if (r["update_id"], r["claim_id"]) in bad}
    out = []
    for r in rows:
        if r["class"] == STYLE_SAMPLE and r["style_class"] in classes:
            r = dict(r, **{"class": EVIDENCE_CHECK_ALL, "technical_categories": [TECHNICAL_MEANING],
                           "reason": "Switched to a check of every item: the sample of class %s found a technical defect." % r["style_class"],
                           "style_class": None})
        out.append(r)
    return out, sorted(classes)


def final_counts(packages_by_scope, rows, sample):
    """Crew target counts. packages_by_scope: {"FULL_REANALYSIS": n, "FOCUSED_RECHECK": n, "EVIDENCE_RECHECK": n} of the independent claims."""
    ev = [r for r in rows if r["class"] == EVIDENCE_CHECK_ALL]
    st = [r for r in rows if r["class"] == STYLE_SAMPLE]
    full = packages_by_scope.get("FULL_REANALYSIS", 0)
    focused = packages_by_scope.get("FOCUSED_RECHECK", 0) + packages_by_scope.get("EVIDENCE_RECHECK", 0)
    return {"changed_claims": full + focused + len(rows), "full_reanalysis": full, "focused_recheck": focused,
            "deterministic_total": len(rows), "deterministic_evidence_check_all": len(ev), "deterministic_style": len(st),
            "style_sample": len([r for r in st if (r["update_id"], r["claim_id"]) in sample]),
            "crew_claim_packages": full + focused + len(ev)}


# ---- Japanese register targets -------------------------------------------------------------------------------------------------------------
EXCLUDE_QUOTE = "QUOTE"
EXCLUDE_CODE = "CODE"
EXCLUDE_HEADING = "HEADING"
EXCLUDE_NOUN = "NOUN_ENDING"
EXCLUDE_IDENT = "TECHNICAL_IDENTIFIER"
_OPEN = {"「": "」", "『": "』", "“": "”"}
_HIRA = re.compile(r"[\u3041-\u309f]")
# Noun endings (taigen-dome) the detector can still report: a counter ending such as 一つ, ひとつ, 2つ. Verb dictionary forms (使う, 待つ,
# 示す, 保つ) end in the same kana and are real targets, so the tail is matched on the counter only.
_NOUN_TAIL = re.compile(r"(?:[0-9０-９一二三四五六七八九十]|ひと|ふた|みっ)つ$")


def _in_quote(text, end):
    head = text[:end]
    depth = sum(head.count(o) - head.count(c) for o, c in _OPEN.items())
    return depth > 0 or head.count('"') % 2 == 1


def classify_plain_sentence(text, start, end):
    """None when the sentence is a real correction target, else the exclusion reason."""
    s = text[start:end].strip()
    if _in_quote(text, end - 1 if text[end - 1:end] == "。" else end):
        return EXCLUDE_QUOTE
    if re.match(r"#{1,6}\s", s) or re.fullmatch(r"\*\*[^*]+\*\*", s.rstrip("。")):
        return EXCLUDE_HEADING
    stripped = JR._CODE.sub("", s).strip("。 　")
    if not stripped:
        return EXCLUDE_CODE
    core = JR._body(s)[0]
    core = JR._CODE.sub("", core).rstrip()
    if not _HIRA.search(core):
        return EXCLUDE_IDENT
    if core.endswith(tuple(r[0] for r in JR._RULES) + ("ない", "ある", "いる")):
        return None
    if _NOUN_TAIL.search(core):
        return EXCLUDE_NOUN
    return None


def japanese_register_targets(candidates):
    """candidates: {update_id: candidate record}. Returns (summary, targets). `total` counts every plain-form sentence the register
    detector (ja_register.plain_sentences) reports; `targets` are the ones left after the exclusions."""
    total, excluded, targets, by_update = 0, collections.Counter(), [], collections.Counter()
    for uid in sorted(candidates):
        for c in candidates[uid]["claims"]:
            text = (c["text"] or {}).get("ja", "") or ""
            for m in JR._SENT.finditer(text):
                s = m.group(0)
                if not s.strip() or not JR.is_plain(s):
                    continue
                total += 1
                why = classify_plain_sentence(text, m.start(), m.end())
                if why:
                    excluded[why] += 1
                else:
                    by_update[uid] += 1
                    targets.append({"update_id": uid, "claim_id": c["claim_id"], "kind": c["kind"], "sentence": s.strip()})
    summary = {"plain_form_sentences_total": total, "excluded": {k: excluded.get(k, 0) for k in
                                                                  (EXCLUDE_QUOTE, EXCLUDE_CODE, EXCLUDE_HEADING, EXCLUDE_NOUN, EXCLUDE_IDENT)},
               "correction_targets": len(targets), "by_update": dict(sorted(by_update.items()))}
    return summary, targets
