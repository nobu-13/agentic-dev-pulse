"""WP8-B Pilot 2 budget fix: state_check is apart from the source budget, and the target is the plan's own `this_run` (latest useful update, session cap 1).

All offline: the opener is the world's FakeClient (no socket, no `gh`). Synthetic Crew repository with tags (v0.16.1 newest, v0.16.0 older) and a CHANGELOG."""
import argparse
import json
import os

import pytest
from adp import cli
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp.util import read_json, write_json
from adp_helpers import NOW, H, jresp
from kiro_flow_fx import DEFN, TAGS, World, changelog
from test_adp_wp8a_realpath import ACQUIRE_STAGES, ApiOpener, no_gh  # noqa: F401  (fixture)
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

TAGS_ONLY = ("kiro-crew-git-tags", "kiro-crew-git-files")  # the sources enabled in sources.json (release-meta is disabled)
NEW, OLD = "kiro-tag-v0.16.1", "kiro-tag-v0.16.0"


def _def_cap1(tmp):
    d = read_json(DEFN)
    d["session"]["session_cap"] = 1
    p = os.path.join(str(tmp), "def-cap1.json")
    write_json(p, d)
    return p


def _world(tmp, versions=("0.16.1", "0.16.0"), sections=None):
    w = World(tmp, versions=versions, stages=ACQUIRE_STAGES, enabled=TAGS_ONLY)
    w.client = w.make_client(text=changelog(sections or list(versions)), versions=list(versions))
    return w


def _run(tmp, w, plan, opener, *, name="out", state_root=None, definition=None):
    p = os.path.join(str(tmp), name + "-plan.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=state_root or os.path.join(str(tmp), "kiro-state"), scheduled_definition=definition or _def_cap1(tmp), mode="DRY_RUN",
                           open_pr_branch=[], out=os.path.join(str(tmp), name))
    rc = KC.run(a, cli._run_targets_verify, w.reg, NOW, None, w.loader, opener)
    rp = os.path.join(a.out, "kiro-run.json")
    return rc, (read_json(rp) if os.path.isfile(rp) else None), a


def test_cap_1_plan_picks_the_latest_useful_update_and_kiro_run_analyzes_exactly_it(tmp_path, no_gh):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    assert plan["limits"]["this_run"] == [NEW] and OLD in plan["limits"]["carried_over"]  # newest stable tag, not the carried-over older one
    rc, rep, a = _run(tmp_path, w, plan, ApiOpener(w))
    assert rc == 0 and rep["analyses"] == [NEW]
    items = read_json(os.path.join(a.out, "kiro-run-decision.json"))["items"]
    assert [i["update_id"] for i in items if i["needs_ai"]] == [NEW]  # every other item is SKIP_NOT_PLANNED


def test_state_check_requests_do_not_use_up_the_source_budget_of_kiro_run(tmp_path, no_gh):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    sr = os.path.join(str(tmp_path), "kiro-state")
    NS.record_class(sr, NS.STATE_CHECK, 64, NOW, {"source_id": KC.NET_SOURCE_ID, "budget_id": KC.NET_BUDGET_ID, "max_requests": 20})
    op = ApiOpener(w)
    rc, rep, a = _run(tmp_path, w, plan, op, state_root=sr)
    st = KRS.load(sr)
    assert rc == 0 and rep["analyses"] == [NEW] and op.calls and st["request_budget"] == 20
    assert st["requests_by_class"]["state_check"] == 64 and st["requests_by_class"]["source_acquisition"] == len(op.calls)
    assert rep["requests_total"] == 64 + len(op.calls) == st["requests_total"]  # the reported total stays the sum of the measured classes


def test_a_really_spent_source_budget_still_stops_with_a_named_reason(tmp_path, no_gh, capsys):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    sr = os.path.join(str(tmp_path), "kiro-state")
    # the budget of 2 is spent by the source requests alone: kiro-run stops (BUNDLE_FAILED) and the message names REQUEST_BUDGET_EXHAUSTED
    NS.record_class(sr, NS.STATE_CHECK, 64, NOW, {"source_id": KC.NET_SOURCE_ID, "budget_id": KC.NET_BUDGET_ID, "max_requests": 2})
    op = ApiOpener(w)
    rc, rep, a = _run(tmp_path, w, plan, op, state_root=sr)
    assert rc == 1 and rep["analyses"] == [] and KC.BUNDLE_FAILED in rep["stop_codes"] and len(op.calls) == 2
    assert "REQUEST_BUDGET_EXHAUSTED" in capsys.readouterr().err
    assert KRS.load(sr)["requests_by_class"]["source_acquisition"] == 2 and KRS.load(sr)["requests_by_class"]["state_check"] == 64


def test_kiro_run_refuses_when_the_candidate_changed_after_the_plan(tmp_path, no_gh, capsys):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    w2 = _world(tmp_path)
    w2.client.routes[TAGS] = jresp([{"name": "v0.16.1", "commit": {"sha": "f" * 40}}, {"name": "v0.16.0", "commit": {"sha": H("c-v0.16.0")[:40]}}])  # the tag is re-pointed: the candidate content hash differs
    rc, rep, a = _run(tmp_path, w2, plan, ApiOpener(w2))
    assert rc == 1 and rep["analyses"] == [] and KC.BUNDLE_FAILED in rep["stop_codes"] and "changed after run-state-decide" in capsys.readouterr().err


def test_kiro_run_refuses_when_the_target_is_no_longer_new(tmp_path, no_gh, capsys):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    w2 = _world(tmp_path, versions=("0.16.0",))  # the target tag is gone upstream
    rc, rep, a = _run(tmp_path, w2, plan, ApiOpener(w2))
    assert rc == 1 and rep["analyses"] == [] and KC.BUNDLE_FAILED in rep["stop_codes"] and "is not an approved NEW/CONTENT_UPDATE candidate" in capsys.readouterr().err


def test_a_new_stable_tag_after_the_plan_does_not_change_the_target(tmp_path, no_gh):
    w = _world(tmp_path)
    plan = w.plan(cap=1)
    w2 = _world(tmp_path, versions=("0.17.0", "0.16.1", "0.16.0"))  # a newer tag appeared after the plan
    rc, rep, a = _run(tmp_path, w2, plan, ApiOpener(w2))
    assert rc == 0 and rep["analyses"] == [NEW]  # exactly the plan's this_run; the newer tag waits for the next plan


def test_a_tag_without_a_changelog_section_has_a_bundle_with_no_section_so_the_analysis_can_only_be_insufficient_sources(tmp_path, no_gh):
    w = _world(tmp_path, sections=["0.16.0"])  # the commit-pinned CHANGELOG has no 0.16.1 section
    plan = w.plan(cap=1)
    rc, rep, a = _run(tmp_path, w, plan, ApiOpener(w))
    # Known residual risk (not changed here): selection does not look at the CHANGELOG, so the newer section-less tag is chosen over the older one that has a section.
    assert plan["limits"]["this_run"] == [NEW] and rc == 0 and rep["analyses"] == [NEW]
    bundle = read_json(os.path.join(a.out, "analyze", "analysis-input", NEW + ".json"))
    assert bundle["changelog_section"]["found"] is False and bundle["changelog_section"]["total_lines"] == 0  # no article can be written from it (agentic.py: status must be INSUFFICIENT_SOURCES)
