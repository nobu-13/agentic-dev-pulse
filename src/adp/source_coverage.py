"""Source coverage: eligibility classification, offline observation adapters and conflict resolution (Phase 1.1 WP2).

Reusable by later phases and other packages: nothing here is specific to one package. NOTHING here enables a source or touches the network.
Observations are built from data the caller already holds (synthetic in tests). Reading from a source that is not usable is refused.

Rules:
- A source kind is classified ELIGIBLE / CONDITIONAL / INELIGIBLE / UNKNOWN from a fixed check list. Every check is OK, CONDITION, FAIL or
  UNKNOWN. FAIL wins, then UNKNOWN, then CONDITION. A check marked OK or FAIL must cite a terms page, otherwise it counts as UNKNOWN.
  Public visibility on GitHub is not a license grant, and a license of one location does not carry to another location.
- An observation must be pinned (a 40 hex commit, or a content hash for a page or API object). An unpinned observation cannot be evidence.
- No source wins unconditionally. When usable sources disagree the result is REVIEW. Silence is not a denial: a negative claim needs every
  required source kind to have been read, otherwise the result is UNKNOWN.
"""
import re

from .util import sha256_text

ELIGIBLE, CONDITIONAL, INELIGIBLE, UNKNOWN = "ELIGIBLE", "CONDITIONAL", "INELIGIBLE", "UNKNOWN"
CLASSES = (ELIGIBLE, CONDITIONAL, INELIGIBLE, UNKNOWN)
OK, CONDITION, FAIL = "OK", "CONDITION", "FAIL"
CHECK_STATES = (OK, CONDITION, FAIL, UNKNOWN)
CHECKS = ("officialness", "terms_of_use", "license_and_scope", "api_terms", "quotable_range", "redistribution", "storage",
          "version_mapping", "pinned_commit_or_hash", "fetch_frequency", "rate_limit", "update_detection", "evidence_reproducibility")
SOURCE_KINDS = ("RELEASE_NOTES", "README", "OFFICIAL_DOCS", "IMPLEMENTATION", "ISSUE_PR", "CHANGELOG")
RESOLVED, REVIEW = "RESOLVED", "REVIEW"
SILENT = "SILENT"
QUOTE_LIMIT = 200
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
HASH_RE = re.compile(r"^[0-9a-f]{64}$")


class SourceCoverageError(Exception):
    pass


def classify(checks):
    """checks: {check_name: {"state": OK|CONDITION|FAIL|UNKNOWN, "terms_url": str|None, "note": str}}. Returns (class, reasons)."""
    reasons = []
    worst = ELIGIBLE
    rank = {ELIGIBLE: 0, CONDITIONAL: 1, UNKNOWN: 2, INELIGIBLE: 3}
    for name in CHECKS:
        c = checks.get(name)
        st = (c or {}).get("state")
        if st not in CHECK_STATES:
            st, why = UNKNOWN, "%s: not assessed" % name
        elif st in (OK, FAIL) and not c.get("terms_url"):
            st, why = UNKNOWN, "%s: %s without a cited terms page counts as UNKNOWN" % (name, c["state"])
        else:
            why = "%s: %s" % (name, st)
        new = {OK: ELIGIBLE, CONDITION: CONDITIONAL, FAIL: INELIGIBLE, UNKNOWN: UNKNOWN}[st]
        if st != OK:
            reasons.append(why)
        if rank[new] > rank[worst]:
            worst = new
    return worst, reasons


def usable(assessment, conditions_satisfied=False, enabled=False):
    """May observations of this assessed source be used as evidence? ELIGIBLE needs the source to be enabled by a human (never here).
    CONDITIONAL additionally needs every condition satisfied. INELIGIBLE and UNKNOWN are never usable."""
    cls = assessment["classification"]
    if cls == ELIGIBLE:
        return bool(enabled)
    if cls == CONDITIONAL:
        return bool(enabled and conditions_satisfied)
    return False


def _pin_ok(pin):
    return bool(pin) and (bool(COMMIT_RE.match(pin.get("commit") or "")) or bool(HASH_RE.match(pin.get("content_sha256") or "")))


def observation(kind, location, text, commit=None, version=None, synthetic=False, extra=None):
    """Build a pinned observation from text the caller holds. A commit pin or the content hash is always recorded."""
    if kind not in SOURCE_KINDS:
        raise SourceCoverageError("unknown source kind %r" % kind)
    if commit is not None and not COMMIT_RE.match(commit):
        raise SourceCoverageError("commit pin must be 40 hex characters")
    if not location:
        raise SourceCoverageError("location is required")
    return {"kind": kind, "location": location, "version": version, "commit": commit, "content_sha256": sha256_text(text or ""),
            "line_count": len((text or "").splitlines()), "synthetic": bool(synthetic), "text": text or "", **(extra or {})}


def release_notes_observation(release, repo, synthetic=False):
    """A Release object body. The pin is the content hash and the tag; the body is not a repository file, so no commit is claimed."""
    return observation("RELEASE_NOTES", "%s/releases/tags/%s" % (repo, release["tag_name"]), release.get("body") or "", version=release["tag_name"],
                       synthetic=synthetic, extra={"target_commitish": release.get("target_commitish")})


def readme_observation(repo, path, commit, text, version=None, synthetic=False):
    return observation("README", "%s/%s@%s" % (repo, path, commit), text, commit=commit, version=version, synthetic=synthetic)


def implementation_observation(repo, path, commit, text, version=None, synthetic=False):
    return observation("IMPLEMENTATION", "%s/%s@%s" % (repo, path, commit), text, commit=commit, version=version, synthetic=synthetic)


def docs_observation(url, text, version=None, synthetic=False):
    """A documentation page. No commit exists; only the content hash pins it, and the page may change without a version change."""
    return observation("OFFICIAL_DOCS", url, text, version=version, synthetic=synthetic)


def issue_observation(repo, number, kind, text, updated_at, synthetic=False):
    """An Issue or PR. Mutable and user-written: the hash and updated_at pin the state read."""
    return observation("ISSUE_PR", "%s/%s/%d" % (repo, "pull" if kind == "pr" else "issues", number), text, synthetic=synthetic,
                       extra={"updated_at": updated_at})


def is_evidence_grade(obs):
    """Pinned and not synthetic. Synthetic observations demonstrate the design only."""
    return _pin_ok({"commit": obs.get("commit"), "content_sha256": obs.get("content_sha256")}) and not obs.get("synthetic")


def quote(obs, start, end, limit=QUOTE_LIMIT):
    """A quote of at most `limit` characters with its hash and the pin. Longer ranges are refused, never silently cut."""
    if end - start > limit:
        raise SourceCoverageError("quote of %d characters exceeds the limit of %d" % (end - start, limit))
    text = obs["text"][start:end]
    return {"location": obs["location"], "commit": obs.get("commit"), "content_sha256": obs["content_sha256"], "quote": text,
            "quote_sha256": sha256_text(text)}


def detect_change(previous, current):
    """Update detection on the pin: same location with a different hash or commit is a change that needs re-assessment."""
    if previous["location"] != current["location"] and previous["kind"] == current["kind"] and previous.get("version") != current.get("version"):
        return "DIFFERENT_LOCATION"
    if previous["content_sha256"] != current["content_sha256"] or previous.get("commit") != current.get("commit"):
        return "CHANGED"
    return "UNCHANGED"


def resolve(topic, statements, required_kinds=(), negative=False):
    """Resolve one topic from statements of different source kinds.

    statements: [{"kind", "value", "usable": bool, "location": str, "version": str|None}], value is any string or SILENT.
    required_kinds: source kinds that must have been read (usable) before a negative claim may stand.
    negative: the candidate claim says that something is absent or does not apply.
    Returns {"topic","status": RESOLVED|REVIEW|UNKNOWN,"value","reason","sides","ignored"}.
    """
    used = [s for s in statements if s.get("usable")]
    ignored = [{"kind": s["kind"], "location": s.get("location"), "why": "source not usable (not enabled, condition open, or class INELIGIBLE/UNKNOWN)"}
               for s in statements if not s.get("usable")]
    out = {"topic": topic, "status": UNKNOWN, "value": None, "reason": "", "sides": used, "ignored": ignored}
    values = sorted({s["value"] for s in used if s["value"] != SILENT})
    versions = {s.get("version") for s in used if s["value"] != SILENT and s.get("version")}
    if len(values) > 1:
        out.update(status=REVIEW, reason="usable sources disagree: %s; no source wins unconditionally" % ", ".join(values))
        return out
    if not values:
        out["reason"] = "no usable source states a value" if not used else "usable sources are silent; silence is not a denial"
        return out
    if len(versions) > 1:
        out.update(status=REVIEW, reason="the statements map to different versions: %s" % ", ".join(sorted(versions)))
        return out
    kinds_read = {s["kind"] for s in used}
    missing = sorted(set(required_kinds) - kinds_read)
    if negative and missing:
        out["reason"] = "a negative claim needs these source kinds read first: %s" % ", ".join(missing)
        return out
    stating = {s["kind"] for s in used if s["value"] != SILENT}
    out.update(status=RESOLVED, value=values[0], corroborated=len(stating) > 1,
               reason="%d usable source kind(s) state the value%s" % (len(stating), "; unread kinds: " + ", ".join(missing) if missing else ""))
    return out
