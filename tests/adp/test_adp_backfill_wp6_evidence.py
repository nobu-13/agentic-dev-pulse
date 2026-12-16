"""The committed WP6 (Historical Backfill) evidence is consistent and its metrics are recomputed from it. Reads files only."""
import hashlib
import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
BF = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "backfill")
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from adp import dual as DU  # noqa: E402
from adp.util import read_json  # noqa: E402
import backfill_wp6_metrics as M  # noqa: E402
import backfill_wp6_tagonly_check as T  # noqa: E402

SNAPSHOT = "4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b"
METADATA_ONLY = ["v0.1.%d" % n for n in range(7)]


def _p(*a):
    return os.path.join(BF, *a)


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _run(*args):
    return subprocess.run([sys.executable] + list(args), cwd=ROOT, check=True, capture_output=True)


def test_metrics_are_recomputed_from_the_committed_evidence(tmp_path):
    out = tmp_path / "m.json"
    _run(os.path.join(ROOT, "scripts", "backfill_wp6_metrics.py"), "metrics", "--out", str(out))
    assert json.load(open(out)) == read_json(_p("metrics.json"))


def test_totals_add_up_and_nothing_blocks():
    m = read_json(_p("metrics.json"))
    t, rows = m["totals"], m["versions"]
    assert t["versions"] == len(rows) == 27 and m["snapshot_sha256"] == SNAPSHOT
    assert t["units_cited"] + t["minor_units"] + t["not_analyzed_units"] == t["units_total"]
    assert t["claims_total"] == sum(t["claims_by_kind"].values()) == sum(r["claims"]["total"] for r in rows)
    assert t["gate_verdicts"] == {"REVIEW": 27} and t["gate_block_failures"] == 0
    assert t["agent_seconds_reported"]["total"] == sum(r["agent_seconds_reported"]["total"] for r in rows) == 13234
    assert t["review_queue"]["total"] == sum(t["review_queue"][k] for k in ("P1", "P2", "P3", "P4"))
    assert t["versions_with_revisions"] == ["v2.11.3", "v2.12.0"]
    for r in rows:
        assert r["review_status"] != "PUBLISHED"
        assert r["minor"]["groups"] == r["minor"]["groups_with_reason_ja_and_en"], r["version"]
        assert r["units"]["cited"] + r["units"]["minor"] + r["units"]["not_analyzed"] == r["units"]["total"], r["version"]


def test_source_measures_agree_with_the_record_where_both_know_the_same_thing():
    idx, src = read_json(_p("index.json")), read_json(_p("source-measures.json"))
    assert sorted(src["versions"]) == sorted(idx["versions"]) and len(src["versions"]) == 27
    for v, e in idx["versions"].items():
        rec = M.record_of(M.paths(idx, v)["record"])
        cc, s = rec["source_metadata"]["change_coverage"], src["versions"][v]
        assert s["units_total"] == cc["units_total"] and sum(len(i["unit_ids"]) for i in s["minor_items"]["items"]) == cc["minor"]
        flags = {}
        for f in rec["source_metadata"].get("quality_flags") or []:
            flags[f["code"]] = flags.get(f["code"], 0) + 1
        assert s["quality_flags_by_code"] == flags, v
        assert len(s["bundle_file_sha256"]) == 64
        if "input_bundle" in e:
            assert s["bundle_input_sha256"] == e["input_bundle"]["input_sha256"] and s["bundle_file_sha256"] == e["input_bundle"]["file_sha256"]


def test_source_measures_are_recomputed_when_the_work_tree_bundles_exist(tmp_path):
    if not os.path.isdir(os.path.join(M.DEFAULT_WORK, "wp6", "v2.1.6", "work", "analysis-input")):
        pytest.skip("local-only variant: the 27-version work tree (%s) is never committed. Alternative that always runs: test_source_measures_are_recomputed_from_a_synthetic_work_tree (v2.12.0 bundle) and test_source_measures_agree_with_the_record_where_both_know_the_same_thing" % M.DEFAULT_WORK)
    out = tmp_path / "s.json"
    _run(os.path.join(ROOT, "scripts", "backfill_wp6_metrics.py"), "source-measures", "--out", str(out))
    assert json.load(open(out)) == read_json(_p("source-measures.json"))


def test_source_measures_are_recomputed_from_a_synthetic_work_tree(tmp_path, monkeypatch):
    """Runs everywhere (CI included). The WP6 work tree is local-only, so this builds an isolated one under tmp_path: the one input bundle that IS committed
    (v2.12.0, wp4-rev1) is copied to wp6/<version>/work/analysis-input/<uid>.json under a stand-in version, which sends cmd_source_measures through its
    work-root branch. The recomputed entry must equal the committed v2.12.0 entry, so a change to the measuring code or to the committed numbers fails here."""
    import argparse
    idx = M.load_index()
    real, uid = M.paths(idx, "v2.12.0"), idx["versions"]["v2.12.0"]["uid"]
    committed = read_json(_p("source-measures.json"))["versions"]["v2.12.0"]
    bundle = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", idx["versions"]["v2.12.0"]["base"], "analysis-input", uid + ".json")
    work = tmp_path / "work-root" / "wp6" / "v9.9.9" / "work" / "analysis-input"
    work.mkdir(parents=True)
    shutil.copy(bundle, work / (uid + ".json"))
    monkeypatch.setattr(M, "load_index", lambda: {"versions": {"v9.9.9": {"uid": uid}}})
    monkeypatch.setattr(M, "paths", lambda _idx, _v: real)
    out = tmp_path / "s.json"
    M.cmd_source_measures(argparse.Namespace(work_root=str(tmp_path / "work-root"), out=str(out)))
    assert json.load(open(out))["versions"]["v9.9.9"] == committed


def test_source_measures_fail_when_the_work_tree_bundle_is_missing(tmp_path, monkeypatch):
    import argparse
    monkeypatch.setattr(M, "load_index", lambda: {"versions": {"v9.9.9": {"uid": "none"}}})
    monkeypatch.setattr(M, "paths", lambda _idx, _v: {})
    with pytest.raises(Exception):
        M.cmd_source_measures(argparse.Namespace(work_root=str(tmp_path), out=str(tmp_path / "s.json")))


def test_index_hashes_match_the_files_and_registrations_match_the_outputs():
    idx = read_json(_p("index.json"))
    assert _sha(_p("backfill-state-final.json")) == idx["backfill_state_sha256"]
    for v, e in idx["versions"].items():
        p = M.paths(idx, v)
        a, b, integ = read_json(p["a"]), read_json(p["b"]), read_json(p["integration"])
        runs = read_json(p["manifest"])["runs"]
        uid = e["uid"]
        assert runs["A"]["outputs"][uid]["output_sha256"] == DU.output_sha256(a) == integ["a_output_sha256"], v
        assert runs["B"]["outputs"][uid]["output_sha256"] == DU.output_sha256(b) == integ["b_output_sha256"], v
        assert runs["INTEGRATION"]["outputs"][uid]["output_sha256"] == DU.output_sha256(integ), v
        assert all(runs[r]["status"] == "COMPLETED" and runs[r]["session_ref"] for r in runs), v
        assert M.record_of(p["record"])["content_sha256"] == e["record_content_sha256"]
        if "files" in e:
            for name, h in e["files"].items():
                assert _sha(_p("versions", v, name)) == h, (v, name)
            assert e["input_bundle"]["committed"] is False and len(e["input_bundle"]["file_sha256"]) == 64
            assert not os.path.exists(_p("versions", v, "analysis-input"))
    # v2.1.6 Integration saw "b05771..." in WORKSPACE.json: it is the hash of the empty worksheet file given to every role, not B's output hash
    s = M.paths(idx, "v2.1.6")
    assert read_json(s["manifest"])["runs"]["B"]["outputs"]["aidlc-tag-v2.1.6"]["output_sha256"] == read_json(s["integration"])["b_output_sha256"]
    assert read_json(s["integration"])["b_output_sha256"].startswith("1040fd76") and not read_json(s["integration"])["b_output_sha256"].startswith("b05771")


def test_no_input_bundle_is_committed_under_backfill_evidence():
    for d, _, files in os.walk(BF):
        assert "analysis-input" not in d.split(os.sep)
        for f in files:
            assert f != "plan.json"


def test_state_is_all_done_and_nothing_is_publishable():
    st = read_json(_p("backfill-state-final.json"))
    assert st["snapshot_sha256"] == SNAPSHOT and len(st["items"]) == 34
    assert all(i["status"] == "DONE" for i in st["items"].values())
    for i in st["items"].values():
        assert i["candidate"]["publishable"] is False and i["candidate"]["human_approval"] == "NOT_GRANTED"
        assert i["credits"]["status"] == "NOT_MEASURED"
        assert (i["tier"] == "METADATA_ONLY") == (i["version"] in METADATA_ONLY)
    for i in (i for i in st["items"].values() if i["tier"] == "METADATA_ONLY"):
        assert i["candidate"]["kind"] == "METADATA_ONLY" and i["section_sha256"] is None


def test_metadata_only_candidates_carry_no_analysis_and_pass_their_gate_check():
    rep = read_json(_p("metadata-only", "report.json"))
    assert rep["analysis"] == "NONE" and [c["version"] for c in rep["candidates"]] == METADATA_ONLY
    idx = read_json(_p("index.json"))
    for c in rep["candidates"]:
        assert c["gate_check"] == "PASS" and c["errors"] == [] and c["publishable"] is False and c["human_approval"] == "NOT_GRANTED"
        assert c["state_status"] == "DONE"
        rec = read_json(_p("metadata-only", "candidates", c["version"] + ".json"))
        assert rec["record_kind"] == "METADATA_ONLY" and rec["analysis_state"] == "NOT_ANALYZED" and "summary" not in rec
        assert rec["content_sha256"] == c["content_sha256"] == idx["metadata_only"][c["version"]]["content_sha256"]
        assert _sha(_p("metadata-only", "candidates", c["version"] + ".json")) == idx["metadata_only"][c["version"]]["file_sha256"]


def test_tag_only_records_and_site_data_show_tag_only_without_a_github_release(tmp_path):
    out = tmp_path / "t.json"
    _run(os.path.join(ROOT, "scripts", "backfill_wp6_tagonly_check.py"), "--out", str(out))
    assert json.load(open(out)) == read_json(_p("tag-only-release-status.json"))
    rows = T.check()["versions"]
    assert [r["version"] for r in rows] == ["v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18"]
    for r in rows:
        assert r["record_classification"] == "TAG_ONLY" and r["github_release_exists"] is False and r["site_index_release_classification"] == "TAG_ONLY"
        assert r["tag_only_shown"] is True and r["record_published_date"] is None


def test_agent_notes_and_stamps_are_kept():
    assert "SC10" in open(_p("AGENT-NOTES.md"), encoding="utf-8").read()
    assert len(open(_p("orchestrator-stamps.txt")).read().split()) == 18
    t = open(_p("RESUME.md"), encoding="utf-8").read()
    assert SNAPSHOT in t and "Next targets: none" in t
    assert "\u2014" not in t
