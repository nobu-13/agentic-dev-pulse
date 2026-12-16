"""Commit-pinned primary sources: fetch, permalinks, hashes, supplements and read-only re-verification.

A git-hosted source (a file in a GitHub repository) is always read with `?ref=<commit SHA>`. The commit comes from the
release tag (the tags source of the package, tag -> commit). Line numbers, line hashes and permalinks are relative to that commit.
Non-git sources (the Release metadata, a future official blog) keep url + retrieved_at + content_sha256 instead.
Python never calls a model here. Reads go through `gh api` GET via the registry endpoint guard only.
"""
import base64
import hashlib
import re
from dataclasses import dataclass

from . import adapters as A
from .util import sha256_text

COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
PATH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,200}$")
SUPPLEMENT_MAX_FILES = 3          # default of supplementary files per bundle (a package may set supplement_max_files)
SUPPLEMENT_MAX_FILES_CEILING = 5  # hard ceiling: no package config may raise the count above this
SUPPLEMENT_MAX_FILE_CHARS = 20000  # characters read from one supplementary file (whole lines)
SUPPLEMENT_MAX_TOTAL_CHARS = 40000
SOURCE_KINDS = ("GIT_FILE", "TAG_META", "RELEASE_META", "WEB")  # WEB: non-git (url + retrieved_at + content_sha256)
GIT_KINDS = ("GIT_FILE",)
NON_GIT_REQUIRED = ("url", "retrieved_at", "content_sha256")
# Reference types of one evidence entry (the four-way distinction of quote-policy.md).
REF_QUOTE, REF_LINK = "QUOTE", "LINK"


class PinError(ValueError):
    pass


def git_blob_sha(raw):
    """Git blob object id of file bytes (sha1 of 'blob <len>\\0' + bytes). Equals the `sha` of the GitHub contents API."""
    return hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()


def line_hash(text):
    """Hash of one whole upstream line (stripped). The line itself is not stored in records."""
    return sha256_text(text.strip())


def range_sha256(texts):
    """Hash of the non-blank lines of a range (stripped, joined by LF). A reference carries it so a validator can show
    that the referenced content was fetched and read at analysis time.

    Exact definition (also in docs/evidence/phase-1.1/content-quality-hardening/range-sha256-definition.md): take the lines of the
    inclusive 1-based range, strip whitespace from each line, DROP the lines that are empty after stripping, join the rest with a single
    LF (no trailing LF), encode as UTF-8, SHA-256, lowercase hex. A range that contains a blank line therefore does not hash the same as
    the plain LF-joined text of the range."""
    return sha256_text("\n".join(t.strip() for t in texts if t.strip()))


def permalink(repo, commit, path, start=None, end=None):
    u = "https://github.com/%s/blob/%s/%s" % (repo, commit, path)
    if start:
        u += "#L%d" % start + ("-L%d" % end if end and end != start else "")
    return u


_PL_RE = re.compile(r"^https://github\.com/([A-Za-z0-9._-]+/[A-Za-z0-9._-]+)/blob/([0-9a-f]{40})/([^#?]+)(?:#L(\d+)(?:-L(\d+))?)?$")


def parse_permalink(url):
    """(repo, commit, path, start, end) of a commit-pinned permalink, or None (branch URLs are not pinned)."""
    m = _PL_RE.match(url or "")
    if not m:
        return None
    s = int(m.group(4)) if m.group(4) else None
    e = int(m.group(5)) if m.group(5) else s
    return m.group(1), m.group(2), m.group(3), s, e


def safe_path(path):
    if not isinstance(path, str) or not PATH_RE.match(path) or ".." in path.split("/") or path.startswith("/") or "//" in path:
        raise PinError("unsafe path: %s" % str(path)[:60])
    return path


def raw_lines(raw):
    """Decode file bytes and split into lines the way GitHub numbers them (LF; CRLF folded). No normalization of blanks."""
    return raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n").split("\n")


@dataclass
class PinnedFile:
    repo: str
    path: str
    commit_sha: str
    blob_sha: str
    raw_sha256: str
    text: str            # decoded file, LF line ends, line numbers = GitHub line numbers
    http_status: int

    @property
    def url(self):
        return permalink(self.repo, self.commit_sha, self.path)

    @property
    def lines(self):
        return self.text.split("\n")


def supplement_file_limit(cfg):
    """Max supplementary files per bundle for a package: its `supplement_max_files`, else the default 3, never above the ceiling."""
    n = (cfg or {}).get("supplement_max_files", SUPPLEMENT_MAX_FILES)
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= SUPPLEMENT_MAX_FILES_CEILING:
        raise PinError("supplement_max_files must be an integer from 1 to %d" % SUPPLEMENT_MAX_FILES_CEILING)
    return n


def source_path_scope(source):
    """Exact repository paths the registry entry allows (final_eligibility.use_scope_paths), or None when the entry declares none."""
    fe = source.get("final_eligibility")
    return list(fe["use_scope_paths"]) if isinstance(fe, dict) and "use_scope_paths" in fe else None


def source_pins(source):
    """{(path, commit): pin} of the registry entry's exact pins (final_eligibility.use_scope_pins), or None when it declares none. A source with
    pins may be read only at a pinned (path, commit), and the bytes read must equal the pinned blob SHA and content SHA-256."""
    fe = source.get("final_eligibility")
    if not isinstance(fe, dict) or "use_scope_pins" not in fe:
        return None
    return {(p["path"], p["commit"]): p for p in fe["use_scope_pins"]}


def allowed_path(source, repo, path, prefixes, exact_paths=()):
    """The registry decides: the path is an exact endpoint of the (eligible) source, or lies under a path prefix that the
    package configuration lists for it (scope of the eligibility decision, e.g. docs/), or is one of the package's
    `supplement_paths` (exact file paths, no prefix semantics; see packages/<id>/package.json supplement_path_note)."""
    safe_path(path)
    scope = source_path_scope(source)
    if scope is not None and path not in scope:  # the registry use scope is final: no prefix, no supplement path widens it
        raise PinError("path %s is outside the use scope of source %s" % (path, source.get("source_id")))
    ep = "repos/%s/contents/%s" % (repo, path)
    if ep in {A._path_only(e) for e in source["endpoints"]}:
        return ep
    if any(path.startswith(p) for p in (prefixes or ()) if p.endswith("/")):
        return ep
    if path in (exact_paths or ()):
        return ep
    raise PinError("path %s is outside the eligible path allowlist" % path)


def fetch_pinned_file(client, source, repo, path, commit_sha, prefixes=(), exact_paths=()):
    """GET contents/<path>?ref=<commit SHA> through the endpoint guard. Returns PinnedFile. Raises A.AdapterError or PinError."""
    if not COMMIT_RE.match(commit_sha or ""):
        raise PinError("commit must be a full 40 hex SHA")
    ep = allowed_path(source, repo, path, prefixes, exact_paths)
    pins = source_pins(source)
    pin = None
    if pins is not None:  # refused before any request: only a pinned (path, commit) of this source may be read
        pin = pins.get((path, commit_sha))
        if pin is None:
            raise PinError("%s at %s is not a pinned file of source %s" % (path, commit_sha[:8], source.get("source_id")))
    guard = A.EndpointGuard(client, {**source, "endpoints": list(source["endpoints"]) + [ep]})
    resp = guard.get("%s?ref=%s" % (ep, commit_sha))
    d = resp.json()
    try:
        raw = base64.b64decode(d["content"])
        raw.decode("utf-8")
    except (KeyError, TypeError, ValueError):
        raise A.AdapterError("PARSE_ERROR", "FILE_SHAPE", resp.status)
    blob = git_blob_sha(raw)
    if not isinstance(d.get("sha"), str) or d["sha"] != blob:
        raise PinError("blob sha reported by the API is missing or differs from the content read")
    if pin is not None and (blob != pin["blob_sha"] or hashlib.sha256(raw).hexdigest() != pin["content_sha256"]):
        raise PinError("%s at %s differs from its pin (blob or content SHA-256); stop and re-check the pin" % (path, commit_sha[:8]))
    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return PinnedFile(repo, path, commit_sha, blob, hashlib.sha256(raw).hexdigest(), text, resp.status)


def tag_commit(collection, version):
    """Commit SHA of the tag named `version` from the tags source (candidates of kind tag), or None."""
    for m in collection.candidates:
        c = m.candidate
        if c.kind == "tag" and c.version == version and getattr(c, "commit_sha", None):
            return c.commit_sha
    return None


def parse_supplement(arg):
    """`PATH@COMMIT[:START-END]` -> (path, commit or 'release', start, end). COMMIT is a full SHA or the word `release`
    (the analyzed release's own commit). A supplement is evidence about one release, so it is read at that release's commit."""
    m = re.match(r"^([^@:]+)@([0-9a-f]{40}|release)(?::(\d+)-(\d+))?$", arg or "")
    if not m:
        raise PinError("--supplement must look like PATH@<40-hex commit or 'release'>[:START-END]: %s" % str(arg)[:80])
    path = safe_path(m.group(1))
    s, e = (int(m.group(3)), int(m.group(4))) if m.group(3) else (None, None)
    if s is not None and not 1 <= s <= e:
        raise PinError("bad line range in --supplement")
    return path, m.group(2), s, e


def build_supplement(pf, sid, idx, start=None, end=None, max_chars=SUPPLEMENT_MAX_FILE_CHARS):
    """Bundle entry for one supplementary file: whole non-blank lines (optionally a range), capped by characters.
    Lines live only in the temp bundle. `truncated` is true when the cap stopped the read."""
    lines, used, out, truncated = pf.lines, 0, [], False
    lo, hi = (start or 1), (end or len(lines))
    for n in range(lo, min(hi, len(lines)) + 1):
        t = lines[n - 1].strip()
        if not t:
            continue
        if used + len(t) + 1 > max_chars:
            truncated = True
            break
        used += len(t) + 1
        out.append({"ref_id": "s%d-L%d" % (idx, n), "file_line": n, "text": t, "line_sha256": sha256_text(t)})
    if not out:
        raise PinError("supplement %s has no readable lines in the requested range" % pf.path)
    return {"source_label": "s%d" % idx, "source_id": sid, "source_kind": "GIT_FILE", "repo": pf.repo, "path": pf.path,
            "commit_sha": pf.commit_sha, "blob_sha": pf.blob_sha, "raw_sha256": pf.raw_sha256, "url": pf.url,
            "first_line": out[0]["file_line"], "last_line": out[-1]["file_line"], "chars": used,
            "total_lines": len(lines), "truncated": truncated, "lines": out}


# ----------------------------------------------------------------------------------------------- re-verification

def version_section(lines, version):
    """(first, last) 1-based file lines of the CHANGELOG section `## [version]`, or None."""
    if not version:
        return None
    rx = re.compile(r"^##\s+\[?v?%s\]?(\s|$)" % re.escape(version.lstrip("v")))
    start = next((i for i, ln in enumerate(lines) if rx.match(ln)), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return start + 1, end


def verify_reference(ref, pinned_text_lines, section=None):
    """Read-only check of one stored evidence reference against the file lines of its commit.
    Returns {status, detail, ...}. status: MATCH, LINE_SHIFTED, HASH_MISMATCH, HASH_AMBIGUOUS, QUOTE_NOT_IN_LINE, NO_LINE_DATA.
    `correct_file_line` is the line (at this commit) whose hash equals the stored line hash. When the same line text occurs in
    several places, `section` ((first, last) of the version's own section) decides; a line outside the section never counts."""
    ln, h, q = ref.get("file_line"), ref.get("source_line_sha256"), ref.get("excerpt")
    if not h or ln is None:
        return {"status": "NO_LINE_DATA", "detail": "reference has no file_line or source_line_sha256"}
    hits = [i + 1 for i, t in enumerate(pinned_text_lines) if t.strip() and line_hash(t) == h]
    res = {"stored_file_line": ln, "hash_hits": hits}
    use = [x for x in hits if section[0] <= x <= section[1]] if section else hits
    if section and hits and not use:
        res.update(status="HASH_MISMATCH", correct_file_line=None, detail="the line exists only outside this version's section (lines %s)" % hits[:5])
        return res
    if ln in use:
        res.update(status="MATCH", correct_file_line=ln, detail="line and hash match at the pinned commit")
    elif len(use) == 1:
        res.update(status="LINE_SHIFTED", correct_file_line=use[0], detail="line text found at line %d, not %d" % (use[0], ln))
    elif not use:
        res.update(status="HASH_MISMATCH", correct_file_line=None, detail="no line at the pinned commit has the stored line hash")
        return res
    else:
        res.update(status="HASH_AMBIGUOUS", correct_file_line=None, detail="several lines in the section share the hash: %s" % use[:5])
        return res
    line = pinned_text_lines[res["correct_file_line"] - 1]
    if q is not None and q not in line:
        res.update(status="QUOTE_NOT_IN_LINE", detail="stored quote is not verbatim in the line at the pinned commit")
    return res


def reference_path(ref):
    """Repository path a stored evidence reference points at: the explicit field, or the legacy locator prefix, else None (metadata)."""
    if ref.get("path"):
        return ref["path"]
    loc = str(ref.get("locator") or "")
    head = loc.split(":", 1)[0]
    return head if head.endswith(".md") and "/" not in head.replace("docs/", "") else None


def verify_detail(detail, pin_for, read_file, repo=None):
    """Read-only re-verification of every evidence reference of one site-data detail (or a bare record).
    pin_for(update_id, ref) -> commit SHA or None. read_file(commit, path) -> (lines list, blob_sha or None) or raises.
    Returns a list of result dicts (one per reference). Nothing is written and nothing is regenerated."""
    rec = detail.get("record", detail)
    uid = rec["update_id"]
    out = []
    for ref in rec.get("evidence_references") or []:
        base = {"update_id": uid, "ref_id": ref.get("ref_id"), "reference_type": ref.get("reference_type") or "QUOTE"}
        path = reference_path(ref)
        if path is None:
            out.append({**base, "status": "NON_GIT", "detail": "metadata reference (url + retrieved_at + content_sha256 are kept)"})
            continue
        commit = ref.get("source_commit_sha") or pin_for(uid, ref)
        if not commit:
            out.append({**base, "status": "NO_PIN", "detail": "no commit known for this reference (give --pin %s=<commit>)" % uid})
            continue
        try:
            lines, blob = read_file(commit, path)
        except (A.AdapterError, PinError, OSError, ValueError) as e:
            out.append({**base, "status": "FETCH_FAILED", "detail": str(getattr(e, "message_code", None) or e)[:100], "commit": commit})
            continue
        if ref.get("reference_type") == REF_LINK:
            a, b = ref.get("line_start"), ref.get("line_end")
            rng = [t for t in lines[(a or 1) - 1:(b or 0)] if t.strip()] if a and b else []
            ok = bool(rng) and range_sha256(rng) == ref.get("range_sha256")
            r = {"status": "MATCH" if ok else "HASH_MISMATCH", "detail": "range hash %s" % ("matches" if ok else "differs at the pinned commit")}
        else:
            r = verify_reference(ref, lines, version_section(lines, rec.get("version")) if path == "CHANGELOG.md" else None)
        r.update(base, commit=commit, path=path, blob_sha=blob)
        if ref.get("blob_sha") and blob and ref["blob_sha"] != blob:
            r.update(status="BLOB_MISMATCH", detail="stored blob_sha differs from the file at the pinned commit")
        cl = r.get("correct_file_line")
        if cl:
            r["permalink"] = permalink(ref.get("repo") or repo, commit, path, cl) if (ref.get("repo") or repo) else None
        out.append(r)
    return out


def summarize(results):
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return counts
