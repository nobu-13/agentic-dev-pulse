"""FEAT-003: batched delivery (Historical Backfill). Several quality-gate-passed records of one run directory go into ONE Draft PR.
SYNTHETIC data, SimulatedRemote and a fake `gh` runner only. No real GitHub call."""
import json
import os

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import cli
from adp import delivery as D
from adp import delivery_run as DR
from adp.util import read_json, write_json
from adp_helpers import NOW, FakeClient, file_resp, releases_resp, tags_resp
from test_adp_agentic import CFG, FILE, QUALITY, REL, TAGS, _ingest, _out_c2, _reg

TWO = ("# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now\n\n"
       "## [1.0.0] - 2026-11-01\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now\n")


def _two(tmp_path):
    """A run directory that accepted two records (a release and a tag-only one), made real (not synthetic) for --execute."""
    reg = _reg()
    client = FakeClient({TAGS: tags_resp("v1.1.0", "v1.0.0"), REL: releases_resp(("v1.1.0", False, False), ("v1.0.0", False, False)), FILE: file_resp("CHANGELOG.md", TWO)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    out = str(tmp_path / "out")
    summ = AG.prepare(reg, CFG, QUALITY, ad, NOW, out, latest_stable=2, synthetic=True)
    uids = sorted(summ["selected"])
    assert len(uids) == 2
    os.makedirs(os.path.join(out, "analysis-output"), exist_ok=True)
    for uid in uids:
        o = _out_c2(read_json(os.path.join(out, "analysis-input", uid + ".json")))
        write_json(os.path.join(out, "analysis-output", uid + ".json"), o)
    s = AG.ingest(reg, CFG, QUALITY, out, NOW)
    assert s["accepted"] == uids
    for uid in uids:
        p = os.path.join(out, "run", "updates", uid + ".json")
        r = read_json(p)
        r["synthetic"] = False
        write_json(p, r)
    return reg, out, uids


def _run(reg, out, remote, execute=False, open_prs=None, **kw):
    return DR.run_delivery(reg, QUALITY, out, NOW, remote, {}, open_prs or set(), execute=execute, base_tip="0" * 40, **kw)


def test_batch_delivers_all_records_in_one_branch_and_one_draft_pr(tmp_path):
    reg, out, uids = _two(tmp_path)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True, batch=True)
    assert res["overall"] == "DELIVERED" and res["exit_code"] == 0
    assert r.log == ["write_branch", "create_pr"]  # ONE branch, ONE PR
    (name, files), = r.branches.items()
    assert name == D.batch_branch_name([(u, read_json(os.path.join(out, "run", "updates", u + ".json"))["content_sha256"]) for u in uids])
    assert name.startswith("adp/batch-2/") and D.BRANCH_RE.match(name) and r.count_prs(name) == 1
    assert len(files) == 2 * 2 + 1  # a record and a detail file per update, one shared index
    idx = json.loads(files[DR.SITE_INDEX_PATH])
    assert [i["update_id"] for i in idx["items"]] == uids
    assert all(i["human_review"]["approval_mode"] == "PR_MERGE" for i in idx["items"])  # the merge is the human approval of each
    assert [x["state"] for x in res["results"]] == ["DELIVERED", "DELIVERED"] and len({x["branch"] for x in res["results"]}) == 1
    assert res["batch"]["members"] == uids
    for uid in uids:
        rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
        assert json.loads(files[DR.record_path(rec)]) == DR.merge_gated_record(rec, NOW)
    # the same branch is derived again: a rerun is PENDING, not a second PR
    again = _run(reg, out, r, execute=True, batch=True)
    assert again["overall"] == "PENDING" and again["results"][0]["state"] == "STOPPED_BRANCH_EXISTS" and r.count_prs(name) == 1


def test_batch_dry_run_writes_nothing_and_default_stays_one_update_per_run(tmp_path):
    reg, out, uids = _two(tmp_path)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, batch=True)
    assert res["overall"] == "DRY_RUN_OK" and r.log == [] and r.branches == {}
    single = _run(reg, out, r, execute=True)  # unchanged: first record delivered, second carried over to the next run
    assert [x["state"] for x in single["results"]] == ["DELIVERED", "CARRIED_OVER"] and "batch" not in single
    assert list(r.branches)[0] == "adp/%s/%s" % (uids[0], read_json(os.path.join(out, "run", "updates", uids[0] + ".json"))["content_sha256"][:8])


def test_only_ids_selects_members_and_bad_selection_is_refused(tmp_path):
    reg, out, uids = _two(tmp_path)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True, batch=True, only_ids=[uids[1], uids[0]])
    assert res["overall"] == "DELIVERED" and res["batch"]["members"] == uids
    for ids, code in (([uids[0]], "BATCH_NEEDS_TWO_RECORDS"), ([uids[0], "nope-id"], "UPDATE_ID_NOT_ACCEPTED"), ([uids[0], uids[0]], "UPDATE_ID_REPEATED")):
        r2 = D.SimulatedRemote()
        bad = _run(reg, out, r2, execute=True, batch=True, only_ids=ids)
        assert bad["overall"] == "REFUSED" and bad["exit_code"] == 2 and bad["results"][0]["reason_code"] == code and r2.log == []
    r3 = D.SimulatedRemote()  # --update-id without --batch is refused as well
    bad = _run(reg, out, r3, execute=True, only_ids=uids)
    assert bad["results"][0]["reason_code"] == "UPDATE_ID_NEEDS_BATCH" and r3.log == []


def test_batch_is_all_or_nothing_per_record_checks_stay(tmp_path):
    reg, out, uids = _two(tmp_path)
    p = os.path.join(out, "run", "updates", uids[1] + ".json")
    rec = read_json(p)
    rec["review_status"] = "APPROVED"  # an approved record is never delivered
    write_json(p, rec)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True, batch=True)
    assert res["overall"] in ("REFUSED", "FAILED_DELIVERY") and res["exit_code"] == 1 and r.log == [] and r.branches == {}
    assert all(x["state"] in ("REFUSED_RECORD", "NOT_ATTEMPTED") for x in res["results"])


def test_open_pr_carries_the_whole_batch_over_and_main_tip_is_enforced(tmp_path):
    reg, out, uids = _two(tmp_path)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True, batch=True, open_prs={"adp/other-update/12345678"})
    assert res["overall"] == "PENDING" and [x["state"] for x in res["results"]] == ["CARRIED_OVER"] * 2 and r.log == []
    moved = D.SimulatedRemote(main_tip="1" * 40)  # main is not the tip the run started from
    res = _run(reg, out, moved, execute=True, batch=True)
    assert [x["state"] for x in res["results"]] == ["STOPPED_BASE_MOVED"] * 2 and moved.log == [] and moved.branches == {}


def test_already_on_main_member_stops_the_batch(tmp_path):
    reg, out, uids = _two(tmp_path)
    rec = read_json(os.path.join(out, "run", "updates", uids[0] + ".json"))
    r = D.SimulatedRemote(main_runs=["%s/%s" % (uids[0], rec["content_sha256"][:8])])
    res = _run(reg, out, r, execute=True, batch=True)
    assert [x["state"] for x in res["results"]] == ["STOPPED_ALREADY_PUBLISHED"] * 2 and r.log == [] and r.branches == {}


def test_a_gate_result_that_does_not_cover_every_member_is_refused(tmp_path):
    reg, out, uids = _two(tmp_path)
    recs = [read_json(os.path.join(out, "run", "updates", u + ".json")) for u in uids]
    members = [(r_["update_id"], r_["content_sha256"]) for r_ in recs]
    files = {}
    for rec in recs:
        files.update(DR.build_files(rec, None, NOW))
    from adp import candidate_gate as CG
    gate = CG.run_candidate_gate(os.path.join(out, "run"), reg, QUALITY, {}, set(), NOW)
    ok = D.deliver(D.SimulatedRemote(), members[0][0], members[0][1], files, gate, "t", "b", members=members)
    assert ok["state"] == "DRY_RUN_OK"
    only_first = D.bind_gate_result({k: v for k, v in gate.items() if k != "binding"}, recs[:1])
    bad = D.deliver(D.SimulatedRemote(), members[0][0], members[0][1], files, only_first, "t", "b", members=members)
    assert bad["state"] == "REFUSED_GATE"
    for m in ([members[0]], members + [members[0]]):
        assert D.deliver(D.SimulatedRemote(), m[0][0], m[0][1], files, gate, "t", "b", members=m)["state"] == "REFUSED_INPUT"


def test_cli_refuses_batch_options_for_other_packages_and_update_id_without_batch(capsys):
    assert cli.main(["deliver", "--package", "aidlc", "--out", "x", "--repo", "o/r", "--batch"]) == 2
    assert "BATCH_ONLY_FOR_KIRO" in capsys.readouterr().err
    assert cli.main(["deliver", "--package", "aidlc", "--out", "x", "--repo", "o/r", "--update-id", "a"]) == 2
    assert "BATCH_ONLY_FOR_KIRO" in capsys.readouterr().err
    assert cli.main(["deliver", "--package", "kiro", "--out", "x", "--repo", "o/r", "--update-id", "a"]) == 2
    assert "UPDATE_ID_NEEDS_BATCH" in capsys.readouterr().err


def _split(out, uids, tmp_path):
    """Two run directories, each accepting one of the two records (copies of the same analysis run)."""
    import shutil
    dirs = []
    for n, uid in enumerate(uids):
        d = str(tmp_path / ("part%d" % n))
        shutil.copytree(out, d)
        summ = read_json(os.path.join(d, "ingest-summary.json"))
        summ["accepted"] = [uid]
        write_json(os.path.join(d, "ingest-summary.json"), summ)
        os.remove(os.path.join(d, "run", "updates", [u for u in uids if u != uid][0] + ".json"))
        dirs.append(d)
    return dirs


def test_extra_dirs_join_the_records_of_several_run_directories_in_one_batch(tmp_path):
    reg, out, uids = _two(tmp_path)
    d0, d1 = _split(out, uids, tmp_path)
    r = D.SimulatedRemote()
    res = DR.run_delivery(reg, QUALITY, d0, NOW, r, {}, set(), execute=True, base_tip="0" * 40, batch=True, extra_dirs=[d1])
    assert res["overall"] == "DELIVERED" and res["batch"]["members"] == uids and r.log == ["write_branch", "create_pr"]
    (name, files), = r.branches.items()
    assert [i["update_id"] for i in json.loads(files[DR.SITE_INDEX_PATH])["items"]] == uids
    # the same members as one directory give the same branch: a rerun of either form is PENDING
    again = _run(reg, out, r, execute=True, batch=True)
    assert again["overall"] == "PENDING" and r.count_prs(name) == 1
    # one record of the extra directory is refused by its own directory's checks: nothing is delivered
    p = os.path.join(d1, "run", "updates", uids[1] + ".json")
    rec = read_json(p)
    rec["review_status"] = "APPROVED"
    write_json(p, rec)
    r2 = D.SimulatedRemote()
    bad = DR.run_delivery(reg, QUALITY, d0, NOW, r2, {}, set(), execute=True, base_tip="0" * 40, batch=True, extra_dirs=[d1])
    assert bad["exit_code"] == 1 and r2.log == [] and bad["overall"] in ("REFUSED", "FAILED_DELIVERY")


def test_extra_dirs_last_directory_wins_for_a_repeated_id_and_need_batch(tmp_path):
    reg, out, uids = _two(tmp_path)
    r = D.SimulatedRemote()
    res = DR.run_delivery(reg, QUALITY, out, NOW, r, {}, set(), execute=False, base_tip="0" * 40, batch=True, extra_dirs=[out])
    assert res["overall"] == "DRY_RUN_OK" and res["superseded_ids"] == uids and res["batch"]["members"] == uids and r.log == []
    nob = DR.run_delivery(reg, QUALITY, out, NOW, r, {}, set(), execute=True, base_tip="0" * 40, extra_dirs=[out])
    assert nob["results"][0]["reason_code"] == "EXTRA_OUT_NEEDS_BATCH" and r.log == []


def test_union_plan_takes_the_candidate_of_the_directory_that_delivers_the_id(tmp_path):
    """WP11: a revised record (revision archive listed last) is the delivery target, and the Candidate Gate plan follows the same directory."""
    def mk(name, marker, ids):
        d = tmp_path / name
        (d / "run").mkdir(parents=True)
        cands = [{"update_id": u, "decision": "NEW", "marker": marker} for u in ids]
        write_json(str(d / "run" / "plan.json"), {"candidates": cands, "counts": {"new": len(ids), "content_update": 0, "pending": 0, "to_process": len(ids)}})
        return str(d)
    base, orig, rev = mk("base", "base", ["a", "b", "c"]), mk("orig", "orig", ["a", "b"]), mk("rev", "rev", ["b"])
    plan = DR._union_plan(base, {"a": orig, "b": rev, "c": base}, ["a", "b", "c"])
    assert {c["update_id"]: c["marker"] for c in plan["candidates"]} == {"a": "orig", "b": "rev", "c": "base"}
    assert plan["counts"]["new"] == 3 and plan["counts"]["pending"] == 0
    # an id that is not selected goes back to PENDING instead of being delivered
    part = DR._union_plan(base, {"b": rev}, ["b"])
    assert {c["update_id"]: c["decision"] for c in part["candidates"]} == {"a": "PENDING", "b": "NEW", "c": "PENDING"}


def test_cli_refuses_also_out_without_batch_or_for_other_packages(capsys):
    assert cli.main(["deliver", "--package", "kiro", "--out", "x", "--repo", "o/r", "--also-out", "y"]) == 2
    assert "ALSO_OUT_NEEDS_BATCH" in capsys.readouterr().err
    assert cli.main(["deliver", "--package", "aidlc", "--out", "x", "--repo", "o/r", "--also-out", "y"]) == 2
    assert "ALSO_OUT_NEEDS_BATCH" in capsys.readouterr().err
