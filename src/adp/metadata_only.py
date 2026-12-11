"""Metadata-only record kind: a version listed with facts only, never presented as analyzed.

This is a contract (schema, gate rules, publication rules, site-data shape). It does not publish anything and it does not touch
the analyzed-record paths (record.py, gate.py, publish_check.py), so the Quality Gate and the Publication Gate for analyzed
records are unchanged. A Metadata-only record carries no summary, changes, claims, technical analysis or AWS impact.

Release classification (objective, from the inventory snapshot only; unknown stays UNKNOWN, a date is never guessed):
  FORMAL_RELEASE  a published, non-draft, non-prerelease GitHub Release exists
  TAG_ONLY        a tag exists and no GitHub Release exists, even when a CHANGELOG entry corroborates it
  PRERELEASE      Release marked prerelease, or a prerelease-suffixed tag
  DRAFT           a draft Release
  UNKNOWN         anything else
"""
from . import schema
from . import urlcheck as U
from .util import canonical_json, make_update_id, sha256_text

SCHEMA_VERSION = "adp-metadata-only-record/v1"
SCHEMA_FILE = "metadata-only-record.schema.json"
CLASSES = ("FORMAL_RELEASE", "TAG_ONLY", "PRERELEASE", "DRAFT", "UNKNOWN")
INVENTORY_TO_CLASS = {"FORMAL_RELEASE": "FORMAL_RELEASE", "PRERELEASE": "PRERELEASE", "DRAFT": "DRAFT",
                      "TAG_ONLY_FORMAL_CANDIDATE": "TAG_ONLY", "TAG_ONLY_UNKNOWN": "TAG_ONLY"}
OFFICIAL_HOSTS = ("github.com",)
# Keys that mean analysis content. Matched at any depth, so nesting does not hide them.
ANALYSIS_KEYS = frozenset({
    "summary", "changes", "claims", "flagged_claims", "quick_summary", "technical_analysis", "technical_impact", "analysis",
    "aws_developer_impact", "aws_impact", "usage_guidance", "change_coverage", "evidence_references", "localized", "title",
    "security_considerations", "compatibility_considerations", "known_limitations", "unknowns", "sections", "source_metadata"})
FORBIDDEN_STATES = ("ANALYZED", "INSUFFICIENT_SOURCES", "TEMPLATE")

# Fixed, non-AI wording for display. Nothing here describes the contents of the version.
FIXED_TEXT = {
    "en": "No analysis. Official information for this version is limited to its release metadata.",
    "ja": "分析なし。このバージョンについて確認できる公式情報は、リリースのメタデータに限られます。",
}
TAG_ONLY_TEXT = {
    "en": "Tag-only: no GitHub Release exists for this version.",
    "ja": "タグのみ: このバージョンの GitHub Release は存在しません。",
}


def release_class(inv_version):
    """Release classification of an inventory snapshot entry. Unrecognized values map to UNKNOWN, never to a formal class."""
    return INVENTORY_TO_CLASS.get(inv_version.get("classification"), "UNKNOWN")


def content_hash(rec):
    """Publication hash: sha256 of the canonical JSON of the record without content_sha256."""
    return sha256_text(canonical_json({k: v for k, v in rec.items() if k != "content_sha256"}))


def reason_for(inv_version):
    """(code, detail) why a version is not analyzable, from snapshot facts only."""
    if inv_version.get("access") != "OBTAINABLE":
        return "NO_COMMIT", "no obtainable commit for this version"
    if inv_version.get("classification") not in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE"):
        return "NOT_A_FORMAL_VERSION", "classification %s: adoption awaits human judgment" % inv_version.get("classification")
    state = (inv_version.get("changelog") or {}).get("state")
    if state == "ABSENT":
        return "NO_CHANGELOG_FILE", "no CHANGELOG.md at the commit"
    if state == "NO_SECTION":
        return "NO_CHANGELOG_SECTION", "CHANGELOG.md has no section for this version"
    if state == "SECTION_FOUND":
        return "EMPTY_CHANGELOG_SECTION", "the CHANGELOG section has no content"
    return "OTHER", "CHANGELOG state %s" % state


def build_record(inv_version, package, source_id, repo, update_id=None):
    """Build a Metadata-only record from an inventory snapshot entry. Raises ValueError when the entry has no commit.
    A date is taken only from Release metadata; otherwise it stays UNKNOWN (a CHANGELOG date is not copied in here)."""
    sha = inv_version.get("commit_sha")
    if not sha:
        raise ValueError("no commit SHA: a Metadata-only record needs a commit")
    cls = release_class(inv_version)
    pub = inv_version.get("published_at")
    date = ({"state": "CONFIRMED", "value": pub, "source": "RELEASE_METADATA"} if pub and cls != "TAG_ONLY"
            else {"state": "UNKNOWN", "value": None, "source": "UNKNOWN"})
    exists = {"FORMAL_RELEASE": True, "PRERELEASE": inv_version.get("has_release") or None, "DRAFT": True,
              "TAG_ONLY": False}.get(cls, None)
    code, detail = reason_for(inv_version)
    ver = inv_version["version"]
    rec = {"schema_version": SCHEMA_VERSION, "record_kind": "METADATA_ONLY", "package": package,
           "update_id": update_id or make_update_id(package, "metadata-only", ver), "version": ver,
           "release_classification": cls, "github_release_exists": exists, "published_date": date, "commit_sha": sha,
           "official_source": {"source_id": source_id,
                               "url": inv_version.get("release_url") or "https://github.com/%s/commit/%s" % (repo, sha)},
           "analysis_state": "NOT_ANALYZED", "reason_not_analyzable": {"code": code, "detail": detail},
           "review_status": "REVIEW_REQUIRED"}
    rec["content_sha256"] = content_hash(rec)
    return rec


def _walk_keys(obj, path="$"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k, "%s.%s" % (path, k)
            yield from _walk_keys(v, "%s.%s" % (path, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_keys(v, "%s[%d]" % (path, i))


def validate_record(rec):
    """Contract check: list of (code, detail). Empty means the record satisfies the Metadata-only contract."""
    if not isinstance(rec, dict):
        return [("SHAPE", "record is not an object")]
    errs = []
    for k, p in _walk_keys(rec):
        if k in ANALYSIS_KEYS:
            errs.append(("ANALYSIS_CONTENT_PRESENT", "%s: a Metadata-only record must not carry analysis content" % p))
    if rec.get("analysis_state") in FORBIDDEN_STATES:
        errs.append(("TREATED_AS_ANALYZED", "analysis_state %r" % rec.get("analysis_state")))
    if errs:
        return errs
    for e in schema.validate(rec, SCHEMA_FILE):
        errs.append(("SCHEMA", e))
    if errs:
        return errs
    cls, d, exists = rec["release_classification"], rec["published_date"], rec["github_release_exists"]
    if d["state"] == "UNKNOWN" and (d["value"] is not None or d["source"] != "UNKNOWN"):
        errs.append(("DATE_GUESSED", "an UNKNOWN date must have value null and source UNKNOWN"))
    if d["state"] == "CONFIRMED" and (d["value"] is None or d["source"] == "UNKNOWN"):
        errs.append(("DATE_UNCONFIRMED", "a CONFIRMED date needs a value and a source"))
    if cls == "TAG_ONLY":
        if exists is not False:
            errs.append(("TAG_ONLY_RELEASE_CLAIMED", "TAG_ONLY must state github_release_exists false"))
        if d["source"] == "RELEASE_METADATA":
            errs.append(("TAG_ONLY_RELEASE_DATE", "a Tag-only version has no Release date"))
    if cls in ("FORMAL_RELEASE", "DRAFT") and exists is not True:
        errs.append(("RELEASE_FLAG", "%s must state github_release_exists true" % cls))
    if rec["content_sha256"] != content_hash(rec):
        errs.append(("CONTENT_HASH", "content_sha256 does not match the record"))
    return errs


def gate_check(rec, registry):
    """Metadata-only Gate: contract plus source permission and official URL. Separate from gate.run_gate (analyzed records).
    Returns (code, detail) pairs; empty means the mechanical conditions hold."""
    errs = validate_record(rec)
    if errs:
        return errs
    sid = rec["official_source"]["source_id"]
    if not registry.has(sid):
        errs.append(("UNKNOWN_SOURCE", sid))
    else:
        s = registry.get(sid)
        if s["eligibility_status"] != "ELIGIBLE":
            errs.append(("SOURCE_NOT_ELIGIBLE", sid))
        if s["publication_permission"]["state"] != "GRANTED":
            errs.append(("PUBLICATION_NOT_GRANTED", sid))
    url = rec["official_source"]["url"]
    problem = U.https_url_problem(url)
    if problem:
        errs.append(("OFFICIAL_URL", problem))
    host = _host(url)
    if host not in OFFICIAL_HOSTS:
        errs.append(("OFFICIAL_URL", "host %r is not an official host" % host))
    return errs


def _host(url):
    from urllib.parse import urlsplit
    u = urlsplit(url)
    return None if u.username or u.password or u.scheme != "https" else (u.hostname or "").lower()


def human_marker_ok(m):
    return (isinstance(m, dict) and m.get("decision") == "APPROVED" and isinstance(m.get("reviewed_by"), str) and m["reviewed_by"].strip() != ""
            and isinstance(m.get("reviewed_at"), str) and m["reviewed_at"].strip() != "")


def publication_check(rec, human_review, registry):
    """Metadata-only Publication rules: every gate condition, an APPROVED human_review marker, and a marker hash equal to the
    record's publication hash (a changed record needs a new review). Does not publish and never sets an approval."""
    errs = gate_check(rec, registry)
    if errs:
        return errs
    if not human_marker_ok(human_review):
        errs.append(("NO_HUMAN_REVIEW", "an APPROVED human_review marker is required"))
    elif human_review.get("reviewed_content_sha256") != rec["content_sha256"]:
        errs.append(("STALE_REVIEW", "reviewed_content_sha256 does not match the record publication hash"))
    if rec["review_status"] != "PUBLISHED":
        errs.append(("REVIEW_STATUS", "review_status must be PUBLISHED"))
    return errs


def site_item(rec, retrieved_at, data_origin="REAL"):
    """Index item for the site. analysis_state comes from the contract, never from text. Fixed non-AI wording only."""
    cls = rec["release_classification"]
    summary = dict(FIXED_TEXT)
    if cls == "TAG_ONLY":
        summary = {k: FIXED_TEXT[k] + " " + TAG_ONLY_TEXT[k] for k in FIXED_TEXT}
    d = rec["published_date"]
    return {"update_id": rec["update_id"], "package": rec["package"],
            "title": {"en": rec["version"], "ja": rec["version"]}, "summary": summary, "version": rec["version"],
            "release_status": {"FORMAL_RELEASE": "stable", "PRERELEASE": "prerelease", "DRAFT": "draft"}.get(cls, "unknown"),
            "published_date": None if d["state"] == "UNKNOWN" else {"value": d["value"], "precision": "day", "source": d["source"]},
            "source_url": rec["official_source"]["url"], "source_type": "github_release" if cls == "FORMAL_RELEASE" else "github_tag",
            "review_status": rec["review_status"], "data_origin": data_origin, "analysis_origin": None,
            "analysis_state": "NOT_ANALYZED", "record_kind": "METADATA_ONLY", "release_classification": cls,
            "last_verified_at": retrieved_at}


def site_detail(rec, retrieved_at, data_origin="REAL"):
    """Detail file for the site: no claims, no evidence, no analysis. Labels say NOT_ANALYZED."""
    it = site_item(rec, retrieved_at, data_origin)
    record = {k: it[k] for k in ("update_id", "package", "title", "summary", "version", "published_date", "source_url", "source_type", "review_status")}
    record.update(primary_category=None, related_categories=[], retrieved_at=retrieved_at, claims=[], evidence_references=[],
                  usage_guidance=[], localized={}, discussion={"key": rec["update_id"], "discussion_id": None})
    return {"schema_version": "adp-site-data/v1", "record": record, "labels": {
        "unofficial": True, "data_origin": data_origin, "analysis_state": "NOT_ANALYZED", "preview_not_published": False,
        "record_kind": "METADATA_ONLY", "release_classification": rec["release_classification"],
        "analysis": {"origin": "NONE", "ai_generated": False, "accuracy": "NOT_APPLICABLE"}}}
