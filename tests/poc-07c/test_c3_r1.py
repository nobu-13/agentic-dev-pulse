"""POC-07C-3-R1 tests (audit remediation R21-R24). Separate module: the 50 C-3 cases and the 690 C-2-R1 cases are not touched.

Expected values come from docs/evidence/phase-0/poc-07c/c3/r1/test-cases.json (fixed before the implementation).
All artificial entries live in tests/poc-07c/.scratch/ and are created/removed through test_c3.Scratch.
"""
import hashlib
import json
import os
import platform as _platform
import signal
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
import test_c3 as T  # noqa: E402

SC, ART, CTX = T.SC, T.ART, T.CTX
DP, EVP, MPATH, SHA, D = T.DP, T.EVP, T.MPATH, T.SHA, T.D
make_run, rootdir, run_fs, act, hook_for = T.make_run, T.rootdir, T.run_fs, T.act, T.hook_for

CASES_PATH = os.path.join(ROOT, "docs", "evidence", "phase-0", "poc-07c", "c3", "r1", "test-cases.json")
with open(CASES_PATH, "rb") as _f:
    _BYTES = _f.read()
CASES_SHA256 = hashlib.sha256(_BYTES).hexdigest()
SPEC = json.loads(_BYTES)["cases"]
RECORDS, CLEANUP, BUILDERS = [], {}, {}
DATA = ART["local_files"][DP]


def case(cid):
    def deco(fn):
        BUILDERS[cid] = fn
        return fn
    return deco


def data_path(base):
    return os.path.join(rootdir(base), "data.json")


def touch_same_bytes(path):
    time.sleep(0.05)
    SC.rewrite_same_size(path, DATA)


def sha_of(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---------------------------------------------------------------- R21
@case("late_unregistered_file_added")
def _(n):
    base = make_run(n)
    late = os.path.join(rootdir(base), "late.txt")
    r = run_fs(base, hooks={"after_enumeration": lambda i: SC.write(late, b"late\n")})
    ok = (T.ROOT_P + "late.txt") not in r.local_paths and r.stats["payload_reads"] == 2 and SHA(b"late\n") not in r.handed_sha256.values()
    return act(r, ok)


@case("registered_file_removed_after_read")
def _(n):
    base = make_run(n)
    return act(run_fs(base, hooks={"after_read": hook_for(EVP, lambda i: os.unlink(data_path(base)))}))


@case("read_file_replaced_same_content_new_inode")
def _(n):
    base = make_run(n)
    return act(run_fs(base, hooks={"after_read": hook_for(EVP, lambda i: SC.replace_file(data_path(base), DATA))}))


@case("read_file_rewritten_in_place_same_bytes")
def _(n):
    base = make_run(n)
    return act(run_fs(base, hooks={"after_read": hook_for(EVP, lambda i: touch_same_bytes(data_path(base)))}))


@case("nested_directory_replaced")
def _(n):
    base = make_run(n)
    sub = os.path.join(rootdir(base), "sub")
    SC.mkdir(sub)
    SC.write(os.path.join(sub, "a.txt"), b"a\n")
    return act(run_fs(base, hooks={"after_enumeration": lambda i: SC.replace_dir(sub, {"b.txt": b"replacement\n"})}))


@case("many_files_added_bounded")
def _(n):
    base = make_run(n)

    def add(i):
        for k in range(70):
            SC.write(os.path.join(rootdir(base), "m%02d.txt" % k), b"m")
    t0 = time.monotonic()
    r = run_fs(base, hooks={"after_enumeration": add})
    ok = r.stats["payload_reads"] == 2 and not any("/m" in p for p in r.local_paths) and time.monotonic() - t0 < 5.0
    return act(r, ok)


# ---------------------------------------------------------------- R22
@case("snapshot_available_when_passed")
def _(n):
    base = make_run(n)
    r = run_fs(base)
    snap = r.get_snapshot()
    payload = {EVP, DP}
    ok = (set(snap.files) == payload and MPATH not in snap.files and snap.manifest_path == MPATH
          and snap.manifest_bytes == open(os.path.join(base, MPATH), "rb").read()
          and snap.manifest_sha256 == sha_of(os.path.join(base, MPATH))
          and all(snap.sha256[p] == sha_of(os.path.join(base, p)) and snap.files[p] == open(os.path.join(base, p), "rb").read() for p in payload)
          and all(len(b) > 0 for b in snap.files.values()))
    return act(r, ok)


def _refused(r):
    try:
        r.get_snapshot()
        return False
    except F.SnapshotUnavailable:
        return True


@case("snapshot_refused_when_failed")
def _(n):
    new = DATA.replace(b"data", b"DATA", 1)
    r = run_fs(make_run(n, override={DP: new}))
    return act(r, _refused(r))


@case("snapshot_refused_when_not_verified")
def _(n):
    base = make_run(n)
    SC.write(os.path.join(rootdir(base), "mystery.bin"), b"m\n")
    r = run_fs(base, platform={"kind_override": {"mystery.bin": "unknown"}})
    return act(r, _refused(r))


@case("snapshot_mapping_immutable")
def _(n):
    snap = run_fs(make_run(n)).get_snapshot()
    out = []

    def set_item():
        snap.files[EVP] = b"x"

    def del_item():
        del snap.files[EVP]
    for fn in (set_item, del_item):
        try:
            fn()
            out.append("allowed")
        except TypeError:
            out.append("TypeError")
    try:
        snap.manifest_bytes = b"x"
        out.append("allowed")
    except AttributeError:
        out.append("AttributeError")
    out.append(all(type(v) is bytes for v in snap.files.values()) and type(snap.manifest_bytes) is bytes)
    return {"value": out}


@case("snapshot_unchanged_after_disk_change")
def _(n):
    base = make_run(n)
    r = run_fs(base)
    snap = r.get_snapshot()
    originals = {p: bytes(b) for p, b in snap.files.items()}
    SC.rewrite_same_size(data_path(base), DATA.replace(b"data", b"DATA", 1))
    os.unlink(os.path.join(rootdir(base), "evidence.json"))
    calls = []
    real_open = os.open
    os.open = lambda *a, **k: (calls.append(a[0]), real_open(*a, **k))[1]
    try:
        same = all(snap.files[p] == originals[p] and snap.sha256[p] == SHA(originals[p]) for p in originals)
    finally:
        os.open = real_open
    return {"value": {"snapshot_unchanged": same, "no_os_open_on_access": not calls}}


# ---------------------------------------------------------------- R23
@case("metadata_changed_between_lstat_and_open")
def _(n):
    base = make_run(n)
    return act(run_fs(base, hooks={"after_lstat": hook_for(DP, lambda i: touch_same_bytes(data_path(base)))}))


@case("read_budget_exceeded")
def _(n):
    return act(run_fs(make_run(n), platform={"read_budget_override": len(DATA)}))


@case("read_budget_exact_boundary")
def _(n):
    return act(run_fs(make_run(n), platform={"read_budget_override": len(DATA) + len(ART["evidence_bytes"])}))


@case("fd_release_after_exception")
def _(n):
    base = make_run(n)

    def lowest_free():
        fd = os.dup(2)
        os.close(fd)
        return fd

    def boom(i):
        raise RuntimeError("injected while a file descriptor is open")
    before = lowest_free()
    r = run_fs(base, hooks={"after_open": boom})
    after = lowest_free()
    return {"value": before == after and "internal.exception" in r.codes and r.overall == "FAILED"}


@case("nonblock_swap_to_fifo_does_not_block")
def _(n):
    base = make_run(n)
    t0 = time.monotonic()
    T._alarm(10)
    try:
        r = run_fs(base, hooks={"after_lstat": hook_for(DP, lambda i: SC.replace_with_fifo(i["abs"]))})
    finally:
        signal.alarm(0)
    return act(r, time.monotonic() - t0 < 5.0)


# ---------------------------------------------------------------- interface / publication
@case("public_interface_rejects_test_arguments")
def _(n):
    base = make_run(n)
    res = {}
    for kw, val in (("hooks", {}), ("platform", {}), ("disable", []), ("kind_override", {}), ("max_entries", 5), ("max_depth", 2)):
        try:
            F.check_filesystem(base, CTX, **{kw: val})
            res[kw] = "accepted"
        except TypeError:
            res[kw] = "TypeError"
    code = F.check_filesystem.__code__
    res["signature"] = list(code.co_varnames[:code.co_argcount])
    return {"value": res}


@case("publication_still_refused_with_snapshot")
def _(n):
    r = run_fs(make_run(n))
    snap = r.get_snapshot()
    s2_ids = I.required_checks("S2")
    vr = I.build_validation_result("S2", [c for c in r.checks if c["id"] in s2_ids], CTX, manifest_bytes=ART["manifest_bytes"])
    allowed, code = I.publication_decision(D(vr), CTX)[:2]
    return {"value": [snap is not None, allowed, code]}


# ---------------------------------------------------------------- machinery
def run_group(tc, test_id):
    group = [c for c in SPEC if c["test_id"] == test_id]
    assert group, "no cases for %s" % test_id
    for idx, spec in enumerate(group):
        cid = spec["case_id"]
        name = "r1%s-%02d" % (test_id.replace("-", "").lower(), idx)
        with tc.subTest(test_id=test_id, case=cid):
            exc, actual = None, {}
            try:
                actual = BUILDERS[cid](name)
            except Exception as e:
                exc = "%s: %s" % (type(e).__name__, e)
            created = SC.snapshot(os.path.join(T.SCRATCH, name)) if os.path.lexists(os.path.join(T.SCRATCH, name)) else []
            verdict = T.judge(spec["expect"], actual, exc, False)
            RECORDS.append({"test_id": test_id, "case_id": cid, "priority": spec["priority"], "description": spec["description"],
                            "input": {"scratch_case_dir": name, "created_total": len(created)},
                            "expected": spec["expect"], "actual": actual, "exception": exc, "verdict": verdict})
            tc.assertEqual(verdict, "PASS", "%s/%s expected=%r actual=%r exc=%r" % (test_id, cid, spec["expect"], actual, exc))


def build_summary():
    cnt = {}
    for r in RECORDS:
        cnt[r["verdict"]] = cnt.get(r["verdict"], 0) + 1
    per = {}
    for r in RECORDS:
        d = per.setdefault(r["test_id"], {"cases": 0, "PASS": 0})
        d["cases"] += 1
        d["PASS"] += r["verdict"] == "PASS"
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
    path = os.environ.get("ADP_C3R1_RESULTS")
    if not path:
        return
    out = {"schema": "poc-07c-3-r1-results/v1", "python": _platform.python_version(), "cases_file_sha256": CASES_SHA256,
           "summary": build_summary(), "cleanup": CLEANUP, "records": RECORDS}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


class R1(unittest.TestCase):
    def test_R21(self):
        run_group(self, "R21")

    def test_R22(self):
        run_group(self, "R22")

    def test_R23(self):
        run_group(self, "R23")

    def test_R24_IF(self):
        run_group(self, "R24-IF")

    def test_R24_PUB(self):
        run_group(self, "R24-PUB")


class ZZCatalogR1(unittest.TestCase):
    def test_every_case_in_the_spec_was_recorded(self):
        have = {(r["test_id"], r["case_id"]) for r in RECORDS}
        want = {(c["test_id"], c["case_id"]) for c in SPEC}
        self.assertEqual(sorted(want - have), [])
        self.assertEqual(sorted(have - want), [])
        self.assertEqual(sorted(set(BUILDERS) - {c["case_id"] for c in SPEC}), [])


if __name__ == "__main__":
    unittest.main()
