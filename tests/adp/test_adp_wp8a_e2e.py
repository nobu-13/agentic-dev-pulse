"""WP8-A6: synthetic end-to-end scenarios of the Kiro production path. Everything is injected: a scripted opener instead of the network,
SimulatedRemote instead of GitHub. A real socket fails the test, and every scenario asserts that no remote write happened.

Confirmed only synthetically (NOT verified against real services): the transport, delivery and Run State are exercised with fakes;
a real Agent launch on a Scheduled Task and a real GitHub PR are not verified here.
"""
import json
import os

import pytest
from adp import delivery as D
from adp import kiro_pipeline as P
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp import permission_gate as PG
from adp import run_state as RS
from adp.registry import Registry
from adp.util import branch_name, sha256_bytes
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_synth_registry import synthetic_registry, synthetic_source
from test_adp_wp8a_pipeline import H, cand, complete_state, plan
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

SID = "kiro-e2e-src"
EP = "https://feed.example.org/releases.json"
JSON = {"content-type": "application/json"}
UID = "kiro-upd-0"
CH = H("c0")


class Opener:
    def __init__(self, *script):
        self.script, self.calls = list(script), []

    def __call__(self, method, url, headers, timeout, max_bytes):
        self.calls.append(url)
        o = self.script.pop(0) if len(self.script) > 1 else self.script[0]
        if isinstance(o, BaseException):
            raise o
        return o


def transport(opener, budget=5, stages=("ACQUIRE", "PROCESS", "PUBLISH", "REDISTRIBUTE"), **kw):
    reg = synthetic_registry([SID], stages=stages, endpoints=[EP], **kw)
    return NT.NetTransport(SID, reg, [EP], opener, NT.Budget(budget), now=NOW, clock=lambda: 1000)


@pytest.fixture
def root(tmp_path):
    return str(tmp_path / "kiro-state")


def kiro_reg():
    s = synthetic_source("kiro-syn-1")
    s["package_id"] = "kiro"
    return Registry({"schema_version": "adp-sources/v1", "sources": [s]}, now=NOW)


def no_remote_writes(remote):
    assert remote.log == [] and remote.branches == {} and remote.main_writes == 0


def files_for(rec):
    path = "data/updates/%s/%s/data.json" % (rec["update_id"], rec["content_sha256"][:8])
    return {path: json.dumps(rec).encode(), "evidence/%s/plan.json" % rec["update_id"]: b"{}"}


REC = {"update_id": UID, "content_sha256": CH, "a": 1}
FILES = files_for(REC)


def sealed(verdict="PASS", rec=REC):
    checks = [{"id": "schema.record", "severity": "BLOCK", "result": "FAILED" if verdict == "BLOCK" else "PASSED", "update_id": rec["update_id"], "detail": ""}]
    if verdict == "REVIEW":
        checks.append({"id": "review.unknowns", "severity": "REVIEW", "result": "FAILED", "update_id": rec["update_id"], "detail": ""})
    return D.bind_gate_result({"verdict": verdict, "gate_version": "adp-gate/2", "checks": checks}, [rec])


def deliver(remote, gate=None, files=FILES, **kw):
    args = dict(update_id=UID, content_sha256=CH, files=files, gate_result=gate or sealed(), title="t", body="b", dry_run=False, enabled=True)
    args.update(kw)
    return D.deliver(remote, **args)


# ---- normal scenarios ---------------------------------------------------------------------------------------------------------------------

def test_normal_run_collects_plans_analyses_and_delivers_a_draft_pr_only_in_the_simulated_remote(root):
    op = Opener((200, JSON, b'{"tag":"v1"}'))
    t = transport(op)
    assert t(EP).json() == {"tag": "v1"} and len(op.calls) == 1 and t.budget.used == 1
    r = P.prepare_run(plan(2), root, NOW)
    assert r["outcome"] == "AI_ANALYSIS_NEEDED" and r["executed"] == {"analysis": False, "delivery": False} and not os.path.exists(root)
    remote = D.SimulatedRemote()
    out = deliver(remote)
    assert out["state"] == "DELIVERED" and out["branch"] == branch_name(UID, CH)
    assert remote.count_prs(out["branch"]) == 1 and remote.main_writes == 0
    assert [p for p in remote.branches] == [out["branch"]]


def test_delivery_is_a_draft_pr_and_dry_run_is_the_default(tmp_path):
    remote = D.SimulatedRemote()
    d = D.deliver(remote, UID, CH, FILES, sealed(), "t", "b")
    assert d["state"] == "DRY_RUN_OK"
    no_remote_writes(remote)
    assert remote.create_pr(branch_name(UID, CH), "t", "b")["draft"] is True


def test_no_updates_is_a_normal_exit_with_zero_analysis_and_zero_delivery(root):
    r = P.prepare_run(plan(0, outcome="NO_UPDATES"), root, NOW)
    assert (r["outcome"], r["reason"], r["analyses"], r["delivery"], r["decision"]) == ("NO_UPDATES", "NO_UPDATES", [], [], None)


def test_open_pr_carry_over_holds_delivery_and_skips_the_open_candidate(root, monkeypatch):
    complete_state(monkeypatch)
    r = P.prepare_run(plan(2), root, NOW, open_pr_branches=["adp/kiro-other/abcd1234"])
    assert r["delivery"] == [] and r["reason"] == "OPEN_PR_CARRY_OVER" and r["delivery_carried_over"]
    remote = D.SimulatedRemote(prs=[branch_name(UID, CH)], branches=[branch_name(UID, CH)])
    assert deliver(remote)["state"] in ("STOPPED_BRANCH_EXISTS", "STOPPED_PR_EXISTS")
    no_remote_writes(remote)


# ---- abnormal scenarios: each fails closed with zero remote writes ----------------------------------------------------------------------

def test_budget_exceeded_makes_no_request(root):
    op = Opener((200, JSON, b"{}"))
    t = transport(op, budget=1)
    t(EP)
    for _ in range(3):
        with pytest.raises(NT.NetError) as e:
            t(EP)
        assert e.value.code == "BUDGET_EXHAUSTED"
    assert len(op.calls) == 1
    t0 = transport(Opener((200, JSON, b"{}")), budget=0)
    with pytest.raises(NT.NetError):
        t0(EP)
    assert t0.opener.calls == []


@pytest.mark.parametrize("status", [403, 429])
def test_http_403_429_stops_the_source_and_resumes_only_after_retry_after(status):
    op = Opener((status, {"Retry-After": "60"}, b""), (200, JSON, b"{}"))
    t = transport(op)
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "ACCESS_RESTRICTED" and e.value.resume["resume_at_epoch"] == 1060
    with pytest.raises(NT.NetError):
        t(EP)
    assert len(op.calls) == 1


def test_permission_gate_deny_blocks_acquire_process_and_publish():
    t = transport(Opener((200, JSON, b"{}")), stages=("PROCESS",), prohibit_acquire=True)  # collection-first: a known prohibition, not just a missing permission
    with pytest.raises(NT.NetError) as e:
        t(EP)
    assert e.value.code == "PERMISSION_DENIED" and t.opener.calls == []
    acquire_only = synthetic_registry([SID], stages=("ACQUIRE",))
    assert PG.acquire_allowed(SID, acquire_only, NOW)
    for stage in ("PROCESS", "PUBLISH", "REDISTRIBUTE"):
        assert not PG.permit(SID, stage, acquire_only, NOW).allowed
    assert not PG.acquire_allowed("unregistered-source", acquire_only, NOW)
    with pytest.raises(Exception):
        NT.require_stage(SID, "PUBLISH", acquire_only, NOW)


def test_incomplete_collection_stops_before_any_analysis_or_delivery(root):
    r = P.prepare_run(plan(2, outcome="COLLECTION_FAILED"), root, NOW)
    assert (r["outcome"], r["reason"], r["analyses"], r["delivery"]) == ("STOPPED", "INCOMPLETE_COLLECTION", [], [])
    st = KRS.new_state("i-1", "kiro-pipeline", NOW)
    st["status"] = "INTERRUPTED"
    KRS.save(KRS.check_root(root), st, NOW)
    assert P.prepare_run(plan(2), root, NOW)["reason"] == "INCOMPLETE_COLLECTION"


def test_prompt_generation_mismatch_never_reuses_an_old_analysis(root, monkeypatch):
    from adp import kiro_dryrun as DR
    P.prepare_run(plan(1), root, NOW, mode=P.MODE_EXECUTE, registry=kiro_reg())
    monkeypatch.setattr(DR, "PROMPT_GENERATION", DR.PROMPT_GENERATION + "-next")
    r = P.prepare_run(plan(1), root, NOW)
    assert [s["code"] for s in r["stops"]] == [P.STALE] and r["delivery"] == []
    assert r["plan"]["candidates"][0]["content_sha256"] != CH and r["analyses"] == [UID]
    assert [f["code"] for f in r["findings"]] == ["RESUME_PROMPT_GENERATION_MISMATCH"]


def test_a_partial_delivery_failure_leaves_nothing_reported_as_delivered():
    remote = D.SimulatedRemote()
    remote.fail_write_after = 1
    with pytest.raises(D.DeliveryError) as e:
        deliver(remote)
    assert e.value.code == "REMOTE_WRITE_FAILED" and remote.main_writes == 0 and remote.count_prs(branch_name(UID, CH)) == 0
    bad = D.SimulatedRemote()
    bad.corrupt_readback = True
    assert deliver(bad)["state"] == "FAILED_READBACK" and bad.count_prs(branch_name(UID, CH)) == 0
    dup = D.SimulatedRemote()
    dup.duplicate_pr_on_create = True
    assert deliver(dup)["state"] == "DUPLICATE_PR_DETECTED"
    extra = D.SimulatedRemote()
    extra.extra_paths = ("data/other.json",)
    assert deliver(extra)["state"] in ("FAILED_READBACK", "FAILED_UNEXPECTED_PATHS")
    for r in (remote, bad, dup, extra):
        assert r.main_writes == 0


@pytest.mark.parametrize("verdict,state", [("BLOCK", "REFUSED_GATE"), ("REVIEW", "DELIVERED"), ("PASS", "DELIVERED")])
def test_quality_gate_block_never_delivers_and_review_goes_to_a_draft_pr(verdict, state):
    remote = D.SimulatedRemote()
    out = deliver(remote, gate=sealed(verdict))
    assert out["state"] == state
    if state == "REFUSED_GATE":
        no_remote_writes(remote)
        assert out["reason_code"] == "GATE_BLOCK"
    assert remote.main_writes == 0


def test_artifact_mismatch_between_gate_result_and_delivered_files_is_refused():
    remote = D.SimulatedRemote()
    other = dict(REC, a=2)
    assert deliver(remote, gate=sealed("PASS", other))["reason_code"] == "GATE_ARTIFACT_MISMATCH"
    changed = files_for(dict(REC, a=3))
    assert deliver(remote, files=changed)["reason_code"] == "GATE_ARTIFACT_MISMATCH"
    foreign = dict(REC, update_id="kiro-upd-9")
    assert deliver(remote, gate=sealed("PASS", foreign))["state"] == "REFUSED_GATE"
    no_remote_writes(remote)


def test_resume_duplicate_never_creates_a_second_branch_or_pr():
    br = branch_name(UID, CH)
    remote = D.SimulatedRemote()
    assert deliver(remote)["state"] == "DELIVERED"
    again = deliver(remote)
    assert again["state"] in ("STOPPED_BRANCH_EXISTS", "STOPPED_PR_EXISTS") and remote.count_prs(br) == 1
    assert deliver(D.SimulatedRemote(main_runs=["%s/%s" % (UID, CH[:8])]))["state"] == "STOPPED_ALREADY_PUBLISHED"
    assert deliver(D.SimulatedRemote(prs=[br]))["state"] in ("STOPPED_PR_EXISTS", "STOPPED_BRANCH_EXISTS")


def test_resume_does_not_analyse_the_same_candidate_twice(root, monkeypatch):
    complete_state(monkeypatch, ids=[UID])
    r = P.prepare_run(plan(2), root, NOW)
    assert r["analyses"] == ["kiro-upd-1"] and r["delivery"] == [UID]


def test_gate_bypass_attempts_are_refused():
    remote = D.SimulatedRemote()
    assert deliver(remote, gate={"verdict": "PASS"})["reason_code"] == "GATE_NOT_BOUND"
    forged = sealed("BLOCK")
    forged["verdict"] = "PASS"
    assert deliver(remote, gate=forged)["state"] == "REFUSED_GATE"
    tampered = sealed("REVIEW")
    tampered["checks"] = [c for c in tampered["checks"] if c["severity"] != "REVIEW"]
    assert deliver(remote, gate=tampered)["reason_code"] == "GATE_VERDICT_NOT_FROM_CHECKS"
    assert deliver(remote, enabled=False)["reason_code"] == "DELIVERY_NOT_ENABLED"
    assert deliver(remote, update_id="main")["state"] in ("REFUSED_INPUT", "REFUSED_GATE")
    no_remote_writes(remote)
    with pytest.raises(P.PipelineError) as e:
        P.prepare_run(plan(1), "kiro-state-x", NOW, mode=P.MODE_EXECUTE)
    assert e.value.code == "KIRO_EXECUTE_REFUSED"


def test_synthetic_data_never_enters_production():
    reg = Registry.load()
    assert {s["source_id"] for s in reg.sources() if s["enabled"] and s["package_id"] == "kiro"} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement 2026-12-19; no synthetic source
    assert "kiro-syn-1" not in {s["source_id"] for s in reg.sources()} and SID not in {s["source_id"] for s in reg.sources()}
    assert P.execute_refusal(reg, NOW) == "SOURCE_DISABLED"
    from adp import kiro_transport as KT
    with pytest.raises(Exception):
        KT.require_synthetic(transport(Opener((200, JSON, b"{}"))))
    assert not KT.is_synthetic(transport(Opener((200, JSON, b"{}"))))


def test_every_scenario_keeps_the_aidlc_state_untouched(root, tmp_path):
    before = sorted(os.listdir(tmp_path))
    P.prepare_run(plan(3), root, NOW)
    assert sorted(os.listdir(tmp_path)) == before
