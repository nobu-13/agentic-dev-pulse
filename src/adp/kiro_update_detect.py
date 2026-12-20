"""Phase 2 WP7.2 completion (FEAT-004, Track C): per source change detection for one record seen in several sources.

Before this module a record's change was decided from ONE hash, the content hash of the first member that has a body (usually the
Atom entry). A substantive change that only the RSS summary or the HTML body showed was ignored and the run said NO_UPDATES.

`observe` records, per record, the normalized content hash of every member source, the analytic metadata of every member, the
evidence digest, the evidence scope digest and the hash of the analysis input (the exact texts the analysis agents would read).
`detect` compares an observation with the one committed by the last COMPLETE run and returns change classes and one action:

| class | meaning | action |
|---|---|---|
| CONTENT_CHANGED | a member's normalized title/text hash changed (any source, not only the Atom body) | REANALYZE |
| METADATA_CHANGED_ANALYTIC | version, published date, product classification, labels, url, availability product or evidence scope changed | REANALYZE |
| METADATA_CHANGED_NONANALYTIC | guid, fetched time, ETag, Last-Modified or a raw page byte change with equal entries | none |
| SOURCE_ADDED / SOURCE_REMOVED | the set of member sources changed | REANALYZE (the analysis input changed) |
| EVIDENCE_CHANGED | the release status evidence (code, status, basis) changed | REANALYZE |
| SOURCES_CONFLICT | members disagree on specifics (versions, regions, numbers) each has something the other lacks | REVIEW |
| UNDECIDABLE | the analysis input changed and no class above explains it | REVIEW |

FETCH_FAILED and INCOMPLETE_COLLECTION are run level classes, not record level: they come from the stop code of the run (`stop_class`).
Such a run stops before step 11 and never reaches this comparison, so a failed fetch is never read as SOURCE_REMOVED.

REVIEW means: stop before the Agents (0 Agent runs) and let a human decide. Nothing here picks one of two contradicting sources
as correct. The conflict test is a HEURISTIC (INFERENCE): it compares only the specifics `kiro_analysis` already extracts (versions,
regions, performance numbers). A summary that merely says less than the body is not a conflict; two texts that each carry a
specific the other lacks are. Contradictions in plain prose (negation, wording) are not detected (UNKNOWN limit, a human reads them).

An observation holds hashes and short metadata only, never source text. A legacy state with no observation gets a baseline recorded
at the next COMPLETE run (`BASELINE_RECORDED`): no change class can be derived for it, and the old single hash decision still applies.
"""
from . import kiro_analysis as KA
from . import kiro_feed as KF
from .util import canonical_json, sha256_text

SCHEMA = "adp-kiro-observation/v1"
CONTENT_CHANGED, META_ANALYTIC, META_NONANALYTIC = "CONTENT_CHANGED", "METADATA_CHANGED_ANALYTIC", "METADATA_CHANGED_NONANALYTIC"
SOURCE_ADDED, SOURCE_REMOVED, EVIDENCE_CHANGED = "SOURCE_ADDED", "SOURCE_REMOVED", "EVIDENCE_CHANGED"
FETCH_FAILED, INCOMPLETE_COLLECTION = "FETCH_FAILED", "INCOMPLETE_COLLECTION"
SOURCES_CONFLICT, UNDECIDABLE, BASELINE = "SOURCES_CONFLICT", "UNDECIDABLE", "BASELINE_RECORDED"
NONE, REANALYZE, REVIEW = "NONE", "REANALYZE", "REVIEW"
ANALYTIC_FIELDS = ("version", "date", "product", "products", "labels", "url", "anchor")  # what a member says that the analysis can use
NONANALYTIC_FIELDS = ("guid",)
REANALYZE_CLASSES = (CONTENT_CHANGED, META_ANALYTIC, SOURCE_ADDED, SOURCE_REMOVED, EVIDENCE_CHANGED)


def _key(m):
    return "%s|%s" % (m.source_id, m.kind)


def _h(obj):
    return sha256_text(canonical_json(obj))


def _member(m):
    meta = {"version": m.version, "date": m.date, "product": m.product, "products": list(m.products), "labels": list(m.labels),
            "url": m.url, "anchor": m.anchor}
    return {"content_sha256": m.content_sha256, "has_body": bool(m.has_body), "analytic": meta, "analytic_sha256": _h(meta),
            "nonanalytic_sha256": _h({"guid": m.guid})}


def observe(rec, input_sources, availability_product, scope_sha256, evidence):
    """Observation of one record. `input_sources` is the list the analysis input is built from (see kiro_dryrun._bundle_sources),
    `evidence` a small JSON-able dict (release status code, status and basis)."""
    members = {_key(m): _member(m) for m in rec.members}
    analytic_extra = {"availability_product": availability_product, "scope_sha256": scope_sha256}
    return {"schema_version": SCHEMA, "members": dict(sorted(members.items())),
            "analytic_extra": analytic_extra, "analytic_extra_sha256": _h(analytic_extra),
            "input_sha256": _h({"sources": input_sources, "product": availability_product}),
            "evidence": evidence, "evidence_sha256": _h(evidence), "scope_sha256": scope_sha256,
            "conflict": conflicts(rec.members)}


def revision_hash(obs):
    """Record revision hash: everything that can change the analysis (per source content and analytic metadata, analytic extras,
    evidence, analysis input) and nothing that cannot (guid, fetched time, validators). REANALYZE implies a different revision hash."""
    return _h({"members": {k: [v["content_sha256"], v["analytic_sha256"]] for k, v in obs["members"].items()},
               "extra": obs["analytic_extra_sha256"], "evidence": obs["evidence_sha256"], "input": obs["input_sha256"]})


def conflicts(members):
    """Sorted list of 'a|kind vs b|kind' pairs whose texts differ and each carry a specific the other lacks."""
    texts = [(_key(m), KF.plain_text(m.text)) for m in members]
    out = []
    for i, (ka, ta) in enumerate(texts):
        for kb, tb in texts[i + 1:]:
            if ta == tb:
                continue
            sa, sb = KA._specifics(ta), KA._specifics(tb)
            if sa - sb and sb - sa:
                out.append("%s vs %s" % (ka, kb))
    return sorted(set(out))


def detect(prev, cur):
    """Compare two observations (prev: committed observation or None). Returns
    {classes, sources, action, reason, input_sha256, per_source}. `sources` lists the member keys behind each class."""
    per_source = {k: v["content_sha256"] for k, v in cur["members"].items()}
    out = {"classes": [], "sources": {}, "action": NONE, "reason": "", "input_sha256": cur["input_sha256"], "per_source": per_source}

    def add(cls, keys=()):
        if cls not in out["classes"]:
            out["classes"].append(cls)
        out["sources"].setdefault(cls, [])
        out["sources"][cls] = sorted(set(out["sources"][cls]) | set(keys))

    if cur["conflict"]:
        add(SOURCES_CONFLICT, cur["conflict"])
    if prev is None:
        if not cur["conflict"]:
            out["classes"].append(BASELINE)
        out["action"] = REVIEW if cur["conflict"] else NONE
        out["reason"] = "sources conflict" if cur["conflict"] else "no previous observation"
        return out
    pm, cm = prev["members"], cur["members"]
    if set(cm) - set(pm):
        add(SOURCE_ADDED, set(cm) - set(pm))
    if set(pm) - set(cm):
        add(SOURCE_REMOVED, set(pm) - set(cm))
    for k in sorted(set(pm) & set(cm)):
        if pm[k]["content_sha256"] != cm[k]["content_sha256"]:
            add(CONTENT_CHANGED, [k])
        if pm[k]["analytic_sha256"] != cm[k]["analytic_sha256"]:
            add(META_ANALYTIC, [k])
        if pm[k]["nonanalytic_sha256"] != cm[k]["nonanalytic_sha256"]:
            add(META_NONANALYTIC, [k])
    if prev["analytic_extra_sha256"] != cur["analytic_extra_sha256"]:
        add(META_ANALYTIC, ["record"])
    if prev["evidence_sha256"] != cur["evidence_sha256"]:
        add(EVIDENCE_CHANGED, ["record"])
    explained = any(c in out["classes"] for c in REANALYZE_CLASSES)
    if prev["input_sha256"] != cur["input_sha256"] and not explained:
        add(UNDECIDABLE, ["record"])
    if SOURCES_CONFLICT in out["classes"] or UNDECIDABLE in out["classes"]:
        out["action"] = REVIEW
        out["reason"] = "sources conflict" if SOURCES_CONFLICT in out["classes"] else "the analysis input changed without an identified cause"
    elif explained:
        out["action"] = REANALYZE
        out["reason"] = ", ".join(c for c in out["classes"] if c in REANALYZE_CLASSES)
    return out


_FETCH_STOPS = ("HTTP_", "TRANSPORT_ERROR", "TIMEOUT", "PARSE_ERROR", "STATE_BODY_", "TRANSPORT_FIXTURE_INVALID")
_INCOMPLETE_STOPS = ("BATCH_LIMIT", "REQUEST_LIMIT_", "ANALYSIS_BUDGET_EXCEEDED", "SESSION_LIMIT_EXCEEDED", "PAGE_LIMIT", "NOT_EXHAUSTIVE")


def stop_class(step, code, state_status=""):
    """Run level class of a stop: FETCH_FAILED (a request or parse failed), INCOMPLETE_COLLECTION (a budget ended the read before it was
    exhaustive) or None. Only collection steps (2 to 4) are classified."""
    if step not in (2, 3, 4):
        return None
    if state_status == "BUDGET_EXHAUSTED" or code.startswith(_INCOMPLETE_STOPS):
        return INCOMPLETE_COLLECTION
    if code.startswith(_FETCH_STOPS) or state_status in ("INTERRUPTED", "BLOCKED_ACCESS"):
        return FETCH_FAILED
    return None


def page_class(change):
    """Class of one raw page pin comparison (kiro_pinning.compare result). A page whose bytes changed says nothing about the entries
    by itself: only the entry level comparison (`detect`) decides on content."""
    if change == "VALIDATORS_CHANGED_CONTENT_SAME":
        return META_NONANALYTIC
    return None
