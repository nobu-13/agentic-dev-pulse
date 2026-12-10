"""The committed pilot evidence is internally consistent and reproduces its metrics. Reads files only."""
import json
import os
import subprocess
import sys

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..", "..")
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "dual-agent-optimization")
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp.util import read_json  # noqa: E402

VERSIONS = ("v2.12.0", "v2.10.0")


def test_pilot_metrics_are_reproduced_from_the_committed_files(tmp_path):
    out = tmp_path / "m.json"
    subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "dual_pilot_metrics.py"), "--config", os.path.join(EV, "metrics-config.json"),
                    "--out", str(out)], cwd=ROOT, check=True, capture_output=True)
    assert json.load(open(out)) == json.load(open(os.path.join(EV, "metrics.json")))


@pytest.mark.parametrize("v", VERSIONS)
def test_pilot_outputs_validate_and_hashes_link(v):
    uid = "aidlc-release-" + v
    d = os.path.join(EV, "pilot", v)
    bundle = read_json(os.path.join(d, "analysis-input", uid + ".json"))
    a, b = (read_json(os.path.join(d, x, uid + ".json")) for x in ("analysis-output-a", "analysis-output-b"))
    integ = read_json(os.path.join(d, "integration-output", uid + ".json"))
    assert AG.validate_analysis_output(a, bundle) == [] and AG.validate_analysis_output(b, bundle) == []
    assert AG.validate_analysis_output(integ["final_output"], bundle) == []
    assert integ["a_output_sha256"] == DU.output_sha256(a) and integ["b_output_sha256"] == DU.output_sha256(b)
    assert integ["input_sha256"] == AG.input_sha256(bundle)
    assert a["run"]["role"] == "A" and b["run"]["role"] == "B"
    # A and B were not identical and neither carries the other's run id
    assert a != b and b["run"]["run_id"] not in json.dumps(a) and a["run"]["run_id"] not in json.dumps(b)
    # the bundle was pinned
    assert bundle["provenance"]["pin_status"] == "PINNED" and bundle["release_notes_body_used"] is False


@pytest.mark.parametrize("v", VERSIONS)
def test_pilot_records_are_unapproved_unpublished_candidates(v):
    d = os.path.join(EV, "pilot", v)
    rec = read_json(os.path.join(d, "record", "aidlc-release-%s.json" % v))
    assert rec["review_status"] != "PUBLISHED" and not rec.get("human_review")
    dual = rec["source_metadata"]["dual_analysis"]
    assert dual["fact_accuracy"] == "UNCONFIRMED_PENDING_HUMAN_REVIEW" and dual["process_independence_attestation"] == "ATTESTED"
    assert dual["independence"]["model"] == "NOT_GUARANTEED" and all(x["model_name"] == "UNKNOWN" for x in dual["agents"].values())
    assert dual["integration_checks"]["review_queue"]["counts"]["total"] == len(dual["integration_checks"]["review_queue"]["items"])
    summ = read_json(os.path.join(d, "ingest-summary.json"))
    assert summ["gate_verdict"] == "REVIEW" and summ["remote_writes"] == 0 and summ["failed_dual"] is False


def test_backfill_final_state_and_first_pass_failure_are_both_recorded():
    st = read_json(os.path.join(EV, "backfill", "backfill-state-final.json"))
    assert {i["status"] for i in st["items"].values()} == {"DONE"} and len(st["items"]) == 2
    assert all(i["credits"]["status"] == "NOT_MEASURED" and i["candidate"]["publishable"] is False and i["candidate"]["human_approval"] == "NOT_GRANTED"
               for i in st["items"].values())
    first = read_json(os.path.join(EV, "backfill", "backfill-state-failed-first-pass.json"))
    assert {i["status"] for i in first["items"].values()} == {"FAILED"}
    text = open(os.path.join(EV, "backfill", "backfill-transcript.txt")).read()
    assert "duplicates_skipped=0 remaining=0" in text and "never overwritten" in text and "PREPARED', 2" in text


def test_publication_targets_counts():
    t = read_json(os.path.join(EV, "wp6", "publication-targets.json"))
    s = t["summary"]
    assert (s["targets"], s["formal_releases"], s["tag_only_release_status_unknown"], s["analyzable"], s["metadata_only"]) == (34, 24, 10, 27, 7)
    assert s["excluded_from_initial_scope"]["PRERELEASE"] == 76 and "NOT_EXECUTED" in t["publication"]
    meta = [r for r in t["targets"] if r["tier"] == "METADATA_ONLY"]
    assert len(meta) == 7 and all(r["publication_form"] == "METADATA_ONLY_ENTRY" for r in meta)
    assert all(r["evidence_grade"] in ("CHANGELOG_CORROBORATED", "WEAK", "NONE") for r in t["targets"] if r["target_class"].startswith("TAG_ONLY"))


def test_no_credential_like_file_in_the_evidence():
    for base, _, names in os.walk(EV):
        for n in names:
            assert "access_token" not in n.lower() and "credential" not in n.lower() and not n.startswith(".env"), n
