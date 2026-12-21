"""Mechanical quality checks for agentic analysis (prompt v3). Pure functions, no network, no model.

These checks catch what a program can decide: a missing pin, a hash that does not match, an UNKNOWN without a valid reason,
a CHANGELOG bullet nobody mapped, an AWS claim without an AWS term in the cited text. They do NOT show that an analysis is
correct, complete or useful. Items that need meaning (does the claim match the condition in its source, was an important
change missed, is a DIRECT_IMPACT really about AWS, do ja and en say the same thing) are listed in
docs/ops/agentic-analysis-instructions.md under "Semantic checklist" and stay with the analyzing agent, a human, or an
optional reviewer. A passing check is never a quality guarantee.
"""
import re
import unicodedata

from . import pinning as PIN

STRICT_PROMPT = "agentic-analysis-prompt/v3"
# UNKNOWN reasons. Only the first three are acceptable. The others are rejected by name so the error is explicit.
UNKNOWN_REASONS = ("NOT_DETERMINABLE_FROM_PRIMARY_SOURCES", "SOURCE_UNAVAILABLE", "OUT_OF_SCOPE")
REJECTED_UNKNOWN_REASONS = ("QUOTE_BUDGET", "QUOTE_LIMIT", "MISSED_CHANGE", "NOT_CHECKED", "DOC_NOT_CHECKED", "NOT_READ")
UNAVAILABLE_PREFIX = "unavailable:"
DISPOSITIONS = ("MINOR", "NOT_ANALYZED")
MAX_REF_SPAN_LINES = 60

# AWS-related terms (documented list). Short product codes are matched case sensitively on word boundaries.
AWS_TERMS_CI = ("AWS", "Amazon", "Bedrock", "CloudFormation", "CodeBuild", "CodePipeline", "CloudWatch", "DynamoDB", "Fargate",
                "SageMaker", "Lambda", "CDK")
AWS_TERMS_CS = ("S3", "IAM", "EC2", "ECS", "EKS", "SAM", "SQS", "SNS", "VPC")
_AWS_CI = re.compile(r"(?<![A-Za-z0-9])(%s)(?![a-z0-9])" % "|".join(AWS_TERMS_CI), re.I)
_AWS_CS = re.compile(r"(?<![A-Za-z0-9])(%s)(?![A-Za-z0-9])" % "|".join(AWS_TERMS_CS))
# A reference whose path is AWS-resource oriented counts as such a reference even if the cited text has no term.
AWS_PATH_RE = re.compile(r"(^|/)[^/]*(aws|cloudformation|cdk)[^/]*(/|$|\.)", re.I)

CONDITION_EN = re.compile(r"\b(only|unless|except|requires?|required|if|when|whenever|provided|once|after|before|until|"
                          r"since|from v?\d)\b", re.I)
CONDITION_JA = re.compile(r"(のみ|だけ|以降|以前|場合|とき|限り|限定|必要|ただし|除く|条件|未満)")
STRONG_EN = re.compile(r"\b(only|unless|except|requires?|required)\b", re.I)
STRONG_JA = re.compile(r"(のみ|だけ|限り|限定|必要|除く|ただし|場合|条件|以降)")
STRONG_JA_ONLY = re.compile(r"(のみ|だけ|限り|限定|除く|ただし)")
STRONG_EN_ANY = re.compile(r"\b(only|unless|except|limited|solely|just|but|however|provided|requires?|required|if|when)\b", re.I)
HEDGE_EN = re.compile(r"\b(may|might|could|likely|probably|possibly|appears?|seems?|presumably|perhaps|suggests?|expected to|should)\b", re.I)
HEDGE_JA = re.compile(r"(可能性|かもしれ|と思われ|と推測|推測され|おそらく|恐らく|見込|ようです|と考えられ|とみられ|らしい|はず)")
NEG_EN = re.compile(r"\b(not|no|never|without|cannot|unable|none|neither|nor)\b|n't", re.I)
NEG_JA = re.compile(r"(ない|ません|なし|せず|未|不|無|できず|除外)")
UNKNOWN_CUE_EN = re.compile(r"\b(unknown|unclear|not specified|not stated|undetermined)\b", re.I)
UNKNOWN_CUE_JA = re.compile(r"(不明|未確認|明記されていない|記載がない|判断できない)")
QUOTE_EXCUSE_EN = re.compile(r"\b(quote|quotation)\b[^.]{0,40}\b(limit|budget|length|too long)\b|\b(limit|budget)\b[^.]{0,30}\bquote", re.I)
QUOTE_EXCUSE_JA = re.compile(r"引用[^。]{0,20}(上限|文字数|制限|予算|長)")


def aws_terms(text):
    """Sorted AWS-related terms (canonical spelling from the documented list) found in text."""
    t = text or ""
    canon = {x.lower(): x for x in AWS_TERMS_CI}
    return sorted({canon[m.group(1).lower()] for m in _AWS_CI.finditer(t)} | {m.group(1) for m in _AWS_CS.finditer(t)})


def aws_path(path):
    return bool(path and AWS_PATH_RE.search(path))


def condition_words(text):
    t = text or ""
    return sorted({m.group(0).lower() for m in CONDITION_EN.finditer(t)} | {m.group(0) for m in CONDITION_JA.finditer(t)})


def loc(v):
    return (v.get("ja") or "", v.get("en") or "") if isinstance(v, dict) else ("", str(v or ""))


# ----------------------------------------------------------------------------------------------- ja/en parity (heuristic)

def parity_flags(text, kind=None):
    """Heuristic flags where ja and en of one item differ in hedging, negation or condition markers, or where a FACT hedges.
    Returns a list of (code, detail). Patterns catch common wording only; meaning parity needs a reader."""
    ja, en = loc(text)
    out = []
    he, hj = bool(HEDGE_EN.search(en)), bool(HEDGE_JA.search(ja))
    if he != hj:
        out.append(("HEDGE_PARITY", "hedging appears in %s only" % ("en" if he else "ja")))
    if bool(NEG_EN.search(en)) and not NEG_JA.search(ja):
        out.append(("NEGATION_PARITY", "negation in en has no counterpart in ja"))
    elif bool(NEG_JA.search(ja)) and not NEG_EN.search(en) and re.search(r"(ません|できず|なし|せず)", ja):
        out.append(("NEGATION_PARITY", "negation in ja has no counterpart in en"))
    if STRONG_EN.search(en) and not STRONG_JA.search(ja):
        out.append(("CONDITION_PARITY", "condition word in en has no counterpart in ja"))
    if STRONG_JA_ONLY.search(ja) and not STRONG_EN_ANY.search(en):
        out.append(("CONDITION_PARITY", "condition word in ja has no counterpart in en"))
    ue, uj = bool(UNKNOWN_CUE_EN.search(en)), bool(UNKNOWN_CUE_JA.search(ja))
    if ue != uj:
        out.append(("CERTAINTY_PARITY", "an unknown/unclear statement appears in %s only" % ("en" if ue else "ja")))
    if kind == "FACT" and (he or hj):
        out.append(("FACT_HEDGED", "a FACT item hedges; use INFERENCE with a basis"))
    return out


SEM_NUM = re.compile(r"(?<![\w.])\d+(?:\.\d+)*(?![\w])")
SEM_VERSION = re.compile(r"\bv?\d+\.\d+(?:\.\d+)+(?:-[\w.]+)?\b")
SEM_CODE = re.compile(r"`([^`\n]{1,80})`")
SEM_EXIT = re.compile(r"(?:exit(?:s|ed)?(?:\s+(?:with\s+)?codes?)?|終了コード|ステータス)\D{0,12}(\d{1,3})", re.I)
EXC_EN = re.compile(r"\b(except|unless|other than|apart from|excluding)\b", re.I)
EXC_JA = re.compile(r"(を除き|を除く|を除いて|以外|ただし|でない限り|場合を除)")


def _norm(t):
    import unicodedata
    return unicodedata.normalize("NFKC", t or "")


def semantic_parity_flags(text, kind=None):
    """Heuristic flags where the ja and en of one item disagree on a checkable token: numbers, versions, commands (backtick
    tokens), exit codes, and exception or restriction markers. It compares meaning-bearing tokens, never length or similarity,
    so it does not reward text that merely looks alike. Negations, conditions, hedging and FACT/INFERENCE/UNKNOWN cues are
    covered by parity_flags. Returns (code, detail). A reader still has to judge the meaning."""
    ja, en = (_norm(x) for x in loc(text))
    out = []
    if not ja or not en:
        return out
    vj, ve = set(SEM_VERSION.findall(ja)), set(SEM_VERSION.findall(en))
    vj, ve = {v.lstrip("v") for v in vj}, {v.lstrip("v") for v in ve}
    if vj != ve:
        out.append(("VERSION_PARITY", "versions differ: ja only %s, en only %s" % (sorted(vj - ve)[:3], sorted(ve - vj)[:3])))
    ph = re.compile(r"<[^>`]*>")
    strip = lambda t: SEM_VERSION.sub(" ", SEM_CODE.sub(" ", t))
    cj0, ce0 = SEM_CODE.findall(ja), SEM_CODE.findall(en)
    nj, ne = set(SEM_NUM.findall(strip(ja))), set(SEM_NUM.findall(strip(en)))
    if nj != ne:
        out.append(("NUMBER_PARITY", "numbers differ: ja only %s, en only %s" % (sorted(nj - ne)[:3], sorted(ne - nj)[:3])))
    cj, ce = {ph.sub("<>", c) for c in cj0}, {ph.sub("<>", c) for c in ce0}
    if cj != ce:
        out.append(("COMMAND_PARITY", "code or command tokens differ: ja only %s, en only %s" % (sorted(cj - ce)[:3], sorted(ce - cj)[:3])))
    xj, xe = set(SEM_EXIT.findall(ja)), set(SEM_EXIT.findall(en))
    if xj != xe:
        out.append(("EXIT_CODE_PARITY", "exit codes differ: ja %s, en %s" % (sorted(xj), sorted(xe))))
    if bool(EXC_EN.search(en)) != bool(EXC_JA.search(ja)):
        out.append(("EXCEPTION_PARITY", "an exception or restriction marker appears in %s only" % ("en" if EXC_EN.search(en) else "ja")))
    return out


# ----------------------------------------------------------------------------------------------- UNKNOWN reasons

def unknown_errors(it, where, catalog_labels):
    """Errors for one UNKNOWN item under the strict rules. catalog_labels: source labels of the bundle."""
    errs = []
    reason = it.get("unknown_reason")
    if not reason:
        return ["%s: UNKNOWN needs unknown_reason (%s)" % (where, ", ".join(UNKNOWN_REASONS))]
    if reason in REJECTED_UNKNOWN_REASONS:
        errs.append("%s: unknown_reason %s is not allowed (a quote limit, a missed change or an unchecked document is not a reason for UNKNOWN)"
                    % (where, reason))
    elif reason not in UNKNOWN_REASONS:
        errs.append("%s: unknown_reason %s is not one of %s" % (where, str(reason)[:40], ", ".join(UNKNOWN_REASONS)))
    checked = it.get("checked_sources")
    if not isinstance(checked, list) or not checked:
        errs.append("%s: UNKNOWN must record checked_sources (which primary sources were checked)" % where)
        return errs
    labels = [c for c in checked if isinstance(c, str) and c in catalog_labels]
    unavailable = [c for c in checked if isinstance(c, str) and c.startswith(UNAVAILABLE_PREFIX) and len(c) > len(UNAVAILABLE_PREFIX)]
    bad = [c for c in checked if c not in labels and c not in unavailable]
    if bad:
        errs.append("%s: checked_sources has unknown entries %s (use bundle source labels or '%s<name>')" % (where, bad[:3], UNAVAILABLE_PREFIX))
    if reason == "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES" and not labels:
        errs.append("%s: NOT_DETERMINABLE_FROM_PRIMARY_SOURCES needs at least one checked bundle source" % where)
    if reason == "SOURCE_UNAVAILABLE" and not unavailable:
        errs.append("%s: SOURCE_UNAVAILABLE needs a '%s<name>' entry in checked_sources" % (where, UNAVAILABLE_PREFIX))
    ja, en = loc(it.get("text"))
    if QUOTE_EXCUSE_EN.search(en) or QUOTE_EXCUSE_JA.search(ja):
        errs.append("%s: UNKNOWN text blames the quote limit or budget (not an acceptable reason)" % where)
    return errs


# ----------------------------------------------------------------------------------------------- record level (Gate)

def is_strict_record(rec):
    a = ((rec.get("source_metadata") or {}).get("analysis") or {})
    return a.get("origin") == "AGENT_INFERENCE" and a.get("rules_prompt_version") == STRICT_PROMPT


def pin_problems(rec):
    """Pinning rules for the evidence references of a strict record. Git-hosted: commit, blob, path, lines and a permalink
    that equals them. Non-git: url, retrieved_at and content hash."""
    out = []
    pinned_files = {(s.get("path"), s.get("commit_sha")): s.get("blob_sha") for s in rec.get("source_references") or [] if s.get("commit_sha")}
    for e in rec.get("evidence_references") or []:
        rid = e.get("ref_id", "?")
        kind = e.get("source_kind")
        if kind not in PIN.SOURCE_KINDS:
            out.append("%s: source_kind missing or unknown" % rid)
            continue
        if kind in PIN.GIT_KINDS:
            c, b, p, s, t = (e.get("source_commit_sha"), e.get("blob_sha"), e.get("path"), e.get("line_start"), e.get("line_end"))
            if not PIN.COMMIT_RE.match(c or "") or not PIN.COMMIT_RE.match(b or ""):
                out.append("%s: git-hosted reference lacks source_commit_sha or blob_sha" % rid)
                continue
            if not (isinstance(s, int) and isinstance(t, int) and 1 <= s <= t):
                out.append("%s: git-hosted reference lacks line_start/line_end" % rid)
                continue
            parsed = PIN.parse_permalink(e.get("url"))
            repo = parsed[0] if parsed else None
            if parsed != (repo, c, p, s, t) or repo is None:
                out.append("%s: url is not the permalink of source_commit_sha/path/lines" % rid)
            key = (p, c)
            if key not in pinned_files:
                out.append("%s: no source_reference records the file %s at commit %s" % (rid, p, str(c)[:8]))
            elif pinned_files[key] != b:
                out.append("%s: blob_sha differs from the source_reference of the same file and commit" % rid)
            if e.get("reference_type") == PIN.REF_LINK and not e.get("range_sha256"):
                out.append("%s: reference link carries no range_sha256 (REF_UNVERIFIED)" % rid)
            if e.get("reference_type") == PIN.REF_QUOTE and not e.get("source_line_sha256"):
                out.append("%s: quote carries no source_line_sha256" % rid)
        else:
            for k in PIN.NON_GIT_REQUIRED:
                key = "source_content_sha256" if k == "content_sha256" else k
                if not e.get(key):
                    out.append("%s: non-git reference lacks %s" % (rid, k))
    return out


def unknown_record_problems(rec):
    out = []
    for c in rec.get("claims") or []:
        if c.get("kind") == "UNKNOWN":
            for m in unknown_errors(c, c.get("claim_id", "?"), set(_labels(rec))):
                out.append(m)
    return out


def _labels(rec):
    return (rec.get("source_metadata") or {}).get("source_labels") or []


def aws_record_problems(rec):
    refs = {e["ref_id"]: e for e in rec.get("evidence_references") or []}
    out = []
    for c in rec.get("claims") or []:
        if c.get("classification") == "DIRECT_IMPACT":
            ok = False
            for r in c.get("evidence_refs") or []:
                e = refs.get(r) or {}
                if aws_terms(e.get("excerpt")) or e.get("aws_terms") or aws_path(e.get("path")):
                    ok = True
            if not ok:
                out.append("%s: DIRECT_IMPACT without an AWS term in a cited quote or reviewed reference, or an AWS-oriented path" % c.get("claim_id"))
    return out


def condition_record_flags(rec):
    """FACT claims (outside applicability) citing a source line with condition words need an applicability item on that unit."""
    refs = {e["ref_id"]: e for e in rec.get("evidence_references") or []}
    secs = ((rec.get("source_metadata") or {}).get("analysis") or {}).get("sections") or {}
    by_id = {c["claim_id"]: c for c in rec.get("claims") or []}
    covered = set()
    for cid in secs.get("applicability") or []:
        c = by_id.get(cid) or {}
        if c.get("kind") in ("FACT", "INFERENCE"):
            for r in c.get("evidence_refs") or []:
                e = refs.get(r) or {}
                covered.update(e.get("unit_ids") or [r])
    out = []
    for f, ids in secs.items():
        if f in ("applicability", "unknowns"):
            continue
        for cid in ids:
            c = by_id.get(cid) or {}
            if c.get("kind") != "FACT":
                continue
            for r in c.get("evidence_refs") or []:
                e = refs.get(r) or {}
                if e.get("condition_words") and not any(u in covered for u in (e.get("unit_ids") or [r])):
                    out.append("%s cites %s (condition words: %s) but no applicability item cites the same source unit"
                               % (cid, r, ",".join(e["condition_words"][:3])))
                    break
    return out


def parity_record_flags(rec):
    out = []
    for c in rec.get("claims") or []:
        for code, d in parity_flags(c.get("text"), c.get("kind")):
            out.append("%s: %s %s" % (c.get("claim_id"), code, d))
    for i, q in enumerate(((rec.get("source_metadata") or {}).get("analysis") or {}).get("quick_summary") or []):
        for code, d in parity_flags(q.get("text"), q.get("kind")):
            out.append("quick_summary[%d]: %s %s" % (i, code, d))
    return out


def coverage_record_problems(rec):
    cc = (rec.get("source_metadata") or {}).get("change_coverage")
    if not isinstance(cc, dict):
        return ["strict record has no change_coverage"]
    if cc.get("unmapped_units"):
        return ["%d CHANGELOG unit(s) are not mapped to a claim, MINOR or NOT_ANALYZED" % len(cc["unmapped_units"])]
    return []


# ----------------------------------------------------------------------------------------------- size and repetition (METRIC ONLY)
# An evaluation indicator for authors and reviewers (content quality run A). It is never an error, a Gate finding or a
# publication condition: a long analysis can be right and a short one wrong. Nothing in adp.gate or adp.agentic calls it.

SIZE_GUIDELINE = (0.5, 0.7)  # analysis body of roughly 50 to 70 percent of the analyzed CHANGELOG section (indicator, not a rule)
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|(?<=[。！？])|\n+")
_NORM_DROP = re.compile(r"[\s\W_]+", re.UNICODE)
MIN_REPEAT_CHARS = {"en": 25, "ja": 12}
NEAR_DUP_JACCARD = 0.85


def _body_items(out):
    """(where, layer, localized text) for the analysis body. Excludes evidence quotes, reference notes, basis strings,
    change_coverage reasons, metadata and the model block."""
    items = [("summary", "summary", out.get("summary"))]
    for i, q in enumerate(out.get("quick_summary") or []):
        items.append(("quick_summary[%d]" % i, "layer1", q.get("text")))
    for f, lst in (out.get("fields") or {}).items():
        for i, it in enumerate(lst or []):
            items.append(("%s[%d]" % (f, i), "layer2", it.get("text")))
            c = it.get("contextual") if isinstance(it.get("contextual"), dict) else {}  # malformed: BLOCKed by contextual_type_findings
            for k in ("reasoning", "assumed_aws_context"):
                if c.get(k):
                    items.append(("%s[%d].%s" % (f, i, k), "layer2", c[k]))
            for k in ("applicability_conditions", "unverified_items"):
                for j, x in enumerate(c.get(k) or []):
                    items.append(("%s[%d].%s[%d]" % (f, i, k, j), "layer2", x))
    return items


def _sentences(text):
    return [s.strip() for s in _SENT_SPLIT.split(text or "") if s and s.strip()]


def bundle_changelog_chars(bundle):
    """Characters of the analyzed CHANGELOG section lines in an analysis-input bundle (sum of the chunk char_count values)."""
    return sum(c.get("char_count", 0) for c in ((bundle or {}).get("changelog_section") or {}).get("chunks") or [])


def analysis_size(out, changelog_chars=None):
    """Per-language character counts of the analysis body and the ratio to the analyzed CHANGELOG section, plus a repetition
    heuristic. Returns a plain dict. `guideline_position` is BELOW, WITHIN or ABOVE the 50 to 70 percent indicator
    (None when changelog_chars is missing). The numbers are an evaluation indicator, not a verdict."""
    items = _body_items(out)
    res = {"schema_version": "adp-analysis-size/v1", "metric_only": True, "guideline": list(SIZE_GUIDELINE),
           "changelog_chars": changelog_chars, "languages": {}, "layers": {}, "repetition": {}}
    for lang in ("ja", "en"):
        total, layers = 0, {}
        for _, layer, v in items:
            n = len((v or {}).get(lang) or "") if isinstance(v, dict) else 0
            total += n
            layers[layer] = layers.get(layer, 0) + n
        entry = {"body_chars": total, "by_layer": layers}
        if changelog_chars:
            r = total / changelog_chars
            entry["ratio"] = round(r, 3)
            entry["guideline_position"] = "BELOW" if r < SIZE_GUIDELINE[0] else ("ABOVE" if r > SIZE_GUIDELINE[1] else "WITHIN")
        res["languages"][lang] = entry
    res["layers"] = {"quick_summary_items": len(out.get("quick_summary") or []),
                     "item_counts": {f: len(v or []) for f, v in (out.get("fields") or {}).items()}}
    for lang in ("ja", "en"):
        seen, exact, near = {}, [], []
        toks = []
        for where, _, v in items:
            if where == "summary":
                continue  # the summary legitimately restates the body; it is compared with nothing
            for s in _sentences((v or {}).get(lang) if isinstance(v, dict) else ""):
                key = _NORM_DROP.sub("", unicodedata.normalize("NFKC", s).lower())
                if len(key) < MIN_REPEAT_CHARS[lang]:
                    continue
                if where.startswith("quick_summary"):
                    continue  # Layer 1 restates Layer 2 by design; repetition is judged inside Layer 2 only
                if key in seen and seen[key] != where:
                    exact.append({"sentence": s[:120], "where": [seen[key], where]})
                    continue
                seen.setdefault(key, where)
                if lang == "en":
                    w = frozenset(re.findall(r"[a-z0-9]+", s.lower()))
                    if len(w) >= 6:
                        for w2, s2, wh2 in toks:
                            if wh2 != where and len(w & w2) / len(w | w2) >= NEAR_DUP_JACCARD:
                                near.append({"sentence": s[:120], "similar_to": s2[:120], "where": [wh2, where]})
                                break
                        toks.append((w, s, where))
        res["repetition"][lang] = {"exact_repeated_sentences": len(exact), "near_duplicate_sentences": len(near),
                                   "examples": (exact + near)[:5]}
    return res


# ----------------------------------------------------------------------------------------------- content review rules (WP4)
# Findings of three severities. The split is the point of this section:
#   BLOCK    mechanically certain (a reference to nothing, a quote that is not in its source, a swapped code token, a wrong
#            release class, missing required information, a version-only title, an edit disguised as a new analysis).
#   REVIEW   a CANDIDATE for a semantic problem. A program cannot decide these. A REVIEW finding names a pattern that deserves a
#            reader's judgement; it is never proof, and its absence is not proof that the analysis is right. Undetectable
#            problems stay with the independent semantic review (docs/ops/agentic-analysis-instructions.md, "Semantic checklist").
#   WARNING  style: it never changes a verdict.
# High false-positive rules stay REVIEW or WARNING. Nothing here relaxes the Publication Gate (adp.publish_check).
BLOCK, REVIEW, WARNING = "BLOCK", "REVIEW", "WARNING"
CAT_DETERMINISTIC, CAT_SEMANTIC, CAT_STYLE = "DETERMINISTIC", "SEMANTIC_CANDIDATE", "STYLE"

# code -> (severity, category). The Gate derives its check ids ("content.<code lower>") from this table.
CONTENT_RULES = {
    "EVIDENCE_REF_INVALID": (BLOCK, CAT_DETERMINISTIC),
    "QUOTE_MISMATCH": (BLOCK, CAT_DETERMINISTIC),
    "QUOTE_NOT_VERBATIM": (BLOCK, CAT_DETERMINISTIC),
    "ENJA_CODE_TOKEN_SWAP": (BLOCK, CAT_DETERMINISTIC),
    "RELEASE_CLASS_WRONG": (BLOCK, CAT_DETERMINISTIC),
    "REQUIRED_INFO_MISSING": (BLOCK, CAT_DETERMINISTIC),
    "TITLE_VERSION_ONLY": (BLOCK, CAT_DETERMINISTIC),
    "EDIT_MARKER_INVALID": (BLOCK, CAT_DETERMINISTIC),
    "DANGEROUS_RECOMMENDATION": (REVIEW, CAT_SEMANTIC),
    "PROTECTION_DISABLE_RECOMMENDATION": (REVIEW, CAT_SEMANTIC),
    "APPROVAL_GUARD_CONFLATION": (REVIEW, CAT_SEMANTIC),
    "CONDITION_MISSING_CANDIDATE": (REVIEW, CAT_SEMANTIC),
    "EXCEPTION_MISSING_CANDIDATE": (REVIEW, CAT_SEMANTIC),
    "AWS_RELEVANCE_WEAK": (REVIEW, CAT_SEMANTIC),
    "SUMMARY_MANDATORY_ACTION_MISSING": (REVIEW, CAT_SEMANTIC),
    "EVIDENCE_SEMANTIC_CANDIDATE": (REVIEW, CAT_SEMANTIC),
    "ENJA_SEMANTIC_CANDIDATE": (REVIEW, CAT_SEMANTIC),
    "OVERCLAIM_CANDIDATE": (REVIEW, CAT_SEMANTIC),
    "UNNATURAL_TRANSLATION": (WARNING, CAT_STYLE),
    "CODE_NOTATION_DIFFERENCE": (WARNING, CAT_STYLE),
    "PIPELINE_TERM_EXPOSED": (WARNING, CAT_STYLE),
    "BOILERPLATE_REPETITION": (WARNING, CAT_STYLE),
    "TITLE_FORM": (WARNING, CAT_STYLE),
}
# Findings a reader must not miss among ordinary REVIEW items. They carry safety_critical true and the Gate prefixes the detail.
SAFETY_CRITICAL = ("DANGEROUS_RECOMMENDATION", "PROTECTION_DISABLE_RECOMMENDATION", "APPROVAL_GUARD_CONFLATION")


def gate_check_id(code):
    return "content." + code.lower()


def _finding(code, where, detail):
    sev, cat = CONTENT_RULES[code]
    return {"code": code, "severity": sev, "category": cat, "where": where, "detail": str(detail)[:240],
            "safety_critical": code in SAFETY_CRITICAL}


def _lt(v):
    """(ja, en) of a localized text, normalized with NFKC."""
    ja, en = loc(v)
    return _norm(ja), _norm(en)


def _claim_sections(rec):
    secs = ((rec.get("source_metadata") or {}).get("analysis") or {}).get("sections") or {}
    return {cid: f for f, ids in secs.items() for cid in ids}


def _all_texts(rec):
    """(where, kind, localized text, claim or None) for the title-less reader-facing text: claims, Quick Summary, Summary."""
    out = [("summary", "SUMMARY", rec.get("summary"), None)]
    for c in rec.get("claims") or []:
        out.append((c.get("claim_id", "?"), c.get("kind"), c.get("text"), c))
    for i, q in enumerate(((rec.get("source_metadata") or {}).get("analysis") or {}).get("quick_summary") or []):
        out.append(("quick_summary[%d]" % i, q.get("kind"), q.get("text"), q))
    return out


# --- deterministic checks -------------------------------------------------------------------------------------------------

_VERSION_TOKEN = re.compile(r"\bv?\d+\.\d+(?:\.\d+)*(?:[-+][\w.]+)?\b")
_STABILITY_WORDS = re.compile(r"stable|prerelease|pre-release|release|tag[- ]only|安定版|プレリリース|リリース|タグのみ|タグ", re.I)
RELEASE_WORDING = re.compile(r"\b(stable|release[ds]?|prerelease|pre-release)\b|安定版|正式リリース|リリース版", re.I)
HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
PIPELINE_GENERATED_LOCATORS = (":status-and-date",)


def _sha(s):
    import hashlib
    return hashlib.sha256((s or "").encode("utf-8")).hexdigest()


def evidence_ref_problems(rec):
    """BLOCK: a reference id that points at nothing. Covers claims, usage guidance, Quick Summary and the section map."""
    refs = {e.get("ref_id") for e in rec.get("evidence_references") or []}
    ids = {c.get("claim_id") for c in rec.get("claims") or []}
    out = []
    for c in (rec.get("claims") or []) + (rec.get("flagged_claims") or []):
        for r in c.get("evidence_refs") or []:
            if r not in refs:
                out.append(("%s" % c.get("claim_id"), "evidence ref %s does not exist" % r))
    for g in rec.get("usage_guidance") or []:
        for r in g.get("evidence_refs") or []:
            if r not in refs:
                out.append(("guidance:%s" % g.get("id"), "evidence ref %s does not exist" % r))
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    for i, q in enumerate(a.get("quick_summary") or []):
        for cid in q.get("claim_ids") or []:
            if cid not in ids:
                out.append(("quick_summary[%d]" % i, "claim id %s does not exist" % cid))
    for f, cids in (a.get("sections") or {}).items():
        for cid in cids:
            if cid not in ids:
                out.append(("sections.%s" % f, "claim id %s does not exist" % cid))
    return out


def _squash(t):
    return re.sub(r"\s+", " ", _norm(t)).strip()


def quote_problems(rec, source_lines=None):
    """BLOCK findings for QUOTE evidence. (1) the stored hash does not match the excerpt; (2) the excerpt is a status line made
    by the pipeline and not a text of the source (TAG_META or RELEASE_META status-and-date); (3) when source_lines is given
    ({ref_id: text of the cited official lines}), the excerpt is not contained in them. Without source_lines, (3) is not
    judged: a hash match shows the excerpt was not altered after storage, not that it is in the source."""
    out = []
    for e in rec.get("evidence_references") or []:
        if e.get("reference_type", "QUOTE") != "QUOTE":
            continue
        rid, ex = e.get("ref_id", "?"), e.get("excerpt")
        if ex is None:
            out.append(("QUOTE_MISMATCH", rid, "a QUOTE reference has no excerpt"))
            continue
        if e.get("quote_sha256") and e["quote_sha256"] != _sha(ex):
            out.append(("QUOTE_MISMATCH", rid, "quote_sha256 does not match the excerpt"))
        if e.get("source_kind") in ("TAG_META", "RELEASE_META", "WEB") and any(str(e.get("locator", "")).endswith(s) for s in PIPELINE_GENERATED_LOCATORS):
            out.append(("QUOTE_NOT_VERBATIM", rid, "excerpt is a status line made by the pipeline, not a text of the official source; cite it as a LINK reference"))
        if source_lines is not None and rid in source_lines and _squash(ex) not in _squash(source_lines[rid]):
            out.append(("QUOTE_MISMATCH", rid, "excerpt is not contained in the cited official lines"))
    return out


def _norm_code(t):
    t = _norm(t).strip().strip(".,;:").lower()
    return re.sub(r"<[^>]*>", "<>", t)


def code_token_relation(text):
    """For one localized item: (kind, ja_only, en_only). kind is SAME, PARTIAL (some tokens match, some do not), DISJOINT (both
    sides have code tokens and none matches) or ONE_SIDED. A token counts as matched when the other language carries it in a
    code span or in plain text (case-insensitive, placeholders like <release> compared as <>)."""
    ja, en = _lt(text)
    cj, ce = SEM_CODE.findall(ja), SEM_CODE.findall(en)
    jl, el = ja.lower(), en.lower()
    ja_only = [t for t in cj if _norm_code(t) not in {_norm_code(x) for x in ce} and _norm_code(t) not in el]
    en_only = [t for t in ce if _norm_code(t) not in {_norm_code(x) for x in cj} and _norm_code(t) not in jl]
    if not ja_only and not en_only:
        return "SAME", [], []
    matched = (len(cj) - len(ja_only)) + (len(ce) - len(en_only))
    if ja_only and en_only and matched == 0:
        return "DISJOINT", ja_only, en_only
    return "PARTIAL", ja_only, en_only


def release_class_problems(rec):
    """BLOCK: the release class of an analyzed record contradicts itself. A Tag-only record (source_type github_tag) has
    release_status unknown and no formal-release wording in its title; a formal Release record is not titled Tag-only."""
    out = []
    st, rs = rec.get("source_type"), rec.get("release_status")
    ttl = " ".join(x for x in loc(rec.get("title")) if x)
    if st == "github_tag":
        if rs != "unknown":
            out.append("a Tag-only record (github_tag) must have release_status unknown, not %s" % rs)
        if RELEASE_WORDING.search(ttl):
            out.append("a Tag-only record carries release wording in its title")
    elif st == "github_release":
        if rs == "unknown":
            out.append("a record from a GitHub Release must not have release_status unknown")
        if re.search(r"tag[- ]only|タグのみ", ttl, re.I):
            out.append("a Release record carries Tag-only wording in its title")
    return out


def required_info_problems(rec):
    out = []
    for k in ("title", "summary"):
        ja, en = loc(rec.get(k))
        if not ja.strip() or not en.strip():
            out.append("%s lacks ja or en" % k)
    if not rec.get("claims"):
        out.append("no claims")
    if not rec.get("evidence_references"):
        out.append("no evidence references")
    for c in rec.get("claims") or []:
        ja, en = loc(c.get("text"))
        if not ja.strip() or not en.strip():
            out.append("%s lacks ja or en" % c.get("claim_id"))
        if c.get("kind") not in ("FACT", "INFERENCE", "UNKNOWN"):
            out.append("%s has no valid kind" % c.get("claim_id"))
    # A versionless web entry (changelog_page, blog_post), for example a Models or Web update, has no version by nature: its identity is the canonical URL and
    # its day date (dedupe-design S4). Only the version may be empty there, and only when that date and key exist. Every other record still needs one.
    versionless_web = rec.get("source_type") in ("changelog_page", "blog_post") and bool(rec.get("published_date")) and bool(rec.get("canonical_key"))
    for k in ("version", "update_id"):
        if not rec.get(k) and not (k == "version" and versionless_web):
            out.append("%s missing" % k)
    return out


def product_token(rec):
    """First word of the record's product name, lower case without hyphens ('Some-Product Workflows (...)' -> 'someproduct')."""
    m = re.match(r"[A-Za-z0-9][A-Za-z0-9-]*", (rec.get("product") or "").strip())
    return m.group(0).lower().replace("-", "") if m else ""


def _strip_product(t, token):
    if not token:
        return t
    pat = r"[- ]?".join(re.escape(ch) for ch in token)
    return re.sub(pat, " ", t, flags=re.I)


def title_version_only(title, version=None, product=""):
    """True when a title says nothing but a version, optionally with the product name and a stability word."""
    t = _norm(title or "").strip()
    if not t:
        return False
    rest = _VERSION_TOKEN.sub(" ", t)
    if version:
        rest = rest.replace(version, " ").replace(version.lstrip("v"), " ")
    rest = _strip_product(rest, product)
    rest = _STABILITY_WORDS.sub(" ", rest)
    return not re.sub(r"[\W_]+", "", rest)


def title_problems(rec):
    """(code, detail): BLOCK TITLE_VERSION_ONLY for a version-only title of an analyzed article; WARNING TITLE_FORM when the
    product name is missing."""
    out = []
    ver, tok = rec.get("version"), product_token(rec)
    for lang, t in zip(("ja", "en"), loc(rec.get("title"))):
        if title_version_only(t, ver, tok):
            out.append(("TITLE_VERSION_ONLY", "%s title is only a version: %r" % (lang, t[:60])))
        elif t and tok and tok not in re.sub(r"[-\s]", "", t.lower()):
            out.append(("TITLE_FORM", "%s title does not name the product (expected '<product> vX.Y.Z: Main technical changes')" % lang))
    return out


METADATA_ONLY_ANALYSIS_WORDING = re.compile(r"main technical changes|technical changes|analysis|主な技術的変更|技術的変更|分析", re.I)


def metadata_only_title_findings(title, version, release_class):
    """Dedicated title rule of a Metadata-only entry. A version-centric title is allowed (and expected). It must contain the
    version, must not read like an analyzed article, and for a TAG_ONLY version it must not read like a formal Release.
    Returns a list of findings (BLOCK only)."""
    out = []
    for lang, t in zip(("ja", "en"), loc(title)):
        t = _norm(t)
        if version not in t and version.lstrip("v") not in t:
            out.append(_finding("TITLE_VERSION_ONLY", "title.%s" % lang, "a Metadata-only title must contain its version %s" % version))
        if METADATA_ONLY_ANALYSIS_WORDING.search(t):
            out.append(_finding("RELEASE_CLASS_WRONG", "title.%s" % lang, "a Metadata-only title must not read like an analyzed article"))
        if release_class == "TAG_ONLY" and RELEASE_WORDING.search(t):
            out.append(_finding("RELEASE_CLASS_WRONG", "title.%s" % lang, "a Tag-only title must not look like a formal Release"))
    return out


def edit_marker_problems(rec):
    """BLOCK: an edited revision must say so. source_metadata.content_revision carries the digest of the unedited output
    (base_output_sha256), is_new_analysis false, no re-analysis, and the revised digest that the Gate recomputes. A record that
    carries a base digest but calls itself a new analysis is an edit disguised as a new analysis. Returns [] without a marker."""
    cr = (rec.get("source_metadata") or {}).get("content_revision")
    if cr is None:
        return []
    out = []
    if not isinstance(cr, dict):
        return ["content_revision is not an object"]
    if cr.get("is_new_analysis") is not False:
        out.append("an edited revision must state is_new_analysis false")
    if cr.get("reanalysis_run") not in (False, None):
        out.append("reanalysis_run must be false for a limited edit")
    if not HEX64.match(cr.get("base_output_sha256") or ""):
        out.append("base_output_sha256 (digest of the unedited agent output) is missing or not a sha256")
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    if cr.get("revised_output_sha256") and cr.get("revised_output_sha256") != a.get("output_sha256"):
        out.append("revised_output_sha256 differs from analysis.output_sha256")
    if cr.get("human_approved") not in (False, None) or rec.get("review_status") == "HUMAN_APPROVED":
        out.append("an edited revision is never HUMAN_APPROVED by the pipeline")
    if not cr.get("kind") or not cr.get("finding_ids"):
        out.append("content_revision needs kind and finding_ids")
    return out


# --- semantic candidates --------------------------------------------------------------------------------------------------

_SENT = re.compile(r"(?<=[.!?])\s+|(?<=[。！？])|\n+")
NEGATED_EN = re.compile(r"\b(do not|don't|never|must not|should not|shouldn't|is not|are not|isn't|aren't|does not|doesn't|cannot|can't|avoid|not a|not an|not for)\b", re.I)
NEGATED_JA = re.compile(r"(ないでください|ないこと|ないで|てはいけ|べきではあり|ないほうが|ません|禁止|避け|ではない|ではなく)")
ADVICE_EN = re.compile(r"(^\W*(step \d+\W+)?(to \w+( \w+)?,\s*)?(remove|delete|drop|purge|use|set|pass|add|disable|force|skip|bypass|run|apply|clean|reset)\b)"
                       r"|\b(should|must|need to|needs to|may need to|recommend\w*|try|please|you can|workaround|to fix|to pass|or use)\b", re.I)
ADVICE_JA = re.compile(r"(してください|する必要|べき|ましょう|を使う|を使用|を使い|を使えば|を設定|を指定|取り除|削除します|削除する(?:と|ことで|か|方法)|で回避|で通|候補|必要があります|必要になります)")
DANGER_EN = re.compile(r"(\b(delete|deleting|remove all|rm -rf|purge|drop|wipe|destroy|truncate|overwrite|force[- ]push|reset --hard|clean -f)\b|--force\b)", re.I)
DANGER_JA = re.compile(r"(削除|消去|パージ|上書き|強制|全て消)")
PROTECT_EN = re.compile(r"(\b[A-Z][A-Z0-9]*_SKIP_\w+|\w*SKIP_\w*GUARD\w*|--no-verify|\bdisabl\w+ (the |a |an )?(guard|check|protection|gate|hook|verification|approval|safety|lock)\w*|\bbypass\w*|\bskip(ping|s)? (the |a )?(guard|check|approval|gate|hook|verification)\w*|\bturn(ing)? off\b)", re.I)
PROTECT_JA = re.compile(r"(\b[A-Z][A-Z0-9]*_SKIP_\w+|無効にする|無効化|ガードを(外|切)|回避用|回避する|チェックを(スキップ|省略))")
GUARD_EN = re.compile(r"artifact[ _-]?guard", re.I)
GUARD_JA = re.compile(r"(成果物ガード|ARTIFACT_GUARD)", re.I)
APPROVAL_EN = re.compile(r"\b(approv\w+|gates?)\b", re.I)
APPROVAL_JA = re.compile(r"(承認|ゲート)")
SUBSTITUTE_EN = re.compile(r"\b(or use|instead of|in place of|rather than|as a substitute|substitute|replaces?|alternative to)\b", re.I)
SUBSTITUTE_JA = re.compile(r"(代わり|代替|か[、\s]*`?\w*_?GUARD|か[、\s]*`[^`]*`\s*を使)")
ACTION_SECTIONS = ("how_to_use", "aws_developer_impact", "use_cases", "constraints", "security_considerations", "compatibility", "applicability")


def _action_texts(rec):
    """Reader-facing text that can carry advice: Summary, Quick Summary and the claims of the action-bearing sections (all
    claims when the record has no section map). Specific changes and unknowns describe; they do not advise."""
    secs = _claim_sections(rec)
    for where, kind, t, c in _all_texts(rec):
        if kind == "UNKNOWN":
            continue
        if c is None or where.startswith("quick_summary") or not secs or secs.get(where) in ACTION_SECTIONS:
            yield where, t


def _sentences2(text):
    return [s.strip() for s in _SENT.split(text or "") if s and s.strip()]


def _scan(rec, rules):
    """Run sentence-level rules over the action-bearing text. rules: [(code, en_check, ja_check)] where each check takes one
    sentence and returns True for a hit. A negated sentence is never a hit. Returns [(code, where, sentence)]."""
    out, seen = [], set()
    for where, t in _action_texts(rec):
        ja, en = _lt(t)
        for lang, text, neg in (("en", en, NEGATED_EN), ("ja", ja, NEGATED_JA)):
            for s in _sentences2(text):
                if neg.search(s):
                    continue
                for code, ce, cj in rules:
                    if (ce if lang == "en" else cj)(s) and (code, where, lang) not in seen:
                        seen.add((code, where, lang))
                        out.append((code, where, "%s: %s" % (lang, s[:160])))
    return out


def dangerous_findings(rec):
    """REVIEW candidates: a recommendation (not a description) of a destructive step, of disabling a protection, or of using a
    protection bypass in place of the approval gate. A sentence that forbids or warns ('do not', 'ではありません') is skipped.
    A hit says 'a reader must check that the official source supports this advice', not that the advice is wrong."""
    rules = [
        ("DANGEROUS_RECOMMENDATION",
         lambda s: bool(DANGER_EN.search(s) and ADVICE_EN.search(s)),
         lambda s: bool((DANGER_JA.search(s) or DANGER_EN.search(s)) and ADVICE_JA.search(s))),
        ("PROTECTION_DISABLE_RECOMMENDATION",
         lambda s: bool(PROTECT_EN.search(s) and ADVICE_EN.search(s)), lambda s: bool(PROTECT_JA.search(s) and ADVICE_JA.search(s))),
        ("APPROVAL_GUARD_CONFLATION",
         lambda s: bool(GUARD_EN.search(s) and APPROVAL_EN.search(s) and SUBSTITUTE_EN.search(s)),
         lambda s: bool(GUARD_JA.search(s) and APPROVAL_JA.search(s) and SUBSTITUTE_JA.search(s))),
    ]
    return [_finding(c, w, d) for c, w, d in _scan(rec, rules)]


OVERCLAIM_EN = re.compile(r"\b(can rely on|rely on the same|guarantee[sd]?|identical|the same [\w\s]{0,40}across|fully equivalent|no difference|always works?|eliminates?|never fails?)\b", re.I)
OVERCLAIM_JA = re.compile(r"(同じ[^。]{0,40}(期待できます|保証)|保証します|完全に同一|完全に同じ|常に動作)")
UNMEASURED_EN = re.compile(r"(\b\d+(\.\d+)?\s?%|\b\d+x\b|\b(faster|slower|cheaper|saves? (time|cost))\b)", re.I)
UNMEASURED_JA = re.compile(r"(\d+(\.\d+)?\s?[%％]|高速化|低コスト|コストが下が|時間を短縮)")


def overclaim_findings(rec):
    """REVIEW candidates: an INFERENCE (or use case) that asserts equivalence, a guarantee or an unmeasured effect."""
    out = []
    secs = _claim_sections(rec)
    for c in rec.get("claims") or []:
        if c.get("kind") != "INFERENCE" and secs.get(c.get("claim_id")) != "use_cases":
            continue
        ja, en = _lt(c.get("text"))
        for lang, text, neg, over, unm in (("en", en, NEGATED_EN, OVERCLAIM_EN, UNMEASURED_EN), ("ja", ja, NEGATED_JA, OVERCLAIM_JA, UNMEASURED_JA)):
            for s in _sentences2(text):
                if neg.search(s):
                    continue
                if over.search(s):
                    out.append(_finding("OVERCLAIM_CANDIDATE", c.get("claim_id"), "%s: asserts equivalence or a guarantee: %s" % (lang, s[:120])))
                elif unm.search(s):
                    out.append(_finding("OVERCLAIM_CANDIDATE", c.get("claim_id"), "%s: states an effect that nobody measured: %s" % (lang, s[:120])))
    return out


def aws_relevance_findings(rec):
    """REVIEW: a CONTEXTUAL_IMPACT must be an INFERENCE with its basis, premises (assumed AWS context), reasoning and unverified
    items. A missing AWS service name in the CHANGELOG is NOT a finding: a grounded conditional analysis is allowed. If the link
    cannot be supported the claim should be UNKNOWN. (DIRECT_IMPACT without an AWS term stays a BLOCK in aws_record_problems.)"""
    out = []
    for c in rec.get("claims") or []:
        if c.get("classification") != "CONTEXTUAL_IMPACT":
            continue
        miss = []
        if c.get("kind") != "INFERENCE":
            miss.append("kind is not INFERENCE")
        if not (c.get("basis") or "").strip():
            miss.append("basis")
        ctx = c.get("contextual") if isinstance(c.get("contextual"), dict) else {}  # malformed: BLOCKed by contextual_type_findings
        for k, name in (("assumed_aws_context", "premises (assumed_aws_context)"), ("reasoning", "reasoning"),
                        ("unverified_items", "unverified items"), ("applicability_conditions", "scope (applicability_conditions)")):
            if not ctx.get(k):
                miss.append(name)
        if miss:
            out.append(_finding("AWS_RELEVANCE_WEAK", c.get("claim_id"), "CONTEXTUAL_IMPACT lacks " + ", ".join(miss)))
    return out


_MUST_EN = re.compile(r"\b(do not|must not|never|must|required to)\b", re.I)
_MUST_JA = re.compile(r"(してはいけ|しないでください|ないでください|必要があります|しなければ)")
_BREAK_EN = re.compile(r"\bbreaking\b", re.I)
_BREAK_JA = re.compile(r"破壊的|互換性に影響")


def summary_action_findings(rec):
    """REVIEW candidates: a mandatory action, a prohibition or a breaking-change flag stated in the analysis body is absent from
    the Summary and the Quick Summary. A code token of the sentence found in either counts as carried."""
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    top = [rec.get("summary")] + [q.get("text") for q in a.get("quick_summary") or []]
    topt = _norm(" ".join(x for t in top for x in loc(t))).lower()
    secs = _claim_sections(rec)
    out = []
    breaking_in_body = False
    for c in rec.get("claims") or []:
        if c.get("kind") == "UNKNOWN" or secs.get(c.get("claim_id")) not in ("how_to_use", "security_considerations", "compatibility", "constraints", None):
            continue
        ja, en = _lt(c.get("text"))
        if _BREAK_EN.search(en) or _BREAK_JA.search(ja):
            breaking_in_body = True
        for lang, text in (("en", en), ("ja", ja)):
            for s in _sentences2(text):
                if not (_MUST_EN.search(s) if lang == "en" else _MUST_JA.search(s)):
                    continue
                toks = [_norm_code(t) for t in SEM_CODE.findall(s)]
                if toks and not any(t in topt for t in toks):
                    out.append(_finding("SUMMARY_MANDATORY_ACTION_MISSING", c.get("claim_id"),
                                        "%s: '%s' is not mentioned in the Summary or Quick Summary" % (lang, s[:100])))
                    break
    if breaking_in_body and not (_BREAK_EN.search(topt) or _BREAK_JA.search(topt)):
        out.append(_finding("SUMMARY_MANDATORY_ACTION_MISSING", "summary", "a breaking change is stated in the body but not in the Summary or Quick Summary"))
    return out


_EXC_SRC = re.compile(r"\b(except|unless|other than|apart from|excluding)\b", re.I)


def exception_condition_findings(rec):
    """REVIEW candidates: a FACT cites a QUOTE whose text states an exception, and neither language of the claim shows an
    exception marker. The evidence excerpt is the only source text a record carries; a missed exception in uncited lines is
    undetectable here (independent semantic review)."""
    refs = {e.get("ref_id"): e for e in rec.get("evidence_references") or []}
    out = []
    for c in rec.get("claims") or []:
        if c.get("kind") != "FACT":
            continue
        ja, en = _lt(c.get("text"))
        if _EXC_SRC.search(en) or EXC_JA.search(ja) or EXC_EN.search(en):
            continue
        for r in c.get("evidence_refs") or []:
            ex = (refs.get(r) or {}).get("excerpt") or ""
            if _EXC_SRC.search(ex):
                out.append(_finding("EXCEPTION_MISSING_CANDIDATE", c.get("claim_id"), "cited quote %s states an exception that the claim does not show" % r))
                break
    return out


GLOSSARY = (
    # (EN trigger, bad JA rendering, preferred JA, severity code)
    (re.compile(r"\bsynthetic CI\b", re.I), re.compile(r"同期的な\s*CI|同期\s*CI|合成\s*CI|人工的な\s*CI"), "模擬 CI(テスト用の CI)", "ENJA_SEMANTIC_CANDIDATE"),
    (re.compile(r"\bbare fixtures?\b", re.I), re.compile(r"素の\s*fixture|裸の\s*fixture"), "最小限の fixture", "UNNATURAL_TRANSLATION"),
    (re.compile(r"\bbuild(s)?\b", re.I), re.compile(r"建築"), "ビルド", "UNNATURAL_TRANSLATION"),
    (re.compile(r"\bbreaking change", re.I), re.compile(r"壊れる変更|ブレーキ変更"), "破壊的変更", "UNNATURAL_TRANSLATION"),
    (re.compile(r"\bsettle(s|d|ment)?\b", re.I), re.compile(r"和解|決済"), "文脈に応じた訳(落ち着く、確定する)", "UNNATURAL_TRANSLATION"),
)


def glossary_findings(texts):
    """texts: [(where, localized text)]. A bad JA rendering of a glossary term is a REVIEW candidate (mistranslation) when the
    English side carries the term, else a WARNING (unnatural translation). It is a small contextual glossary, not a replacement."""
    out = []
    for where, t in texts:
        ja, en = _lt(t)
        for trig, bad, good, code in GLOSSARY:
            m = bad.search(ja)
            if not m:
                continue
            if trig.search(en):
                out.append(_finding(code, where, "ja '%s' renders the English term; prefer %s" % (m.group(0), good)))
            else:
                out.append(_finding("UNNATURAL_TRANSLATION", where, "ja '%s' reads unnaturally; prefer %s" % (m.group(0), good)))
    return out


def _number_mismatch(text):
    """True when the numbers of ja and en disagree in a way a spelled-out number cannot explain: a number above 10 on either
    side that the other side lacks, or both sides carry numbers and none is shared."""
    ja, en = _lt(text)
    strip = lambda t: SEM_VERSION.sub(" ", SEM_CODE.sub(" ", t))
    nj, ne = set(SEM_NUM.findall(strip(ja))), set(SEM_NUM.findall(strip(en)))
    diff = nj ^ ne
    if any(float(x) > 10 for x in diff):
        return True
    return bool(nj and ne and not (nj & ne))


def enja_findings(rec):
    """EN/JA comparison of every reader-facing item. A swap (both sides carry code tokens and none matches) is BLOCK. A partial
    difference in code notation is a WARNING (it can be a legitimate wording choice). A difference in number, version, exit
    code or exception marker is a REVIEW candidate. Meaning, certainty and negation stay with parity_flags and a reader."""
    out = []
    for where, kind, t, c in _all_texts(rec):
        rel, jo, eo = code_token_relation(t)
        if rel == "DISJOINT":
            out.append(_finding("ENJA_CODE_TOKEN_SWAP", where, "code tokens share nothing: ja %s, en %s" % (jo[:3], eo[:3])))
        elif rel == "PARTIAL":
            out.append(_finding("CODE_NOTATION_DIFFERENCE", where, "code notation differs: ja only %s, en only %s" % (jo[:3], eo[:3])))
        for code, d in semantic_parity_flags(t, kind):
            if code == "COMMAND_PARITY":
                continue  # decided above (swap is BLOCK, a partial difference is a WARNING)
            if code == "NUMBER_PARITY" and not _number_mismatch(t):
                continue  # a one-sided small number is usually a spelled-out number or a counter word (1 つの / one)
            if code == "EXCEPTION_PARITY" and "in en only" not in d:
                continue  # Japanese often adds ただし for flow; only a dropped exception is a candidate
            out.append(_finding("ENJA_SEMANTIC_CANDIDATE", where, "%s: %s" % (code, d)))
    out += glossary_findings([(w, t) for w, _, t, _ in _all_texts(rec)])
    return out


PIPELINE_TERMS = re.compile(r"\b(bundle|json schema|quality gate|publication gate|gate verdict|change_coverage|analysis-input|agent [ab]\b|integration agent|dual-agent|REVIEW_REQUIRED)\b", re.I)


def style_findings(rec):
    """WARNING only: pipeline-internal terms shown to readers, and a sentence repeated across many items."""
    out, count, first = [], {}, {}
    for where, kind, t, c in _all_texts(rec):
        ja, en = _lt(t)
        m = PIPELINE_TERMS.search(en)
        if m:
            out.append(_finding("PIPELINE_TERM_EXPOSED", where, "reader-facing text names an internal term: %s" % m.group(0)))
        if where == "summary" or where.startswith("quick_summary"):
            continue
        for s in _sentences2(en):
            k = re.sub(r"[\W_]+", "", s.lower())
            if len(k) >= 40:
                count[k] = count.get(k, 0) + 1
                first.setdefault(k, s)
    for k, n in count.items():
        if n >= 3:
            out.append(_finding("BOILERPLATE_REPETITION", "claims", "the sentence '%s' appears in %d items" % (first[k][:80], n)))
    return out


def content_findings(rec, source_lines=None, include_conditions=True):
    """All content findings of an analyzed record (list of dicts: code, severity, category, where, detail, safety_critical).
    Deterministic rules decide BLOCK. Semantic rules only name candidates for review. source_lines: optional {ref_id: official
    text} to compare QUOTE excerpts with the source. include_conditions: add condition_record_flags as CONDITION_MISSING_CANDIDATE
    (the Gate already reports them as quality.conditions and passes False)."""
    out = []
    for w, d in evidence_ref_problems(rec):
        out.append(_finding("EVIDENCE_REF_INVALID", w, d))
    for code, w, d in quote_problems(rec, source_lines):
        out.append(_finding(code, w, d))
    for d in release_class_problems(rec):
        out.append(_finding("RELEASE_CLASS_WRONG", "release", d))
    for d in required_info_problems(rec):
        out.append(_finding("REQUIRED_INFO_MISSING", "record", d))
    for code, d in title_problems(rec):
        out.append(_finding(code, "title", d))
    for d in edit_marker_problems(rec):
        out.append(_finding("EDIT_MARKER_INVALID", "content_revision", d))
    out += enja_findings(rec)
    out += dangerous_findings(rec)
    out += overclaim_findings(rec)
    out += aws_relevance_findings(rec)
    out += summary_action_findings(rec)
    out += exception_condition_findings(rec)
    if include_conditions:
        for p in condition_record_flags(rec):
            out.append(_finding("CONDITION_MISSING_CANDIDATE", p.split(" ")[0], p))
    out += style_findings(rec)
    return out


def content_verdict(findings):
    """Summary of findings. BLOCK if any BLOCK; REVIEW_REQUIRED if any REVIEW; otherwise PASS_WITH_WARNINGS or PASS.
    quality_clean is true only for PASS and PASS_WITH_WARNINGS, so an unresolved serious finding (BLOCK or REVIEW, and every
    safety-critical finding) never yields a clean verdict. Clean never means correct: see the module docstring."""
    sev = {f["severity"] for f in findings}
    v = "BLOCK" if BLOCK in sev else ("REVIEW_REQUIRED" if REVIEW in sev else ("PASS_WITH_WARNINGS" if WARNING in sev else "PASS"))
    return {"verdict": v, "quality_clean": v in ("PASS", "PASS_WITH_WARNINGS") and not any(f["safety_critical"] for f in findings),
            "counts": {s: sum(1 for f in findings if f["severity"] == s) for s in (BLOCK, REVIEW, WARNING)},
            "safety_critical": [f for f in findings if f["safety_critical"]],
            "note": "Deterministic checks do not guarantee semantic correctness. Undetected problems go to the independent semantic review."}


# ----------------------------------------------------------------------------------------------- Phase 1.1 additions (WP8)
# These rules are SEPARATE from CONTENT_RULES on purpose. CONTENT_RULES is part of the pinned generator contract fingerprint
# (adp.generator_contracts) and the Gate derives its check ids from it. Adding to it needs a new contract generation and a gate version.
# The functions below are deterministic, read only and callable now (tests, review packages, candidate checks). They do not relax any existing
# rule or threshold. Passing them says nothing about whether a text is semantically correct: see docs/ops/agentic-analysis-instructions.md,
# "Semantic review checklist" for what only a reader can decide.
PHASE11_RULES = {
    "MISSING_LANGUAGE_FIELD": BLOCK,
    "UNINTENDED_LANGUAGE_FALLBACK": BLOCK,
    "INVALID_CLASSIFICATION": BLOCK,
    "SUMMARY_REFERENCE_MISMATCH": BLOCK,
    "SOURCE_SCOPE_VIOLATION": BLOCK,
    "UNAPPROVED_SOURCE_USE": BLOCK,
    "EVIDENCE_MUTATED": BLOCK,
    "AWS_IMPACT_CLASS_MISMATCH": REVIEW,
}
_IMPACT_VALUES = ("DIRECT_IMPACT", "CONTEXTUAL_IMPACT", "UNKNOWN")
_AWS_CLASS_VALUES = ("DIRECT_USER_AWS_IMPACT", "PRODUCT_AWS_DEPENDENCY", "UPSTREAM_REPO_CI_CD", "AWS_DEVELOPER_CONTEXT", "NOT_STATED", "UNDETERMINED")
# Fields of a stored evidence reference that must never change once a record is approved.
EVIDENCE_IMMUTABLE_FIELDS = ("path", "line_start", "line_end", "excerpt", "quote_sha256", "source_commit_sha", "blob_sha", "source_id",
                             "reference_type", "source_content_sha256", "source_line_sha256")


def _p11(code, where, detail):
    return {"code": code, "severity": PHASE11_RULES[code], "category": CAT_DETERMINISTIC if PHASE11_RULES[code] == BLOCK else CAT_SEMANTIC,
            "where": where, "detail": str(detail)[:240], "safety_critical": False}


def _english_prose(text):
    from . import lang_residue as LR
    return LR.is_english_prose(text)


def is_metadata_only_record(rec):
    """True for the Metadata-only contract record (record_kind METADATA_ONLY, analysis_state NOT_ANALYZED) that has no analysis content at all."""
    return (rec.get("record_kind") == "METADATA_ONLY" and rec.get("analysis_state") == "NOT_ANALYZED"
            and not rec.get("claims") and "summary" not in rec)


def language_field_findings(rec):
    """BLOCK: a reader-facing text with no ja or no en, a ja equal to the en prose, or a ja that is English prose (unintended fallback).
    A claim `basis` shown to readers needs basis_i18n with a ja text, because the plain `basis` string has no language."""
    out = []
    for where, _kind, t, c in _all_texts(rec):
        if t is None and where == "summary" and is_metadata_only_record(rec):
            # A Metadata-only record carries no analysis prose by contract (adp.metadata_only): no summary, no claims, no Quick Summary. The
            # reader-facing wording of its page is fixed template text with both languages in the site (labels, i18n), and the stored
            # reason_not_analyzable.detail is data that the site never renders (it shows only the code). There is no localized text to be
            # missing. A summary that IS present is still checked below, and an analyzed record without a summary is still a BLOCK.
            continue
        if not _is_localized_text(t):
            # also refuses a list, number or other non-string en/ja instead of raising on .strip()
            out.append(_p11("MISSING_LANGUAGE_FIELD", where, "ja or en text is missing, empty or not a string"))
            continue
        ja, en = t["ja"].strip(), t["en"].strip()
        if ja == en and _english_prose(en):
            out.append(_p11("UNINTENDED_LANGUAGE_FALLBACK", where, "ja text equals the English prose"))
        elif _english_prose(ja):
            out.append(_p11("UNINTENDED_LANGUAGE_FALLBACK", where, "ja text is English prose: %s" % ja[:60]))
    for c in rec.get("claims") or []:
        if (c.get("basis") or "").strip() and not ((c.get("basis_i18n") or {}).get("ja") or "").strip():
            out.append(_p11("MISSING_LANGUAGE_FIELD", c.get("claim_id", "?"), "basis has no basis_i18n.ja (a Japanese page shows English)"))
    out += contextual_type_findings(rec)
    return out


def _is_localized_text(v):
    """A reader-facing localized text: an object whose en and ja are non-empty strings. A list, a number, a boolean, null or a nested object
    is not one, and it is never converted to a string (that would hide a malformed record)."""
    return (isinstance(v, dict) and isinstance(v.get("en"), str) and isinstance(v.get("ja"), str)
            and bool(v["en"].strip()) and bool(v["ja"].strip()))


CONTEXTUAL_TEXT_KEYS = ("reasoning", "assumed_aws_context")
CONTEXTUAL_LIST_KEYS = ("applicability_conditions", "unverified_items")


def contextual_type_findings(rec):
    """BLOCK (MISSING_LANGUAGE_FIELD): the type contract of claims[].contextual, which the site renders as reader-facing text
    (site/src/lib/types.ts ContextualImpact, site/src/lib/validate.ts contextualErrors). When a claim carries `contextual`, it is an object
    with reasoning and assumed_aws_context as {en, ja} strings and applicability_conditions and unverified_items as lists of {en, ja}
    strings. An empty list is type-correct (its weakness is the REVIEW finding AWS_RELEVANCE_WEAK). Omitting `contextual` altogether stays
    allowed (REVIEW only); `contextual: null` is not an omission and is refused."""
    out = []
    for c in rec.get("claims") or []:
        if not isinstance(c, dict) or "contextual" not in c:
            continue
        w, ctx = c.get("claim_id", "?"), c.get("contextual")
        if not isinstance(ctx, dict):
            out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual must be an object, got %s" % type(ctx).__name__))
            continue
        for k in CONTEXTUAL_TEXT_KEYS:
            if k not in ctx:
                out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual.%s is missing" % k))
            elif not _is_localized_text(ctx[k]):
                out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual.%s must be {en, ja} non-empty strings, got %s" % (k, _type_shape(ctx[k]))))
        for k in CONTEXTUAL_LIST_KEYS:
            v = ctx.get(k)
            if k not in ctx:
                out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual.%s is missing" % k))
            elif not isinstance(v, list):
                out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual.%s must be a list of {en, ja}, got %s" % (k, _type_shape(v))))
            else:
                for i, x in enumerate(v):
                    if not _is_localized_text(x):
                        out.append(_p11("MISSING_LANGUAGE_FIELD", w, "contextual.%s[%d] must be {en, ja} non-empty strings, got %s" % (k, i, _type_shape(x))))
    return out


def _type_shape(v):
    if isinstance(v, dict):
        return "object{%s}" % ", ".join("%s: %s" % (k, type(x).__name__) for k, x in sorted(v.items(), key=lambda kv: str(kv[0])))
    return "list" if isinstance(v, list) else type(v).__name__


def classification_findings(rec):
    """BLOCK: a classification outside the enum, DIRECT_IMPACT that is not a FACT, CONTEXTUAL_IMPACT that is not an INFERENCE, an unknown
    aws_impact_class. REVIEW: DIRECT impact whose text reads otherwise (adp.aws_impact, a keyword heuristic)."""
    from . import aws_impact as AI
    out = []
    for c in rec.get("claims") or []:
        w, cl = c.get("claim_id", "?"), c.get("classification")
        if cl is not None and cl not in _IMPACT_VALUES:
            out.append(_p11("INVALID_CLASSIFICATION", w, "classification %r is not one of %s" % (cl, ", ".join(_IMPACT_VALUES))))
        if cl == "DIRECT_IMPACT" and c.get("kind") != "FACT":
            out.append(_p11("INVALID_CLASSIFICATION", w, "DIRECT_IMPACT must be a FACT"))
        if cl == "CONTEXTUAL_IMPACT" and c.get("kind") != "INFERENCE":
            out.append(_p11("INVALID_CLASSIFICATION", w, "CONTEXTUAL_IMPACT must be an INFERENCE"))
        ac = c.get("aws_impact_class")
        if ac is not None and ac not in _AWS_CLASS_VALUES:
            out.append(_p11("INVALID_CLASSIFICATION", w, "aws_impact_class %r is not in the taxonomy" % (ac,)))
    for p in AI.record_problems(rec):
        out.append(_p11("AWS_IMPACT_CLASS_MISMATCH", p.split(":")[0], p))
    return out


def summary_reference_findings(rec):
    """BLOCK: a Quick Summary item that cites no claim, a claim id that does not exist, or a kind that differs from the cited claims."""
    by_id = {c.get("claim_id"): c for c in rec.get("claims") or []}
    out = []
    for i, q in enumerate(((rec.get("source_metadata") or {}).get("analysis") or {}).get("quick_summary") or []):
        w, ids = "quick_summary[%d]" % i, q.get("claim_ids") or []
        if not ids:
            out.append(_p11("SUMMARY_REFERENCE_MISMATCH", w, "cites no claim"))
        for cid in ids:
            if cid not in by_id:
                out.append(_p11("SUMMARY_REFERENCE_MISMATCH", w, "cites missing claim %s" % cid))
        kinds = {by_id[cid].get("kind") for cid in ids if cid in by_id}
        if kinds and q.get("kind") not in kinds:
            out.append(_p11("SUMMARY_REFERENCE_MISMATCH", w, "kind %s differs from the cited claims (%s)" % (q.get("kind"), ", ".join(sorted(map(str, kinds))))))
    return out


def package_approved_source_ids(package_id, registry=None, now=None):
    """Source ids a record of `package_id` may cite: listed in packages/<id>/package.json source_ids and allowed by the Collection-first
    PUBLISH decision (registered, enabled, eligible, in scope, no known prohibition). Unknown, disabled or excluded sources are not
    in the set, so source_use_findings reports them. A formal permission is not a condition (Collection-first). Empty for an unknown package."""
    from . import permission_gate as PG
    from .util import REPO_ROOT, read_json
    try:
        ids = read_json(REPO_ROOT / "packages" / package_id / "package.json").get("source_ids") or []
    except (OSError, ValueError, TypeError):
        return set()
    return {sid for sid in ids if PG.publish_allowed(sid, registry, now).allowed}


def source_use_findings(rec, approved_source_ids, allowed_paths=None):
    """BLOCK: an evidence reference or source reference from a source that is not approved (UNAPPROVED_SOURCE_USE), or a path outside the
    package allowlist (SOURCE_SCOPE_VIOLATION). approved_source_ids: ids whose automation and publication permission are GRANTED in
    sources.json (the caller decides; this function enables nothing). allowed_paths: optional predicate on a repository path."""
    out = []
    for e in rec.get("evidence_references") or []:
        sid = e.get("source_id")
        if sid and sid not in approved_source_ids:
            out.append(_p11("UNAPPROVED_SOURCE_USE", e.get("ref_id", "?"), "evidence from source %s, which is not approved" % sid))
        if allowed_paths is not None and e.get("path") and not allowed_paths(e["path"]):
            out.append(_p11("SOURCE_SCOPE_VIOLATION", e.get("ref_id", "?"), "path %s is outside the allowlist" % e["path"]))
    for s in rec.get("source_references") or []:
        if s.get("source_id") and s["source_id"] not in approved_source_ids:
            out.append(_p11("UNAPPROVED_SOURCE_USE", s["source_id"], "source reference to an unapproved source"))
    return out


def evidence_mutation_findings(base_rec, new_rec):
    """BLOCK: a candidate changes, or drops, an evidence reference that the approved base record already has. Added references are allowed."""
    new = {e.get("ref_id"): e for e in new_rec.get("evidence_references") or []}
    out = []
    for b in base_rec.get("evidence_references") or []:
        n = new.get(b.get("ref_id"))
        if n is None:
            out.append(_p11("EVIDENCE_MUTATED", b.get("ref_id", "?"), "an approved evidence reference was removed"))
            continue
        changed = [f for f in EVIDENCE_IMMUTABLE_FIELDS if b.get(f) != n.get(f)]
        if changed:
            out.append(_p11("EVIDENCE_MUTATED", b.get("ref_id", "?"), "approved evidence changed: %s" % ", ".join(changed)))
    return out


def phase11_findings(rec, approved_source_ids=None, allowed_paths=None, base_rec=None):
    """All Phase 1.1 deterministic findings for a record. Source checks run only when approved_source_ids is given, the mutation check
    only when a base record is given. Command, number and exit code parity and evidence reference validity stay with content_findings
    (ENJA_CODE_TOKEN_SWAP, ENJA_SEMANTIC_CANDIDATE, EVIDENCE_REF_INVALID, QUOTE_MISMATCH)."""
    out = language_field_findings(rec) + classification_findings(rec) + summary_reference_findings(rec)
    if approved_source_ids is not None:
        out += source_use_findings(rec, approved_source_ids, allowed_paths)
    if base_rec is not None:
        out += evidence_mutation_findings(base_rec, rec)
    return out
