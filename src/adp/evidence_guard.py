"""Evidence protection for docs/evidence (phase-0 and phase-1 are frozen, phase-2 is append-only through a ledger).

Design: docs/design/phase-2/wp1-1/evidence-design-phase2.md, docs/design/phase-2/wp2b-1/design.md (strict mode, freeze, history).
Plans: docs/design/phase-2/wp2b/implementation-plan.md, docs/design/phase-2/wp2b-1/implementation-plan.md.

Standard library only, no network. `check_evidence(root, manifest, phase1_prefixes, ...)` takes an explicit root so tests can run on a
temporary tree. It returns a `Result` with `violations` (list of (code, detail), codes are stable) and `warnings` (strings).

Strict mode (WP2b.1). `strict=None` resolves through `strict_required()`: it is on when GITHUB_ACTIONS=true, CI=true or
ADP_EVIDENCE_STRICT=1, and no variable turns it off. In strict mode every condition that prevents a complete check (git missing or
disabled, HEAD missing, shallow repository, required base ref missing, no merge base, extended manifest missing) is a violation with a
STRICT_* or PHASE1_EXT_MISSING code. With a merge base, both manifests together must equal its phase-0/1 tree (PHASE1_COVERAGE_MISMATCH). Outside strict mode the same conditions are warnings
and `Result.mode` is "LIMITED"; such a result never meets the CI acceptance (`Result.ci_acceptable`). Conditions that are defects rather
than a missing environment (a failing git command, an invalid ledger anywhere in the history or at the base, an invalid manifest, a file
system read error) are violations in both modes.

Phase 0/1 freeze (WP2b.1). Every regular file under docs/evidence outside docs/evidence/phase-2/ must be listed in the past-evidence
manifest or in the phase-1 extended manifest, and git must show no change of a phase-0/1 path against the merge base. The argument
`phase1_prefixes` is accepted for compatibility and grants nothing any more.

Two protections work without git history:
* The phase-1 extended manifest (`docs/evidence/phase-2/wp2b/phase1-extended-manifest.json`) lists the blob sha of every tracked phase-0 and
  phase-1 file that the original past-evidence manifest does not cover. Each listed file must exist, be a regular file and match. The
  extended manifest is itself a ledger entry, and its blob sha is pinned in the tests.
* `frozen_entries` (path to sha, pinned in the tests) must appear unchanged in the ledger.

Limits, stated honestly:
* The 200 character quote limit of the WP1 content rules is a review gate. It is NOT enforced here. `content_problems` only checks
  that a phase-2 file is UTF-8 text without NUL bytes and without well known secret patterns.
* The guard cannot stop someone who edits the guard, its tests and the pinned constants in one change, and it cannot see history that
  was rewritten before it ran. Those are repository rules (docs/design/phase-2/wp2b-1/governance.md).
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
# Phase 1.1 evidence is append-only relative to the merge base: a new file is accepted after its path and content checks, while a file that
# the merge base already has can be neither modified, deleted, replaced nor renamed (PHASE11_CHANGED_VS_BASE). It is NOT a frozen root:
# PHASE1_PREFIXES stays the pinned tuple and grants nothing. A ledger regime (docs/design/phase-2/integration-readiness/evidence-governance-design.md)
# can replace this rule later; this rule is the smallest one that keeps past evidence protected and accepts new evidence.
PHASE11_ROOT = "docs/evidence/phase-1.1/"
P11_SLUG_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
# Ledger files of the Phase 1.1 regime (adp-evidence-ledger/v2, trust anchor candidate). main retired the ledger and the trust anchor from the
# runtime and from CI (history files kept), so this guard only has to stop reporting them as UNEXPECTED_FILE and refuse their deletion or rename.
P11_LEDGER_FILES = ("docs/evidence/ledgers/phase-1.1.json", "docs/evidence/ledgers/trust-anchor.json")
# One dotfile is registered Phase 1.1 evidence (it keeps trailing spaces of *.patch.txt files from tripping git diff --check).
P11_DOTFILES = ("docs/evidence/phase-1.1/content-quality-hardening/phase2-trial/.gitattributes",)
# unified-findings.json (the 530 audit findings) is registered Phase 1.1 evidence larger than the phase-2 limit; content scans skip files above MAX_FILE_BYTES.
P11_MAX_FILE_BYTES = 4 * 1024 * 1024
P11_EXT = (".json", ".md", ".txt", ".csv", ".png", ".mjs", ".log")
WP_ID_RE = re.compile(r"wp[0-9]+[a-z]?(-[0-9]+)?")
COMPONENT_RE = re.compile(r"[A-Za-z0-9._-]+")
SHA_RE = re.compile(r"[0-9a-f]{40}")
ALLOWED_EXT = (".json", ".md", ".txt", ".csv")
MAX_FILE_BYTES = 1024 * 1024
MAX_PATH_LEN = 200
GIT_TIMEOUT = 60
STRICT_ENV = "ADP_EVIDENCE_STRICT"
# CPython bytecode cache. The Phase 1 audit test already ignores "__pycache__" under docs/evidence: running
# scripts/approved_content_register.py loads docs/evidence/phase-1/integrated-content-improvement/revise_candidates.py.txt and writes one.
# `__pycache__/` is git-ignored. Such a file is skipped by the freeze only while it is untracked; a tracked one is UNEXPECTED_FILE.
BYTECODE_RE = re.compile(r"(?:.+/)?__pycache__/[A-Za-z0-9_.-]+\.cpython-[0-9]+(?:\.opt-[12])?\.pyc")
SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\b(?:ghp|gho)_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"aws_secret_access_key", re.I),
    re.compile(r"Bearer\s+[A-Za-z0-9._~+/=-]{21,}"),
)


def strict_required(env=None):
    """True when the check must be complete: GitHub Actions, any CI that sets CI=true, or ADP_EVIDENCE_STRICT=1. Nothing switches it off."""
    env = os.environ if env is None else env
    return (env.get("GITHUB_ACTIONS", "").lower() == "true" or env.get("CI", "").lower() in ("true", "1")
            or env.get(STRICT_ENV, "") == "1")


@dataclass
class Result:
    violations: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    strict: bool = False
    limited: list = field(default_factory=list)  # codes of the checks that could not run (non-strict mode only)

    @property
    def codes(self):
        return {c for c, _ in self.violations}

    @property
    def mode(self):
        """FULL when every check ran, LIMITED when at least one was skipped for a missing environment (non-strict mode only)."""
        return "LIMITED" if self.limited else "FULL"

    @property
    def ci_acceptable(self):
        return self.strict and self.mode == "FULL" and not self.violations

    def add(self, code, detail=""):
        if (code, detail) not in self.violations:
            self.violations.append((code, detail))

    def incomplete(self, code, warning, detail=""):
        """A check could not run. Strict mode: violation `code`. Otherwise: the warning text and a LIMITED result."""
        if self.strict:
            self.add(code, detail or warning)
        else:
            if warning not in self.warnings:
                self.warnings.append(warning)
            if code not in self.limited:
                self.limited.append(code)


# ---------------------------------------------------------------- git helpers

def _env():
    env = {k: v for k, v in os.environ.items()
           if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
                        "GIT_REPLACE_REF_BASE", "GIT_NAMESPACE", "GIT_CEILING_DIRECTORIES")}
    env["GIT_OPTIONAL_LOCKS"] = "0"
    # the real history only: no replace refs, no grafts file, no lazy fetch of missing objects (no network)
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    env["GIT_GRAFT_FILE"] = os.devnull
    env["GIT_NO_LAZY_FETCH"] = "1"
    return env


def full_ref(ref):
    """Fully qualified ref name, so a tag or a local branch named "origin/main" cannot shadow the remote tracking ref."""
    if ref.startswith("refs/"):
        return ref
    return "refs/remotes/" + ref if "/" in ref else "refs/heads/" + ref


def _git(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root)] + list(args), capture_output=True, timeout=GIT_TIMEOUT, env=_env())
    except (OSError, subprocess.SubprocessError):
        return None


def _git_input(root, data, *args):
    try:
        return subprocess.run(["git", "-C", str(root)] + list(args), input=data, capture_output=True, timeout=GIT_TIMEOUT, env=_env())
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


def _ledger_blob_ids(root, commits):
    """Map each commit to the blob id of the ledger in that commit (None when the path is absent).

    Returns (mapping, None) or (None, reason). `cat-file --batch-check` prints "missing" both for an absent path and for a missing object,
    so every "missing" answer is resolved with `ls-tree`, which fails when a commit or tree object is missing and lists the entry when
    only the blob is missing. A missing object is never read as "no ledger".
    """
    if not commits:
        return {}, None
    data = "".join("%s:%s\n" % (c, LEDGER_PATH) for c in commits).encode()
    p = _git_input(root, data, "cat-file", "--batch-check=%(objectname) %(objecttype)")
    if not _git_ok(p):
        return None, "cat-file --batch-check"
    lines = p.stdout.decode("utf-8", "replace").splitlines()
    if len(lines) != len(commits):
        return None, "cat-file --batch-check"
    out = {}
    for c, line in zip(commits, lines):
        parts = line.split()
        if len(parts) == 2 and parts[1] == "blob" and SHA_RE.fullmatch(parts[0]):
            out[c] = parts[0]
            continue
        if len(parts) == 2 and parts[1] != "missing":
            return None, "ledger path in %s is a %s, not a blob" % (c[:12], parts[1])
        lt = _git(root, "ls-tree", "-z", c, "--", LEDGER_PATH)
        if not _git_ok(lt):
            return None, "ls-tree %s (missing commit or tree object)" % c[:12]
        if lt.stdout.strip(b"\0").strip():
            return None, "ledger blob of %s is missing from the object store" % c[:12]
        out[c] = None
    return out, None


def _read(full, rel, res):
    """Bytes of a file, or None with FS_READ_ERROR. A read error is never a pass."""
    try:
        with open(full, "rb") as f:
            return f.read()
    except OSError as e:
        res.add("FS_READ_ERROR", "%s: %s" % (rel, e.__class__.__name__))
        return None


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


def validate_phase11_path(path):
    """Problem codes for a Phase 1.1 evidence path (empty list means valid). Same component rules as phase 2, a slug directory below the root."""
    if not isinstance(path, str) or not path or "\\" in path or "\0" in path or path.startswith("/") or unicodedata.normalize("NFC", path) != path:
        return ["PATH_INVALID"]
    if path in P11_DOTFILES:
        return []
    parts = path.split("/")
    for c in parts:
        if c in ("", ".", "..") or c.startswith(".") or not COMPONENT_RE.fullmatch(c):
            return ["PATH_INVALID"]
    if parts[:3] != ["docs", "evidence", "phase-1.1"]:
        return ["PATH_INVALID"]
    codes = []
    if len(path) > MAX_PATH_LEN:
        codes.append("PATH_TOO_LONG")
    if len(parts) < 5 or not P11_SLUG_RE.fullmatch(parts[3]):
        codes.append("P11_DIR_INVALID")
    if os.path.splitext(parts[-1])[1] not in P11_EXT:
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


def _frozen_path_ok(p):
    parts = p.split("/") if isinstance(p, str) else []
    return bool(parts) and p.startswith(FROZEN_ROOTS) and "\\" not in p and "\0" not in p and not any(c in ("", ".", "..") for c in parts)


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
        if not _frozen_path_ok(p):
            problems.append("bad path %r" % (p,))
        elif not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            problems.append("bad sha for %r" % (p,))
    if isinstance(data.get("file_count"), int) and data["file_count"] != len(data["files"]):
        problems.append("file_count does not match files")
    return (None if problems else data["files"]), problems


def manifest_problems(manifest):
    """Problems of the past-evidence manifest passed by the caller (path to blob sha). An empty manifest protects nothing."""
    if not isinstance(manifest, dict) or not manifest:
        return ["manifest must be a non-empty object"]
    problems = []
    for p, sha in manifest.items():
        if not _frozen_path_ok(p):
            problems.append("bad path %r" % (p,))
        elif not isinstance(sha, str) or not SHA_RE.fullmatch(sha):
            problems.append("bad sha for %r" % (p,))
    return problems


def porcelain_violations(entries, manifest_paths, ledger_path=LEDGER_PATH):
    """entries: list of (xy, path, orig_path_or_None) from `git status --porcelain -z`. Returns [(code, detail)]."""
    out = []
    for xy, path, orig in entries:
        for p in (path, orig):
            # WP2b.1 freeze: any status line for docs/evidence outside phase-2 (tracked or not) is a violation
            if p is not None and p.startswith(PHASE11_ROOT) and p not in manifest_paths:
                # append-only: a new (added or untracked) file is fine, any other status of a Phase 1.1 path is not
                if xy not in ("A ", "AM", " A", "??"):
                    out.append(("PORCELAIN_PHASE11", "%s %s" % (xy, p)))
            elif p in P11_LEDGER_FILES:
                # the ledger grows on every append (scripts/evidence_ledger.py append); deleting or renaming it is never valid here
                if "D" in xy or "R" in xy or orig is not None:
                    out.append(("PORCELAIN_PHASE11", "%s %s" % (xy, p)))
            elif p is not None and (p in manifest_paths or (p.startswith(EVIDENCE_DIR + "/") and not p.startswith(PHASE2_ROOT))):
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

def _walk(root, res):
    """Return [(rel, lstat_result)] for every entry under docs/evidence without following links. Unreadable entries are FS_READ_ERROR."""
    out = []
    base = os.path.join(str(root), *EVIDENCE_DIR.split("/"))
    try:
        st = os.lstat(base)
    except FileNotFoundError:
        return out  # every manifest entry then reports PHASE1_MISSING
    except OSError as e:
        res.add("FS_READ_ERROR", "%s: %s" % (EVIDENCE_DIR, e.__class__.__name__))
        return out
    if not stat.S_ISDIR(st.st_mode):
        out.append((EVIDENCE_DIR, st))
        return out

    def onerror(e):
        rel = os.path.relpath(getattr(e, "filename", None) or base, str(root)).replace(os.sep, "/")
        res.add("FS_READ_ERROR", "%s: %s" % (rel, e.__class__.__name__))

    for dirpath, dirnames, filenames in os.walk(base, followlinks=False, onerror=onerror):
        for name in sorted(dirnames) + sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, str(root)).replace(os.sep, "/")
            try:
                out.append((rel, os.lstat(full)))
            except OSError as e:
                res.add("FS_READ_ERROR", "%s: %s" % (rel, e.__class__.__name__))
    return out


def _compare(old, new, label, res, removed_code="LEDGER_ENTRY_REMOVED"):
    for p, sha in old.items():
        if p not in new:
            res.add(removed_code, "%s (%s)" % (p, label))
        elif new[p] != sha:
            res.add("LEDGER_ENTRY_CHANGED", "%s (%s)" % (p, label))


def _history_checks(root, ledger_state, entries, base_refs, covered, res):
    """Ledger rules that need git: HEAD, merge base and base tip comparisons, the whole commit graph, the phase-0/1 diff.

    Guaranteed here: no ledger entry is removed or changed on any parent to child edge of the graph reachable from HEAD and the base
    tip, every ledger version in that graph parses, the working ledger keeps every entry of HEAD, of the merge base and of the base tip,
    and no phase-0/1 path differs from the merge base. Not guaranteed here (repository rules): history that was rewritten or force pushed
    before the check ran, and a base ref that is itself untrustworthy (in a local clone origin/main can point anywhere).
    """
    head = _git(root, "rev-parse", "--verify", "-q", "HEAD^{commit}")
    if not _git_ok(head):
        res.incomplete("STRICT_HEAD_UNAVAILABLE", "git HEAD not available: ledger history check skipped")
        return
    head_sha = head.stdout.decode().strip()
    shallow = _git(root, "rev-parse", "--is-shallow-repository")
    if not _git_ok(shallow):
        res.add("GIT_COMMAND_FAILED", "rev-parse --is-shallow-repository")
    elif shallow.stdout.strip() == b"true":
        res.incomplete("STRICT_SHALLOW_REPOSITORY",
                       "shallow repository: ledger history rules (removed or changed entries, history rewrite) are not enforced; "
                       "the pinned frozen entries and the phase-1 extended manifest still are. Fetch full history (fetch-depth: 0) to enforce them")
    work = entries if entries is not None else {}
    cache = {}

    def load(blob_id, label):
        if blob_id not in cache:
            p = _git(root, "cat-file", "blob", blob_id)
            if not _git_ok(p):
                res.add("GIT_COMMAND_FAILED", "cat-file %s" % label)
                cache[blob_id] = None
            else:
                cur, probs = parse_ledger(p.stdout)
                if cur is None:
                    res.add("LEDGER_HISTORY_INVALID", "%s: %s" % (label, "; ".join(probs)))
                cache[blob_id] = cur
        return cache[blob_id]

    # (1) HEAD
    ids, why = _ledger_blob_ids(root, [head_sha])
    if ids is None:
        res.add("GIT_COMMAND_FAILED", why)
        return
    if ids[head_sha] is not None:
        if ledger_state != "ok":
            res.add("LEDGER_MISSING", "HEAD has %s but the working tree does not" % LEDGER_PATH)
        old = load(ids[head_sha], "HEAD")
        if old is not None:
            _compare(old, work, "HEAD", res)

    # (2) base ref: the merge base and, directly, the base tip. Strict mode trusts only the first ref (the remote tracking ref).
    # Refs are resolved by their full name: a tag or branch called "origin/main" would otherwise shadow refs/remotes/origin/main.
    refs = tuple(base_refs)[:1] if res.strict else tuple(base_refs)
    base_tip = base_name = None
    for ref in refs:
        # show-ref --verify matches the exact ref name only; rev-parse would still try refs/tags/<name> when the ref is missing
        sr = _git(root, "show-ref", "--verify", "--hash", full_ref(ref))
        sha = sr.stdout.decode().strip() if _git_ok(sr) else ""
        p = _git(root, "rev-parse", "--verify", "-q", sha + "^{commit}") if SHA_RE.fullmatch(sha) else None
        if _git_ok(p) and p.stdout.strip():
            base_tip, base_name = p.stdout.decode().strip(), ref
            break
    if base_tip is None:
        res.incomplete("STRICT_BASE_REF_MISSING", "base ref not available", "none of %s resolves to a commit" % (list(refs),))
    elif refs and base_name != refs[0]:
        # non-strict only (strict mode has a single ref): a fallback ref is not the trusted base, so the result is LIMITED
        res.incomplete("STRICT_BASE_REF_MISSING", "required base ref %s not available, compared with %s instead" % (refs[0], base_name))
    if base_tip is not None:
        merge_base = None
        mb = _git(root, "merge-base", "HEAD", base_tip)
        if _git_ok(mb) and mb.stdout.strip():
            merge_base = mb.stdout.decode().strip()
        elif mb is not None and mb.returncode == 1:
            res.incomplete("STRICT_HISTORY_INCOMPLETE", "no merge base between HEAD and %s" % base_name)
        else:
            res.add("GIT_COMMAND_FAILED", "merge-base")
        want = [c for c in (merge_base, base_tip) if c]
        bids, why = _ledger_blob_ids(root, want)
        if bids is None:
            res.add("GIT_COMMAND_FAILED", why)
        else:
            if merge_base and bids[merge_base] is not None:
                old = load(bids[merge_base], "base ref")
                if old is not None:
                    _compare(old, work, "base ref", res)
            if bids[base_tip] is not None:
                old = load(bids[base_tip], "base tip %s" % base_name)
                if old is not None:
                    # an entry of the base tip that the working ledger lacks: lost in a merge, or the branch must take the base first
                    _compare(old, work, "base tip %s" % base_name, res, removed_code="LEDGER_BASE_ENTRY_MISSING")
        if merge_base:
            d = _git(root, "diff", "--name-status", "--no-renames", merge_base, "--", *[r.rstrip("/") for r in FROZEN_ROOTS])
            if not _git_ok(d):
                res.add("GIT_COMMAND_FAILED", "diff")
            else:
                for line in d.stdout.decode("utf-8", "surrogateescape").splitlines():
                    res.add("FROZEN_CHANGED_VS_BASE", line)
            d = _git(root, "diff", "--name-status", "--no-renames", merge_base, "--", PHASE11_ROOT.rstrip("/"))
            if not _git_ok(d):
                res.add("GIT_COMMAND_FAILED", "diff phase-1.1")
            else:
                for line in d.stdout.decode("utf-8", "surrogateescape").splitlines():
                    if not line.startswith("A\t"):  # M, D, T and any other status of a file the merge base has: past evidence changed
                        res.add("PHASE11_CHANGED_VS_BASE", line)

    # (3) coverage: both manifests together must equal the phase-0/1 tree of the merge base (paths and blobs). This needs only the merge
    # base, not the baseline commit named in the extended manifest, so a squash merge that drops that commit does not break the check.
    if base_tip is not None and merge_base:
        lt = _git(root, "ls-tree", "-r", "-z", merge_base, "--", *[r.rstrip("/") for r in FROZEN_ROOTS])
        if not _git_ok(lt):
            res.add("GIT_COMMAND_FAILED", "ls-tree")
        else:
            tree = {}
            for rec in lt.stdout.decode("utf-8", "surrogateescape").split("\0"):
                if rec:
                    meta, _, path = rec.partition("\t")
                    tree[path] = meta.split(" ")[2] if len(meta.split(" ")) == 3 else ""
            for p in sorted(set(tree) ^ set(covered)):
                res.add("PHASE1_COVERAGE_MISMATCH", "%s %s" % ("not in the manifests:" if p in tree else "not at the merge base:", p))
            for p in sorted(set(tree) & set(covered)):
                if tree[p] != covered[p]:
                    res.add("PHASE1_COVERAGE_MISMATCH", "blob differs from the merge base: %s" % p)

    # (4) the whole commit graph reachable from HEAD and the base tip: every parent to child edge, every ledger version
    revs = _git(root, "rev-list", "--parents", "HEAD", *([base_tip] if base_tip else []))
    if not _git_ok(revs):
        res.add("GIT_COMMAND_FAILED", "rev-list")
        return
    graph = [line.split() for line in revs.stdout.decode().splitlines() if line.strip()]
    commits = sorted({c for g in graph for c in g})
    gids, why = _ledger_blob_ids(root, commits)
    if gids is None:
        res.add("GIT_COMMAND_FAILED", why)
        return
    first_owner = {}
    for c in commits:
        if gids[c] and gids[c] not in first_owner:
            first_owner[gids[c]] = c
    for blob_id, owner in sorted(first_owner.items()):
        load(blob_id, "history " + owner[:12])
    for g in graph:
        child, parents = g[0], g[1:]
        cid = gids.get(child)
        for par in parents:
            pid = gids.get(par)
            if pid is None or pid == cid:
                continue
            if cid is None:
                res.add("LEDGER_REMOVED_IN_HISTORY", child[:12])
                continue
            old, new = load(pid, "history " + par[:12]), load(cid, "history " + child[:12])
            if old is not None and new is not None:
                _compare(old, new, "history " + child[:12], res)


# ---------------------------------------------------------------- main entry

def check_evidence(root, manifest, phase1_prefixes, base_refs=("origin/main", "main"), use_git=True, frozen_entries=None, strict=None):
    """Check docs/evidence under `root`. manifest maps phase-0/1 path to git blob sha.

    frozen_entries (optional, path to sha): ledger entries that must be present and unchanged. Callers pin them in code, so the check
    needs no git history. strict: None means `strict_required()`. phase1_prefixes: accepted for compatibility, grants nothing (WP2b.1).
    """
    res = Result(strict=strict_required() if strict is None else bool(strict))
    tuple(phase1_prefixes)
    for pr in manifest_problems(manifest):
        res.add("MANIFEST_INVALID", pr)
    manifest = {p: s for p, s in manifest.items() if isinstance(p, str)} if isinstance(manifest, dict) else {}
    walked = _walk(root, res)
    manifest_paths = set(manifest)
    extended = {}
    ext_file = os.path.join(str(root), *EXTENDED_MANIFEST_PATH.split("/"))
    try:
        est = os.lstat(ext_file)
    except FileNotFoundError:
        est = None
        if res.strict:
            res.add("PHASE1_EXT_MISSING", EXTENDED_MANIFEST_PATH)
    except OSError as e:
        est = None
        res.add("FS_READ_ERROR", "%s: %s" % (EXTENDED_MANIFEST_PATH, e.__class__.__name__))
    if est is not None:
        if not stat.S_ISREG(est.st_mode):
            res.add("PHASE1_EXT_INVALID", "%s is not a regular file" % EXTENDED_MANIFEST_PATH)
        else:
            raw = _read(ext_file, EXTENDED_MANIFEST_PATH, res)
            if raw is not None:
                ext, probs = parse_extended_manifest(raw)
                for pr in probs:
                    res.add("PHASE1_EXT_INVALID", pr)
                extended = ext or {}
    for path, blob in extended.items():
        if path in manifest:
            continue
        full = os.path.join(str(root), *path.split("/"))
        try:
            ok = stat.S_ISREG(os.lstat(full).st_mode)
        except FileNotFoundError:
            res.add("PHASE1_MISSING", path)
            continue
        except OSError as e:
            res.add("FS_READ_ERROR", "%s: %s" % (path, e.__class__.__name__))
            continue
        if not ok:
            res.add("PHASE1_MISSING", "%s is not a regular file" % path)
            continue
        raw = _read(full, path, res)
        if raw is not None and git_blob_sha(raw) != blob:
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

    # (b) phase-0/1 manifest
    for path, blob in manifest.items():
        full = os.path.join(str(root), *path.split("/"))
        try:
            st = os.lstat(full)
        except FileNotFoundError:
            res.add("PHASE1_MISSING", path)
            continue
        except OSError as e:
            res.add("FS_READ_ERROR", "%s: %s" % (path, e.__class__.__name__))
            continue
        if not stat.S_ISREG(st.st_mode):
            res.add("PHASE1_MISSING", "%s is not a regular file" % path)
            continue
        raw = _read(full, path, res)
        if raw is not None and git_blob_sha(raw) != blob:
            res.add("PHASE1_MODIFIED", path)

    # (c) unexpected files and (d) phase-2 path rules. Outside phase-2 only manifest files may exist (WP2b.1 freeze).
    phase2_files, bytecode, phase11_files = [], [], []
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
        elif rel in P11_LEDGER_FILES:
            continue
        elif rel.startswith(PHASE11_ROOT):
            phase11_files.append(rel)
            for code in validate_phase11_path(rel):
                res.add(code, rel)
            if st.st_size > P11_MAX_FILE_BYTES:
                res.add("TOO_LARGE", rel)
        elif BYTECODE_RE.fullmatch(rel):
            bytecode.append(rel)  # decided below: allowed only while untracked
        else:
            res.add("UNEXPECTED_FILE", rel)

    # (e) ledger
    ledger_file = os.path.join(str(root), *LEDGER_PATH.split("/"))
    try:
        ledger_regular = stat.S_ISREG(os.lstat(ledger_file).st_mode)
    except FileNotFoundError:
        ledger_regular = False
    except OSError as e:
        ledger_regular = False
        res.add("FS_READ_ERROR", "%s: %s" % (LEDGER_PATH, e.__class__.__name__))
    entries, ledger_state = None, "missing"
    if ledger_regular:
        raw = _read(ledger_file, LEDGER_PATH, res)
        if raw is None:
            ledger_state = "invalid"
        else:
            entries, probs = parse_ledger(raw)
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
            raw = _read(os.path.join(str(root), *rel.split("/")), rel, res)
            if raw is not None and git_blob_sha(raw) != entries[rel]:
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
        raw = _read(os.path.join(str(root), *rel.split("/")), rel, res)
        if raw is not None:
            for prob in content_problems(rel, raw):
                res.add("CONTENT_SCAN", prob)

    for rel in phase11_files:
        if rel.endswith((".png",)) or os.path.getsize(os.path.join(str(root), *rel.split("/"))) > MAX_FILE_BYTES:
            continue
        raw = _read(os.path.join(str(root), *rel.split("/")), rel, res)
        if raw is not None:
            for prob in content_problems(rel, raw):
                res.add("CONTENT_SCAN", prob)

    # git based checks
    if not use_git:
        res.incomplete("STRICT_GIT_DISABLED", "git based checks disabled by the caller (use_git=False)")
        return res
    if not _git_usable(root):
        res.incomplete("STRICT_GIT_UNAVAILABLE", "git repository not available at root: git based checks skipped")
        return res
    ls = _git(root, "ls-files", "-s", "-z", "--", EVIDENCE_DIR)
    if not _git_ok(ls):
        res.add("GIT_COMMAND_FAILED", "ls-files")
    else:
        tracked = set()
        for rec in ls.stdout.decode("utf-8", "surrogateescape").split("\0"):
            if not rec:
                continue
            meta, _, path = rec.partition("\t")
            tracked.add(path)
            if meta.split(" ")[0] != "100644":
                res.add("MODE_CHANGED", "%s index mode %s" % (path, meta.split(" ")[0]))
        for rel in bytecode:
            if rel in tracked:
                res.add("UNEXPECTED_FILE", rel + " (tracked bytecode)")
    pv = git_porcelain_violations(root, manifest_paths)
    if pv is None:
        res.add("GIT_COMMAND_FAILED", "status")
    else:
        for code, detail in pv:
            res.add(code, detail)
    covered = {**extended, **manifest}
    _history_checks(root, ledger_state, entries if ledger_state == "ok" else None, base_refs, covered, res)
    return res
