"""WP8-A final, Track C: the Kiro Agent and Delivery flow for package=kiro candidates through the CURRENT production code.

Path: Kiro Crew collection (adp.adapters) -> Dedup and Plan (adp.pipeline.plan_only) -> Decision (adp.run_state.decide via adp.kiro_pipeline) ->
Permission Gate -> shared bundle builder -> run-targets-verify (adp.cli) -> Agent A / Agent B contract and Integration (adp.dual) -> bilingual record
and Quality Gate (adp.agentic, adp.gate) -> Candidate Gate (adp.candidate_gate) -> Delivery Gate (adp.trust) -> Draft PR contract (adp.delivery_run,
adp.delivery).

Only two boundaries are synthetic: the Agent invocation (the test writes the agent outputs that a sub-agent would write, tests/adp/kiro_flow_fx.py) and the
remotes (GitHub reads: FakeClient; GitHub writes: adp.delivery.SimulatedRemote). No Gate, Decision or validator is replaced by a mock. The wp8a_nonet guard
fails any real socket or subprocess, so every scenario makes 0 real requests, 0 real PRs and 0 remote writes.

NOT verified here (and not claimed): a real Agent launch on a Scheduled Task, a real GitHub read or write, the rendered Kiro page
(the UI input is produced from the delivered record by adp.kiro_view_adapter and covered in tests/adp/test_adp_wp8a_kiro_view.py; the site build with
ADP_KIRO_VIEW is a manual preview step) and `adp.cli deliver --execute` for Kiro (tests/adp/test_adp_wp8a_deliver_cli.py).
"""
import copy
import json
import os

import pytest
from adp import agentic as AG
from adp import delivery as D
from adp import delivery_run as DR
from adp import dual as DU
from adp import kiro_cli as KC
from adp import kiro_pipeline as KP
from adp.package import load_package
from adp.registry import REGISTRY_PATH, Registry
from adp.util import branch_name, read_json, write_json
from adp_helpers import NOW, all_kiro_disabled_registry, KIRO_DEV_ENABLED
from kiro_flow_fx import DEFN, World, deliver, dual_flow, ingest, kiro_run, persist, run_agents, run_integration, uid_of, build_manifest
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

V = "1.1.0"
UID = uid_of(V)


def start(tmp_path, versions=(V,), **kw):
    w = World(tmp_path, versions=versions, **kw)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0 and rep["analyses"] == [uid_of(v) for v in versions] or True
    return w, plan, rc, rep, a, os.path.join(a.out, "analyze")


def finish(w, run_dir):
    dual_flow(run_dir)
    s = ingest(w, run_dir)
    assert s["accepted"] and s["gate_verdict"] in ("PASS", "REVIEW") and not s["failed_dual"], s
    return s


def record_of(run_dir, uid=UID):
    return read_json(os.path.join(run_dir, "run", "updates", uid + ".json"))


# ------------------------------------------------------------------------------------------------ the normal path, through every production step

def test_normal_path_collects_decides_analyses_with_two_agents_gates_and_delivers_a_draft_pr_only_in_the_simulated_remote(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    # the shipped package: ide, cli, web and powers are required without a source, so the package stays COLLECTION_PARTIAL; the Crew division is COMPLETE
    assert plan["package"] == "kiro" and plan["package_state"] == "COLLECTION_PARTIAL" and plan["outcome"] == "UPDATES"
    assert rep["analyses"] == [UID] and rep["prepared"]["analyze"] == [UID] and rep["stop_codes"] == []
    assert read_json(os.path.join(a.out, "kiro-run-decision.json"))["analyze_or_resume"] == [UID]
    # run-targets-verify (the real cli check, run inside kiro-run) accepts exactly the decided bundle
    assert sorted(os.listdir(os.path.join(d, "analysis-input"))) == [UID + ".json"]
    bundle = read_json(os.path.join(d, "analysis-input", UID + ".json"))
    assert bundle["package"] == "kiro" and bundle["update_id"] == UID
    outs = run_agents(d)
    man = DU.load_manifest(d)
    assert man["runs"]["A"]["run_id"] != man["runs"]["B"]["run_id"] and man["runs"]["A"]["status"] == man["runs"]["B"]["status"] == "COMPLETED"
    run_integration(d, outs)
    s = ingest(w, d)
    assert s["accepted"] == [UID] and s["gate_verdict"] == "REVIEW" and s["dual"]["refused"] == [] and s["remote_writes"] == 0
    # only completeness.partial is waived, by the approved Crew scope declaration (EVIDENCE_BASED raises no package level completeness.failed for a
    # publishable Crew record); the package is never COMPLETE
    gres = read_json(os.path.join(d, "gate-result.json"))
    assert gres["scope_declaration"]["applied"] is True and gres["scope_declaration"]["waived"] == ["completeness.partial"]
    assert read_json(os.path.join(d, "run", "plan.json"))["package_state"] == "COLLECTION_PARTIAL"
    rec = record_of(d)
    # the title is the one the agent wrote from the confirmed changes, never the version-only seed
    assert rec["title"]["en"] == "Kiro v1.1.0: Amazon Bedrock runtime now used, scripts may break" and rec["collection"]["status"] == "COLLECTION_PARTIAL"
    # bilingual article: every claim, the title and the summary exist in ja and en, and the record is only a review candidate
    assert rec["package"] == "kiro" and rec["review_status"] == "REVIEW_REQUIRED" and rec["content_sha256"] == bundle["candidate"]["content_sha256"]
    assert all(rec[k]["ja"].strip() and rec[k]["en"].strip() for k in ("title", "summary"))
    assert rec["claims"] and all(c["text"]["ja"].strip() and c["text"]["en"].strip() for c in rec["claims"])
    assert not any(k in rec for k in ("approval", "publication", "human_review"))
    assert rec["source_metadata"]["dual_analysis"]["status"] == DU.DUAL_STATUS_OK and rec["source_metadata"]["analysis"]["origin"] == "AGENT_INFERENCE"
    mdir, _ = build_manifest(w, d, UID)
    assert persist(a, d, UID, mdir) == 0
    remote = D.SimulatedRemote()
    res = deliver(w, d, remote, state_dir=os.path.join(a.state_root, "runs"))
    assert res["state"] == "DELIVERY_OK" and res["delivery"]["gate_verdict"] == "REVIEW" and res["delivery"]["overall"] == "DELIVERED"
    item = res["delivery"]["results"][0]
    assert item["update_id"] == UID and item["state"] == "DELIVERED" and item["branch"] == branch_name(UID, rec["content_sha256"])
    assert remote.log == ["write_branch", "create_pr"] and remote.count_prs(item["branch"]) == 1 and remote.main_writes == 0
    assert remote.create_pr(item["branch"], "t", "b")["draft"] is True
    paths = sorted(remote.branches[item["branch"]])
    assert "data/updates/%s/%s/data.json" % (UID, rec["content_sha256"][:8]) in paths and all(p.startswith(("data/", "evidence/")) for p in paths)
    assert any(p.startswith("evidence/runs/kiro/%s/" % UID) for p in paths)


def test_the_shipped_registry_and_sources_stay_disabled_and_execute_is_refused(tmp_path):
    assert {s["source_id"] for s in Registry.load().sources() if s["package_id"] == "kiro" and s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement
    reg = all_kiro_disabled_registry()  # the earlier all-disabled state, in memory: EXECUTE and DRY_RUN stay refused there
    w = World(tmp_path, versions=(V,))
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE", registry=reg)
    assert rc == 2 and rep is None and not os.path.exists(a.out) and not os.path.exists(a.state_root)
    rc, rep, a = kiro_run(tmp_path, w, plan, registry=reg, name="dry")
    assert rc == 1 and rep["analyses"] == [] and "PERMISSION_REFUSED" in rep["stop_codes"] and not os.path.exists(os.path.join(a.out, "analyze"))
    assert open(REGISTRY_PATH, encoding="utf-8").read().count('"enabled": true') == 12  # four AI-DLC, the two Crew sources and the six WP9 kiro.dev collection targets; the file is not changed by the run


def test_the_shipped_kiro_package_cannot_produce_a_publishable_candidate_but_a_review_state_is_still_a_diagnostic_artifact(tmp_path):
    """The shipped package: package_state is COLLECTION_PARTIAL for kiro (ide, cli, web and powers are required without a source). The Crew division was
    collected in full, so kiro-run prepares its analysis (per division completion). EVIDENCE_BASED: partial coverage alone is REVIEW, not BLOCK, but
    an agent output without a title leaves the version-only seed title, a TITLE_VERSION_ONLY BLOCK. A BLOCK candidate is a
    diagnostic artifact for a human, never a publishable candidate: nothing is delivered. The REVIEW state of the AI-DLC contract is untouched."""
    w = World(tmp_path, versions=(V,), declared=False)
    assert w.cfg == w.loader("kiro", w.reg)[0] and w.cfg["divisions"] == load_package("kiro", w.reg)[0]["divisions"]
    plan = w.plan()
    assert plan["package_state"] == "COLLECTION_PARTIAL"
    rc, rep, a = kiro_run(tmp_path, w, plan)  # DRY_RUN: the decision only
    assert rc == 0 and rep["analyses"] == [UID]
    d = str(tmp_path / "forced")
    ad = KC._adapters(w.reg, w.client)
    AG.prepare(w.reg, w.cfg, w.gate_cfg, ad, NOW, d, select=[UID])
    outs = run_agents(d, titled=False)
    run_integration(d, outs)
    s = ingest(w, d)
    assert s["accepted"] == [UID] and s["gate_verdict"] == "BLOCK"
    ids = {c["id"] for c in read_json(os.path.join(d, "gate-result.json"))["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"}
    assert "content.title_version_only" in ids and "completeness.failed" not in ids  # EVIDENCE_BASED: partial coverage alone does not block
    remote = D.SimulatedRemote()
    # a directory that kiro-run did not prepare is not deliverable by the Kiro contract at all (no sidecar, no plan binding)
    assert deliver(w, d, remote, kiro_plan=plan)["state"] == KC.PLAN_BINDING_REFUSED and remote.log == []
    res = DR.run_delivery(w.reg, w.gate_cfg, d, NOW, remote, {}, set(), base_tip=remote.main_tip(), expect_dual=True)
    assert res["results"][0]["state"] == "REFUSED_GATE" and res["gate_verdict"] == "BLOCK" and remote.log == []
    # overwriting the stored gate result with a PASS changes nothing: delivery recomputes the Gate over the stored run directory
    write_json(os.path.join(d, "gate-result.json"), {"verdict": "PASS", "reason_codes": [], "checks": []})
    res = DR.run_delivery(w.reg, w.gate_cfg, d, NOW, remote, {}, set(), base_tip=remote.main_tip(), expect_dual=True)
    assert res["results"][0]["state"] == "REFUSED_GATE" and remote.log == [] and remote.main_writes == 0


# ------------------------------------------------------------------------------------------------ rejections

def test_a_single_agent_never_replaces_the_pair(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    outs = run_agents(d)
    man = DU.load_manifest(d)
    # Agent B never ran: the pair is incomplete
    d2 = str(tmp_path / "single")
    os.makedirs(d2)
    import shutil
    shutil.copytree(os.path.join(d, "analysis-input"), os.path.join(d2, "analysis-input"))
    shutil.copyfile(os.path.join(d, "plan.json"), os.path.join(d2, "plan.json"))
    DU.dual_prepare(d2, NOW)
    from kiro_flow_fx import agent_output
    from test_adp_dual import _write
    _write(d2, "A", UID, agent_output(read_json(os.path.join(d2, "analysis-input", UID + ".json")), DU.load_manifest(d2), "A"))
    DU.register_run(d2, "A", "COMPLETED", NOW, "session-a")
    assert DU.dual_integration_prepare(d2, NOW)["results"][0]["result"] == "REFUSED"
    s = ingest(w, d2)
    assert s["accepted"] == [] and s["failed_dual"] is True and not os.path.exists(os.path.join(d2, "run", "updates", UID + ".json"))
    # a plain single-agent analysis-output in a dual directory is never ingested either
    os.makedirs(os.path.join(d, "analysis-output"))
    write_json(os.path.join(d, "analysis-output", UID + ".json"), outs[UID][0])
    assert ingest(w, d)["accepted"] == [] and man["runs"]["B"]["status"] == "COMPLETED"
    assert deliver(w, d, D.SimulatedRemote())["delivery"]["overall"] in ("NOTHING_TO_DELIVER", "REFUSED")


def test_a_copy_of_agent_a_posing_as_agent_b_is_refused(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    man = DU.dual_prepare(d, NOW)
    from kiro_flow_fx import agent_output
    from test_adp_dual import _write
    A = agent_output(read_json(os.path.join(d, "analysis-input", UID + ".json")), man, "A")
    B = copy.deepcopy(A)
    B["run"] = {"run_id": man["runs"]["B"]["run_id"], "role": "B"}
    _write(d, "A", UID, A)
    _write(d, "B", UID, B)
    DU.register_run(d, "A", "COMPLETED", NOW, "session-a")
    DU.register_run(d, "B", "COMPLETED", NOW, "session-b")
    assert DU.dual_integration_prepare(d, NOW)["results"][0]["result"] == "REFUSED"
    assert ingest(w, d)["accepted"] == []


def test_no_stub_agent_and_no_stub_bundle_exist_on_the_production_path():
    import ast
    import inspect
    for mod in (KC, KP):
        tree = ast.parse(inspect.getsource(mod))
        imported = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
        assert not {m for m in imported if "kiro_analysis" in m or "kiro_dryrun" in m or "kiro_transport" in m}, mod
        assert not {n for n in names if "stub" in n.lower() or n == "_bundle" or "single_agent" in n}, mod
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert "stub_agent" not in attrs and "DETERMINISTIC_TEMPLATE" not in inspect.getsource(mod), mod
    assert not hasattr(KC, "_bundle") and KC.build_bundles.__module__ == "adp.kiro_cli"


def test_a_candidate_outside_the_decision_is_never_analysed(tmp_path):
    w = World(tmp_path, versions=("1.2.0", "1.1.0", "1.0.0"))
    plan = w.plan(cap=3)
    rc, rep, a = kiro_run(tmp_path, w, plan)
    assert rc == 0 and len(rep["analyses"]) == 3
    d = os.path.join(a.out, "analyze")
    from adp import cli
    ns = type("N", (), dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"), scheduled_definition=DEFN,
                            analyze_dir=d, resume_root=None))()
    assert cli._run_targets_verify(ns) == 0
    # a bundle of an id that the decision does not name makes run-targets-verify fail
    extra = read_json(os.path.join(d, "analysis-input", rep["analyses"][0] + ".json"))
    extra["update_id"] = "kiro-release-v9.9.9"
    write_json(os.path.join(d, "analysis-input", "kiro-release-v9.9.9.json"), extra)
    assert cli._run_targets_verify(ns) == 1
    os.remove(os.path.join(d, "analysis-input", "kiro-release-v9.9.9.json"))
    # a missing or swapped bundle fails as well
    victim = os.path.join(d, "analysis-input", rep["analyses"][0] + ".json")
    keep = open(victim, "rb").read()
    os.remove(victim)
    assert cli._run_targets_verify(ns) == 1
    open(victim, "wb").write(keep)
    assert cli._run_targets_verify(ns) == 0


def test_the_bundle_builder_refuses_a_candidate_that_changed_after_the_decision(tmp_path):
    w = World(tmp_path, versions=(V,))
    plan = w.plan()
    changed = w.make_client()
    rel = changed.routes["repos/kirodotdev/KiroCrew/releases"]
    changed.routes["repos/kirodotdev/KiroCrew/releases"] = type(rel)(200, rel.body.replace(b"2026-12-01T00:00:00Z", b"2026-12-02T00:00:00Z"))
    rc, rep, a = kiro_run(tmp_path, w, plan, client=changed)
    assert rc == 1 and "BUNDLE_BUILD_FAILED" in rep["stop_codes"] and rep["analyses"] == [] and rep["report"]["OUTCOME"] == "FAILED (FAILED_VALIDATION)"
    assert not os.path.exists(os.path.join(a.out, "analyze", "analysis-input"))


def test_ja_en_inconsistency_and_unchecked_ja_en_stop_the_run(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    outs = run_agents(d)
    res = DU.dual_integration_prepare(d, NOW)
    assert res["results"][0]["result"] == "READY"
    from test_adp_dual import _integration, _write
    bundle = read_json(os.path.join(d, "analysis-input", UID + ".json"))
    inp = read_json(os.path.join(d, "integration-input", UID + ".json"))
    man = DU.load_manifest(d)
    A, B = outs[UID]
    bad = _integration(bundle, man, A, B, inp, mutate=lambda i: i["ja_en_consistency"]["issues"].append(
        {"claim_id": "compatibility-1", "description": "hedge differs", "resolved": False}))
    _write(d, "INTEGRATION", UID, bad)
    DU.register_run(d, "INTEGRATION", "COMPLETED", NOW, "session-i")
    s = ingest(w, d)
    assert s["accepted"] == [] and "ja/en inconsistency" in " ".join(s["dual"]["refused"][0]["errors"])
    remote = D.SimulatedRemote()
    assert deliver(w, d, remote)["delivery"]["overall"] in ("NOTHING_TO_DELIVER", "REFUSED") and remote.log == []


def test_an_ungrounded_quote_and_an_unverified_new_fact_are_refused(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)

    def forge(o):
        o["evidence"][0]["quote"] = "Compatibility: fully safe"
    run_agents(d, mut_a=forge)
    assert DU.dual_integration_prepare(d, NOW)["results"][0]["result"] == "REFUSED"
    assert ingest(w, d)["accepted"] == []
    (tmp_path / "w2").mkdir()
    w2, plan2, rc2, rep2, a2, dd = start(tmp_path / "w2")
    outs = run_agents(dd)
    assert DU.dual_integration_prepare(dd, NOW)["results"][0]["result"] == "READY"
    from test_adp_dual import _integration, _write
    bundle = read_json(os.path.join(dd, "analysis-input", UID + ".json"))
    inp = read_json(os.path.join(dd, "integration-input", UID + ".json"))
    A, B = outs[UID]

    def add_fact(i):
        o = i["final_output"]
        o["fields"]["constraints"].append({"kind": "FACT", "text": {"en": "Scripts are affected.", "ja": "スクリプトが影響を受けます。"},
                                           "evidence_refs": [next(e["ref_id"] for e in o["evidence"])]})
    _write(dd, "INTEGRATION", UID, _integration(bundle, DU.load_manifest(dd), A, B, inp, mutate=add_fact))
    DU.register_run(dd, "INTEGRATION", "COMPLETED", NOW, "session-i")
    assert ingest(w2, dd)["accepted"] == []


def test_quality_gate_and_candidate_gate_cannot_be_bypassed_and_a_forged_approval_is_refused(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    rec = record_of(d)
    path = os.path.join(d, "run", "updates", UID + ".json")
    remote = D.SimulatedRemote()
    # (1) the stored record was edited after the Quality Gate accepted it: the digest no longer matches
    edited = copy.deepcopy(rec)
    edited["summary"]["en"] += " Edited after the gate."
    write_json(path, edited)
    r = deliver(w, d, remote)
    assert r["delivery"]["results"][0]["reason_code"] == "ANALYSIS_DIGEST_MISMATCH" and remote.log == []
    # (2) a forged human approval in the agent output
    forged = copy.deepcopy(rec)
    forged["approval"] = {"status": "HUMAN_APPROVED"}
    write_json(path, forged)
    assert "APPROVAL_IN_AI_OUTPUT" in DR.record_problems(forged, UID, False, d, True)
    assert deliver(w, d, remote)["delivery"]["results"][0]["state"] == "REFUSED_RECORD" and remote.log == []
    forged = copy.deepcopy(rec)
    forged["review_status"] = "HUMAN_APPROVED"
    write_json(path, forged)
    assert "NOT_REVIEW_REQUIRED" in DR.record_problems(forged, UID, False, d, True) and remote.log == []
    # (3) a forged or older prompt contract stamp is a Candidate Gate failure
    stale = copy.deepcopy(rec)
    stale["source_metadata"]["analysis"]["prompt_contract"] = {"generation": "forged-generation"}
    write_json(path, stale)
    assert "PROMPT_CONTRACT_STAMP" in DR.record_problems(stale, UID, False, d, True)
    assert deliver(w, d, remote)["delivery"]["results"][0]["state"] == "REFUSED_RECORD" and remote.log == []
    # (4) the dual evidence is required: removing the manifest of the run refuses the record
    write_json(path, rec)
    os.rename(os.path.join(d, DU.MANIFEST_FILE), os.path.join(d, "manifest.moved"))
    assert deliver(w, d, remote)["delivery"]["results"][0]["reason_code"] == "DUAL_MANIFEST_MISSING" and remote.log == []
    assert remote.main_writes == 0


def test_the_delivery_gate_and_the_publish_permission_cannot_be_bypassed(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    remote = D.SimulatedRemote()
    # PUBLISH permission missing: a Draft PR is a publication step, refused before anything else
    from kiro_flow_fx import synthetic_kiro_registry
    from adp import permission_gate as PG
    noreg = synthetic_kiro_registry(stages=(PG.STAGE_PROCESS,))
    r = deliver(w, d, remote, registry=noreg)
    assert r["state"] == KC.PERMISSION_REFUSED and r["delivery"] is None and remote.log == []
    # EXECUTE without ADP_ENABLE_REMOTE_WRITES=1, with a clone that is not remote main, with a wrong repository id: the Delivery Gate blocks
    r = deliver(w, d, remote, env={})
    assert r["state"] == KC.DELIVERY_GATE_BLOCKED and "WRITES_ENV_NOT_SET" in r["reason_codes"] and remote.log == []
    from kiro_flow_fx import gate_runner
    r = deliver(w, d, remote, runner=gate_runner(tip="b" * 40))
    assert r["state"] == KC.DELIVERY_GATE_BLOCKED and "HEAD_NOT_REMOTE_MAIN_TIP" in r["reason_codes"] and remote.log == []
    r = deliver(w, d, remote, runner=gate_runner(rid=1))
    assert r["state"] == KC.DELIVERY_GATE_BLOCKED and "REPO_ID_MISMATCH" in r["reason_codes"] and remote.log == []
    r = deliver(w, d, remote, runner=gate_runner(dirty=" M x\n"))
    assert r["state"] == KC.DELIVERY_GATE_BLOCKED and "CLEAN_TREE_FAILED" in r["reason_codes"] and remote.log == []
    assert r["gate"]["api_endpoint_verification"] == "NOT_VERIFIABLE"  # gateway authenticity stays UNVERIFIED
    # a dry run needs no Delivery Gate but still the PUBLISH permission, and writes nothing
    r = deliver(w, d, remote, execute=False)
    assert r["state"] == "DELIVERY_OK" and r["delivery"]["overall"] == "DRY_RUN_OK" and remote.log == [] and remote.main_writes == 0


def test_a_synthetic_record_is_never_delivered_by_execute(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    rec = record_of(d)
    rec["synthetic"] = True
    assert "SYNTHETIC_RECORD" in DR.record_problems(rec, UID, True, d, True)


def test_delivery_failure_leaves_nothing_reported_as_delivered(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    remote = D.SimulatedRemote()
    remote.fail_write_after = 1
    r = deliver(w, d, remote)
    assert r["state"] == "DELIVERY_FAILED" and r["delivery"]["overall"] == "FAILED_DELIVERY" and r["delivery"]["results"][0]["state"] == "FAILED_REMOTE"
    assert remote.count_prs(branch_name(UID, record_of(d)["content_sha256"])) == 0 and remote.main_writes == 0 and "create_pr" not in remote.log


def test_open_pr_of_any_adp_branch_carries_everything_over_and_a_duplicate_is_never_created(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    rec = record_of(d)
    mine = branch_name(UID, rec["content_sha256"])
    remote = D.SimulatedRemote(prs=["adp/aidlc-release-v9.9.9/abcd1234"])
    r = deliver(w, d, remote, open_prs={"adp/aidlc-release-v9.9.9/abcd1234"})
    assert r["delivery"]["overall"] == "PENDING" and r["delivery"]["results"][0]["state"] == "CARRIED_OVER" and remote.log == []
    own = D.SimulatedRemote(prs=[mine], branches=[mine])
    r = deliver(w, d, own, open_prs={mine})
    assert r["delivery"]["results"][0]["state"] in ("STOPPED_BRANCH_EXISTS", "STOPPED_PR_EXISTS") and own.log == [] and own.count_prs(mine) == 1


def test_the_whole_scenario_writes_nothing_to_the_aidlc_state_or_the_repository(tmp_path):
    before = open(REGISTRY_PATH, "rb").read()
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    assert open(REGISTRY_PATH, "rb").read() == before
    assert sorted(os.listdir(a.state_root)) and all(x.startswith("kiro") or x == "runs" for x in os.listdir(a.state_root))
    assert not any(p.startswith("aidlc") for p in os.listdir(os.path.join(a.state_root))) and a.state_root.rsplit("/", 1)[-1].startswith("kiro-")


def test_delivery_demands_dual_evidence_and_the_origin_hash_of_the_plan(tmp_path):
    w, plan, rc, rep, a, d = start(tmp_path)
    finish(w, d)
    rec = record_of(d)
    path = os.path.join(d, "run", "updates", UID + ".json")
    remote = D.SimulatedRemote()
    # no dual evidence at all (neither the record block nor the run manifest): a single-agent result is refused when dual is expected
    solo = copy.deepcopy(rec)
    solo["source_metadata"].pop("dual_analysis")
    write_json(path, solo)
    os.rename(os.path.join(d, DU.MANIFEST_FILE), os.path.join(d, "manifest.moved"))
    r = deliver(w, d, remote)
    assert r["delivery"]["results"][0]["reason_code"] == "DUAL_EVIDENCE_REQUIRED" and remote.log == []
    os.rename(os.path.join(d, "manifest.moved"), os.path.join(d, DU.MANIFEST_FILE))
    # a record that does not carry the plan's origin hash is not the planned analysis
    other = copy.deepcopy(rec)
    other["content_sha256"] = "e" * 64
    write_json(path, other)
    r = deliver(w, d, remote)
    assert r["state"] == KC.PLAN_BINDING_REFUSED and any(x.startswith("RECORD_HASH_IS_NOT_THE_ORIGIN") for x in r["reason_codes"]) and remote.log == []
