"""Change coverage helpers (dual-agent optimization WP1). Pure functions, no network, no model.

Why this module exists. In the WP5 dual run, Agents A and B never used reference links. They spent the 1,500-character record
quote budget on short quotes and then listed 18 to 56 CHANGELOG units as NOT_ANALYZED because "there was no room". The validator
already accepts a verified reference link (a commit-pinned path and line range, at most 60 file lines, no quoted text) as support
for a claim, so analysis coverage never needed quote budget. This module makes that route cheap and visible:

  unit_table        per CHANGELOG item unit: line, heading, characters and a deterministic priority (HIGH or NORMAL)
  reference_plan    ready-made reference ranges (with range_sha256) that cover consecutive units under one heading
  coverage_report   what an output did with every unit: cited, MINOR, NOT_ANALYZED, and for which reason

The priority is a keyword heuristic over the official CHANGELOG text. It is a help to order the work and a trigger for human review
flags. It is not a judgment of importance and it never decides that a change is minor. Nothing here loosens a validator rule or
the Quality Gate. The 200-character per quote cap and the 1,500-character record quote budget are unchanged.
"""
import re

from . import pinning as PIN
from . import quality as Q

# Why a unit is HIGH. Each pattern names one kind of change a reader needs to act on or watch for.
PRIORITY_PATTERNS = (
    ("BREAKING", re.compile(r"\b(breaking|incompatib\w*|no longer|removed|removes|dropped|deprecat\w*|renamed)\b", re.I)),
    ("BEHAVIOR_NOW", re.compile(r"\b(now (fails?|requires?|refuses?|blocks?|rejects?|exits?|stops?|asks?|writes?|reads?|runs?)"
                                r"|exit codes?|exits? (with|non-?zero)|non-?zero|fail(s|ed)? (closed|with)|refus\w+)\b", re.I)),
    ("DEFAULT_CHANGE", re.compile(r"\bdefaults? (to|is|are|changed|now)\b|\b(new|changed|previous|old) default\b|\bby default\b", re.I)),
    ("SECURITY", re.compile(r"\b(security|permissions?|credentials?|secrets?|tokens?|always allow|guard policy)\b", re.I)),
    ("MIGRATION", re.compile(r"\b(migrat\w*|upgrad\w*|re-?run|must|scripts? (are|is) affected|affects? scripts?)\b", re.I)),
)
HEADING_HIGH = re.compile(r"\b(breaking|security|compatib\w*|migration|upgrade)\b", re.I)
BROAD_REF_UNITS = 6  # a reference range holding more CHANGELOG units than this credits units its claim may not discuss
# A coverage reason that blames the quote budget or the quote length is not a reason. References carry coverage.
BUDGET_EXCUSE_EN = re.compile(r"\b(quote|quotation)s?\b[^.]{0,60}\b(budget|limit|cap|room|space|length|too (long|many))\b"
                              r"|\bevidence\b[^.]{0,40}\b(budget|limit|cap)\b"
                              r"|\b(budget|limit|cap|room|space)\b[^.]{0,40}\b(quotes?|quotation)\b"
                              r"|\b(no|not enough|out of) (room|space|budget)\b|\b(over|exceed\w*) the (record )?(quote )?budget\b", re.I)
BUDGET_EXCUSE_JA = re.compile(r"引用[^。]{0,24}(上限|文字数|制限|予算|長|余裕)|予算[^。]{0,16}(不足|超|足りな)")


def unit_priority(text, heading=None):
    """('HIGH' | 'NORMAL', [reason codes]) for one CHANGELOG item text under an optional heading."""
    reasons = [code for code, rx in PRIORITY_PATTERNS if rx.search(text or "")]
    if heading and HEADING_HIGH.search(heading):
        reasons.append("HEADING")
    if Q.aws_terms(text):
        reasons.append("AWS_TERM")
    return ("HIGH" if reasons else "NORMAL"), reasons


def _section_lines(bundle):
    sec = bundle.get("changelog_section") or {}
    return [(ch["chunk_id"], ln) for ch in sec.get("chunks") or [] for ln in ch["lines"]]


def unit_table(bundle):
    """Ordered list of the CHANGELOG item units of the bundle with priority, in file order. Heading lines are not units."""
    rows, heading = [], None
    for chunk_id, ln in _section_lines(bundle):
        if ln.get("unit_kind") == "head":
            heading = ln["text"].lstrip("# ").strip()
            continue
        if ln.get("unit_kind") != "item":
            continue
        pr, why = unit_priority(ln["text"], heading)
        rows.append({"unit_id": ln["unit_id"], "file_line": ln["file_line"], "chunk_id": chunk_id, "heading": heading,
                     "chars": len(ln["text"]), "priority": pr, "priority_reasons": why})
    return rows


def reference_plan(bundle, max_span=Q.MAX_REF_SPAN_LINES, max_chars=None):
    """Reference ranges over the CHANGELOG lines of the bundle. A range never exceeds `max_span` file lines, stays inside one heading
    group and holds only fetched lines. Each entry carries the unit ids it covers and its range_sha256, so an agent can write a
    reference with no hashing step. The ranges are a starting point; an agent may split them to keep a claim narrow."""
    plan, cur, heading = [], None, None

    def close():
        nonlocal cur
        if cur and cur["unit_ids"]:
            cur["range_sha256"] = PIN.range_sha256(cur.pop("_texts"))
            plan.append(cur)
        cur = None

    for _, ln in _section_lines(bundle):
        if ln.get("unit_kind") == "head":
            close()
            heading = ln["text"].lstrip("# ").strip()
            continue
        if cur and (ln["file_line"] - cur["first_line"] + 1 > max_span
                    or (max_chars and cur["chars"] + len(ln["text"]) > max_chars)):
            close()
        if cur is None:
            cur = {"source": "changelog", "heading": heading, "first_line": ln["file_line"], "last_line": ln["file_line"],
                   "unit_ids": [], "chars": 0, "_texts": []}
        cur["last_line"] = ln["file_line"]
        cur["chars"] += len(ln["text"])
        cur["_texts"].append(ln["text"])
        if ln.get("unit_kind") == "item":
            cur["unit_ids"].append(ln["unit_id"])
    close()
    return plan


def budget_excuse(reason):
    """True if a coverage reason (localized dict) blames the quote budget or quote length."""
    ja, en = Q.loc(reason)
    return bool(BUDGET_EXCUSE_EN.search(en) or BUDGET_EXCUSE_JA.search(ja))


def disposition_map(out):
    """{unit_id: (disposition, reason)} from change_coverage."""
    res = {}
    for e in out.get("change_coverage") or []:
        for u in e.get("unit_ids") or []:
            res[u] = (e.get("disposition"), e.get("reason"))
    return res


def coverage_report(out, bundle, cited=None):
    """Numerator and denominator of CHANGELOG unit coverage for one analysis output, with the quote budget shown beside it.
    `cited` is the set of unit ids cited by a claim; computed with adp.agentic when omitted."""
    from . import agentic as AG
    idx = AG.evidence_index(bundle)
    _, _, refmeta = AG._check_references(out, bundle, True)
    if cited is None:
        cited = AG.covered_units(out, idx, refmeta)
    # How each cited unit is supported: by a quote on its line, or by a reference range (with the number of units the range holds).
    support = {}
    for items in (out.get("fields") or {}).values():
        for it in items:
            for r in it.get("evidence_refs") or []:
                if idx.get(r, {}).get("unit_id"):
                    support.setdefault(idx[r]["unit_id"], set()).add(("quote", r, 1))
                for u in (refmeta.get(r) or {}).get("unit_ids") or []:
                    support.setdefault(u, set()).add(("ref", r, len(refmeta[r]["unit_ids"])))
    broad_only = sorted(u for u, sup in support.items() if sup and all(k == "ref" and n > BROAD_REF_UNITS for k, _, n in sup))
    ref_sizes = sorted({(r, len(m["unit_ids"])) for r, m in refmeta.items()}, key=lambda x: -x[1])
    rows = unit_table(bundle)
    disp = disposition_map(out)
    ids = [r["unit_id"] for r in rows]
    high = {r["unit_id"] for r in rows if r["priority"] == "HIGH"}
    c_cited = [u for u in ids if u in cited]
    c_minor = [u for u in ids if u not in cited and disp.get(u, (None,))[0] == "MINOR"]
    c_na = [u for u in ids if u not in cited and disp.get(u, (None,))[0] == "NOT_ANALYZED"]
    c_none = [u for u in ids if u not in cited and u not in disp]
    quotes = sum(len(e["quote"]) for e in out.get("evidence") or [])
    excuse = [u for u in ids if u in disp and budget_excuse(disp[u][1])]
    return {
        "schema_version": "adp-coverage-report/v1",
        "units_total": len(ids),
        "analyzed_cited": len(c_cited), "minor": len(c_minor), "not_analyzed": len(c_na), "unmapped": len(c_none),
        "analysis_coverage": {"numerator": len(c_cited), "denominator": len(ids)},
        "disposition_coverage": {"numerator": len(c_cited) + len(c_minor), "denominator": len(ids),
                                 "note": "cited or MINOR with a reason; MINOR is a judgment, not an analysis"},
        "high_priority": {"total": len(high), "cited": len([u for u in c_cited if u in high]),
                          "minor": [u for u in c_minor if u in high], "not_analyzed": [u for u in c_na if u in high],
                          "unmapped": [u for u in c_none if u in high]},
        "not_analyzed_units": c_na, "minor_units": c_minor, "units_with_budget_excuse": excuse,
        "references": len(out.get("references") or []), "quotes": len(out.get("evidence") or []),
        "reference_breadth": {"largest_reference_units": ref_sizes[0][1] if ref_sizes else 0, "broad_threshold_units": BROAD_REF_UNITS,
                              "units_cited_only_via_broad_reference": broad_only,
                              "note": "a reference credits every unit inside its range, also units its claim does not discuss: "
                                      "the cited count is an upper bound of analysis coverage"},
        "quote_chars": quotes, "quote_budget_chars": 1500,
        "review_first": {"high_not_analyzed": [u for u in c_na if u in high], "high_unmapped": [u for u in c_none if u in high],
                         "high_minor": [u for u in c_minor if u in high]},
        "label": "mechanical; a cited unit is not proof that the claim about it is right",
    }


def important_unit_flags(out, bundle, cited=None):
    """Non-blocking review flags (aggregated, one per kind) for HIGH-priority units that were not cited by a claim.
    They go into quality_flags and reach the Quality Gate as REVIEW. They hide nothing and loosen nothing."""
    rep = coverage_report(out, bundle, cited)
    hp = rep["high_priority"]
    flags = []
    if hp["not_analyzed"]:
        flags.append({"code": "IMPORTANT_UNIT_NOT_ANALYZED", "where": "change_coverage",
                      "detail": "%d high-priority CHANGELOG unit(s) are NOT_ANALYZED: %s" % (len(hp["not_analyzed"]), ",".join(hp["not_analyzed"][:10]))})
    if hp["minor"]:
        flags.append({"code": "IMPORTANT_UNIT_MARKED_MINOR", "where": "change_coverage",
                      "detail": "%d high-priority CHANGELOG unit(s) are marked MINOR (check the reason): %s" % (len(hp["minor"]), ",".join(hp["minor"][:10]))})
    broad = rep["reference_breadth"]["units_cited_only_via_broad_reference"]
    if broad:
        flags.append({"code": "BROAD_REFERENCE_COVERAGE", "where": "references",
                      "detail": "%d unit(s) are cited only through a reference range of more than %d units: check that the claims discuss them"
                                % (len(broad), BROAD_REF_UNITS)})
    return flags


def longest_verbatim_run(claim_text, source_text):
    """Characters of the longest identical run between a claim text and the text of the lines it cites (case-insensitive)."""
    import difflib
    a, b = (claim_text or "").lower(), (source_text or "").lower()
    if not a or not b:
        return 0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b)).size


def verbatim_runs(out, bundle, claims_texts, refs_text, idx, lang="en"):
    """(claim id, run length) of FACT claims whose `lang` text repeats more than quote_limit_chars consecutive characters of the
    lines they cite. The one implementation behind the Gate flag and the agent-check warning, so both show the same numbers."""
    limit = bundle.get("quote_limit_chars", 200)
    over = []
    for cid, t in claims_texts.items():
        if t["kind"] != "FACT":
            continue
        fld, i = cid.rsplit("-", 1)
        refs = out["fields"][fld.replace("-", "_")][int(i) - 1].get("evidence_refs") or []
        src = " ".join(refs_text.get(r) or (idx.get(r) or {}).get("text") or "" for r in refs)
        n = longest_verbatim_run(t[lang], src)
        if n > limit:
            over.append((cid, n))
    return over


def verbatim_warnings(out, bundle, claims_texts, refs_text, idx):
    """Short agent-check warnings: one per claim id and language whose text repeats more than the quote limit of its cited lines."""
    limit = bundle.get("quote_limit_chars", 200)
    res = []
    for lang in ("en", "ja"):
        for cid, n in verbatim_runs(out, bundle, claims_texts, refs_text, idx, lang):
            res.append("VERBATIM_RUN_OVER_QUOTE_LIMIT: %s %s repeats %d consecutive source characters (limit %d): rewrite it in your own words"
                       % (cid, lang, n, limit))
    return res


def verbatim_flags(out, bundle, claims_texts, refs_text, idx):
    """One non-blocking flag listing FACT claims whose en text repeats more than quote_limit_chars consecutive characters of the lines
    they cite. Decoupling coverage from the quote budget must not turn claims into long copies: the quote cap is a limit on how much
    upstream text a record carries, and a long verbatim run in a claim carries it too. Heuristic; paraphrase and short runs pass."""
    limit = bundle.get("quote_limit_chars", 200)
    over = verbatim_runs(out, bundle, claims_texts, refs_text, idx, "en")
    if not over:
        return []
    return [{"code": "VERBATIM_RUN_OVER_QUOTE_LIMIT", "where": "claims",
             "detail": "%d FACT claim(s) repeat more than %d consecutive characters of their cited lines (longest %d): rewrite them in your own words: %s"
                       % (len(over), limit, max(n for _, n in over), ",".join(c for c, _ in over[:8]))}]


# ------------------------------------------------------------------------------------- claim-to-item correspondence (WP3)
_STOP = set("the a an and or of to in on for with that this is are was were be by as at it its from not no new now when if "
            "only can will may also which has have had into than then more most all any each other".split())
_ANCHOR = re.compile(r"`[^`\n]+`|\bv?\d+(?:\.\d+)+\b|\b\d+\b|\b[A-Za-z]+(?:[_/.-][A-Za-z0-9]+)+\b|\b[a-z]+[A-Z]\w*\b")
_WORD = re.compile(r"[A-Za-z]{5,}")
GENERIC_MINOR_EN = re.compile(r"^\W*(minor|not important|unimportant|trivial|n/?a|misc(ellaneous)?|other|skipped?|ok|none)\W*$", re.I)
MIN_MINOR_REASON_CHARS = 15


def _tokens(text):
    anchors = {a.strip("`").lower() for a in _ANCHOR.findall(text or "")}
    words = {w.lower() for w in _WORD.findall(text or "")} - _STOP
    return anchors, words


def corresponds(claim_text, unit_text):
    """True if a claim text and a CHANGELOG unit text share a concrete anchor (number, version, code token, identifier) or at least
    two content words. A lexical check: it finds units a claim cannot be about, it does not prove a claim is right."""
    ca, cw = _tokens(claim_text)
    ua, uw = _tokens(unit_text)
    if ca & ua:
        return True
    return len((cw & uw) - ua) >= 2


def _unit_texts(bundle):
    return {ln["unit_id"]: ln["text"] for _, ln in _section_lines(bundle) if ln.get("unit_kind") == "item"}


def reference_correspondence(out, bundle):
    """{unit_id: bool}: for each unit credited only through a reference range, whether some claim citing that range corresponds to the
    unit text. A unit inside a range is not treated as semantically analyzed unless a claim of that range corresponds to it. Units
    cited by a quote of their own line are corresponding by construction and are not listed."""
    from . import agentic as AG
    idx = AG.evidence_index(bundle)
    _, _, refmeta = AG._check_references(out, bundle, True)
    texts = _unit_texts(bundle)
    quoted, ranged = set(), {}
    for items in (out.get("fields") or {}).values():
        for it in items:
            claim = (Q.loc(it.get("text"))[1] or "") + " " + (Q.loc(it.get("text"))[0] or "")
            for r in it.get("evidence_refs") or []:
                if idx.get(r, {}).get("unit_id"):
                    quoted.add(idx[r]["unit_id"])
                for u in (refmeta.get(r) or {}).get("unit_ids") or []:
                    ranged.setdefault(u, []).append(claim)
    return {u: any(corresponds(c, texts.get(u, "")) for c in cl) for u, cl in ranged.items() if u not in quoted}


def correspondence_flags(out, bundle, cited=None):
    """Non-blocking flag: units credited by a reference range whose citing claims do not correspond to the unit. HIGH units are named
    first. The cited count stays an upper bound; this shows which part of it is not backed by a matching claim."""
    corr = reference_correspondence(out, bundle)
    bad = [u for u, ok in corr.items() if not ok]
    if not bad:
        return []
    high = {r["unit_id"] for r in unit_table(bundle) if r["priority"] == "HIGH"}
    bad.sort(key=lambda u: (u not in high, u))
    return [{"code": "REFERENCE_UNIT_WITHOUT_CLAIM", "where": "references",
             "detail": "%d unit(s) (%d high-priority) sit inside a cited reference range but no claim citing it discusses them, so they are not "
                       "counted as semantically analyzed: %s" % (len(bad), len([u for u in bad if u in high]), ",".join(bad[:10]))}]


def semantic_coverage(out, bundle):
    """(numerator, denominator, high_unmatched): cited units minus those credited only by a range with no corresponding claim."""
    rep = coverage_report(out, bundle)
    corr = reference_correspondence(out, bundle)
    bad = {u for u, ok in corr.items() if not ok}
    high = {r["unit_id"] for r in unit_table(bundle) if r["priority"] == "HIGH"}
    return rep["analyzed_cited"] - len(bad & {r["unit_id"] for r in unit_table(bundle)}), rep["units_total"], sorted(bad & high)


def minor_reason_flags(out):
    """Non-blocking flag: a MINOR entry whose reason is generic, too short, or the same text in ja and en. A reason is required by the
    validator; this checks that it says why the change does not matter."""
    weak = []
    for i, e in enumerate(out.get("change_coverage") or []):
        if e.get("disposition") != "MINOR":
            continue
        ja, en = Q.loc(e.get("reason"))
        if len(en.strip()) < MIN_MINOR_REASON_CHARS or GENERIC_MINOR_EN.match(en.strip()) or ja.strip() == en.strip():
            weak.append("change_coverage[%d]" % i)
    if not weak:
        return []
    return [{"code": "MINOR_REASON_WEAK", "where": "change_coverage",
             "detail": "%d MINOR entr(ies) give no concrete reason (generic, under %d characters, or identical in ja and en): %s"
                       % (len(weak), MIN_MINOR_REASON_CHARS, ",".join(weak[:8]))}]


def semantic_parity_warnings(out):
    """Aggregated, non-blocking ja/en semantic parity flags (numbers, versions, commands, exit codes, exceptions) over all claims.
    Not part of quality_flags, so recorded evidence and its hashes stay unchanged; agent-check shows them before collection."""
    hits = []
    for f, items in (out.get("fields") or {}).items():
        for i, it in enumerate(items):
            for code, d in Q.semantic_parity_flags(it.get("text"), it.get("kind")):
                hits.append((code, "%s[%d]" % (f, i), d))
    if not hits:
        return []
    return [{"code": "SEMANTIC_PARITY", "where": "claims",
             "detail": "%d ja/en difference(s) in numbers, versions, commands, exit codes or exceptions (judge the meaning, do not edit to match a count): %s"
                       % (len(hits), "; ".join("%s %s %s" % h for h in hits[:5]))}]
