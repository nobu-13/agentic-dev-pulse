"""Change detection and plan.json (adp-plan/v1)."""
import re

from . import identity as ID
from . import limits as LIM
from . import schema
from .util import branch_name, iso

DECISIONS = ("NEW", "CONTENT_UPDATE", "UNCHANGED", "PENDING", "EXCLUDED")
# Prerelease policy per package (packages/<id>/package.json). UNDECIDED keeps prereleases PENDING for a human.
# EXCLUDE_MVP records the decision "prereleases are not part of MVP public output" (AI-DLC, requirements H-3 default).
# INCLUDE_LABELED (opt-in per package): stable is normal; preview/beta/rc/alpha are eligible when the CHANGELOG names the version (a concrete
# technical change); insider/nightly builds are not individually articled; a prerelease is always labelled in its article.
PRERELEASE_POLICIES = ("UNDECIDED", "EXCLUDE_MVP", "INCLUDE_LABELED")

# Package-scoped candidate rules (packages/<id>/package.json "candidate_rules"). Without them (AI-DLC) nothing below applies
# and the update_id order stays as it was.
_LABELS = (("insider", re.compile(r"[-.](insider|nightly|canary|dev)\b", re.I)), ("rc", re.compile(r"[-.]rc\b|\drc\d", re.I)),
           ("beta", re.compile(r"[-.]beta\b|\db\d+$", re.I)), ("preview", re.compile(r"[-.]preview\b", re.I)),
           ("alpha", re.compile(r"[-.]alpha\b|\da\d+$", re.I)))
LABEL_RANK = {"rc": 1, "beta": 2, "preview": 3, "alpha": 4, "other": 5}
_VERSION_RE = re.compile(r"(\d+(?:\.\d+)*)")


def prerelease_label(version):
    """insider | rc | beta | preview | alpha | other, from the version or tag name (INFERENCE from the name)."""
    for label, rx in _LABELS:
        if rx.search(version or ""):
            return label
    return "other"


def _version_key(version):
    m = _VERSION_RE.search(version or "")
    return tuple(int(x) for x in m.group(1).split(".")) if m else ()


def _in_changelog(version, text):
    v = re.escape((version or "").lstrip("vV"))
    return bool(v) and re.search(r"(?<![0-9A-Za-z.])[vV]?%s(?![0-9A-Za-z]|\.\d)" % v, text or "") is not None


def _has_changelog_section(version, text):
    """True when the CHANGELOG has a heading section for `version` (same heading shape as agentic._section)."""
    v = re.escape((version or "").lstrip("vV"))
    return bool(v) and re.search(r"(?m)^##\s+\[?[vV]?%s\]?(\s|$)" % v, text or "") is not None


# Evidence sources a package may require for a stable candidate (candidate_rules "stable_evidence"). Absent means no requirement.
STABLE_EVIDENCE = ("CHANGELOG_SECTION",)


# Candidate kinds of the official site changelog and blog entries (a Markdown index or feed adapter). They have no tag name, so the tag rules below do not apply: every entry is a
# candidate (non-version updates included), its evidence is the entry page itself.
WEB_KINDS = ("changelog", "blog")


def _candidate_rule(c, rules, changelog_text):
    """(decision, reason_code) for a candidate under package rules that must not become NEW/CONTENT_UPDATE, else None.
    changelog_text is None when the changelog file was not collected (a collection anomaly, not a normal deferral)."""
    if c.kind in WEB_KINDS:
        return None
    name = c.version or c.title
    if not any(re.match(p, name) for p in rules.get("product_tag_patterns", ())):
        return "EXCLUDED", "PRODUCT_TAG_UNCONFIRMED"  # not established as a product release by name; re-evaluated each run
    if c.release_status == "prerelease" or prerelease_label(name) != "other":
        if prerelease_label(name) == "insider":
            return "EXCLUDED", "PRERELEASE_INSIDER_NOT_INDIVIDUAL"
        if not _in_changelog(name, changelog_text):
            return "EXCLUDED", "PRERELEASE_NO_TECHNICAL_EVIDENCE"
    elif rules.get("stable_evidence") == "CHANGELOG_SECTION":
        # Pre-selection only; final sufficiency is judged at the pinned commit by analyze-prepare and the Quality Gate.
        # EXCLUDED here is not persisted anywhere: the candidate is recomputed on every plan, so a section added later re-qualifies it.
        if changelog_text is None:
            return "EXCLUDED", "CHANGELOG_UNAVAILABLE"
        if not _has_changelog_section(name, changelog_text):
            return "EXCLUDED", "CHANGELOG_SECTION_NOT_FOUND"
    return None


def order_ids(ids, by_id):
    """Deterministic order of update_ids (by_id: {update_id: Candidate}): stable first, then rc, beta, preview, alpha; newer version,
    newer date, then update_id."""
    ids = sorted(ids)
    ids.sort(key=lambda u: by_id[u].published or "", reverse=True)
    ids.sort(key=lambda u: _version_key(by_id[u].version or by_id[u].title) if by_id[u].kind not in WEB_KINDS else (), reverse=True)

    def tier(u):
        c = by_id[u]
        if c.kind in WEB_KINDS:
            return 0
        name = c.version or c.title
        return LABEL_RANK[prerelease_label(name)] if (c.release_status == "prerelease" or prerelease_label(name) != "other") else 0
    ids.sort(key=tier)
    return ids


def _status_list(outcomes, role):
    out = []
    for o in outcomes:
        if o.role == role:
            d = {"source_id": o.source_id, "status": o.status, "inventory_count": o.inventory_count}
            if o.scope is not None:
                d["scope"] = o.scope
            out.append(d)
    return out


# Scopes that allow a NO_UPDATES conclusion. A missing scope (older plans) counts as exhaustive.
EXHAUSTIVE_SCOPES = ("COMPLETE_HISTORY", "INCREMENTAL_REACHED_KNOWN")


def derive_outcome(package_state, required_statuses, counts, required_scopes=None, evidence_unavailable=False):
    """Single definition used by both the builder and the Gate (the Gate never trusts a self-reported outcome).
    evidence_unavailable: a candidate rule needed the changelog and it was not collected; that is an anomaly, never NO_UPDATES."""
    if package_state == "COLLECTION_FAILED":
        return "COLLECTION_FAILED"
    if counts["new"] + counts["content_update"] > 0:
        return "UPDATES"
    if evidence_unavailable:
        return "COLLECTION_FAILED"
    exhaustive = all(sc in EXHAUSTIVE_SCOPES for sc in (required_scopes or ()) if sc is not None)
    if package_state == "COMPLETE" and required_statuses and all(s == "OK" for s in required_statuses) and exhaustive:
        return "NO_UPDATES"
    return "COLLECTION_FAILED"


def _identity_decision(d, c, uids, published, tag_commits, fetch_failed):
    """Candidate not published under its own update_id but its canonical_key is published (OPS-001)."""
    if len(uids) > 1:
        d.update(decision="PENDING", reason_code="AMBIGUOUS_IDENTITY",
                 identity_match={"matched_update_id": None, "matched_record_kind": "UNKNOWN",
                                 "evidence_state": "NOT_EVALUATED", "evidence_reasons": list(uids)})
        return
    uid = uids[0]
    entry = published[uid]
    if entry.get("record_kind") != ID.METADATA_ONLY:
        d.update(decision="EXCLUDED", reason_code="DUPLICATE_CANONICAL_KEY",
                 identity_match={"matched_update_id": uid, "matched_record_kind": "ANALYZED",
                                 "evidence_state": "NOT_EVALUATED", "evidence_reasons": []})
        return
    commits = tag_commits.get(ID.identity_key(c.canonical_key), set())
    state, reasons = ID.compare_metadata_only_evidence(entry, c, next(iter(commits)) if len(commits) == 1 else None)
    d["identity_match"] = {"matched_update_id": uid, "matched_record_kind": ID.METADATA_ONLY,
                           "evidence_state": state, "evidence_reasons": reasons}
    if state == ID.UNCHANGED:
        d.update(decision="EXCLUDED", reason_code="DUPLICATE_CANONICAL_KEY")
    elif state == ID.CHANGED:
        d.update(decision="PENDING", reason_code="EVIDENCE_CHANGED_REVIEW_REQUIRED")
    else:
        d.update(decision="PENDING", reason_code=("IDENTITY_EVIDENCE_FETCH_FAILED" if fetch_failed
                                                   else "IDENTITY_EVIDENCE_UNDETERMINABLE"))


def build_plan(collection, session_id, now, published=None, open_prs=None, orphan_branches=None,
               max_updates=5, synthetic=False, prerelease_policy="UNDECIDED", rules=None):
    """published: {update_id: {"content_sha256", "canonical_key"}}. open_prs / orphan_branches: sets of branch names."""
    if not isinstance(max_updates, int) or max_updates < 1:
        raise ValueError("max_updates must be a positive integer")
    if prerelease_policy not in PRERELEASE_POLICIES:
        raise ValueError("unknown prerelease_policy: %r" % (prerelease_policy,))
    published, open_prs, orphan_branches = published or {}, set(open_prs or ()), set(orphan_branches or ())
    pub_keys = {}
    for uid, v in sorted(published.items()):
        if v.get("canonical_key"):
            pub_keys.setdefault(ID.identity_key(v["canonical_key"]), []).append(uid)
    tag_commits = {}
    for m in collection.candidates:
        if m.candidate.kind == "tag" and m.candidate.commit_sha:
            tag_commits.setdefault(ID.identity_key(m.candidate.canonical_key), set()).add(m.candidate.commit_sha)
    # Only sources that can supply release/tag evidence count: REQUIRED sources, or a source that supplied the candidate itself.
    # An unrelated optional (AUXILIARY) source failing is not a fetch failure of the identity evidence.
    failed_sources = {o.source_id for o in collection.outcomes if o.status != "OK"}
    required_failed = {o.source_id for o in collection.outcomes if o.status != "OK" and o.role == "REQUIRED"}
    release_versions = {m.candidate.version for m in collection.candidates if m.candidate.kind == "release" and m.candidate.version}
    changelog_text = next((m.candidate.text for m in collection.candidates
                           if m.candidate.kind == "file" and m.candidate.title == (rules or {}).get("changelog_file", "CHANGELOG.md")), None)
    changelog_for_rules = changelog_text
    if changelog_text is None:
        changelog_text = ""  # prerelease evidence keeps its previous behaviour when the file is missing
    cands = []
    for m in collection.candidates:
        c = m.candidate
        br = branch_name(c.update_id, c.content_sha256)
        d = {"update_id": c.update_id, "content_sha256": c.content_sha256, "canonical_key": c.canonical_key,
             "source_ids": list(m.source_ids),
             "dedupe": {"published": c.update_id in published, "open_pr": None, "orphan_branch": None}}
        prev = published.get(c.update_id)
        if m.unstable:
            d.update(decision="EXCLUDED", reason_code="UNSTABLE_CONTENT_HASH")
        elif c.release_status == "draft":
            d.update(decision="EXCLUDED", reason_code="DRAFT_RELEASE")
        elif c.kind == "file":
            # Repository files corroborate releases. They are not updates by themselves.
            d.update(decision="EXCLUDED", reason_code="SUPPORTING_FILE_ONLY")
        elif c.kind == "tag" and c.version in release_versions:
            d.update(decision="EXCLUDED", reason_code="TAG_COVERED_BY_RELEASE")
        elif c.release_status == "prerelease" and prerelease_policy == "EXCLUDE_MVP":
            d.update(decision="EXCLUDED", reason_code="PRERELEASE_EXCLUDED_MVP")
        elif rules and not (prev and prev["content_sha256"] == c.content_sha256) and _candidate_rule(c, rules, changelog_for_rules):
            d["decision"], d["reason_code"] = _candidate_rule(c, rules, changelog_for_rules)
        elif prev and prev["content_sha256"] == c.content_sha256:
            d.update(decision="UNCHANGED")
        elif not prev and ID.identity_key(c.canonical_key) in pub_keys:
            _identity_decision(d, c, pub_keys[ID.identity_key(c.canonical_key)], published, tag_commits,
                              bool(required_failed | (failed_sources & set(m.source_ids))))
        elif br in open_prs:
            d.update(decision="PENDING", reason_code="OPEN_PR_EXISTS")
            d["dedupe"]["open_pr"] = br
        elif br in orphan_branches:
            d.update(decision="PENDING", reason_code="ORPHAN_BRANCH")
            d["dedupe"]["orphan_branch"] = br
        elif c.release_status == "prerelease" and prerelease_policy != "INCLUDE_LABELED":
            d.update(decision="PENDING", reason_code="PRERELEASE_POLICY_UNDECIDED")
        elif prev:
            d.update(decision="CONTENT_UPDATE", previous_content_sha256=prev["content_sha256"])
        else:
            d.update(decision="NEW")
        cands.append(d)
    todo = sorted((d for d in cands if d["decision"] in ("NEW", "CONTENT_UPDATE")), key=lambda d: d["update_id"])
    if rules and rules.get("order") == "PRIORITY":
        by_uid = {d["update_id"]: d for d in todo}
        todo = [by_uid[u] for u in order_ids(by_uid, {m.candidate.update_id: m.candidate for m in collection.candidates})]
    deferred = []
    for d in todo[max_updates:]:
        d["decision"], d["reason_code"] = "PENDING", "SESSION_LIMIT"
        d.pop("previous_content_sha256", None)
        deferred.append(d["update_id"])
    counts = {"candidates": len(cands)}
    for key, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
                     ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        counts[key] = sum(1 for d in cands if d["decision"] == dec)
    counts["to_process"] = counts["new"] + counts["content_update"]
    req = _status_list(collection.outcomes, "REQUIRED")
    plan = {"schema_version": "adp-plan/v1", "package": collection.package_id, "session_id": session_id,
            "generated_at": iso(now), "package_state": collection.state,
            "source_completeness": {"required": req, "auxiliary": _status_list(collection.outcomes, "AUXILIARY")},
            "candidates": cands, "limits": {"max_updates_per_session": max_updates, "deferred": sorted(deferred)},
            "outcome": derive_outcome(collection.state, [r["status"] for r in req], counts,
                                      [r.get("scope") for r in req],
                                      any(d.get("reason_code") == "CHANGELOG_UNAVAILABLE" for d in cands)), "counts": counts}
    if synthetic:
        plan["synthetic"] = True
    return plan


def verify_plan(plan):
    """Recompute everything derivable. Returns a list of (code, detail). Empty means consistent."""
    errs = [("PLAN_SCHEMA", e) for e in schema.validate(plan, "plan.schema.json")]
    if errs:
        return errs
    cands = plan["candidates"]
    c = plan["counts"]
    exp = {"candidates": len(cands)}
    for key, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"),
                     ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        exp[key] = sum(1 for d in cands if d["decision"] == dec)
    exp["to_process"] = exp["new"] + exp["content_update"]
    for k, v in exp.items():
        if c[k] != v:
            errs.append(("COUNT_MISMATCH", "%s: reported %s, recomputed %s" % (k, c[k], v)))
    ids = [d["update_id"] for d in cands]
    if len(ids) != len(set(ids)):
        errs.append(("DUPLICATE_CANDIDATE", "update_id appears twice"))
    req = plan["source_completeness"]["required"]
    # package state vs required sources
    statuses = [r["status"] for r in req]
    if plan["package_state"] == "COMPLETE" and (not req or any(s != "OK" for s in statuses)):
        errs.append(("STATE_INCONSISTENT", "COMPLETE with a required source that is not OK"))
    if plan["package_state"] == "COLLECTION_FAILED" and any(s == "OK" for s in statuses):
        errs.append(("STATE_INCONSISTENT", "COLLECTION_FAILED with a healthy required source"))
    scopes = [r.get("scope") for r in req]
    if plan["package_state"] == "COMPLETE" and any(sc is not None and sc not in EXHAUSTIVE_SCOPES for sc in scopes):
        errs.append(("STATE_INCONSISTENT", "COMPLETE with a required source that is not exhaustive"))
    want = derive_outcome(plan["package_state"], statuses, exp, scopes,
                          any(d.get("reason_code") == "CHANGELOG_UNAVAILABLE" for d in cands))
    if plan["outcome"] != want:
        errs.append(("OUTCOME_MISMATCH", "reported %s, recomputed %s" % (plan["outcome"], want)))
    if plan["outcome"] == "NO_UPDATES" and (plan["package_state"] != "COMPLETE" or any(s != "OK" for s in statuses)
                                            or any(sc is not None and sc not in EXHAUSTIVE_SCOPES for sc in scopes)):
        errs.append(("NO_UPDATES_UNSAFE", "NO_UPDATES requires every required source OK"))
    lim = plan["limits"]
    if exp["to_process"] > lim["max_updates_per_session"]:
        errs.append(("SESSION_LIMIT_EXCEEDED", "%d > %d" % (exp["to_process"], lim["max_updates_per_session"])))
    pend = {d["update_id"] for d in cands if d["decision"] == "PENDING" and d.get("reason_code") == "SESSION_LIMIT"}
    if pend != set(lim["deferred"]):
        errs.append(("DEFERRED_MISMATCH", "limits.deferred does not match SESSION_LIMIT candidates"))
    errs += LIM.check_plan_limits(plan)
    for d in cands:
        if d["decision"] == "CONTENT_UPDATE" and not d.get("previous_content_sha256"):
            errs.append(("CONTENT_UPDATE_NO_PREVIOUS", d["update_id"]))
        if d["decision"] == "NEW" and d["dedupe"]["published"]:
            errs.append(("NEW_BUT_PUBLISHED", d["update_id"]))
    return errs
