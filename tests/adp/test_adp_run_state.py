"""Committed run state of a Scheduled Task run: skip, resume, deliver-only, fail closed, no AI when nothing is new or changed."""
import copy
import json
import os

import pytest

from adp import cli
from adp import delivery as D
from adp import delivery_run as DR
from adp import input_manifest as IM
from adp import run_state as RS
from adp.util import read_json, write_json
from adp_helpers import NOW
from test_adp_dual import CFG, QUALITY
from test_adp_input_manifest import ManFlow

PKG = "syn"


def cand(uid, h, decision="NEW", **kw):
    d = {"update_id": uid, "content_sha256": h, "canonical_key": "https://example.org/" + uid, "source_ids": [], "decision": decision,
         "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}
    d.update(kw)
    return d


def plan_of(*cands, outcome="UPDATES"):
    return {"schema_version": "adp-plan/v1", "package": PKG, "outcome": outcome, "candidates": list(cands)}


@pytest.fixture
def run(tmp_path):
    """A complete dual run with a bound manifest, an accepted record and a gate result, plus the state root."""
    f = ManFlow(tmp_path)
    f.agents().integrate()
    man = IM.bind_outputs(f.make_manifest(), f.out)
    mdir = str(tmp_path / "manifests")
    os.makedirs(mdir)
    write_json(IM.manifest_path(mdir, f.uid), man)
    summ = f.ingest()
    assert summ["accepted"] == [f.uid], summ
    write_json(os.path.join(f.out, "gate-result.json"), {"verdict": "REVIEW", "reason_codes": []})
    f.mdir, f.root, f.man_bound = mdir, str(tmp_path / "state"), man
    f.record = read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    f.h = f.record["content_sha256"]
    return f


def files_upto(f, *names):
    all_files = RS.files_from_dual_out(f.out, f.mdir, f.uid)
    return {k: v for k, v in all_files.items() if k in names}


def persist(f, *names):
    return RS.persist(f.root, PKG, f.uid, f.h, files_upto(f, *names), NOW)


# ------------------------------------------------------------------------------------------------ persist and stages

def test_persist_stages_follow_the_artifacts(run):
    assert persist(run, "manifest")["stage"] == "PREPARED"
    assert persist(run, "agent_a")["next_actions"] == ["AGENT_B"]
    assert persist(run, "agent_b")["stage"] == "AGENTS_DONE" and persist(run, "agent_b")["next_actions"] == ["INTEGRATION"]
    assert persist(run, "integration")["next_actions"] == ["INGEST"]
    st = persist(run, "record", "gate_result")
    assert st["stage"] == "INGESTED" and st["next_actions"] == [] and st["human_approved"] is False
    assert set(st["artifacts"]) == set(RS.ARTIFACTS)
    assert RS.verify_item(RS.item_dir(run.root, PKG, run.uid, run.h)) == []


def test_review_digest_is_computed_not_supplied(run):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    dg = read_json(os.path.join(d, "review-digest.json"))
    from adp import publish_check as PC
    assert dg["review_digest"] == PC.review_digest(run.record) and dg["record_content_sha256"] == run.h
    with pytest.raises(RS.RunStateError) as ei:
        RS.persist(run.root, PKG, run.uid, run.h, {"review_digest": os.path.join(d, "review-digest.json")}, NOW)
    assert ei.value.code == "UNKNOWN_ARTIFACT"


def test_persist_never_replaces_an_artifact_with_different_bytes(run, tmp_path):
    persist(run, "manifest", "agent_a")
    other = copy.deepcopy(read_json(files_upto(run, "agent_a")["agent_a"]))
    other["tampered"] = True
    p = str(tmp_path / "other.json")
    write_json(p, other)
    with pytest.raises(RS.RunStateError) as ei:
        RS.persist(run.root, PKG, run.uid, run.h, {"agent_a": p}, NOW)
    assert ei.value.code == "ARTIFACT_CONFLICT"
    assert persist(run, "agent_a")["stage"] == "PREPARED"  # same bytes again: idempotent


def test_persist_refuses_an_approved_or_foreign_record(run, tmp_path):
    for mutate, code in ((lambda r: r.update(human_review={"decision": "APPROVED"}), "RECORD_NOT_REVIEW_REQUIRED"),
                         (lambda r: r.update(review_status="PUBLISHED"), "RECORD_NOT_REVIEW_REQUIRED"),
                         (lambda r: r.update(update_id="syn-other-x"), "RECORD_IDENTITY_MISMATCH")):
        rec = copy.deepcopy(run.record)
        mutate(rec)
        p = str(tmp_path / "rec.json")
        write_json(p, rec)
        with pytest.raises(RS.RunStateError) as ei:
            RS.persist(run.root, PKG, run.uid, run.h, {"manifest": files_upto(run, "manifest")["manifest"], "record": p,
                                                       "gate_result": files_upto(run, "gate_result")["gate_result"]}, NOW)
        assert ei.value.code == code


def test_persist_refuses_a_manifest_that_does_not_verify(run, tmp_path):
    m = copy.deepcopy(run.man_bound)
    m["input_bundle_sha256"] = "0" * 64
    p = str(tmp_path / "m.json")
    write_json(p, m)
    with pytest.raises(RS.RunStateError) as ei:
        RS.persist(run.root, PKG, run.uid, run.h, {"manifest": p}, NOW)
    assert ei.value.code == "MANIFEST_VERIFY_FAILED"
    assert not os.path.exists(RS.item_dir(run.root, PKG, run.uid, run.h))


def test_persist_needs_a_gate_result_with_the_record(run):
    with pytest.raises(RS.RunStateError) as ei:
        persist(run, "manifest", "record")
    assert ei.value.code == "GATE_RESULT_REQUIRED"


def test_verify_detects_a_changed_file_and_a_swapped_output(run):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    p = os.path.join(d, "agent-A-output.json")
    swapped = read_json(os.path.join(d, "agent-B-output.json"))
    write_json(p, swapped)
    assert "ARTIFACT_HASH_MISMATCH:agent_a" in RS.verify_item(d)
    # re-seal state.json over the swapped file: the manifest binding still catches it
    st = read_json(os.path.join(d, "state.json"))
    st["artifacts"]["agent_a"] = RS._sha_file(p)
    write_json(os.path.join(d, "state.json"), st)
    assert "OUTPUT_NOT_BOUND_TO_MANIFEST:agent_a" in RS.verify_item(d)


# ------------------------------------------------------------------------------------------------ decide

def test_nothing_new_means_no_ai_analysis(tmp_path):
    pub = cand("syn-a-1", "a" * 64, "UNCHANGED", dedupe={"published": True, "open_pr": None, "orphan_branch": None})
    res = RS.decide(plan_of(pub, outcome="NO_UPDATES"), str(tmp_path))
    assert res["outcome"] == "NO_AI_ANALYSIS" and res["analyze_or_resume"] == [] and res["counts"] == {"SKIP_PUBLISHED": 1}
    assert RS.decide(plan_of(outcome="NO_UPDATES"), str(tmp_path))["outcome"] == "NO_AI_ANALYSIS"


def test_open_pr_orphan_and_deferred_candidates_are_skipped_without_ai(tmp_path):
    pr = cand("syn-b-1", "b" * 64, "PENDING", reason_code="OPEN_PR_EXISTS")
    orphan = cand("syn-c-1", "c" * 64, "PENDING", reason_code="ORPHAN_BRANCH")
    later = cand("syn-d-1", "d" * 64, "PENDING", reason_code="SESSION_LIMIT")
    res = RS.decide(plan_of(pr, orphan, later), str(tmp_path))
    assert [i["action"] for i in res["items"]] == ["SKIP_OPEN_PR", "SKIP_ORPHAN_BRANCH", "SKIP_NOT_PLANNED"]
    assert res["outcome"] == "NO_AI_ANALYSIS"


def test_open_pr_for_the_same_update_with_another_hash_is_not_analyzed_again(tmp_path):
    c = cand("syn-e-1", "e" * 64, "CONTENT_UPDATE")
    res = RS.decide(plan_of(c), str(tmp_path), open_pr_branches=["adp/syn-e-1/12345678", "adp/syn-other/aaaaaaaa"])
    assert res["items"][0]["action"] == "SKIP_OPEN_PR" and res["outcome"] == "NO_AI_ANALYSIS"
    assert RS.decide(plan_of(c), str(tmp_path), open_pr_branches=["adp/syn-other/aaaaaaaa"])["outcome"] == "AI_ANALYSIS_NEEDED"


def test_new_candidate_without_state_is_analyzed(tmp_path):
    res = RS.decide(plan_of(cand("syn-f-1", "f" * 64)), str(tmp_path))
    assert res["outcome"] == "AI_ANALYSIS_NEEDED" and res["analyze_or_resume"] == ["syn-f-1"] and res["items"][0]["action"] == "ANALYZE"


def test_resume_after_partial_failure_starts_at_the_missing_role(run):
    plan = plan_of(cand(run.uid, run.h))
    persist(run, "manifest", "agent_a")
    r = RS.decide(plan, run.root)
    assert r["items"][0]["action"] == "RESUME" and r["items"][0]["next_actions"] == ["AGENT_B"] and r["outcome"] == "AI_ANALYSIS_NEEDED"
    persist(run, "agent_b")
    assert RS.decide(plan, run.root)["items"][0]["next_actions"] == ["INTEGRATION"]
    persist(run, "integration")
    assert RS.decide(plan, run.root)["items"][0]["next_actions"] == ["INGEST"]


def test_complete_state_is_deliver_only_and_needs_no_ai(run):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    res = RS.decide(plan_of(cand(run.uid, run.h)), run.root)
    assert res["outcome"] == "NO_AI_ANALYSIS" and res["deliver_only"] == [run.uid] and res["items"][0]["needs_ai"] is False


def test_bundle_hash_comparison_against_the_stored_manifest(run):
    persist(run, "manifest")
    plan = plan_of(cand(run.uid, run.h))
    same = {run.uid: run.man_bound["input_bundle_sha256"]}
    assert RS.decide(plan, run.root, same)["items"][0]["action"] == "RESUME"
    res = RS.decide(plan, run.root, {run.uid: "1" * 64})
    assert res["items"][0]["action"] == "STOP_STATE_STALE" and res["outcome"] == "STOPPED"


def test_corrupt_state_fails_closed_instead_of_analyzing_again(run):
    persist(run, "manifest", "agent_a")
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    os.remove(os.path.join(d, "agent-A-output.json"))
    res = RS.decide(plan_of(cand(run.uid, run.h)), run.root)
    assert res["items"][0]["action"] == "STOP_STATE_CORRUPT" and res["outcome"] == "STOPPED" and res["analyze_or_resume"] == []
    # persist also refuses to build on a corrupt state
    with pytest.raises(RS.RunStateError):
        persist(run, "agent_b")


def test_failed_collection_is_never_a_no_ai_result(tmp_path):
    assert RS.decide(plan_of(outcome="COLLECTION_FAILED"), str(tmp_path))["outcome"] == "STOPPED"


def test_a_changed_content_hash_opens_a_new_state_directory(run):
    persist(run, "manifest", "agent_a")
    other = "9" * 64
    assert RS.decide(plan_of(cand(run.uid, other, "CONTENT_UPDATE")), run.root)["items"][0]["action"] == "ANALYZE"
    assert RS.item_dir(run.root, PKG, run.uid, other) != RS.item_dir(run.root, PKG, run.uid, run.h)


def test_identity_is_validated(tmp_path):
    for args in (("../x", "p", "a" * 64), ("syn", "../x", "a" * 64), ("syn", "syn-a-1", "xyz")):
        with pytest.raises(RS.RunStateError):
            RS.item_dir(str(tmp_path), *args) if args[0] != "../x" else RS.item_dir(str(tmp_path), args[0], "syn-a-1", args[2])


def test_state_never_records_an_approval(run):
    st = persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    assert st["human_approved"] is False
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    for n in os.listdir(d):
        txt = open(os.path.join(d, n), encoding="utf-8").read()
        assert "HUMAN_APPROVED" not in txt and '"human_review"' not in txt


# ------------------------------------------------------------------------------------------------ delivery and CLI

def test_delivery_files_need_a_complete_state(run):
    persist(run, "manifest", "agent_a")
    with pytest.raises(RS.RunStateError) as ei:
        RS.delivery_files(run.root, PKG, run.uid, run.h)
    assert ei.value.code == "STATE_NOT_COMPLETE"
    persist(run, "agent_b", "integration", "record", "gate_result")
    files = RS.delivery_files(run.root, PKG, run.uid, run.h)
    base = "evidence/runs/%s/%s/%s/" % (PKG, run.uid, run.h[:8])
    assert set(files) == {base + n for n in ["state.json"] + list(RS.ARTIFACTS.values())}
    D._check_files(files)  # every path is inside the delivery allowlist and well-formed


def test_delivery_without_state_dir_is_unchanged_and_with_it_refuses_missing_state(run, tmp_path):
    sim = D.SimulatedRemote()
    reg, summ = run.reg, None
    res = DR.run_delivery(reg, QUALITY, run.out, NOW, sim, {}, set(), execute=False, expect_dual=True)
    item = res["results"][0]
    assert item["state"] == "DRY_RUN_OK" and len(item["files"]) == 3
    res = DR.run_delivery(reg, QUALITY, run.out, NOW, D.SimulatedRemote(), {}, set(), execute=False, expect_dual=True,
                          state_dir=str(tmp_path / "empty"), package=PKG)
    assert res["results"][0]["state"] == "REFUSED_RECORD" and res["results"][0]["reason_code"].startswith("STATE_")
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    res = DR.run_delivery(reg, QUALITY, run.out, NOW, D.SimulatedRemote(), {}, set(), execute=False, expect_dual=True,
                          state_dir=run.root, package=PKG)
    assert res["results"][0]["state"] == "DRY_RUN_OK" and len(res["results"][0]["files"]) == 3 + len(RS.ARTIFACTS) + 1


def test_cli_decide_persist_verify(run, tmp_path, capsys):
    plan_p = str(tmp_path / "plan.json")
    write_json(plan_p, plan_of(cand(run.uid, run.h)))
    out_p = str(tmp_path / "decision.json")
    assert cli.main(["run-state-decide", "--plan", plan_p, "--state-root", run.root, "--out", out_p]) == 0
    assert read_json(out_p)["outcome"] == "AI_ANALYSIS_NEEDED"
    assert cli.main(["run-state-persist", "--package", PKG, "--update-id", run.uid, "--plan", plan_p, "--out", run.out,
                     "--manifest-dir", run.mdir, "--state-root", run.root]) == 0
    assert "stage=INGESTED" in capsys.readouterr().out
    assert cli.main(["run-state-verify", "--state-root", run.root]) == 0
    assert cli.main(["run-state-decide", "--plan", plan_p, "--state-root", run.root, "--out", out_p]) == 0
    assert read_json(out_p)["outcome"] == "NO_AI_ANALYSIS"
    # a changed file makes verify and decide fail closed
    p = os.path.join(RS.item_dir(run.root, PKG, run.uid, run.h), "record.json")
    with open(p, "a", encoding="utf-8") as f:
        f.write(" ")
    assert cli.main(["run-state-verify", "--state-root", run.root]) == 1
    assert cli.main(["run-state-decide", "--plan", plan_p, "--state-root", run.root, "--out", out_p]) == 1
    assert read_json(out_p)["outcome"] == "STOPPED"
    assert cli.main(["run-state-persist", "--package", PKG, "--update-id", "syn-missing-x", "--plan", plan_p, "--out", run.out]) == 2


# ------------------------------------------------------------------------------------------------ manifest replacement and restore

def test_unbound_manifest_may_be_replaced_by_the_bound_one_only(run, tmp_path):
    unbound = run.make_manifest()
    p = str(tmp_path / "unbound.json")
    write_json(p, unbound)
    RS.persist(run.root, PKG, run.uid, run.h, {"manifest": p}, NOW)
    st = persist(run, "manifest")  # the bound manifest replaces it
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    assert read_json(os.path.join(d, "input-manifest.json"))["outputs"]["dual_run_id"] is not None and st["stage"] == "PREPARED"
    other = copy.deepcopy(run.man_bound)  # a bound manifest is final: any change is a conflict
    other["generator"]["version"] = "x"
    q = str(tmp_path / "other.json")
    write_json(q, other)
    with pytest.raises(RS.RunStateError):
        RS.persist(run.root, PKG, run.uid, run.h, {"manifest": q}, NOW)


def _restore_dir(run, tmp_path, name):
    out = str(tmp_path / name)
    os.makedirs(os.path.join(out, "analysis-input"))
    write_json(os.path.join(out, "analysis-input", run.uid + ".json"), run.bundle)  # stands for manifest-rebuild
    write_json(os.path.join(out, "plan.json"), read_json(os.path.join(run.out, "plan.json")))  # stands for analyze-prepare --select <id>
    return out


def test_restore_rebuilds_the_dual_run_from_committed_state(run, tmp_path):
    from adp import dual as DU
    RS.persist(run.root, PKG, run.uid, run.h, files_upto(run, "manifest", "agent_a", "agent_b"), NOW, dual_manifest=run.manifest())
    out = _restore_dir(run, tmp_path, "resumed")
    assert RS.restore(run.root, PKG, run.uid, run.h, out, NOW) == ["INTEGRATION"]
    man = DU.load_manifest(out)
    assert man["dual_run_id"] == run.manifest()["dual_run_id"]
    assert man["runs"]["A"]["status"] == "COMPLETED" and man["runs"]["B"]["status"] == "COMPLETED" and man["runs"]["INTEGRATION"]["status"] == "PLANNED"
    assert man["runs"]["A"]["session_ref"] == "session-a"
    assert DU.dual_integration_prepare(out, NOW)["results"][0]["result"] == "READY"


def test_restore_of_a_complete_run_registers_the_integration_and_ingests(run, tmp_path):
    from adp import dual as DU
    RS.persist(run.root, PKG, run.uid, run.h, files_upto(run, "manifest", "agent_a", "agent_b", "integration"), NOW, dual_manifest=run.manifest())
    out = _restore_dir(run, tmp_path, "resumed2")
    assert RS.restore(run.root, PKG, run.uid, run.h, out, NOW) == ["INGEST"]
    summ = DU.dual_ingest(run.reg, CFG, QUALITY, out, NOW, input_manifest_dir=run.mdir)
    assert summ["accepted"] == [run.uid]
    assert read_json(os.path.join(out, "run", "updates", run.uid + ".json"))["content_sha256"] == run.h


def test_restore_refuses_a_bundle_that_differs_and_a_corrupt_state(run, tmp_path):
    RS.persist(run.root, PKG, run.uid, run.h, files_upto(run, "manifest", "agent_a"), NOW, dual_manifest=run.manifest())
    out = _restore_dir(run, tmp_path, "bad")
    b = copy.deepcopy(run.bundle)
    b["prepared_at"] = "2030-01-01T00:00:00Z"
    write_json(os.path.join(out, "analysis-input", run.uid + ".json"), b)
    with pytest.raises(RS.RunStateError) as ei:
        RS.restore(run.root, PKG, run.uid, run.h, out, NOW)
    assert ei.value.code == "BUNDLE_MISMATCH"
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    os.remove(os.path.join(d, "agent-A-output.json"))
    with pytest.raises(RS.RunStateError) as ei:
        RS.restore(run.root, PKG, run.uid, run.h, _restore_dir(run, tmp_path, "bad2"), NOW)
    assert ei.value.code == "STATE_MISSING_OR_CORRUPT"


def test_cli_restore(run, tmp_path, capsys):
    plan_p = str(tmp_path / "plan.json")
    write_json(plan_p, plan_of(cand(run.uid, run.h)))
    assert cli.main(["run-state-persist", "--package", PKG, "--update-id", run.uid, "--plan", plan_p, "--out", run.out,
                     "--manifest-dir", run.mdir, "--state-root", run.root]) == 0
    out = _restore_dir(run, tmp_path, "cli")
    assert cli.main(["run-state-restore", "--package", PKG, "--update-id", run.uid, "--plan", plan_p, "--out", out, "--state-root", run.root]) == 0
    assert "next=NONE" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------ prompt and definitions agree with the code

def test_prompt_names_real_commands_and_flags_and_registers_nothing():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    prompt = (root / "docs" / "ops" / "scheduled-tasks" / "run-prompt.md").read_text(encoding="utf-8")
    cli_src = (root / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    for cmd in ("run-state-decide", "run-state-persist", "run-state-restore", "run-state-verify", "manifest-build", "manifest-bind", "manifest-rebuild"):
        assert "adp.cli %s" % cmd in prompt and '"%s"' % cmd in cli_src, cmd
    for flag in ("--state-root", "--state-dir", "--input-manifest-dir", "--manifest-dir", "--open-pr-branch", "--plan"):
        assert flag in prompt and '"%s"' % flag in cli_src, flag
    assert "NO_AI_ANALYSIS" in prompt and "evidence/runs/" in prompt and "FAILED_VALIDATION" in prompt
    for pkg in ("aidlc", "kiro"):
        d = json.loads((root / "docs" / "ops" / "scheduled-tasks" / (pkg + ".json")).read_text(encoding="utf-8"))
        assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False
        assert d["run_state"]["state_root"] == "evidence/runs" and d["run_state"]["no_ai_outcome"] == "NO_AI_ANALYSIS"


# ------------------------------------------------------------------------------------------------ review fixes (binding, gate, unlisted files, crash)

def _persist_manifest_variant(run, tmp_path, manifest, name="variant.json"):
    p = str(tmp_path / name)
    write_json(p, manifest)
    files = files_upto(run, "agent_a", "agent_b", "integration", "record", "gate_result")
    files["manifest"] = p
    return RS.persist(run.root, PKG, run.uid, run.h, files, NOW)


def test_unbound_manifest_is_not_accepted_for_an_ingested_item(run, tmp_path):
    st = _persist_manifest_variant(run, tmp_path, run.make_manifest())  # the unbound manifest of PREPARED, never replaced by the bound one
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    assert st["stage"] == "INGESTED"
    assert "MANIFEST_OUTPUTS_NOT_BOUND" in RS.verify_item(d)
    with pytest.raises(RS.RunStateError) as ei:
        RS.delivery_files(run.root, PKG, run.uid, run.h)
    assert ei.value.code == "STATE_INCONSISTENT"
    plan = plan_of(cand(run.uid, run.h))
    assert RS.decide(plan, run.root)["items"][0]["action"] == "STOP_STATE_CORRUPT"


def test_stale_integration_generator_is_not_deliver_only(run, tmp_path):
    m = copy.deepcopy(run.man_bound)
    m["outputs"]["integration_generator"] = {"schema": "x", "fingerprint_sha256": "0" * 64}
    _persist_manifest_variant(run, tmp_path, IM.seal(m))
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    assert "INTEGRATION_GENERATOR_MISMATCH" in RS.verify_item(d)
    assert RS.decide(plan_of(cand(run.uid, run.h)), run.root)["items"][0]["action"] == "STOP_STATE_CORRUPT"


def _run_gate(uid, other_failed=True, own_failed=False, own_sev="REVIEW"):
    checks = [{"id": "c.other", "severity": "BLOCK", "result": "FAILED" if other_failed else "PASSED", "update_id": "syn-other-x", "detail": ""},
              {"id": "c.own", "severity": own_sev, "result": "FAILED" if own_failed else "PASSED", "update_id": uid, "detail": ""},
              {"id": "c.run", "severity": "REVIEW", "result": "PASSED", "update_id": None, "detail": ""}]
    return {"schema": "adp-gate-result/v2", "gate_version": "t", "verdict": "BLOCK", "checks": checks, "reason_codes": ["c.other"]}


def test_gate_result_is_stored_per_update_not_run_wide(run, tmp_path):
    write_json(os.path.join(run.out, "gate-result.json"), _run_gate(run.uid))
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    g = read_json(os.path.join(d, "gate-result.json"))
    assert g["update_id"] == run.uid and g["verdict"] == "PASS" and g["run_verdict"] == "BLOCK"
    assert {c["update_id"] for c in g["checks"]} == {run.uid, None}  # the other update's failure is not in this update's result
    assert RS.verify_item(d) == []
    # the stored gate must belong to this update and its verdict must follow from its checks (state.json re-sealed over the edit)
    for edit, code in ((lambda x: x.update(update_id="syn-other-x"), "GATE_RESULT_NOT_FOR_UPDATE"), (lambda x: x.update(verdict="BLOCK"), "GATE_VERDICT_MISMATCH"),
                       (lambda x: x.update(verdict="REVIEW"), "GATE_VERDICT_MISMATCH")):
        x = copy.deepcopy(g)
        edit(x)
        write_json(os.path.join(d, "gate-result.json"), x)
        stt = read_json(os.path.join(d, "state.json"))
        stt["artifacts"]["gate_result"] = RS._sha_file(os.path.join(d, "gate-result.json"))
        write_json(os.path.join(d, "state.json"), stt)
        assert code in RS.verify_item(d)


def test_gate_result_that_blocks_this_update_is_refused(run):
    write_json(os.path.join(run.out, "gate-result.json"), _run_gate(run.uid, other_failed=False, own_failed=True, own_sev="BLOCK"))
    with pytest.raises(RS.RunStateError) as ei:
        persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    assert ei.value.code == "GATE_VERDICT_BLOCK"


def test_unlisted_file_is_a_problem_and_stops_the_candidate(run):
    persist(run, "manifest", "agent_a")
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    assert RS.verify_item(d) == []
    for name in ("record.json", "notes.txt"):  # a known artifact name that state.json does not list, and a foreign file
        with open(os.path.join(d, name), "w") as f:
            f.write("{}")
        assert "UNLISTED_FILE:%s" % name in RS.verify_item(d)
        assert RS.decide(plan_of(cand(run.uid, run.h)), run.root)["items"][0]["action"] == "STOP_STATE_CORRUPT"
        os.remove(os.path.join(d, name))
    assert RS.verify_item(d) == []


def test_interrupted_persist_is_detected_and_completed_by_running_it_again(run, monkeypatch):
    persist(run, "manifest", "agent_a")
    real = RS._write_atomic

    def crash_on_state(path, data):
        if os.path.basename(path) == RS.STATE_FILE:
            raise OSError("crash before state.json")
        real(path, data)

    monkeypatch.setattr(RS, "_write_atomic", crash_on_state)
    with pytest.raises(OSError):
        persist(run, "agent_b")
    monkeypatch.setattr(RS, "_write_atomic", real)
    d = RS.item_dir(run.root, PKG, run.uid, run.h)
    assert RS.read_state(d)[1] == ["UNLISTED_FILE:agent-B-output.json"]  # fail closed, no silent acceptance
    assert RS.decide(plan_of(cand(run.uid, run.h)), run.root)["items"][0]["action"] == "STOP_STATE_CORRUPT"
    with pytest.raises(RS.RunStateError):  # a different file under the leftover name is NOT accepted
        other = read_json(files_upto(run, "agent_a")["agent_a"])
        other["x"] = 1
        write_json(os.path.join(d, "agent-B-output.json"), other)
        persist(run, "agent_b")
    os.remove(os.path.join(d, "agent-B-output.json"))
    monkeypatch.setattr(RS, "_write_atomic", crash_on_state)
    with pytest.raises(OSError):
        persist(run, "agent_b")
    monkeypatch.setattr(RS, "_write_atomic", real)
    assert persist(run, "agent_b")["stage"] == "AGENTS_DONE"  # the same persist again completes it
    assert RS.verify_item(d) == []
    assert not [n for n in os.listdir(d) if n.startswith(RS.TMP_PREFIX)]


# ------------------------------------------------------------------------------------------------ delivery file set (final readiness WP7)

def _complete(run):
    persist(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    return RS.item_dir(run.root, PKG, run.uid, run.h)


def test_delivery_never_carries_tmp_files(run):
    d = _complete(run)
    with open(os.path.join(d, RS.TMP_PREFIX + "record.json.1234"), "w", encoding="utf-8") as f:
        f.write('{"unfinished": true}')
    files = RS.delivery_files(run.root, PKG, run.uid, run.h)
    base = "evidence/runs/%s/%s/%s/" % (PKG, run.uid, run.h[:8])
    assert set(files) == {base + n for n in ["state.json"] + list(RS.ARTIFACTS.values())}
    assert not any(RS.TMP_PREFIX in k for k in files)
    assert b"unfinished" not in b"".join(files.values())
    D._check_files(files)


def test_delivery_refuses_an_unlisted_file(run):
    d = _complete(run)
    with open(os.path.join(d, "notes.txt"), "w", encoding="utf-8") as f:
        f.write("stray")
    with pytest.raises(RS.RunStateError) as ei:
        RS.delivery_files(run.root, PKG, run.uid, run.h)
    assert ei.value.code == "STATE_MISSING_OR_CORRUPT" and "UNLISTED_FILE" in str(ei.value)


def test_delivery_refuses_a_hash_mismatch(run):
    d = _complete(run)
    p = os.path.join(d, RS.ARTIFACTS["agent_a"])
    with open(p, "a", encoding="utf-8") as f:
        f.write(" ")
    with pytest.raises(RS.RunStateError) as ei:
        RS.delivery_files(run.root, PKG, run.uid, run.h)
    assert ei.value.code == "STATE_MISSING_OR_CORRUPT" and "ARTIFACT_HASH_MISMATCH" in str(ei.value)


def test_delivery_refuses_when_a_file_changes_after_verification(run, monkeypatch):
    d = _complete(run)
    real = RS.verify_item

    def verify_then_change(directory):
        probs = real(directory)
        with open(os.path.join(directory, RS.ARTIFACTS["agent_b"]), "a", encoding="utf-8") as f:
            f.write(" ")
        return probs

    monkeypatch.setattr(RS, "verify_item", verify_then_change)
    with pytest.raises(RS.RunStateError) as ei:
        RS.delivery_files(run.root, PKG, run.uid, run.h)
    assert ei.value.code == "STATE_INCONSISTENT" and "ARTIFACT_HASH_MISMATCH:agent_b" in str(ei.value)


def test_delivery_refuses_a_symlinked_artifact(run, tmp_path):
    d = _complete(run)
    p = os.path.join(d, RS.ARTIFACTS["review_digest"])
    data = open(p, "rb").read()
    other = tmp_path / "elsewhere.json"
    other.write_bytes(data)
    os.remove(p)
    os.symlink(str(other), p)
    with pytest.raises(RS.RunStateError):
        RS.delivery_files(run.root, PKG, run.uid, run.h)


def test_run_delivery_with_tmp_file_has_no_tmp_path_in_the_pr_file_map(run):
    d = _complete(run)
    with open(os.path.join(d, RS.TMP_PREFIX + "x"), "w", encoding="utf-8") as f:
        f.write("x")
    res = DR.run_delivery(run.reg, QUALITY, run.out, NOW, D.SimulatedRemote(), {}, set(), execute=False, expect_dual=True,
                          state_dir=run.root, package=PKG)
    item = res["results"][0]
    assert item["state"] == "DRY_RUN_OK" and not any(RS.TMP_PREFIX in p for p in item["files"])
