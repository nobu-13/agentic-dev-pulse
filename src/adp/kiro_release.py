"""Phase 2 WP7.2 Track E: evidence bound release_status for the Kiro pipeline (synthetic only, no network).

The AI-DLC Quality Gate (gate.py) needs `release_status` to be something other than `unknown` (check review.unknown_status, REVIEW).
It cannot know the status: only the source can. This module is the one place where the Kiro pipeline decides it, and it decides only
from an explicit statement in the source text. Nothing is inferred (no "GA because the version is 1.x", no "stable because nothing says
preview"), and no fixed value is set so that the gate passes. Without a usable statement the status is `unknown` and the gate says REVIEW.

Statement grammar (one label form, case insensitive, in the plain text of a record member):

    Release status: <label> [(product: <product>; version: <version>)]

label     stable | general availability | generally available | ga          -> stable
          preview | public preview | beta | prerelease | pre-release         -> prerelease
          draft                                                             -> draft
          any other label                                                   -> unknown, RELEASE_STATUS_INVALID
The optional qualifier narrows the statement to a product and/or a version. A qualifier that names another product or version than the
record's own means the statement does not apply here: unknown, RELEASE_STATUS_SCOPE_MISMATCH. Two members of one record that state
different statuses are a contradiction: unknown, RELEASE_STATUS_CONTRADICTION, and the pipeline turns it into a BLOCK (`overlay_gate`).

What is gate required and what is known when:
    gate required           release_status in {stable, prerelease, draft} for PASS (unknown is REVIEW), schema enum membership
    known at collection     the statement text, its anchor (source URL + sha256 of the sentence), the record's product and version,
                            the retrieval time of the page that carried it (confirmed_at)
    needs a human           anything the source does not state
The `Release status:` sentence is one synthetic fixture format only. It is not the official format of any real source (real source
rules are WP8 work after H-1 approval). Availability markers in other sentences are checked against the decided status (`_conflicts`):
a release scoped preview, GA or retired marker that contradicts the statement is RELEASE_STATUS_CONTRADICTION (BLOCK); a marker whose
subject is unclear, deprecated vs retired, and a limit (region, plan, version) vs a claim for all are RELEASE_STATUS_AMBIGUOUS (REVIEW).
A marker about a feature, another version or another Kiro product is not about this record. A marker alone never decides a status.
A decided status carries `basis` {source_id, anchor, statement, statement_sha256, product, version, scope, confirmed_at}. `verify_basis`
checks that a record's status and basis still agree with the text, so evidence that was swapped after the fact is refused.
"""
import re

from . import kiro_feed as KF
from .util import sha256_text

STATUSES = ("stable", "prerelease", "draft", "unknown")
LABELS = {"stable": "stable", "general availability": "stable", "generally available": "stable", "ga": "stable",
          "preview": "prerelease", "public preview": "prerelease", "beta": "prerelease", "prerelease": "prerelease",
          "pre-release": "prerelease", "draft": "draft"}
AMBIGUOUS = "RELEASE_STATUS_AMBIGUOUS"
CONTRADICTION, INVALID, SCOPE_MISMATCH, NO_STATEMENT, NO_ANCHOR_CONTEXT = (
    "RELEASE_STATUS_CONTRADICTION", "RELEASE_STATUS_INVALID", "RELEASE_STATUS_SCOPE_MISMATCH", "RELEASE_STATUS_NOT_STATED",
    "RELEASE_STATUS_CONTEXT_MISSING")
GATE_CHECK_CONTRADICTION = "release_status.contradiction"

_STATEMENT = re.compile(r"release status:\s*([a-z][a-z -]*?)\s*(?:\(([^)]*)\))?\s*(?:\.|$)", re.I)
_QUALIFIER = re.compile(r"\s*(product|version)\s*:\s*([^;]+?)\s*(?:;|$)", re.I)


def _statements(text):
    """[(sentence, label, {product, version})] for every release status sentence of `text` (plain text)."""
    out = []
    for m in _STATEMENT.finditer(text or ""):
        q = {k.lower(): v.strip() for k, v in _QUALIFIER.findall(m.group(2) or "")}
        out.append((m.group(0).strip(), m.group(1).strip().lower(), q))
    return out


def scoped_statements(text):
    """Release status sentences of `text` that name a version in their qualifier (the only ones a separate evidence file may carry:
    a sentence without a version would apply to every record). Sentences in text order."""
    return [sentence for sentence, label, q in _statements(text) if "version" in q]


def sentences_for(text, product, version):
    """Release status sentences of an evidence file that name exactly this product (when stated) and this version (normalized form,
    for example `1.0.0` for the tag v1.0.0). Other sentences of the file are not evidence for this record."""
    return [sentence for sentence, label, q in _statements(text)
            if q.get("version") == str(version) and q.get("product", str(product)).lower() == str(product).lower()]


_SPLIT = re.compile(r"(?<=[.!?])\s+")
_PRE = re.compile(r"\b(preview|beta|pre-?release|not (?:yet )?(?:generally available|ga))\b", re.I)
_PRE_OVER = re.compile(r"\b(no longer|graduat\w*|exit\w*|out of|left|leaves|moved? (?:from|out of))\b", re.I)
_GA = re.compile(r"\b(generally available|general availability|ga)\b", re.I)
_RETIRED = re.compile(r"\b(?:has been|was|is|been|now) (?:retired|removed|discontinued|shut down)\b|\bend of life\b", re.I)
_DEPRECATED = re.compile(r"\bdeprecat\w*", re.I)
_FEATURE = re.compile(r"\b(features?|capabilit\w+|functionality|options?|settings?|commands?|tools?|integrations?|modes?|templates?)\b", re.I)
_GENERIC = re.compile(r"^\s*(?:(?:the|this|that)\s+(?:new\s+)?(?:features?|capabilit\w+|functionality|options?|settings?|commands?|tools?|integrations?|modes?|templates?)"
                      r"|it|this|that)\b", re.I)
_RELEASE = re.compile(r"\b(this|the) (?:release|version|product|build)\b", re.I)
_VERSION = re.compile(r"\b\d+\.\d+\.\d+\b")
_KIRO_PRODUCT = re.compile(r"\bkiro\s+(ide|cli|web|desktop|cloud|autonomous|powers)\b", re.I)
_ALL = {"region": re.compile(r"\b(all|every) regions?\b|\bworldwide\b|\bglobally\b", re.I),
        "plan": re.compile(r"\b(all|every) (?:users|plans|tiers)\b|\bincluding (?:the )?free (?:plan|tier)\b", re.I),
        "version": re.compile(r"\b(all|any|every) versions?\b", re.I)}
_LIMITED = {"region": re.compile(r"\b(only|limited to|restricted to)\b[^.]*\b(regions?|us-[a-z]+-\d|eu-[a-z]+-\d|europe|asia|north america|japan)\b", re.I),
            "plan": re.compile(r"\b(requires?|only (?:for|on|in)|limited to)\b[^.]*\b(paid|pro|enterprise|team|business)\b[^.]*\b(plans?|tiers?|subscriptions?)\b|\bpaid plans?\b", re.I),
            "version": re.compile(r"\b(requires?|only (?:in|from|on)|since|starting (?:with|from))\s+(?:version|v)\s*\d", re.I)}


def _sentences(members, product, version):
    """[(source_id, sentence)] of the non statement sentences that can apply to this record (a sentence that names another version or
    another Kiro product is about something else)."""
    out = []
    for m in members:
        for part in _SPLIT.split(KF.plain_text(m.text) or ""):
            part = part.strip()
            if not part or part.lower().startswith("release status:"):
                continue
            if any(v != str(version) for v in _VERSION.findall(part)):
                continue
            if any(k.lower() != str(product).lower() for k in _KIRO_PRODUCT.findall(part)):
                continue
            out.append((m.source_id, part))
    return out


_PRODUCT_SUBJECT = re.compile(
    r"^\W*(?:the\s+)?kiro\s+(\w+)\s+(?:is|are|was|were|remains?|stays?|becomes?)\s+(?:(?:still|now|currently|officially|not|yet|no\s+longer)\s+)*"
    r"(?:in|a|an|generally|general|available|released|beta|preview|public|pre-?release|ga)\b", re.I)


def _product_subject(sentence, product):
    """True when the sentence names this record's own Kiro product (`Kiro IDE`) directly as its grammatical subject ("Kiro IDE is in preview
    mode."). A product name followed by a noun ("Kiro IDE spec editor ...") or a bare "Kiro" is not such a subject. The name alone decides
    nothing about the feature: it only says the sentence speaks about this product, i.e. the record's release."""
    m = _PRODUCT_SUBJECT.match(sentence)
    return bool(m) and m.group(1).lower() == str(product).lower()


def _subject(sentence, product, version):
    """feature | release | unclear: what a preview or GA marker is about. A sentence whose subject is only "the feature", "this feature"
    or "it" names nothing: the reader cannot tell whether it is the release, so it is unclear (REVIEW), not a named other feature."""
    if _product_subject(sentence, product):
        return "release"  # the product itself is the subject, whatever feature noun the predicate carries ("... in preview mode")
    if _GENERIC.search(sentence) and not _RELEASE.search(sentence):
        return "unclear"
    if _RELEASE.search(sentence) or (version and str(version) in sentence):
        return "release"  # naming the release or its version wins over a feature noun ("this release is in preview mode")
    if _FEATURE.search(sentence):
        return "feature"
    return "unclear"


def _conflicts(members, product, version, status):
    """(code, detail) when other sentences of the texts conflict with the decided `status` (or with each other), else None."""
    pre = {"release": set(), "unclear": set()}
    ga = {"release": set(), "unclear": set()}
    retired, deprecated, limited, universal = set(), set(), {}, {}
    for sid, s in _sentences(members, product, version):
        sub = _subject(s, product, version)
        if sub != "feature":
            if _PRE.search(s) and not _PRE_OVER.search(s):
                pre[sub].add(sid)
            elif _GA.search(s) or (_PRE.search(s) and _PRE_OVER.search(s)):
                ga[sub].add(sid)
            if _RETIRED.search(s):
                retired.add(sid)
            elif _DEPRECATED.search(s):
                deprecated.add(sid)
        for k in _ALL:
            if _ALL[k].search(s):
                universal.setdefault(k, set()).add(sid)
            elif _LIMITED[k].search(s):
                limited.setdefault(k, set()).add(sid)
    names = lambda *sets: ",".join(sorted(set().union(*sets)))[:150]
    if pre["release"] and ga["release"]:
        return CONTRADICTION, "preview and GA markers: " + names(pre["release"], ga["release"])
    if status == "stable" and pre["release"]:
        return CONTRADICTION, "stable statement vs preview marker in " + names(pre["release"])
    if status in ("prerelease", "draft") and ga["release"]:
        return CONTRADICTION, "%s statement vs GA marker in %s" % (status, names(ga["release"]))
    if status in ("stable", "prerelease") and retired:
        return CONTRADICTION, "%s statement vs retired marker in %s" % (status, names(retired))
    if status == "stable" and pre["unclear"]:
        return AMBIGUOUS, "preview marker with unclear subject in " + names(pre["unclear"])
    if status in ("prerelease", "draft") and ga["unclear"]:
        return AMBIGUOUS, "GA marker with unclear subject in " + names(ga["unclear"])
    if retired and deprecated:
        return AMBIGUOUS, "deprecated vs retired in " + names(retired, deprecated)
    for k in sorted(universal):
        if k in limited:
            return AMBIGUOUS, "%s limited vs for all in %s" % (k, names(limited[k], universal[k]))
    return None


def _unknown(code, detail=""):
    return {"release_status": "unknown", "basis": None, "code": code, "detail": detail}


def derive(members, product, version, confirmed_at_by_source):
    """Decide the release_status of one record from its member texts. members: objects with source_id, url, text.
    confirmed_at_by_source: {source_id: retrieval timestamp}. Returns {release_status, basis, code, detail}; basis is None unless the
    status was decided from an explicit statement."""
    found = []  # (member, sentence, status, qualifiers)
    for m in members:
        for sentence, label, q in _statements(KF.plain_text(m.text)):
            if label not in LABELS:
                return _unknown(INVALID, "label %r in %s" % (label[:40], m.source_id))
            found.append((m, sentence, LABELS[label], q))
    if not found:
        c = _conflicts(members, product, version, "unknown")
        return _unknown(*c) if c and c[0] == CONTRADICTION else _unknown(NO_STATEMENT)
    if len({f[2] for f in found}) > 1:
        return _unknown(CONTRADICTION, ", ".join(sorted("%s=%s" % (f[0].source_id, f[2]) for f in found))[:200])
    applicable = []
    for m, sentence, status, q in found:
        if ("product" in q and q["product"].lower() != str(product).lower()) or ("version" in q and q["version"] != str(version)):
            continue
        applicable.append((m, sentence, status, q))
    if not applicable:
        return _unknown(SCOPE_MISMATCH, "the statement names another product or version")
    if not product or not version:
        return _unknown(NO_ANCHOR_CONTEXT, "product or version of the record is unknown")
    c = _conflicts(members, product, version, applicable[0][2])
    if c:
        return _unknown(*c)
    m, sentence, status, q = sorted(applicable, key=lambda f: (f[0].source_id, f[0].url))[0]
    at = confirmed_at_by_source.get(m.source_id)
    if not at:
        return _unknown(NO_ANCHOR_CONTEXT, "no retrieval time for " + m.source_id)
    scope = "; ".join("%s=%s" % (k, q[k]) for k in sorted(q)) or "record"
    basis = {"source_id": m.source_id, "anchor": m.url, "statement": sentence, "statement_sha256": sha256_text(sentence),
             "product": product, "version": version, "scope": scope, "confirmed_at": at}
    return {"release_status": status, "basis": basis, "code": None, "detail": ""}


def verify_basis(release_status, basis, members, product, version):
    """Problems of a record's (release_status, basis) pair against the member texts (empty list = consistent).
    unknown needs no basis; any other status needs a basis whose statement is still in the text of the named source and whose hash,
    product and version match the record."""
    if release_status not in STATUSES:
        return ["RELEASE_STATUS_INVALID"]
    if release_status == "unknown":
        return [] if basis is None else ["RELEASE_STATUS_BASIS_UNEXPECTED"]
    need = {"source_id", "anchor", "statement", "statement_sha256", "product", "version", "scope", "confirmed_at"}
    if not isinstance(basis, dict) or set(basis) != need or not all(isinstance(basis[k], str) and basis[k] for k in need):
        return ["RELEASE_STATUS_BASIS_MISSING"]
    errs = []
    if sha256_text(basis["statement"]) != basis["statement_sha256"]:
        errs.append("RELEASE_STATUS_BASIS_HASH")
    if basis["product"] != product or basis["version"] != version:
        errs.append("RELEASE_STATUS_BASIS_TARGET")
    texts = [KF.plain_text(m.text) for m in members if m.source_id == basis["source_id"] and m.url == basis["anchor"]]
    got = {(sentence, LABELS.get(label)) for t in texts for sentence, label, _ in _statements(t)}
    if (basis["statement"], release_status) not in got:
        errs.append("RELEASE_STATUS_BASIS_NOT_IN_SOURCE")
    if _conflicts(members, product, version, release_status):
        errs.append("RELEASE_STATUS_BASIS_CONFLICT")
    return errs


def overlay_gate(result, contradictions):
    """Gate result with one BLOCK check per record whose sources contradict each other on release_status. The AI-DLC gate cannot see
    this (the record only says unknown), so the Kiro pipeline adds it after the gate ran. Returns `result` itself when there is none.
    A PARTIAL_SCOPE_DECLARED waiver does not apply: the check is added after the waivers and is not waivable."""
    if not contradictions:
        return result
    out = dict(result)
    checks = [dict(c) for c in result.get("checks", [])]
    for uid, detail in sorted(contradictions.items()):
        checks.append({"id": GATE_CHECK_CONTRADICTION, "severity": "BLOCK", "result": "FAILED", "update_id": uid, "detail": detail[:200]})
    out["checks"] = checks
    out["verdict"] = "BLOCK"
    out["reason_codes"] = sorted(set(result.get("reason_codes", [])) | {GATE_CHECK_CONTRADICTION})
    return out
