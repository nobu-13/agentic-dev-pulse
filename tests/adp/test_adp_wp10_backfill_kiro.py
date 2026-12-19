"""WP10: the Historical Backfill for package kiro (adp.backfill_kiro, backfill-init / backfill-run / backfill-complete / backfill-status through the common CLI) and the manual
batch that raises the kiro-run analysis cap from 3 to the batch size. Offline: synthetic Kiro Crew repository (kiro_flow_fx), no network, no model."""
import argparse
import json
import os

import pytest
from adp import backfill as BF
from adp import backfill_kiro as BK
from adp import cli
from adp import kiro_cli as KC
from adp import kiro_pipeline as KP
from adp import run_state as RS
from adp.util import REPO_ROOT, read_json, sha256_bytes, write_json
from adp_helpers import NOW
from kiro_flow_fx import DEFN, World, uid_of
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

HUMAN = BF.HUMAN_START_FLAG
VERSIONS = ("1.4.0", "1.3.0", "1.2.0", "1.1.0", "1.0.0")
CHANGELOG = "# Changelog\n\n" + "\n".join("## [%s] - 2026-12-01\n\n### Added\n\n- one\n- two\n- three\n- four\n" % v for v in VERSIONS)


def _plan(decisions):
    """A package kiro plan.json shape with the given {update_id: (decision, reason)} (what build_inventory reads)."""
    cands = [{"update_id": u, "decision": d, "content_sha256": sha256_bytes(u.encode()),
              "canonical_key": "https://example.org/" + u, "source_ids": ["kiro-x"], **({"reason_code": r} if r else {})} for u, (d, r) in decisions.items()]
    return {"package": "kiro", "generated_at": "2026-12-19T00:00:00Z", "outcome": "UPDATES", "package_state": "COLLECTION_PARTIAL", "candidates": cands,
            "source_completeness": {"required": [{"source_id": "kiro-x", "status": "OK", "scope": "COMPLETE_HISTORY", "inventory_count": len(cands)}]}}


DEC = {"kiro-tag-v1.4.0": ("NEW", None), "kiro-tag-v1.3.0": ("NEW", None), "kiro-tag-v1.2.0-rc.1": ("EXCLUDED", "PRERELEASE_NO_TECHNICAL_EVIDENCE"),
       "kiro-tag-v1.1.0": ("EXCLUDED", "CHANGELOG_SECTION_NOT_FOUND"), "kiro-tag-v0.9.0": ("EXCLUDED", "CHANGELOG_SECTION_NOT_FOUND"),
       "kiro-changelog-crew-1-4": ("NEW", None), "kiro-changelog-crew-0-9": ("NEW", None), "kiro-changelog-cli-3-13": ("NEW", None),
       "kiro-changelog-models-fable-5-2-active": ("NEW", None), "kiro-blog-android": ("NEW", None), "kiro-file-readme.md": ("EXCLUDED", "SUPPORTING_FILE_ONLY")}


def _snap(tmp_path, decisions=DEC, text=CHANGELOG, runs=None):
    return BK.build_inventory(_plan(decisions), "a" * 64, NOW, text, {"source": "FILE"}, runs)


def _write(tmp_path, snap):
    p = str(tmp_path / "inv.json")
    write_json(p, snap)
    with open(p, "rb") as f:
        return p, sha256_bytes(f.read())


def test_the_crew_changelog_sections_are_mapped_to_tags_entries_and_articles():
    snap = _snap(None)
    rows = {r["section_version"] or r["stable_tag"]: r for r in snap["crew_map"]}
    assert rows["1.4.0"]["state"] == "STABLE_TAG" and rows["1.4.0"]["stable_tag"] == "kiro-tag-v1.4.0" and rows["1.4.0"]["kiro_dev_entry"] == "kiro-changelog-crew-1-4"
    assert rows["1.2.0"]["state"] == "RC_ONLY" and rows["1.2.0"]["rc_tags"] == ["kiro-tag-v1.2.0-rc.1"] and rows["1.2.0"]["article"].startswith("no article")
    assert rows["1.1.0"]["state"] == "STABLE_TAG" and rows["1.1.0"]["stable_tag_decision"] == "EXCLUDED"  # the section exists but the plan excluded the tag
    assert rows["1.0.0"]["state"] == "NO_TAG"
    assert rows["kiro-tag-v0.9.0"]["state"] == "STABLE_TAG_NO_SECTION" and rows["kiro-tag-v0.9.0"]["kiro_dev_entry"] == "kiro-changelog-crew-0-9"
    assert snap["counts"]["crew_sections"] == 5 and snap["counts"]["duplicates"] == 1


def test_a_snapshot_without_the_crew_changelog_or_with_a_failed_required_source_is_incomplete_and_refused(tmp_path):
    snap = _snap(tmp_path, text=None)
    assert snap["status"] == "INCOMPLETE" and any("CHANGELOG" in p for p in snap["problems"])
    with pytest.raises(BF.BackfillError, match="COMPLETE"):
        BK.init_state(str(tmp_path / "w"), snap, NOW, "b" * 64)
    plan = _plan(DEC)
    plan["source_completeness"]["required"][0].update(status="FAILED")
    assert BK.build_inventory(plan, "a" * 64, NOW, CHANGELOG)["status"] == "INCOMPLETE"
    with pytest.raises(BF.BackfillError):
        BK.build_inventory(dict(plan, package="aidlc"), "a" * 64, NOW, CHANGELOG)


def test_init_gives_every_candidate_a_status_that_answers_collected_generated_insufficient_duplicate(tmp_path):
    snap = _snap(tmp_path)
    st = BK.init_state(str(tmp_path / "w"), snap, NOW, "b" * 64)
    by = {i["update_id"]: i for i in st["items"].values()}
    assert (by["kiro-tag-v1.4.0"]["status"], by["kiro-tag-v1.4.0"]["tier"]) == ("PENDING", "DETAILED")  # 4 Added bullets
    assert (by["kiro-changelog-cli-3-13"]["status"], by["kiro-changelog-cli-3-13"]["tier"]) == ("PENDING", "STANDARD")
    assert by["kiro-changelog-crew-1-4"]["status"] == "SKIPPED" and by["kiro-changelog-crew-1-4"]["error"] == "DUPLICATE_OF:kiro-tag-v1.4.0"
    assert by["kiro-changelog-crew-0-9"]["status"] == "PENDING"  # its tag is excluded: the kiro.dev entry is the only evidence
    assert by["kiro-tag-v1.1.0"]["error"] == "EXCLUDED:CHANGELOG_SECTION_NOT_FOUND" and by["kiro-tag-v1.1.0"]["status"] == "SKIPPED"
    c = BF.status_counts(st)
    assert c["by_status"]["PENDING"] == 6 and c["by_status"]["SKIPPED"] == 5 and c["total"] == len(DEC) and c["by_tier"]["METADATA_ONLY"] == 5
    assert BK.status_by_category(st)["tag"] == {"PENDING": 2, "SKIPPED": 3}
    assert all(i["kind"] == BK.KIND for i in st["items"].values()) and BK.is_state(st) and not BK.is_state(None)
    with pytest.raises(BF.BackfillError, match="never overwritten"):
        BK.init_state(str(tmp_path / "w"), snap, NOW, "b" * 64)


def test_a_stored_analysis_of_the_committed_run_state_is_prepared_and_completes_as_done(tmp_path):
    runs = os.path.join(REPO_ROOT, "evidence", "runs")
    plan = _plan({"kiro-tag-v0.16.0": ("NEW", None)})
    plan["candidates"][0]["content_sha256"] = "65f28d9e199bea0e6bff43a03f2e32e56e4ae5163f814a743aebc20dec6155a5"
    snap = BK.build_inventory(plan, "a" * 64, NOW, "# C\n\n## [0.16.0] - 2026-12-10\n\n### Bots\n\n- x\n", {}, runs)
    assert snap["items"][0]["run_state"] == "kiro/kiro-tag-v0.16.0/65f28d9e"
    w = str(tmp_path / "w")
    st = BK.init_state(w, snap, NOW, "b" * 64)
    assert next(iter(st["items"].values()))["status"] == "PREPARED"
    it = BK.complete_item(w, "kiro-tag-v0.16.0", runs, NOW)
    assert it["status"] == "DONE" and it["candidate"]["gate_verdict"] == "REVIEW" and it["candidate"]["publishable"] is False and it["candidate"]["human_approval"] == "NOT_GRANTED"
    assert BF.status_counts(BF.load_state(w))["by_status"]["DONE"] == 1


def test_complete_fails_without_a_verifiable_run_state(tmp_path):
    w = str(tmp_path / "w")
    BK.init_state(w, _snap(tmp_path), NOW, "b" * 64)
    BK.process_batch(w, NOW, 1, ids=["kiro-changelog-cli-3-13"])
    it = BK.complete_item(w, "kiro-changelog-cli-3-13", str(tmp_path / "no-runs"), NOW)
    assert it["status"] == "FAILED" and "NO_RUN_STATE" in it["error"]
    with pytest.raises(BF.BackfillError):
        BK.complete_item(w, "kiro-blog-android", str(tmp_path), NOW)  # PENDING, not PREPARED


def test_a_batch_is_one_to_25_pending_items_and_the_next_batch_waits_for_the_first(tmp_path):
    w = str(tmp_path / "w")
    BK.init_state(w, _snap(tmp_path), NOW, "b" * 64)
    for bad in (0, 26, True, None):
        with pytest.raises(BF.BackfillError):
            BK.process_batch(w, NOW, bad)
    r = BK.process_batch(w, NOW, 3)
    assert len(r["processed"]) == 3 and r["batch"]["batch"] == 1 and r["remaining"] == 3
    ids, hashes = BK.load_batch(w)
    assert len(ids) == 3 and set(hashes) == set(ids)
    assert os.path.isfile(os.path.join(w, "items", ids[0], "work-item.json"))
    with pytest.raises(BF.BackfillError, match="still has 3"):
        BK.process_batch(w, NOW, 3)
    st = BF.load_state(w)
    for k in read_json(os.path.join(w, BK.BATCH_FILE))["keys"]:
        st["items"][k]["status"] = "FAILED"
    BF.save_state(w, st)
    assert len(BK.process_batch(w, NOW, 25)["processed"]) == 3  # the three items still PENDING; FAILED ones only with retry_failed
    assert len(BK.load_batch(w)[0]) == 3
    with pytest.raises(BF.BackfillError):
        BK.load_batch(str(tmp_path / "other"))


def test_a_batch_whose_hash_differs_from_the_state_is_refused(tmp_path):
    w = str(tmp_path / "w")
    BK.init_state(w, _snap(tmp_path), NOW, "b" * 64)
    BK.process_batch(w, NOW, 2)
    b = read_json(os.path.join(w, BK.BATCH_FILE))
    b["origin_content_sha256"][b["update_ids"][0]] = "0" * 64
    write_json(os.path.join(w, BK.BATCH_FILE), b)
    with pytest.raises(BF.BackfillError, match="not PREPARED"):
        BK.load_batch(w)


def test_the_estimate_counts_launches_per_article_three_to_six(tmp_path):
    w = str(tmp_path / "w")
    st = BK.init_state(w, _snap(tmp_path), NOW, "b" * 64)
    e = BK.estimate(st, batch_size=2)
    assert e["articles_to_generate"] == 6 and e["agent_launches"] == {"min": 18, "max": 36} and e["batches"] == 3 and e["launches_per_article"] == {"min": 3, "max": 6}
    assert e["by_category"] == {"blog": 1, "cli": 1, "crew": 1, "models": 1, "tag": 2}


def _main(argv):
    return cli.main(argv)


def test_the_common_backfill_commands_serve_a_kiro_snapshot(tmp_path, capsys):
    p, _ = _write(tmp_path, _snap(tmp_path))
    w = str(tmp_path / "w")
    assert _main(["backfill-init", "--work-dir", w, "--snapshot", p]) == 2  # no human flag
    assert _main(["backfill-init", "--work-dir", w, "--snapshot", p, HUMAN]) == 0
    assert _main(["backfill-run", "--work-dir", w, "--snapshot", p, "--batch-size", "2", HUMAN]) == 0
    assert _main(["backfill-run", "--work-dir", w, "--snapshot", p, "--batch-size", "2", HUMAN]) == 2  # the first batch is still open
    capsys.readouterr()
    assert _main(["backfill-status", "--work-dir", w]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["counts"]["by_status"]["PREPARED"] == 2 and out["counts"]["by_status"]["SKIPPED"] == 5 and "tag" in out["by_category"]
    assert out["estimate"]["launches_per_article"] == {"min": 3, "max": 6}
    assert "NOT mean delivered" in out["done_means"] or "does NOT mean delivered" in out["done_means"]


# ------------------------------------------------------------------------------------------------ kiro-run with a manual batch

def _batch_world(tmp_path, n=5):
    w = World(tmp_path, versions=VERSIONS[:n])
    plan = w.plan()
    text = "# Changelog\n\n" + "\n".join("## [%s] - 2026-12-01\n\n- a change\n" % v for v in VERSIONS[:n])
    snap = BK.build_inventory(plan, "a" * 64, NOW, text, {})
    wd = str(tmp_path / "bf")
    BK.init_state(wd, snap, NOW, "b" * 64)
    return w, plan, wd


def _run(tmp_path, w, plan, wd, **over):
    p = str(tmp_path / "plan.json")
    write_json(p, plan)
    a = argparse.Namespace(plan=p, state_root=str(tmp_path / "kiro-state"), scheduled_definition=DEFN, mode="DRY_RUN", open_pr_branch=[], out=str(tmp_path / "out"),
                           backfill_work_dir=wd, human_start=True, manual_run=True, **over)
    with w.scope():
        rc = KC.run(a, cli._run_targets_verify, w.reg, NOW, w.client, w.loader)
    rp = os.path.join(a.out, "kiro-run.json")
    return rc, (read_json(rp) if os.path.isfile(rp) else None), a


def test_a_batch_of_five_is_analysed_in_one_run_while_the_default_run_stops_at_three(tmp_path):
    w, plan, wd = _batch_world(tmp_path)
    assert len(plan["limits"]["this_run"]) == 3
    r = BK.process_batch(wd, NOW, 5)
    assert len(r["processed"]) == 5
    rc, rep, a = _run(tmp_path, w, plan, wd)
    assert rc == 0, rep and rep["stop_codes"]
    assert sorted(rep["analyses"]) == sorted(uid_of(v) for v in VERSIONS) and rep["carried_over"] == [] and rep["stops"] == []
    assert sorted(os.listdir(os.path.join(a.out, "analyze", "analysis-input"))) == sorted(uid_of(v) + ".json" for v in VERSIONS)


def test_the_batch_cap_is_not_open_to_a_scheduled_run_or_a_run_without_the_human_flag(tmp_path):
    w, plan, wd = _batch_world(tmp_path)
    BK.process_batch(wd, NOW, 5)
    p = str(tmp_path / "plan.json")
    write_json(p, plan)
    for k in ("manual_run", "human_start"):
        kw = dict(backfill_work_dir=wd, human_start=True, manual_run=True)
        kw[k] = False
        a = argparse.Namespace(plan=p, state_root=str(tmp_path / "kiro-state"), scheduled_definition=DEFN, mode="DRY_RUN", open_pr_branch=[], out=str(tmp_path / ("o-" + k)), **kw)
        with w.scope():
            assert KC.run(a, cli._run_targets_verify, w.reg, NOW, w.client, w.loader) == 2
        assert not os.path.exists(a.out)


def test_a_batch_item_that_changed_in_the_plan_refuses_the_run(tmp_path):
    w, plan, wd = _batch_world(tmp_path, 3)
    BK.process_batch(wd, NOW, 3)
    changed = json.loads(json.dumps(plan))
    victim = BK.load_batch(wd)[0][0]
    next(c for c in changed["candidates"] if c["update_id"] == victim)["content_sha256"] = "0" * 64
    rc, rep, a = _run(tmp_path, w, changed, wd)
    assert rc == 2 and rep is None


def test_the_batch_is_the_whole_target_list_and_the_pipeline_cap_defaults_stay(tmp_path):
    w, plan, wd = _batch_world(tmp_path)
    BK.process_batch(wd, NOW, 2, ids=[uid_of("1.0.0"), uid_of("1.1.0")])
    rc, rep, a = _run(tmp_path, w, plan, wd)
    assert rc == 0 and sorted(rep["analyses"]) == sorted([uid_of("1.0.0"), uid_of("1.1.0")]) and len(rep["carried_over"]) == 3
    assert KP.MAX_ANALYSES == 3
    cap, lim = KP._limits({"candidates": [{"update_id": "kiro-x%d" % i, "decision": "NEW"} for i in range(9)], "limits": {}})
    assert cap == 3 and len(lim["this_run"]) == 3
    cap, lim = KP._limits({"candidates": [{"update_id": "kiro-x%d" % i, "decision": "NEW"} for i in range(9)], "limits": {"effective_session_cap": 9}}, 25, ["kiro-x8", "kiro-x7"])
    assert cap == 2 and lim["this_run"] == ["kiro-x8", "kiro-x7"] and len(lim["carried_over"]) == 7


def test_run_targets_verify_refuses_targets_over_three_without_a_batch_and_outside_one_with_it(tmp_path):
    ids = ["kiro-a%d" % i for i in range(5)]
    targets = {"analyze": {i: "h" for i in ids}, "resume": {}}
    assert any("exceed" in p for p in KC.extra_target_checks({}, {"candidates": []}, targets))
    assert not any("exceed" in p for p in KC.extra_target_checks({}, {"candidates": []}, targets, BK.BATCH_MAX, ids))
    assert any("outside the backfill batch" in p for p in KC.extra_target_checks({}, {"candidates": []}, targets, BK.BATCH_MAX, ids[:4]))


def test_crew_entry_versions_and_categories():
    assert BK.crew_entry_version("kiro-changelog-crew-0-16") == "0.16.0" and BK.crew_entry_version("kiro-changelog-crew-0-14-1") == "0.14.1"
    assert BK.crew_entry_version("kiro-changelog-cli-3-13") is None and BK.crew_entry_version("kiro-changelog-crew-fancy") is None
    assert [BK.category_of(u) for u in ("kiro-tag-v1.0.0", "kiro-blog-x", "kiro-file-readme.md", "kiro-changelog-ide-1-7", "kiro-changelog-general-x")] == ["tag", "blog", "file", "ide", "general"]
