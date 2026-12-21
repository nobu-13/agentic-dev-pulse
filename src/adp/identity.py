"""Release identity (OPS-001): supplements the existing canonical_key. No new identifier is introduced.

Metadata-only records carry no canonical_key field. Their identity is derived from official_source.url and
version, in the same form Release and Tag candidates use: https://github.com/<owner>/<repo>/releases/tag/<tag>.
The key includes host, owner, repo and tag, so the same version in another repository never collides.
"""
import re
from urllib.parse import urlsplit, urlunsplit

from .util import canonical_key

METADATA_ONLY = "METADATA_ONLY"
_TAG_PATH = re.compile(r"^/([^/]+)/([^/]+)/releases/tag/(.+)$")
_KIRO_PATH = re.compile(r"^/(changelog|blog)/.+")
_COMMIT_PATH = re.compile(r"^/([^/]+)/([^/]+)/commit/([0-9a-f]{40})$")
RELEASE_CLASS = {"stable": "FORMAL_RELEASE", "prerelease": "PRERELEASE", "draft": "DRAFT"}

UNCHANGED, CHANGED, UNDETERMINABLE = "UNCHANGED", "CHANGED", "UNDETERMINABLE"


class IdentityError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def article_scope(key):
    """Product segment of a kiro.dev article URL (/changelog/<product>/<slug>), else None. Two versions of the same number under
    different products are different articles."""
    try:
        p = urlsplit(identity_key(key))
    except (ValueError, TypeError, AttributeError):
        return None
    seg = [x for x in p.path.split("/") if x]
    return seg[1] if p.netloc == "kiro.dev" and len(seg) > 2 else None


def _ambiguous(rec, why):
    return IdentityError("AMBIGUOUS_IDENTITY", "%s (%s)" % (rec.get("update_id"), why))


def identity_key(key):
    """Comparison form of a canonical_key. kiro.dev changelog and blog URLs compare equal with and without a trailing ".md".
    GitHub owner and repository names are case-insensitive, so they are lower-cased
    for matching only. The tag stays case-sensitive. Stored keys and update ids are never rewritten."""
    if not isinstance(key, str):
        return key
    try:
        p = urlsplit(key)
    except ValueError:
        return key
    if p.scheme == "https" and p.netloc.lower() == "kiro.dev" and _KIRO_PATH.match(p.path):
        # kiro.dev articles: the advertised Markdown page (.md) and the article URL are the same article.
        path = p.path.rstrip("/")
        path = path[:-3].rstrip("/") if path.endswith(".md") else path
        return urlunsplit(("https", "kiro.dev", path, p.query, ""))
    m = _TAG_PATH.match(p.path) if p.scheme == "https" and p.netloc.lower() == "github.com" else None
    if not m:
        return key
    return "https://github.com/%s/%s/releases/tag/%s" % (m.group(1).lower(), m.group(2).lower(), m.group(3))


def _cross_check_official_source(rec, key):
    """A record's own canonical_key must agree with its official_source.url when that is a release tag URL."""
    src = rec.get("official_source")
    url = src.get("url") if isinstance(src, dict) else None
    if not isinstance(url, str) or not url:
        return
    try:
        p = urlsplit(canonical_key(url))
    except ValueError:
        raise _ambiguous(rec, "official_source.url unparsable")
    if p.scheme == "https" and p.netloc == "github.com" and _TAG_PATH.match(p.path) \
            and identity_key(canonical_key(url)) != identity_key(key):
        raise _ambiguous(rec, "canonical_key differs from official_source.url")


def record_canonical_key(rec):
    """Returns (key, origin). origin: RECORD, DERIVED_FROM_OFFICIAL_SOURCE or ABSENT (legacy, non-Metadata-only)."""
    if rec.get("canonical_key"):
        _cross_check_official_source(rec, rec["canonical_key"])
        return rec["canonical_key"], "RECORD"
    if rec.get("record_kind") != METADATA_ONLY:
        return None, "ABSENT"
    version = rec.get("version")
    src = rec.get("official_source")
    url = src.get("url") if isinstance(src, dict) else None
    if not isinstance(url, str) or not url:
        raise _ambiguous(rec, "official_source.url missing")
    try:
        p = urlsplit(canonical_key(url))
    except ValueError:
        raise _ambiguous(rec, "official_source.url unparsable")
    if p.scheme != "https" or p.netloc != "github.com":
        raise _ambiguous(rec, "official_source.url is not an https://github.com URL")
    m = _TAG_PATH.match(p.path)
    if m:
        if not isinstance(version, str) or m.group(3) != version:
            raise _ambiguous(rec, "tag in official_source.url differs from version")
        return canonical_key(url), "DERIVED_FROM_OFFICIAL_SOURCE"
    m = _COMMIT_PATH.match(p.path)
    if m:
        if not isinstance(version, str) or not version or m.group(3) != rec.get("commit_sha"):
            raise _ambiguous(rec, "commit in official_source.url differs from commit_sha or version missing")
        return canonical_key("https://github.com/%s/%s/releases/tag/%s" % (m.group(1), m.group(2), version)), \
            "DERIVED_FROM_OFFICIAL_SOURCE"
    raise _ambiguous(rec, "official_source.url is neither a release tag nor a commit URL")


def published_entry(rec):
    """Published-state entry. Analyzed records keep exactly {content_sha256, canonical_key}."""
    key, _origin = record_canonical_key(rec)
    entry = {"content_sha256": rec["content_sha256"], "canonical_key": key}
    if rec.get("record_kind") == METADATA_ONLY:
        entry.update(record_kind=METADATA_ONLY, commit_sha=rec.get("commit_sha"),
                     release_classification=rec.get("release_classification"))
    return entry


def compare_metadata_only_evidence(entry, candidate, tag_commit):
    """Technical-analysis evidence of a Metadata-only record vs a candidate: the commit the version points to and
    the release classification. content_sha256 differences are not evidence (different hash material).
    Returns (state, reasons) with state UNCHANGED, CHANGED or UNDETERMINABLE. A missing fetch is never CHANGED/UNCHANGED."""
    commit_now = candidate.commit_sha if candidate.kind == "tag" else tag_commit
    if not commit_now:
        return UNDETERMINABLE, ["COMMIT_UNAVAILABLE"]
    if not entry.get("commit_sha"):
        return UNDETERMINABLE, ["RECORD_COMMIT_MISSING"]
    reasons = []
    if commit_now != entry["commit_sha"]:
        reasons.append("COMMIT_CHANGED")
    if candidate.kind == "release":
        now_class = RELEASE_CLASS.get(candidate.release_status)
        if now_class is None:
            return (CHANGED, reasons) if reasons else (UNDETERMINABLE, ["CLASSIFICATION_UNAVAILABLE"])
        if now_class != entry.get("release_classification"):
            reasons.append("RELEASE_CLASSIFICATION_CHANGED")
    return (CHANGED, reasons) if reasons else (UNCHANGED, [])
