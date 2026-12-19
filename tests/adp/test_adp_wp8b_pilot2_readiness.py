"""WP8-B Pilot 2 readiness: the product Kiro commands use the gh path, the launch cap, no conditional GET, the Releases-free Crew configuration and
EVIDENCE_BASED review eligibility that a LIMITED scope alone does not remove. No real gh, socket or process; sources.json is never written (the
sources are enabled in an in-memory copy of the registry)."""
import argparse
import copy
import json
import os

import pytest
from adp import adapters as A
from adp import cli
from adp import collection as C
from adp import division as DV
from adp import github_source as GS
from adp import kiro_cli as KC
from adp import kiro_net_state as NS
from adp import kiro_run_state as KRS
from adp import net_transport as NT
from adp import pipeline as PL
from adp.package import load_package, validate_package
from adp.registry import REGISTRY_PATH, Registry
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, tags_resp, KIRO_DEV_ENABLED

CREW_TAGS = "repos/kirodotdev/KiroCrew/tags"
CREW_REL = "repos/kirodotdev/KiroCrew/releases"
CREW_FILES = ["repos/kirodotdev/KiroCrew/contents/CHANGELOG.md", "repos/kirodotdev/KiroCrew/contents/README.md"]
CHANGELOG = "# Changelog\n\n## [0.14.3] - 2026-12-01\n\nSynthetic technical change line\n"
NEXT = {"link": '<https://api.github.com/repositories/1/tags?per_page=100&page=2>; rel="next", <https://api.github.com/repositories/1/tags?per_page=100&page=3>; rel="last"'}


def _crew_registry(*enable):
    """The real registry in memory with only the named Crew sources enabled (never written)."""
    doc = copy.deepcopy(read_json(str(REGISTRY_PATH)))
    for s in doc["sources"]:
        if s["source_id"] in enable:
            s.update(enabled=True, enabled_by="offline-test", enabled_at="2026-12-19", verified_by="offline-test", verified_at="2026-12-19")
    return Registry(doc, NOW)


def _tags(next_page):
    r = tags_resp("v0.14.3", "v0.14.2")
    return A.Response(200, r.body, NEXT) if next_page else r


def _world(next_page=True, files=True):
    reg = _crew_registry("kiro-crew-git-tags", "kiro-crew-git-files")
    cfg, quality = load_package("kiro", reg)
    cfg = dict(cfg, source_role_overrides=dict(cfg["source_role_overrides"], **{sid: "AUXILIARY" for sid in KIRO_DEV_ENABLED}))  # a Crew only run does not read the kiro.dev sources (NO_ADAPTER)
    routes = {CREW_TAGS: _tags(next_page), CREW_FILES[0]: file_resp("CHANGELOG.md", CHANGELOG), CREW_FILES[1]: file_resp("README.md", "readme")}
    if not files:
        routes[CREW_FILES[0]] = A.AdapterError("HTTP", 500, "HTTP_500")
    ads = PL.github_adapters(reg, "kiro", FakeClient(routes), "initial", 10, set(), tag_pages=cfg.get("initial_tag_pages"))
    return reg, cfg, quality, ads


# ------------------------------------------------------------------------------------------------ roles and review eligibility

def test_crew_primary_sources_and_releases_auxiliary_by_the_package_override():
    reg = _crew_registry()
    cfg, _ = load_package("kiro", reg)
    ov = cfg["source_role_overrides"]
    assert ov["kiro-crew-release-meta"] == "AUXILIARY" and ov["kiro-crew-git-files"] == "REQUIRED"
    assert reg.get("kiro-crew-git-files")["role"] == "AUXILIARY"  # the registry entry is not edited
    assert {s["source_id"] for s in read_json(str(REGISTRY_PATH))["sources"] if s["package_id"] == "kiro" and s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement 2026-12-19


def test_role_override_validation_accepts_auxiliary_and_required_only():
    reg = _crew_registry()
    cfg, quality = load_package("kiro", reg)
    bad = copy.deepcopy(cfg)
    bad["source_role_overrides"]["kiro-crew-git-tags"] = "OPTIONAL"
    assert any(c == "SOURCE_ROLE_OVERRIDE" for c, _ in validate_package(bad, read_json("packages/kiro/quality.json"), reg, "kiro"))
    assert not any(c == "SOURCE_ROLE_OVERRIDE" for c, _ in validate_package(cfg, read_json("packages/kiro/quality.json"), reg, "kiro"))


def test_limited_tags_alone_do_not_make_the_crew_division_ineligible_without_releases(tmp_path):
    reg, cfg, _q, ads = _world(next_page=True)
    s = PL.plan_only(reg, cfg, ads, NOW, str(tmp_path / "p"), synthetic=True)
    crew = s["divisions"]["divisions"]["crew"]
    assert crew["sources"]["kiro-crew-git-tags"]["status"] == "OK"
    assert crew["collection_state"] == "COLLECTION_PARTIAL"  # coverage is still reported as partial
    assert crew["review_eligible"] is True
    r = s["update_review"]["kiro-tag-v0.14.3"]
    assert r["publishable"] is True and r["divisions"] == ["crew"]
    assert "kiro-crew-release-meta" not in s["divisions"]["divisions"]["crew"]["sources"] or crew["sources"]["kiro-crew-release-meta"]["role"] == "AUXILIARY"


def test_a_failed_changelog_source_makes_the_update_unpublishable(tmp_path):
    reg, cfg, _q, ads = _world(next_page=False, files=False)
    s = PL.plan_only(reg, cfg, ads, NOW, str(tmp_path / "p"), synthetic=True)
    assert s["divisions"]["divisions"]["crew"]["review_eligible"] is False
    assert all(v["publishable"] is False for v in s["update_review"].values())


def test_package_complete_default_still_requires_exhaustive_scope():
    """AI-DLC style (no EVIDENCE_BASED): a LIMITED REQUIRED source keeps review_eligible false."""
    reg, cfg, _q, ads = _world(next_page=True)
    cfg = dict(cfg)
    cfg.pop("per_update_publishability")
    col = C.collect_package(reg, "kiro", ads, NOW, role_overrides=cfg["source_role_overrides"])
    rep = DV.evaluate(cfg, col, reg)
    assert rep["divisions"]["crew"]["review_eligible"] is False


def test_prepare_summary_for_the_gate_binds_a_limited_but_evidence_backed_report(tmp_path):
    """The report prepare writes (prepare-summary.json `divisions`) is the one the Quality Gate re-reads: it is eligible and bound to the plan."""
    from adp import agentic as AG
    reg, cfg, quality, ads = _world(next_page=True)
    out = str(tmp_path / "a")
    s = AG.prepare(reg, cfg, quality, ads, NOW, out, synthetic=True)
    saved = read_json(os.path.join(out, "prepare-summary.json"))["divisions"]
    assert saved["divisions"]["crew"]["review_eligible"] is True and saved["divisions"]["crew"]["collection_state"] == "COLLECTION_PARTIAL"
    plan = read_json(os.path.join(out, "plan.json"))
    bound = DV.bound_run_report(os.path.join(out, "run"), plan)
    assert bound is not None and all(v["publishable"] for v in DV.update_review(bound, plan, cfg).values())
    assert s["package_state"] != "COMPLETE"


# ------------------------------------------------------------------------------------------------ transport: gh path, launch cap, no ETag

def _capture(monkeypatch, name):
    seen = {}

    def fake(*a, **k):
        seen["a"], seen["k"] = a, k
        raise ValueError("captured")
    monkeypatch.setattr(KC, name, fake)
    return seen


def _plan_ns(tmp_path, **kw):
    return argparse.Namespace(package="kiro", out=str(tmp_path / "pl"), repo=None, data_dir=str(tmp_path / "nodata"), local_enable=False, max_pages=10, session_cap=None,
                              scheduled_definition=None, state_root=str(tmp_path / "kiro-state"), request_budget=20, **kw)


def test_the_cli_plan_uses_the_gh_path_and_passes_the_launch_cap(monkeypatch, tmp_path):
    seen = _capture(monkeypatch, "plan_client")
    assert cli._plan(_plan_ns(tmp_path, launch_cap=3), NOW) == 2
    assert seen["k"]["use_gh"] is True and seen["k"]["gh_max_launches"] == 3


def test_the_cli_kiro_run_uses_the_gh_path_and_passes_the_launch_cap(monkeypatch, tmp_path):
    seen = {}

    def fake(a, vt, *x, **k):
        seen["k"] = k
        return 0
    monkeypatch.setattr(KC, "run", fake)
    rc = cli.main(["kiro-run", "--plan", "p.json", "--state-root", str(tmp_path / "kiro-state"), "--scheduled-definition", "docs/ops/scheduled-tasks/kiro.json",
                   "--out", str(tmp_path / "o"), "--manual-run", "--request-budget", "20", "--launch-cap", "8"])
    assert rc == 0 and seen["k"]["use_gh"] is True and seen["k"]["gh_max_launches"] == 8


def test_the_cli_analyze_prepare_uses_the_gh_path(monkeypatch, tmp_path):
    seen = _capture(monkeypatch, "plan_client")
    monkeypatch.setattr(KC, "permission_refusals", lambda *a, **k: [])
    rc = cli.main(["analyze-prepare", "--package", "kiro", "--out", str(tmp_path / "a"), "--state-root", str(tmp_path / "kiro-state"), "--request-budget", "20",
                   "--launch-cap", "5", "--select", "kiro-tag-v0.16.0", "--manual-run"])
    assert rc == 2 and seen["k"]["use_gh"] is True and seen["k"]["gh_max_launches"] == 5


def test_a_launch_cap_above_the_range_is_refused_before_any_request(tmp_path):
    for bad in (0, 10):
        with pytest.raises(NT.NetError):
            GS.validate_launch_cap(bad)
    a = argparse.Namespace(plan=str(tmp_path / "nope.json"), state_root=str(tmp_path / "kiro-state"), scheduled_definition="docs/ops/scheduled-tasks/kiro.json",
                           mode="DRY_RUN", open_pr_branch=[], out=str(tmp_path / "o"), request_budget=20)
    assert KC.run(a, lambda ns: 0, gh_max_launches=10) == 2


class EtagRunner:
    """Fake gh: records the args of every launch and answers 200 with an ETag."""

    def __init__(self):
        self.calls = []

    def __call__(self, args):
        self.calls.append(list(args))
        body = json.dumps([{"name": "v0.16.0", "commit": {"sha": "a" * 40}}]).encode()
        return 0, b"HTTP/2.0 200 OK\r\nContent-Type: application/json\r\nETag: W/\"abc\"\r\n\r\n" + body, b""


def _state_with_etag(root):
    st = KRS.new_state(KC.NET_BUDGET_ID, KC.NET_SOURCE_ID, NOW)
    st["source_etags"] = {CREW_TAGS: 'W/"saved"'}
    KRS.save(KRS.check_root(root), st, NOW)


def test_kiro_collection_sends_no_if_none_match_but_the_etag_state_is_kept(tmp_path):
    reg = _crew_registry("kiro-crew-git-tags")
    root = str(tmp_path / "kiro-state")
    os.makedirs(root)
    _state_with_etag(root)
    runner = EtagRunner()
    a = argparse.Namespace(state_root=root, request_budget=20)
    client, finish = KC.plan_client(a, reg, NOW, use_gh=True, gh_runner=runner, gh_max_launches=3)
    client.get(CREW_TAGS)
    finish()
    assert runner.calls and not any("If-None-Match" in " ".join(c) for c in runner.calls)
    assert NS.etags_of(KRS.load(KRS.check_root(root))).get(CREW_TAGS) == 'W/"abc"'  # the mechanism still persists the new ETag
    assert GS.GitHubSourceClient(NT.Budget(10), runner, [CREW_TAGS], None, {CREW_TAGS: 'W/"x"'}).etags == {CREW_TAGS: 'W/"x"'}  # and the client still accepts them


def test_the_launch_cap_refuses_the_launch_after_it(tmp_path):
    reg = _crew_registry("kiro-crew-git-tags")
    root = str(tmp_path / "kiro-state")
    a = argparse.Namespace(state_root=root, request_budget=20)
    client, finish = KC.plan_client(a, reg, NOW, use_gh=True, gh_runner=EtagRunner(), gh_max_launches=1)
    client.get(CREW_TAGS)
    with pytest.raises(A.AdapterError) as e:
        client.get(CREW_TAGS)
    assert GS.LAUNCH_CAP_REACHED in str(e.value) or e.value.args and GS.LAUNCH_CAP_REACHED in " ".join(map(str, e.value.args))
    finish()


def test_the_budget_contract_covers_the_pilot_2_launch_cap():
    assert all(len(x) <= 300 for x in GS.BUDGET_CONTRACT)
    assert "launch cap 8 or less" in GS.BUDGET_GUARANTEE and "NOT guaranteed" in GS.BUDGET_GUARANTEE
    assert GS.validate_launch_cap(8) == 8


# ------------------------------------------------------------------------------------------------ the whole flow with LIMITED tags and no Releases source

def test_limited_tags_without_releases_still_reach_gate_review_and_a_draft_pr_in_the_simulated_remote(tmp_path):
    from kiro_flow_fx import FILE, README, TAGS, World, changelog, deliver, dual_flow, ingest, kiro_run, run_agents, run_integration, uid_of, build_manifest, persist, syn_file_resp
    from adp import delivery as D
    w = World(tmp_path, versions=("1.1.0",), enabled=("kiro-crew-git-tags", "kiro-crew-git-files"), declared=False)
    tags = tags_resp("v1.1.0")
    w.client = FakeClient({TAGS: A.Response(200, tags.body, NEXT), FILE: syn_file_resp("CHANGELOG.md", changelog(["1.1.0"])), README: syn_file_resp("README.md", "# KiroCrew\n")})
    assert w.reg.get("kiro-crew-release-meta")["enabled"] is False
    plan = w.plan(client=w.client)
    uid = "kiro-tag-v1.1.0"
    assert plan["package_state"] == "COLLECTION_PARTIAL" and plan["outcome"] == "UPDATES"
    assert {r["source_id"]: r["scope"] for r in plan["source_completeness"]["required"]}["kiro-crew-git-tags"] == "LIMITED"
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="DRY_RUN", client=w.client)
    assert rc == 0 and rep["analyses"] == [uid] and rep["stop_codes"] == []  # LIMITED tags are not an INCOMPLETE_COLLECTION stop
    d = os.path.join(a.out, "analyze")
    outs = run_agents(d)
    run_integration(d, outs)
    s = ingest(w, d)
    assert s["accepted"] == [uid] and s["gate_verdict"] == "REVIEW"  # REVIEW (completeness.partial reported), not BLOCK
    assert "completeness.partial" in s["gate_reason_codes"] and "completeness.failed" not in s["gate_reason_codes"]
    mdir, _ = build_manifest(w, d, uid)
    assert persist(a, d, uid, mdir) == 0
    remote = D.SimulatedRemote()
    res = deliver(w, d, remote, state_dir=os.path.join(a.state_root, "runs"))
    assert res["state"] == "DELIVERY_OK" and res["delivery"]["gate_verdict"] == "REVIEW" and res["delivery"]["overall"] == "DELIVERED"
    assert remote.log == ["write_branch", "create_pr"]


def test_a_release_less_run_with_no_changelog_section_selects_nothing_and_starts_no_agent(tmp_path):
    from kiro_flow_fx import FILE, README, TAGS, World, changelog, kiro_run, uid_of, syn_file_resp
    w = World(tmp_path, versions=("1.1.0",), enabled=("kiro-crew-git-tags", "kiro-crew-git-files"), declared=False)
    cl = changelog(["1.0.0"])  # no section for 1.1.0
    w.client = FakeClient({TAGS: A.Response(200, tags_resp("v1.1.0").body, NEXT), FILE: syn_file_resp("CHANGELOG.md", cl), README: syn_file_resp("README.md", "# KiroCrew\n")})
    plan = w.plan(client=w.client)
    d = {x["update_id"]: x for x in plan["candidates"]}["kiro-tag-v1.1.0"]
    assert d["decision"] == "EXCLUDED" and d["reason_code"] == "CHANGELOG_SECTION_NOT_FOUND" and plan["counts"]["to_process"] == 0
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="DRY_RUN", client=w.client)
    assert rep["analyses"] == [] and not os.path.exists(os.path.join(a.out, "analyze", "analysis-input", "kiro-tag-v1.1.0.json"))  # no bundle, no agent
