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
