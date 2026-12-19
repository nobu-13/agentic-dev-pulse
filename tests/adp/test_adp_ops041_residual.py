"""WP-OPS-04.1: residual findings. A+D session cap, Git push URL integrity, aggregation errors, identity edge cases.

Synthetic data only. Real-origin checks run against throwaway git repositories, never against the checkout's own origin.
"""
import copy
import json
import os
import subprocess
from pathlib import Path

import pytest

from adp import adapters as A
from adp import aggregation as AGG
from adp import cli
from adp import identity as ID
from adp import limits as LIM
from adp import pipeline as PL
from adp import plan as P
from adp import run_state as RUNS
from adp import scheduled as SC
from adp.util import read_json
from adp_helpers import NOW, FakeClient, H, file_resp, releases_resp, tags_resp
from test_adp_identity import BASE, VER, mo_rec, pub
from test_adp_plan import collect, plan_for
from test_adp_session_cap import CFG, CHANGELOG, FILE, QUALITY, REL, TAGS, VERSIONS, _inputs, _reg, wired  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
TRACKER = "nobu-13/agentic-dev-pulse"
_reg()  # warms the helper cache of the real registry entry before any test patches Registry.load


def _defn(tmp_path, cap=3, package="syn", name="def.json", **over):
    d = {"package": package, "session": {"session_cap": cap}}
    d.update(over)
    p = tmp_path / name
    p.write_text(json.dumps(d), encoding="utf-8")
    return str(p)


def _adapters_n(n):
    vs = VERSIONS[:n]
    client = FakeClient({TAGS: tags_resp(*vs), REL: releases_resp(*[(v, False, False) for v in vs]), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    return {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}


def _decision(tmp_path, d, name="dec"):
    """plan -> run-state-decide under definition d; returns the run-decision.json path (the scheduled analyze-prepare needs it)."""
    plan_dir, dec = str(tmp_path / (name + "-plan")), str(tmp_path / (name + ".json"))
    assert cli.main(["plan", "--package", "syn", "--out", plan_dir, "--scheduled-definition", d]) == 0
    assert cli.main(["run-state-decide", "--plan", os.path.join(plan_dir, "plan.json"), "--state-root", str(tmp_path / (name + "-state")),
                     "--scheduled-definition", d, "--out", dec]) == 0
    return dec


# ---------------------------------------------------------------- OPS-003 A: cap comes from the definition


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_cap_is_read_from_the_real_definitions(pkg):
    d = read_json(str(SCHED / (pkg + ".json")))
    assert LIM.cap_from_definition(d, pkg, 5) == 3


@pytest.mark.parametrize("definition", [
    None, [], {}, {"package": "syn"}, {"package": "syn", "session": {}}, {"package": "syn", "session": {"session_cap": 0}},
    {"package": "syn", "session": {"session_cap": 6}}, {"package": "syn", "session": {"session_cap": True}},
    {"package": "syn", "session": {"session_cap": "3"}}, {"package": "syn", "session": {"session_cap": None}}, {"package": "other", "session": {"session_cap": 3}},
    {"session": {"session_cap": 3}}])
def test_cap_from_definition_rejects_bad_definitions(definition):
    with pytest.raises(ValueError):
        LIM.cap_from_definition(definition, "syn", 5)


@pytest.mark.parametrize("cmd", ["plan", "analyze-prepare"])
def test_scheduled_definition_failures_exit_2_without_fallback_to_the_system_max(tmp_path, wired, capsys, cmd):
    out = str(tmp_path / "o")
    # a valid decision, so that the exit 2 below comes from the definition and not from the missing decision
    extra = ["--run-decision", _decision(tmp_path, _defn(tmp_path, name="good.json"))] if cmd == "analyze-prepare" else []
    for path in (str(tmp_path / "missing.json"), _defn(tmp_path, cap=0), _defn(tmp_path, cap=6, name="a.json"),
                 _defn(tmp_path, package="kiro", name="b.json")):
        assert cli.main([cmd, "--package", "syn", "--out", out, "--scheduled-definition", path] + extra) == 2
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    assert cli.main([cmd, "--package", "syn", "--out", out, "--scheduled-definition", str(tmp_path / "bad.json")] + extra) == 2
    assert not os.path.exists(os.path.join(out, "plan.json")) and not os.path.exists(os.path.join(out, "analysis-input"))
    assert "--session-cap:" in capsys.readouterr().err or cmd == "analyze-prepare"


@pytest.mark.parametrize("cmd", ["plan", "analyze-prepare"])
def test_conflicting_session_cap_with_definition_is_refused(tmp_path, wired, cmd):
    d = _defn(tmp_path, cap=3)
    out = str(tmp_path / "o")
    assert cli.main([cmd, "--package", "syn", "--out", out, "--scheduled-definition", d, "--session-cap", "5"]) == 2
    assert not os.path.exists(os.path.join(out, "plan.json"))
    extra = ["--run-decision", _decision(tmp_path, d)] if cmd == "analyze-prepare" else []
    assert cli.main([cmd, "--package", "syn", "--out", out, "--scheduled-definition", d, "--session-cap", "3"] + extra) == 0


def test_plan_under_definition_separates_all_candidates_this_run_and_carried_over(tmp_path, wired):
    out = str(tmp_path / "p")
    assert cli.main(["plan", "--package", "syn", "--out", out, "--scheduled-definition", _defn(tmp_path, cap=3)]) == 0
    plan, summ = read_json(os.path.join(out, "plan.json")), read_json(os.path.join(out, "plan-summary.json"))
    lim = plan["limits"]
    assert lim["effective_session_cap"] == 3 and lim["effective_session_cap_source"] == "SCHEDULED_SESSION_CAP"
    assert lim["this_run"] == ["syn-release-v1.6.0", "syn-release-v1.5.0", "syn-release-v1.4.0"]  # newest stable first
    assert sorted(lim["carried_over"]) == ["syn-release-v1.2.0", "syn-release-v1.3.0"]
    assert plan["counts"]["to_process"] == 5  # every candidate stays listed
    assert summ["this_run"] == lim["this_run"] and summ["carried_over"] == lim["carried_over"]
    assert P.verify_plan(plan) == []


def test_manual_plan_has_no_this_run_and_uses_the_system_max(tmp_path, wired):
    out = str(tmp_path / "m")
    assert cli.main(["plan", "--package", "syn", "--out", out]) == 0
    lim = read_json(os.path.join(out, "plan.json"))["limits"]
    assert lim["effective_session_cap_source"] == "SYSTEM_MAX" and lim["effective_session_cap"] == 5 and "this_run" not in lim


def test_analyze_prepare_under_definition_records_this_run(tmp_path, wired):
    out = str(tmp_path / "a")
    d = _defn(tmp_path, cap=3)
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--run-decision", _decision(tmp_path, d),
                     "--scheduled-definition", d]) == 0
    plan = read_json(os.path.join(out, "plan.json"))
    assert sorted(plan["limits"]["this_run"]) == [f[:-5] for f in _inputs(out)]
    assert len(plan["limits"]["this_run"]) == 3 and len(plan["limits"]["carried_over"]) == 2
    assert plan["limits"]["effective_session_cap_source"] == "SCHEDULED_SESSION_CAP" and P.verify_plan(plan) == []


def test_narrow_plan_keeps_this_run_consistent_for_a_partial_batch(tmp_path, wired):
    from adp import agentic as AG
    out = str(tmp_path / "a")
    d = _defn(tmp_path, cap=3)
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--run-decision", _decision(tmp_path, d),
                     "--scheduled-definition", d]) == 0
    plan = read_json(os.path.join(out, "plan.json"))
    run = list(plan["limits"]["this_run"])
    narrowed = AG.narrow_plan(plan, set(run[1:]), "AGENTIC_OUTPUT_NOT_ACCEPTED")
    assert narrowed["limits"]["this_run"] == run[1:]
    assert LIM.check_plan_limits(narrowed) == [] and P.verify_plan(narrowed) == []
    assert plan["limits"]["this_run"] == run  # the input plan is not mutated
    assert AG.narrow_plan(plan, set(run), "X")["limits"]["this_run"] == run  # a full batch is unchanged
    assert LIM.check_plan_limits(AG.narrow_plan(plan, set(), "X"))  # nothing accepted: the plan stays inconsistent, the Gate BLOCKs


# ---- over-cap behaviour at CLI level (v3 findings 3 and 4)


def test_latest_stable_above_cap_with_few_candidates_is_accepted(tmp_path, monkeypatch):
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, *a, **k: _reg()))
    monkeypatch.setattr(cli, "load_package", lambda pid, reg: (CFG, QUALITY))
    monkeypatch.setattr(cli.PL, "github_adapters", lambda *a, **k: _adapters_n(3))
    monkeypatch.setattr(cli.PL, "load_published", lambda d: {})
    out = str(tmp_path / "o")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--latest-stable", "5", "--session-cap", "3"]) == 0
    assert len(_inputs(out)) == 3


def test_latest_stable_3_with_cap_1_is_rejected_not_clamped(tmp_path, wired, capsys):
    out = str(tmp_path / "o")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--latest-stable", "3", "--session-cap", "1"]) == 2
    assert "selection of 3 exceeds the session limit 1" in capsys.readouterr().err
    assert not os.path.exists(os.path.join(out, "analysis-input"))


# ---- OPS-003 D: run-state-decide verifies the cap independently


def _scheduled_plan(tmp_path, wired_fixture=None):
    out = str(tmp_path / "plan")
    assert cli.main(["plan", "--package", "syn", "--out", out, "--scheduled-definition", _defn(tmp_path, cap=3)]) == 0
    return read_json(os.path.join(out, "plan.json"))


def test_decide_enforces_this_run_and_reports_carried_over(tmp_path, wired):
    plan = _scheduled_plan(tmp_path)
    res = RUNS.decide(plan, str(tmp_path / "state"), expected_cap=3)
    assert sorted(res["analyze_or_resume"]) == sorted(plan["limits"]["this_run"]) and len(res["analyze_or_resume"]) == 3
    assert res["effective_session_cap"] == 3 and res["carried_over"] == sorted(plan["limits"]["carried_over"])
    carried = [i for i in res["items"] if i["detail"] == "CARRIED_OVER_SESSION_CAP"]
    assert [i["update_id"] for i in carried] and all(i["action"] == "SKIP_NOT_PLANNED" and not i["needs_ai"] for i in carried)


def _tampered(plan, mutate):
    p = copy.deepcopy(plan)
    mutate(p["limits"])
    return p


@pytest.mark.parametrize("mutate", [
    lambda lim: lim.update(effective_session_cap=5),  # altered cap
    lambda lim: lim.pop("effective_session_cap"),  # missing cap
    lambda lim: lim.update(effective_session_cap_source="SYSTEM_MAX"),  # not built under the scheduled cap
    lambda lim: lim.pop("this_run"),  # missing run set
    lambda lim: lim.update(this_run=lim["this_run"] + lim["carried_over"][:1], carried_over=lim["carried_over"][1:]),  # 4 > 3
    lambda lim: lim.update(carried_over=[]),  # candidates not accounted for
    lambda lim: lim.update(this_run=lim["this_run"] + lim["this_run"][:1]),  # duplicate
    lambda lim: lim.update(this_run=["syn-release-v9.9.9"]),  # not a candidate
    lambda lim: lim.update(effective_session_cap=True),
    lambda lim: lim.update(effective_session_cap=0),
])
def test_decide_rejects_tampered_or_missing_limits(tmp_path, wired, mutate):
    plan = _scheduled_plan(tmp_path)
    with pytest.raises(RUNS.RunStateError) as ei:
        RUNS.decide(_tampered(plan, mutate), str(tmp_path / "state"), expected_cap=3)
    assert ei.value.code == "PLAN_LIMITS_INVALID"


def test_decide_rejects_a_manual_plan_when_a_scheduled_cap_is_expected(tmp_path, wired):
    out = str(tmp_path / "m")
    assert cli.main(["plan", "--package", "syn", "--out", out]) == 0
    with pytest.raises(RUNS.RunStateError):
        RUNS.decide(read_json(os.path.join(out, "plan.json")), str(tmp_path / "state"), expected_cap=3)
    assert RUNS.decide(read_json(os.path.join(out, "plan.json")), str(tmp_path / "state"))["outcome"] == "AI_ANALYSIS_NEEDED"  # manual stays compatible


def test_decide_rejects_more_bundles_than_the_cap(tmp_path, wired):
    plan = _scheduled_plan(tmp_path)
    many = {u: "x" for u in plan["limits"]["this_run"] + plan["limits"]["carried_over"]}
    with pytest.raises(RUNS.RunStateError) as ei:
        RUNS.decide(plan, str(tmp_path / "state"), many, expected_cap=3)
    assert ei.value.code == "SESSION_CAP_EXCEEDED"


def test_cli_run_state_decide_checks_the_definition_and_stops_on_mismatch(tmp_path, wired):
    out = str(tmp_path / "plan")
    assert cli.main(["plan", "--package", "syn", "--out", out, "--scheduled-definition", _defn(tmp_path, cap=3)]) == 0
    plan_path = os.path.join(out, "plan.json")
    base = ["run-state-decide", "--plan", plan_path, "--state-root", str(tmp_path / "state"), "--out", str(tmp_path / "dec.json")]
    assert cli.main(base + ["--scheduled-definition", _defn(tmp_path, cap=3, name="ok.json")]) == 0
    assert read_json(str(tmp_path / "dec.json"))["effective_session_cap"] == 3
    os.remove(str(tmp_path / "dec.json"))
    assert cli.main(base + ["--scheduled-definition", _defn(tmp_path, cap=2, name="two.json")]) == 2  # plan was built for 3
    assert not os.path.exists(str(tmp_path / "dec.json"))  # no decision, so nothing reaches analysis or delivery


def test_verify_plan_flags_a_run_set_above_the_cap(tmp_path, wired):
    plan = _scheduled_plan(tmp_path)
    bad = _tampered(plan, lambda lim: lim.update(effective_session_cap=2))
    assert any(code == "SESSION_CAP_EXCEEDED" for code, _ in P.verify_plan(bad))


# ---------------------------------------------------------------- OPS-002: push URLs


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    d = tmp_path / "w"
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    return d


def _git(d, *args):
    subprocess.run(["git", "-C", str(d)] + list(args), check=True, capture_output=True)


GOOD = "https://github.com/%s.git" % TRACKER
EVIL = "https://token@gateway.internal.example/other/repo.git"


def _check_dir(d, claimed=None):
    return SC.verify_actual_origin_file(str(SCHED / "aidlc.json"), TRACKER, claimed, str(d))


def test_matching_fetch_and_default_push_pass(repo):
    _git(repo, "remote", "add", "origin", GOOD)
    assert _check_dir(repo) == []  # no pushurl: git pushes to the fetch URL


def test_a_foreign_push_url_is_refused_and_never_printed(repo):
    _git(repo, "remote", "add", "origin", GOOD)
    _git(repo, "remote", "set-url", "--push", "origin", EVIL)
    probs = _check_dir(repo)
    assert probs and "gateway.internal.example" not in " ".join(probs) and "token" not in " ".join(probs)
    assert _check_dir(repo, claimed=GOOD)  # --origin-url cannot bypass the push check


def test_one_foreign_url_among_several_push_urls_is_refused(repo):
    _git(repo, "remote", "add", "origin", GOOD)
    _git(repo, "remote", "set-url", "--push", "origin", GOOD)
    assert _check_dir(repo) == []
    _git(repo, "remote", "set-url", "--add", "--push", "origin", "https://github.com/awslabs/aidlc-workflows.git")
    assert any("push URL 2 of 2" in p for p in _check_dir(repo))


def test_url_rewriting_that_redirects_pushes_is_seen(repo):
    _git(repo, "remote", "add", "origin", GOOD)
    _git(repo, "config", "url.https://gateway.internal.example/.pushInsteadOf", "https://github.com/")
    probs = _check_dir(repo)
    assert probs and "gateway.internal.example" not in " ".join(probs)
    _git(repo, "config", "--unset", "url.https://gateway.internal.example/.pushInsteadOf")
    assert _check_dir(repo) == []


def test_rewritten_fetch_url_is_judged_by_what_git_uses(repo):
    _git(repo, "remote", "add", "origin", GOOD)
    _git(repo, "config", "url.https://gateway.internal.example/.insteadOf", "https://github.com/")
    assert _check_dir(repo)


def test_not_a_work_tree_or_no_origin_is_never_a_pass(tmp_path, repo):
    assert _check_dir(repo)  # git repository without origin
    assert SC.verify_actual_origin_file(str(SCHED / "aidlc.json"), TRACKER, None, str(tmp_path / "nowhere"))


def test_unreadable_push_url_is_never_a_pass(monkeypatch):
    monkeypatch.setattr(SC, "actual_origin", lambda cwd=None: GOOD)
    monkeypatch.setattr(SC, "actual_push_urls", lambda cwd=None: None)
    assert SC.verify_actual_origin_file(str(SCHED / "aidlc.json"), TRACKER)


def test_repo_dir_option_is_used_by_the_cli(repo, capsys):
    _git(repo, "remote", "add", "origin", GOOD)
    args = ["scheduled-check", "--definition", str(SCHED / "aidlc.json"), "--repo", TRACKER, "--repo-dir", str(repo)]
    assert cli.main(args) == 0
    _git(repo, "remote", "set-url", "--push", "origin", EVIL)
    assert cli.main(args) == 2
    err = capsys.readouterr().err
    assert "FAILED_REPO_MISMATCH" in err and "gateway.internal.example" not in err


# ---------------------------------------------------------------- OPS-005: verify_aggregation never raises


def _agg_inputs():
    col = collect(VER)
    plan = plan_for(col)
    return AGG.build_aggregation(col, plan), plan


def test_a_healthy_aggregation_verifies():
    agg, plan = _agg_inputs()
    assert AGG.verify_aggregation(agg, plan) == []


def _drop(path):
    def f(agg, plan):
        tgt = agg
        for k in path[:-1]:
            tgt = tgt[k]
        del tgt[path[-1]]
    return f


def _set(path, value):
    def f(agg, plan):
        tgt = agg
        for k in path[:-1]:
            tgt = tgt[k]
        tgt[path[-1]] = value
    return f


@pytest.mark.parametrize("mutate", [
    _drop(["population"]), _drop(["by_kind"]), _drop(["by_decision", "classes"]), _drop(["reason_codes"]), _drop(["cross"]), _drop(["to_process"]),
    _set(["population"], "1"), _set(["population"], True), _set(["population"], -1), _set(["by_kind", "classes"], []),
    _set(["by_decision", "classes", "NEW"], -2), _set(["by_decision", "classes", "NEW"], "x"), _set(["reason_codes"], None),
    _set(["cross"], {"release": 3}), _set(["cross", "release", "NEW"], -1), _set(["by_decision", "population"], None),
    lambda agg, plan: plan["counts"].pop("pending"), lambda agg, plan: plan.pop("counts"), lambda agg, plan: plan.pop("candidates"),
    lambda agg, plan: plan["candidates"].append({"decision": "NEW"}), lambda agg, plan: plan["counts"].update(candidates="2"),
])
def test_malformed_input_is_a_controlled_error_not_an_exception(mutate):
    agg, plan = _agg_inputs()
    mutate(agg, plan)
    errs = AGG.verify_aggregation(agg, plan)
    assert errs and all(isinstance(c, str) and c.startswith("AGG_") for c, _ in errs)


def test_non_object_inputs_are_controlled_errors():
    agg, plan = _agg_inputs()
    for a, p in ((None, plan), ([], plan), (agg, None), ("x", "y")):
        assert AGG.verify_aggregation(a, p)[0][0] == "AGG_MALFORMED"


def test_semantic_problems_keep_their_existing_codes():
    agg, plan = _agg_inputs()
    agg["by_kind"]["classes"]["bogus"] = 1  # unknown classification
    codes = {c for c, _ in AGG.verify_aggregation(agg, plan)}
    assert "AGG_NOT_EXCLUSIVE" in codes and "AGG_SUM_MISMATCH" in codes
    agg, plan = _agg_inputs()
    plan["candidates"].append(copy.deepcopy(plan["candidates"][0]))  # duplicate id
    assert "AGG_NOT_EXCLUSIVE" in {c for c, _ in AGG.verify_aggregation(agg, plan)}
    agg, plan = _agg_inputs()
    agg["to_process"] += 1  # count mismatch
    assert "AGG_COUNTS_DISAGREE_WITH_PLAN" in {c for c, _ in AGG.verify_aggregation(agg, plan)}


def test_empty_population_verifies():
    class Col:
        candidates = []
    plan = {"candidates": [], "counts": {"candidates": 0, "new": 0, "content_update": 0, "unchanged": 0, "pending": 0, "excluded": 0, "to_process": 0}}
    assert AGG.verify_aggregation(AGG.build_aggregation(Col, plan), plan) == []


# ---------------------------------------------------------------- OPS-001: identity edge cases


def test_identity_key_ignores_owner_and_repo_case_but_not_the_tag():
    a = "https://github.com/Example-Org/Example-Repo/releases/tag/v1.0.0"
    b = "https://github.com/example-org/example-repo/releases/tag/v1.0.0"
    assert ID.identity_key(a) == ID.identity_key(b) == b
    assert ID.identity_key(a.replace("v1.0.0", "V1.0.0")) != b
    assert ID.identity_key("https://example.org/A/B") == "https://example.org/A/B" and ID.identity_key(None) is None


def test_a_published_key_in_another_case_still_matches_the_candidate():
    rec = mo_rec(url="https://github.com/Example-Org/Example-Repo/releases/tag/" + VER)
    p = plan_for(collect(VER), published=pub(rec))
    d = p["candidates"][0]
    assert d["decision"] != "NEW" and p["counts"]["to_process"] == 0
    assert P.verify_plan(p) == []


def test_canonical_key_must_agree_with_official_source_url():
    ok = {"update_id": "syn-release-v1", "content_sha256": H("a"), "canonical_key": BASE + VER,
          "official_source": {"url": BASE + VER}}
    assert ID.published_entry(ok)["canonical_key"] == BASE + VER
    ok["official_source"]["url"] = "https://github.com/Example-Org/example-repo/releases/tag/" + VER  # case only
    ID.published_entry(ok)
    ok["official_source"]["url"] = BASE + "v9.9.9"
    with pytest.raises(ID.IdentityError) as ei:
        ID.published_entry(ok)
    assert ei.value.code == "AMBIGUOUS_IDENTITY"
    ok["official_source"]["url"] = "https://github.com/example-org/example-repo/pull/3"  # not a tag URL: nothing to cross-check
    ID.published_entry(ok)


def test_committed_records_pass_the_cross_check():
    import glob
    for f in glob.glob(str(ROOT / "data" / "updates" / "*" / "*" / "data.json")):
        ID.published_entry(read_json(f))


def test_metadata_only_plus_analyzed_record_on_one_key_keeps_the_tag_pending():
    analyzed = {"update_id": "syn-release-%s" % VER, "content_sha256": H("analyzed"), "canonical_key": BASE + VER}
    published = {r["update_id"]: ID.published_entry(r) for r in (mo_rec(), analyzed)}
    p = plan_for(collect(VER), published=published)
    d = p["candidates"][0]
    assert (d["decision"], d["reason_code"]) == ("PENDING", "AMBIGUOUS_IDENTITY")
    assert d["identity_match"]["evidence_reasons"] == sorted(published)
    assert p["counts"]["to_process"] == 0 and P.verify_plan(p) == []
    assert p["outcome"] != "UPDATES"  # a PENDING entry never creates work, so it cannot publish or analyze anything


def test_unreadable_metadata_only_record_still_stops_the_whole_load(tmp_path):
    root = tmp_path / "updates" / "syn-metadata-only-v1" / "abcd1234"
    root.mkdir(parents=True)
    rec = mo_rec(version="v1", official_source={"url": "not a url"})
    (root / "data.json").write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(ID.IdentityError):  # never skipped: ignoring it could turn an existing Release into NEW
        PL.load_published(str(tmp_path))


@pytest.mark.parametrize("bad", ["__missing__", None, "", "  ", 3, ["syn"], {"a": 1}, True, "other", "no-such-package"])
def test_cli_run_state_decide_rejects_a_bad_plan_package_with_exit_2_and_no_decision(tmp_path, wired, bad, capsys):
    out = str(tmp_path / "plan")
    assert cli.main(["plan", "--package", "syn", "--out", out, "--scheduled-definition", _defn(tmp_path, cap=3)]) == 0
    plan = read_json(os.path.join(out, "plan.json"))
    if bad == "__missing__":
        plan.pop("package")
    else:
        plan["package"] = bad
    plan_path = str(tmp_path / "bad-plan.json")
    Path(plan_path).write_text(json.dumps(plan), encoding="utf-8")
    dec = str(tmp_path / "dec.json")
    rc = cli.main(["run-state-decide", "--plan", plan_path, "--state-root", str(tmp_path / "state"), "--out", dec,
                   "--scheduled-definition", _defn(tmp_path, cap=3, name="ok.json")])
    assert rc == 2
    assert not os.path.exists(dec)
    err = capsys.readouterr().err
    assert "run-state-decide failed" in err and "Traceback" not in err


@pytest.mark.parametrize("with_bundle_dir", [False, True])
def test_cli_run_state_decide_rejects_a_non_object_plan_with_exit_2_and_no_decision(tmp_path, wired, with_bundle_dir, capsys):
    plan_path = str(tmp_path / "list-plan.json")
    Path(plan_path).write_text("[]", encoding="utf-8")
    dec = str(tmp_path / "dec.json")
    argv = ["run-state-decide", "--plan", plan_path, "--state-root", str(tmp_path / "state"), "--out", dec,
            "--scheduled-definition", _defn(tmp_path, cap=3)]
    if with_bundle_dir:
        argv += ["--bundle-dir", str(tmp_path)]
    assert cli.main(argv) == 2
    assert not os.path.exists(dec)
    err = capsys.readouterr().err
    assert "run-state-decide failed" in err and "Traceback" not in err
