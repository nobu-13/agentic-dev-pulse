"""The committed WP4 evidence (v2.12.0 re-analysis) is consistent and reproduces its metrics. Reads files only."""
import json
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "wp4")
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp.util import read_json  # noqa: E402

UID = "aidlc-release-v2.12.0"


def _p(*a):
    return os.path.join(EV, *a)


def test_wp4_metrics_are_reproduced_from_the_committed_files(tmp_path):
    out = tmp_path / "m.json"
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "backfill_wp4_metrics.py"), "--config", _p("metrics-config.json"),
                    "--out", str(out)], cwd=ROOT, check=True, capture_output=True)
    assert json.load(open(out)) == json.load(open(_p("metrics.json")))


def test_wp4_outputs_validate_and_hashes_link():
    bundle = read_json(_p("analysis-input", UID + ".json"))
    a, b = (read_json(_p(x, UID + ".json")) for x in ("analysis-output-a", "analysis-output-b"))
    integ = read_json(_p("integration-output", UID + ".json"))
    assert AG.validate_analysis_output(a, bundle) == [] and AG.validate_analysis_output(b, bundle) == []
    assert AG.validate_analysis_output(integ["final_output"], bundle) == []
    assert integ["a_output_sha256"] == DU.output_sha256(a) and integ["b_output_sha256"] == DU.output_sha256(b)
    assert integ["input_sha256"] == AG.input_sha256(bundle)
    assert bundle["provenance"]["pin_status"] == "PINNED" and bundle["release_notes_body_used"] is False


def test_wp4_record_is_an_unapproved_unpublished_candidate_and_the_findings_are_recorded():
    rec = read_json(_p("record", UID + ".json"))["record"]
    assert rec["review_status"] != "PUBLISHED"
    dual = rec["source_metadata"]["dual_analysis"]
    assert dual["fact_accuracy"] == "UNCONFIRMED_PENDING_HUMAN_REVIEW"
    gate = read_json(_p("gate-result.json"))
    assert gate["verdict"] == "REVIEW"
    m = read_json(_p("metrics.json"))["run"]
    assert m["gate"]["block_failures"] == [] and m["WP4"]["fact_claims_over_quote_limit"]["count"] == 21
    st = read_json(_p("backfill", "backfill-state-final.json"))
    done = [i for i in st["items"].values() if i["status"] == "DONE"]
    assert len(done) == 1 and done[0]["credits"]["status"] == "NOT_MEASURED" and done[0]["candidate"]["publishable"] is False
    assert done[0]["candidate"]["human_approval"] == "NOT_GRANTED" and done[0]["agent_seconds"]["value"] == 920


def test_previous_pilot_numbers_used_for_comparison_are_unchanged():
    m = read_json(_p("metrics.json"))["run"]["previous_pilot_same_version"]
    assert (m["fact_claims"], m["fact_claims_over_quote_limit"]) == (68, 9)


REV1 = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness", "wp4-rev1")


def _r(*a):
    return os.path.join(REV1, *a)


def test_wp4_revision_1_metrics_are_reproduced_and_the_first_pass_is_kept(tmp_path):
    out = tmp_path / "m.json"
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "backfill_wp4_metrics.py"), "--config", _r("metrics-config.json"),
                    "--out", str(out)], cwd=ROOT, check=True, capture_output=True)
    assert json.load(open(out)) == json.load(open(_r("metrics.json")))
    first, rev = read_json(_p("metrics.json"))["run"], read_json(_r("metrics.json"))["run"]
    assert first["WP4"]["fact_claims_over_quote_limit"]["count"] == 21
    assert rev["WP4"]["fact_claims_over_quote_limit"]["count"] == 0 and rev["gate"]["block_failures"] == []
    assert rev["timing"]["sum_of_agent_seconds"] == 969


def test_wp4_revision_1_changes_only_the_22_listed_claims_and_agents_a_b_are_unchanged():
    a, b = read_json(_p("integration-output", UID + ".json")), read_json(_r("integration-output", UID + ".json"))
    assert {k: v for k, v in a.items() if k != "final_output"} == {k: v for k, v in b.items() if k != "final_output"}
    changed = []
    for fld, items in a["final_output"]["fields"].items():
        for i, (x, y) in enumerate(zip(items, b["final_output"]["fields"][fld])):
            assert len(items) == len(b["final_output"]["fields"][fld])
            if x != y:
                changed.append((fld, i + 1))
                assert {k for k in x if x[k] != y[k]} == {"text"}
    assert len(changed) == 22
    for sub in ("analysis-output-a", "analysis-output-b", "analysis-input"):
        assert read_json(_p(sub, UID + ".json")) == read_json(_r(sub, UID + ".json"))
    bundle = read_json(_r("analysis-input", UID + ".json"))
    assert AG.validate_analysis_output(b["final_output"], bundle) == []


def test_wp4_revision_1_state_is_done_with_the_earlier_candidate_kept_and_nothing_is_approved():
    st = read_json(_r("backfill", "backfill-state-final.json"))
    done = [i for i in st["items"].values() if i["status"] == "DONE"]
    assert len(done) == 1 and done[0]["agent_seconds"]["value"] == 969 and done[0]["credits"]["status"] == "NOT_MEASURED"
    assert done[0]["candidate"]["publishable"] is False and done[0]["candidate"]["human_approval"] == "NOT_GRANTED"
    assert len(done[0]["revisions"]) == 1 and done[0]["revisions"][0]["previous"]["agent_seconds"]["value"] == 920
    assert read_json(_r("gate-result.json"))["verdict"] == "REVIEW"
    rec = read_json(_r("record", UID + ".json"))["record"]
    assert rec["review_status"] != "PUBLISHED" and rec["source_metadata"]["dual_analysis"]["fact_accuracy"] == "UNCONFIRMED_PENDING_HUMAN_REVIEW"
