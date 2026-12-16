"""FEAT-004 Track C: per source update detection for one record seen in RSS, Atom and HTML (synthetic only, no network)."""
import json
import os
import socket
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

from adp import kiro_analysis as KA
from adp import kiro_dryrun as DR
from adp import kiro_run_state as RS
from adp import kiro_update_detect as UD
from adp.kiro_feed import Entry

from test_adp_wp71_e2e import BODY, FEED_A, FEED_B, NOW, PAGE_C, REPO, ok_run, rel, run, set_bodies, set_transport, state, step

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
    with tempfile.TemporaryDirectory(prefix="wp72-ud-") as d:
        p = Path(d).resolve()
        assert not str(p).startswith(str(REPO.resolve()) + os.sep)
        yield p


@pytest.fixture
def agents(monkeypatch):
    """Counts Agent A / B runs (the stub agents are the only agents of the dry run)."""
    calls = []
    real = KA.stub_agent

    def counted(name, bundle):
        calls.append((name, bundle["bundle_id"]))
        return real(name, bundle)
    monkeypatch.setattr(KA, "stub_agent", counted)
    return calls


def rewrite(d, url, old, new):
    """Change the base body of one source copy only."""
    p = d / "bodies" / "base" / BODY[url]
    text = p.read_text(encoding="utf-8")
    assert old in text
    p.write_text(text.replace(old, new), encoding="utf-8")


E1_TEXT = "It requires a paid plan."


def updated(res):
    return [k for k, v in res["decisions"].items() if v == "CONTENT_UPDATE"]


# ------------------------------------------------------------------------------------------------ RSS only and HTML only
def test_rss_only_body_change_is_reanalysed_while_the_atom_body_is_unchanged(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    agents.clear()
    rewrite(d, FEED_A, E1_TEXT, E1_TEXT + " Teams can now share templates.")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "UPDATES_FOUND", r2["stop"]
    upd = updated(r2)
    assert len(upd) == 1 and r2["analysed"] == upd and r2["record_ids"] == r1["record_ids"]
    det = r2["update_detection"]["records"][upd[0]]
    assert det["classes"] == ["CONTENT_CHANGED"] and det["sources"]["CONTENT_CHANGED"] == ["syn-feed-a|rss"]
    assert det["action"] == "REANALYZE"
    assert det["per_source"]["syn-feed-a|rss"] != det["per_source"]["syn-feed-b|atom"]
    assert sorted(agents) == [("A", upd[0]), ("B", upd[0])]
    # the gate record carries the revision hash, the Atom body hash is kept separately and is unchanged
    recv2 = json.loads(rel(out, "runs/run-002/gate-run/updates/%s.json" % upd[0]))
    assert recv2["content_sha256"] == det["revision_sha256"] == state(out)["analysed"][upd[0]]
    assert recv2["source_metadata"]["kiro_body_sha256"] == json.loads(
        rel(out, "runs/run-001/gate-run/updates/%s.json" % upd[0]))["source_metadata"]["kiro_body_sha256"]


def test_rss_only_change_rerun_is_idempotent_with_zero_agent_runs(tmp_path, agents):
    d, out, _ = ok_run(tmp_path)
    rewrite(d, FEED_A, E1_TEXT, E1_TEXT + " Teams can now share templates.")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] == "UPDATES_FOUND"
    before = dict(state(out)["analysed"])
    agents.clear()
    r3 = run(d, out, "run-003", NOW + 2 * DAY)
    assert r3["outcome"] == "COMPLETED" and r3["update_outcome"] == "NO_UPDATES" and r3["analysed"] == []
    assert set(r3["decisions"].values()) == {"UNCHANGED"} and agents == []
    assert all(v["classes"] == [] and v["action"] == "NONE" for v in r3["update_detection"]["records"].values())
    assert state(out)["analysed"] == before


def test_html_only_change_records_the_previous_revision_hash(tmp_path, agents):
    d, out, _ = ok_run(tmp_path)
    prev = dict(state(out)["analysed"])
    rewrite(d, PAGE_C, E1_TEXT, E1_TEXT + " Teams can now share templates.")
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    upd = updated(r2)
    assert r2["update_outcome"] == "UPDATES_FOUND" and len(upd) == 1 and len(agents) == 2
    det = r2["update_detection"]["records"][upd[0]]
    assert det["sources"]["CONTENT_CHANGED"] == ["syn-page-c|html"]
    recv2 = json.loads(rel(out, "runs/run-002/gate-run/updates/%s.json" % upd[0]))
    assert recv2["supersedes_content_sha256"] == prev[upd[0]] != recv2["content_sha256"]
    assert recv2["source_metadata"]["kiro_update_classes"] == ["CONTENT_CHANGED"]


# ---------------------------------------------------------------------------------------------- contradicting sources
def test_contradicting_bodies_go_to_review_and_no_source_is_chosen(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    rewrite(d, PAGE_C, "Kiro IDE 1.2.0 introduces", "Kiro IDE 1.2.1 introduces")
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 11 and r2["stop"]["code"] == "UPDATE_REVIEW_REQUIRED"
    assert "SOURCES_CONFLICT" in r2["stop"]["detail"] and r2["update_outcome"] is None
    assert agents == [] and r2["analysed"] == [] and r2["preview"] is None
    # the committed state is untouched: the next run still compares with run-001
    assert state(out)["dryrun"]["last_complete_run"] == "run-001"


def test_contradiction_on_a_first_run_is_review_too(tmp_path, agents):
    from test_adp_wp71_e2e import fx
    d = fx(tmp_path)
    rewrite(d, PAGE_C, "Kiro IDE 1.2.0 introduces", "Kiro IDE 1.2.1 introduces")
    res = run(d, tmp_path / "out", "run-001", NOW)
    assert res["stop"]["code"] == "UPDATE_REVIEW_REQUIRED" and agents == []


def test_a_shorter_summary_is_not_a_contradiction():
    a = Entry("s-a", "rss", "T", "https://x.example/a", text="Kiro IDE 1.2.0 adds X.")
    b = Entry("s-b", "atom", "T", "https://x.example/a", text="Kiro IDE 1.2.0 adds X in us-east-1 and runs 2x faster.")
    assert UD.conflicts([a, b]) == []
    c = b.with_(source_id="s-c", kind="html", text="Kiro IDE 1.2.1 adds X.")
    assert UD.conflicts([a, c]) == ["s-a|rss vs s-c|html"]


# ----------------------------------------------------------------------------------------------- metadata change kinds
def test_validator_only_change_is_nonanalytic_and_runs_no_agent(tmp_path, agents):
    d, out, _ = ok_run(tmp_path)
    set_bodies(d, "base", headers={"ETag": '"syn-2"'})
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] == "NO_UPDATES" and agents == [] and r2["analysed"] == []
    assert set(r2["update_detection"]["pages"].values()) == {"METADATA_CHANGED_NONANALYTIC"}
    assert all(v["action"] == "NONE" for v in r2["update_detection"]["records"].values())


def _rec(members):
    return type("R", (), {"members": members})()


def _obs(members, product=None, scope="s" * 64, evidence=None):
    return UD.observe(_rec(members), [{"source_id": m.source_id, "text": m.text} for m in members], product, scope,
                      evidence or {"release_status": "unknown", "code": "NO_STATEMENT", "basis": None})


A = Entry("s-a", "rss", "Kiro IDE 1.2.0", "https://x.example/a", guid="g1", date="2026-03-01", version="1.2.0", text="Adds X.")
B = Entry("s-b", "atom", "Kiro IDE 1.2.0", "https://x.example/a", date="2026-03-01", version="1.2.0", text="Adds X.")


@pytest.mark.parametrize("change,cls", [
    (dict(version="1.2.1"), "METADATA_CHANGED_ANALYTIC"),
    (dict(date="2026-03-02"), "METADATA_CHANGED_ANALYTIC"),
    (dict(product="cli"), "METADATA_CHANGED_ANALYTIC"),
    (dict(labels=("Preview",)), "METADATA_CHANGED_ANALYTIC"),
    (dict(text="Adds X and Y."), "CONTENT_CHANGED"),
    (dict(title="Kiro IDE 1.2.0 (revised)"), "CONTENT_CHANGED"),
])
def test_analytic_changes_reanalyse(change, cls):
    prev, cur = _obs([A, B]), _obs([A.with_(**change), B])
    r = UD.detect(prev, cur)
    assert cls in r["classes"] and r["action"] == "REANALYZE"
    assert UD.revision_hash(prev) != UD.revision_hash(cur)


def test_guid_change_is_nonanalytic():
    prev, cur = _obs([A, B]), _obs([A.with_(guid="g2"), B])
    r = UD.detect(prev, cur)
    assert r["classes"] == ["METADATA_CHANGED_NONANALYTIC"] and r["action"] == "NONE"
    assert UD.revision_hash(prev) == UD.revision_hash(cur)


@pytest.mark.parametrize("kw,cls", [
    (dict(product="Kiro"), "METADATA_CHANGED_ANALYTIC"),  # availability product
    (dict(scope="t" * 64), "METADATA_CHANGED_ANALYTIC"),  # evidence scope
    (dict(evidence={"release_status": "stable", "code": None, "basis": {"statement": "Release status: stable."}}), "EVIDENCE_CHANGED"),
])
def test_record_level_analytic_changes(kw, cls):
    r = UD.detect(_obs([A, B]), _obs([A, B], **kw))
    assert cls in r["classes"] and r["action"] == "REANALYZE" and r["sources"][cls] == ["record"]


def test_source_added_and_removed():
    c = Entry("s-c", "html", "Kiro IDE 1.2.0", "https://x.example/a", date="2026-03-01", version="1.2.0", text="Adds X.")
    r = UD.detect(_obs([A, B]), _obs([A, B, c]))
    assert r["classes"] == ["SOURCE_ADDED"] and r["sources"]["SOURCE_ADDED"] == ["s-c|html"] and r["action"] == "REANALYZE"
    r = UD.detect(_obs([A, B]), _obs([A]))
    assert r["classes"] == ["SOURCE_REMOVED"] and r["sources"]["SOURCE_REMOVED"] == ["s-b|atom"] and r["action"] == "REANALYZE"


def test_unexplained_input_change_is_review():
    prev, cur = _obs([A, B]), _obs([A, B])
    cur = dict(cur, input_sha256="f" * 64)
    r = UD.detect(prev, cur)
    assert r["classes"] == ["UNDECIDABLE"] and r["action"] == "REVIEW"


def test_no_previous_observation_records_a_baseline():
    r = UD.detect(None, _obs([A, B]))
    assert r["classes"] == ["BASELINE_RECORDED"] and r["action"] == "NONE"


def test_observation_holds_hashes_not_source_text():
    o = _obs([A.with_(text="Secret looking text 12345."), B])
    assert "Secret looking" not in json.dumps(o)


# ------------------------------------------------------------------------------------------------ run level classes
@pytest.mark.parametrize("step_,code,status,cls", [
    (4, "HTTP_503", "INTERRUPTED", "FETCH_FAILED"),
    (4, "HTTP_404", "FAILED", "FETCH_FAILED"),
    (4, "TIMEOUT", "INTERRUPTED", "FETCH_FAILED"),
    (4, "PARSE_ERROR", "FAILED", "FETCH_FAILED"),
    (4, "REQUEST_LIMIT_SESSION", "BUDGET_EXHAUSTED", "INCOMPLETE_COLLECTION"),
    (4, "BATCH_LIMIT", "BUDGET_EXHAUSTED", "INCOMPLETE_COLLECTION"),
    (2, "BUDGET_EXPIRED", "BUDGET_EXHAUSTED", "INCOMPLETE_COLLECTION"),
    (11, "GATE_BLOCK", "BLOCKED_GATE", None),
])
def test_stop_class(step_, code, status, cls):
    assert UD.stop_class(step_, code, status) == cls


def test_a_fetch_failure_is_never_read_as_source_removed(tmp_path, agents):
    d, out, _ = ok_run(tmp_path)
    set_transport(d, PAGE_C, [{"status": 404}])
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 4
    assert r2["update_detection"]["run_class"] == "FETCH_FAILED" and r2["update_detection"]["records"] == {}
    assert agents == [] and r2["update_outcome"] is None
    assert set(state(out)["dryrun"]["observed"]) == set(state(out)["analysed"])  # the committed observations are untouched


# --------------------------------------------------------------------------------------------- legacy state migration
def test_legacy_state_without_observations_records_a_baseline_and_is_not_reanalysed(tmp_path, agents):
    d, out, r1 = ok_run(tmp_path)
    root = str(Path(out) / "kiro-run")
    st = RS.load(root)
    body = {}
    for rid in r1["record_ids"]:
        recv2 = json.loads(rel(out, "runs/run-001/gate-run/updates/%s.json" % rid))
        body[rid] = recv2["source_metadata"]["kiro_body_sha256"]
    st["dryrun"].pop("observed")  # a WP7.1 / FEAT-003 state: single body hash per record, no observation
    st["analysed"] = dict(body)
    st["seen"] = dict(body)
    for rid in body:
        st["dryrun"]["analysis"][rid]["content_sha256"] = body[rid]
    RS.save(root, st, NOW)
    agents.clear()
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES" and agents == [], r2["stop"]
    assert all(v["classes"] == ["BASELINE_RECORDED"] for v in r2["update_detection"]["records"].values())
    st2 = state(out)
    assert all(st2["analysed"][rid] == r2["update_detection"]["records"][rid]["revision_sha256"] for rid in body)
    # after the baseline an RSS only change is detected
    rewrite(d, FEED_A, E1_TEXT, E1_TEXT + " Teams can now share templates.")
    r3 = run(d, out, "run-003", NOW + 2 * DAY)
    assert r3["update_outcome"] == "UPDATES_FOUND" and len(updated(r3)) == 1


def test_step8_still_reports_raw_page_changes(tmp_path):
    d, out, _ = ok_run(tmp_path)
    rewrite(d, FEED_A, E1_TEXT, E1_TEXT + " Teams can now share templates.")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert step(r2, 8)["changes"][FEED_A] == "CONTENT_CHANGED_VALIDATORS_SAME" and step(r2, 8)["changes"][FEED_B] == "UNCHANGED"
