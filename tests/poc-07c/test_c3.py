"""POC-07C-3 tests: Filesystem Integrity Adapter against real files in tests/poc-07c/.scratch/ (PoC only).

Expected values are NOT defined here: they are loaded from docs/evidence/phase-0/poc-07c/c3/test-cases.json, which was
written before the first run. This file only builds the artificial situations and measures. Every artificial file,
link, FIFO, socket and directory is created through `Scratch`, which registers it; cleanup removes exactly the registered
entries one by one (unlink / rmdir, never recursive). Nothing outside .scratch is read or written; no symlink or hard
link ever points outside .scratch; no device node is created.
"""
import hashlib
import json
import os
import platform as _platform
import signal
import socket
import stat
import sys
import time
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "poc-07c"))
sys.path.insert(0, HERE)
import filesystem_integrity as F  # noqa: E402
import integrity as I  # noqa: E402
import strict as S  # noqa: E402
from test_c2 import (BASE, CONTRACT_BYTES, CTX, D, DP, EVP, MPATH, NOW, ART, ART_N, ROOT_P, RUN_ID, SHA,  # noqa: E402
                     big_blobs, manifest_for, mf_with, pad)

SCRATCH = os.path.join(HERE, ".scratch")
CASES_PATH = os.path.join(ROOT, "docs", "evidence", "phase-0", "poc-07c", "c3", "test-cases.json")
with open(CASES_PATH, "rb") as _f:
    _CASES_BYTES = _f.read()
CASES_SHA256 = hashlib.sha256(_CASES_BYTES).hexdigest()
SPEC = json.loads(_CASES_BYTES)["cases"]
RECORDS = []
CLEANUP = {}
PNI = "PUBLICATION_NOT_IMPLEMENTED"


class Inconclusive(Exception):
    pass


class Scratch:
    """Registry-based scratch area. Everything lives under SCRATCH."""

    def __init__(self):
        self.created = []  # [kind, path] with kind in dir/file/link

    def _inside(self, p):
        assert p == SCRATCH or p.startswith(SCRATCH + os.sep), "refusing to touch %s" % p

    def start(self):
        if os.path.lexists(SCRATCH):
            raise RuntimeError("%s already exists: refusing to start" % SCRATCH)
        self.created = []  # R1: a second module in the same process may start a fresh scratch area
        os.mkdir(SCRATCH)
        self.created.append(["dir", SCRATCH])

    def mkdir(self, p):
        self._inside(p)
        os.mkdir(p)
        self.created.append(["dir", p])

    def write(self, p, b):
        self._inside(p)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o644)
        try:
            os.write(fd, b) if b else None
        finally:
            os.close(fd)
        self.created.append(["file", p])

    def symlink(self, target, p):
        self._inside(p)
        assert not os.path.isabs(target), "symlink targets are relative names inside the scratch area"
        os.symlink(target, p)
        self.created.append(["link", p])

    def link(self, src, p):
        self._inside(src)
        self._inside(p)
        os.link(src, p)
        self.created.append(["file", p])

    def mkfifo(self, p):
        self._inside(p)
        os.mkfifo(p)
        self.created.append(["file", p])

    def socket_at(self, p):
        self._inside(p)
        parent, name = os.path.split(p)
        pfd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            try:
                s.bind("/proc/self/fd/%d/%s" % (pfd, name))
            finally:
                s.close()
        except OSError as e:
            raise Inconclusive("cannot create a Unix socket safely here: %s" % e)
        finally:
            os.close(pfd)
        self.created.append(["file", p])

    # --- operations used by hooks (all inside the scratch area)
    def replace_file(self, p, b):
        tmp = p + ".swap"
        self.write(tmp, b)
        os.replace(tmp, p)

    def replace_with_symlink(self, p, target):
        tmp = p + ".swap"
        self.symlink(target, tmp)
        os.replace(tmp, p)

    def replace_with_fifo(self, p):
        tmp = p + ".swap"
        self.mkfifo(tmp)
        os.replace(tmp, p)

    def replace_dir(self, src, files):
        """Rename directory `src` to `src-old` and create a new `src` holding `files` (name -> bytes)."""
        self._inside(src)
        old = src + "-old"
        os.rename(src, old)
        for ent in self.created:
            if ent[1] == src or ent[1].startswith(src + os.sep):
                ent[1] = old + ent[1][len(src):]
        self.mkdir(src)
        for n, b in files.items():
            self.write(os.path.join(src, n), b)

    def append(self, p, b):
        self._inside(p)
        fd = os.open(p, os.O_WRONLY | os.O_APPEND)
        try:
            os.write(fd, b)
        finally:
            os.close(fd)

    def rewrite_same_size(self, p, b):
        self._inside(p)
        fd = os.open(p, os.O_WRONLY)
        try:
            os.write(fd, b)
        finally:
            os.close(fd)

    def rename_dir_and_link_back(self, src, dst):
        self._inside(src)
        self._inside(dst)
        os.rename(src, dst)
        for ent in self.created:
            if ent[1] == src or ent[1].startswith(src + os.sep):
                ent[1] = dst + ent[1][len(src):]
        self.symlink(os.path.basename(dst), src)

    def snapshot(self, base):
        pre = base + os.sep
        return sorted((k, p[len(SCRATCH) + 1:]) for k, p in self.created if p == base or p.startswith(pre))

    def cleanup(self):
        removed, problems = 0, []
        for kind, p in reversed(self.created):
            try:
                if kind == "dir":
                    os.rmdir(p)
                else:
                    os.unlink(p)
                removed += 1
            except FileNotFoundError:
                pass
            except OSError as e:
                problems.append("%s %s: %s" % (kind, p, e))
        leftover = sorted(os.listdir(SCRATCH)) if os.path.isdir(SCRATCH) else []
        return {"registered_entries": len(self.created), "removed": removed, "problems": problems,
                "scratch_exists_after": os.path.lexists(SCRATCH), "leftover_top_level": leftover}


SC = Scratch()


def make_run(name, art=None, skip=(), override=None, comp_map=None, no_root=False):
    """Create <scratch>/<name>/ as a repository-root stand-in holding docs/evidence/runs/<run_id>/... from `art`."""
    art = art or ART
    override = override or {}
    comp_map = comp_map or {}
    base = os.path.join(SCRATCH, name)
    SC.mkdir(base)
    if no_root:
        return base
    parent_of = {}
    real = base
    for comp in ROOT_P.strip("/").split("/"):
        real_name = comp_map.get(comp, comp)
        parent_of[real_name] = (real, comp)
        real = os.path.join(real, real_name)
        SC.mkdir(real)
    files = dict(art["local_files"])
    files.update(override)
    for rel, b in files.items():
        if rel in skip:
            continue
        # files live below the (possibly renamed) real directories
        parts = rel.split("/")
        parts = [comp_map.get(x, x) if i < len(parts) - 1 else x for i, x in enumerate(parts)]
        SC.write(os.path.join(base, *parts), b)
    for comp, real_name in comp_map.items():
        par, _ = parent_of[real_name]
        SC.symlink(real_name, os.path.join(par, comp))
    return base


def rootdir(base):
    return os.path.join(base, ROOT_P.rstrip("/"))


def act(res, extra=None):
    return {"overall": res.overall, "codes": res.codes, "extra": extra, "problems": res.problems,
            "stats": res.stats, "local_paths": res.local_paths}


class _Timeout(Exception):
    pass


def _alarm(sec):
    def h(signum, frame):
        raise _Timeout("blocked")
    signal.signal(signal.SIGALRM, h)
    signal.alarm(sec)


def hook_for(rel, fn):
    return lambda info: fn(info) if info.get("rel") == rel else None


BUILDERS = {}


def case(cid):
    def deco(fn):
        BUILDERS[cid] = fn
        return fn
    return deco


def run_fs(base, ctx=None, **kw):
    # R1: the test seams (hooks, platform, max_entries, ...) are no longer accepted by the public check_filesystem;
    # the tests call the test-only entry point. Same arguments, same meaning, no change to any expectation.
    return F._check_filesystem_with_test_seams(base, ctx or CTX, **kw)


def sha_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------------------------------------------------------- C3-01
@case("normal_basic")
def _(n):
    base = make_run(n)
    r = run_fs(base)
    ok = set(r.handed_sha256) == set(ART["local_files"]) and all(
        r.handed_sha256[rel] == sha_of(os.path.join(base, rel)) for rel in ART["local_files"])
    return act(r, ok)


@case("normal_with_optional_notes")
def _(n):
    base = make_run(n, art=ART_N)
    r = run_fs(base)
    ok = set(r.handed_sha256) == set(ART_N["local_files"]) and all(
        r.handed_sha256[rel] == sha_of(os.path.join(base, rel)) for rel in ART_N["local_files"])
    return act(r, ok)


@case("normal_check_ids_exact")
def _(n):
    r = run_fs(make_run(n))
    ids = [c["id"] for c in r.checks]
    return {"value": ids == F.REQUIRED and len(set(ids)) == len(ids)}


# ---------------------------------------------------------------- C3-02
@case("missing_data_json")
def _(n):
    return act(run_fs(make_run(n, skip=[DP])))


@case("missing_evidence_json")
def _(n):
    return act(run_fs(make_run(n, skip=[EVP])))


@case("missing_manifest")
def _(n):
    return act(run_fs(make_run(n, skip=[MPATH])))


# ---------------------------------------------------------------- C3-03
@case("unregistered_file_root")
def _(n):
    base = make_run(n)
    SC.write(os.path.join(rootdir(base), "stray.txt"), b"stray\n")
    return act(run_fs(base))


@case("unregistered_empty_dir")
def _(n):
    base = make_run(n)
    SC.mkdir(os.path.join(rootdir(base), "emptydir"))
    return act(run_fs(base))


# ---------------------------------------------------------------- C3-04
@case("tamper_same_size")
def _(n):
    new = ART["local_files"][DP].replace(b"data", b"DATA", 1)
    assert len(new) == len(ART["local_files"][DP]) and new != ART["local_files"][DP]
    return act(run_fs(make_run(n, override={DP: new})))


@case("tamper_evidence")
def _(n):
    new = ART["evidence_bytes"].replace(b"changelog/a", b"changelog/b")
    assert new != ART["evidence_bytes"] and len(new) == len(ART["evidence_bytes"])
    return act(run_fs(make_run(n, override={EVP: new})))


# ---------------------------------------------------------------- C3-05
@case("empty_data_file")
def _(n):
    return act(run_fs(make_run(n, override={DP: b""})))


@case("size_mismatch_shorter")
def _(n):
    return act(run_fs(make_run(n, override={DP: ART["local_files"][DP][:-3]})))


# ---------------------------------------------------------------- C3-06
@case("similar_dir_name_not_read")
def _(n):
    sib_rel = ROOT_P[:-1] + "-x/notes-a.md"
    mb, _local = mf_with([(sib_rel, b"# sibling\n", "doc")])
    base = make_run(n, override={MPATH: mb})
    SC.mkdir(os.path.join(base, ROOT_P[:-1] + "-x"))
    SC.write(os.path.join(base, sib_rel), b"# sibling\n")
    r = run_fs(base)
    return act(r, sib_rel not in r.local_paths and r.stats["payload_reads"] == 2)


@case("traversal_decoy_not_read")
def _(n):
    mb, _local = mf_with([(ROOT_P + "../decoy.txt", b"decoy\n", "doc")])
    base = make_run(n, override={MPATH: mb})
    SC.write(os.path.join(base, "docs/evidence/runs/decoy.txt"), b"decoy\n")
    r = run_fs(base)
    bad = {ROOT_P + "../decoy.txt", "docs/evidence/runs/decoy.txt"}
    return act(r, not (bad & set(r.local_paths)) and r.stats["payload_reads"] == 2)


@case("absolute_path_decoy_not_read")
def _(n):
    base = os.path.join(SCRATCH, n)
    decoy = os.path.join(base, "decoy-abs.txt")
    mb, _local = mf_with([(decoy, b"decoy\n", "doc")])
    base = make_run(n, override={MPATH: mb})
    SC.write(decoy, b"decoy\n")
    r = run_fs(base)
    return act(r, decoy not in r.local_paths and r.stats["payload_reads"] == 2)


@case("root_missing")
def _(n):
    return act(run_fs(make_run(n, no_root=True)))


@case("invalid_filename_on_disk")
def _(n):
    base = make_run(n)
    rel = ROOT_P + "notes a.md"
    SC.write(os.path.join(base, rel), b"# x\n")
    r = run_fs(base)
    return act(r, rel not in r.local_paths and r.stats["payload_reads"] == 2)


# ---------------------------------------------------------------- C3-07
@case("symlink_registered_file")
def _(n):
    base = make_run(n, skip=[DP])
    SC.symlink("evidence.json", os.path.join(rootdir(base), "data.json"))
    r = run_fs(base)
    return act(r, DP not in r.local_paths)


@case("symlink_directory")
def _(n):
    base = make_run(n)
    SC.mkdir(os.path.join(rootdir(base), "real-dir"))
    SC.symlink("real-dir", os.path.join(rootdir(base), "linkdir"))
    return act(run_fs(base))


@case("symlink_publish_root")
def _(n):
    return act(run_fs(make_run(n, comp_map={RUN_ID: RUN_ID + "-real"})))


@case("symlink_ancestor")
def _(n):
    return act(run_fs(make_run(n, comp_map={"evidence": "evidence-real"})))


# ---------------------------------------------------------------- C3-08
@case("hardlink_registered")
def _(n):
    base = make_run(n)
    SC.link(os.path.join(rootdir(base), "data.json"), os.path.join(rootdir(base), "notes-hl.md"))
    return act(run_fs(base))


@case("hardlink_from_outside_root")
def _(n):
    base = make_run(n, skip=[DP])
    outside = os.path.join(base, "outside.txt")
    SC.write(outside, ART["local_files"][DP])
    SC.link(outside, os.path.join(rootdir(base), "data.json"))
    return act(run_fs(base))


# ---------------------------------------------------------------- C3-09
@case("fifo_registered")
def _(n):
    base = make_run(n, skip=[DP])
    SC.mkfifo(os.path.join(rootdir(base), "data.json"))
    t0 = time.monotonic()
    _alarm(10)
    try:
        r = run_fs(base)
    finally:
        signal.alarm(0)
    return act(r, time.monotonic() - t0 < 5.0)


@case("directory_at_registered_path")
def _(n):
    base = make_run(n, skip=[DP])
    SC.mkdir(os.path.join(rootdir(base), "data.json"))
    return act(run_fs(base))


@case("socket_registered")
def _(n):
    base = make_run(n, skip=[DP])
    SC.socket_at(os.path.join(rootdir(base), "data.json"))
    return act(run_fs(base))


@case("classify_special_modes_unit")
def _(n):
    modes = [stat.S_IFREG | 0o644, stat.S_IFDIR | 0o755, stat.S_IFLNK | 0o777, stat.S_IFIFO | 0o600,
             stat.S_IFSOCK | 0o600, stat.S_IFCHR | 0o600, stat.S_IFBLK | 0o600, 0]
    return {"value": [F.classify_mode(m) for m in modes]}


@case("capability_missing_fail_closed")
def _(n):
    r = run_fs(make_run(n), platform={"disable": ["O_NOFOLLOW"]})
    s = r.stats
    return act(r, s["opens"] == 0 and s["payload_reads"] == 0 and s["manifest_reads"] == 0)


@case("unclassifiable_type_not_verified")
def _(n):
    base = make_run(n)
    SC.write(os.path.join(rootdir(base), "mystery.bin"), b"m\n")
    r = run_fs(base, platform={"kind_override": {"mystery.bin": "unknown"}})
    detail = next(c["detail"] for c in r.checks if c["id"] == "fs.file_types")
    return act(r, "unclassifiable" in detail)


# ---------------------------------------------------------------- C3-10
@case("swap_regular_between_lstat_open")
def _(n):
    base = make_run(n)
    hk = {"after_lstat": hook_for(DP, lambda i: SC.replace_file(i["abs"], b'{"swapped": true}\n'))}
    r = run_fs(base, hooks=hk)
    return act(r, DP not in r.local_paths)


@case("swap_to_symlink_between_lstat_open")
def _(n):
    base = make_run(n)
    hk = {"after_lstat": hook_for(DP, lambda i: SC.replace_with_symlink(i["abs"], "evidence.json"))}
    r = run_fs(base, hooks=hk)
    return act(r, DP not in r.local_paths)


@case("append_after_open")
def _(n):
    base = make_run(n)
    hk = {"after_open": hook_for(DP, lambda i: SC.append(i["abs"], b"appended"))}
    return act(run_fs(base, hooks=hk))


@case("same_size_rewrite_after_open")
def _(n):
    base = make_run(n)
    orig = ART["local_files"][DP]
    new = orig.replace(b"data", b"DATA", 1)

    def go(i):
        time.sleep(0.05)
        SC.rewrite_same_size(i["abs"], new)
    return act(run_fs(base, hooks={"after_open": hook_for(DP, go)}))


@case("replace_after_read")
def _(n):
    base = make_run(n)
    new = b'{"replaced": "different content after the read"}\n'
    hk = {"after_read": hook_for(DP, lambda i: SC.replace_file(i["abs"], new))}
    r = run_fs(base, hooks=hk)
    orig_sha = SHA(ART["local_files"][DP])
    ok = r.handed_sha256.get(DP) in (None, orig_sha) and SHA(new) not in r.handed_sha256.values() and DP not in r.local_paths
    return act(r, ok)


@case("root_replaced_after_open")
def _(n):
    base = make_run(n)
    hk = {"after_root_open": lambda i: SC.rename_dir_and_link_back(i["abs"], i["abs"] + "-moved")}
    return act(run_fs(base, hooks=hk))


@case("benign_hook_pass")
def _(n):
    base = make_run(n)
    calls = []
    hk = {k: (lambda i, k=k: calls.append(k)) for k in
          ("after_root_open", "after_enumeration", "after_lstat", "after_open", "after_read", "before_root_recheck")}
    r = run_fs(base, hooks=hk)
    return act(r, len(calls) > 0)


# ---------------------------------------------------------------- C3-11
@case("files_at_limit_20")
def _(n):
    mb, local = manifest_for(big_blobs(20, 200))
    base = make_run(n, art={"local_files": local})
    return act(run_fs(base))


@case("files_21_on_disk")
def _(n):
    base = make_run(n)
    for i in range(19):
        SC.write(os.path.join(rootdir(base), "x%02d.txt" % i), b"x")
    r = run_fs(base)
    return act(r, r.stats["payload_reads"] == 0)


@case("enumeration_cap_tightened")
def _(n):
    base = make_run(n)
    for i in range(5):
        SC.write(os.path.join(rootdir(base), "x%02d.txt" % i), b"x")
    r = run_fs(base, max_entries=5)
    return act(r, r.stats["payload_reads"] == 0 and r.stats["manifest_reads"] == 0)


@case("file_size_over_tightened_limit")
def _(n):
    mx = max(f["bytes"] for f in ART["manifest"]["files"])
    ctx = I.make_ctx(CONTRACT_BYTES, RUN_ID, BASE, NOW, limits={"file_bytes": mx - 1})
    r = run_fs(make_run(n), ctx=ctx)
    return act(r, r.stats["payload_reads"] == 0)


@case("total_over_tightened")
def _(n):
    tot = sum(f["bytes"] for f in ART["manifest"]["files"])
    ctx = I.make_ctx(CONTRACT_BYTES, RUN_ID, BASE, NOW, limits={"total_bytes": tot - 1})
    r = run_fs(make_run(n), ctx=ctx)
    return act(r, r.stats["payload_reads"] == 0)


@case("ceiling_1MiB_file_ok")
def _(n):
    blobs = {EVP: ART["evidence_bytes"], DP: pad(ART["local_files"][DP], 1048576)}
    mb, local = manifest_for(blobs)
    return act(run_fs(make_run(n, art={"local_files": local})))


@case("ceiling_plus_one_rejected")
def _(n):
    blobs = {EVP: ART["evidence_bytes"], DP: pad(ART["local_files"][DP], 1048576)}
    mb, local = manifest_for(blobs)
    local = dict(local)
    local[DP] = blobs[DP] + b" "
    r = run_fs(make_run(n, art={"local_files": local}))
    return act(r, r.stats["payload_reads"] == 0)


@case("manifest_over_limit")
def _(n):
    r = run_fs(make_run(n, override={MPATH: pad(ART["manifest_bytes"], 1048577)}))
    return act(r, r.stats["manifest_reads"] == 0 and r.stats["payload_reads"] == 0)


# ---------------------------------------------------------------- C3-12
@case("hook_exception_fail_closed")
def _(n):
    def boom(i):
        raise RuntimeError("injected failure")
    return act(run_fs(make_run(n), hooks={"after_enumeration": boom}))


def _all_pass_checks():
    return [{"id": i, "result": "PASSED", "detail": ""} for i in F.REQUIRED]


@case("verdict_missing_id")
def _(n):
    rep = I.Report()
    for i in F.REQUIRED[:-1]:
        rep.ok(i)
    return {"value": {"legacy_accepted": rep.accepted, "verdict": F.fs_verdict(rep.checks(F.REQUIRED), F.REQUIRED)[0]}}


@case("verdict_duplicate_id")
def _(n):
    c = _all_pass_checks()
    return {"value": F.fs_verdict(c + [dict(c[0])], F.REQUIRED)[0]}


@case("verdict_unknown_id")
def _(n):
    c = _all_pass_checks()
    return {"value": F.fs_verdict(c + [{"id": "bogus.check", "result": "PASSED", "detail": ""}], F.REQUIRED)[0]}


@case("verdict_not_run_is_not_verified")
def _(n):
    rep = I.Report()
    rep.complete(F.REQUIRED)
    return {"value": F.fs_verdict(rep.checks(F.REQUIRED), F.REQUIRED)[0]}


@case("fs_pass_then_publication_refused")
def _(n):
    r = run_fs(make_run(n))
    if not r.accepted:
        return {"value": ["filesystem result was not PASSED", r.overall]}
    s2_ids = I.required_checks("S2")
    vr = I.build_validation_result("S2", [c for c in r.checks if c["id"] in s2_ids], CTX, manifest_bytes=ART["manifest_bytes"])
    return {"value": list(I.publication_decision(D(vr), CTX)[:2])}


# ---------------------------------------------------------------- machinery
def judge(expect, actual, exc, inconclusive):
    if inconclusive:
        return "INCONCLUSIVE"
    if exc:
        return "EXCEPTION"
    if "value" in expect:
        return "PASS" if actual.get("value") == expect["value"] else "FAIL"
    exp_codes = expect.get("codes", [])
    if "internal.exception" in actual["codes"] and "internal.exception" not in exp_codes:
        return "EXCEPTION"
    if expect["overall"] == "PASSED" and actual["overall"] != "PASSED":
        return "FALSE_REJECT"
    if expect["overall"] != "PASSED" and actual["overall"] == "PASSED":
        return "FALSE_ACCEPT"
    if actual["overall"] != expect["overall"]:
        return "FAIL"
    if expect["overall"] == "PASSED":
        if actual["codes"]:
            return "FAIL"
    elif not set(exp_codes) <= set(actual["codes"]):
        return "FAIL"
    if expect.get("extra") and actual.get("extra") is not True:
        return "FAIL"
    return "PASS"


def run_group(tc, test_id):
    group = [c for c in SPEC if c["test_id"] == test_id]
    assert group, "no cases for %s" % test_id
    for idx, spec in enumerate(group):
        cid = spec["case_id"]
        name = "%s-%02d" % (test_id.replace("-", "").lower(), idx)
        with tc.subTest(test_id=test_id, case=cid):
            exc, actual, inconclusive, note = None, {}, False, None
            before = len(SC.created)
            try:
                actual = BUILDERS[cid](name)
            except Inconclusive as e:
                inconclusive, note = True, str(e)
            except Exception as e:
                exc = "%s: %s" % (type(e).__name__, e)
            created = SC.snapshot(os.path.join(SCRATCH, name)) if os.path.lexists(os.path.join(SCRATCH, name)) else []
            verdict = judge(spec["expect"], actual, exc, inconclusive)
            RECORDS.append({"test_id": test_id, "case_id": cid, "priority": spec["priority"], "description": spec["description"],
                            "input": {"scratch_case_dir": name, "created_entries": created[:40], "created_total": len(created)},
                            "expected": spec["expect"], "actual": actual, "exception": exc, "note": note, "verdict": verdict})
            if inconclusive:
                tc.skipTest(note)
            tc.assertEqual(verdict, "PASS", "%s/%s expected=%r actual=%r exc=%r" % (test_id, cid, spec["expect"], actual, exc))


def build_summary():
    cnt = {}
    for r in RECORDS:
        cnt[r["verdict"]] = cnt.get(r["verdict"], 0) + 1
    per = {}
    for r in RECORDS:
        d = per.setdefault(r["test_id"], {"cases": 0, "PASS": 0, "priority_P0": 0})
        d["cases"] += 1
        d["PASS"] += r["verdict"] == "PASS"
        d["priority_P0"] += r["priority"] == "P0"
    p0 = [r for r in RECORDS if r["priority"] == "P0"]
    return {"test_ids": len(per), "cases": len(RECORDS), "PASS": cnt.get("PASS", 0),
            "FAIL": sum(v for k, v in cnt.items() if k in ("FAIL", "FALSE_ACCEPT", "FALSE_REJECT", "EXCEPTION")),
            "SKIPPED": 0, "INCONCLUSIVE": cnt.get("INCONCLUSIVE", 0), "false_accept": cnt.get("FALSE_ACCEPT", 0),
            "false_reject": cnt.get("FALSE_REJECT", 0), "exceptions": cnt.get("EXCEPTION", 0),
            "p0_cases": len(p0), "p0_pass": sum(r["verdict"] == "PASS" for r in p0), "per_test_id": per}


def setUpModule():
    SC.start()


def tearDownModule():
    CLEANUP.update(SC.cleanup())
    path = os.environ.get("ADP_C3_RESULTS")
    if not path:
        return
    out = {"schema": "poc-07c-3-results/v1", "python": _platform.python_version(), "platform": sys.platform,
           "cases_file_sha256": CASES_SHA256, "summary": build_summary(), "cleanup": CLEANUP, "records": RECORDS}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


class C3(unittest.TestCase):
    def test_C3_01(self):
        run_group(self, "C3-01")

    def test_C3_02(self):
        run_group(self, "C3-02")

    def test_C3_03(self):
        run_group(self, "C3-03")

    def test_C3_04(self):
        run_group(self, "C3-04")

    def test_C3_05(self):
        run_group(self, "C3-05")

    def test_C3_06(self):
        run_group(self, "C3-06")

    def test_C3_07(self):
        run_group(self, "C3-07")

    def test_C3_08(self):
        run_group(self, "C3-08")

    def test_C3_09(self):
        run_group(self, "C3-09")

    def test_C3_10(self):
        run_group(self, "C3-10")

    def test_C3_11(self):
        run_group(self, "C3-11")

    def test_C3_12(self):
        run_group(self, "C3-12")


class ZZCatalogC3(unittest.TestCase):
    def test_every_case_in_the_spec_was_recorded(self):
        have = {(r["test_id"], r["case_id"]) for r in RECORDS}
        want = {(c["test_id"], c["case_id"]) for c in SPEC}
        self.assertEqual(sorted(want - have), [])
        self.assertEqual(sorted(have - want), [])
        self.assertEqual(sorted(set(BUILDERS) - {c["case_id"] for c in SPEC}), [], "builder without a spec entry")


if __name__ == "__main__":
    unittest.main()
