"""End-to-end on SYNTHETIC data: collect -> plan -> gate -> delivery (dry run and simulated remote) -> log."""
import json
import os

from adp import adapters as A
from adp import collection as C
from adp import delivery as D
from adp import gate as G
from adp import oplog as O
from adp import plan as P
from adp.util import branch_name, write_json
from adp_helpers import NOW, FakeClient, make_record, make_registry, make_source, tags_resp, write_run

TAGS = "repos/example-org/example-repo/tags"


def build(tmp_path, status=None, names=("v1.0.0",)):
    reg = make_registry(make_source())
    resp = A.Response(status) if status else tags_resp(*names)
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: resp}))}, NOW)
    plan = P.build_plan(col, "synthetic-session", NOW, synthetic=True)
    recs = []
    for d in plan["candidates"]:
        if d["decision"] == "NEW":
            r = make_record(d["update_id"], text_hash=d["content_sha256"])
            r["canonical_key"] = d["canonical_key"]
            r["collection"] = col.collection_block()
            recs.append(r)
    run_dir = write_run(str(tmp_path / "run"), plan, recs)
    return reg, col, plan, recs, run_dir


def test_happy_path_synthetic(tmp_path):
    reg, col, plan, recs, run_dir = build(tmp_path)
    res = G.run_gate(run_dir, reg, None, None, None, NOW)
    assert res["verdict"] == "PASS", res["reason_codes"]
    res = D.bind_gate_result(res, recs)  # deliver() accepts only a result bound to the artifact (WP4)
    r = recs[0]
    files = {"data/updates/%s/%s/data.json" % (r["update_id"], r["content_sha256"][:8]): json.dumps(r).encode()}
    remote = D.SimulatedRemote()
    dry = D.deliver(remote, r["update_id"], r["content_sha256"], files, res, "t", "b")
    assert dry["state"] == "DRY_RUN_OK" and remote.log == []
    real = D.deliver(remote, r["update_id"], r["content_sha256"], files, res, "t", "b", dry_run=False, enabled=True)
    assert real["state"] == "DELIVERED"
    again = D.deliver(remote, r["update_id"], r["content_sha256"], files, res, "t", "b", dry_run=False, enabled=True)
    assert again["state"] == "STOPPED_BRANCH_EXISTS" and remote.count_prs(branch_name(r["update_id"], r["content_sha256"])) == 1


def test_no_updates_run_is_not_delivered_and_logs(tmp_path):
    reg = make_registry(make_source())
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: tags_resp("v1")}))}, NOW)
    pub = {m.update_id: {"content_sha256": m.candidate.content_sha256, "canonical_key": m.candidate.canonical_key} for m in col.candidates}
    plan = P.build_plan(col, "s", NOW, published=pub, synthetic=True)
    assert plan["outcome"] == "NO_UPDATES"
    run_dir = write_run(str(tmp_path / "run"), plan, [])
    assert G.run_gate(run_dir, reg, None, pub, None, NOW)["verdict"] == "PASS"


def test_required_failure_blocks_and_renders_failure_issue(tmp_path):
    reg, col, plan, recs, run_dir = build(tmp_path, status=500)
    assert plan["outcome"] == "COLLECTION_FAILED"
    res = G.run_gate(run_dir, reg, None, None, None, NOW)
    assert res["verdict"] == "BLOCK"
    summary = {"package": "syn", "session_id": plan["session_id"], "package_state": plan["package_state"], "outcome": plan["outcome"],
               "counts": plan["counts"], "failures": col.failures("REQUIRED"), "auxiliary_failures": [],
               "disabled_sources": col.disabled(), "gate_verdict": res["verdict"], "gate_reason_codes": res["reason_codes"],
               "synthetic": True}
    title, body = O.render_failure_issue(summary)
    assert "COLLECTION_FAILED" in title and "HTTP_500" in body and str(tmp_path) not in body


def test_duplicate_rerun_is_caught_by_gate(tmp_path):
    reg, col, plan, recs, run_dir = build(tmp_path)
    r = recs[0]
    pub = {r["update_id"]: {"content_sha256": r["content_sha256"], "canonical_key": r["canonical_key"]}}
    assert G.run_gate(run_dir, reg, None, pub, None, NOW)["verdict"] == "BLOCK"
    assert G.run_gate(run_dir, reg, None, None, {branch_name(r["update_id"], r["content_sha256"])}, NOW)["verdict"] == "BLOCK"


def test_gate_blocks_when_raw_text_leaks_into_run(tmp_path):
    reg, col, plan, recs, run_dir = build(tmp_path)
    with open(os.path.join(run_dir, "leak.md"), "w") as f:
        f.write("<html><body>copied page</body></html>")
    assert G.run_gate(run_dir, reg, None, None, None, NOW)["verdict"] == "BLOCK"


def test_session_limit_end_to_end(tmp_path):
    reg = make_registry(make_source())
    names = ["v%d" % i for i in range(1, 8)]
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: tags_resp(*names)}))}, NOW)
    plan = P.build_plan(col, "s", NOW, max_updates=5)
    assert plan["counts"]["to_process"] == 5 and plan["counts"]["pending"] == 2 and P.verify_plan(plan) == []
