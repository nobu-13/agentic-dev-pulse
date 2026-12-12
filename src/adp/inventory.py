"""Historical inventory of the AI-DLC versions (WP6): a read-only snapshot of Releases metadata, tags and CHANGELOG sections.

Reads only the official repository given by the caller (owner/name), through the GitHub REST API on api.github.com only: the Releases LIST
(metadata fields only; the body field is never read or stored), the tags list (tag -> commit SHA) and CHANGELOG.md at each candidate
commit (GET /repos/<repo>/contents/CHANGELOG.md?ref=<commit>, the git blob SHA of the decoded content is verified). No README, no other
path. The first 403 or 429 stops every later request of the run and records when requests may resume. Python never calls a model here.

Completeness rule: a snapshot is COMPLETE only when every page of both lists was read, no page cap was hit, no request failed and
every CHANGELOG read that was required returned either content or a definite 404. Anything else makes it INCOMPLETE with reasons.

Classification of one version (all from objective metadata):
  FORMAL_RELEASE          a published, non-draft, non-prerelease Release exists for the tag
  PRERELEASE              Release marked prerelease, or (no Release) the tag has a prerelease suffix. Inventoried, never adopted here.
  DRAFT                   a draft Release (visible only with authenticated access; unauthenticated runs cannot list drafts)
  TAG_ONLY_FORMAL_CANDIDATE  tag without Release whose name is a plain stable version (vX.Y.Z)
  TAG_ONLY_UNKNOWN        tag without Release whose formality cannot be judged from its name: UNKNOWN, never guessed
Access: OBTAINABLE (commit known) or UNOBTAINABLE (no tag/commit for the version).
"""
import base64
import binascii
import json
import re
import time
from datetime import datetime, timezone
from urllib import error, request
from urllib.parse import urlsplit

from . import adapters as A
from . import pinning as PIN
from .util import iso, sha256_text

SCHEMA = "adp-inventory/v1"
API = "https://api.github.com/"
ALLOWED_HOSTS = ("api.github.com",)
CHANGELOG_PATH = "CHANGELOG.md"  # the only repository file this module reads
DEFAULT_MAX_PAGES = 50
STABLE_RE = re.compile(r"^v?\d+\.\d+\.\d+$")
BREAKING_RE = re.compile(r"breaking", re.I)
FEATURE_HEAD_RE = re.compile(r"^#{2,4}\s*(added|features?|new features?)\b", re.I)
BULLET_RE = re.compile(r"^\s*[-*+]\s+\S")
HEAD_RE = re.compile(r"^#{2,4}\s")
CLASSES = ("FORMAL_RELEASE", "PRERELEASE", "DRAFT", "TAG_ONLY_FORMAL_CANDIDATE", "TAG_ONLY_UNKNOWN")
RELEASE_FIELDS = ("tag_name", "published_at", "prerelease", "draft", "html_url")  # the body field is deliberately absent


class InventoryError(ValueError):
    pass


class UrllibFetch:
    """https GET only, to api.github.com. Returns adapters.Response (headers lower-cased).
    Network failures raise AdapterError("NETWORK", ...). HTTP error statuses are returned as responses."""

    def __init__(self, timeout=30, user_agent="agentic-dev-pulse-inventory", min_interval_s=1.0, clock=time.monotonic, sleep=time.sleep):
        self.timeout, self.ua = timeout, user_agent
        self.min_interval_s, self.clock, self.sleep, self._last = min_interval_s, clock, sleep, None

    def _pace(self):
        if self._last is not None and self.min_interval_s > 0:
            wait = self.min_interval_s - (self.clock() - self._last)
            if wait > 0:
                self.sleep(wait)

    def __call__(self, url):
        u = urlsplit(url)
        if u.scheme != "https" or (u.hostname or "").lower() not in ALLOWED_HOSTS:
            raise A.AdapterError("CLIENT_REFUSED", "HOST_NOT_ALLOWED")
        req = request.Request(url, headers={"User-Agent": self.ua, "Accept": "application/vnd.github+json"})
        self._pace()
        try:
            with request.urlopen(req, timeout=self.timeout) as r:  # noqa: S310 (scheme and host checked above)
                return A.Response(r.status, r.read(), {k.lower(): v for k, v in r.headers.items()})
        except error.HTTPError as e:
            return A.Response(e.code, b"", {k.lower(): v for k, v in (e.headers or {}).items()})
        except (error.URLError, OSError, TimeoutError):
            raise A.AdapterError("NETWORK", "FETCH_FAILED")
        finally:
            self._last = self.clock()


class _StopOnRestriction:
    """Wraps a fetch. After the first 403 or 429 no further request is made (it raises instead) and the resume time is recorded."""

    def __init__(self, fetch, now):
        self.fetch, self.now, self.stop = fetch, now, None

    def __call__(self, url):
        if self.stop:
            raise A.AdapterError("ACCESS_RESTRICTED", "STOPPED_AFTER_HTTP_%d" % self.stop["status"], self.stop["status"])
        resp = self.fetch(url)
        if resp.status in (403, 429):
            info = A.resume_info(resp.headers, self.now.timestamp())
            self.stop = {"status": resp.status, "resume_at_epoch": info["resume_at_epoch"], "resume_source": info["source"],
                         "resume_at": iso(datetime.fromtimestamp(info["resume_at_epoch"], timezone.utc)) if info["resume_at_epoch"] is not None else None}
        return resp


def list_all(fetch, repo, name, max_pages=DEFAULT_MAX_PAGES):
    """All pages of /repos/<repo>/<name>. Returns (items, problems). `problems` is empty only when the last page had no rel=next."""
    items, problems, pages = [], [], 0
    url = "%srepos/%s/%s?per_page=100" % (API, repo, name)
    while url:
        try:
            resp = fetch(url)
        except A.AdapterError as e:
            return items, ["%s: page %d failed (%s)" % (name, pages + 1, e)]
        if resp.status != 200:
            return items, ["%s: page %d HTTP %d" % (name, pages + 1, resp.status)]
        try:
            data = resp.json()
        except A.AdapterError:
            return items, ["%s: page %d is not JSON" % (name, pages + 1)]
        if not isinstance(data, list):
            return items, ["%s: page %d is not a list" % (name, pages + 1)]
        items += data
        pages += 1
        try:
            nxt = A.next_link(resp.headers)
        except A.AdapterError as e:
            return items, ["%s: %s" % (name, e)]
        if not nxt:
            return items, problems
        if pages >= max_pages:
            return items, ["%s: page cap %d reached with more pages available" % (name, max_pages)]
        if A._rate_remaining(resp.headers) == 0:
            return items, ["%s: rate limit exhausted after page %d" % (name, pages)]
        url = API + nxt
    return items, problems


def norm_version(name):
    return str(name or "").strip().lstrip("vV")


def section_facts(text, version):
    """Objective facts about the CHANGELOG section of `version`. None when the file has no such section."""
    lines = text.replace("\r\n", "\n").split("\n")
    sec = PIN.version_section(lines, version)
    if not sec:
        return None
    body = lines[sec[0]:sec[1]]  # lines after the heading, up to the next "## "
    sub = [ln for ln in body if ln.strip()]
    feat, in_feat = 0, False
    for ln in body:
        if HEAD_RE.match(ln):
            in_feat = bool(FEATURE_HEAD_RE.match(ln))
        elif in_feat and BULLET_RE.match(ln):
            feat += 1
    return {"first_line": sec[0], "last_line": sec[1], "nonblank_lines": len(sub),
            "bullets": sum(1 for ln in body if BULLET_RE.match(ln)), "feature_bullets": feat,
            "breaking_marker": any(BREAKING_RE.search(ln) for ln in body),
            "section_sha256": sha256_text("\n".join(ln.strip() for ln in body if ln.strip()))}


def classify(tag, release, commit):
    """(class, reason). Evidence: Release flags first, then the tag name for tag-only versions."""
    if release is not None:
        if release.get("draft"):
            return "DRAFT", "Release is a draft"
        if release.get("prerelease"):
            return "PRERELEASE", "Release is marked prerelease"
        return "FORMAL_RELEASE", "published non-prerelease Release exists"
    if A.PRERELEASE_TAG_RE.match(tag):
        return "PRERELEASE", "tag without Release has a prerelease suffix (tag name only)"
    if STABLE_RE.match(tag):
        return "TAG_ONLY_FORMAL_CANDIDATE", "tag without Release, plain stable version name; formality not confirmed by a Release"
    return "TAG_ONLY_UNKNOWN", "tag without Release and the name does not show formality: UNKNOWN"


def build_snapshot(fetch, now, repo, max_pages=DEFAULT_MAX_PAGES):
    """Fetch everything and build the snapshot. `fetch(url) -> adapters.Response` is injectable. Never raises for fetch problems:
    they make the snapshot INCOMPLETE."""
    problems = []
    fetch = _StopOnRestriction(fetch, now)
    releases, p = list_all(fetch, repo, "releases", max_pages)
    problems += p
    tags, p = list_all(fetch, repo, "tags", max_pages)
    problems += p
    rel_by, dup = {}, []
    for r in releases:
        t = r.get("tag_name")
        if not isinstance(t, str):
            problems.append("a Release has no tag_name")
            continue
        if t in rel_by:
            dup.append(t)
        rel_by.setdefault(t, {k: r.get(k) for k in RELEASE_FIELDS})
    tag_by = {}
    for t in tags:
        n, c = t.get("name"), (t.get("commit") or {}).get("sha")
        if isinstance(n, str):
            if n in tag_by:
                dup.append(n)
            tag_by.setdefault(n, c if isinstance(c, str) and PIN.COMMIT_RE.match(c) else None)
    names = sorted(set(rel_by) | set(tag_by))
    groups = {}
    for n in names:
        groups.setdefault(norm_version(n), []).append(n)
    versions, cl_cache = [], {}
    for n in names:
        rel, commit = rel_by.get(n), tag_by.get(n)
        cls, why = classify(n, rel, commit)
        access = "OBTAINABLE" if commit else "UNOBTAINABLE"
        e = {"version": n, "normalized_version": norm_version(n), "classification": cls, "classification_reason": why,
             "access": access, "has_release": rel is not None, "has_tag": n in tag_by, "commit_sha": commit,
             "published_at": (rel or {}).get("published_at"), "published_at_source": "RELEASE_METADATA" if (rel or {}).get("published_at") else "UNKNOWN",
             "release_url": (rel or {}).get("html_url"), "duplicate_of": [x for x in groups[norm_version(n)] if x != n],
             "changelog": {"state": "NOT_CHECKED", "reason": None}, "section": None}
        if access == "UNOBTAINABLE":
            e["unobtainable_reason"] = "no tag with a commit SHA for this version" if n not in tag_by else "tag has no readable commit SHA"
        if commit and cls in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE", "TAG_ONLY_UNKNOWN"):
            e["changelog"], e["section"] = _changelog(fetch, repo, n, commit, cl_cache, problems)
        elif commit:
            e["changelog"] = {"state": "NOT_CHECKED", "reason": "prerelease/draft: adoption awaits human judgment, CHANGELOG not read"}
        versions.append(e)
    if fetch.stop:
        problems.append("HTTP %d: requests stopped for this run; resume at %s (%s)" % (
            fetch.stop["status"], fetch.stop["resume_at"] or "UNKNOWN", fetch.stop["resume_source"]))
    status = "COMPLETE" if not problems else "INCOMPLETE"
    snap = {"schema_version": SCHEMA, "repo": repo, "fetched_at": iso(now), "status": status, "problems": problems[:50],
            "sources": {"releases": "GET /repos/%s/releases (metadata fields only, no body)" % repo, "tags": "GET /repos/%s/tags" % repo,
                        "changelog": "GET /repos/%s/contents/CHANGELOG.md?ref=<tag commit> (blob SHA verified)" % repo},
            "release_notes_body_used": False, "readme_used": False, "rate_limit_stop": fetch.stop, "max_pages": max_pages,
            "raw_counts": {"releases_listed": len(releases), "tags_listed": len(tags)}, "duplicate_names": sorted(set(dup)),
            "versions": versions}
    snap["counts"] = counts(snap)
    return snap


def _changelog(fetch, repo, name, commit, cache, problems):
    if commit in cache:
        txt = cache[commit]
    else:
        try:
            r = fetch("%srepos/%s/contents/%s?ref=%s" % (API, repo, CHANGELOG_PATH, commit))
        except A.AdapterError as e:
            problems.append("CHANGELOG at %s: %s" % (commit[:12], e))
            return {"state": "FETCH_FAILED", "reason": "network" if e.kind == "NETWORK" else e.message_code}, None
        if r.status == 404:
            txt = None
        elif r.status == 200:
            try:
                d = r.json()
                raw = base64.b64decode(d["content"], validate=False)
                txt = raw.decode("utf-8")
                if d.get("encoding") != "base64" or d.get("path") != CHANGELOG_PATH or not isinstance(d.get("sha"), str):
                    raise ValueError("shape")
            except (A.AdapterError, KeyError, TypeError, ValueError, binascii.Error):
                problems.append("CHANGELOG at %s is not a readable base64 UTF-8 file response" % commit[:12])
                return {"state": "FETCH_FAILED", "reason": "unreadable response"}, None
            if PIN.git_blob_sha(raw) != d["sha"]:
                problems.append("CHANGELOG at %s: git blob SHA of the content differs from the API sha" % commit[:12])
                return {"state": "FETCH_FAILED", "reason": "blob sha mismatch"}, None
        else:
            problems.append("CHANGELOG at %s HTTP %d" % (commit[:12], r.status))
            return {"state": "FETCH_FAILED", "reason": "HTTP %d" % r.status}, None
        cache[commit] = txt
    if txt is None:
        return {"state": "ABSENT", "reason": "no CHANGELOG.md at the commit"}, None
    facts = section_facts(txt, norm_version(name))
    if facts is None:
        return {"state": "NO_SECTION", "reason": "CHANGELOG.md exists, no section for this version"}, None
    return {"state": "SECTION_FOUND", "reason": None, "file_sha256": sha256_text(txt)}, facts


def is_analyzable(v):
    """Obtainable, formal or formal candidate, with a CHANGELOG section for the version."""
    return v["access"] == "OBTAINABLE" and v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE") \
        and v["changelog"]["state"] == "SECTION_FOUND"


def _vkey(v):
    return tuple(int(x) for x in re.findall(r"\d+", v["normalized_version"].split("-")[0])[:4])


def counts(snap):
    vs = snap["versions"]
    formal = [v for v in vs if v["classification"] == "FORMAL_RELEASE"]
    cands = [v for v in vs if v["classification"] == "TAG_ONLY_FORMAL_CANDIDATE"]
    ana = [v for v in vs if is_analyzable(v)]
    obt = [v for v in vs if v["access"] == "OBTAINABLE"]
    stable_obt = sorted([v for v in obt if v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE")], key=_vkey)
    formal_obt = sorted([v for v in obt if v["classification"] == "FORMAL_RELEASE"], key=_vkey)
    return {
        "total_releases": snap["raw_counts"]["releases_listed"], "total_tags": snap["raw_counts"]["tags_listed"],
        "distinct_versions": len(vs), "formal": len(formal),
        "prerelease": sum(v["classification"] == "PRERELEASE" for v in vs), "draft": sum(v["classification"] == "DRAFT" for v in vs),
        "tag_only_formal_candidates": len(cands), "tag_only_unknown": sum(v["classification"] == "TAG_ONLY_UNKNOWN" for v in vs),
        "tag_without_release": sum(v["has_tag"] and not v["has_release"] for v in vs),
        "duplicate_version_groups": len({v["normalized_version"] for v in vs if v["duplicate_of"]}),
        "analyzable": len(ana),
        "metadata_only": sum(1 for v in obt if v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE") and not is_analyzable(v)),
        "unobtainable": sum(v["access"] == "UNOBTAINABLE" for v in vs),
        "without_changelog": sum(v["changelog"]["state"] in ("ABSENT", "NO_SECTION") for v in vs),
        "latest_formal_version": formal_obt[-1]["version"] if formal_obt else None,
        "oldest_obtainable_version": stable_obt[0]["version"] if stable_obt else None,
        "oldest_obtainable_note": "oldest among formal releases and tag-only formal candidates; prereleases are not considered",
    }


def render_report(snap):
    c = snap["counts"]
    rows = [("Total releases (listed)", c["total_releases"]), ("Total tags (listed)", c["total_tags"]), ("Distinct versions", c["distinct_versions"]),
            ("Formal releases", c["formal"]), ("Prereleases", c["prerelease"]), ("Drafts visible", c["draft"]),
            ("Tag-only formal candidates", c["tag_only_formal_candidates"]), ("Tag-only UNKNOWN formality", c["tag_only_unknown"]),
            ("Tags without Release", c["tag_without_release"]), ("Duplicate version groups", c["duplicate_version_groups"]),
            ("Analyzable versions", c["analyzable"]), ("Metadata-only versions", c["metadata_only"]),
            ("Unobtainable versions", c["unobtainable"]), ("Versions without CHANGELOG section", c["without_changelog"]),
            ("Latest formal version", c["latest_formal_version"]), ("Oldest obtainable version", c["oldest_obtainable_version"])]
    out = ["# AI-DLC historical inventory report", "", "- Repository: %s" % snap["repo"], "- Fetched at: %s" % snap["fetched_at"],
           "- Snapshot status: **%s**" % snap["status"], "- Release Notes bodies used: no", "- AI analysis run: no (inventory only)", ""]
    if snap["problems"]:
        out += ["Problems (the snapshot is not complete):", ""] + ["- %s" % p for p in snap["problems"]] + [""]
    out += ["| Item | Value |", "|---|---|"] + ["| %s | %s |" % (k, v) for k, v in rows]
    out += ["", c["oldest_obtainable_note"] + ".", "",
            "Drafts are visible only to authenticated callers. This run was unauthenticated, so the draft count is a lower bound (NOT_MEASURED beyond that).",
            "Prereleases are inventoried; adopting them for publication awaits human judgment (prerelease_policy EXCLUDE_MVP).",
            "Tag-only formal candidates are judged from the tag name only; formality is not confirmed by a Release.",
            "Publication dates exist only for versions with a Release; others are UNKNOWN.", "",
            "## Formal and candidate versions", "", "| Version | Class | Commit | Published | CHANGELOG | Analyzable |", "|---|---|---|---|---|---|"]
    for v in sorted((v for v in snap["versions"] if v["classification"] in ("FORMAL_RELEASE", "TAG_ONLY_FORMAL_CANDIDATE", "TAG_ONLY_UNKNOWN")), key=_vkey, reverse=True):
        out.append("| %s | %s | %s | %s | %s | %s |" % (v["version"], v["classification"], (v["commit_sha"] or "-")[:12], v["published_at"] or "UNKNOWN",
                                                      v["changelog"]["state"], "yes" if is_analyzable(v) else "no"))
    return "\n".join(out) + "\n"


def load_snapshot(path):
    with open(path, encoding="utf-8") as f:
        s = json.load(f)
    if s.get("schema_version") != SCHEMA or not isinstance(s.get("versions"), list):
        raise InventoryError("not an %s snapshot" % SCHEMA)
    return s
