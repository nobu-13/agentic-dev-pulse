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
            c = it.get("contextual") or {}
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
