"""Evidence protection for docs/evidence (phase-1 is frozen, phase-2 is append-only through a ledger).

Design: docs/design/phase-2/wp1-1/evidence-design-phase2.md. Plan and deviations: docs/design/phase-2/wp2b/implementation-plan.md.

Standard library only, no network. `check_evidence(root, manifest, phase1_prefixes, ...)` takes an explicit root so tests can run on a
temporary tree. It returns a `Result` with `violations` (list of (code, detail), codes are stable) and `warnings` (strings).
Git is optional: when git or the history is missing, the git based checks are skipped with a warning and every filesystem based check
still runs (CI uses shallow clones).

Two protections work without git history, because CI checks out a shallow clone:
* The phase-1 extended manifest (`docs/evidence/phase-2/wp2b/phase1-extended-manifest.json`) lists the blob sha of every tracked phase-0 and
  phase-1 file that the original past-evidence manifest does not cover. When the file is present, each listed file must exist, be a regular
  file and match. The extended manifest is itself a ledger entry, and its blob sha is pinned in the tests.
* `frozen_entries` (path to sha, pinned in the tests) must appear unchanged in the ledger, which replaces the history comparison when no
  history is available.
In a shallow clone the guard also adds an explicit warning, so the missing history checks are never silent.

Limits, stated honestly:
* The 200 character quote limit of the WP1 content rules is a review gate. It is NOT enforced here. `content_problems` only checks
  that a phase-2 file is UTF-8 text without NUL bytes and without well known secret patterns.
* The guard cannot stop someone who edits the guard, its tests and the pinned constants in one change. That shows up as a diff in
  pinned files and in the ledger history, and human review of that diff is the final control.
"""
from __future__ import annotations

import json
import os
import re
import stat
import subprocess
import unicodedata
from dataclasses import dataclass, field

from adp.pinning import git_blob_sha

EVIDENCE_DIR = "docs/evidence"
PHASE2_ROOT = "docs/evidence/phase-2/"
LEDGER_PATH = "docs/evidence/phase-2/ledger.json"
LEDGER_SCHEMA = "adp-evidence-ledger/v1"
EXTENDED_MANIFEST_PATH = "docs/evidence/phase-2/wp2b/phase1-extended-manifest.json"
EXTENDED_SCHEMA = "adp-phase1-extended-manifest/v1"
FROZEN_ROOTS = ("docs/evidence/phase-0/", "docs/evidence/phase-1/")
WP_ID_RE = re.compile(r"wp[0-9]+[a-z]?(-[0-9]+)?")
COMPONENT_RE = re.compile(r"[A-Za-z0-9._-]+")
SHA_RE = re.compile(r"[0-9a-f]{40}")
ALLOWED_EXT = (".json", ".md", ".txt", ".csv")
MAX_FILE_BYTES = 1024 * 1024
MAX_PATH_LEN = 200
GIT_TIMEOUT = 60
SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\b(?:ghp|gho)_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"aws_secret_access_key", re.I),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{21,}"),
)


@dataclass
class Result:
    violations: list = field(default_factory=list)
    warnings: list = field(default_factory=list)

    @property
    def codes(self):
        return {c for c, _ in self.violations}

    def add(self, code, detail=""):
        if (code, detail) not in self.violations:
            self.violations.append((code, detail))


# ---------------------------------------------------------------- git helpers

def _git(root, *args):
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        return subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, timeout=GIT_TIMEOUT, env=env)
    except (OSError, subprocess.SubprocessError):
        return None


def _git_ok(p):
    return p is not None and p.returncode == 0


def _git_usable(root):
    p = _git(root, "rev-parse", "--show-toplevel")
    if not _git_ok(p):
        return False
    top = p.stdout.decode("utf-8", "replace").strip()
    return os.path.realpath(top) == os.path.realpath(str(root))


def _blob_at(root, rev, path):
    p = _git(root, "cat-file", "blob", "%s:%s" % (rev, path))
    return p.stdout if _git_ok(p) else None


# ---------------------------------------------------------------- pure rules

def validate_phase2_path(path):
    """Return the list of problem codes for a phase-2 evidence path (empty list means valid)."""
    if not isinstance(path, str) or not path:
        return ["PATH_INVALID"]
    if "\\" in path or "\0" in path or path.startswith("/") or unicodedata.normalize("NFC", path) != path:
        return ["PATH_INVALID"]
    parts = path.split("/")
    for c in parts:
        if c in ("", ".", "..") or c.startswith(".") or not COMPONENT_RE.fullmatch(c):
            return ["PATH_INVALID"]
    if len(parts) < 3 or parts[:3] != ["docs", "evidence", "phase-2"]:
        return ["PATH_INVALID"]
    codes = []
    if len(path) > MAX_PATH_LEN:
        codes.append("PATH_TOO_LONG")
    rest = parts[3:]
    if rest == ["ledger.json"]:
        pass
    elif len(rest) >= 2 and WP_ID_RE.fullmatch(rest[0]):
        pass
    else:
        codes.append("WP_DIR_INVALID")
    if os.path.splitext(parts[-1])[1] not in ALLOWED_EXT:
        codes.append("EXT_NOT_ALLOWED")
    return codes


def content_problems(path, raw):
    """Return problem strings for the bytes of a phase-2 file (UTF-8 text, no NUL, no well known secret patterns)."""
    if b"\0" in raw:
        return ["%s: NUL byte" % path]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ["%s: not valid UTF-8" % path]
    return ["%s: secret pattern %s" % (path, p.pattern) for p in SECRET_PATTERNS if p.search(text)]


def _no_duplicates(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate key %r" % k)
        d[k] = v
    return d


def parse_ledger(raw):
    """Return (entries dict or None, problems list). Duplicate keys, unknown keys and bad shas are problems."""
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (ValueError, UnicodeDecodeError) as e:
        return None, ["not parseable: %s" % e]
    if not isinstance(data, dict) or set(data) != {"schema", "entries"}:
        return None, ["top level must be an object with exactly the keys schema and entries"]
    if data["schema"] != LEDGER_SCHEMA or not isinstance(data["entries"], dict):
        return None, ["schema must be %s and entries an object" % LEDGER_SCHEMA]
    problems = []
    for p, sha in data["entries"].items():
        if not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            problems.append("bad sha for %r" % (p,))
    return (None if problems else data["entries"]), problems


def parse_extended_manifest(raw):
    """Return (files dict or None, problems list) for the phase-1 extended manifest."""
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (ValueError, UnicodeDecodeError) as e:
        return None, ["not parseable: %s" % e]
    if not isinstance(data, dict) or data.get("schema") != EXTENDED_SCHEMA or not isinstance(data.get("files"), dict):
        return None, ["schema must be %s and files an object" % EXTENDED_SCHEMA]
    problems = []
    for p, sha in data["files"].items():
        parts = p.split("/") if isinstance(p, str) else []
        if (not parts or not p.startswith(FROZEN_ROOTS) or "\\" in p or any(c in ("", ".", "..") for c in parts)):
            problems.append("bad path %r" % (p,))
        elif not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            problems.append("bad sha for %r" % (p,))
    if isinstance(data.get("file_count"), int) and data["file_count"] != len(data["files"]):
        problems.append("file_count does not match files")
    return (None if problems else data["files"]), problems


def porcelain_violations(entries, manifest_paths, ledger_path=LEDGER_PATH):
    """entries: list of (xy, path, orig_path_or_None) from `git status --porcelain -z`. Returns [(code, detail)]."""
    out = []
    for xy, path, orig in entries:
        for p in (path, orig):
            if p is not None and p in manifest_paths:
                out.append(("PORCELAIN_PHASE1", "%s %s" % (xy, p)))
        for p in (path, orig):
            if p is None or not p.startswith(PHASE2_ROOT):
                continue
            x, y = xy[0], xy[1]
            if xy == "??":
                continue
            allowed = (xy in ("A ", "AM", " A")) if p != ledger_path else (x in " AM" and y in " AM")
            if not allowed:
                out.append(("PORCELAIN_PHASE2", "%s %s" % (xy, p)))
    return out


def parse_porcelain_z(raw):
    """Parse `git status --porcelain -z` output (bytes). Rename and copy records carry a second path."""
    recs = raw.decode("utf-8", "surrogateescape").split("\0")
    out, i = [], 0
    while i < len(recs):
        r = recs[i]
        i += 1
        if len(r) < 4:
            continue
        xy, path, orig = r[:2], r[3:], None
        if xy[0] in "RC" or xy[1] in "RC":
            orig = recs[i] if i < len(recs) else None
            i += 1
        out.append((xy, path, orig))
    return out


def git_porcelain_violations(root, manifest_paths):
    p = _git(root, "status", "--porcelain", "-z", "--untracked-files=all", "--", EVIDENCE_DIR)
    if not _git_ok(p):
        return None
    return porcelain_violations(parse_porcelain_z(p.stdout), manifest_paths)


# ---------------------------------------------------------------- filesystem walk

def _walk(root):
    """Yield (rel, lstat_result) for every entry under docs/evidence without following links."""
    base = os.path.join(str(root), *EVIDENCE_DIR.split("/"))
    try:
        st = os.lstat(base)
    except OSError:
        return
    if not stat.S_ISDIR(st.st_mode):
        yield EVIDENCE_DIR, st
        return
    for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
        for name in sorted(dirnames) + sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, str(root)).replace(os.sep, "/")
            try:
                yield rel, os.lstat(full)
            except OSError:
                continue


def _compare(old, new, label, res):
    for p, sha in old.items():
        if p not in new:
            res.add("LEDGER_ENTRY_REMOVED", "%s (%s)" % (p, label))
        elif new[p] != sha:
            res.add("LEDGER_ENTRY_CHANGED", "%s (%s)" % (p, label))


def _history_checks(root, ledger_state, entries, base_refs, res):
    head = _git(root, "rev-parse", "--verify", "-q", "HEAD^{commit}")
    if not _git_ok(head):
        res.warnings.append("git HEAD not available: ledger history check skipped")
        return
    shallow = _git(root, "rev-parse", "--is-shallow-repository")
    if _git_ok(shallow) and shallow.stdout.strip() == b"true":
        res.warnings.append("shallow repository: ledger history rules (removed or changed entries, history rewrite) are not enforced; "
                            "the pinned frozen entries and the phase-1 extended manifest still are. Fetch full history (fetch-depth: 0) to enforce them")
    work = entries if entries is not None else {}
    head_raw = _blob_at(root, "HEAD", LEDGER_PATH)
    if head_raw is not None and ledger_state != "ok":
        res.add("LEDGER_MISSING", "HEAD has %s but the working tree does not" % LEDGER_PATH)
    if head_raw is not None:
        old, probs = parse_ledger(head_raw)
        if old is None:
            res.warnings.append("ledger at HEAD is not parseable: %s" % "; ".join(probs))
        else:
            _compare(old, work, "HEAD", res)
    base = None
    for ref in base_refs:
        if _git_ok(_git(root, "rev-parse", "--verify", "-q", ref + "^{commit}")):
            mb = _git(root, "merge-base", "HEAD", ref)
            base = mb.stdout.decode().strip() if _git_ok(mb) and mb.stdout.strip() else ref
            break
    if base is None:
        res.warnings.append("base ref not available")
    else:
        raw = _blob_at(root, base, LEDGER_PATH)
        if raw is not None:
            old, probs = parse_ledger(raw)
            if old is None:
                res.warnings.append("ledger at base ref is not parseable: %s" % "; ".join(probs))
            else:
                _compare(old, work, "base ref", res)
    revs = _git(root, "rev-list", "--first-parent", "--reverse", "HEAD", "--", LEDGER_PATH)
    if not _git_ok(revs):
        res.add("GIT_COMMAND_FAILED", "rev-list")
        return
    prev, existed = None, False
    for rev in revs.stdout.decode().split():
        raw = _blob_at(root, rev, LEDGER_PATH)
        if raw is None:
            if existed:
                res.add("LEDGER_REMOVED_IN_HISTORY", rev[:12])
            continue
        cur, probs = parse_ledger(raw)
        if cur is None:
            res.warnings.append("ledger at %s is not parseable" % rev[:12])
            continue
        if prev is not None:
            _compare(prev, cur, "history " + rev[:12], res)
        prev, existed = cur, True


# ---------------------------------------------------------------- main entry

def check_evidence(root, manifest, phase1_prefixes, base_refs=("origin/main", "main"), use_git=True, frozen_entries=None):
    """Check docs/evidence under `root`. manifest maps phase-1 path to git blob sha.

    frozen_entries (optional, path to sha): ledger entries that must be present and unchanged. Callers pin them in code, so the check
    needs no git history.
    """
    res = Result()
    prefixes = tuple(phase1_prefixes)
    walked = list(_walk(root))
    manifest_paths = set(manifest)
    extended = {}
    ext_file = os.path.join(str(root), *EXTENDED_MANIFEST_PATH.split("/"))
    if os.path.lexists(ext_file):
        if not stat.S_ISREG(os.lstat(ext_file).st_mode):
            res.add("PHASE1_EXT_INVALID", "%s is not a regular file" % EXTENDED_MANIFEST_PATH)
        else:
            with open(ext_file, "rb") as f:
                ext, probs = parse_extended_manifest(f.read())
            for pr in probs:
                res.add("PHASE1_EXT_INVALID", pr)
            extended = ext or {}
    for path, blob in extended.items():
        if path in manifest:
            continue
        full = os.path.join(str(root), *path.split("/"))
        try:
            ok = stat.S_ISREG(os.lstat(full).st_mode)
        except OSError:
            res.add("PHASE1_MISSING", path)
            continue
        if not ok:
            res.add("PHASE1_MISSING", "%s is not a regular file" % path)
            continue
        with open(full, "rb") as f:
            if git_blob_sha(f.read()) != blob:
                res.add("PHASE1_MODIFIED", path)
    manifest_paths |= set(extended)

    # (a) symlinks, special files, mode bits; (c) collisions
    seen = {}
    for rel, st in walked:
        if stat.S_ISLNK(st.st_mode) or not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
            res.add("SYMLINK_OR_SPECIAL", rel)
        elif stat.S_ISREG(st.st_mode) and st.st_mode & 0o111:
            res.add("MODE_CHANGED", "%s mode %o" % (rel, stat.S_IMODE(st.st_mode)))
        seen.setdefault(unicodedata.normalize("NFC", rel).casefold(), []).append(rel)
    for names in seen.values():
        if len(names) > 1:
            res.add("CASE_COLLISION", " | ".join(sorted(names)))

    # (b) phase-1 manifest
    for path, blob in manifest.items():
        try:
            st = os.lstat(os.path.join(str(root), *path.split("/")))
        except OSError:
            res.add("PHASE1_MISSING", path)
            continue
        if not stat.S_ISREG(st.st_mode):
            res.add("PHASE1_MISSING", "%s is not a regular file" % path)
            continue
        with open(os.path.join(str(root), *path.split("/")), "rb") as f:
            if git_blob_sha(f.read()) != blob:
                res.add("PHASE1_MODIFIED", path)

    # (c) unexpected files and (d) phase-2 path rules
    phase2_files = []
    for rel, st in walked:
        if not stat.S_ISREG(st.st_mode):
            continue
        if rel in manifest_paths:
            continue
        if rel.startswith(PHASE2_ROOT):
            phase2_files.append((rel, st))
            for code in validate_phase2_path(rel):
                res.add(code, rel)
            if st.st_size > MAX_FILE_BYTES:
                res.add("TOO_LARGE", rel)
        elif not rel.startswith(prefixes):
            res.add("UNEXPECTED_FILE", rel)

    # (e) ledger
    ledger_file = os.path.join(str(root), *LEDGER_PATH.split("/"))
    try:
        lst = os.lstat(ledger_file)
        ledger_regular = stat.S_ISREG(lst.st_mode)
    except OSError:
        ledger_regular = False
    entries, ledger_state = None, "missing"
    if ledger_regular:
        with open(ledger_file, "rb") as f:
            entries, probs = parse_ledger(f.read())
        ledger_state = "ok" if entries is not None else "invalid"
        for pr in probs:
            res.add("LEDGER_INVALID", pr)
    others = [(r, s) for r, s in phase2_files if r != LEDGER_PATH]
    if not ledger_regular and (others or any(r == LEDGER_PATH for r, _ in walked)):
        res.add("LEDGER_MISSING", LEDGER_PATH)
    if entries is not None:
        keys = {}
        for p in entries:
            if p == LEDGER_PATH:
                res.add("LEDGER_SELF_ENTRY", p)
                continue
            for code in validate_phase2_path(p):
                res.add(code, "ledger entry %r" % (p,))
            keys.setdefault(unicodedata.normalize("NFC", p).casefold(), []).append(p)
        for names in keys.values():
            if len(names) > 1:
                res.add("CASE_COLLISION", "ledger entries " + " | ".join(sorted(names)))
        by_path = dict(others)
        for rel, st in others:
            if rel not in entries:
                res.add("UNLISTED_PHASE2_FILE", rel)
                continue
            with open(os.path.join(str(root), *rel.split("/")), "rb") as f:
                raw = f.read()
            if git_blob_sha(raw) != entries[rel]:
                res.add("PHASE2_MODIFIED", rel)
        for p in entries:
            if p == LEDGER_PATH or p in by_path:
                continue
            res.add("PHASE2_MISSING", p)
    elif ledger_state == "invalid":
        for rel, _ in others:
            res.add("UNLISTED_PHASE2_FILE", rel)
    if frozen_entries:
        _compare(dict(frozen_entries), entries if entries is not None else {}, "frozen pin", res)

    # (h) content scan
    for rel, st in others:
        if st.st_size > MAX_FILE_BYTES:
            continue
        with open(os.path.join(str(root), *rel.split("/")), "rb") as f:
            for prob in content_problems(rel, f.read()):
                res.add("CONTENT_SCAN", prob)

    # git based checks
    if not use_git:
        return res
    if not _git_usable(root):
        res.warnings.append("git repository not available at root: git based checks skipped")
        return res
    ls = _git(root, "ls-files", "-s", "-z", "--", EVIDENCE_DIR)
    if not _git_ok(ls):
        res.add("GIT_COMMAND_FAILED", "ls-files")
    else:
        for rec in ls.stdout.decode("utf-8", "surrogateescape").split("\0"):
            if not rec:
                continue
            meta, _, path = rec.partition("\t")
            if meta.split(" ")[0] != "100644":
                res.add("MODE_CHANGED", "%s index mode %s" % (path, meta.split(" ")[0]))
    pv = git_porcelain_violations(root, manifest_paths)
    if pv is None:
        res.add("GIT_COMMAND_FAILED", "status")
    else:
        for code, detail in pv:
            res.add(code, detail)
    _history_checks(root, ledger_state, entries if ledger_state == "ok" else None, base_refs, res)
    return res
