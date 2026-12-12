"""AWS impact taxonomy and a deterministic consistency check (Phase 1.1 WP4).

The legacy `classification` field has three values (DIRECT_IMPACT, CONTEXTUAL_IMPACT, UNKNOWN). The audit found DIRECT impact badges that the claim
text contradicts (v0.1.7, v0.1.8, v2.11.4, JA-245): the claims were about the upstream repository's own CodeBuild workflow, or named an AWS service
only. This module adds six classes (schemas/aws-impact-taxonomy.schema.json), a backward compatible mapping and a rule:

    A service name alone never sets DIRECT_USER_AWS_IMPACT.

`suggest_class` is a keyword heuristic over the claim text and the cited quotes. It can contradict a declared class and ask for review. It does
NOT prove that a class is right, and a pass is not a semantic check. The semantic review stays with the reviewer
(docs/ops/agentic-analysis-instructions.md, semantic review checklist). Nothing here changes a stored record.
"""
import re

from . import quality as Q

DIRECT, PRODUCT, UPSTREAM, CONTEXT, NOT_STATED, UNDETERMINED = (
    "DIRECT_USER_AWS_IMPACT", "PRODUCT_AWS_DEPENDENCY", "UPSTREAM_REPO_CI_CD", "AWS_DEVELOPER_CONTEXT", "NOT_STATED", "UNDETERMINED")
CLASSES = (DIRECT, PRODUCT, UPSTREAM, CONTEXT, NOT_STATED, UNDETERMINED)

# Legacy value to taxonomy class. DIRECT_IMPACT maps to DIRECT_USER_AWS_IMPACT only as a CLAIM to be checked (see check_claim).
LEGACY_MAP = {"DIRECT_IMPACT": DIRECT, "CONTEXTUAL_IMPACT": CONTEXT, "UNKNOWN": UNDETERMINED, None: NOT_STATED}

_UPSTREAM = re.compile(r"(this repository'?s|repository'?s own|\bits own (ci|workflow)|\bforks? skip|release PR|upstream repository|"
                       r"(codebuild|github actions?|ci) (workflow|action|evaluation|job) (of|for|in) (this|the) repo)", re.I)
_NEGATED = re.compile(r"(states? no (effect|impact)|does not (say|state|describe|mention)[^.]{0,80}(affect|impact|environment|aws))", re.I)
_EFFECT = re.compile(r"\b(deploy\w*|provision\w*|applies|apply|identity|credentials?|profile|stack|IAM|permissions?)\b", re.I)
_PRODUCT = re.compile(r"\b(provider|model access|model IDs?|model pins?|provider choice|selected|selects?)\b", re.I)


# The CDK name alone does not say which account, service or effect is meant. It never sets DIRECT impact by itself.
GENERIC_TOOL_TERMS = frozenset({"CDK"})


def legacy_to_class(classification):
    return LEGACY_MAP.get(classification, UNDETERMINED)


def declared_class(claim):
    """The taxonomy class a claim declares: aws_impact_class when present, else the mapped legacy classification."""
    return claim.get("aws_impact_class") or legacy_to_class(claim.get("classification"))


def _cited(claim, refs):
    return [refs.get(r) or {} for r in claim.get("evidence_refs") or []]


def suggest_class(claim, refs):
    """(class, reasons) from the English claim text and the cited quotes. Order matters: upstream CI/CD and negation are tested before DIRECT."""
    text = ((claim.get("text") or {}).get("en")) or ""
    cited = _cited(claim, refs)
    text_terms = [t for t in Q.aws_terms(text) if t not in GENERIC_TOOL_TERMS]
    ev_terms = sorted({t for e in cited for t in (Q.aws_terms(e.get("excerpt")) + list(e.get("aws_terms") or []))})
    if not text_terms and not ev_terms and not any(Q.aws_path(e.get("path")) for e in cited):
        return NOT_STATED, ["no AWS term in the claim text or the cited quotes"]
    if _UPSTREAM.search(text):
        return UPSTREAM, ["the text is about the upstream repository's own CI/CD or build workflow"]
    if _NEGATED.search(text):
        return CONTEXT if text_terms else NOT_STATED, ["the text itself says the source states no effect or does not describe it"]
    if not text_terms:
        return CONTEXT, ["AWS terms are only in the cited quotes (%s), the claim text names none" % ", ".join(ev_terms)]
    if _EFFECT.search(text):
        return DIRECT, ["AWS term %s and an effect on identity, profile, credentials or deployment in the text" % ", ".join(text_terms)]
    if _PRODUCT.search(text):
        return PRODUCT, ["AWS term %s as a provider or model dependency, with no stated effect on the user's AWS resources" % ", ".join(text_terms)]
    return CONTEXT, ["AWS term %s without a stated effect on the user's AWS resources" % ", ".join(text_terms)]


def check_claim(claim, refs):
    """None when consistent, else a problem string. Only a DIRECT declaration is checked: the rule is that a service name alone is not enough."""
    if declared_class(claim) != DIRECT:
        return None
    got, why = suggest_class(claim, refs)
    if got == DIRECT:
        return None
    return "%s: declared DIRECT impact but the text reads as %s (%s)" % (claim.get("claim_id"), got, why[0])


def record_problems(rec):
    refs = {e["ref_id"]: e for e in rec.get("evidence_references") or [] if e.get("ref_id")}
    out = []
    for c in rec.get("claims") or []:
        p = check_claim(c, refs)
        if p:
            out.append(p)
    return out
