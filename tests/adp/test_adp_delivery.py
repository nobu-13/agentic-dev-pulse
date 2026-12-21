import base64
import json

import pytest
from adp import delivery as D
from adp.util import branch_name, sha256_bytes
from adp_helpers import H

UID = "syn-release-v1-0-0"
CH = H("content")
REC = {"update_id": UID, "content_sha256": CH, "a": 1}
FILES = {"data/updates/%s/%s/data.json" % (UID, CH[:8]): json.dumps(REC).encode(), "evidence/%s/plan.json" % UID: b"{}"}


def sealed(verdict="PASS", rec=REC, checks=None):
    """A gate result bound to `rec` the way adp.candidate_gate.run_candidate_gate binds it."""
    if checks is None:
        checks = [{"id": "schema.record", "severity": "BLOCK", "result": "FAILED" if verdict == "BLOCK" else "PASSED", "update_id": rec["update_id"], "detail": ""}]
        if verdict == "REVIEW":
            checks.append({"id": "review.unknowns", "severity": "REVIEW", "result": "FAILED", "update_id": rec["update_id"], "detail": ""})
    return D.bind_gate_result({"verdict": verdict, "gate_version": "adp-gate/2", "checks": checks}, [rec])


PASS = sealed("PASS")
BR = branch_name(UID, CH)


def go(remote, **kw):
    args = dict(update_id=UID, content_sha256=CH, files=FILES, gate_result=PASS, title="t", body="b", dry_run=False, enabled=True)
    args.update(kw)
    return D.deliver(remote, **args)


def test_07c_method_set_is_present():
    import importlib.util, os
    from adp.util import REPO_ROOT
    spec = importlib.util.spec_from_file_location("pg07c", REPO_ROOT / "scripts" / "poc-07c" / "publication_gate.py")
    import sys
    sys.path.insert(0, str(REPO_ROOT / "scripts" / "poc-07c"))
    try:
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.path.remove(str(REPO_ROOT / "scripts" / "poc-07c"))
    legacy = {m for m in dir(mod.SimulatedRemote) if not m.startswith("_")}
    for cls in (D.SimulatedRemote, D.GhApiRemote):
        assert legacy <= {m for m in dir(cls) if not m.startswith("_")}


def test_dry_run_writes_nothing():
    r = D.SimulatedRemote()
    out = go(r, dry_run=True)
    assert out["state"] == "DRY_RUN_OK" and r.log == [] and r.branches == {}
    assert out["branch"] == BR


def test_dry_run_is_the_default():
    r = D.SimulatedRemote()
    out = D.deliver(r, UID, CH, FILES, PASS, "t", "b")
    assert out["state"] == "DRY_RUN_OK" and r.log == []


def test_real_write_needs_explicit_enable():
    r = D.SimulatedRemote()
    out = go(r, enabled=False)
    assert out["state"] == "REFUSED_INPUT" and out["reason_code"] == "DELIVERY_NOT_ENABLED" and r.log == []


def test_delivery_success_with_readback_and_single_pr():
    r = D.SimulatedRemote()
    out = go(r)
    assert out["state"] == "DELIVERED" and r.log == ["write_branch", "create_pr"]
    assert out["steps"] == ["recheck", "write_branch", "read_back", "create_pr", "post_check"]
    assert r.count_prs(BR) == 1 and sorted(r.branches[BR]) == sorted(FILES)


def test_review_verdict_may_deliver_block_may_not():
    assert go(D.SimulatedRemote(), gate_result=sealed("REVIEW"))["state"] == "DELIVERED"
    r = D.SimulatedRemote()
    assert go(r, gate_result=sealed("BLOCK"))["state"] == "REFUSED_GATE"
    for v in (None, "PASSED"):
        assert go(r, gate_result={"verdict": v})["state"] == "REFUSED_GATE"
    assert r.log == []


@pytest.mark.parametrize("files", [
    {}, {"main.txt": b"x"}, {"data/../x": b"x"}, {"/data/x": b"x"}, {"data/x y": b"x"}, {"data/x": "text-not-bytes"},
    {"evidence/../../etc/passwd": b"x"}, {"data//x": b"x"},
    {"docs/approvals/registry.json": b"x"}, {"docs/evidence/phase-1/x.json": b"x"}, {"src/adp/x.py": b"x"},
    {".github/workflows/x.yml": b"x"},
])
def test_bad_file_sets_refused(files):
    r = D.SimulatedRemote()
    assert go(r, files=files)["state"] == "REFUSED_INPUT" and r.log == []


def test_bad_ids_refused():
    r = D.SimulatedRemote()
    assert go(r, update_id="Bad Id")["state"] == "REFUSED_INPUT"
    assert go(r, content_sha256="zz")["state"] == "REFUSED_INPUT"
    assert r.log == []


@pytest.mark.parametrize("name", ["main", "master", "HEAD", "adp/x", "feature/foo", "adp/../main/abcdef12", ""])
def test_never_writes_main_or_arbitrary_branch(name):
    r = D.SimulatedRemote()
    with pytest.raises(D.DeliveryError):
        r.write_branch(name, {"data/x": b"x"})
    assert r.log == []


def test_branch_name_is_function_of_update_and_content8():
    assert BR == "adp/%s/%s" % (UID, CH[:8])


def test_recheck_already_published():
    r = D.SimulatedRemote(main_runs=["%s/%s" % (UID, CH[:8])])
    out = go(r)
    assert out["state"] == "STOPPED_ALREADY_PUBLISHED" and r.log == []


def test_recheck_branch_exists_and_pr_exists():
    r = D.SimulatedRemote(branches=[BR])
    assert go(r)["state"] == "STOPPED_BRANCH_EXISTS" and r.log == []
    r = D.SimulatedRemote(prs=[BR])
    assert go(r)["state"] == "STOPPED_PR_EXISTS" and r.log == []


def test_rerun_after_delivery_is_blocked_not_duplicated():
    r = D.SimulatedRemote()
    assert go(r)["state"] == "DELIVERED"
    assert go(r)["state"] == "STOPPED_BRANCH_EXISTS"
    assert r.count_prs(BR) == 1


def test_base_moved():
    r = D.SimulatedRemote(main_tip="a" * 40)
    assert go(r, base_tip="b" * 40)["state"] == "STOPPED_BASE_MOVED"
    assert go(r, base_tip="a" * 40)["state"] == "DELIVERED"


def test_readback_mismatch_stops_before_pr():
    r = D.SimulatedRemote()
    r.corrupt_readback = True
    out = go(r)
    assert out["state"] == "FAILED_READBACK" and "create_pr" not in r.log


def test_unexpected_changed_paths_stop_before_pr():
    r = D.SimulatedRemote()
    r.extra_paths = ["data/other"]
    out = go(r)
    assert out["state"] == "FAILED_READBACK" or out["state"] == "FAILED_UNEXPECTED_PATHS"
    assert "create_pr" not in r.log


def test_post_creation_duplicate_detected():
    r = D.SimulatedRemote()
    r.duplicate_pr_on_create = True
    out = go(r)
    assert out["state"] == "DUPLICATE_PR_DETECTED" and out["reason_code"] == "PR_COUNT_NOT_ONE"


def test_simulated_remote_never_touches_main():
    r = D.SimulatedRemote()
    go(r)
    assert all(not k.startswith("main") for k in r.branches) and r.main_tip() == "0" * 40


# ------------------------------------------------------------- real remote (fake runner only)
class Runner:
    def __init__(self, responses=None):
        self.calls, self.responses, self.inputs = [], responses or {}, []

    def __call__(self, args, input=None):
        self.calls.append(args)
        self.inputs.append(input)
        for key, val in self.responses.items():
            if key in " ".join(args):
                return val
        return 0, b"{}", b""


def test_ghapi_remote_disabled_by_default_makes_no_calls():
    run = Runner()
    g = D.GhApiRemote("example-org/example-repo", run)
    for fn in (g.main_tip, lambda: g.branch_exists(BR), lambda: g.count_prs(BR)):
        with pytest.raises(D.DeliveryError) as e:
            fn()
        assert e.value.code == "REMOTE_NOT_ENABLED"
    assert run.calls == []


def test_ghapi_remote_writes_need_env_flag_too():
    run = Runner({"git/ref/heads/main": (0, json.dumps({"object": {"sha": "a" * 40}}).encode(), b"")})
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={})
    with pytest.raises(D.DeliveryError) as e:
        g.write_branch(BR, FILES)
    assert e.value.code == "REMOTE_WRITES_NOT_ENABLED"
    assert not any("POST" in c or "PUT" in c for c in run.calls)


def test_ghapi_remote_requests_are_rest_and_target_branch_only():
    run = Runner({"git/ref/heads/main": (0, json.dumps({"object": {"sha": "a" * 40}}).encode(), b"")})
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    g.write_branch(BR, FILES)
    g.create_pr(BR, "t", "b")
    flat = [" ".join(c) for c in run.calls]
    assert all(c.startswith("gh api --method") for c in flat)
    assert not any("graphql" in c.lower() for c in flat)
    bodies = [(" ".join(c), json.loads(i)) for c, i in zip(run.calls, run.inputs) if i is not None]
    writes = [(c, b) for c, b in bodies if "--method PUT" in c]
    assert len(writes) == len(FILES) and all(b["branch"] == BR for c, b in writes)
    assert not any(b.get("ref") == "refs/heads/main" for c, b in bodies if "--method POST" in c)
    assert any("pulls" in c and b["base"] == "main" and b["draft"] is True for c, b in bodies)
    assert all(c.endswith("--input -") for c, b in bodies)


def test_ghapi_remote_refuses_main_branch_and_bad_repo():
    g = D.GhApiRemote("example-org/example-repo", Runner(), enabled=True, env={D.WRITE_ENV: "1"})
    with pytest.raises(D.DeliveryError):
        g.write_branch("main", FILES)
    with pytest.raises(D.DeliveryError):
        g.create_pr("main", "t", "b")
    with pytest.raises(D.DeliveryError):
        D.GhApiRemote("bad repo; rm", Runner())


def test_ghapi_remote_rejects_bad_file_paths_before_any_call():
    run = Runner()
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    with pytest.raises(D.DeliveryError):
        g.write_branch(BR, {"../x": b"x"})
    assert run.calls == []


def test_ghapi_readback_roundtrip_via_fake():
    import base64
    content = base64.b64encode(b"hello").decode()
    run = Runner({"compare/main": (0, json.dumps({"files": [{"filename": "data/a"}]}).encode(), b""),
                  "contents/data/a": (0, json.dumps({"content": content}).encode(), b"")})
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={})
    assert g.read_branch(BR) == {"data/a": b"hello"}


# ------------------------------------------------------------- gate result binding (WP4: deliver() does not trust a caller supplied PASS)
def refused(out, code):
    return out["state"] == "REFUSED_GATE" and out["reason_code"] == code


def test_spoofed_pass_without_binding_is_refused():
    r = D.SimulatedRemote()
    assert refused(go(r, gate_result={"verdict": "PASS"}), "GATE_NOT_BOUND")
    assert refused(go(r, gate_result={"verdict": "PASS", "checks": [], "binding": {}}), "GATE_NOT_BOUND")
    assert r.log == []


def test_verdict_edited_to_pass_over_blocking_checks_is_refused():
    r = D.SimulatedRemote()
    res = sealed("BLOCK")
    res["verdict"] = "PASS"
    assert refused(go(r, gate_result=res), "GATE_VERDICT_NOT_FROM_CHECKS")
    assert r.log == []


def test_checks_edited_after_sealing_are_refused():
    r = D.SimulatedRemote()
    res = sealed("BLOCK")
    for c in res["checks"]:
        c["result"] = "PASSED"
    res["verdict"] = "PASS"
    assert refused(go(r, gate_result=res), "GATE_RESULT_TAMPERED")
    assert r.log == []


def test_pass_of_another_artifact_is_refused():
    r = D.SimulatedRemote()
    other = dict(REC, content_sha256=H("other"))
    assert refused(go(r, gate_result=sealed("PASS", other)), "GATE_ARTIFACT_MISMATCH")
    other_id = dict(REC, update_id="syn-release-v2-0-0")
    assert refused(go(r, gate_result=sealed("PASS", other_id)), "GATE_ARTIFACT_MISMATCH")
    assert r.log == []


def test_record_changed_after_the_gate_ran_is_refused():
    r = D.SimulatedRemote()
    key = "data/updates/%s/%s/data.json" % (UID, CH[:8])
    files = dict(FILES, **{key: json.dumps(dict(REC, a=2)).encode()})
    assert refused(go(r, files=files), "GATE_ARTIFACT_MISMATCH")
    files = {k: v for k, v in FILES.items() if k != key}
    assert refused(go(r, files=files), "GATE_ARTIFACT_NOT_IN_FILES")
    assert r.log == []


def test_bound_pass_for_the_exact_artifact_is_accepted():
    assert go(D.SimulatedRemote())["state"] == "DELIVERED"


# ------------------------------------------------------------- WP11: request bodies go through stdin, not argv
def _remote(run):
    return D.GhApiRemote("example-org/example-repo", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")


_TIP = {"git/ref/heads/main": (0, json.dumps({"object": {"sha": "a" * 40}}).encode(), b"")}


def _puts(run):
    return [(" ".join(c), json.loads(i)) for c, i in zip(run.calls, run.inputs) if "--method PUT" in " ".join(c)]


@pytest.mark.parametrize("size", [200, 117006, 100000, 200000])
def test_ghapi_write_branch_sends_content_via_input_not_argv(size):
    data = bytes((i * 7) % 256 for i in range(size))
    run = Runner(_TIP)
    _remote(run).write_branch(BR, {"data/site-data/index.json": data})
    assert max(len(a) for c in run.calls for a in c) < 1000  # the base64 body never reaches argv
    (cmd, body), = _puts(run)
    assert cmd.endswith("contents/data/site-data/index.json --input -")
    assert base64.b64decode(body["content"]) == data
    assert body["branch"] == BR and body["message"] == "chore: add data/site-data/index.json"
    if size >= 100000:
        assert len(body["content"]) > 100000
    if size == 200000:
        assert len(body["content"]) > 131072


def test_ghapi_write_branch_existing_file_sends_sha_and_batch_files():
    files = {"data/updates/a/data.json": b"{}", "data/updates/b/data.json": b"[]", "data/site-data/index.json": b"x" * 117006}
    run = Runner({**_TIP, "contents/data/site-data/index.json?ref": (0, json.dumps({"sha": "b" * 40}).encode(), b"")})
    _remote(run).write_branch(BR, files)
    puts = {c.split("--method PUT repos/example-org/example-repo/")[1].split(" ")[0][len("contents/"):]: b for c, b in _puts(run)}
    assert set(puts) == set(files)
    for path, b in puts.items():
        assert base64.b64decode(b["content"]) == files[path]
    assert puts["data/site-data/index.json"]["sha"] == "b" * 40
    assert puts["data/site-data/index.json"]["message"] == "chore: update data/site-data/index.json"
    assert "sha" not in puts["data/updates/a/data.json"]
    assert all(max(len(a) for a in c) < 1000 for c in run.calls)


def test_ghapi_post_bodies_keep_types_and_get_has_no_input():
    run = Runner(_TIP)
    g = _remote(run)
    g.write_branch(BR, FILES)
    g.create_pr(BR, "t", "b")
    pr = [json.loads(i) for c, i in zip(run.calls, run.inputs) if c[-3:-2] == ["repos/example-org/example-repo/pulls"]][0]
    assert pr == {"title": "t", "head": BR, "base": "main", "body": "b", "draft": True}
    ref = [json.loads(i) for c, i in zip(run.calls, run.inputs) if "git/refs" in " ".join(c)][0]
    assert ref == {"ref": "refs/heads/%s" % BR, "sha": "a" * 40}
    assert all((i is None) == ("GET" in c) for c, i in zip(run.calls, run.inputs))
    assert all("-f" not in c and "-F" not in c for c in run.calls)


@pytest.mark.parametrize("res", [(1, b"", b"gh: Validation Failed (HTTP 422)"), (1, b"", b"HTTP 404 Not Found"), OSError(7, "Argument list too long")])
def test_ghapi_write_failure_is_never_success(res):
    class R(Runner):
        def __call__(self, args, input=None):
            if input is not None:
                self.calls.append(args)
                if isinstance(res, OSError):
                    raise res
                return res
            return super().__call__(args, input)
    run = R(_TIP)
    with pytest.raises(D.DeliveryError) as e:
        _remote(run).write_branch(BR, FILES)
    assert e.value.code == "REMOTE_WRITE_FAILED"
