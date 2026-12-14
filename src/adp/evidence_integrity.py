"""Evidence integrity validator (Phase 0/1 freeze, Phase 1.1 append-only ledger, Phase 2 ledger).

Policy (docs/design/phase-2/integration-readiness/evidence-governance-design.md, Phase 2 branch, read only):
- docs/evidence/phase-0 and phase-1: fully frozen. Pinned as two git tree ids plus file counts in the trust anchor.
- docs/evidence/phase-1.1: append-only through docs/evidence/ledgers/phase-1.1.json (adp-evidence-ledger/v2).
  Every registered file keeps its blob forever. A file under the root without an entry is a violation.
- docs/evidence/phase-2: append-only through docs/evidence/phase-2/ledger.json (adp-evidence-ledger/v1), if present.
- Nothing else may exist under docs/evidence.

There is no exclusion list and no switch that turns a check off. Anything that prevents a complete check is a
STRICT_* violation under GITHUB_ACTIONS, CI or ADP_EVIDENCE_STRICT=1, and a notice (LIMITED result) elsewhere.

The trust anchor (docs/evidence/ledgers/trust-anchor.json) is a CANDIDATE until a human fills `approval`. This module
never approves an anchor. See docs/design/phase-1.1/content-quality-hardening/final-closure/evidence-integrity.md.
"""
import hashlib
import json
import os
import re
import stat
import subprocess
import unicodedata

FROZEN_ROOTS = ("docs/evidence/phase-0", "docs/evidence/phase-1")
P11_ROOT = "docs/evidence/phase-1.1/"
P11_LEDGER = "docs/evidence/ledgers/phase-1.1.json"
ANCHOR_PATH = "docs/evidence/ledgers/trust-anchor.json"
P2_ROOT = "docs/evidence/phase-2/"
P2_LEDGER = "docs/evidence/phase-2/ledger.json"
LEDGER_V1 = "adp-evidence-ledger/v1"
LEDGER_V2 = "adp-evidence-ledger/v2"
ANCHOR_SCHEMA = "adp-evidence-trust-anchor/v1"
EVIDENCE_ROOT = "docs/evidence"
VALIDATOR_FILES = ("src/adp/evidence_integrity.py", "src/adp/anchor_approval.py", "scripts/evidence_integrity_check.py", "scripts/evidence_ledger.py")

SHA1_RE = re.compile(r"^[0-9a-f]{40}$")
COMPONENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")
SLUG_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
NEW_EXT = (".json", ".md", ".txt", ".csv", ".png")
MAX_FILE_BYTES = 1024 * 1024
MAX_PATH_LEN = 200
MAX_HISTORY_COMMITS = 2000
SECRET_RES = [re.compile(p) for p in (
    r"gh[pousr]_[A-Za-z0-9]{30,}", r"github_pat_[A-Za-z0-9_]{30,}", r"AKIA[0-9A-Z]{16}", r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"xox[abprs]-[A-Za-z0-9-]{10,}", r"(?i)\b(?:api[_-]?key|secret|password|passwd)\b\s*[:=]\s*['\"]?[A-Za-z0-9/+_\-]{16,}")]
PNG_SIG = b"\x89PNG\r\n\x1a\n"


class Result:
    def __init__(self, strict):
        self.strict = strict
        self.violations = []
        self.notices = []

    def v(self, code, path="", detail=""):
        self.violations.append((code, path, detail))

    def incomplete(self, code, detail):
        """A condition that prevents a complete check: violation in strict mode, notice otherwise."""
        (self.violations if self.strict else self.notices).append((code, "", detail))

    def note(self, code, detail, path=""):
        self.notices.append((code, path, detail))

    @property
    def ok(self):
        return not self.violations

    @property
    def ci_acceptable(self):
        return self.ok and not any(c.startswith("STRICT_") for c, _, _ in self.notices)

    def codes(self):
        return sorted({c for c, _, _ in self.violations})

    def lines(self):
        out = ["%s %s%s" % ("VIOLATION" if x else "NOTICE", c, (" " + p if p else "") + (": " + d if d else ""))
               for x, rows in ((1, self.violations), (0, self.notices)) for c, p, d in rows]
        return out


def strict_from_env(env=None):
    env = os.environ if env is None else env
    return env.get("GITHUB_ACTIONS") == "true" or env.get("CI") == "true" or env.get("ADP_EVIDENCE_STRICT") == "1"


# ---------------------------------------------------------------- git object ids in pure Python

def blob_sha(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def tree_id(entries, modes=None):
    """Git tree id of {posix path: blob sha} (mode 100644 unless modes[path] says otherwise). No git needed."""
    root = {}
    for path, sha in entries.items():
        node = root
        parts = path.split("/")
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node[parts[-1]] = (sha, (modes or {}).get(path, "100644"))

    def enc(node):
        rows = []
        for name, val in node.items():
            if isinstance(val, dict):
                rows.append((name + "/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(enc(val))))
            else:
                rows.append((name, val[1].encode() + b" " + name.encode() + b"\0" + bytes.fromhex(val[0])))
        body = b"".join(r[1] for r in sorted(rows, key=lambda r: r[0].encode()))
        return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()

    return enc(root)


def subtree_id(entries, prefix, modes=None):
    """Tree id of the directory `prefix` (ending in '/') from full-path entries; equals `git rev-parse <commit>:<prefix>`."""
    n = len(prefix)
    return tree_id({p[n:]: s for p, s in entries.items()}, {p[n:]: m for p, m in (modes or {}).items()})


# ---------------------------------------------------------------- paths

def path_problems(path, root_prefix, legacy=False):
    """Structural problems of an evidence path. legacy=True is for files registered as they were (hidden names, any extension)."""
    if not isinstance(path, str) or not path:
        return ["path must be a non-empty string"]
    if "\\" in path or "\0" in path:
        return ["backslash or NUL in path"]
    if path.startswith("/") or re.match(r"^[A-Za-z]:", path):
        return ["absolute path"]
    if unicodedata.normalize("NFC", path) != path:
        return ["path is not NFC"]
    if len(path) > MAX_PATH_LEN:
        return ["path longer than %d" % MAX_PATH_LEN]
    parts = path.split("/")
    for c in parts:
        if c in ("", ".", ".."):
            return ["empty, '.' or '..' component (path traversal)"]
        if not COMPONENT_RE.match(c):
            return ["component %r has characters outside [A-Za-z0-9._-]" % c]
        if c.startswith(".") and not legacy:
            return ["hidden component %r" % c]
    if not path.startswith(root_prefix):
        return ["path is outside %s" % root_prefix]
    if root_prefix == P11_ROOT:
        rest = parts[3:]
        if len(rest) < 2 or not SLUG_RE.match(rest[0]):
            return ["first directory below the root must be a lowercase slug and the file must sit below it"]
        if not legacy and not path.endswith(NEW_EXT):
            return ["extension not allowed for new Phase 1.1 evidence (%s)" % ", ".join(NEW_EXT)]
    return []


def content_problems(path, data):
    """Content rules for NEW (appended) evidence: size, UTF-8 text without NUL and secrets, PNG signature."""
    if len(data) > MAX_FILE_BYTES:
        return ["larger than %d bytes" % MAX_FILE_BYTES]
    if path.endswith(".png"):
        return [] if data.startswith(PNG_SIG) else ["not a PNG (signature)"]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ["not UTF-8"]
    if "\0" in text:
        return ["NUL byte"]
    return ["secret pattern %s" % r.pattern[:24] for r in SECRET_RES if r.search(text)]


# ---------------------------------------------------------------- ledgers

def _no_dups(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate key %r" % k)
        d[k] = v
    return d


def parse_json(data):
    return json.loads(data.decode("utf-8") if isinstance(data, bytes) else data, object_pairs_hook=_no_dups)


def parse_ledger(data, path):
    """Return (problems, flat {path: sha}, registration dict or None). v2 only at the Phase 1.1 path, v1 only at the Phase 2 path."""
    try:
        d = parse_json(data)
    except (ValueError, UnicodeDecodeError) as e:
        return ["unparsable: %s" % e], {}, None
    if not isinstance(d, dict):
        return ["not an object"], {}, None
    probs = []
    flat = {}
    reg = None
    if path == P11_LEDGER:
        if set(d) != {"schema", "phase", "root", "registration", "entries"}:
            return ["keys must be exactly schema, phase, root, registration, entries"], {}, None
        if d["schema"] != LEDGER_V2:
            return ["schema must be %s at %s (no downgrade)" % (LEDGER_V2, path)], {}, None
        if d["phase"] != "phase-1.1" or d["root"] != P11_ROOT:
            probs.append("phase/root do not match the ledger path")
        reg = d["registration"]
        if not isinstance(reg, dict) or set(reg) != {"source_commit", "main_commit", "tree", "file_count", "entries"}:
            return probs + ["registration keys must be exactly source_commit, main_commit, tree, file_count, entries"], {}, None
        for k in ("source_commit", "tree"):
            if not (isinstance(reg[k], str) and SHA1_RE.match(reg[k])):
                probs.append("registration.%s must be 40 hex" % k)
        if reg["main_commit"] is not None and not (isinstance(reg["main_commit"], str) and SHA1_RE.match(reg["main_commit"])):
            probs.append("registration.main_commit must be null (candidate) or 40 hex")
        maps = (("registration.entries", reg["entries"]), ("entries", d["entries"]))
    elif path == P2_LEDGER:
        if set(d) != {"schema", "entries"}:
            return ["keys must be exactly schema, entries"], {}, None
        if d["schema"] != LEDGER_V1:
            return ["schema must be %s at %s (no upgrade)" % (LEDGER_V1, path)], {}, None
        maps = (("entries", d["entries"]),)
    else:
        return ["no ledger is defined for %s" % path], {}, None
    root_prefix = P11_ROOT if path == P11_LEDGER else P2_ROOT
    for label, m in maps:
        if not isinstance(m, dict):
            probs.append("%s must be an object" % label)
            continue
        for p, sha in m.items():
            legacy = label == "registration.entries"
            pp = path_problems(p, root_prefix, legacy=legacy) if path == P11_LEDGER else (
                [] if p.startswith(root_prefix) and p != P2_LEDGER and ".." not in p.split("/") and "\\" not in p else ["invalid Phase 2 entry path"])
            if pp:
                probs.append("%s %r: %s" % (label, p, pp[0]))
            if not (isinstance(sha, str) and SHA1_RE.match(sha)):
                probs.append("%s %r: sha must be 40 hex" % (label, p))
            if p in flat:
                probs.append("%r listed twice (registration and entries must be disjoint)" % p)
            flat[p] = sha
    if reg is not None and isinstance(reg.get("entries"), dict) and not probs:
        if reg["file_count"] != len(reg["entries"]):
            probs.append("registration.file_count != len(registration.entries)")
        elif subtree_id(reg["entries"], P11_ROOT) != reg["tree"]:
            probs.append("registration.tree does not equal the tree id computed from registration.entries")
    return probs, flat, reg


def canonical_json(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------- working tree

def scan_tree(root, rel, res):
    """Regular files below root/rel as {posix path: (abs path, mode string)}. Never follows links. Links and specials are violations."""
    out = {}
    base = os.path.join(root, *rel.split("/"))

    def rec(abs_dir, rel_dir):
        try:
            it = sorted(os.scandir(abs_dir), key=lambda e: e.name)
        except OSError as e:
            res.v("WALK_FAILED", rel_dir, str(e))
            return
        for e in it:
            r = rel_dir + "/" + e.name
            if e.is_symlink():
                res.v("SYMLINK_OR_SPECIAL", r, "symbolic link")
            elif e.is_dir(follow_symlinks=False):
                if e.name == "__pycache__" and _untracked_by_git(root, r):
                    continue  # interpreter output git does not track and ignores; anything git tracks is always checked
                rec(e.path, r)
            elif e.is_file(follow_symlinks=False):
                m = e.stat(follow_symlinks=False).st_mode
                out[r] = (e.path, "100755" if m & stat.S_IXUSR else "100644")
            else:
                res.v("SYMLINK_OR_SPECIAL", r, "not a regular file")

    if os.path.islink(base):
        res.v("SYMLINK_OR_SPECIAL", rel, "evidence root is a symbolic link")
    elif os.path.isdir(base):
        rec(base, rel)
    return out


def _untracked_by_git(root, rel):
    """True only if git answers and reports no tracked file below rel and the directory is ignored. Any doubt (no git, error) is False."""
    rc, tracked = _git(root, "ls-files", "--", rel)
    if rc != 0 or tracked.strip():
        return False
    rc, ignored = _git(root, "check-ignore", "-q", "--", rel)
    return rc == 0


def _read(path):
    with open(path, "rb") as fh:
        return fh.read()


def _regular(root, rel, res, code):
    p = os.path.join(root, *rel.split("/"))
    if os.path.islink(p) or not os.path.isfile(p):
        res.v(code, rel, "missing or not a regular file")
        return None
    return _read(p)


# ---------------------------------------------------------------- git helpers

def _git(root, *args):
    try:
        p = subprocess.run(["git", "-C", root, "-c", "core.quotepath=off", *args], capture_output=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None, b""
    return p.returncode, p.stdout


def _read_text(root, rel):
    p = os.path.join(root, *rel.split("/"))
    if not os.path.isfile(p) or os.path.islink(p):
        return None
    with open(p, encoding="utf-8") as f:
        return f.read()


class _GitView:
    """Read-only git access for adp.anchor_approval."""

    def __init__(self, root):
        self.root = root

    def show(self, ref, path):
        b = _show(self.root, ref, path)
        return b.decode("utf-8") if isinstance(b, (bytes, bytearray)) else b

    def tree(self, ref, path):
        rc, out = _git(self.root, "rev-parse", "--verify", "--quiet", "%s:%s" % (ref, path))
        return out.strip().decode() if rc == 0 else None

    def is_commit(self, ref):
        rc, _ = _git(self.root, "rev-parse", "--verify", "--quiet", ref + "^{commit}")
        return rc == 0

    def is_ancestor(self, a, b):
        rc, _ = _git(self.root, "merge-base", "--is-ancestor", a, b)
        return rc == 0

    def head(self):
        rc, out = _git(self.root, "rev-parse", "HEAD")
        return out.strip().decode() if rc == 0 else ""


def _show(root, ref, path):
    rc, out = _git(root, "show", "%s:%s" % (ref, path))
    return out if rc == 0 else None


def _ls_tree(root, ref, path):
    rc, out = _git(root, "ls-tree", "-r", "-z", ref, "--", path)
    if rc != 0:
        return None
    m = {}
    for rec in out.split(b"\0"):
        if rec:
            meta, name = rec.split(b"\t", 1)
            mode, typ, sha = meta.decode().split()
            m[name.decode()] = (sha, mode, typ)
    return m


# ---------------------------------------------------------------- anchor

def parse_anchor(data):
    try:
        a = parse_json(data)
    except (ValueError, UnicodeDecodeError) as e:
        return ["unparsable: %s" % e], None
    probs = []
    if not isinstance(a, dict) or set(a) != {"schema", "status", "frozen", "phase11", "approval"}:
        return ["keys must be exactly schema, status, frozen, phase11, approval"], None
    if a["schema"] != ANCHOR_SCHEMA:
        probs.append("schema must be %s" % ANCHOR_SCHEMA)
    if a["status"] not in ("CANDIDATE_UNAPPROVED", "APPROVED"):
        probs.append("status must be CANDIDATE_UNAPPROVED or APPROVED")
    f = a["frozen"]
    if not (isinstance(f, dict) and set(f) == {"phase-0", "phase-1"} and all(
            isinstance(v, dict) and set(v) == {"tree", "file_count"} and isinstance(v["tree"], str) and SHA1_RE.match(v["tree"])
            and isinstance(v["file_count"], int) for v in f.values())):
        probs.append("frozen must pin phase-0 and phase-1 as {tree, file_count}")
    p = a["phase11"]
    if not (isinstance(p, dict) and set(p) == {"ledger_path", "registration_tree", "registration_file_count", "source_commit"}
            and p["ledger_path"] == P11_LEDGER and all(isinstance(p[k], str) and SHA1_RE.match(p[k]) for k in ("registration_tree", "source_commit"))
            and isinstance(p["registration_file_count"], int)):
        probs.append("phase11 must pin ledger_path, registration_tree, registration_file_count, source_commit")
    ap = a["approval"]
    if not (isinstance(ap, dict) and set(ap) == {"approved_by", "approved_at", "record", "main_commit"}):
        probs.append("approval keys must be approved_by, approved_at, record, main_commit")
    elif a["status"] == "APPROVED" and not all(isinstance(ap[k], str) and ap[k].strip() for k in ("approved_by", "approved_at", "record")):
        probs.append("status APPROVED requires approved_by, approved_at and record")
    elif a["status"] == "CANDIDATE_UNAPPROVED" and any(ap[k] is not None for k in ap):
        probs.append("a candidate anchor must have all approval fields null (only a human approves)")
    return probs, (None if probs else a)


# ---------------------------------------------------------------- verification

def verify(root, base_ref=None, strict=None, use_git=True, require_approved_anchor=False, anchor_review_source=None):
    """Verify the evidence tree under `root`. Returns a Result. `base_ref` is the branch the change will merge into.
    anchor_review_source: how an APPROVED anchor's GitHub review is read (adp.anchor_approval); default the committed copy."""
    strict = strict_from_env() if strict is None else strict
    res = Result(strict)
    ev = os.path.join(root, *EVIDENCE_ROOT.split("/"))
    if os.path.islink(os.path.join(root, "docs")) or os.path.islink(ev) or not os.path.isdir(ev):
        res.v("EVIDENCE_ROOT_INVALID", EVIDENCE_ROOT, "missing, not a directory or a symbolic link")
        return res

    # trust anchor
    anchor = None
    adata = _regular(root, ANCHOR_PATH, res, "ANCHOR_MISSING")
    if adata is not None:
        probs, anchor = parse_anchor(adata)
        for p in probs:
            res.v("ANCHOR_INVALID", ANCHOR_PATH, p)
        if anchor is not None and anchor["status"] == "APPROVED":
            # D-004: an approval is valid only as a protected human approval bound to the anchor, ledger and evidence tree
            from . import anchor_approval as AA
            if not use_git:
                res.v("ANCHOR_APPROVAL_UNVERIFIED", ANCHOR_PATH, "an approved anchor needs git to verify its approval binding")
            else:
                src = anchor_review_source or AA.offline_review_source(lambda p: _read_text(root, p))
                gv = _GitView(root)
                base_ok = bool(base_ref) and gv.is_commit(base_ref)
                rb = (lambda p: gv.show(base_ref, p)) if base_ok else None
                for code, detail in AA.check(anchor, lambda p: _read_text(root, p), gv, canonical_json, P11_LEDGER, src, read_base=rb):
                    res.v(code, ANCHOR_PATH, detail)
        if anchor is not None and anchor["status"] != "APPROVED":
            if require_approved_anchor:
                res.v("ANCHOR_UNAPPROVED", ANCHOR_PATH, "the trust anchor is a candidate; a human must approve it")
            else:
                res.note("ANCHOR_UNAPPROVED", "trust anchor is a CANDIDATE: protection against a coordinated ledger plus anchor rewrite is not active", ANCHOR_PATH)

    # every file below docs/evidence must belong to a regime
    allowed_ledgers = {P11_LEDGER, ANCHOR_PATH}
    all_files = scan_tree(root, EVIDENCE_ROOT, res)
    frozen = {k: {} for k in ("phase-0", "phase-1")}
    frozen_modes = {k: {} for k in frozen}
    p11, p2 = {}, {}
    for rel, (ap, mode) in all_files.items():
        top = rel.split("/")[2] if rel.count("/") >= 2 else ""
        if top in frozen:
            frozen[top][rel] = blob_sha(_read(ap))
            frozen_modes[top][rel] = mode
        elif rel.startswith(P11_ROOT):
            p11[rel] = (ap, mode)
        elif rel.startswith(P2_ROOT):
            p2[rel] = (ap, mode)
        elif rel not in allowed_ledgers:
            res.v("UNEXPECTED_FILE", rel, "not part of any evidence regime")

    # Phase 0/1 freeze
    if anchor is not None:
        for k in frozen:
            pin = anchor["frozen"][k]
            n = len(frozen[k])
            # equals `git rev-parse HEAD:docs/evidence/<k>`
            got = subtree_id(frozen[k], "docs/evidence/%s/" % k, frozen_modes[k]) if frozen[k] else None
            if n != pin["file_count"] or got != pin["tree"]:
                res.v("FROZEN_TREE_MISMATCH", "docs/evidence/" + k, "files %d (pinned %d), tree %s (pinned %s): a Phase 0/1 file was added, changed, removed, renamed or its mode changed" % (n, pin["file_count"], got, pin["tree"]))

    # Phase 1.1 ledger
    ledger_flat, ledger_reg, ledger_new = {}, None, {}
    ldata = _regular(root, P11_LEDGER, res, "LEDGER_MISSING") if (p11 or anchor is not None or os.path.lexists(os.path.join(root, *P11_LEDGER.split("/")))) else None
    if ldata is not None:
        probs, ledger_flat, ledger_reg = parse_ledger(ldata, P11_LEDGER)
        for p in probs:
            res.v("LEDGER_INVALID", P11_LEDGER, p)
        if probs:
            ledger_flat, ledger_reg = {}, None
        else:
            ledger_new = {p: s for p, s in ledger_flat.items() if p not in ledger_reg["entries"]}
            if anchor is not None:
                pin = anchor["phase11"]
                if ledger_reg["tree"] != pin["registration_tree"] or ledger_reg["file_count"] != pin["registration_file_count"] or ledger_reg["source_commit"] != pin["source_commit"]:
                    res.v("ANCHOR_REGISTRATION_MISMATCH", P11_LEDGER, "ledger registration differs from the trust anchor")
    for rel, (ap, mode) in sorted(p11.items()):
        if mode != "100644":
            res.v("MODE_CHANGED", rel, "executable bit set")
        if rel not in ledger_flat:
            res.v("UNLISTED_PHASE11_FILE", rel, "not registered in the Phase 1.1 ledger" if ldata is not None else "ledger missing")
            continue
        data = _read(ap)
        if blob_sha(data) != ledger_flat[rel]:
            res.v("PHASE11_MODIFIED", rel, "content differs from the ledger blob (hash mismatch)")
        elif rel in ledger_new:
            for p in content_problems(rel, data):
                res.v("PHASE11_CONTENT_INVALID", rel, p)
    for rel in sorted(set(ledger_flat) - set(p11)):
        res.v("PHASE11_MISSING", rel, "registered file is missing, renamed or not a regular file")

    # Phase 2 ledger (v1) if the Phase 2 regime is present
    p2_flat = {}
    if p2 or os.path.lexists(os.path.join(root, *P2_LEDGER.split("/"))):
        d2 = _regular(root, P2_LEDGER, res, "LEDGER_MISSING")
        if d2 is not None:
            probs, p2_flat, _ = parse_ledger(d2, P2_LEDGER)
            for p in probs:
                res.v("LEDGER_INVALID", P2_LEDGER, p)
            if probs:
                p2_flat = {}
        for rel, (ap, mode) in sorted(p2.items()):
            if rel == P2_LEDGER:
                continue
            if mode != "100644":
                res.v("MODE_CHANGED", rel, "executable bit set")
            if rel not in p2_flat:
                res.v("UNLISTED_PHASE2_FILE", rel, "not in the Phase 2 ledger")
            elif blob_sha(_read(ap)) != p2_flat[rel]:
                res.v("PHASE2_MODIFIED", rel, "content differs from the ledger blob")
        for rel in sorted(set(p2_flat) - set(p2)):
            res.v("PHASE2_MISSING", rel, "registered file is missing")

    _base_checks(root, res, base_ref, use_git, anchor, adata, ledger_flat, ledger_reg, p2_flat, p11)
    return res


def _base_checks(root, res, base_ref, use_git, anchor, adata, ledger_flat, ledger_reg, p2_flat, p11):
    if not use_git:
        res.incomplete("STRICT_GIT_DISABLED", "git checks were disabled")
        return
    rc, out = _git(root, "rev-parse", "--git-dir")
    if rc != 0:
        res.incomplete("STRICT_GIT_UNAVAILABLE", "not a git work tree or git is missing: base and history checks cannot run")
        return
    rc, out = _git(root, "rev-parse", "--is-shallow-repository")
    if out.strip() == b"true":
        res.incomplete("STRICT_SHALLOW_REPOSITORY", "shallow clone: history checks cannot run (use fetch-depth: 0)")
    if not base_ref:
        res.incomplete("STRICT_BASE_REF_MISSING", "no --base-ref: protection against a rewritten ledger needs the base branch")
        return
    rc, out = _git(root, "rev-parse", "--verify", "--quiet", base_ref + "^{commit}")
    if rc != 0:
        res.incomplete("STRICT_BASE_REF_MISSING", "base ref %r not found" % base_ref)
        return
    base_tip = out.strip().decode()
    rc, out = _git(root, "merge-base", base_ref, "HEAD")
    merge_base = out.strip().decode() if rc == 0 and out.strip() else None
    if merge_base is None:
        res.incomplete("STRICT_NO_MERGE_BASE", "no merge base between %s and HEAD" % base_ref)
    refs = [r for r in dict.fromkeys([merge_base, base_tip]) if r]
    for ref in refs:
        # Phase 0/1: no difference to the base at all (git pathspecs match whole components, so phase-1.1 is not touched)
        rc, dout = _git(root, "diff", "--name-status", "--no-renames", "-z", ref, "--", *FROZEN_ROOTS)
        if rc != 0:
            res.v("GIT_COMMAND_FAILED", "", "git diff against %s failed" % ref)
        elif dout.strip(b"\0"):
            names = [x.decode() for x in dout.split(b"\0") if x][1::2]
            res.v("FROZEN_CHANGED_VS_BASE", ",".join(names[:5]), "Phase 0/1 differs from %s" % ref[:12])
        # anchor: once approved at the base it never changes
        bad = _show(root, ref, ANCHOR_PATH)
        if bad is not None:
            probs, banchor = parse_anchor(bad)
            if banchor is not None and banchor["status"] == "APPROVED" and adata != bad:
                res.v("ANCHOR_CHANGED_VS_BASE", ANCHOR_PATH, "the approved trust anchor at %s was replaced or edited" % ref[:12])
            if banchor is None:
                res.v("ANCHOR_INVALID", ANCHOR_PATH, "anchor at %s is invalid: %s" % (ref[:12], probs[0]))
        # ledgers: base entries survive unchanged, base evidence is covered with the same blob
        for lp, cur, root_prefix in ((P11_LEDGER, ledger_flat, P11_ROOT), (P2_LEDGER, p2_flat, P2_ROOT)):
            raw = _show(root, ref, lp)
            if raw is not None:
                probs, bflat, breg = parse_ledger(raw, lp)
                if probs:
                    res.v("LEDGER_HISTORY_INVALID", lp, "ledger at %s: %s" % (ref[:12], probs[0]))
                    continue
                _compare_ledger(res, lp, bflat, breg, cur, ledger_reg if lp == P11_LEDGER else None, ref)
            tree = _ls_tree(root, ref, root_prefix.rstrip("/"))
            if tree and lp == P11_LEDGER:
                for path, (sha, mode, typ) in sorted(tree.items()):
                    if cur.get(path) != sha:
                        res.v("P11_BASE_MISMATCH", path, "file at %s is missing from the ledger or has another blob" % ref[:12])
            elif tree and lp == P2_LEDGER:
                for path, (sha, mode, typ) in sorted(tree.items()):
                    if path != P2_LEDGER and cur.get(path) != sha:
                        res.v("P2_BASE_MISMATCH", path, "file at %s is missing from the ledger or has another blob" % ref[:12])
    if merge_base:
        _history(root, res, merge_base)


def _compare_ledger(res, lp, old_flat, old_reg, new_flat, new_reg, ref):
    for p, sha in sorted(old_flat.items()):
        if p not in new_flat:
            res.v("LEDGER_ENTRY_REMOVED", p, "%s lost an entry that exists at %s" % (lp, ref[:12]))
        elif new_flat[p] != sha:
            res.v("LEDGER_ENTRY_CHANGED", p, "%s changed an entry that exists at %s" % (lp, ref[:12]))
    if old_reg is not None and new_reg is not None and old_reg != new_reg:
        res.v("LEDGER_REGISTRATION_CHANGED", lp, "registration differs from %s" % ref[:12])


def _history(root, res, merge_base):
    rc, out = _git(root, "rev-list", "--reverse", "--parents", "%s..HEAD" % merge_base)
    if rc != 0:
        res.v("GIT_COMMAND_FAILED", "", "git rev-list failed")
        return
    rows = [l.split() for l in out.decode().splitlines() if l.strip()]
    if len(rows) > MAX_HISTORY_COMMITS:
        res.incomplete("STRICT_HISTORY_TOO_LONG", "more than %d commits since the merge base" % MAX_HISTORY_COMMITS)
        rows = rows[-MAX_HISTORY_COMMITS:]
    for lp in (P11_LEDGER, P2_LEDGER):
        for commit, *parents in rows:
            child = _show(root, commit, lp)
            for parent in parents:
                old = _show(root, parent, lp)
                if old is None:
                    continue
                if child is None:
                    res.v("LEDGER_REMOVED_IN_HISTORY", lp, "commit %s deleted the ledger" % commit[:12])
                    continue
                po, fo, ro = parse_ledger(old, lp)
                pn, fn, rn = parse_ledger(child, lp)
                if pn:
                    res.v("LEDGER_HISTORY_INVALID", lp, "commit %s: %s" % (commit[:12], pn[0]))
                elif not po:
                    _compare_ledger(res, lp, fo, ro, fn, rn, commit)


def validator_changes(root, base_ref):
    """Validator files that differ from the base branch (notice for reviewers: a PR that edits validator and ledger together)."""
    rc, out = _git(root, "rev-parse", "--verify", "--quiet", base_ref + "^{commit}")
    if rc != 0:
        return None
    changed = []
    for f in VALIDATOR_FILES:
        old = _show(root, base_ref, f)
        p = os.path.join(root, *f.split("/"))
        new = _read(p) if os.path.isfile(p) else None
        if old != new:
            changed.append(f)
    return changed
