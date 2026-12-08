"""POC-07C-5 tests: publication_gate.py (orchestrator) against real files in tests/poc-07c/.scratch-c5/ and a simulated remote.

Expected values are written in each case before the code under test runs; the verdict is computed by `judge`.
Nothing is written outside .scratch-c5, no network, no GitHub. If ADP_C5_RESULTS is set, records are written there.
"""
import copy
import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_c2 import BASE, CONTRACT_BYTES, CTX, D, DP, EVP, MPATH, NOW, RUN_ID, SHA, ART  # noqa: E402
import publication_gate as G  # noqa: E402
import integrity as I  # noqa: E402

SCRATCH = os.path.join(HERE, ".scratch-c5")
URL = "https://kiro.dev/changelog/cli/3-8-1/"
CONTENT = SHA(b"content 3.8.1")
RECORDS = []
CREATED = []   # [kind, path]
OK_COLLECTION = {"status": "complete", "failures": [], "new_update_count": 1, "warnings": []}


def evidence(**over):
    ev = {"schema_version": "adp-evidence/v1", "run_id": RUN_ID, "executed_at_utc": "2026-12-08T00:05:00Z",
          "base_commit_sha": BASE, "evidence_kind": "collected_summary", "evidence_class": "PRODUCTION",
          "sources": [{"source_url": URL, "retrieved_at": "2026-12-08T00:04:00Z", "raw_sha256": SHA(b"raw"),
                       "content_sha256": CONTENT, "http_status": 200}],
          "collection": {"status": "complete", "failures": []}}
    ev.update(over)
    return ev


def record(**over):
    d = {"schema_version": "adp-update-record/v1", "update_id": "kiro-changelog-cli-3-8-1", "product": "Kiro",
         "primary_category": "CLI", "related_categories": [], "title": "Kiro CLI 3.8.1", "version": "3.8.1",
         "release_status": "stable", "published_date": {"value": "2026-12-01", "precision": "day", "source": "html:time"},
         "updated_date": None, "retrieved_at": "2026-12-08T00:04:00Z", "source_url": URL, "source_type": "changelog_page",
         "source_metadata": {"canonical_url": URL, "etag": None, "last_modified": None, "related_prs": [], "source_commit": None},
         "content_sha256": CONTENT, "evidence_references": [], "analysis_level": 1, "pipeline_stage": "COLLECTED",
         "review_status": "REVIEW_REQUIRED", "discussion": {"key": "kiro-changelog-cli-3-8-1", "discussion_id": None}}
    d.update(over)
    return {k: v for k, v in d.items() if v is not G_DEL}


G_DEL = object()


def files_for(ev=None, data=None, extra=None):
    ev_b, data_b = D(ev or evidence()), D(data or record())
    m = copy.deepcopy(ART["manifest"])
    m["files"] = sorted([{"path": EVP, "sha256": SHA(ev_b), "bytes": len(ev_b), "kind": "evidence"},
                         {"path": DP, "sha256": SHA(data_b), "bytes": len(data_b), "kind": "data"}], key=lambda f: f["path"])
    out = {EVP: ev_b, DP: data_b, MPATH: D(m)}
    out.update(extra or {})
    return out


def write_tree(name, files):
    base = os.path.join(SCRATCH, name)
    for rel, b in files.items():
        p = os.path.join(base, *rel.split("/"))
        d = os.path.dirname(p)
        parts, cur = os.path.relpath(d, SCRATCH).split(os.sep), SCRATCH
        for part in parts:
            cur = os.path.join(cur, part)
            if not os.path.isdir(cur):
                os.mkdir(cur)
                CREATED.append(["dir", cur])
        with open(p, "wb") as f:
            f.write(b)
        CREATED.append(["file", p])
    return base


def cleanup():
    for kind, p in reversed(CREATED):
        assert p.startswith(SCRATCH)
        (os.rmdir if kind == "dir" else os.unlink)(p)
    if os.path.isdir(SCRATCH):
        os.rmdir(SCRATCH)


def setUpModule():
    if os.path.lexists(SCRATCH):
        raise RuntimeError("%s exists: refusing to start" % SCRATCH)
    os.mkdir(SCRATCH)


def tearDownModule():
    cleanup()
    out = os.environ.get("ADP_C5_RESULTS")
    if out:
        n = len(RECORDS)
        p = sum(1 for r in RECORDS if r["verdict"] == "PASS")
        with open(out, "x") as f:
            json.dump({"cases": RECORDS, "summary": {"total": n, "pass": p, "fail": n - p}}, f, indent=2, sort_keys=True)
            f.write("\n")


class Corrupting(G.SimulatedRemote):
    def read_branch(self, name):
        d = super().read_branch(name)
        d[DP] = d[DP] + b" "
        return d


class ExtraPath(G.SimulatedRemote):
    def changed_paths(self, name):
        return super().changed_paths(name) + [".github/workflows/x.yml"]


class Down(G.SimulatedRemote):
    def main_tip(self):
        raise OSError("down")


class T(unittest.TestCase):
    def judge(self, cid, expected, actual):
        RECORDS.append({"id": cid, "expected": expected, "actual": actual, "verdict": "PASS" if expected == actual else "FAIL"})
        self.assertEqual(expected, actual, cid)

    def run_case(self, name, files=None, collection=None, remote=None, base_commit=BASE):
        remote = remote or G.SimulatedRemote(BASE)
        base = write_tree(name, files if files is not None else files_for())
        res = G.run_gate(base, RUN_ID, base_commit, NOW, collection or OK_COLLECTION, remote, CONTRACT_BYTES)
        return res, remote

    def stop_state(self, cid, res, remote, state, code=None, wrote=False):
        """A stop: expected state, branch written or not, never a PR, and the expected reason code is reported."""
        d = res.as_dict()
        found = code is None or code in d["reason_codes"] or any(code in c["detail"] for c in d["checks"])
        self.judge(cid, [state, wrote, False, True], [d["state"], d["branch_written"], "create_pr" in remote.log and res.pr is not None, found])

    # ---- R45
    def test_01_no_updates(self):
        remote = G.SimulatedRemote(BASE)
        res = G.run_gate(os.path.join(SCRATCH, "does-not-exist"), RUN_ID, BASE, NOW,
                         {"status": "complete", "failures": [], "new_update_count": 0}, remote, CONTRACT_BYTES)
        self.judge("C5-01 no_updates", ["NO_UPDATES", None, []], [res.state, res.pr, remote.log])

    def test_02_collection_failed(self):
        c = {"status": "failed", "failures": ["https://kiro.dev/changelog/: HTTP 503"], "new_update_count": 0}
        res, remote = self.run_case("c02", collection=c)
        self.judge("C5-02 collection_failed", ["COLLECTION_FAILED", None, []], [res.state, res.pr, remote.log])

    def test_03_collection_partial(self):
        c = {"status": "partial", "failures": ["one source timed out"], "new_update_count": 2}
        res, remote = self.run_case("c03", collection=c)
        self.judge("C5-03 collection_partial", ["COLLECTION_PARTIAL", None, []], [res.state, res.pr, remote.log])

    def test_04_complete_with_failures_is_inconsistent(self):
        c = {"status": "complete", "failures": ["x"], "new_update_count": 1}
        res, remote = self.run_case("c04", collection=c)
        self.judge("C5-04 inconsistent_outcome", ["VALIDATION_FAILED", []], [res.state, remote.log])

    def test_05_malformed_outcome(self):
        got = []
        for c in (None, {"status": "ok"}, {"status": "complete", "failures": [], "new_update_count": True},
                  {"status": "complete", "failures": [], "new_update_count": -1}):
            got.append(G.classify_collection(c)[0])
        self.judge("C5-05 malformed_outcome", ["VALIDATION_FAILED"] * 4, got)

    def test_06_count_new_updates(self):
        src = [{"update_id": "a", "content_sha256": "1"}, {"update_id": "b", "content_sha256": "2"},
               {"update_id": "c", "content_sha256": "3"}]
        self.judge("C5-06 count_new_updates", [2, 0, 3], [G.count_new_updates(src, {"a": "1", "b": "X"}),
                   G.count_new_updates(src, {"a": "1", "b": "2", "c": "3"}), G.count_new_updates(src, {})])

    # ---- success and R46
    def test_07_happy_path(self):
        res, remote = self.run_case("c07")
        d = res.as_dict()
        self.judge("C5-07 happy_path", ["REVIEW_REQUIRED", ["write_branch", "create_pr"], True, True, True, True],
                   [d["state"], remote.log, d["branch_written"], URL in res.pr["body"], CONTENT[:0] + SHA(D(evidence())) in res.pr["body"],
                    remote.read_branch(d["branch"]) == {**{p: b for p, b in files_for().items()}}])

    def test_08_warnings_are_review_items_not_stops(self):
        data = record(release_status="unknown", version=None, unknowns=[{"claim_id": "u1", "type": "UNKNOWN", "text_ja": "不明", "text_en": "unknown"}])
        c = dict(OK_COLLECTION, warnings=["collapsed_sections_without_content:1"])
        res, remote = self.run_case("c08", files=files_for(data=data), collection=c)
        kinds = sorted({i["kind"] for i in res.review_items})
        self.judge("C5-08 warnings_review", ["REVIEW_REQUIRED", ["collector_warning", "missing_info", "release_status_unknown"], True],
                   [res.state, [k for k in kinds if k != "unknowns"], res.pr is not None])

    def test_09_data_url_differs_from_evidence(self):
        res, remote = self.run_case("c09", files=files_for(data=record(source_url="https://example.org/other")))
        self.stop_state("C5-09 data_url_mismatch", res, remote, "VALIDATION_FAILED", "data.evidence_mismatch")

    def test_10_data_hash_differs_from_evidence(self):
        res, remote = self.run_case("c10", files=files_for(data=record(content_sha256=SHA(b"other"))))
        self.stop_state("C5-10 data_hash_mismatch", res, remote, "VALIDATION_FAILED", "data.evidence_mismatch")

    def test_11_data_without_source_url(self):
        res, remote = self.run_case("c11", files=files_for(data=record(source_url=G_DEL)))
        self.stop_state("C5-11 data_no_source_url", res, remote, "VALIDATION_FAILED", "data.schema")

    def test_12_synthetic_evidence(self):
        res, remote = self.run_case("c12", files=files_for(ev=evidence(evidence_class="SYNTHETIC")))
        self.stop_state("C5-12 synthetic_evidence", res, remote, "VALIDATION_FAILED", "evidence.synthetic")

    def test_13_evidence_says_partial(self):
        ev = evidence(collection={"status": "partial", "failures": ["a source failed"]})
        res, remote = self.run_case("c13", files=files_for(ev=ev))
        self.stop_state("C5-13 evidence_partial", res, remote, "VALIDATION_FAILED", "evidence.incomplete_collection")

    def test_14_approval_in_data(self):
        data = record(approval={"approved_by": "ai", "approved_at": "2026-12-08", "approval_ref": "x"})
        res, remote = self.run_case("c14", files=files_for(data=data))
        self.stop_state("C5-14 ai_approval", res, remote, "VALIDATION_FAILED", "data.review_state")

    def test_15_unknown_category(self):
        res, remote = self.run_case("c15", files=files_for(data=record(primary_category="Nonexistent")))
        self.stop_state("C5-15 unknown_category", res, remote, "VALIDATION_FAILED", "data.registry")

    # ---- C-2 / C-3 gates in the orchestrator
    def test_16_disk_differs_from_manifest(self):
        files = files_for()
        files[DP] = files[DP] + b" "
        res, remote = self.run_case("c16", files=files)
        self.stop_state("C5-16 hash_mismatch", res, remote, "VALIDATION_FAILED", "files.hash_mismatch")

    def test_17_unexpected_extra_file(self):
        res, remote = self.run_case("c17", files=files_for(extra={I.expand_template(CTX["contract"]["publish_root"], RUN_ID) + "extra.json": b"{}"}))
        self.stop_state("C5-17 extra_file", res, remote, "VALIDATION_FAILED")

    # ---- run_id / base (existence only)
    def test_18_run_on_main(self):
        res, remote = self.run_case("c18", remote=G.SimulatedRemote(BASE, main_runs=[RUN_ID]))
        self.stop_state("C5-18 run_on_main", res, remote, "VALIDATION_FAILED", "run_id.exists_on_main")

    def test_19_branch_exists(self):
        res, remote = self.run_case("c19", remote=G.SimulatedRemote(BASE, branches=["adp/run/" + RUN_ID]))
        self.stop_state("C5-19 branch_exists", res, remote, "VALIDATION_FAILED", "run_id.branch_exists")

    def test_20_pr_exists(self):
        res, remote = self.run_case("c20", remote=G.SimulatedRemote(BASE, prs=["adp/run/" + RUN_ID]))
        self.stop_state("C5-20 pr_exists", res, remote, "VALIDATION_FAILED", "run_id.pr_exists")

    def test_21_stale_base(self):
        res, remote = self.run_case("c21", remote=G.SimulatedRemote("c" * 40))
        self.stop_state("C5-21 stale_base", res, remote, "VALIDATION_FAILED", "base_commit.mismatch")

    def test_22_remote_unavailable(self):
        res, remote = self.run_case("c22", remote=Down(BASE))
        self.stop_state("C5-22 remote_unavailable", res, remote, "VALIDATION_FAILED", "remote.unavailable")

    # ---- R47 post-write check
    def test_23_post_write_content_differs(self):
        res, remote = self.run_case("c23", remote=Corrupting(BASE))
        self.stop_state("C5-23 post_write_sha_mismatch", res, remote, "VALIDATION_FAILED", "write.sha256_mismatch", wrote=True)

    def test_24_post_write_unexpected_path(self):
        res, remote = self.run_case("c24", remote=ExtraPath(BASE))
        self.stop_state("C5-24 post_write_extra_path", res, remote, "VALIDATION_FAILED", "write.unexpected_paths", wrote=True)

    # ---- unchanged parts
    def test_25_publication_decision_still_refuses_and_schema_compatible(self):
        res, _ = self.run_case("c25")
        decision = I.publication_decision(res.as_dict(), CTX)
        schema = G.C.read_json(G.DATA_SCHEMAS["adp-update-record/v1"])
        v = G.schema_lite.Validator(schema)
        v.validate(record())
        contract_schema = [r["schema"] for r in json.loads(CONTRACT_BYTES)["required"] if r["kind"] == "data"][0]
        self.judge("C5-25 disabled_and_compatible", [False, "PUBLICATION_NOT_IMPLEMENTED", "adp-update-record/v1", []],
                   [decision[0], decision[1], schema["properties"]["schema_version"]["const"] if contract_schema == "adp-update-record/v1" else None, sorted(v.unsupported)])


if __name__ == "__main__":
    unittest.main()
