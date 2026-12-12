import importlib.util
import sys
from pathlib import Path

_P = Path(__file__).resolve().parents[2] / "scripts" / "phase1_1_findings.py"
_spec = importlib.util.spec_from_file_location("phase1_1_findings", _P)
F = importlib.util.module_from_spec(_spec)
sys.modules["phase1_1_findings"] = F
_spec.loader.exec_module(F)


def test_unified_findings_has_530_unique_ids():
    assert F.validate() == []
    import json
    data = json.loads(F.FINDINGS.read_text(encoding="utf-8"))
    assert len(data) == 530 and len({e["original_id"] for e in data}) == 530


def test_manifest_covers_all_ids_and_marks_inputs_unavailable():
    import json
    m = json.loads(F.MANIFEST.read_text(encoding="utf-8"))
    assert m["total_ids"] == 530 and set(m["ids"]) == set(F.expected_ids())
    assert all(i["sha256"] == "NOT_AVAILABLE" for i in m["inputs"])


def test_validate_detects_duplicate(tmp_path):
    import json
    d = F.build_findings()
    d[1]["original_id"] = d[0]["original_id"]
    p = tmp_path / "f.json"
    p.write_text(json.dumps(d))
    assert F.validate(p)


def test_enums_are_the_required_vocabularies():
    assert set(F.ADJUDICATIONS) == {"CONFIRMED", "PARTIALLY_CONFIRMED", "NOT_CONFIRMED", "UNVERIFIABLE", "DUPLICATE"}
    assert set(F.FINAL_STATUSES) == {"FIXED", "VERIFIED_FIXED", "DEFERRED", "HUMAN_DECISION_REQUIRED", "NOT_APPLICABLE"}


def test_committed_findings_use_only_enum_values():
    import json
    data = json.loads(F.FINDINGS.read_text(encoding="utf-8"))
    assert F.check_vocabulary(data) == []
    assert all(e["adjudication"] in F.ADJUDICATIONS and e["final_status"] in F.FINAL_STATUSES for e in data)


def test_validate_rejects_legacy_adjudication(tmp_path):
    import json
    d = F.build_findings()
    d[0]["adjudication"] = "NOT_REPRODUCED"
    p = tmp_path / "f.json"
    p.write_text(json.dumps(d))
    assert any("adjudication" in e for e in F.validate(p))


def test_validate_rejects_legacy_final_status(tmp_path):
    import json
    for bad in ("OPEN_UNVERIFIED", "PROPOSED_PENDING_HUMAN_REVIEW", "CONFIRMED_DEFINITION_DOCUMENTED_NO_CONTENT_ERROR", None):
        d = F.build_findings()
        d[0]["final_status"] = bad
        p = tmp_path / "f.json"
        p.write_text(json.dumps(d))
        assert any("final_status" in e for e in F.validate(p))


def test_validate_accepts_every_enum_value(tmp_path):
    import json
    d = F.build_findings()
    for i, (a, s) in enumerate(zip(F.ADJUDICATIONS, F.FINAL_STATUSES)):
        d[i]["adjudication"], d[i]["final_status"] = a, s
    p = tmp_path / "f.json"
    p.write_text(json.dumps(d))
    assert F.validate(p) == []
