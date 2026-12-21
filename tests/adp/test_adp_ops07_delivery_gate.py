"""WP-OPS-07: Runtime Gate, Delivery Gate, Draft PR request, resume of an unfinished branch, carry-over, CI status by SHA.
Fake runners and simulated remotes only. No real GitHub call, no write."""
import base64
import json
from pathlib import Path

import pytest

from adp import ci_status as CI
from adp import cli
from adp import delivery as D
from adp import delivery_run as DR
from adp import trust as T
from adp.util import branch_name
from test_adp_delivery import BR, CH, FILES, UID, Runner, go
from test_adp_delivery_run import _ingested, _run

ROOT = Path(__file__).resolve().parents[2]
DEF = json.loads((ROOT / "docs" / "ops" / "scheduled-tasks" / "aidlc.json").read_text(encoding="utf-8"))
HEAD = "a" * 40


def _git(head=HEAD, shallow="false", fsck=0, dirty=""):
    def run(args, cwd):
        if args[:2] == ["git", "rev-parse"] and "HEAD" in args:
            return 0, head + "\n"
        if "--is-shallow-repository" in args:
            return 0, shallow + "\n"
        if args[:2] == ["git", "fsck"]:
            return fsck, ""
        if args[:2] == ["git", "status"]:
            return 0, dirty
        return 1, ""
    return run


def _api(rid=T.TRACKER_REPO_ID, tip=HEAD, name=T.TRACKER_SLUG):
    def api(path):
        if path.endswith("/git/ref/heads/main"):
            return {"object": {"sha": tip}}
        return {"id": rid, "full_name": name}
    return api


def _gate(**kw):
    run = kw.pop("run", _git())
    api = kw.pop("api", _api())
    args = dict(execute=True, writes_env="1", expect_dual=True)
    args.update(kw)
    return T.evaluate_delivery_gate(DEF, T.TRACKER_SLUG, ".", run=run, api=api, **args)


# ------------------------------------------------------------------ Runtime Gate and Delivery Gate
def test_runtime_gate_passes_when_clone_equals_remote_main():
    r = T.evaluate_runtime_gate(DEF, T.TRACKER_SLUG, ".", run=_git(), api=_api())
    assert r["verdict"] == T.RUNTIME_PASS and r["reasons"] == [] and r["head"] == HEAD
    assert r["api_endpoint_verification"] == "NOT_VERIFIABLE"  # never claimed as verified


@pytest.mark.parametrize("kw,reason", [
    ({"api": _api(rid=1)}, "REPO_ID_MISMATCH"),
    ({"api": _api(name="other/repo")}, "REPO_ID_MISMATCH"),
    ({"api": _api(tip="b" * 40)}, "HEAD_NOT_REMOTE_MAIN_TIP"),
    ({"api": lambda path: None}, "REPO_ID_MISMATCH"),
    ({"run": _git(shallow="true")}, "NOT_SHALLOW_FAILED"),
    ({"run": _git(fsck=1)}, "FSCK_FAILED"),
    ({"run": _git(dirty=" M x\n")}, "CLEAN_TREE_FAILED"),
])
def test_runtime_gate_blocks(kw, reason):
    r = T.evaluate_runtime_gate(DEF, T.TRACKER_SLUG, ".", **dict({"run": _git(), "api": _api()}, **kw))
    assert r["verdict"] == T.RUNTIME_BLOCKED and reason in r["reasons"]


def test_runtime_gate_blocks_wrong_repo_or_definition():
    assert "REPO_NOT_TRACKER" in T.evaluate_runtime_gate(DEF, "other/repo", ".", run=_git(), api=_api())["reasons"]
    assert "REPO_NOT_TRACKER" in T.evaluate_runtime_gate(None, T.TRACKER_SLUG, ".", run=_git(), api=_api())["reasons"]
    bad = json.loads(json.dumps(DEF))
    bad["repository"]["tracker"] = "other/repo"
    assert "REPO_NOT_TRACKER" in T.evaluate_runtime_gate(bad, T.TRACKER_SLUG, ".", run=_git(), api=_api())["reasons"]


def test_delivery_gate_passes_only_with_every_condition():
    assert _gate()["verdict"] == T.DELIVERY_PASS
    assert "EXECUTE_FLAG_MISSING" in _gate(execute=False)["reasons"]
    assert "WRITES_ENV_NOT_SET" in _gate(writes_env=None)["reasons"]
    assert "EXPECT_DUAL_MISSING" in _gate(expect_dual=False)["reasons"]
    assert _gate(api=_api(rid=2))["verdict"] == T.DELIVERY_BLOCKED


def _cli_args(tmp_path):
    return ["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", T.TRACKER_SLUG, "--execute", "--expect-dual"]


def test_deliver_execute_writes_nothing_when_the_gate_blocks(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.setattr(cli, "_delivery_gate", lambda a: T.evaluate_delivery_gate(DEF, a.repo, ".", True, "1", True, run=_git(dirty="?? x\n"), api=_api()))
    monkeypatch.setattr(cli, "load_package", lambda *a: ({}, {}))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: object()))
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda *a, **k: pytest.fail("remote read before the gate"))
    monkeypatch.setattr(cli.D.GhApiRemote, "_call", lambda *a, **k: pytest.fail("remote call before the gate"))
    assert cli.main(_cli_args(tmp_path)) == 2
    assert "DELIVERY_GATE_BLOCKED" in capsys.readouterr().err


def test_deliver_execute_passes_the_gate_and_builds_a_draft_capable_remote(tmp_path, monkeypatch):
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.setattr(cli, "_delivery_gate", lambda a: T.evaluate_delivery_gate(DEF, a.repo, ".", True, "1", True, run=_git(), api=_api()))
    monkeypatch.setattr(cli, "load_package", lambda *a: ({}, {}))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: object()))
    seen = {}

    def stop(*a, **k):
        seen["reached"] = True
        raise cli.RS.RemoteStateError("X", "stop here")
    monkeypatch.setattr(cli.RS, "load_remote_state", stop)
    assert cli.main(_cli_args(tmp_path)) == 2 and seen.get("reached")  # past the gate, stopped by the fake state read


def test_trust_check_runtime_cli(monkeypatch, capsys):
    monkeypatch.setattr(T, "evaluate_runtime_gate", lambda d, r, rd, **k: {"verdict": T.RUNTIME_PASS, "reasons": [], "head": HEAD, "remote_main_tip": HEAD})
    assert cli.main(["trust-check", "--runtime", "--definition", str(ROOT / "docs/ops/scheduled-tasks/aidlc.json"), "--repo", T.TRACKER_SLUG]) == 0
    out = capsys.readouterr().out
    assert "runtime_gate=RUNTIME_GATE_PASSED" in out and "NOT_VERIFIABLE" in out


# ------------------------------------------------------------------ Draft PR request
def test_create_pr_sends_a_typed_draft_boolean_and_main_base():
    run = Runner()
    g = D.GhApiRemote("example-org/example-repo", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    g.create_pr(BR, "t", "b")
    (args,) = run.calls
    body = json.loads(run.inputs[0])
    assert body["draft"] is True and body["base"] == "main" and body["head"] == BR  # a JSON boolean, not the string "true"
    assert args[-2:] == ["--input", "-"]


def test_simulated_pr_is_a_draft():
    r = D.SimulatedRemote()
    assert go(r)["pr"]["draft"] is True


# ------------------------------------------------------------------ unfinished branch is resumed, never duplicated
def test_partial_write_is_resumed_and_creates_one_pr():
    r = D.SimulatedRemote()
    r.fail_write_after = 1
    with pytest.raises(D.DeliveryError):
        go(r)
    assert list(r.branches) == [BR] and len(r.branches[BR]) == 1 and "create_pr" not in r.log
    out = go(r)
    assert out["state"] == "DELIVERED" and "resume" in out["steps"] and r.log.count("create_pr") == 1
    assert len(r.branches) == 1 and r.count_prs(BR) == 1 and set(r.branches[BR]) == set(FILES)
    before = list(r.log)
    assert go(r)["state"] == "STOPPED_BRANCH_EXISTS" and r.log == before  # a third run writes nothing and opens nothing


def test_branch_that_is_not_resumable_stays_a_human_decision():
    r = D.SimulatedRemote(branches=[BR])  # exists on the remote, unknown content
    out = go(r)
    assert out["state"] == "STOPPED_BRANCH_EXISTS" and r.log == []


def test_ghapi_resume_checks_and_skips_identical_files():
    first = sorted(FILES)[0]
    calls = {}

    def runner(args, input=None):
        flat = " ".join(args)
        calls.setdefault("all", []).append(flat)
        if "pulls?state=all" in flat:
            return 0, b"[]", b""
        if "compare/main" in flat:
            return 0, json.dumps({"behind_by": 0, "files": [{"filename": first}]}).encode(), b""
        if "contents/%s?ref=%s" % (first, BR) in flat:
            return 0, json.dumps({"sha": "s1", "content": base64.b64encode(FILES[first]).decode()}).encode(), b""
        if "contents/" in flat and "--method GET" in flat:
            return 404, b"", b"HTTP 404 Not Found"
        return 0, b"{}", b""
    g = D.GhApiRemote("example-org/example-repo", runner, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    assert g.branch_resumable(BR, FILES) is True
    g.write_branch(BR, FILES, resume=True)
    puts = [c for c in calls["all"] if "--method PUT" in c]
    assert len(puts) == len(FILES) - 1 and not any("git/refs" in c for c in calls["all"] if "POST" in c)


@pytest.mark.parametrize("pulls,cmp_", [
    (b'[{"number":1}]', {"behind_by": 0, "files": []}),                     # a PR (even closed) exists
    (b"[]", {"behind_by": 3, "files": []}),                                  # main moved since the branch was created
    (b"[]", {"behind_by": 0, "files": [{"filename": "data/other.json"}]}),   # a path this delivery does not write
])
def test_ghapi_branch_not_resumable(pulls, cmp_):
    def runner(args):
        flat = " ".join(args)
        if "pulls?state=all" in flat:
            return 0, pulls, b""
        return 0, json.dumps(cmp_).encode(), b""
    g = D.GhApiRemote("example-org/example-repo", runner, enabled=True, env={})
    assert g.branch_resumable(BR, FILES) is False


# ------------------------------------------------------------------ shared index: one update per run, others carried over
def test_open_adp_pr_carries_the_update_over_and_writes_nothing(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True, open_prs={"adp/other-update/12345678"})
    assert res["results"][0]["state"] == "CARRIED_OVER" and res["results"][0]["reason_code"] == DR.CARRY_OPEN_PR
    assert res["overall"] == "PENDING" and res["exit_code"] == 0 and r.log == []


def test_own_open_pr_is_pending_not_carry_over(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    from adp.util import read_json
    import os
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    mine = branch_name(uid, rec["content_sha256"])
    r = D.SimulatedRemote(prs=[mine])
    res = _run(reg, out, r, execute=True, open_prs={mine})
    assert res["results"][0]["state"] == "STOPPED_PR_EXISTS" and r.log == []


def test_second_update_of_one_run_is_carried_over(tmp_path, monkeypatch):
    reg, out, uid = _ingested(tmp_path, real=True)
    from adp.util import read_json
    import copy
    import os
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    rec2 = copy.deepcopy(rec)
    rec2["update_id"] = uid + "-b"
    summ, loaded = DR.load_accepted(out)
    monkeypatch.setattr(DR, "load_accepted", lambda o: (summ, loaded + [(rec2["update_id"], rec2)]))
    monkeypatch.setattr(DR, "record_problems", lambda *a, **k: [])
    monkeypatch.setattr(DR, "build_files", lambda rec, idx, now: {"data/x/%s.json" % rec["update_id"]: b"{}"})
    delivered = []

    def fake_deliver(remote, uid_, ch, files, gate, title, body, dry_run=True, enabled=False, base_tip=None):
        delivered.append(uid_)
        return {"state": "DELIVERED", "reason_code": None, "branch": "adp/%s/%s" % (uid_, ch[:8]), "pr": {"html_url": "u"}}
    monkeypatch.setattr(DR.D, "deliver", fake_deliver)
    res = _run(reg, out, D.SimulatedRemote(), execute=True)
    states = [x["state"] for x in res["results"]]
    assert states == ["DELIVERED", "CARRIED_OVER"] and delivered == [uid]
    assert res["results"][1]["reason_code"] == DR.CARRY_ONE_PER_RUN and res["overall"] == "DELIVERED" and res["exit_code"] == 0


# ------------------------------------------------------------------ CI result bound to the SHA
def _runs(sha, **states):
    out = []
    for i, (name, (status, concl)) in enumerate(states.items(), 1):
        out.append({"id": i, "name": name, "status": status, "conclusion": concl, "head_sha": sha})
    return {"check_runs": out}


ALL_OK = {n: ("completed", "success") for n in CI.REQUIRED_CHECKS}


def test_ci_passed_failed_not_run_pending_are_distinct():
    sha = "c" * 40
    assert CI.check_sha(lambda p: _runs(sha, **ALL_OK), "o/r", sha)["state"] == "CI_PASSED"
    assert CI.check_sha(lambda p: _runs(sha, **dict(ALL_OK, python=("completed", "failure"))), "o/r", sha)["state"] == "CI_FAILED"
    assert CI.check_sha(lambda p: _runs(sha, **dict(ALL_OK, python=("completed", "skipped"))), "o/r", sha)["state"] == "CI_FAILED"
    assert CI.check_sha(lambda p: _runs(sha, python=("completed", "success")), "o/r", sha)["state"] == "CI_NOT_RUN"
    assert CI.check_sha(lambda p: {"check_runs": []}, "o/r", sha)["state"] == "CI_NOT_RUN"
    assert CI.check_sha(lambda p: _runs(sha, **dict(ALL_OK, site=("in_progress", None))), "o/r", sha)["state"] == "CI_PENDING"


def test_ci_ignores_check_runs_of_another_sha_and_uses_the_latest_rerun():
    sha, old = "c" * 40, "d" * 40
    assert CI.check_sha(lambda p: _runs(old, **ALL_OK), "o/r", sha)["state"] == "CI_NOT_RUN"  # a past commit is never reused
    d = _runs(sha, **ALL_OK)
    d["check_runs"].append({"id": 99, "name": "python", "status": "completed", "conclusion": "failure", "head_sha": sha})
    assert CI.check_sha(lambda p: d, "o/r", sha)["state"] == "CI_FAILED"  # the newer run of the same check wins


def test_ci_timeout_after_waiting_and_unreadable_is_not_a_pass():
    sha = "c" * 40
    t = [0]
    res = CI.check_sha(lambda p: _runs(sha, **dict(ALL_OK, site=("queued", None))), "o/r", sha, wait_s=60, interval_s=30,
                       clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s))
    assert res["state"] == "CI_TIMEOUT" and res["requests"] == 3
    with pytest.raises(CI.CiError):
        CI.check_sha(lambda p: None, "o/r", sha)
    with pytest.raises(CI.CiError):
        CI.check_sha(lambda p: {}, "o/r", "nothex")


def test_ci_pr_uses_the_current_head_sha(monkeypatch, capsys):
    sha = "e" * 40
    seen = []

    def api(path):
        seen.append(path)
        return {"head": {"sha": sha}} if "/pulls/" in path else _runs(sha, **ALL_OK)
    monkeypatch.setattr(T, "default_api", api)
    assert cli.main(["ci-status", "--pr", "7"]) == 0
    assert "ci_status=CI_PASSED sha=%s" % sha in capsys.readouterr().out
    assert any("commits/%s/check-runs" % sha in p for p in seen)


# ------------------------------------------------------------------ documents and JSON agree
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
PROMPT = (SCHED / "run-prompt.md").read_text(encoding="utf-8")


def test_registration_prompt_is_short_and_has_no_em_dash():
    text = (SCHED / "registration-prompt.md").read_text(encoding="utf-8")
    block = text.split("```text\n")[1].split("```")[0]
    assert len(block) < 3500 < 10000 and "\u2014" not in text
    for needle in ("run-prompt.md", "aidlc.json", "FAILED_SUBAGENT_UNAVAILABLE", "CI_PENDING", "NOT_MEASURED", "Draft", "Pull Request 18"):
        assert needle in block, needle
    for name in ("aidlc-git-files", "aidlc-pinned-files", "aidlc-tags", "aidlc-release-meta"):
        assert name in block


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definitions_match_the_prompt_for_the_wp_ops_07_contract(pkg):
    d = json.loads((SCHED / (pkg + ".json")).read_text(encoding="utf-8"))
    assert d["enabled"] is False and d["status"] == "NOT_REGISTERED"
    assert d["delivery"]["mode_default"] == "DRY_RUN" and d["delivery"]["scheduled_mode"] == "EXECUTE" and d["delivery"]["draft_only"] is True
    assert "EXPECTED_COMMIT" not in json.dumps(d) and d["run_parameters"]["fields"] == ["WORKSPACE"]
    out = PROMPT.split("OUTPUT: finish with this report")[1]
    keys = [l.split(":")[0] for l in out.splitlines()[1:] if l.strip() and l[0].isupper()]
    assert [r.split(":")[0] for r in d["report_format"]] == keys and len(keys) == 14
    steps = {s["id"]: s["action"] for s in d["steps"]}
    for sid, needle in (("sha_check", "trust-check --runtime"), ("registry_check", "ci-status --sha <TARGET_SHA>"),
                        ("delivery", "DELIVERY_GATE_BLOCKED"), ("human_gate", "CI_PENDING")):
        assert needle in steps[sid], sid
    assert d["ci_check"]["required_checks"] == list(CI.REQUIRED_CHECKS) and d["ci_check"]["states"] == list(CI.STATES)


def test_ci_required_checks_are_the_workflow_job_names():
    wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    for name in CI.REQUIRED_CHECKS:
        assert "\n  %s:\n" % name in wf, name


def test_ops07_documents_have_no_em_dash():
    for p in list(SCHED.glob("*")) + [ROOT / "docs/ops/trust-boundary.md", ROOT / "docs/ops/human-handoff-runbook.md",
                                      ROOT / "docs/ops/simplification/SCHEDULED_TASK_MIGRATION.md"]:
        assert "\u2014" not in p.read_text(encoding="utf-8"), p


def test_prompt_never_asks_for_human_input_per_run_and_keeps_the_recovery_handoff_out_of_the_normal_path():
    for gone in ("EXPECTED_COMMIT", "PROFILE_PATH", "HANDOFF_RECIPIENT", "gpg --encrypt", "handoff-pack"):
        assert gone not in PROMPT, gone
    assert "Recovery only" in PROMPT and "Never create a test or dummy Pull Request" in PROMPT
