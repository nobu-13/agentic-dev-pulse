"""T6.5 managed run scenarios. Every scenario uses SYNTHETIC data (example-org, *.invalid) and a fake client.
Nothing here calls the network. Outputs are checked for the synthetic label."""
import json
import os

from adp import adapters as A
from adp import oplog as O
from adp import pipeline as PL
from adp.util import read_json
from adp_helpers import NOW, FakeClient, make_registry, make_source, tags_resp

TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"
CFG = {"id": "syn", "product": "Synthetic product", "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP",
       "changelog_file": "CHANGELOG.md"}


def run(tmp, name, routes, published=None):
    reg = make_registry(make_source(), make_source(sid="syn-rel", endpoints=[REL]))
    client = FakeClient(routes)
    ad = {"syn-tags": A.GitHubAdapter(client), "syn-rel": A.GitHubAdapter(client)}
    out = str(tmp / name)
    s = PL.run_package(reg, CFG, {"prerelease_policy": "EXCLUDE_MVP"}, ad, NOW, out, synthetic=True, published=published)
    return s, out


def ok_rel():
    return A.Response(200, json.dumps([]).encode())


def test_no_updates_when_all_required_ok_and_all_published(tmp_path):
    first, _ = run(tmp_path, "a", {TAGS: tags_resp("v1.0.0"), REL: ok_rel()})
    assert first["outcome"] == "UPDATES"
    pub = {}
    for uid in first["records"]:
        rec = read_json(os.path.join(str(tmp_path / "a"), "run", "updates", uid + ".json"))
        pub[uid] = {"content_sha256": rec["content_sha256"], "canonical_key": rec["canonical_key"]}
    s, out = run(tmp_path, "b", {TAGS: tags_resp("v1.0.0"), REL: ok_rel()}, published=pub)
    assert s["outcome"] == "NO_UPDATES" and s["records"] == [] and s["data_origin"] == "SYNTHETIC"
    assert "SYNTHETIC RUN" in open(os.path.join(out, "run-log.md"), encoding="utf-8").read()


def test_full_failure_is_collection_failed_not_no_updates(tmp_path):
    s, out = run(tmp_path, "f", {TAGS: A.Response(500), REL: A.Response(500)})
    assert s["package_state"] == "COLLECTION_FAILED" and s["outcome"] == "COLLECTION_FAILED" and s["records"] == []
    log = open(os.path.join(out, "run-log.md"), encoding="utf-8").read()
    assert "NO_UPDATES" not in log and "SYNTHETIC RUN" in log
    title, body = O.render_failure_issue({"package": "syn", "outcome": s["outcome"], "synthetic": True,
                                          "failures": [{"source_id": "syn-tags", "kind": "HTTP", "http_status": 500,
                                                        "message_code": "HTTP_500"}]})
    assert "COLLECTION_FAILED" in title and "SYNTHETIC" in body


def test_partial_failure_never_reports_no_updates_even_with_nothing_new(tmp_path):
    first, _ = run(tmp_path, "a", {TAGS: tags_resp("v1.0.0"), REL: ok_rel()})
    pub = {}
    for uid in first["records"]:
        rec = read_json(os.path.join(str(tmp_path / "a"), "run", "updates", uid + ".json"))
        pub[uid] = {"content_sha256": rec["content_sha256"], "canonical_key": rec["canonical_key"]}
    s, _ = run(tmp_path, "p", {TAGS: tags_resp("v1.0.0"), REL: A.Response(500)}, published=pub)
    assert s["package_state"] == "COLLECTION_PARTIAL" and s["outcome"] == "COLLECTION_FAILED"
    assert s["outcome"] != "NO_UPDATES"


def test_duplicate_rerun_creates_no_second_record(tmp_path):
    routes = {TAGS: tags_resp("v1.0.0"), REL: ok_rel()}
    first, out1 = run(tmp_path, "r1", routes)
    pub = {}
    for uid in first["records"]:
        rec = read_json(os.path.join(out1, "run", "updates", uid + ".json"))
        pub[uid] = {"content_sha256": rec["content_sha256"], "canonical_key": rec["canonical_key"]}
    again, _ = run(tmp_path, "r2", routes, published=pub)
    assert first["records"] and again["records"] == [] and again["counts"]["unchanged"] == len(first["records"])
    assert again["counts"]["new"] == 0 and again["counts"]["content_update"] == 0
    same, _ = run(tmp_path, "r3", routes)
    assert same["records"] == first["records"]  # deterministic ids and hashes
