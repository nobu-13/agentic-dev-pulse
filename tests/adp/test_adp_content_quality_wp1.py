"""Content quality WP1 (run 2) and run 3: the regenerated prompt v3 AI-DLC analyses. Static checks of committed files, no network.

The bundles live outside git, so the output is not re-validated against a bundle here; the checks cover what the committed
record and evidence files must show: pinning to each version's own commit, quote policy, UNKNOWN reasons, AWS-impact guard,
change-unit mapping, the Crew P1 mapping and the honest status words."""
import json
import re
from pathlib import Path

import pytest

from adp import agentic as AG
from adp import quality as Q
from adp.util import read_json

ROOT = Path(__file__).resolve().parents[2]
CQ = ROOT / "docs" / "evidence" / "phase-1" / "content-quality" / "aidlc-final"
IDS = ("aidlc-release-v2.11.5", "aidlc-release-v2.11.4")
PINS = {"aidlc-release-v2.11.5": "30d674ed196c7051222130ce344bf513c82eff2b", "aidlc-release-v2.11.4": "61fdb122428d86b56b7e8d598787095f2c97d3e1"}


def record(uid):
    return read_json(str(CQ / "site-data" / "updates" / (uid + ".json")))["record"]


@pytest.mark.parametrize("uid", IDS)
def test_record_is_strict_v3_and_passes_the_mechanical_record_checks(uid):
    rec = record(uid)
    assert Q.is_strict_record(rec)
    assert Q.pin_problems(rec) == [] and Q.unknown_record_problems(rec) == [] and Q.aws_record_problems(rec) == []
    assert Q.coverage_record_problems(rec) == []
    assert rec["source_metadata"]["quality_flags"] == []
    assert rec["source_metadata"]["analysis"]["model"]["name"] == "UNKNOWN"
    assert rec["review_status"] != "HUMAN_APPROVED" and "HUMAN_APPROVED" not in json.dumps(rec["source_metadata"]["analysis"])


@pytest.mark.parametrize("uid", IDS)
def test_every_reference_uses_the_commit_of_its_own_version(uid):
    rec = record(uid)
    other = [c for u, c in PINS.items() if u != uid][0]
    assert rec["evidence_references"]
    for e in rec["evidence_references"]:
        assert e["source_commit_sha"] == PINS[uid] and other not in e["url"] and PINS[uid] in e["url"]
        assert e["url"].endswith("#L%d" % e["line_start"] if e["line_start"] == e["line_end"] else "#L%d-L%d" % (e["line_start"], e["line_end"]))
        assert e["reference_type"] in ("QUOTE", "LINK") and (e["reference_type"] == "LINK") == ("range_sha256" in e) and ("excerpt" in e) == (e["reference_type"] == "QUOTE")
    # the version section of the CHANGELOG is read at its own commit: the v2.11.4 section starts at line 4, not 104
    assert min(e["line_start"] for e in rec["evidence_references"] if e["path"] == "CHANGELOG.md") < 100


@pytest.mark.parametrize("uid", IDS)
def test_quote_policy_unchanged_and_links_carry_no_text(uid):
    rec = record(uid)
    q = [e["excerpt"] for e in rec["evidence_references"] if e["reference_type"] == "QUOTE"]
    assert q and max(map(len, q)) <= 200 and sum(map(len, q)) <= AG.RECORD_QUOTE_BUDGET
    assert not any("excerpt" in e for e in rec["evidence_references"] if e["reference_type"] == "LINK")


def test_verify_refs_report_matches_every_stored_reference():
    rep = read_json(str(CQ / "verify-refs.json"))
    assert rep["read_only"] is True and rep["summary"] == {"MATCH": sum(len(record(u)["evidence_references"]) for u in IDS)}
    assert {r["update_id"] for r in rep["results"]} == set(IDS)
    assert all(r["status"] == "MATCH" and r["commit"] == PINS[r["update_id"]] for r in rep["results"])


@pytest.mark.parametrize("uid", IDS)
def test_unknowns_have_reasons_and_every_item_unit_is_mapped(uid):
    rec = record(uid)
    for c in rec["claims"]:
        if c["kind"] == "UNKNOWN":
            assert c["unknown_reason"] in Q.UNKNOWN_REASONS and c["checked_sources"] and not c.get("evidence_refs")
    cc = rec["source_metadata"]["change_coverage"]
    assert cc["unmapped_units"] == [] and cc["cited"] + cc["minor"] + cc["not_analyzed"] == cc["units_total"]
    assert {d["disposition"] for d in cc["dispositions"]} <= {"MINOR", "NOT_ANALYZED"}
    assert all(d["reason"]["ja"].strip() and d["reason"]["en"].strip() for d in cc["dispositions"])


def test_real_run_unit_sizing_is_workable():
    """The mapping granularity was tried on the real sections: 64 and 92 item units, mapped with claims, links and grouped dispositions."""
    assert record("aidlc-release-v2.11.5")["source_metadata"]["change_coverage"]["units_total"] == 64
    assert record("aidlc-release-v2.11.4")["source_metadata"]["change_coverage"]["units_total"] == 92


def test_aws_relevance_is_not_inflated():
    d5 = [c.get("classification") for c in record("aidlc-release-v2.11.5")["claims"]]
    d4 = [c.get("classification") for c in record("aidlc-release-v2.11.4")["claims"]]
    assert "DIRECT_IMPACT" not in d5 and d5.count("CONTEXTUAL_IMPACT") == 1
    assert d4.count("DIRECT_IMPACT") == 2 and d4.count("CONTEXTUAL_IMPACT") == 2
    refs = {e["ref_id"]: e for e in record("aidlc-release-v2.11.4")["evidence_references"]}
    for direct in [c for c in record("aidlc-release-v2.11.4")["claims"] if c.get("classification") == "DIRECT_IMPACT"]:
        assert any(Q.aws_terms(refs[r].get("excerpt")) or refs[r].get("aws_terms") or Q.aws_path(refs[r].get("path")) for r in direct["evidence_refs"])


CORE = {"core/scopes/aidlc-infra.md": "26e15a743b11c50fb23f51017b9eb7d4ab6096ca",
        "core/aidlc-common/stages/operation/environment-provisioning.md": "9bb970fb427c312a045b2784f05e4aab972a6216"}


def test_core_files_are_read_through_the_exact_path_allowlist_and_pinned():
    rec = record("aidlc-release-v2.11.4")
    assert not [c for c in rec["claims"] if c.get("unknown_reason") == "SOURCE_UNAVAILABLE"]
    got = {e["path"]: e for e in rec["evidence_references"] if e["path"].startswith("core/")}
    assert set(got) == set(CORE)
    for path, blob in CORE.items():
        assert got[path]["blob_sha"] == blob and got[path]["source_commit_sha"] == PINS["aidlc-release-v2.11.4"]
    man = read_json(str(CQ / "input-manifest.json"))
    assert man["files_not_read"] == [] and set(man["supplement_allowlist"]["exact_paths"]) == set(CORE)
    item = [i for i in man["items"] if i["update_id"] == "aidlc-release-v2.11.4"][0]
    assert {s["path"]: s["blob_sha"] for s in item["supplements"] if s["path"].startswith("core/")} == CORE
    assert all(not s["truncated"] for s in item["supplements"] if s["path"].startswith("core/"))
    assert not [i for i in man["items"] if i["update_id"] == "aidlc-release-v2.11.5" and any(s["path"].startswith("core/") for s in i["supplements"])]
    rep = read_json(str(CQ / "verify-refs.json"))
    assert {r["path"] for r in rep["results"] if r["path"].startswith("core/")} == set(CORE)
    for c in rec["claims"]:
        assert not re.search(r"\b(verified by running|we ran|was run and|tested in an AWS)\b", c["text"]["en"], re.I)


def test_run3_reduced_not_analyzed_units_and_kept_unknowns_honest():
    cc5 = record("aidlc-release-v2.11.5")["source_metadata"]["change_coverage"]
    cc4 = record("aidlc-release-v2.11.4")["source_metadata"]["change_coverage"]
    assert (cc5["cited"], cc5["minor"], cc5["not_analyzed"]) == (57, 2, 5) and (cc4["cited"], cc4["minor"], cc4["not_analyzed"]) == (84, 2, 6)
    # the two residuals that the core files cannot settle stay UNKNOWN with an accepted reason
    unk4 = " ".join(c["text"]["en"] for c in record("aidlc-release-v2.11.4")["claims"] if c["kind"] == "UNKNOWN")
    assert "unattended run does when it reaches the code plan approval" in unk4 and "Which AWS account, credentials or tool" in unk4
    unk5 = " ".join(c["text"]["en"] for c in record("aidlc-release-v2.11.5")["claims"] if c["kind"] == "UNKNOWN")
    assert "full set of values of the doctor JSON" in unk5 and "exit code of `aidlc config` is not stated" in unk5


def test_ingest_gate_and_preview_flags():
    s = read_json(str(CQ / "ingest-summary.json"))
    assert s["accepted"] == sorted(IDS) and s["gate_verdict"] == "REVIEW" and s["gate_reason_codes"] == ["review.unknowns"]
    assert s["remote_writes"] == 0 and s["model_called_by_python"] is False and s["local_dry_run"] is True
    idx = read_json(str(CQ / "site-data" / "index.json"))
    assert idx["preview_not_published"] is True and idx["published"] is False and idx["local_dry_run"] is True
    g = read_json(str(CQ / "gate-result.json"))
    assert g["verdict"] == "REVIEW" and not [c for c in g["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]


def test_review_table_has_crew_p1_mapping_with_existing_claim_ids():
    t = (CQ / "review-table.md").read_text()
    assert t.count("Crew P1 mapping") >= 2 and "Human check" in t
    for needle in ("Kiro harness", "kiro-v2", "stored harness id", "exit 2", "2.24.1", "Which plugins need a rebuild", "Plugin authors versus users",
                   "Environment Provisioning", "guard_policy: off", "unattended", "Integration branch", "`unit pin` JSON",
                   "Exact conditions under which doctor warns", "model is not in the list", "config models --quiet", "Always allow",
                   "When `config` exits 5", "Conditions that `--yes`", "Meaning of `ok` and `status`", "How to clear exit 5", "workspace-sync"):
        assert needle in t, needle
    for uid in IDS:
        ids = {c["claim_id"] for c in record(uid)["claims"]}
        sec = t.split("## v" + uid.rsplit("v", 1)[1])[1].split("\n## v")[0]
        mapped = re.findall(r"\| \d+ \|[^\n]*\| ((?:[a-z-]+-\d+(?:, )?)+) \|", sec.split("Crew P1 mapping")[1])
        assert mapped and all(i in ids for m in mapped for i in m.split(", "))
        assert "| | " not in t and re.search(r"\|  \|\n", sec)  # the human column stays empty


def test_self_evaluation_is_honest_and_consistent():
    t = (CQ / "self-evaluation.md").read_text()
    assert "not an independent review" in t and "HUMAN_APPROVED` is not set" in t
    sec = t.split("## 1.")[1].split("Residual items")[0]
    rows = [list(map(int, re.findall(r"\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", ln)[0])) for ln in sec.splitlines()
            if re.match(r"\| .* \| \d+ \| \d+ \| \d+ \| \d+ \| \d+ \| ", ln) and "合計" not in ln]
    assert len(rows) == 7
    assert sum(r[0] for r in rows) == 100
    assert sum(r[1] for r in rows) == 85 and sum(r[2] for r in rows) == 89  # run 3, both below the target of 90
    assert sum(r[3] for r in rows) == 83 and sum(r[4] for r in rows) == 83  # previous self-score (run 2) kept
    assert "Target of 90 or more was not reached" in t and "**Total**" in t.replace("合計 / ", "")
    assert "Target of 90 or more was not reached" in t


def test_older_evidence_is_kept_and_marked_superseded():
    old = ROOT / "docs" / "evidence" / "phase-1" / "operational-readiness" / "aidlc-final"
    assert (old / "analysis-output" / "aidlc-release-v2.11.5.json").is_file() and "SUPERSEDED" in (old / "README.md").read_text()
    assert "content-quality/aidlc-final" in (ROOT / "docs" / "evidence" / "phase-1" / "pre-acceptance" / "aidlc-final" / "README.md").read_text()
