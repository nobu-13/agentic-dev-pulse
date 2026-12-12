"""Deterministic checks and a review queue for the Integration agent (dual-agent optimization WP2). No network, no model.

The Integration agent compares Agent A and Agent B and writes the final analysis. In WP5 its output still needed 18 and 27 human
review items. This module adds two things and removes nothing:

  integration_flags  heuristic signals that a merge may have lost a condition, merged claims that differ in a code or a number,
                     left near-duplicate final claims, or let ja and en drift apart. Flags are recorded, never hidden, never
                     a reason to loosen a rule.
  review_queue       every item a human may need to judge, in a fixed order (material questions first). It lists unresolved
                     and contradictory items, new facts, unsupported drops, unanalyzed or MINOR important units, flags,
                     INFERENCE and UNKNOWN items. The queue orders the work. It never shortens it: its length equals the
                     number of items, and no item is removed because it is minor.

These checks use word lists and token sets. They miss paraphrases and can flag harmless text. They do not decide that a claim is
true, and a clean result is not an all clear.
"""
import re

from . import agentic as AG
from . import coverage as COV
from . import quality as Q

CODE_OR_NUM = re.compile(r"`[^`\n]{1,60}`|\b\d+(?:\.\d+)*\b")
WORD = re.compile(r"[a-z0-9]+")
STRONG_NORM = {"requires": "require", "required": "require"}
DUP_JACCARD = 0.8
DUP_MIN_WORDS = 6
WORDING_ONLY_JACCARD = 0.9
PRIORITY_RANK = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}

# Review queue codes with their priority. P1 needs a human decision on facts, P2 on coverage or conditions, P3 on wording and
# inference, P4 on form. The order inside a priority follows the source order.
QUEUE_PRIORITY = {
    "CHECKLIST_NO": "P1", "UNRESOLVED_MINOR": "P1", "CONTRADICTION_MINOR": "P1", "NEW_FACT": "P1", "AGREEMENT_DETAIL_MISMATCH": "P1",
    "CONDITION_DROPPED": "P1", "IMPORTANT_UNIT_NOT_ANALYZED": "P2", "IMPORTANT_UNIT_MARKED_MINOR": "P2",
    "CONDITION_WITHOUT_APPLICABILITY": "P2", "UNSUPPORTED_DROPPED": "P2", "BROAD_REFERENCE_COVERAGE": "P2",
    "VERBATIM_RUN_OVER_QUOTE_LIMIT": "P2", "CONTRADICTION_POSSIBLY_WORDING_ONLY": "P3",
    "INFERENCE_ITEM": "P3", "UNKNOWN_ITEM": "P3", "NOT_ANALYZED_UNITS": "P3", "JA_EN_TOKEN_MISMATCH": "P3",
    "NEGATION_PARITY": "P3", "CONDITION_PARITY": "P3", "CERTAINTY_PARITY": "P3", "HEDGE_PARITY": "P3", "FACT_HEDGED": "P3",
    "DUPLICATE_FINAL_CLAIMS": "P4"}


def claim_texts(out):
    """{claim_id: {kind, ja, en}} for the fields of an analysis output, ids as in the dual comparison (field-N)."""
    res = {}
    for f in AG.FIELDS:
        for i, it in enumerate(out["fields"][f], 1):
            res["%s-%d" % (f.replace("_", "-"), i)] = {"kind": it["kind"], "ja": it["text"].get("ja") or "", "en": it["text"].get("en") or ""}
    return res


def _tokens(text):
    return {m.group(0) for m in CODE_OR_NUM.finditer(text or "")}


def _strong(text):
    return {STRONG_NORM.get(m.group(0).lower(), m.group(0).lower()) for m in Q.STRONG_EN.finditer(text or "")}


def _words(text):
    return frozenset(WORD.findall((text or "").lower()))


def _jaccard(a, b):
    return len(a & b) / len(a | b) if (a | b) else 0.0


def integration_flags(integ, a, b, final):
    """Flags for one integration output (list of {code, where, detail}). `where` is a comparison id or a final claim id."""
    ta, tb, tf = claim_texts(a), claim_texts(b), claim_texts(final)
    flags = []
    for e in integ["comparison"]:
        cid, cls = e["comparison_id"], e["classification"]
        src = [ta[c] for c in e["a_claims"] if c in ta] + [tb[c] for c in e["b_claims"] if c in tb]
        fin = [tf[c] for c in e["final_claim_ids"] if c in tf]
        if fin and src:
            lost = set().union(*[_strong(s["en"]) for s in src]) - set().union(*[_strong(f["en"]) for f in fin])
            if lost:
                flags.append({"code": "CONDITION_DROPPED", "where": cid,
                              "detail": "condition word(s) %s appear in the A/B claim(s) but not in the merged final claim(s): check that the "
                                        "applicability or exception was kept" % ",".join(sorted(lost))})
        if cls == "AGREEMENT" and e["a_claims"] and e["b_claims"]:
            ea = " ".join(ta[c]["en"] for c in e["a_claims"] if c in ta)
            eb = " ".join(tb[c]["en"] for c in e["b_claims"] if c in tb)
            diff = _tokens(ea) ^ _tokens(eb)
            neg = bool(Q.NEG_EN.search(ea)) != bool(Q.NEG_EN.search(eb))
            if diff or neg:
                flags.append({"code": "AGREEMENT_DETAIL_MISMATCH", "where": cid,
                              "detail": "classified AGREEMENT but %s%s differ between A and B: confirm they state the same thing, or use PARTIAL_AGREEMENT"
                                        % ("code/number tokens %s" % sorted(diff)[:4] if diff else "", " negation" if neg else "")})
        if cls == "CONTRADICTION" and e["severity"] == "MINOR" and e["a_claims"] and e["b_claims"]:
            ea = _words(" ".join(ta[c]["en"] for c in e["a_claims"] if c in ta))
            eb = _words(" ".join(tb[c]["en"] for c in e["b_claims"] if c in tb))
            if _jaccard(ea, eb) >= WORDING_ONLY_JACCARD:
                flags.append({"code": "CONTRADICTION_POSSIBLY_WORDING_ONLY", "where": cid,
                              "detail": "a MINOR contradiction between near-identical wording: check whether it is a wording difference and "
                                        "should be an AGREEMENT or PARTIAL_AGREEMENT"})
    ids = list(tf)
    ws = {c: _words(tf[c]["en"]) for c in ids}
    for i, c1 in enumerate(ids):
        for c2 in ids[i + 1:]:
            if len(ws[c1]) >= DUP_MIN_WORDS and len(ws[c2]) >= DUP_MIN_WORDS and _jaccard(ws[c1], ws[c2]) >= DUP_JACCARD:
                flags.append({"code": "DUPLICATE_FINAL_CLAIMS", "where": c1, "detail": "%s and %s are near-identical in en: merge them into one claim" % (c1, c2)})
    for c, t in tf.items():
        if _tokens(t["ja"]) != _tokens(t["en"]):
            flags.append({"code": "JA_EN_TOKEN_MISMATCH", "where": c,
                          "detail": "code or number tokens differ between ja and en: %s" % sorted(_tokens(t["ja"]) ^ _tokens(t["en"]))[:4]})
    return flags


def review_queue(integ, final, bundle, iflags, quality_flags=None, cov=None):
    """Ordered list of every item a human may need to judge. Returns {"items": [...], "counts": {...}}. Nothing is dropped."""
    items = []

    def add(code, ref, text, priority=None):
        items.append({"code": code, "priority": priority or QUEUE_PRIORITY.get(code, "P3"), "ref": ref, "text": str(text)[:200]})

    for e in integ["comparison"]:
        cid = e["comparison_id"]
        unresolved = e["resolution"]["status"] == "UNRESOLVED" or e["classification"] == "UNRESOLVED" or e["resolution"]["basis"] == "NOT_RESOLVED"
        if unresolved:
            add("UNRESOLVED_MINOR", cid, "unresolved item kept as UNKNOWN (severity %s)" % e["severity"])
        elif e["classification"] == "CONTRADICTION":
            add("CONTRADICTION_MINOR", cid, "contradiction resolved against the official source (severity %s)" % e["severity"])
        if e["classification"] == "UNSUPPORTED":
            add("UNSUPPORTED_DROPPED", cid, "claim dropped as unsupported; check that dropping it is right")
    for c in integ.get("semantic_checklist", []):
        if c.get("answer") == "NO":  # accepted only where the checklist item allows NO with a note (SC10); a person decides
            add("CHECKLIST_NO", c["item_id"], "Integration answered NO: " + str(c.get("note") or "")[:150])
    for n in integ["new_facts"]:
        add("NEW_FACT", n["final_claim_id"], "FACT that neither agent wrote: " + str(n.get("reason") or "")[:120])
    for f in iflags:
        add(f["code"], f["where"], f["detail"])
    for f in quality_flags or []:
        add(f["code"], f.get("where"), f.get("detail"))
    tf = claim_texts(final)
    for cid, t in tf.items():
        if t["kind"] == "INFERENCE":
            add("INFERENCE_ITEM", cid, t["en"][:120])
        elif t["kind"] == "UNKNOWN":
            add("UNKNOWN_ITEM", cid, t["en"][:120])
    if cov and cov.get("not_analyzed"):
        add("NOT_ANALYZED_UNITS", "change_coverage", "%d CHANGELOG unit(s) are NOT_ANALYZED (%d of them high priority)"
            % (cov["not_analyzed"], len(cov["high_priority"]["not_analyzed"])))
    # One entry per thing to judge: all codes on the same reference are shown together, at the highest priority among them.
    grouped = {}
    for x in items:
        g = grouped.setdefault(_norm_ref(x["ref"]), {"ref": _norm_ref(x["ref"]), "priority": x["priority"], "codes": [], "text": x["text"]})
        if x["code"] not in g["codes"]:
            g["codes"].append(x["code"])
        if PRIORITY_RANK[x["priority"]] < PRIORITY_RANK[g["priority"]]:
            g["priority"], g["text"] = x["priority"], x["text"]
    out = sorted(grouped.values(), key=lambda g: PRIORITY_RANK[g["priority"]])
    counts = {p: sum(1 for x in out if x["priority"] == p) for p in PRIORITY_RANK}
    counts["total"] = len(out)
    counts["entries_before_grouping"] = len(items)
    return {"items": out, "counts": counts,
            "note": "one entry per reference, ordered by priority. The queue lists every item and hides none. Its length is the number "
                    "of things to judge, not a quality score, and it is not comparable with the earlier count of UNKNOWN, INFERENCE and "
                    "NOT_ANALYZED groups"}


_IDX = re.compile(r"^([a-z_]+)\[(\d+)\]")


def _norm_ref(ref):
    """quality_flags use field[i]; the comparison uses field-N. Both name the same final claim."""
    m = _IDX.match(str(ref or ""))
    return "%s-%d" % (m.group(1).replace("_", "-"), int(m.group(2)) + 1) if m else str(ref)


def build_checks(integ, a, b, final, bundle):
    """integration flags, coverage report of the final analysis and the review queue. Deterministic."""
    iflags = integration_flags(integ, a, b, final)
    qflags = AG.quality_flags(final, bundle)
    cov = COV.coverage_report(final, bundle) if bundle["changelog_section"].get("chunks") else None
    return {"integration_flags": iflags, "coverage": cov, "review_queue": review_queue(integ, final, bundle, iflags, qflags, cov)}
