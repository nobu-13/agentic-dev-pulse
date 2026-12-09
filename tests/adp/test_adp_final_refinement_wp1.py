"""Final content refinement (run B): the consolidated prompt v3 AI-DLC analyses. Static checks of committed files, no network.

Covers what changed in this run: the three-layer output (quick summary of 5 to 8 items whose claim ids resolve), scope markers,
the corrected `infra` approval statement (N-1), the doctor JSON statement read from the code (N-2), `guard_policy: off` as
existing context (N-4), verify-refs MATCH, change-unit mapping and the honest status words. The earlier evidence directories
and their tests stay as they are."""
import json
import re
from pathlib import Path

import pytest

from adp import agentic as AG
from adp import quality as Q
from adp.util import read_json

ROOT = Path(__file__).resolve().parents[2]
FR = ROOT / "docs" / "evidence" / "phase-1" / "final-refinement" / "aidlc-final"
CQ = ROOT / "docs" / "evidence" / "phase-1" / "content-quality" / "aidlc-final"
IDS = ("aidlc-release-v2.11.5", "aidlc-release-v2.11.4")
PINS = {"aidlc-release-v2.11.5": "30d674ed196c7051222130ce344bf513c82eff2b", "aidlc-release-v2.11.4": "61fdb122428d86b56b7e8d598787095f2c97d3e1"}


def record(uid):
    return read_json(str(FR / "site-data" / "updates" / (uid + ".json")))["record"]


def output(uid):
    return read_json(str(FR / "analysis-output" / (uid + ".json")))


def claim(rec, cid):
    return [c for c in rec["claims"] if c["claim_id"] == cid][0]


@pytest.mark.parametrize("uid", IDS)
def test_record_is_strict_v3_and_passes_the_mechanical_record_checks(uid):
    rec = record(uid)
    assert Q.is_strict_record(rec)
    assert Q.pin_problems(rec) == [] and Q.unknown_record_problems(rec) == [] and Q.aws_record_problems(rec) == []
    assert Q.coverage_record_problems(rec) == []
    assert rec["source_metadata"]["quality_flags"] == []
    assert rec["source_metadata"]["analysis"]["model"]["name"] == "UNKNOWN"
    assert rec["review_status"] != "HUMAN_APPROVED" and "HUMAN_APPROVED" not in json.dumps(rec["source_metadata"]["analysis"])
    cc = rec["source_metadata"]["change_coverage"]
    assert cc["unmapped_units"] == [] and cc["not_analyzed"] == 0
    assert cc["cited"] + cc["minor"] == cc["units_total"]


@pytest.mark.parametrize("uid", IDS)
def test_quick_summary_has_5_to_8_items_and_claim_ids_resolve(uid):
    out, rec = output(uid), record(uid)
    qs = out["quick_summary"]
    assert AG.QUICK_SUMMARY_RANGE[0] <= len(qs) <= AG.QUICK_SUMMARY_RANGE[1] and len(qs) == 8
    known = {c["claim_id"]: c["kind"] for c in rec["claims"]}
    assert AG.claim_ids_of(out) == known
    for q in qs:
        assert q["claim_ids"] and all(c in known for c in q["claim_ids"])
        kinds = {known[c] for c in q["claim_ids"]}
        assert q["kind"] != "FACT" or kinds == {"FACT"}
        assert q["kind"] != "UNKNOWN" or kinds == {"UNKNOWN"}
        assert q["text"]["ja"] != q["text"]["en"] and q.get("action_needed") in ("REQUIRED", "RECOMMENDED", "NONE")
    assert rec["source_metadata"]["analysis"]["quick_summary"] == qs


@pytest.mark.parametrize("uid", IDS)
def test_every_reference_uses_the_commit_of_its_own_version_and_quotes_stay_within_budget(uid):
    rec = record(uid)
    other = [c for u, c in PINS.items() if u != uid][0]
    for e in rec["evidence_references"]:
        assert e["source_commit_sha"] == PINS[uid] and other not in e["url"] and PINS[uid] in e["url"]
        assert (e["reference_type"] == "LINK") == ("range_sha256" in e)
    q = [e["excerpt"] for e in rec["evidence_references"] if e["reference_type"] == "QUOTE"]
    assert q and max(map(len, q)) <= 200 and sum(map(len, q)) <= AG.RECORD_QUOTE_BUDGET


def test_verify_refs_report_matches_every_stored_reference():
    rep = read_json(str(FR / "verify-refs.json"))
    assert rep["read_only"] is True and rep["summary"] == {"MATCH": sum(len(record(u)["evidence_references"]) for u in IDS)}


def test_guard_policy_of_infra_is_marked_as_existing_context_since_2_11_0():
    rec = record("aidlc-release-v2.11.4")
    hit = [c for c in rec["claims"] if "guard_policy: off" in c["text"]["en"] and "2.11.0" in c["text"]["en"]]
    assert len(hit) == 1 and hit[0]["scope"] == "EXISTING_CONTEXT" and "2.11.0" in hit[0]["text"]["ja"]
    # the 2.11.0 entry of the CHANGELOG at the pinned commit is read as a supplement, not only taken from a review
    paths = {e["path"]: e for e in rec["evidence_references"] if e["path"] == "CHANGELOG.md" and e["line_start"] == 379}
    assert paths and paths["CHANGELOG.md"]["source_commit_sha"] == PINS["aidlc-release-v2.11.4"]


def test_infra_plan_approval_is_not_stated_to_apply_to_every_run():
    """N-1: the scope file lowers plan approval for undirected work, so 'every run' is not supported; the unattended case stays UNKNOWN."""
    rec = record("aidlc-release-v2.11.4")
    text = " ".join(c["text"]["en"] + c["text"]["ja"] for c in rec["claims"])
    assert "applies to every run" not in text and "すべての実行に当てはまり" not in text
    k = claim(rec, keys_id("constraints", "Plan approval on `infra` has a condition"))
    assert k["kind"] == "FACT" and k["scope"] == "EXISTING_CONTEXT"
    assert "undirected work" in k["text"]["en"] and "undirected work" in k["text"]["ja"]
    unk = [c for c in rec["claims"] if c["kind"] == "UNKNOWN" and "undirected" in c["text"]["en"]]
    assert len(unk) == 1 and unk[0]["unknown_reason"] == "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"
    assert {"changelog", "s1", "s2", "s3"} <= set(unk[0]["checked_sources"])
    ctx = [c for c in rec["claims"] if c.get("classification") == "CONTEXTUAL_IMPACT"][0]
    assert "undirected work" in ctx["text"]["en"] and "undirected work" in ctx["text"]["ja"]


def keys_id(field, start):
    rec = record("aidlc-release-v2.11.4")
    return [c["claim_id"] for c in rec["claims"] if c["claim_id"].rsplit("-", 1)[0] == field.replace("_", "-") and c["text"]["en"].startswith(start)][0]


def test_doctor_json_status_is_read_from_the_code_at_the_pinned_commit():
    """N-2: the values failed / warning / ok and exit 2 are FACT as implemented; the open part stays UNKNOWN; nothing was run."""
    rec = record("aidlc-release-v2.11.5")
    c = [x for x in rec["claims"] if x["text"]["en"].startswith("As implemented in the code at the pinned commit")][0]
    assert c["kind"] == "FACT" and all(w in c["text"]["en"] for w in ("`failed`", "`warning`", "`ok`", "exit 2", "invalid-config", "not executed"))
    assert "実行はしていません" in c["text"]["ja"]
    refs = {e["ref_id"]: e for e in rec["evidence_references"]}
    doc = [refs[r] for r in c["evidence_refs"] if refs[r]["path"] == "core/tools/aidlc-doctor.ts"]
    assert doc and all(e["source_commit_sha"] == PINS["aidlc-release-v2.11.5"] for e in doc)
    assert any(e["line_start"] <= 703 and e["line_end"] >= 723 for e in doc)
    unk = [x for x in rec["claims"] if x["kind"] == "UNKNOWN" and "withWorkflowFindings" in x["text"]["en"]]
    assert len(unk) == 1 and "s4" in unk[0]["checked_sources"]


def test_input_manifest_records_the_doctor_range_and_the_allowlist():
    m = read_json(str(FR / "input-manifest.json"))
    assert m["supplement_allowlist"]["supplement_max_files"] == 5
    assert m["supplement_allowlist"]["exact_paths"] == ["core/scopes/aidlc-infra.md", "core/aidlc-common/stages/operation/environment-provisioning.md", "core/tools/aidlc-doctor.ts"]
    assert m["bundles_in_git"] is False and m["local_dry_run"] is True
    for it in m["items"]:
        assert len(it["supplements"]) <= 5 and it["tag_commit_sha"] == PINS[it["update_id"]]
    doc = [s for i in m["items"] for s in i["supplements"] if s["path"] == "core/tools/aidlc-doctor.ts"][0]
    assert doc["blob_sha"] == "afd7834ed1fc7a353481356179a7e6db74ae4c25" and (doc["first_line"], doc["last_line"]) == (584, 739) and doc["truncated"] is False and doc["chars"] <= 20000


@pytest.mark.parametrize("v", ("2.11.5", "2.11.4"))
def test_size_reports_are_metrics_with_both_languages(v):
    r = read_json(str(FR / ("size-report-v%s.json" % v)))
    b = read_json(str(FR / ("size-report-before-v%s.json" % v)))
    assert r["metric_only"] is True and set(r["languages"]) == {"en", "ja"}
    assert r["languages"]["en"]["body_chars"] < b["languages"]["en"]["body_chars"] and r["languages"]["ja"]["body_chars"] < b["languages"]["ja"]["body_chars"]
    assert r["repetition"]["en"]["exact_repeated_sentences"] == 0 and r["repetition"]["ja"]["exact_repeated_sentences"] == 0


def test_review_table_maps_n1_n2_n4_and_says_the_rest_is_unknown_and_nothing_is_approved():
    t = (FR / "review-table.md").read_text(encoding="utf-8")
    for n in ("N-1", "N-2", "N-4"):
        assert "| %s |" % n in t
    assert "N-3" in t and "UNKNOWN" in t and "N-5 から N-9" in t
    assert "No human approval is recorded" in t
    for uid in IDS:  # the human column stays empty
        sec = t.split("## v" + uid.rsplit("v", 1)[1])[1].split("\n## v")[0]
        assert re.search(r"\|  \|\n", sec)
    assert "重要な変更の前後チェックリスト" in t


def test_earlier_evidence_stays_and_points_forward():
    assert (CQ / "analysis-output" / "aidlc-release-v2.11.4.json").exists()
    assert "superseded" in (CQ / "README.md").read_text(encoding="utf-8").lower()
    assert "final-refinement" in (CQ / "README.md").read_text(encoding="utf-8")


def test_self_evaluation_is_honest_and_consistent():
    t = (FR / "self-evaluation.md").read_text(encoding="utf-8")
    assert "not an independent review" in t and "HUMAN_APPROVED` is not set" in t
    sec = t.split("## 1.")[1].split("Residual items")[0]
    rows = [list(map(int, re.findall(r"\| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|", ln)[0])) for ln in sec.splitlines()
            if re.match(r"\| .* \| \d+ \| \d+ \| \d+ \| \d+ \| \d+ \| ", ln) and "合計" not in ln]
    assert len(rows) == 7 and sum(r[0] for r in rows) == 100
    assert sum(r[1] for r in rows) == 87 and sum(r[2] for r in rows) == 89  # this run, below the target of 90 (not pursued)
    assert sum(r[3] for r in rows) == 85 and sum(r[4] for r in rows) == 89  # previous self-score (run 3) kept
    assert "not pursued and not reached" in t
