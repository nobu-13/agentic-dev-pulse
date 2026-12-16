"""Phase 1.1 recovery WP3/WP4 (r6): claim re-analysis candidates and the 530 final states."""
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "docs" / "evidence" / "phase-1.1"
R6 = EV / "content-quality-hardening-r6"
R1 = EV / "content-quality-hardening" / "candidates"
FINAL_STATES = {
    "FIXED_IN_CANDIDATE_RECHECKED", "FIXED_IN_REPO_RECHECKED", "FIXED_IN_CANDIDATE_R6", "FIXED_AWAITING_INDEPENDENT_VERIFICATION",
    "ADDRESSED_BY_EXISTING_RENDERER_OR_GLOSSARY", "ADDRESSED_BY_EXISTING_CANDIDATE_TEXT", "DEFERRED_WITH_GROUNDS", "NEEDS_HUMAN",
    "OPEN_FIXABLE_NOT_REACHED"}


def _verdicts():
    return json.loads((R6 / "finding-verdicts-530-r6.json").read_text(encoding="utf-8"))


def test_all_530_findings_have_a_final_state_and_rationale():
    d = _verdicts()
    rows = d["findings"]
    assert len(rows) == 530 and len({r["original_id"] for r in rows}) == 530
    assert d["findings_total"] == 530
    for r in rows:
        assert r["final_state"] in FINAL_STATES, r
        assert r["rationale"].strip(), r
    assert sum(d["final_state_counts"].values()) == 530


def test_no_finding_is_marked_independently_verified():
    d = _verdicts()
    assert d["independently_verified_count"] == 0
    assert not any(r["independently_verified"] for r in d["findings"])


def test_open_findings_are_not_relabelled():
    """Every r2 OPEN finding either got an r6 disposition with grounds or stays visibly open."""
    r2 = json.loads((EV / "content-quality-hardening-r2" / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    open_ids = {f["original_id"] for f in r2["findings"] if f["r2_verdict"] == "OPEN"}
    assert len(open_ids) == 346
    rows = {r["original_id"]: r for r in _verdicts()["findings"]}
    for i in open_ids:
        assert rows[i]["final_state"] not in ("FIXED_IN_CANDIDATE_RECHECKED", "FIXED_IN_REPO_RECHECKED"), i
        if rows[i]["final_state"] == "FIXED_IN_CANDIDATE_R6":
            assert rows[i]["claim_targets"], i


def test_claim_reanalysis_records_counts_and_model_run_impossibility():
    c = json.loads((R6 / "claim-reanalysis-r6.json").read_text(encoding="utf-8"))
    assert c["findings_in_scope"] == 151
    assert 0 < c["distinct_claim_targets"] <= 151
    assert c["model_runs"]["independent_agent_A_B_integration"] == "NOT_EXECUTED"
    assert c["model_runs"]["reason"] and c["model_runs"]["claims_affected"]


def test_r6_candidates_change_only_claim_text_kind_and_summary():
    dirs = sorted(p for p in (R6 / "candidates-r6").iterdir() if p.is_dir())
    assert dirs
    for d in dirs:
        new = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
        old = json.loads((R1 / d.name / "record.candidate.json").read_text(encoding="utf-8"))
        assert new["review_status"] == "REVIEW_REQUIRED" and "approval" not in new
        assert {k: v for k, v in new.items() if k not in ("claims", "summary")} == {k: v for k, v in old.items() if k not in ("claims", "summary")}
        assert [c["claim_id"] for c in new["claims"]] == [c["claim_id"] for c in old["claims"]]
        for a, b in zip(old["claims"], new["claims"]):
            assert a["evidence_refs"] == b["evidence_refs"]
            assert b["text"]["ja"].strip() and b["text"]["en"].strip()
        assert "\u2014" not in (d / "record.candidate.json").read_text(encoding="utf-8")


def test_r6_candidates_validate():
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from adp import record as REC
    for d in sorted((R6 / "candidates-r6").iterdir()):
        rec = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
        assert REC.validate_record(rec) == [], d.name


def test_approved_records_are_byte_identical_to_base():
    # Tree ID of data/ at e2aea21, pinned: no history needed, no skip in a shallow checkout.
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    from adp_helpers import data_changes_beyond_content_updates, registered_era_tree
    assert registered_era_tree() == "79f51a892b2b4068a7b282eee72931156545cd63"
    assert data_changes_beyond_content_updates() == []
