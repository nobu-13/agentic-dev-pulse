"""WP7.2 final hardening, Track D: a run without updates runs no Agent, writes no article and no new Preview (synthetic, no network).

A plain no-update run records Run Evidence only and reuses the existing Preview. A permission, scope or evidence change is not a plain
no-update: it stops (or re-analyses) and says so. A gate over zero update files authorizes nothing.
"""
import json
import socket
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

from adp import kiro_analysis as KA
from adp import kiro_dryrun as DR
from adp import permission_gate as PG
from adp import kiro_run_state as RS

from kiro_release_fx import STATEMENT, rewrite as rewrite_all
from test_adp_wp71_e2e import NOW, ok_run, rel, revoke, run, state

DAY = timedelta(days=1)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    monkeypatch.delenv("ADP_KIRO_VIEW", raising=False)


@pytest.fixture
def tmp_path():
    with tempfile.TemporaryDirectory(prefix="wp72-noupd-") as d:
        yield Path(d).resolve()


@pytest.fixture
def agents(monkeypatch):
    calls = []
    real = KA.stub_agent

    def counted(name, bundle):
        calls.append(name)
        return real(name, bundle)
    monkeypatch.setattr(KA, "stub_agent", counted)
    return calls


def tree(out):
    return {str(p.relative_to(out)) for p in Path(out).rglob("*") if p.is_file()}


def files_of(out, sub):
    return sorted(str(p.relative_to(out)) for p in (Path(out) / sub).rglob("*") if p.is_file()) if (Path(out) / sub).exists() else []


def test_plain_no_update_run_runs_nothing_and_writes_only_run_evidence(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    before = tree(out)
    store = {p: (out / p).read_bytes() for p in files_of(out, "kiro-analysis")}
    articles = files_of(out, "kiro-analysis")
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES" and r2["analysed"] == [] and agents == []
    assert r2["new_previews"] == 0 and r2["preview_reused"] is True and r2["preview"] == r1["preview"]
    assert not (out / "preview" / "run-002").exists()
    assert files_of(out, "kiro-analysis") == articles and all((out / p).read_bytes() == b for p, b in store.items())
    assert set(r2["decisions"].values()) == {"UNCHANGED"}
    new = tree(out) - before
    assert all(n.startswith(("runs/run-002/", "evidence/run-002.", "kiro-run/")) or n.startswith("private-review/run-002/") for n in new), sorted(new)
    assert not any(n.startswith(("preview/", "kiro-analysis/")) for n in new)
    assert list((out / "runs" / "run-002" / "gate-run" / "updates").glob("*.json")) == []


def test_two_consecutive_no_update_runs_are_idempotent(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    snap = {p: (out / p).read_bytes() for p in files_of(out, "preview") + files_of(out, "kiro-analysis")}
    st2 = dict(state(out)["analysed"]), state(out)["dryrun"]["last_preview"]
    agents.clear()
    r3 = run(d, out, "run-003", NOW + 2 * DAY)
    assert r3["update_outcome"] == "NO_UPDATES" and agents == [] and r3["new_previews"] == 0 and r3["preview"] == r1["preview"]
    assert {p: (out / p).read_bytes() for p in files_of(out, "preview") + files_of(out, "kiro-analysis")} == snap
    assert (dict(state(out)["analysed"]), state(out)["dryrun"]["last_preview"]) == st2
    assert r2["decisions"] == r3["decisions"] and files_of(out, "preview") == [r1["preview"]]


def test_a_gate_over_zero_update_files_authorizes_no_preview(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    gdir = out / "runs" / "run-002" / "gate-run"
    assert json.loads(rel(out, "runs/run-002/gate-result.json"))["verdict"] == "PASS" and not list((gdir / "updates").glob("*.json"))
    # the writer itself refuses when it is reached with a gate that judged zero update files
    class R:
        pass
    r = R()
    r.gate_res, r.gate_dir, r.run_id = json.loads(rel(out, "runs/run-002/gate-result.json")), "runs/run-002/gate-run", "run-002"
    r.path = lambda p: str(out / p)
    r.preview_authorized = False
    with pytest.raises(DR._Stop) as e:
        DR._write_preview(r, "preview/run-002/x.json", b"{}")
    assert e.value.code == "PREVIEW_BINDING_REFUSED" and "GATE_NO_UPDATE_FILES" in e.value.detail
    assert not (out / "preview" / "run-002").exists()


def test_a_content_update_still_analyses_and_writes_one_new_preview(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    p = d / "bodies" / "base"
    for f in p.iterdir():
        f.write_text(f.read_text(encoding="utf-8").replace("spec templates for teams", "spec templates for teams and groups"), encoding="utf-8")
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] == "UPDATES_FOUND" and r2["new_previews"] == 1 and r2["preview_reused"] is False
    assert r2["preview"] == "preview/run-002/kiro-view.synthetic.json" and agents != []
    assert state(out)["dryrun"]["last_preview"]["run_id"] == "run-002"


def test_an_evidence_change_is_not_a_plain_no_update(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    rewrite_all(d, lambda t: t.replace(STATEMENT, ""))  # the release status evidence disappeared: not a no-update
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] is None and r2["preview"] is None and agents == [] and r2["new_previews"] == 0
    assert r2["stop"]["step"] == 11 and not (out / "preview" / "run-002").exists()
    assert any("EVIDENCE_CHANGED" in v["classes"] for v in r2["update_detection"]["records"].values())


@pytest.mark.parametrize("stage", [PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE])
def test_a_permission_change_is_not_a_plain_no_update(tmp_path, agents, stage):
    d, out, r1 = ok_run(tmp_path)
    revoke(d, "syn-feed-b", stage)
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["update_outcome"] is None and r2["preview"] is None and agents == []
    assert not (out / "preview" / "run-002").exists() and files_of(out, "preview") == [r1["preview"]]


def test_a_view_that_changed_without_any_update_is_not_regenerated_but_stopped(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    st = state(out)
    st["dryrun"]["last_preview"]["view_sha256"] = "0" * 64  # the preview on record no longer matches what the view says now
    RS.save(out / "kiro-run", st, NOW)
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "PREVIEW_CHANGED_WITHOUT_UPDATE" and r2["stop"]["step"] == 15
    assert agents == [] and r2["preview"] is None and r2["new_previews"] == 0 and not (out / "preview" / "run-002").exists()


def test_no_update_without_an_earlier_preview_writes_none(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    st = state(out)
    st["dryrun"].pop("last_preview")  # a state written before the preview was recorded
    RS.save(out / "kiro-run", st, NOW)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["preview"] is None and r2["new_previews"] == 0 and not (out / "preview" / "run-002").exists()
