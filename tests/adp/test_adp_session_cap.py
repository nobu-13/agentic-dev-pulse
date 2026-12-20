"""OPS-003: system max (5) and effective session cap (3) are separate, and the cap is enforced in analyze-prepare."""
import json
import os
from pathlib import Path

import pytest

from adp import adapters as A
from adp import cli
from adp import limits as LIM
from adp import pipeline as PL
from adp.util import read_json
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp

ROOT = Path(__file__).resolve().parents[2]
REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nnotes\n"
CFG = {"id": "syn", "product": "Synthetic", "repository": "example-org/example-repo", "display_name": "SYN",
       "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP", "changelog_file": "CHANGELOG.md"}
QUALITY = {"quote_limit_chars": 200, "max_string_chars": 1500, "prerelease_policy": "EXCLUDE_MVP"}
VERSIONS = ("v1.6.0", "v1.5.0", "v1.4.0", "v1.3.0", "v1.2.0")


def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]),
                         make_source("syn-release-notes", role="AUXILIARY", endpoints=[REL]))


def _adapters():
    rel = [(v, False, False) for v in VERSIONS]
    client = FakeClient({TAGS: tags_resp(*VERSIONS), REL: releases_resp(*rel), FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    return {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}


def test_effective_cap_math_and_boundaries():
    assert LIM.effective_session_cap(5) == (5, "SYSTEM_MAX")
    assert LIM.effective_session_cap(5, 3) == (3, "SCHEDULED_SESSION_CAP")
    assert LIM.effective_session_cap(5, 5) == (5, "SCHEDULED_SESSION_CAP")
    assert LIM.effective_session_cap(5, 1) == (1, "SCHEDULED_SESSION_CAP")
    for bad in (0, -1, 6, True, "3", 2.5):
        with pytest.raises(ValueError):
            LIM.effective_session_cap(5, bad)
    for bad_max in (0, True, None, "5"):
        with pytest.raises(ValueError):
            LIM.effective_session_cap(bad_max, 1)


def test_check_selection():
    LIM.check_selection(3, 3)
    LIM.check_selection(0, 3)
    with pytest.raises(ValueError):
        LIM.check_selection(4, 3)


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_repo_files_keep_two_distinct_limits(pkg):
    cap = read_json(str(ROOT / "docs" / "ops" / "scheduled-tasks" / (pkg + ".json")))["session"]["session_cap"]
    mx = read_json(str(ROOT / "packages" / pkg / "package.json"))["max_updates_per_session"]
    assert cap <= mx
    assert (cap, mx) == (3, {"aidlc": 5, "kiro": 5}[pkg])  # daily values; the backfill section raises it only for a manual backfill
    assert LIM.effective_session_cap(mx, cap) == (3, "SCHEDULED_SESSION_CAP")


def test_plan_summary_carries_both_limits_and_legacy_key(tmp_path):
    out = str(tmp_path / "p")
    s = PL.plan_only(_reg(), CFG, _adapters(), NOW, out, synthetic=True, session_cap=3)
    disk = read_json(os.path.join(out, "plan-summary.json"))
    assert disk == json.loads(json.dumps(s))
    assert disk["session_cap"] == 5  # legacy key unchanged (alias of the system limit)
    assert disk["system_max_updates_per_session"] == 5
    assert disk["session_cap_requested"] == 3
    assert disk["effective_session_cap"] == 3 and disk["effective_session_cap_source"] == "SCHEDULED_SESSION_CAP"
    s2 = PL.plan_only(_reg(), CFG, _adapters(), NOW, str(tmp_path / "q"), synthetic=True)
    assert s2["session_cap"] == 5 and s2["session_cap_requested"] is None
    assert s2["effective_session_cap"] == 5 and s2["effective_session_cap_source"] == "SYSTEM_MAX"
    with pytest.raises(ValueError):
        PL.plan_only(_reg(), CFG, _adapters(), NOW, str(tmp_path / "r"), synthetic=True, session_cap=6)


@pytest.fixture
def wired(monkeypatch):
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, *a, **k: _reg()))
    monkeypatch.setattr(cli, "load_package", lambda pid, reg: (CFG, QUALITY))
    monkeypatch.setattr(cli.PL, "github_adapters", lambda *a, **k: _adapters())
    monkeypatch.setattr(cli.PL, "load_published", lambda d: {})


def _inputs(out):
    d = os.path.join(out, "analysis-input")
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


def test_cli_analyze_prepare_session_cap_end_to_end(tmp_path, wired, capsys):
    base = ["analyze-prepare", "--package", "syn", "--session-cap", "3"]
    out = str(tmp_path / "ok")
    assert cli.main(base + ["--out", out, "--latest-stable", "3"]) == 0
    assert len(_inputs(out)) == 3
    over = str(tmp_path / "over")
    assert cli.main(base + ["--out", over, "--latest-stable", "4"]) == 2
    assert "selection of 4 exceeds the session limit 3" in capsys.readouterr().err
    assert _inputs(over) == [] and not os.path.exists(os.path.join(over, "analysis-input"))
    sel = [a for v in VERSIONS[:4] for a in ("--select", "syn-release-%s" % v)]
    sel_out = str(tmp_path / "sel")
    assert cli.main(base + ["--out", sel_out] + sel) == 2
    assert not os.path.exists(os.path.join(sel_out, "analysis-input"))
    for bad in ("0", "6"):
        assert cli.main(["analyze-prepare", "--package", "syn", "--session-cap", bad, "--out", str(tmp_path / bad)]) == 2


def test_cli_without_session_cap_is_unchanged(tmp_path, wired):
    out = str(tmp_path / "n")
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out, "--latest-stable", "4"]) == 0
    assert len(_inputs(out)) == 4


def test_plan_json_records_effective_cap_and_overflow(tmp_path):
    out = str(tmp_path / "p")
    s = PL.plan_only(_reg(), CFG, _adapters(), NOW, out, synthetic=True, session_cap=3)
    plan = read_json(os.path.join(out, "plan.json"))
    assert plan["limits"]["effective_session_cap"] == 3
    assert len(s["to_process"]) > 3 and s["to_process_over_effective_cap"] == len(s["to_process"]) - 3
    s2 = PL.plan_only(_reg(), CFG, _adapters(), NOW, str(tmp_path / "q"), synthetic=True)
    assert s2["to_process_over_effective_cap"] == max(0, len(s2["to_process"]) - 5)


def test_agentic_checks_the_chosen_set_against_the_effective_cap(tmp_path):
    from adp import agentic as AG
    with pytest.raises(AG.AgenticError, match="exceeds the session limit 2"):
        AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "a"), latest_stable=3, synthetic=True, session_cap=2)
    assert not os.path.exists(str(tmp_path / "a" / "analysis-input"))
    AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "b"), latest_stable=3, synthetic=True, session_cap=3)


def test_cli_duplicate_select_ids_count_once(tmp_path, wired):
    sel = ["--select", "syn-release-v1.6.0", "--select", "syn-release-v1.6.0", "--select", "syn-release-v1.5.0"]
    out = str(tmp_path / "d")
    assert cli.main(["analyze-prepare", "--package", "syn", "--session-cap", "2", "--out", out] + sel) == 0
    assert len(_inputs(out)) == 2


@pytest.mark.parametrize("cmd", ["plan", "analyze-prepare"])
def test_cli_identity_error_is_a_clean_stop(tmp_path, wired, monkeypatch, capsys, cmd):
    from adp import identity as ID

    def boom(d):
        raise ID.IdentityError("AMBIGUOUS_IDENTITY", "syn-metadata-only-v1 (x)")
    monkeypatch.setattr(cli.PL, "load_published", boom)
    out = str(tmp_path / "e")
    assert cli.main([cmd, "--package", "syn", "--out", out]) == 2
    assert "AMBIGUOUS_IDENTITY" in capsys.readouterr().err
    assert not os.path.exists(os.path.join(out, "plan.json"))


def test_agentic_prepare_rejects_a_session_cap_above_the_system_max(tmp_path):
    from adp import agentic as AG
    with pytest.raises(AG.AgenticError):
        AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "x"), latest_stable=1, session_cap=CFG["max_updates_per_session"] + 1)


def test_analyze_prepare_plan_records_effective_cap(tmp_path):
    from adp import agentic as AG
    AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "a"), latest_stable=1, synthetic=True, session_cap=3)
    lim = read_json(str(tmp_path / "a" / "plan.json"))["limits"]
    assert lim["effective_session_cap"] == 3 and lim["max_updates_per_session"] == CFG["max_updates_per_session"]
    AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "b"), latest_stable=1, synthetic=True)
    assert read_json(str(tmp_path / "b" / "plan.json"))["limits"]["effective_session_cap"] == CFG["max_updates_per_session"]


def test_latest_stable_is_ignored_by_the_cli_check_when_select_is_given(tmp_path, wired):
    out2 = str(tmp_path / "o2")
    # --select given: latest-stable is ignored, so one selected id fits a cap of 1
    assert cli.main(["analyze-prepare", "--package", "syn", "--out", out2, "--session-cap", "1", "--latest-stable", "3",
                     "--select", "syn-release-v1.6.0"]) == 0
    assert len(_inputs(out2)) == 1


def test_select_duplicates_count_once_without_a_session_cap(tmp_path):
    from adp import agentic as AG
    sel = ["syn-release-v1.6.0", "syn-release-v1.6.0"]
    AG.prepare(_reg(), CFG, QUALITY, _adapters(), NOW, str(tmp_path / "d"), select=sel, synthetic=True)
    assert len(_inputs(str(tmp_path / "d"))) == 1


def test_kiro_backfill_values_are_apart_from_the_daily_ones():
    from adp.package import run_view
    cfg = read_json(str(ROOT / "packages" / "kiro" / "package.json"))
    assert (cfg["max_updates_per_session"], cfg["initial_tag_pages"]) == (5, 1)
    daily, bf = run_view(cfg, False), run_view(cfg, True)
    assert (daily["max_updates_per_session"], daily["initial_tag_pages"]) == (5, 1)
    assert (bf["max_updates_per_session"], bf["initial_tag_pages"]) == (300, 3)
    assert run_view({"max_updates_per_session": 5}, True) == {"max_updates_per_session": 5}
