"""Mechanical quality checks for agentic analysis (prompt v3). Pure functions, no network, no model.

These checks catch what a program can decide: a missing pin, a hash that does not match, an UNKNOWN without a valid reason,
a CHANGELOG bullet nobody mapped, an AWS claim without an AWS term in the cited text. They do NOT show that an analysis is
correct, complete or useful. Items that need meaning (does the claim match the condition in its source, was an important
change missed, is a DIRECT_IMPACT really about AWS, do ja and en say the same thing) are listed in
docs/ops/agentic-analysis-instructions.md under "Semantic checklist" and stay with the analyzing agent, a human, or an
optional reviewer. A passing check is never a quality guarantee.
"""
import re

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
    return out


def coverage_record_problems(rec):
    cc = (rec.get("source_metadata") or {}).get("change_coverage")
    if not isinstance(cc, dict):
        return ["strict record has no change_coverage"]
    if cc.get("unmapped_units"):
        return ["%d CHANGELOG unit(s) are not mapped to a claim, MINOR or NOT_ANALYZED" % len(cc["unmapped_units"])]
    return []
