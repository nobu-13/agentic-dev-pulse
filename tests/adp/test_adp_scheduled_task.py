"""Scheduled Task integration (WP5). Static checks of the definitions and a SYNTHETIC flow.

Nothing is registered or executed against a scheduler. The flow tests use the synthetic registry and a fake GitHub client.
No model is called: the tests only show that the agent step is required and that the template path is not reachable.
"""
import json
import os
import re
from pathlib import Path

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import analysis as AN
from adp import cli
from adp import pipeline as PL
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
FLOW = ["clone", "sha_check", "registry_check", "remote_state", "collect", "decide", "analyze_prepare", "agent_analysis",
        "claim_verification", "analyze_ingest", "quality_gate", "delivery", "log", "credit_record"]

REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n\n## [1.0.0] - 2026-11-01\n\nold\n"
CFG = {"id": "syn", "product": "Synthetic", "repository": "example-org/example-repo", "display_name": "SYN",
       "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP", "changelog_file": "CHANGELOG.md"}
QUALITY = {"quote_limit_chars": 200, "max_string_chars": 1500, "prerelease_policy": "EXCLUDE_MVP"}


def _defs():
    return {p: json.loads((SCHED / (p + ".json")).read_text(encoding="utf-8")) for p in ("aidlc", "kiro")}


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_flow_order_and_inert(pkg):
    d = _defs()[pkg]
    assert [s["id"] for s in d["steps"]] == FLOW
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False and d["package"] == pkg
    assert d["repository"]["fresh_clone_each_run"] is True


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_uses_agentic_path_not_template_run(pkg):
    d = _defs()[pkg]
    acts = {s["id"]: s["action"] for s in d["steps"]}
    assert "adp.cli analyze-prepare" in acts["analyze_prepare"] and "adp.cli analyze-ingest" in acts["analyze_ingest"]
    assert "adp.cli plan" in acts["collect"]
    for s in d["steps"]:
        assert not re.search(r"adp\.cli run --package", s["action"]), s["id"]
    assert d["analysis_path"]["forbidden_command"] == "python3 -m adp.cli run"
    assert d["analysis_path"]["required_origin"] == "AGENT_INFERENCE"
    assert "TEMPLATE_ONLY_RESULT" in d["analysis_path"]["template_fallback"] and "failure" in d["analysis_path"]["template_fallback"]
    assert "analysis-output" in acts["agent_analysis"] and "agentic-analysis-instructions.md" in acts["agent_analysis"]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_no_updates_session_cap_and_history(pkg):
    d = _defs()[pkg]
    pc = read_json(str(ROOT / "packages" / pkg / "package.json"))
    cap = d["session"]["session_cap"]
    assert isinstance(cap, int) and 1 <= cap <= pc["max_updates_per_session"]
    assert "--latest-stable <session_cap>" in next(s["action"] for s in d["steps"] if s["id"] == "analyze_prepare")
    assert "before analyze-prepare" in d["session"]["no_updates_rule"]
    assert "No all-history" in d["session"]["history_rule"] and "never re-analyzed" in d["session"]["history_rule"]
    decide = next(s["action"] for s in d["steps"] if s["id"] == "decide")
    assert "NO_UPDATES" in decide and "Skip steps 7 to 12" in decide
    assert "PENDING" in d["session"]["cap_rule"]


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definition_never_pushes_main_or_merges(pkg):
    text = json.dumps(_defs()[pkg])
    assert "never push to main" in text.lower()
    assert not re.search(r"git push[^.]*\bmain\b", text) and "--force" not in text and "gh pr merge" not in text
    assert "NOT_MEASURED" in text


def test_run_prompt_is_paste_ready_and_consistent():
    t = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    assert "NOT registered" in t and "\u2014" not in t
    for n in range(1, 15):
        assert re.search(r"^%d\. " % n, t, re.M), n
    for needle in ("git rev-parse origin/main", "adp.cli plan", "adp.cli analyze-prepare", "adp.cli analyze-ingest",
                   "NO_UPDATES", "Do not run steps 7 to 12", "--latest-stable 3", "TEMPLATE_ONLY_RESULT",
                   "Never call `python3 -m adp.cli run`", "NOT_MEASURED", "Never push to main", "never approve or merge"):
        assert needle in t, needle
    assert "python3 -m adp.cli run --package" not in t


def test_readme_lists_flow_and_stays_inert():
    t = (SCHED / "README.md").read_text(encoding="utf-8")
    for sid in FLOW:
        assert "| %s |" % sid in t
    assert "Nothing here is registered or enabled" in t


def test_sources_still_all_disabled():
    srcs = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"]
    assert all(s["enabled"] is False for s in srcs)


# ------------------------------------------------------------------------------------------ synthetic flow

def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]),
                         make_source("syn-release-notes", role="AUXILIARY", endpoints=[REL]))


def _adapters(*releases):
    client = FakeClient({TAGS: tags_resp(*[r[0] for r in releases]),
                         REL: releases_resp(*releases), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    return {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}


def _no_template(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("DETERMINISTIC_TEMPLATE path was called")
    monkeypatch.setattr(AN, "build_record", boom)
    monkeypatch.setattr(PL.AN, "build_record", boom)


def _files(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs)


def test_plan_only_with_updates_builds_no_record_and_no_template(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    out = str(tmp_path / "plan")
    s = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, out, synthetic=True)
    assert s["outcome"] == "UPDATES" and len(s["to_process"]) == 1
    assert s["template_records_written"] == 0 and s["remote_writes"] == 0
    assert _files(out) == ["plan-summary.json", "plan.json"]


def test_no_updates_plan_needs_no_analysis_and_writes_no_bundle(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    first = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, str(tmp_path / "p1"), synthetic=True)
    plan = read_json(str(tmp_path / "p1" / "plan.json"))
    published = {d["update_id"]: {"content_sha256": d["content_sha256"], "canonical_key": d["canonical_key"]}
                 for d in plan["candidates"] if d["update_id"] in first["to_process"]}
    out = str(tmp_path / "p2")
    s = PL.plan_only(_reg(), CFG, _adapters(("v1.1.0", False, False)), NOW, out, published=published, synthetic=True)
    assert s["outcome"] == "NO_UPDATES" and s["to_process"] == [] and s["package_state"] == "COMPLETE"
    # Scheduled Task rule: NO_UPDATES ends the run, so analyze-prepare is never called and no bundle exists.
    assert not os.path.exists(os.path.join(out, "analysis-input")) and _files(out) == ["plan-summary.json", "plan.json"]


def test_updates_without_agent_output_is_a_failure_not_a_template_record(tmp_path, monkeypatch):
    _no_template(monkeypatch)
    out = str(tmp_path / "agentic")
    prep = AG.prepare(_reg(), CFG, QUALITY, _adapters(("v1.1.0", False, False)), NOW, out, synthetic=True)
    assert prep["model_called_by_python"] is False and len(prep["selected"]) == 1
    # The Kiro agent step is skipped on purpose: no analysis-output exists.
    s = AG.ingest(_reg(), CFG, QUALITY, out, NOW)
    assert [r["result"] for r in s["results"]] == ["MISSING_OUTPUT"]
    assert s["accepted"] == [] and s["exported_items"] == 0 and s["delivery_dry_run"] == [] and s["remote_writes"] == 0
    assert _files(os.path.join(out, "run", "updates")) == []
    for f in _files(out):
        assert "DETERMINISTIC_TEMPLATE" not in Path(out, f).read_text(encoding="utf-8"), f


def test_session_cap_defers_the_rest(tmp_path):
    ads = _adapters(("v1.3.0", False, False), ("v1.2.0", False, False), ("v1.1.0", False, False))
    out = str(tmp_path / "agentic")
    cfg = dict(CFG, max_updates_per_session=2)
    prep = AG.prepare(_reg(), cfg, QUALITY, ads, NOW, out, latest_stable=2, synthetic=True)
    assert len(prep["selected"]) == 2
    plan = read_json(os.path.join(out, "plan.json"))
    deferred = [d for d in plan["candidates"] if d.get("reason_code") == "NOT_SELECTED_FOR_AGENTIC_ANALYSIS"]
    assert len(deferred) == 1 and deferred[0]["decision"] == "PENDING"
    with pytest.raises(AG.AgenticError):
        AG.prepare(_reg(), cfg, QUALITY, ads, NOW, str(tmp_path / "over"), latest_stable=3, synthetic=True)


def test_cli_exposes_plan_and_agentic_commands_but_scheduled_flow_does_not_use_run():
    src = (ROOT / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    for c in ("plan", "analyze-prepare", "analyze-ingest"):
        assert 'add_parser("%s"' % c in src
    assert callable(cli.main)


def test_deploy_workflow_runs_publish_check_before_build():
    wf = (ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
    assert wf.index("adp.cli publish-check") < wf.index("npm run build")
