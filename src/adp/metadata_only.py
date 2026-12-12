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
import json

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
        if s.get("package_id") != rec["package"]:
            errs.append(("SOURCE_PACKAGE_MISMATCH", "source %s belongs to package %s, not %s" % (sid, s.get("package_id"), rec["package"])))
    url = rec["official_source"]["url"]
    problem = U.https_url_problem(url)
    if problem:
        errs.append(("OFFICIAL_URL", problem))
    host = _host(url)
    if host not in OFFICIAL_HOSTS:
        errs.append(("OFFICIAL_URL", "host %r is not an official host" % host))
    elif registry.has(sid):
        errs.extend(_url_binding(rec, registry.get(sid)))
    return errs


def _repos_of(source):
    """owner/name pairs named by the endpoints of a GitHub API source (`repos/<owner>/<name>/...`)."""
    out = set()
    for e in source.get("endpoints") or []:
        parts = e.split("/")
        if len(parts) >= 3 and parts[0] == "repos":
            out.add("/".join(parts[1:3]).lower())
    return out


def _url_binding(rec, source):
    """The official URL must point into the repository of the registered source and name this version or this commit."""
    from urllib.parse import unquote, urlsplit
    path = unquote(urlsplit(rec["official_source"]["url"]).path)
    segs = [x for x in path.split("/") if x]
    errs = []
    if len(segs) < 4 or "/".join(segs[:2]).lower() not in _repos_of(source):
        errs.append(("OFFICIAL_URL", "the URL is not inside a repository of the registered source"))
        return errs
    rest = segs[2:]
    ok = ((rest[0] == "commit" and len(rest) == 2 and rest[1] == rec["commit_sha"])
          or (rest[:2] == ["releases", "tag"] and len(rest) == 3 and rest[2] == rec["version"])
          or (rest[0] == "tree" and len(rest) == 2 and rest[1] == rec["version"]))
    if not ok:
        errs.append(("OFFICIAL_URL_VERSION_COMMIT", "the URL names neither this commit (commit/<sha>) nor this version (releases/tag/<version> or tree/<version>)"))
    return errs


def verify_against_snapshot(rec, snapshot):
    """Optional cross-check of the facts against an inventory snapshot (adp-inventory). Returns (code, detail) pairs.
    The snapshot is a file the operator provides; a record that disagrees with it is not publishable."""
    errs = []
    inv = next((v for v in (snapshot or {}).get("versions", []) if v.get("version") == rec.get("version")), None)
    if inv is None:
        return [("SNAPSHOT_VERSION_MISSING", "version %s is not in the inventory snapshot" % rec.get("version"))]
    if inv.get("commit_sha") != rec.get("commit_sha"):
        errs.append(("SNAPSHOT_COMMIT_MISMATCH", "commit_sha differs from the snapshot"))
    if release_class(inv) != rec.get("release_classification"):
        errs.append(("SNAPSHOT_CLASSIFICATION_MISMATCH", "release classification differs from the snapshot"))
    if inv.get("has_release") is not None and rec.get("release_classification") in ("FORMAL_RELEASE", "TAG_ONLY") \
            and bool(inv.get("has_release")) != bool(rec.get("github_release_exists")):
        errs.append(("SNAPSHOT_RELEASE_EXISTS_MISMATCH", "github_release_exists differs from the snapshot"))
    pub = inv.get("published_at")
    d = rec.get("published_date") or {}
    if d.get("state") == "CONFIRMED" and d.get("source") == "RELEASE_METADATA" and d.get("value") != pub:
        errs.append(("SNAPSHOT_DATE_MISMATCH", "published date differs from the snapshot"))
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
    else:
        if human_review.get("reviewed_content_sha256") != rec["content_sha256"]:
            errs.append(("STALE_REVIEW", "reviewed_content_sha256 does not match the record publication hash"))
        # The reviewer states which version and commit were checked against the official source. A marker that names other
        # values, or none, does not approve this record.
        if human_review.get("reviewed_version") != rec["version"]:
            errs.append(("VERSION_NOT_ATTESTED", "the marker must carry reviewed_version equal to the record version"))
        if human_review.get("reviewed_commit_sha") != rec["commit_sha"]:
            errs.append(("COMMIT_NOT_ATTESTED", "the marker must carry reviewed_commit_sha equal to the record commit_sha"))
        # APPROVED (publication contract v2): the marker names the reviewed form of the record and the same approval as the record.
        # Optional for PUBLISHED (earlier contract), verified when present.
        if rec["review_status"] == "APPROVED" or "approved_review_digest" in human_review:
            if human_review.get("approved_review_digest") != approved_review_digest(rec):
                errs.append(("APPROVAL_TARGET_MISMATCH", "approved_review_digest does not match the reviewed form of the record"))
        if rec["review_status"] == "APPROVED":
            ap = rec.get("approval") or {}
            if (human_review.get("reviewed_by"), human_review.get("reviewed_at"), human_review.get("approval_ref")) != (
                    ap.get("approved_by"), ap.get("approved_at"), ap.get("approval_ref")):
                errs.append(("APPROVAL_MARKER_MISMATCH", "marker reviewed_by, reviewed_at and approval_ref must equal record.approval"))
    if rec["review_status"] not in PUBLISHABLE_STATES:
        errs.append(("REVIEW_STATUS", "review_status must be APPROVED or PUBLISHED"))
    return errs


PUBLISHABLE_STATES = ("APPROVED", "PUBLISHED")


def approval_target(rec):
    """The record as the human reviewed it: review_status REVIEW_REQUIRED, no approval, content_sha256 recomputed for that form."""
    doc = {k: v for k, v in json.loads(json.dumps(rec)).items() if k != "approval"}
    doc["review_status"] = "REVIEW_REQUIRED"
    doc["content_sha256"] = content_hash(doc)
    return doc


def approved_review_digest(rec):
    """Review Digest (sha256 of the canonical JSON of the whole record, as adp.publish_check.review_digest) of approval_target(rec)."""
    return sha256_text(canonical_json(approval_target(rec)))


DETAIL_KEYS = ("schema_version", "record", "labels", "human_review", "metadata_only_record")


def publication_detail(rec, retrieved_at, human_review, data_origin="REAL"):
    """Detail file as it must appear under data/site-data/updates/ for publication: the site detail plus the contract record
    (so publish-check can validate the facts) and the human_review marker. Builds a file; approves nothing."""
    d = site_detail(rec, retrieved_at, data_origin)
    d["human_review"] = human_review
    d["metadata_only_record"] = rec
    return d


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
