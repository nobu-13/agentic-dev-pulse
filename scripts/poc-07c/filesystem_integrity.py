"""Filesystem Integrity Adapter (POC-07C-3, PoC only, standard library only).

Reads the artifacts of one run from a real directory tree, with fd-relative, non-following operations, and hands the
bytes it actually read to the existing S1/S2 checks (integrity.check_s2). Nothing in strict.py, integrity.py, the
schemas or the contract is changed.

What it does:
  * opens the base directory and every directory down to the publish root component by component with
    O_NOFOLLOW|O_DIRECTORY (symlinks and non-directories are refused), keeps the directory fds, never re-opens by path;
  * enumerates the publish root through those fds under an entry cap and a depth cap;
  * classifies every entry with lstat (no content read before the type is known); only regular files with a single link
    are read; symlinks, hard links, FIFOs, sockets, devices, unexpected directories are refused;
  * reads a file by lstat -> open(O_NOFOLLOW|O_NONBLOCK) -> fstat -> bounded read -> lstat/fstat again, comparing
    identity (device, inode, type, link count, size, mtime, ctime); the bytes passed on are exactly the bytes read;
  * re-checks the root chain at the end;
  * re-enumerates the publish root at the end (bounded, by name, nested directories opened again) and compares names,
    kinds, identities and metadata with the first enumeration (this narrows the window, it does not close it);
  * fails closed when a required OS capability is missing or on any unexpected exception;
  * a PASSED result carries a read-only ValidatedSnapshot of the bytes that were read (an in-process API contract,
    not a security boundary; authenticity is a C-4 / C-5 matter).

Limits (what it does NOT do): it does not prove absence of races. A change that keeps identity, size and timestamps
within the clock granularity between two checks is not detected by the metadata comparison (the Manifest hash check on the
very same bytes still applies). It does not defend against a privileged process, a hostile mount, or changes made to
ancestors above the verified base directory after the check. Requires Linux-style dir_fd support.
"""
import errno
import os
import stat
import sys
import types
from collections import Counter

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import strict as S  # noqa: E402
import integrity as I  # noqa: E402

FS_IDS = ["fs.capabilities", "fs.root_safe", "fs.enumeration", "fs.names", "fs.file_types", "fs.limits",
          "fs.read_consistency", "fs.fileset_unchanged", "fs.root_unchanged"]
REQUIRED = FS_IDS + I.required_checks("S2")

# PoC provisional enumeration limits: 20 files + manifest + a few directories + slack.
ENUM_MAX_ENTRIES = 64
ENUM_MAX_DEPTH = 4
READ_CHUNK = 65536


class FsViolation(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail))
        self.code, self.detail = code, detail


class SnapshotUnavailable(Exception):
    """Raised when a validated snapshot is requested for a result that is not PASSED."""


class ValidatedSnapshot:
    """Read-only record of what was verified: the bytes of every registered payload file plus the Manifest.
    Immutable by construction (frozen attributes, mapping proxies, bytes values). This is an API contract inside one
    Python process, NOT a security boundary: code in the same process can bypass it. It proves nothing about who produced
    the bytes; authenticity and an independent verifier are C-4 / C-5 matters."""
    __slots__ = ("_files", "_sha256", "run_id", "base_commit_sha", "manifest_path", "manifest_bytes", "manifest_sha256")

    def __init__(self, run_id, base_commit_sha, manifest_path, manifest_bytes, files):
        for k, v in files.items():
            if type(v) is not bytes:
                raise TypeError("snapshot values must be bytes")
        if type(manifest_bytes) is not bytes:
            raise TypeError("manifest bytes must be bytes")
        put = object.__setattr__
        put(self, "run_id", run_id)
        put(self, "base_commit_sha", base_commit_sha)
        put(self, "manifest_path", manifest_path)
        put(self, "manifest_bytes", manifest_bytes)
        put(self, "manifest_sha256", I.sha(manifest_bytes))
        put(self, "_files", types.MappingProxyType(dict(files)))
        put(self, "_sha256", types.MappingProxyType({k: I.sha(v) for k, v in files.items()}))

    def __setattr__(self, name, value):
        raise AttributeError("ValidatedSnapshot is read-only")

    def __delattr__(self, name):
        raise AttributeError("ValidatedSnapshot is read-only")

    @property
    def files(self):
        return self._files

    @property
    def sha256(self):
        return self._sha256


def classify_mode(mode):
    if stat.S_ISREG(mode):
        return "file"
    if stat.S_ISDIR(mode):
        return "dir"
    if stat.S_ISLNK(mode):
        return "symlink"
    if stat.S_ISFIFO(mode):
        return "fifo"
    if stat.S_ISSOCK(mode):
        return "socket"
    if stat.S_ISCHR(mode):
        return "chr"
    if stat.S_ISBLK(mode):
        return "blk"
    return "unknown"


def missing_capabilities(disable=()):
    miss = []
    for flag in ("O_NOFOLLOW", "O_DIRECTORY", "O_CLOEXEC", "O_NONBLOCK"):
        if not hasattr(os, flag):
            miss.append(flag)
    if os.open not in os.supports_dir_fd:
        miss.append("open(dir_fd)")
    if os.stat not in os.supports_dir_fd or os.stat not in os.supports_follow_symlinks:
        miss.append("stat(dir_fd, follow_symlinks)")
    if os.scandir not in os.supports_fd:
        miss.append("scandir(fd)")
    for fn in ("fstat", "read"):
        if not hasattr(os, fn):
            miss.append(fn)
    miss.extend("disabled:%s" % d for d in disable)
    return miss


def _ident(s):
    return (s.st_dev, s.st_ino)


def _meta(s):
    return (s.st_dev, s.st_ino, stat.S_IFMT(s.st_mode), s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


class _State:
    def __init__(self, base_dir, hooks):
        self.base_dir, self.hooks = base_dir, hooks or {}
        self.fds = []
        self.opens = 0
        self.payload_reads = 0
        self.manifest_reads = 0
        self.bytes_read = 0
        self.local = {}
        self.handed = {}
        self.verified = set()
        self.listing = {}
        self.root_meta = None
        self.notes = []

    def hook(self, name, info):
        fn = self.hooks.get(name)
        if fn is not None:
            fn(dict(info))

    def track(self, fd):
        self.fds.append(fd)
        return fd

    def close_all(self):
        for fd in reversed(self.fds):
            try:
                os.close(fd)
            except OSError:
                pass
        self.fds = []


def _classify_open_error(name, dfd):
    try:
        lst = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    except FileNotFoundError:
        return "fs.root_missing"
    except OSError:
        return "fs.root_open_failed"
    kind = classify_mode(lst.st_mode)
    if kind == "symlink":
        return "fs.root_symlink"
    if kind == "dir":
        return "fs.root_open_failed"
    return "fs.root_not_directory"


def _open_dir(st, name, dfd):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    try:
        fd = os.open(name, flags, dir_fd=dfd)
    except OSError as e:
        raise FsViolation(_classify_open_error(name, dfd), "%s (%s)" % (name, errno.errorcode.get(e.errno, e.errno)))
    st.opens += 1
    return st.track(fd)


def _read_file(st, e, cap, budget):
    """lstat -> open -> fstat (full metadata compared with the lstat) -> bounded read (cumulative budget) -> lstat by name
    -> fstat again. Returns the bytes read or raises FsViolation. `budget` is a one-element list holding the remaining
    number of bytes that may still be read in total."""
    name, dfd, rel = e["name"], e["dfd"], e["rel"]
    info = {"rel": rel, "abs": os.path.join(st.base_dir, rel)}
    try:
        l1 = os.stat(name, dir_fd=dfd, follow_symlinks=False)
    except OSError:
        raise FsViolation("fs.identity_changed", "%s vanished before open" % rel)
    if _meta(l1) != e["meta"]:
        raise FsViolation("fs.identity_changed", "%s changed since enumeration" % rel)
    st.hook("after_lstat", info)
    try:
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=dfd)
    except OSError as ex:
        raise FsViolation("fs.symlink" if ex.errno == errno.ELOOP else "fs.open_failed",
                          "%s (%s)" % (rel, errno.errorcode.get(ex.errno, ex.errno)))
    st.opens += 1
    try:
        f1 = os.fstat(fd)
        if _ident(f1) != _ident(l1) or stat.S_IFMT(f1.st_mode) != stat.S_IFMT(l1.st_mode):
            raise FsViolation("fs.identity_changed", "%s: the opened file is not the one that was checked" % rel)
        if not stat.S_ISREG(f1.st_mode):
            raise FsViolation("fs.not_regular", rel)
        if f1.st_nlink != 1:
            raise FsViolation("fs.hardlink", rel)
        if _meta(f1) != _meta(l1):
            raise FsViolation("fs.metadata_changed", "%s: size, link count or timestamps differ between lstat and fstat" % rel)
        if f1.st_size > cap:
            raise FsViolation("fs.file_too_large", "%s: %d bytes" % (rel, f1.st_size))
        st.hook("after_open", info)
        want, data = f1.st_size, bytearray()
        while len(data) < want:
            n = min(READ_CHUNK, want - len(data))
            if n > budget[0]:
                raise FsViolation("fs.read_budget_exceeded", "%s: the cumulative read budget is exhausted" % rel)
            chunk = os.read(fd, n)
            if not chunk:
                break
            budget[0] -= len(chunk)
            st.bytes_read += len(chunk)
            data += chunk
        if len(data) != want or os.read(fd, 1):
            raise FsViolation("fs.changed_during_read", "%s: size changed during the read" % rel)
        st.hook("after_read", info)
        try:
            l2 = os.stat(name, dir_fd=dfd, follow_symlinks=False)
        except OSError:
            raise FsViolation("fs.replaced_after_read", "%s: name no longer resolves" % rel)
        if _ident(l2) != _ident(f1) or l2.st_nlink != 1:
            raise FsViolation("fs.replaced_after_read", "%s: name now refers to another file" % rel)
        if _meta(os.fstat(fd)) != _meta(f1):
            raise FsViolation("fs.changed_during_read", "%s: metadata changed during the read" % rel)
        return bytes(data)
    finally:
        os.close(fd)


def _enumerate(st, root_fd, root_rel, max_entries, max_depth, kind_override):
    entries, total = [], 0
    stack = [(root_fd, root_rel, 1)]
    while stack:
        dfd, rel, depth = stack.pop()
        if depth > max_depth:
            raise FsViolation("fs.enumeration_depth", "deeper than %d" % max_depth)
        names = []
        with os.scandir(dfd) as it:
            for de in it:
                total += 1
                if total > max_entries:
                    raise FsViolation("fs.enumeration_limit", "more than %d entries" % max_entries)
                names.append(de.name)
        st.listing[rel] = {}
        for name in sorted(names):
            try:
                lst = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except OSError:
                raise FsViolation("fs.identity_changed", "%s vanished during enumeration" % name)
            kind = kind_override.get(name) or classify_mode(lst.st_mode)
            st.listing[rel][name] = (kind, _meta(lst))
            ent = {"name": name, "rel": rel + "/" + name, "dfd": dfd, "lst": lst, "meta": _meta(lst), "kind": kind,
                   "depth": depth}
            entries.append(ent)
            if kind == "dir":
                nfd = _open_dir(st, name, dfd)
                if _ident(os.fstat(nfd)) != _ident(lst):
                    raise FsViolation("fs.identity_changed", "%s: directory replaced during enumeration" % name)
                stack.append((nfd, ent["rel"], depth + 1))
    return entries


def _reenumerate_compare(st, root_fd, root_rel, max_entries, max_depth, kind_override):
    """Second, bounded walk of the publish root, repeated by name from the root fd (nested directories are opened again
    with O_NOFOLLOW, so a replaced directory is seen, not the old inode). Compares names, kinds, identities and
    metadata with the first enumeration. Only lstat and directory opens: no file content is read, so an added file is
    never read. Returns a list of differences (empty = identical). This narrows the window; it does not remove it."""
    diffs, total = [], 0
    try:
        if _meta(os.fstat(root_fd)) != st.root_meta:
            diffs.append("publish root metadata changed")
    except OSError:
        diffs.append("publish root no longer readable")
    stack = [(root_fd, root_rel, 1)]
    while stack and len(diffs) < 5:
        dfd, rel, depth = stack.pop()
        first = st.listing.get(rel)
        if first is None:
            diffs.append("unexpected directory %s" % rel)
            continue
        if depth > max_depth:
            diffs.append("deeper than %d" % max_depth)
            continue
        names = []
        try:
            with os.scandir(dfd) as it:
                for de in it:
                    total += 1
                    if total > max_entries:
                        diffs.append("more than %d entries on re-enumeration" % max_entries)
                        return diffs
                    names.append(de.name)
        except OSError:
            diffs.append("%s could not be listed again" % rel)
            continue
        added, removed = sorted(set(names) - set(first)), sorted(set(first) - set(names))
        if added or removed:
            diffs.append("%s: added=%s removed=%s" % (rel, added[:3], removed[:3]))
        for name in sorted(set(names) & set(first)):
            try:
                lst = os.stat(name, dir_fd=dfd, follow_symlinks=False)
            except OSError:
                diffs.append("%s/%s vanished" % (rel, name))
                continue
            kind = kind_override.get(name) or classify_mode(lst.st_mode)
            if (kind, _meta(lst)) != first[name]:
                diffs.append("%s/%s changed (kind, identity or metadata)" % (rel, name))
                continue
            if kind == "dir":
                try:
                    nfd = _open_dir(st, name, dfd)
                except FsViolation:
                    diffs.append("%s/%s could not be opened again" % (rel, name))
                    continue
                if _ident(os.fstat(nfd)) != _ident(lst):
                    diffs.append("%s/%s is another directory now" % (rel, name))
                    continue
                stack.append((nfd, rel + "/" + name, depth + 1))
    return diffs


def _run(rep, st, base_dir, ctx, platform, max_entries, max_depth):
    c, lim, run_id = ctx["contract"], ctx["limits"], ctx["run_id"]
    miss = missing_capabilities(platform.get("disable", ()))
    if miss:
        rep.fail("fs.capabilities", "fs.capability_missing", "missing: %s" % ", ".join(miss))
        return
    rep.ok("fs.capabilities")
    if not (isinstance(base_dir, str) and os.path.isabs(base_dir) and os.path.normpath(base_dir) == base_dir
            and "\x00" not in base_dir):
        rep.fail("fs.root_safe", "fs.root_invalid", "base directory must be a normalised absolute path")
        return
    root_rel = I.expand_template(c["publish_root"], run_id).rstrip("/")
    if I.path_problem(root_rel):
        rep.fail("fs.root_safe", "fs.root_invalid", "publish root from the contract is not an allowed path")
        return
    try:
        fd = st.track(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC))
        for comp in [p for p in base_dir.split("/") if p]:
            fd = _open_dir(st, comp, fd)
        base_fd, base_ident = fd, _ident(os.fstat(fd))
        chain, dfd = [], base_fd
        for comp in root_rel.split("/"):
            nfd = _open_dir(st, comp, dfd)
            chain.append((comp, dfd, _ident(os.fstat(nfd))))
            dfd = nfd
        root_fd = dfd
    except FsViolation as v:
        rep.fail("fs.root_safe", v.code, v.detail)
        return
    rep.ok("fs.root_safe")
    st.root_meta = _meta(os.fstat(root_fd))
    st.hook("after_root_open", {"root_rel": root_rel, "abs": os.path.join(base_dir, root_rel)})

    try:
        entries = _enumerate(st, root_fd, root_rel, max_entries, max_depth, platform.get("kind_override", {}))
    except FsViolation as v:
        rep.fail("fs.enumeration", v.code, v.detail)
        return
    rep.ok("fs.enumeration", "%d entries" % len(entries))
    st.hook("after_enumeration", {"root_rel": root_rel, "abs": os.path.join(base_dir, root_rel)})

    # names
    bad_names = [e["rel"] for e in entries if I.path_problem(e["rel"])]
    for e in entries:
        e["name_ok"] = e["rel"] not in bad_names
    if bad_names:
        rep.fail("fs.names", "fs.name_invalid", "entries outside the path allow-list: %s" % bad_names[:3])
    else:
        rep.ok("fs.names")

    def clean(e):
        return e["kind"] == "file" and e["lst"].st_nlink == 1 and e["name_ok"]
    mrel = I.expand_template(c["manifest_path"], run_id)
    required = {I.expand_template(r["path"], run_id) for r in c["required"]}
    ment = next((e for e in entries if e["rel"] == mrel), None)
    read_codes, limit_codes = [], []

    # manifest first: its registered paths decide which files are read
    mbytes = None
    if ment is not None and clean(ment):
        if ment["lst"].st_size > lim["json_bytes"]:
            limit_codes.append("fs.manifest_too_large")
        else:
            st.manifest_reads += 1
            try:
                mbytes = _read_file(st, ment, lim["json_bytes"], [lim["json_bytes"]])
            except FsViolation as v:
                read_codes.append(v.code)
    registered = set()
    if mbytes is not None:
        try:
            obj = S.load_json_bytes(mbytes)
            if isinstance(obj, dict) and isinstance(obj.get("files"), list):
                registered = {f["path"] for f in obj["files"] if isinstance(f, dict) and isinstance(f.get("path"), str)}
        except S.StrictError:
            registered = set()
    wanted = registered | required

    # types
    type_codes, unknown = [], []
    for e in entries:
        k = e["kind"]
        if k in ("symlink",):
            type_codes.append("fs.symlink")
        elif k in ("fifo", "socket", "chr", "blk"):
            type_codes.append("fs.not_regular")
        elif k == "unknown":
            unknown.append(e["rel"])
        elif k == "file" and e["lst"].st_nlink > 1:
            type_codes.append("fs.hardlink")
        elif k == "dir":
            if e["rel"] in wanted or e["rel"] == mrel:
                type_codes.append("fs.not_regular")
            elif not any(p.startswith(e["rel"] + "/") for p in wanted | {mrel}):
                type_codes.append("fs.unregistered_directory")
    if type_codes:
        rep.fail("fs.file_types", sorted(set(type_codes)), "refused entry types or link counts")
    elif unknown:
        rep.skip("fs.file_types", "unclassifiable file type for %s: not verified" % unknown[:3])
    else:
        rep.ok("fs.file_types")

    # limits, before any payload read
    payload = [e for e in entries if clean(e) and e["rel"] != mrel]
    read_set = [e for e in payload if e["rel"] in wanted]
    if len(payload) > min(c["max_files"], lim["files"]):
        limit_codes.append("fs.too_many_files")
    cap = min(c["max_bytes_per_file"], lim["file_bytes"])
    if any(e["lst"].st_size > cap for e in read_set):
        limit_codes.append("fs.file_too_large")
    if sum(e["lst"].st_size for e in read_set) > lim["total_bytes"]:
        limit_codes.append("fs.total_too_large")
    if limit_codes:
        rep.fail("fs.limits", sorted(set(limit_codes)), "payload not read")
    else:
        rep.ok("fs.limits")

    local = st.local
    if mbytes is not None:
        local[mrel] = mbytes
        st.handed[mrel] = I.sha(mbytes)
        st.verified.add(mrel)
    payload_budget = [platform.get("read_budget_override", lim["total_bytes"])]
    if not limit_codes:
        for e in sorted(read_set, key=lambda x: x["rel"]):
            st.payload_reads += 1
            try:
                b = _read_file(st, e, cap, payload_budget)
            except FsViolation as v:
                read_codes.append(v.code)
                continue
            local[e["rel"]] = b
            st.handed[e["rel"]] = I.sha(b)
            st.verified.add(e["rel"])
        for e in payload:
            if e["rel"] not in wanted:
                local[e["rel"]] = b""  # registered nowhere: kept only so that S2 reports it as unregistered; not read
    if read_codes:
        rep.fail("fs.read_consistency", sorted(set(read_codes)), "excluded from the local view")
    else:
        rep.ok("fs.read_consistency")

    st.hook("before_final_enumeration", {"root_rel": root_rel, "abs": os.path.join(base_dir, root_rel)})
    diffs = _reenumerate_compare(st, root_fd, root_rel, max_entries, max_depth, platform.get("kind_override", {}))
    if diffs:
        rep.fail("fs.fileset_unchanged", "fs.fileset_changed", "; ".join(diffs[:3]))
    else:
        rep.ok("fs.fileset_unchanged")

    st.hook("before_root_recheck", {"root_rel": root_rel, "abs": os.path.join(base_dir, root_rel)})
    try:
        if _ident(os.lstat(base_dir)) != base_ident:
            raise FsViolation("fs.root_replaced", "base directory now refers to another directory")
        for comp, parent_fd, ident in chain:
            now = os.stat(comp, dir_fd=parent_fd, follow_symlinks=False)
            if stat.S_ISLNK(now.st_mode) or _ident(now) != ident:
                raise FsViolation("fs.root_replaced", "%s no longer refers to the directory that was opened" % comp)
        rep.ok("fs.root_unchanged")
    except FsViolation as v:
        rep.fail("fs.root_unchanged", v.code, v.detail)
    except OSError:
        rep.fail("fs.root_unchanged", "fs.root_replaced", "root chain no longer resolves")

    if limit_codes:
        return  # payload was deliberately not read; S2 stays NOT_VERIFIED
    ev_path = next(p for p, k in ((I.expand_template(r["path"], run_id), r["kind"]) for r in c["required"]) if k == "evidence")
    s2 = I.check_s2(local.get(ev_path, b""), mbytes if mbytes is not None else b"", dict(local), ctx)
    for r in s2.records:
        rep._add(r.id, r.result, r.detail, r.codes)


class FsResult:
    def __init__(self, overall, codes, checks, problems, st):
        self.overall, self.codes, self.checks, self.problems = overall, codes, checks, problems
        self.local_paths = sorted(st.local)
        self.handed_sha256 = dict(st.handed)
        self.stats = {"opens": st.opens, "payload_reads": st.payload_reads, "manifest_reads": st.manifest_reads,
                      "bytes_read": st.bytes_read}
        self._snapshot = None  # set only for a PASSED result (see _attach_snapshot)

    @property
    def accepted(self):
        return self.overall == "PASSED"

    def get_snapshot(self):
        """The validated snapshot. Only a PASSED result has one; the bytes are the ones read during verification and the
        disk is not read again."""
        if self._snapshot is None:
            raise SnapshotUnavailable("no validated snapshot: the filesystem result is %s" % self.overall)
        return self._snapshot


def _attach_snapshot(res, st, ctx):
    """Build the snapshot from bytes that were actually read and verified (never from placeholders)."""
    mrel = I.expand_template(ctx["contract"]["manifest_path"], ctx["run_id"])
    payload = {p: b for p, b in st.local.items() if p != mrel}
    if mrel not in st.verified or set(payload) != (st.verified - {mrel}) or mrel not in st.local:
        res.overall, res.problems = "FAILED", sorted(set(res.problems) | {"fs.snapshot_inconsistent"})
        return
    res._snapshot = ValidatedSnapshot(ctx["run_id"], ctx["base_commit_sha"], mrel, st.local[mrel], payload)


def fs_verdict(checks, required):
    """Overall verdict from a list of {id, result, detail}. Missing, duplicate and unknown ids, or an invalid result,
    give FAILED; otherwise FAILED > NOT_VERIFIED > PASSED. Never trusts a bare 'all recorded checks passed'."""
    if not isinstance(checks, list):
        return "FAILED", ["fs.checks_malformed"]
    problems, ids = set(), []
    for c in checks:
        if not isinstance(c, dict) or not isinstance(c.get("id"), str):
            problems.add("fs.check_malformed")
            continue
        ids.append(c["id"])
        r = c.get("result")
        if not isinstance(r, str) or r not in I.RESULTS:
            problems.add("fs.result_invalid")
    cnt = Counter(ids)
    if any(n > 1 for n in cnt.values()):
        problems.add("fs.check_duplicate")
    if any(i not in required for i in cnt):
        problems.add("fs.check_unknown")
    if any(r not in cnt for r in required):
        problems.add("fs.check_missing")
    if problems:
        return "FAILED", sorted(problems)
    results = [c["result"] for c in checks]
    if "FAILED" in results:
        return "FAILED", []
    if "NOT_VERIFIED" in results:
        return "NOT_VERIFIED", []
    return "PASSED", []


def _check(base_dir, ctx, hooks, platform, max_entries, max_depth):
    rep = I.Report()
    st = _State(base_dir, hooks)
    try:
        _run(rep, st, base_dir, ctx, platform or {}, max_entries, max_depth)
    except Exception as e:  # fail closed
        if not rep.has("internal.error"):
            rep.fail("internal.error", "internal.exception", "%s: %s" % (type(e).__name__, str(e)[:100]))
    finally:
        st.close_all()
    rep.complete(REQUIRED)
    checks = rep.checks(REQUIRED)
    overall, problems = fs_verdict(checks, REQUIRED)
    res = FsResult(overall, sorted(rep.codes()), checks, problems, st)
    res.report = rep
    if overall == "PASSED":
        _attach_snapshot(res, st, ctx)
    return res


def check_filesystem(base_dir, ctx):
    """Public entry point. It takes exactly (base_dir, ctx): no hooks, no platform overrides, no limit overrides.
    (Keeping the test seams out of this signature is an interface separation, not a security boundary.)"""
    return _check(base_dir, ctx, None, None, ENUM_MAX_ENTRIES, ENUM_MAX_DEPTH)


def _check_filesystem_with_test_seams(base_dir, ctx, hooks=None, platform=None, max_entries=ENUM_MAX_ENTRIES,
                                      max_depth=ENUM_MAX_DEPTH):
    """TEST ONLY. Deterministic hook points, simulated capability loss (`platform['disable']`), simulated unclassifiable
    types (`platform['kind_override']`), a read-budget override and tighter enumeration limits. Not part of the public
    interface; production code must not call it."""
    return _check(base_dir, ctx, hooks, platform, max_entries, max_depth)
