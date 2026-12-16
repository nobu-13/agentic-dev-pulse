import importlib.util
import json
import sys
from pathlib import Path

_P = Path(__file__).resolve().parents[2] / "scripts" / "phase1_1_remediation_matrix.py"
_spec = importlib.util.spec_from_file_location("phase1_1_remediation_matrix", _P)
M = importlib.util.module_from_spec(_spec)
sys.modules["phase1_1_remediation_matrix"] = M
_spec.loader.exec_module(M)


def test_matrix_is_current_and_uses_enums():
    cur = json.loads(M.MATRIX.read_text(encoding="utf-8"))
    assert M.build() == cur
    assert M.check_vocabulary(cur["findings"]) == []
    assert set(cur["status_counts"]) <= set(M.FINAL_STATUSES)
    assert set(cur["adjudication_counts"]) <= set(M.ADJUDICATIONS)


def test_known_findings_mapping():
    by = {e["original_id"]: e for e in json.loads(M.MATRIX.read_text(encoding="utf-8"))["findings"]}
    assert (by["JA-013"]["adjudication"], by["JA-013"]["final_status"], by["JA-013"]["verdict"]) == ("CONFIRMED", "FIXED", "FIXED_IN_DOCS")
    assert by["EN-001"]["verdict"] == "FIXED_IN_CODE" and "RM-01" in by["EN-001"]["remediation_ids"]
    assert by["JA-245"]["verdict"] == "FIXED_IN_CANDIDATE" and by["JA-245"]["owner"] == "FEAT-004"
    assert by["JA-007"]["final_status"] == "HUMAN_DECISION_REQUIRED"
    assert all(by[i]["status_detail"] and by[i]["adjudication_detail"] for i in by)


def test_matrix_counts_match_findings():
    cur = json.loads(M.MATRIX.read_text(encoding="utf-8"))
    assert cur["findings_total"] == 530 and sum(cur["verdict_counts"].values()) == 530
    assert "UNVERIFIABLE" not in cur["adjudication_counts"]


def test_check_vocabulary_rejects_legacy_values():
    for field, bad in (("adjudication", "NOT_REPRODUCED"), ("adjudication", "CONFIRMED_REPRODUCIBILITY_DEFECT"),
                       ("final_status", "OPEN_UNVERIFIED"), ("final_status", "NOT_REPRODUCED_REFERRER_GAP_FIXED"),
                       ("final_status", "PROPOSED_PENDING_HUMAN_REVIEW")):
        e = {"original_id": "X", "adjudication": "UNVERIFIABLE", "final_status": "DEFERRED"}
        e[field] = bad
        assert M.check_vocabulary([e]) and field in M.check_vocabulary([e])[0]


def test_check_vocabulary_accepts_valid():
    assert M.check_vocabulary([{"original_id": "X", "adjudication": "DUPLICATE", "final_status": "VERIFIED_FIXED"}]) == []
