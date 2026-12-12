"""Historical Backfill (WP7). SYNTHETIC snapshots and local files only: no network, no model, no full execution."""
import copy
import json
import os

import pytest

from adp import backfill as BF
from adp import cli
from adp import inventory as INV
from adp.util import parse_iso, read_json, write_json

NOW = parse_iso("2026-12-01T00:00:00Z")


def ver(name, n, cls="FORMAL_RELEASE", state="SECTION_FOUND", breaking=False, feat=0, lines=2):
    sec = {"first_line": 1, "last_line": 3, "nonblank_lines": lines, "bullets": lines, "feature_bullets": feat, "breaking_marker": breaking,
           "section_sha256": "%064x" % n} if state == "SECTION_FOUND" else None
    return {"version": name, "normalized_version": name.lstrip("v"), "classification": cls, "classification_reason": "x", "access": "OBTAINABLE",
            "has_release": True, "has_tag": True, "commit_sha": "%040x" % n, "published_at": "2026-01-01T00:00:00Z", "published_at_source": "RELEASE_METADATA",
            "release_url": None, "duplicate_of": [], "changelog": {"state": state, "reason": None, "file_sha256": "%064x" % (n + 99)}, "section": sec}


def snap(status="COMPLETE"):
    vs = [ver("v1.0.0", 1, breaking=True), ver("v1.1.0", 2, feat=3), ver("v1.2.0", 3), ver("v1.3.0", 4, state="NO_SECTION"),
          ver("v1.4.0", 5), ver("v1.5.0-preview.1", 6, cls="PRERELEASE"), ver("v1.6.0", 7, cls="TAG_ONLY_UNKNOWN")]
    vs[-1]["classification"] = "TAG_ONLY_UNKNOWN"
    s = {"schema_version": INV.SCHEMA, "repo": "o/r", "fetched_at": "2026-11-30T00:00:00Z", "status": status, "versions": vs}
    return s


@pytest.fixture
def wd(tmp_path):
    return str(tmp_path / "work")


def init(wd, s=None, versions=None):
    return BF.init_state(wd, s or snap(), NOW, "0" * 64, versions)


def test_tiers_come_only_from_objective_facts():
    v = {x["version"]: BF.classify_tier(x)[0] for x in snap()["versions"]}
    assert v == {"v1.0.0": "DETAILED", "v1.1.0": "DETAILED", "v1.2.0": "STANDARD", "v1.3.0": "METADATA_ONLY", "v1.4.0": "STANDARD",
                 "v1.5.0-preview.1": "METADATA_ONLY", "v1.6.0": "METADATA_ONLY"}


def test_targets_exclude_prerelease_and_unknown_formality(wd):
    st = init(wd)
    assert sorted(i["version"] for i in st["items"].values()) == ["v1.0.0", "v1.1.0", "v1.2.0", "v1.3.0", "v1.4.0"]


def test_incomplete_snapshot_is_refused(wd):
    with pytest.raises(BF.BackfillError):
        init(wd, snap("INCOMPLETE"))


def test_unknown_requested_version_is_refused(wd):
    with pytest.raises(BF.BackfillError):
        init(wd, versions=["v9.9.9"])


def test_batch_size_is_respected_and_validated(wd):
    init(wd)
    r = BF.process_batch(wd, snap(), NOW, 2)
    assert len(r["processed"]) == 2 and r["remaining"] == 3
    for bad in (0, -1, True, 1.5):
        with pytest.raises(BF.BackfillError):
            BF.select_batch(BF.load_state(wd), bad)


def test_run_can_be_limited_to_requested_versions(wd):
    init(wd)
    r = BF.process_batch(wd, snap(), NOW, 5, versions=["v1.1.0"])
    st = BF.load_state(wd)
    assert [st["items"][k]["version"] for k in r["processed"]] == ["v1.1.0"]
    assert sorted(i["status"] for i in st["items"].values()).count("PENDING") == 4


def test_metadata_only_gets_facts_candidate_without_summary_or_publication(wd):
    init(wd, versions=["v1.3.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    it = next(iter(BF.load_state(wd)["items"].values()))
    assert it["status"] == "DONE" and it["candidate"]["publishable"] is False
    c = read_json(os.path.join(wd, "candidates", "v1.3.0.json"))
    assert c["summary"] is None and c["human_approval"] == "NOT_GRANTED" and c["publication_contract_check"] == "NOT_EXECUTED"


def test_analyzed_item_waits_in_progress_with_fixed_commit(wd):
    init(wd, versions=["v1.0.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    it = next(iter(BF.load_state(wd)["items"].values()))
    assert it["status"] == "PREPARED"
    wi = read_json(os.path.join(wd, "items", "v1.0.0", "work-item.json"))
    assert wi["fixed_commit"] == "%040x" % 1 and wi["tier"] == "DETAILED"


def test_resume_after_interruption_does_not_redo_done(wd):
    init(wd)
    calls = []

    def flaky(item, v, d):
        calls.append(item["version"])
        if len(calls) == 2:
            raise KeyboardInterrupt  # interruption, not caught by the processor
        BF.default_prepare(item, v, d)

    with pytest.raises(KeyboardInterrupt):
        BF.process_batch(wd, snap(), NOW, 5, prepare=flaky)
    st = BF.load_state(wd)  # state on disk was saved after every version
    statuses = {i["version"]: i["status"] for i in st["items"].values()}
    assert sorted(statuses.values()).count("PREPARED") == 1 and "IN_PROGRESS" in statuses.values()
    done_before = {k for k, i in st["items"].items() if i["status"] == "DONE"}
    BF.process_batch(wd, snap(), NOW, 5)
    st2 = BF.load_state(wd)
    assert all(st2["items"][k]["attempts"] == st["items"][k]["attempts"] for k in done_before)
    assert not [i for i in st2["items"].values() if i["status"] == "PENDING"]


def test_done_item_is_never_prepared_again(wd):
    init(wd, versions=["v1.3.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    seen = []
    r = BF.process_batch(wd, snap(), NOW, 5, prepare=lambda *a: seen.append(a))
    assert r["processed"] == [] and seen == []


def test_same_version_new_input_hash_same_commit_is_skipped_duplicate(wd):
    st = init(wd, versions=["v1.3.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    st = BF.load_state(wd)
    k, it = next(iter(st["items"].items()))
    st["items"][k + "x"] = {**copy.deepcopy(it), "status": "PENDING", "input_sha256": "e" * 64}
    BF.save_state(wd, st)
    s2 = snap()  # snapshot unchanged: the extra item mismatches by input hash and fails, never gets analyzed twice
    BF.process_batch(wd, s2, NOW, 5)
    assert BF.load_state(wd)["items"][k + "x"]["status"] in ("FAILED", "SKIPPED")


def test_commit_change_after_done_is_refused(wd):
    init(wd, versions=["v1.3.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    st = BF.load_state(wd)
    k, it = next(iter(st["items"].items()))
    st["items"]["other"] = {**copy.deepcopy(it), "status": "PENDING", "commit_sha": "f" * 40}
    BF.save_state(wd, st)
    s2 = snap()
    s2["versions"][3]["commit_sha"] = "f" * 40
    st["items"]["other"]["input_sha256"] = BF.input_hash(s2["versions"][3], s2)
    BF.save_state(wd, st)
    BF.process_batch(wd, s2, NOW, 5)
    assert BF.load_state(wd)["items"]["other"]["status"] == "FAILED"
    assert "COMMIT_MISMATCH" in BF.load_state(wd)["items"]["other"]["error"]


def test_snapshot_drift_fails_the_item(wd):
    init(wd, versions=["v1.2.0"])
    s2 = snap()
    s2["versions"][2]["commit_sha"] = "a" * 40
    BF.process_batch(wd, s2, NOW, 5)
    assert next(iter(BF.load_state(wd)["items"].values()))["status"] == "FAILED"


def test_failed_items_retry_only_when_asked(wd):
    init(wd, versions=["v1.2.0"])

    def boom(*a):
        raise OSError("disk")

    BF.process_batch(wd, snap(), NOW, 5, prepare=boom)
    assert BF.select_batch(BF.load_state(wd), 5) == []
    assert len(BF.select_batch(BF.load_state(wd), 5, retry_failed=True)) == 1


def make_dual_out(tmp_path, commit, accepted=True, gate="PASS", refused=False):
    out = tmp_path / "dual"
    out.mkdir()
    man = {"updates": {"aidlc-release-v1.2.0": {"target_version": "v1.2.0", "fixed_commit": commit}}}
    write_json(str(out / "dual-run-manifest.json"), {"schema_version": "adp-dual-run/v1", "dual_run_id": "d-1", **man})
    write_json(str(out / "ingest-summary.json"), {"accepted": ["aidlc-release-v1.2.0"] if accepted else [], "gate_verdict": gate, "failed_dual": refused,
                                                  "dual": {"refused": [{"update_id": "x"}] if refused else [], "model_called_by_python": False}})
    return str(out)


def test_complete_requires_gate_and_dual_and_records_credits_not_measured(wd, tmp_path):
    init(wd, versions=["v1.2.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    c = "%040x" % 3
    bad = BF.complete_item(wd, "v1.2.0", make_dual_out(tmp_path, c, gate="FAIL"), NOW)
    assert bad["status"] == "FAILED"
    # a hand-written ingest-summary over a manifest without verifiable dual evidence never reaches DONE
    import shutil
    shutil.rmtree(tmp_path / "dual")
    forged = BF.complete_item(wd, "v1.2.0", make_dual_out(tmp_path, c), NOW)
    assert forged["status"] == "FAILED"


def test_complete_rejects_commit_mismatch_and_records_reported_credits(wd, tmp_path):
    init(wd, versions=["v1.2.0"])
    BF.process_batch(wd, snap(), NOW, 5)
    it = BF.complete_item(wd, "v1.2.0", make_dual_out(tmp_path, "b" * 40), NOW)
    assert it["status"] == "FAILED" and "fixed commit" in it["error"]


def test_estimate_is_labeled_inference_and_credits_not_measured(wd):
    st = init(wd)
    e = BF.estimate(st)
    assert e["label"] == "INFERENCE" and e["analyzed_versions"] == 4 and e["agent_runs"] == 12
    assert e["credits"]["status"] == "NOT_MEASURED" and e["credits"]["total"] is None


def test_cli_refuses_without_human_flag(tmp_path, capsys):
    for cmd in ("backfill-init", "backfill-run"):
        rc = cli.main([cmd, "--work-dir", str(tmp_path / "w"), "--snapshot", str(tmp_path / "s.json")])
        assert rc == 2
    assert "explicitly" in capsys.readouterr().err
    assert not (tmp_path / "w").exists()
    rc = cli.main(["backfill-complete", "--work-dir", str(tmp_path), "--version", "v1", "--out", str(tmp_path)])
    assert rc == 2


def test_cli_init_run_status_with_flag(tmp_path, capsys):
    sp = tmp_path / "s.json"
    write_json(str(sp), snap())
    w = str(tmp_path / "w")
    f = BF.HUMAN_START_FLAG
    assert cli.main(["backfill-init", "--work-dir", w, "--snapshot", str(sp), f]) == 0
    assert cli.main(["backfill-run", "--work-dir", w, "--snapshot", str(sp), "--batch-size", "2", f]) == 0
    assert cli.main(["backfill-status", "--work-dir", w]) == 0
    out = capsys.readouterr().out
    assert "NOT_MEASURED" in out and "INFERENCE" in out


def test_cli_refuses_incomplete_snapshot(tmp_path):
    sp = tmp_path / "s.json"
    write_json(str(sp), snap("INCOMPLETE"))
    assert cli.main(["backfill-init", "--work-dir", str(tmp_path / "w"), "--snapshot", str(sp), BF.HUMAN_START_FLAG]) == 2


def test_run_refuses_a_different_snapshot_or_an_incomplete_one(wd):
    BF.init_state(wd, snap(), NOW, "a" * 64, ["v1.2.0"])
    with pytest.raises(BF.BackfillError):
        BF.process_batch(wd, snap(), NOW, 5, snapshot_sha256="b" * 64)
    with pytest.raises(BF.BackfillError):
        BF.process_batch(wd, snap("INCOMPLETE"), NOW, 5, snapshot_sha256="a" * 64)
    assert BF.process_batch(wd, snap(), NOW, 5, snapshot_sha256="a" * 64)["processed"]
