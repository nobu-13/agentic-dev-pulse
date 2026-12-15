"""OPS-004.4 reproduction: the targets analyzed by a scheduled run must be exactly the targets run-state-decide approved
(Major-001), and ANALYZE plus RESUME together never exceed the session cap (Major-002). Synthetic data and fake clients only."""
import json
import os
import shutil
from pathlib import Path

import pytest

from adp import adapters as A
from adp import cli
from adp import run_state as RS
from adp import pipeline as PL
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, jresp, releases_resp, tags_resp
from test_adp_ops041_residual import _defn
from test_adp_run_state import run  # noqa: F401 (fixture)
from test_adp_session_cap import CFG, CHANGELOG, FILE, QUALITY, REL, TAGS, _inputs, _reg, wired  # noqa: F401 (wired is a fixture)


def _ad(tags, stable=(), pre=(), changelog=CHANGELOG, edited=()):
    rel = [(v, False, False) for v in stable] + [(v, True, False) for v in pre]
    rr = releases_resp(*rel)
    if edited:  # the release metadata of these versions changed upstream, so their content hash changes
        rr = jresp([dict(r, published_at="2026-12-02T00:00:00Z") if r["tag_name"] in edited else r for r in json.loads(rr.body)])
    client = FakeClient({TAGS: tags_resp(*tags), REL: rr, FILE: file_resp("CHANGELOG.md", changelog)})
    return {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}


def _remote(monkeypatch, adapters):
    monkeypatch.setattr(cli.PL, "github_adapters", lambda *a, **k: adapters)


def _plan_decide(tmp_path, monkeypatch, adapters, published=None, state="state"):
    """plan -> run-state-decide under the scheduled definition. Returns (definition path, plan path, decision path, decision)."""
    _remote(monkeypatch, adapters)
    if published is not None:
        monkeypatch.setattr(cli.PL, "load_published", lambda d: published)
    d = _defn(tmp_path)
    plan_dir, dec = str(tmp_path / "plan"), str(tmp_path / "decision.json")
    assert cli.main(["plan", "--package", "syn", "--out", plan_dir, "--scheduled-definition", d]) == 0
    plan = os.path.join(plan_dir, "plan.json")
    assert cli.main(["run-state-decide", "--plan", plan, "--state-root", str(tmp_path / state), "--scheduled-definition", d, "--out", dec]) == 0
    return d, plan, dec, read_json(dec)


def _tamper(tmp_path, decision, fn, name="tampered.json"):
    x = json.loads(json.dumps(decision))
    fn(x)
    p = str(tmp_path / name)
    Path(p).write_text(json.dumps(x), encoding="utf-8")
    return p


def _prepare(tmp_path, d, dec, *extra, out="prep"):
    return cli.main(["analyze-prepare", "--package", "syn", "--out", str(tmp_path / out), "--scheduled-definition", d,
                     "--run-decision", dec] + list(extra))


def _verify(tmp_path, d, plan, dec, out="prep", resume=None):
    argv = ["run-targets-verify", "--decision", dec, "--plan", plan, "--scheduled-definition", d, "--analyze-dir", str(tmp_path / out)]
    return cli.main(argv + (["--resume-root", resume] if resume else []))


def _scheduled_run(tmp_path, monkeypatch, adapters, after_plan=None, published=None):
    """plan -> run-state-decide -> analyze-prepare --run-decision -> run-targets-verify, all under the scheduled definition.
    Returns (approved ANALYZE ids, ids actually prepared for analysis)."""
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, adapters, published)
    if after_plan:
        after_plan()
    assert _prepare(tmp_path, d, dec) == 0
    assert _verify(tmp_path, d, plan, dec) == 0
    return sorted(decision["analyze_or_resume"]), sorted(f[:-5] for f in _inputs(str(tmp_path / "prep")))


V = ("v1.6.0", "v1.5.0", "v1.4.0", "v1.3.0")


def test_three_stable_selected_equals_approved(tmp_path, wired, monkeypatch):
    approved, selected = _scheduled_run(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    assert len(approved) == 3 and selected == approved


def test_two_stable_plus_one_tag_selected_equals_approved(tmp_path, wired, monkeypatch):
    approved, selected = _scheduled_run(tmp_path, monkeypatch, _ad(V, stable=V[:2]))
    assert approved == ["syn-release-v1.5.0", "syn-release-v1.6.0", "syn-tag-v1.3.0"]
    assert selected == approved


def test_zero_stable_only_tags_selected_equals_approved(tmp_path, wired, monkeypatch):
    approved, selected = _scheduled_run(tmp_path, monkeypatch, _ad(V[:3]))
    assert len(approved) > 0
    assert selected == approved


def test_prerelease_and_tag_mix_selected_equals_approved(tmp_path, wired, monkeypatch):
    approved, selected = _scheduled_run(tmp_path, monkeypatch, _ad(V, stable=V[:1], pre=V[1:2]))
    assert len(approved) > 0
    assert selected == approved


def _mixed_published(monkeypatch, ads, tmp_path):
    _remote(monkeypatch, ads)
    probe = str(tmp_path / "probe")
    PL.plan_only(_reg(), CFG, ads, NOW, probe, synthetic=True)
    key = next(c["canonical_key"] for c in read_json(os.path.join(probe, "plan.json"))["candidates"] if c["update_id"] == "syn-release-v1.5.0")
    return {"syn-release-v1.5.0": {"content_sha256": "0" * 64, "canonical_key": key}}


def test_new_and_content_update_mixed_selected_equals_approved(tmp_path, wired, monkeypatch):
    ads = _ad(V, stable=V[:2])
    approved, selected = _scheduled_run(tmp_path, monkeypatch, ads, published=_mixed_published(monkeypatch, ads, tmp_path))
    plan = read_json(str(tmp_path / "plan" / "plan.json"))
    assert {c["decision"] for c in plan["candidates"]} >= {"NEW", "CONTENT_UPDATE"}
    assert selected == approved


def test_newer_stable_release_after_the_plan_does_not_displace_the_approved_ids(tmp_path, wired, monkeypatch):
    def newer():
        _remote(monkeypatch, _ad(("v1.7.0",) + V[:3], stable=("v1.7.0",) + V[:3]))
    approved, selected = _scheduled_run(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]), after_plan=newer)
    assert selected == approved and "syn-release-v1.7.0" not in selected


def test_candidate_content_changed_after_decide_exits_2_and_writes_no_bundle(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    _remote(monkeypatch, _ad(V[:3], stable=V[:3], edited=("v1.5.0",)))
    assert _prepare(tmp_path, d, dec) == 2
    assert not os.path.exists(str(tmp_path / "prep" / "analysis-input")) and not os.path.exists(str(tmp_path / "prep" / "plan.json"))


def test_decision_hash_differing_from_the_candidate_exits_2_and_writes_no_bundle(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    bad_path = _tamper(tmp_path, decision, lambda x: [i.update(candidate_content_sha256="1" * 64) for i in x["items"] if i["update_id"] == "syn-release-v1.5.0"])
    assert _prepare(tmp_path, d, bad_path) == 2
    assert not os.path.exists(str(tmp_path / "prep" / "analysis-input")) and not os.path.exists(str(tmp_path / "prep" / "plan.json"))


def test_candidate_vanished_after_decide_exits_2_without_substitute(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    _remote(monkeypatch, _ad(V[1:3], stable=V[1:3]))  # v1.6.0 is gone
    assert _prepare(tmp_path, d, dec) == 2
    assert _inputs(str(tmp_path / "prep")) == [] and not os.path.exists(str(tmp_path / "prep" / "analysis-input"))


def _ids(v):
    return ["syn-release-" + x for x in v]


def _tampered_decision(decision, kind):
    x = json.loads(json.dumps(decision))
    items = x["items"]
    ai = [i for i in items if i["needs_ai"]]
    if kind == "extra_id":
        x["analyze_or_resume"].append("syn-release-v1.3.0")
    elif kind == "duplicate_id":
        x["analyze_or_resume"].append(x["analyze_or_resume"][0])
    elif kind == "duplicate_item":
        items.append(dict(ai[0]))
    elif kind == "cap_raised":
        x["effective_session_cap"] = 5
    elif kind == "package_swapped":
        x["package"] = "kiro"
    elif kind == "outcome_changed":
        x["outcome"] = "NO_AI_ANALYSIS"
    elif kind == "analyze_and_resume_overlap":
        items.append(dict(ai[0], action="RESUME"))
    elif kind == "over_cap_list":
        extra = dict(ai[0], update_id="syn-release-v0.9.0")
        items.append(extra)
        x["analyze_or_resume"].append(extra["update_id"])
        items.append(dict(ai[0], update_id="syn-release-v0.8.0"))
        x["analyze_or_resume"].append("syn-release-v0.8.0")
    elif kind == "bad_hash":
        ai[0]["candidate_content_sha256"] = "zz"
    elif kind == "schema":
        x["schema_version"] = "adp-run-decision/v0"
    elif kind == "no_plan_hash":
        x.pop("plan_sha256")
    return x


TAMPER = ["extra_id", "duplicate_id", "duplicate_item", "cap_raised", "package_swapped", "outcome_changed", "analyze_and_resume_overlap",
          "over_cap_list", "bad_hash", "schema", "no_plan_hash"]


@pytest.mark.parametrize("kind", TAMPER)
def test_tampered_decision_is_rejected_by_validate_prepare_and_verify(tmp_path, wired, monkeypatch, kind):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    with pytest.raises(RS.RunStateError) as ei:
        RS.validate_decision(_tampered_decision(decision, kind), "syn", 3)
    assert ei.value.code == "DECISION_INVALID"
    bad = str(tmp_path / "bad.json")
    Path(bad).write_text(json.dumps(_tampered_decision(decision, kind)), encoding="utf-8")
    assert _prepare(tmp_path, d, bad, out="x") == 2
    assert not os.path.exists(str(tmp_path / "x" / "analysis-input"))
    assert _verify(tmp_path, d, plan, bad) == 2


def test_decision_id_that_is_not_in_the_plan_prepares_nothing(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    x = json.loads(json.dumps(decision))
    for i in x["items"]:
        if i["needs_ai"]:
            i["update_id"] = "syn-release-v9.9.9"
            break
    x["analyze_or_resume"] = [i["update_id"] for i in x["items"] if i["needs_ai"]]
    bad = str(tmp_path / "bad.json")
    Path(bad).write_text(json.dumps(x), encoding="utf-8")
    assert _prepare(tmp_path, d, bad) == 2
    assert not os.path.exists(str(tmp_path / "prep" / "analysis-input"))
    assert _verify(tmp_path, d, plan, bad) == 1


# ---------------------------------------------------------------- the scheduled entry points refuse reselection

def test_scheduled_analyze_prepare_requires_a_decision_and_refuses_latest_stable(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    out = str(tmp_path / "o")
    base = ["analyze-prepare", "--package", "syn", "--out", out]
    assert cli.main(base + ["--scheduled-definition", d]) == 2
    assert cli.main(base + ["--scheduled-definition", d, "--latest-stable", "3"]) == 2
    assert cli.main(base + ["--scheduled-definition", d, "--run-decision", dec, "--latest-stable", "3"]) == 2
    assert cli.main(base + ["--run-decision", dec]) == 2
    assert not os.path.exists(os.path.join(out, "analysis-input"))


def test_repeated_analyze_prepare_calls_cannot_widen_the_set(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V, stable=V[:2]))
    approved = set(decision["analyze_or_resume"])
    outside = [u for u in _ids(V) if u not in approved]
    assert outside
    for n, uid in enumerate(outside):
        assert _prepare(tmp_path, d, dec, "--select", uid, out="w%d" % n) == 2
        assert not os.path.exists(str(tmp_path / ("w%d" % n) / "analysis-input"))
    assert _prepare(tmp_path, d, dec, "--select", sorted(approved)[0], out="one") == 0
    assert _inputs(str(tmp_path / "one")) == [sorted(approved)[0] + ".json"]


# ---------------------------------------------------------------- run-targets-verify

def _ok_run(tmp_path, monkeypatch, adapters=None):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, adapters or _ad(V[:3], stable=V[:3]))
    assert _prepare(tmp_path, d, dec) == 0 and _verify(tmp_path, d, plan, dec) == 0
    return d, plan, dec, decision


def test_verify_fails_for_an_extra_or_a_missing_bundle(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _ok_run(tmp_path, monkeypatch)
    adir = tmp_path / "prep" / "analysis-input"
    first = sorted(os.listdir(adir))[0]
    saved = (adir / first).read_bytes()
    (adir / first).unlink()
    assert _verify(tmp_path, d, plan, dec) == 1
    (adir / first).write_bytes(saved)
    assert _verify(tmp_path, d, plan, dec) == 0
    (adir / "syn-release-v1.3.0.json").write_bytes(saved)
    assert _verify(tmp_path, d, plan, dec) == 1


def test_verify_fails_for_a_bundle_with_another_hash_or_another_id(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _ok_run(tmp_path, monkeypatch)
    path = tmp_path / "prep" / "analysis-input" / "syn-release-v1.5.0.json"
    good = path.read_text(encoding="utf-8")
    b = json.loads(good)
    b["candidate"]["content_sha256"] = "2" * 64
    path.write_text(json.dumps(b), encoding="utf-8")
    assert _verify(tmp_path, d, plan, dec) == 1
    b = json.loads(good)
    b["update_id"] = "syn-release-v1.6.0"
    path.write_text(json.dumps(b), encoding="utf-8")
    assert _verify(tmp_path, d, plan, dec) == 1


def test_verify_fails_for_a_decision_of_another_plan(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _ok_run(tmp_path, monkeypatch)
    other = json.loads(Path(plan).read_text(encoding="utf-8"))
    other["generated_note"] = "another plan"
    p2 = str(tmp_path / "plan2.json")
    Path(p2).write_text(json.dumps(other), encoding="utf-8")
    assert _verify(tmp_path, d, p2, dec) == 1


def test_verify_exit_2_for_unreadable_inputs_and_wrong_definition(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _ok_run(tmp_path, monkeypatch)
    assert _verify(tmp_path, d, plan, str(tmp_path / "missing.json")) == 2
    assert _verify(tmp_path, str(tmp_path / "missing-def.json"), plan, dec) == 2
    assert _verify(tmp_path, _defn(tmp_path, cap=2, name="two.json"), plan, dec) == 2  # the decision was approved for cap 3
    assert _verify(tmp_path, d, str(tmp_path / "missing-plan.json"), dec) == 2


# ---------------------------------------------------------------- RESUME items

def _resume_run(tmp_path, monkeypatch, resume_ids):
    _resume(monkeypatch, resume_ids)
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    acts = {i["update_id"]: i["action"] for i in decision["items"] if i["needs_ai"]}
    assert sorted(u for u, a in acts.items() if a == "RESUME") == sorted(resume_ids)
    return d, plan, dec, decision


def test_analyze_and_resume_targets_are_prepared_and_verified_together(tmp_path, wired, monkeypatch):
    rid = "syn-release-v1.4.0"
    d, plan, dec, decision = _resume_run(tmp_path, monkeypatch, [rid])
    assert _prepare(tmp_path, d, dec) == 0
    assert sorted(f[:-5] for f in _inputs(str(tmp_path / "prep"))) == ["syn-release-v1.5.0", "syn-release-v1.6.0"]  # RESUME ids need --select
    assert _verify(tmp_path, d, plan, dec) == 1  # the RESUME directory is still missing
    resume = str(tmp_path / "resume")
    assert _prepare(tmp_path, d, dec, "--select", rid, out="resume/" + rid) == 0
    assert _verify(tmp_path, d, plan, dec, resume=resume) == 0
    # a RESUME bundle for an id that was not approved
    assert _prepare(tmp_path, d, dec, "--select", "syn-release-v1.3.0", out="resume/syn-release-v1.3.0") == 2
    os.makedirs(os.path.join(resume, "syn-release-v1.3.0", "analysis-input"))
    Path(resume, "syn-release-v1.3.0", "analysis-input", "syn-release-v1.3.0.json").write_text("{}", encoding="utf-8")
    assert _verify(tmp_path, d, plan, dec, resume=resume) == 1
    # a RESUME bundle with another content hash
    shutil.rmtree(os.path.join(resume, "syn-release-v1.3.0"))
    bp = Path(resume, rid, "analysis-input", rid + ".json")
    b = json.loads(bp.read_text(encoding="utf-8"))
    b["candidate"]["content_sha256"] = "3" * 64
    bp.write_text(json.dumps(b), encoding="utf-8")
    assert _verify(tmp_path, d, plan, dec, resume=resume) == 1


def test_a_decision_with_only_resume_items_needs_select(tmp_path, wired, monkeypatch):
    ids = _ids(V[:3])
    d, plan, dec, decision = _resume_run(tmp_path, monkeypatch, ids)
    assert _prepare(tmp_path, d, dec) == 2  # no ANALYZE id and no --select
    assert _prepare(tmp_path, d, dec, "--select", ids[0], out="r") == 0


# ---------------------------------------------------------------- Major-002 matrix through validate_decision

@pytest.mark.parametrize("analyze,resume", [(3, 0), (2, 1), (1, 2), (0, 3)])
def test_validated_decision_has_exactly_the_analyze_and_resume_sets(tmp_path, monkeypatch, analyze, resume):
    plan = _plan(tmp_path, 3)
    _resume(monkeypatch, plan["limits"]["this_run"][:resume])
    res = RS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    got = RS.validate_decision(res, "syn", 3)
    assert len(got["analyze"]) == analyze and len(got["resume"]) == resume and not set(got["analyze"]) & set(got["resume"])
    assert set(got["analyze"]) | set(got["resume"]) == set(res["analyze_or_resume"])


@pytest.mark.parametrize("analyze,resume", [(3, 1), (2, 2), (0, 4)])
def test_a_decision_listing_more_than_the_cap_is_invalid(tmp_path, monkeypatch, analyze, resume):
    plan = _plan(tmp_path, 3)
    res = RS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    assert len(res["analyze_or_resume"]) == 3
    ai_item = next(i for i in res["items"] if i["needs_ai"])
    for n in range(analyze + resume - 3):
        it = dict(ai_item, update_id="syn-release-v0.%d.0" % n, action="RESUME" if n < resume else "ANALYZE")
        res["items"].append(it)
        res["analyze_or_resume"].append(it["update_id"])
    with pytest.raises(RS.RunStateError) as ei:
        RS.validate_decision(res, "syn", 3)
    assert ei.value.code == "DECISION_INVALID"


def test_no_ai_decision_is_not_a_valid_target_decision(tmp_path):
    res = RS.decide(_plan(tmp_path, 0), str(tmp_path / "state"), expected_cap=3)
    assert res["outcome"] == "NO_AI_ANALYSIS" and "plan_sha256" in res
    with pytest.raises(RS.RunStateError):
        RS.validate_decision(res, "syn", 3)


def test_decide_rejects_a_duplicate_candidate_id_and_records_the_plan_hash(tmp_path):
    plan = _plan(tmp_path, 3)
    assert RS.decide(plan, str(tmp_path / "s"), expected_cap=3)["plan_sha256"] == RS.plan_sha256(plan)
    plan["candidates"].append(dict(plan["candidates"][0]))
    with pytest.raises(RS.RunStateError) as ei:
        RS.decide(plan, str(tmp_path / "s"), expected_cap=3)
    assert ei.value.code == "DUPLICATE_CANDIDATE"


# ---------------------------------------------------------------- state outcomes stay fail-closed

def test_altered_state_stays_corrupt_and_complete_state_is_deliver_only_without_ai(tmp_path, run):
    from test_adp_run_state import persist as persist_state, plan_of, cand
    persist_state(run, "manifest", "agent_a", "agent_b", "integration", "record", "gate_result")
    plan = plan_of(cand(run.uid, run.h))
    res = RS.decide(plan, run.root)
    assert [i["action"] for i in res["items"]] == ["DELIVER_ONLY"] and res["analyze_or_resume"] == [] and res["outcome"] == "NO_AI_ANALYSIS"
    d = RS.item_dir(run.root, "syn", run.uid, run.h)
    with open(os.path.join(d, "agent-A-output.json"), "ab") as f:
        f.write(b" ")
    res = RS.decide(plan, run.root)
    assert [i["action"] for i in res["items"]] == ["STOP_STATE_CORRUPT"] and res["analyze_or_resume"] == [] and res["outcome"] == "STOPPED"
    with pytest.raises(RS.RunStateError):
        RS.validate_decision(res, "syn", None)


# ---------------------------------------------------------------- manual path unchanged, legacy hazard documented

def test_manual_analyze_prepare_with_latest_stable_is_unchanged(tmp_path, wired, monkeypatch):
    _remote(monkeypatch, _ad(V, stable=V[:2]))
    out = str(tmp_path / "m")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--latest-stable", "2"]) == 0
    assert _inputs(out) == ["syn-release-v1.5.0.json", "syn-release-v1.6.0.json"]
    out1 = str(tmp_path / "m1")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out1]) == 0
    assert _inputs(out1) == ["syn-release-v1.6.0.json"]  # default is still the latest stable release


def test_manual_latest_stable_reselection_differs_from_a_plan_this_run(tmp_path, wired, monkeypatch):
    """The hazard behind Major-001, kept as a test of the manual path: --latest-stable picks stable releases only, so it is not an
    approved set. The scheduled path does not use it (analyze-prepare --scheduled-definition refuses it)."""
    _remote(monkeypatch, _ad(V, stable=V[:2]))
    plan_dir, out = str(tmp_path / "plan"), str(tmp_path / "m")
    assert cli.main(["plan", "--package", "syn", "--out", plan_dir, "--session-cap", "3"]) == 0
    this_run = sorted(read_json(os.path.join(plan_dir, "plan.json"))["limits"]["this_run"])
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--latest-stable", "3"]) == 0
    assert sorted(f[:-5] for f in _inputs(out)) != this_run


# ----------------------------------------------------------------------------------------- Major-002: cumulative cap

def _plan(tmp_path, n, cap=3):
    out = str(tmp_path / ("plan%d" % n))
    PL.plan_only(_reg(), CFG, _ad(V[:n], stable=V[:n]) if n else _ad(()), NOW, out, synthetic=True, session_cap=cap)
    return read_json(os.path.join(out, "plan.json"))


def _resume(monkeypatch, uids):
    real = RS.read_state

    def fake(d):
        if any(u in d.split(os.sep) for u in uids):
            return {"artifacts": {"manifest": "x", "agent_a": "x"}, "input_bundle_sha256": None}, []
        return real(d)
    monkeypatch.setattr(RS, "read_state", fake)
    monkeypatch.setattr(RS, "verify_item", lambda d: [])


@pytest.mark.parametrize("analyze,resume", [(3, 0), (2, 1), (1, 2), (0, 3)])
def test_cumulative_analyze_plus_resume_within_cap_is_allowed(tmp_path, monkeypatch, analyze, resume):
    plan = _plan(tmp_path, 3)
    this_run = plan["limits"]["this_run"]
    _resume(monkeypatch, this_run[:resume])
    res = RS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    acts = [i["action"] for i in res["items"] if i["needs_ai"]]
    assert acts.count("ANALYZE") == analyze and acts.count("RESUME") == resume
    assert res["outcome"] == "AI_ANALYSIS_NEEDED" and len(res["analyze_or_resume"]) == 3


@pytest.mark.parametrize("analyze,resume", [(3, 1), (2, 2), (0, 4)])
def test_cumulative_analyze_plus_resume_over_cap_is_rejected(tmp_path, monkeypatch, analyze, resume):
    plan = _plan(tmp_path, 4)
    this_run = plan["limits"]["this_run"]
    assert len(this_run) == 3
    new = sorted(c["update_id"] for c in plan["candidates"] if c["decision"] == "NEW")
    _resume(monkeypatch, new[:resume])
    plan["limits"]["this_run"] = new[:analyze + resume]
    with pytest.raises(RS.RunStateError):
        RS.decide(plan, str(tmp_path / "state"), expected_cap=3)


@pytest.mark.parametrize("analyze,resume", [(3, 1), (2, 2), (0, 4)])
def test_decide_itself_caps_analyze_plus_resume_when_the_plan_limits_check_is_bypassed(tmp_path, monkeypatch, analyze, resume):
    """decide() keeps its own cumulative cap check (defence in depth behind check_plan_limits)."""
    plan = _plan(tmp_path, 4)
    new = sorted(c["update_id"] for c in plan["candidates"] if c["decision"] == "NEW")
    _resume(monkeypatch, new[:resume])
    plan["limits"]["this_run"] = new[:analyze + resume]
    monkeypatch.setattr(RS.LIM, "check_plan_limits", lambda plan, cap: [])
    with pytest.raises(RS.RunStateError) as ei:
        RS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    assert ei.value.code == "SESSION_CAP_EXCEEDED"


def test_carried_over_resumable_items_do_not_count_or_run(tmp_path, monkeypatch):
    plan = _plan(tmp_path, 4)
    carried = plan["limits"]["carried_over"]
    assert len(carried) == 1
    _resume(monkeypatch, carried)
    res = RS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    assert carried[0] not in res["analyze_or_resume"] and len(res["analyze_or_resume"]) == 3


def test_zero_zero_is_no_ai_analysis(tmp_path):
    res = RS.decide(_plan(tmp_path, 0), str(tmp_path / "state"), expected_cap=3)
    assert res["outcome"] == "NO_AI_ANALYSIS" and res["analyze_or_resume"] == []


# ---------------------------------------------------------------- review follow-ups

def test_resume_only_decision_follows_the_documented_step_7_sequence(tmp_path, wired, monkeypatch):
    """Documented step 7 for a decision without ANALYZE items: skip the main analyze-prepare and dual-prepare, prepare each
    RESUME id with --select, then run-targets-verify. No ANALYZE bundle directory exists or is needed."""
    ids = _ids(V[:3])
    d, plan, dec, decision = _resume_run(tmp_path, monkeypatch, ids)
    assert not [i for i in decision["items"] if i["action"] == "ANALYZE"]
    for uid in ids:
        assert _prepare(tmp_path, d, dec, "--select", uid, out="resume/" + uid) == 0
    assert not (tmp_path / "prep").exists()
    assert _verify(tmp_path, d, plan, dec, resume=str(tmp_path / "resume")) == 0
    for rel in ("docs/ops/scheduled-tasks/run-prompt.md", "docs/ops/scheduled-tasks/aidlc.json", "docs/ops/scheduled-tasks/kiro.json"):
        text = (Path(__file__).resolve().parents[2] / rel).read_text(encoding="utf-8")
        assert "only when the decision has at least one ANALYZE item" in text
        assert "FAILED_PREFLIGHT, and a candidate that `changed after run-state-decide`" in text


def test_verify_cross_checks_the_decision_items_against_the_plan(tmp_path, wired, monkeypatch):
    d, plan, dec, decision = _plan_decide(tmp_path, monkeypatch, _ad(V[:3], stable=V[:3]))
    assert _prepare(tmp_path, d, dec) == 0
    assert _verify(tmp_path, d, plan, dec) == 0
    p = json.loads(Path(plan).read_text(encoding="utf-8"))
    for c in p["candidates"]:
        if c["update_id"] == decision["analyze_or_resume"][0]:
            c["content_sha256"] = "4" * 64
    other = tmp_path / "plan-other.json"
    other.write_text(json.dumps(p), encoding="utf-8")
    # a plan whose hash is not recorded in the decision is already refused; with the hash re-bound the item mismatch must still fail
    dec2 = _tamper(tmp_path, decision, lambda x: x.__setitem__("plan_sha256", RS.plan_sha256(p)), "rebound.json")
    assert _verify(tmp_path, d, str(other), dec2) == 1
