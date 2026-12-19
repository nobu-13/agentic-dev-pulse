"""WP8-A final, Track D: prompt generation and the origin hash, through the production Kiro path (adp.kiro_pipeline, adp.kiro_cli, adp.run_state, adp.dual,
adp.delivery_run). Synthetic Agent invocation and remotes only (tests/adp/kiro_flow_fx.py).

Two values are kept apart:
* kiro_origin_content_sha256 (and the record's content_sha256): the hash derived from the source. It names the record, the branch and the data path.
* the re-analysis target id sha256(["kiro-reanalysis", content, generation]): only the run-state key and the decision's target of an analysis made under a
  newer prompt generation. It never replaces the origin hash.
No ledger, receipt or trust anchor is added by these tests or by the code they cover.
"""
import hashlib
import os

import pytest
from adp import delivery as D
from adp import dual as DU
from adp import kiro_cli as KC
from adp import kiro_dryrun as KD
from adp import kiro_pipeline as KP
from adp import run_state as RS
from adp.util import branch_name, read_json, write_json
from adp_helpers import NOW
from kiro_flow_fx import World, build_manifest, deliver, dual_flow, ingest, kiro_run, persist, run_agents, run_integration, uid_of
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

UID = uid_of("1.1.0")


def gen(monkeypatch, g):
    monkeypatch.setattr(KP, "current_generation", lambda: g)


def tree(root):
    out = {}
    for dp, _d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def runs_root(a):
    return os.path.join(a.state_root, "runs")


def first(tmp_path, monkeypatch, g="gen-1", name="r1", mode="EXECUTE", **kw):
    gen(monkeypatch, g)
    w = World(tmp_path, versions=("1.1.0",), **kw)
    plan = w.plan()
    rc, rep, a = kiro_run(tmp_path, w, plan, mode=mode, name=name)
    assert rc == 0 and rep["analyses"] == [UID], rep
    return w, plan, rep, a, os.path.join(a.out, "analyze")


def analyse(w, a, d, upto="ingest"):
    """Agents, Integration, (ingest), manifest and run-state-persist: the Scheduled Task steps 8 to 12 and the persist of each stage.
    upto "agents" stops after Agent A and B (stored stage AGENTS_DONE, the Integration is still to run); "integration" stops before the ingest."""
    outs = run_agents(d)
    if upto != "agents":
        run_integration(d, outs)
    if upto == "ingest":
        s = ingest(w, d)
        assert s["accepted"] == [UID], s
    mdir, man = build_manifest(w, d, UID, bind=upto != "agents")
    assert persist(a, d, UID, mdir) == 0
    return man


def item(dec, uid=UID):
    return next(i for i in dec["items"] if i["update_id"] == uid)


def origin_of(plan):
    return next(c["content_sha256"] for c in plan["candidates"] if c["update_id"] == UID)


# ------------------------------------------------------------------------------------------------ same source, content and generation

def test_same_source_content_and_generation_give_the_same_target_and_no_stale_stop(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    (tmp_path / "again").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "again", w, plan, mode="EXECUTE", state_root=a.state_root)
    assert rc == 0 and rep2["stops"] == [] and rep2["findings"] == []
    s1, s2 = (read_json(os.path.join(x.out, "analyze", "kiro-target", UID + ".json")) for x in (a, a2))
    assert s1 == s2 and s1["origin_content_sha256"] == s1["target_sha256"] == origin_of(plan)


# ------------------------------------------------------------------------------------------------ generation change, stale and unrecorded analyses

def test_a_new_prompt_generation_never_reuses_or_delivers_the_old_analysis_and_protects_its_artifacts(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    old_tree = tree(runs_root(a))
    old_state = RS.read_state(RS.item_dir(runs_root(a), "kiro", UID, origin_of(plan)))[0]
    assert old_state["stage"] == "INGESTED"
    # the same candidate under the old generation would be DELIVER_ONLY; under the new generation it is analysed again, in a new directory
    gen(monkeypatch, "gen-2")
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    assert rep2["delivery"] == [] and rep2["analyses"] == [UID] and [x["code"] for x in rep2["stops"]] == [KP.STALE]
    stop = rep2["stops"][0]
    assert stop["recorded_generation"] == "gen-1" and stop["current_generation"] == "gen-2" and stop["old_content_sha256"] == origin_of(plan)
    target = KP.target_hash(origin_of(plan), "gen-2")
    assert stop["proposed_target_sha256"] == target != origin_of(plan)
    dec = read_json(os.path.join(a2.out, "kiro-run-decision.json"))
    assert (item(dec)["action"], item(dec)["candidate_content_sha256"]) == ("ANALYZE", target)
    assert tree(runs_root(a)) == old_tree  # the old artifacts are untouched
    # the old run directory is never deliverable under the new plan or the new generation
    remote = D.SimulatedRemote()
    new_plan = read_json(os.path.join(a2.out, "kiro-plan.json"))
    r = deliver(w, d, remote, kiro_plan=new_plan)
    assert r["state"] == KC.PLAN_BINDING_REFUSED and any(x.startswith("ANALYSIS_NOT_FOR_THIS_PLAN") for x in r["reason_codes"]) and remote.log == []
    old_plan = read_json(os.path.join(a.out, "kiro-plan.json"))
    r = deliver(w, d, remote, kiro_plan=old_plan)
    assert r["state"] == KC.PLAN_BINDING_REFUSED and any(x.startswith("ANALYSIS_PROMPT_GENERATION_STALE") for x in r["reason_codes"]) and remote.log == []
    assert remote.main_writes == 0


def test_a_stored_analysis_without_a_generation_record_is_never_read_as_current(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch, mode="DRY_RUN")  # DRY_RUN writes no Kiro run state, so no generation is recorded
    analyse(w, a, d)
    assert not os.path.exists(os.path.join(a.state_root, "kiro-run-state.json"))
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, state_root=a.state_root)
    assert rep2["delivery"] == [] and rep2["analyses"] == [UID]
    assert rep2["stops"][0]["code"] == KP.STALE and rep2["stops"][0]["recorded_generation"] == KD.PROMPT_GENERATION_UNRECORDED


# ------------------------------------------------------------------------------------------------ resume

def test_resume_in_the_same_generation_restores_the_stored_run_and_delivers_after_ingest(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d, upto="agents")  # state stage AGENTS_DONE: Agent A and Agent B are stored, the Integration is still to run
    (tmp_path / "resume").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "resume", w, plan, mode="EXECUTE", state_root=a.state_root)
    assert rc == 0 and rep2["stops"] == [] and rep2["prepared"] == {"analyze": [], "resume": [UID]} and rep2["analyses"] == [UID]
    dec = read_json(os.path.join(a2.out, "kiro-run-decision.json"))
    assert item(dec)["action"] == "RESUME" and item(dec)["next_actions"] == ["INTEGRATION"] and item(dec)["needs_ai"] is True
    rd = os.path.join(a2.out, "resume", UID)
    man = DU.load_manifest(rd)
    assert man["runs"]["A"]["status"] == man["runs"]["B"]["status"] == "COMPLETED" and man["runs"]["INTEGRATION"]["status"] == "PLANNED"
    for role in ("A", "B"):  # registered from the stored outputs: no model was called
        assert os.path.isfile(os.path.join(rd, DU.ROLE_DIR[role], UID + ".json"))
    assert not os.path.exists(os.path.join(rd, DU.ROLE_DIR["INTEGRATION"], UID + ".json"))
    outs = {UID: (read_json(os.path.join(rd, DU.ROLE_DIR["A"], UID + ".json")), read_json(os.path.join(rd, DU.ROLE_DIR["B"], UID + ".json")))}
    run_integration(rd, outs)  # only the role named in next_actions runs (synthetic invocation)
    s = ingest(w, rd)
    assert s["accepted"] == [UID] and s["gate_verdict"] == "REVIEW"
    stored = read_json(os.path.join(RS.item_dir(runs_root(a2), "kiro", UID, origin_of(plan)), RS.ARTIFACTS["manifest"]))
    mdir, _ = build_manifest(w, rd, UID, base=stored)
    assert persist(a2, rd, UID, mdir) == 0
    remote = D.SimulatedRemote()
    r = deliver(w, rd, remote, state_dir=runs_root(a2))
    assert r["state"] == "DELIVERY_OK" and r["delivery"]["overall"] == "DELIVERED" and remote.count_prs(r["delivery"]["results"][0]["branch"]) == 1


def test_resume_across_a_generation_change_replans_instead_of_resuming_and_never_delivers_the_old_run(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d, upto="agents")
    before = tree(runs_root(a))
    gen(monkeypatch, "gen-2")
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    f = rep2["findings"][0]
    assert f["code"] == "RESUME_PROMPT_GENERATION_MISMATCH" and f["action"] == "REPLANNED_UNDER_CURRENT_GENERATION" and f["replanned_ids"] == [UID]
    assert f["recorded_generation"] == "gen-1" and f["current_generation"] == "gen-2"
    dec = read_json(os.path.join(a2.out, "kiro-run-decision.json"))
    assert item(dec)["action"] == "ANALYZE" and rep2["prepared"] == {"analyze": [UID], "resume": []} and not os.path.exists(os.path.join(a2.out, "resume"))
    assert rep2["delivery"] == [] and tree(runs_root(a)) == before
    # the old generation's INTEGRATION_DONE state is not a restore source for the new target
    assert not os.path.exists(RS.item_dir(runs_root(a), "kiro", UID, KP.target_hash(origin_of(plan), "gen-2")))


def test_a_run_state_that_is_unrestorable_stops_safely(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d, upto="agents")
    sdir = RS.item_dir(runs_root(a), "kiro", UID, origin_of(plan))
    open(os.path.join(sdir, RS.ARTIFACTS["agent_a"]), "ab").write(b" ")  # a stored output changed after it was persisted
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    assert rc == 1 and rep2["analyses"] == [] and rep2["outcome"] == "STOPPED"  # run_state.decide stops on the corrupt state before anything is restored
    assert not os.path.exists(os.path.join(a2.out, "resume"))


# ------------------------------------------------------------------------------------------------ re-analysis end to end

def test_a_new_analysis_target_is_analysed_ingested_persisted_and_delivered_with_the_origin_hash(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    origin = origin_of(plan)
    gen(monkeypatch, "gen-2")
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    d2 = os.path.join(a2.out, "analyze")
    target = KP.target_hash(origin, "gen-2")
    side = read_json(os.path.join(d2, "kiro-target", UID + ".json"))
    assert side["origin_content_sha256"] == origin and side["target_sha256"] == target and side["prompt_generation"] == "gen-2"
    bundle = read_json(os.path.join(d2, "analysis-input", UID + ".json"))
    assert bundle["candidate"]["content_sha256"] == origin  # the shared bundle keeps the source hash: the target never replaces it
    man = analyse(w, a2, d2)
    # origin hash and Reproducible Input Manifest agree: the manifest reproduces the origin-hash bundle
    assert man["analysis_target"]["release_metadata"]["content_sha256"] == origin and man["analysis_target"]["release_metadata"]["content_sha256"] != target
    rec = read_json(os.path.join(d2, "run", "updates", UID + ".json"))
    assert rec["content_sha256"] == origin and rec["content_sha256"] != target
    assert RS.read_state(RS.item_dir(runs_root(a2), "kiro", UID, target))[0]["stage"] == "INGESTED"
    assert RS.read_state(RS.item_dir(runs_root(a2), "kiro", UID, origin))[0]["stage"] == "INGESTED"  # the older generation's state is still there, untouched
    remote = D.SimulatedRemote()
    r = deliver(w, d2, remote, state_dir=runs_root(a2))
    assert r["state"] == "DELIVERY_OK", r
    branch = r["delivery"]["results"][0]["branch"]
    assert branch == branch_name(UID, origin) and branch != branch_name(UID, target)  # delivery uses the origin hash
    paths = sorted(remote.branches[branch])
    assert "data/updates/%s/%s/data.json" % (UID, origin[:8]) in paths
    assert any(p.startswith("evidence/runs/kiro/%s/%s/" % (UID, target[:8])) for p in paths)  # the evidence is the NEW analysis (target key)
    assert not any(p.startswith("evidence/runs/kiro/%s/%s/" % (UID, origin[:8])) for p in paths)  # the old generation's evidence is not attached
    # without the plan binding the run state of the OLD generation would be attached to the new record: the contract refuses a missing or foreign plan
    with pytest.raises(TypeError):
        KC.deliver(d2, w.reg, NOW, D.SimulatedRemote(), loader=w.loader)
    # duplicate detection after a re-analysis: the open PR of the origin branch and a published record both remove the candidate from the next plan
    again = w.plan(open_prs={branch}, name="plan-open")
    assert next(c for c in again["candidates"] if c["update_id"] == UID)["decision"] != "NEW"
    (tmp_path / "o").mkdir()
    rc, rep3, a3 = kiro_run(tmp_path / "o", w, again, open_prs=[branch], state_root=a.state_root)
    assert rc == 0 and rep3["analyses"] == [] and rep3["delivery"] == [] and rep3["report"]["OUTCOME"] == "NO_UPDATES"
    pub = w.plan(published={UID: {"content_sha256": origin, "canonical_key": rec["canonical_key"]}}, name="plan-published")
    assert next(c for c in pub["candidates"] if c["update_id"] == UID)["decision"] == "UNCHANGED"
    (tmp_path / "p").mkdir()
    rc, rep4, a4 = kiro_run(tmp_path / "p", w, pub, state_root=a.state_root)
    assert UID not in rep4["analyses"] and rep4["delivery"] == []


def test_an_old_approval_is_never_carried_into_a_new_analysis(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    old = read_json(os.path.join(d, "run", "updates", UID + ".json"))
    gen(monkeypatch, "gen-2")
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    d2 = os.path.join(a2.out, "analyze")
    dual_flow(d2)
    assert ingest(w, d2)["accepted"] == [UID]
    new_path = os.path.join(d2, "run", "updates", UID + ".json")
    rec = read_json(new_path)
    assert "human_review" not in rec and rec["review_status"] == "REVIEW_REQUIRED"
    rec["human_review"] = {"decision": "APPROVED", "of": old["content_sha256"]}  # an approval copied from the old generation
    write_json(new_path, rec)
    mdir, _ = build_manifest(w, d2, UID)
    assert persist(a2, d2, UID, mdir) != 0  # run-state-persist refuses a record that carries an approval
    remote = D.SimulatedRemote()
    r = deliver(w, d2, remote)
    assert r["delivery"]["results"][0]["state"] == "REFUSED_RECORD" and remote.log == []


def test_a_sidecar_with_another_generation_or_target_is_refused_by_run_targets_verify(tmp_path, monkeypatch, capsys):
    from adp import cli
    from kiro_flow_fx import DEFN
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    ns = type("N", (), dict(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"), scheduled_definition=DEFN,
                            analyze_dir=d, resume_root=None))()
    assert cli._run_targets_verify(ns) == 0
    p = os.path.join(d, "kiro-target", UID + ".json")
    keep = read_json(p)
    for field, value, text in (("target_sha256", "0" * 64, "answers another target"), ("origin_content_sha256", "1" * 64, "origin hash"),
                               ("input_bundle_sha256", "2" * 64, "changed after its sidecar")):
        write_json(p, dict(keep, **{field: value}))
        assert cli._run_targets_verify(ns) == 1 and text in capsys.readouterr().err
    gen(monkeypatch, "gen-9")
    write_json(p, dict(keep, prompt_generation="gen-1", target_sha256=KP.target_hash(origin_of(plan), "gen-1")))  # a target of another generation
    assert cli._run_targets_verify(ns) == 1


# ------------------------------------------------------------------------------------------------ no bulk regeneration

def test_a_generation_change_never_regenerates_the_published_articles_in_bulk(tmp_path, monkeypatch):
    gen(monkeypatch, "gen-2")
    h = lambda i: hashlib.sha256(("c%d" % i).encode()).hexdigest()  # noqa: E731
    published = [{"update_id": "kiro-release-v1.%d.0" % i, "content_sha256": h(i), "decision": "UNCHANGED",
                  "dedupe": {"published": True, "open_pr": None, "orphan_branch": None}} for i in range(34)]
    new = [{"update_id": "kiro-release-v2.%d.0" % i, "content_sha256": h(100 + i), "decision": "NEW",
            "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}} for i in range(40)]
    root = str(tmp_path / "kiro-state")
    only_pub = KP.prepare_run({"package": "kiro", "outcome": "UPDATES", "candidates": published}, root, NOW)
    assert only_pub["analyses"] == [] and only_pub["delivery"] == [] and only_pub["stops"] == []
    both = KP.prepare_run({"package": "kiro", "outcome": "UPDATES", "candidates": published + new}, root, NOW)
    assert len(both["analyses"]) <= KP.MAX_ANALYSES == 3 and set(both["analyses"]) <= {c["update_id"] for c in new} and len(both["delivery"]) <= KP.MAX_DELIVERIES
    assert not set(both["analyses"]) & {c["update_id"] for c in published}


def test_no_ledger_receipt_or_trust_anchor_is_added_by_the_generation_path(tmp_path, monkeypatch):
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    names = {f for _dp, _d, fs in os.walk(a.state_root) for f in fs}
    assert not {n for n in names if any(k in n.lower() for k in ("ledger", "receipt", "anchor", "approval"))}
    assert set(os.listdir(a.state_root)) <= {"runs", "kiro-run-state.json"}


def test_the_reanalysis_target_id_is_sha256_of_the_documented_list_and_depends_on_content_and_generation():
    import json
    for content, g in (("a" * 64, "gen-1"), ("b" * 64, "gen-2")):
        want = hashlib.sha256(json.dumps(["kiro-reanalysis", content, g], separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()
        assert KP.target_hash(content, g) == want != content
    assert KP.target_hash("a" * 64, "gen-1") != KP.target_hash("a" * 64, "gen-2") != KP.target_hash("b" * 64, "gen-2")


def test_a_bundle_with_another_candidate_hash_or_a_sidecar_of_another_generation_is_refused_even_when_the_rest_matches(tmp_path, monkeypatch, capsys):
    from adp import agentic as AG
    from adp import cli
    from kiro_flow_fx import DEFN
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d)
    gen(monkeypatch, "gen-2")
    (tmp_path / "n").mkdir()
    rc, rep2, a2 = kiro_run(tmp_path / "n", w, plan, mode="EXECUTE", state_root=a.state_root)
    d2 = os.path.join(a2.out, "analyze")
    ns = type("N", (), dict(decision=os.path.join(a2.out, "kiro-run-decision.json"), plan=os.path.join(a2.out, "kiro-plan.json"), scheduled_definition=DEFN,
                            analyze_dir=d2, resume_root=None))()
    assert cli._run_targets_verify(ns) == 0
    side_p, bund_p = os.path.join(d2, "kiro-target", UID + ".json"), os.path.join(d2, "analysis-input", UID + ".json")
    side, bundle = read_json(side_p), read_json(bund_p)
    # the sidecar names another generation but the same target: the target is then not bound to the current generation
    write_json(side_p, dict(side, prompt_generation="gen-1"))
    assert cli._run_targets_verify(ns) == 1 and "not bound to its origin hash and the current prompt generation" in capsys.readouterr().err
    write_json(side_p, side)
    # the bundle carries another candidate hash and the sidecar is re-sealed over it: the candidate hash is no longer the origin hash
    other = dict(bundle, candidate=dict(bundle["candidate"], content_sha256="f" * 64))
    write_json(bund_p, other)
    write_json(side_p, dict(side, input_bundle_sha256=AG.input_sha256(other)))
    assert cli._run_targets_verify(ns) == 1 and "candidate hash is not the origin hash" in capsys.readouterr().err


def test_kiro_run_stops_when_run_targets_verify_fails(tmp_path, monkeypatch):
    gen(monkeypatch, "gen-1")
    w = World(tmp_path, versions=("1.1.0",))
    rc, rep, a = kiro_run(tmp_path, w, w.plan(), verify=lambda ns: 1)
    assert rc == 1 and "TARGETS_VERIFY_FAILED" in rep["stop_codes"] and rep["analyses"] == [] and rep["prepared"]["analyze"] == [UID] and rep["report"]["OUTCOME"] == "FAILED (FAILED_VALIDATION)"


def test_a_resume_at_a_later_time_rebuilds_the_bundle_from_the_stored_manifest(tmp_path, monkeypatch):
    import datetime
    w, plan, rep, a, d = first(tmp_path, monkeypatch)
    analyse(w, a, d, upto="agents")
    stored = read_json(os.path.join(RS.item_dir(runs_root(a), "kiro", UID, origin_of(plan)), RS.ARTIFACTS["manifest"]))
    (tmp_path / "later").mkdir()
    later = NOW + datetime.timedelta(days=1)
    rc, rep2, a2 = kiro_run(tmp_path / "later", w, plan, mode="EXECUTE", state_root=a.state_root, now=later)
    assert rc == 0 and rep2["prepared"]["resume"] == [UID], rep2["stop_codes"]
    from adp import agentic as AG
    bundle = read_json(os.path.join(a2.out, "resume", UID, "analysis-input", UID + ".json"))
    assert AG.input_sha256(bundle) == stored["input_bundle_sha256"]  # the stored manifest, not the new fetch time, fixes the bundle
