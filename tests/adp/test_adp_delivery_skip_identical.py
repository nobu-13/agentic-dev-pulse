"""WP11 hotfix 2: files byte-identical to main are not written, and the read-back still verifies the final branch content.
SimulatedRemote and a fake `gh` runner that models GitHub's compare semantics (identical files are not in the diff). No network."""
import base64
import json
import re

import pytest

from adp import delivery as D
from adp.util import content8, sha256_bytes
from adp_helpers import H

TIP = "a" * 40


def _members(n):
    out = []
    for i in range(n):
        uid = "kiro-rel-%d" % i
        ch = H("content-%d" % i)
        rec = {"update_id": uid, "content_sha256": ch, "n": i}
        out.append((uid, ch, rec))
    return out


def _gate(recs):
    checks = [{"id": "schema.record", "severity": "BLOCK", "result": "PASSED", "update_id": r["update_id"], "detail": ""} for r in recs]
    return D.bind_gate_result({"verdict": "PASS", "gate_version": "adp-gate/2", "checks": checks}, recs)


EVIDENCE = ("agent-A-output", "agent-B-output", "gate-result", "input-manifest", "integration-output", "record", "review-digest", "state")


def plan(n=1, index=b"{}"):
    """(members, files, gate): per member data.json, site detail, 8 evidence files; plus one shared index.json."""
    ms = _members(n)
    files = {"data/site-data/index.json": index}
    for uid, ch, rec in ms:
        c8 = content8(ch)
        files["data/updates/%s/%s/data.json" % (uid, c8)] = json.dumps(rec).encode()
        files["data/site-data/updates/%s.json" % uid] = b'{"d":1}'
        for e in EVIDENCE:
            files["evidence/runs/kiro/%s/%s/%s.json" % (uid, c8, e)] = ("%s-%s" % (uid, e)).encode()
    return [(u, c) for u, c, _ in ms], files, _gate([r for _, _, r in ms])


def go(remote, n=1, files=None, **kw):
    members, f, gate = plan(n)
    args = dict(update_id=members[0][0], content_sha256=members[0][1], files=files or f, gate_result=gate, title="t", body="b",
                dry_run=False, enabled=True, members=members if n > 1 else None)
    args.update(kw)
    return D.deliver(remote, **args)


def test_new_files_are_all_written():
    r = D.SimulatedRemote()
    _, f, _ = plan(1)
    out = go(r)
    assert out["state"] == "DELIVERED" and r.branches[out["branch"]] == f and r.log == ["write_branch", "create_pr"]


def test_identical_file_is_skipped_and_verified():
    _, f, _ = plan(1)
    ident = "evidence/runs/kiro/kiro-rel-0/%s/record.json" % content8(H("content-0"))
    r = D.SimulatedRemote(main_files={ident: f[ident]})
    out = go(r)
    assert out["state"] == "DELIVERED"
    assert ident not in r.branches[out["branch"]] and len(r.branches[out["branch"]]) == len(f) - 1
    assert r.changed_paths(out["branch"]) == sorted(set(f) - {ident})


def test_differing_file_is_written():
    _, f, _ = plan(1)
    p = "data/site-data/index.json"
    r = D.SimulatedRemote(main_files={p: b'{"old":1}'})
    out = go(r)
    assert out["state"] == "DELIVERED" and r.branches[out["branch"]][p] == f[p]


def test_all_identical_creates_no_pr_and_is_explicit():
    _, f, _ = plan(1)
    r = D.SimulatedRemote(main_files=dict(f))
    out = go(r)
    assert out["state"] == "STOPPED_ALREADY_PUBLISHED" and out["reason_code"] == "ALL_FILES_IDENTICAL_TO_MAIN"
    assert r.log == [] and r.branches == {}


def test_mixed_batch_writes_only_new_and_changed():
    _, f, _ = plan(3)
    ev = sorted(p for p in f if p.startswith("evidence/"))
    main = {p: f[p] for p in ev[:10]}
    changed = "data/site-data/index.json"
    main[changed] = b"old"
    r = D.SimulatedRemote(main_files=main)
    out = go(r, n=3)
    assert out["state"] == "DELIVERED"
    written = r.branches[out["branch"]]
    assert set(written) == set(f) - set(ev[:10]) and written[changed] == f[changed]


def test_unexpected_extra_diff_path_is_detected():
    _, f, _ = plan(1)
    r = D.SimulatedRemote(main_files={"evidence/runs/kiro/kiro-rel-0/%s/state.json" % content8(H("content-0")): b"x"})
    r.extra_paths = ("data/other.json",)
    out = go(r)
    assert out["state"] in ("FAILED_READBACK", "FAILED_UNEXPECTED_PATHS") and "create_pr" not in r.log
    # the diff alone (read-back clean) is also caught
    r2 = D.SimulatedRemote(main_files={})
    r2.changed_paths = lambda name: sorted(r2.branches[name]) + ["data/extra.json"]
    out2 = go(r2)
    assert out2["state"] == "FAILED_UNEXPECTED_PATHS" and "create_pr" not in r2.log


def test_skipped_file_whose_branch_content_differs_is_detected():
    _, f, _ = plan(1)
    ident = "evidence/runs/kiro/kiro-rel-0/%s/record.json" % content8(H("content-0"))

    class R(D.SimulatedRemote):
        def read_branch_files(self, name, paths):
            return {p: b"tampered" for p in paths}

    r = R(main_files={ident: f[ident]})
    out = go(r)
    assert out["state"] == "FAILED_READBACK" and out["reason_code"] == "READBACK_MISMATCH" and "create_pr" not in r.log


def test_main_read_failure_never_counts_as_identical():
    _, f, _ = plan(1)

    class R(D.SimulatedRemote):
        def read_main_file(self, path):
            raise D.DeliveryError("REMOTE_READ_FAILED")

    r = R(main_files=dict(f))
    out = go(r)
    assert out["state"] == "REFUSED_INPUT" and out["reason_code"] == "MAIN_READ_FAILED" and r.log == []


def test_resume_accepts_branch_with_only_expected_changes():
    _, f, _ = plan(1)
    ident = "evidence/runs/kiro/kiro-rel-0/%s/record.json" % content8(H("content-0"))
    r = D.SimulatedRemote(main_files={ident: f[ident]})
    r.fail_write_after = 3
    with pytest.raises(D.DeliveryError):
        go(r)
    out = go(r)
    assert out["state"] == "DELIVERED" and "resume_branch" in r.log


# ---------------------------------------------------------------- fake GitHub behind GhApiRemote
class FakeGitHub:
    """Runner modelling the contents/compare/ref/pulls endpoints; compare lists only files whose content differs from main."""

    def __init__(self, main):
        self.main, self.branches, self.prs, self.puts = dict(main), {}, [], []

    def __call__(self, args, input=None):
        method = args[args.index("--method") + 1]
        path = args[-1] if "--input" not in args else args[args.index("--input") - 1]
        path = path.split("/", 3)[3] if path.startswith("repos/") else path
        body = json.loads(input) if input else {}
        nf = (1, b"", b"gh: Not Found (HTTP 404)")
        ok = lambda d: (0, json.dumps(d).encode(), b"")
        if path == "git/ref/heads/main":
            return ok({"object": {"sha": TIP}})
        m = re.match(r"git/ref/heads/(.+)$", path)
        if m:
            return ok({"object": {"sha": TIP}}) if m.group(1) in self.branches else nf
        if path == "git/refs" and method == "POST":
            self.branches[body["ref"].split("refs/heads/")[1]] = {}
            return ok({})
        m = re.match(r"contents/(.+)\?ref=(.+)$", path)
        if m and method == "GET":
            p, ref = m.groups()
            data = self.branches[ref].get(p, self.main.get(p)) if ref != "main" else self.main.get(p)
            if data is None:
                return nf
            return ok({"sha": sha256_bytes(data)[:40], "content": base64.b64encode(data).decode()})
        m = re.match(r"contents/(.+)$", path)
        if m and method == "PUT":
            self.puts.append(m.group(1))
            self.branches[body["branch"]][m.group(1)] = base64.b64decode(body["content"])
            return ok({})
        m = re.match(r"compare/main\.\.\.(.+)$", path)
        if m:
            b = self.branches[m.group(1)]
            return ok({"behind_by": 0, "files": [{"filename": p} for p in sorted(b) if self.main.get(p) != b[p]]})
        if path.startswith("pulls?"):
            return ok([{"head": {"ref": p["head"]}} for p in self.prs])
        if path == "pulls" and method == "POST":
            self.prs.append(body)
            return ok({"number": 1})
        return nf


def gh(main):
    fg = FakeGitHub(main)
    return fg, D.GhApiRemote("o/r", fg, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")


def test_canary_91_file_plan_with_72_identical_writes_19_and_delivers():
    members, f, gate = plan(9, index=b"x" * 117006)
    assert len(f) == 91
    ev = {p: d for p, d in f.items() if p.startswith("evidence/")}
    assert len(ev) == 72
    fg, g = gh(ev)
    out = D.deliver(g, members[0][0], members[0][1], f, gate, "t", "b", dry_run=False, enabled=True, members=members)
    assert out["state"] == "DELIVERED", out
    assert len(fg.puts) == 19 and not [p for p in fg.puts if p.startswith("evidence/")]
    assert len(fg.prs) == 1 and fg.prs[0]["draft"] is True


def test_large_index_json_is_delivered_as_update():
    members, f, gate = plan(1, index=b"y" * 117006)
    fg, g = gh({"data/site-data/index.json": b"z" * 100000})
    out = D.deliver(g, members[0][0], members[0][1], f, gate, "t", "b", dry_run=False, enabled=True)
    assert out["state"] == "DELIVERED" and "data/site-data/index.json" in fg.puts


def test_ghapi_main_read_error_fails_safely_without_writes():
    members, f, gate = plan(1)
    fg = FakeGitHub({})
    orig = fg.__call__

    def runner(args, input=None):
        if "?ref=main" in args[-1] and "contents/evidence/" in args[-1]:
            return 1, b"", b"HTTP 502"
        return orig(args, input)

    g = D.GhApiRemote("o/r", runner, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    out = D.deliver(g, members[0][0], members[0][1], f, gate, "t", "b", dry_run=False, enabled=True)
    assert out["state"] == "REFUSED_INPUT" and fg.puts == [] and fg.branches == {}


def test_ghapi_skipped_file_differing_on_branch_is_detected():
    members, f, gate = plan(1)
    ident = "evidence/runs/kiro/kiro-rel-0/%s/record.json" % content8(members[0][1])
    fg, g = gh({ident: f[ident]})
    orig = g.read_branch_files
    g.read_branch_files = lambda name, paths: {p: b"other" for p in paths}
    out = D.deliver(g, members[0][0], members[0][1], f, gate, "t", "b", dry_run=False, enabled=True)
    assert out["state"] == "FAILED_READBACK" and fg.prs == []
    assert orig
