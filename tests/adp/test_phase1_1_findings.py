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


def test_manifest_covers_all_ids_and_records_real_input_hashes():
    import json
    m = json.loads(F.MANIFEST.read_text(encoding="utf-8"))
    assert m["total_ids"] == 530 and set(m["ids"]) == set(F.expected_ids())
    by = {i["language"]: i for i in m["inputs"]}
    assert by["JA"]["sha256"].startswith("32e5b3bd") and by["JA"]["size_bytes"] == 427864 and by["JA"]["parsed_findings"] == 310
    assert by["EN"]["sha256"].startswith("97c017d8") and by["EN"]["size_bytes"] == 265234 and by["EN"]["parsed_findings"] == 220
    assert all(i["on_disk"] is True and i["private_commit"].startswith("d11db4f") for i in m["inputs"])
    assert all(len(e["block_sha256"]) == 64 for e in m["ids"].values())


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


# ---- finding status: D-001 and CANDIDATE_FIXED (crew readiness WP3) ----------------------------------------------------------------------
def _status_doc():
    import json
    return json.loads((F.ROOT / "docs" / "ops" / "phase-1.1-semantic" / "finding-status.json").read_text(encoding="utf-8"))


def test_d001_is_not_closed_and_separates_structural_from_semantic():
    rows = {r["finding_id"]: r for r in _status_doc()["findings"]}
    d = rows["D-001"]
    assert d["status"] == "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED"
    assert d["structural_block"] == "RESOLVED" and d["semantic_quality"] == "UNVERIFIED"
    assert d["independent_verification"] == "NONE" and d["severity"] == "HIGH"
    assert "Closed in" not in d["note"] and "not a closed state" in d["note"]


def test_no_finding_row_is_independently_verified_or_closed():
    doc = _status_doc()
    for r in doc["findings"] + doc["c_series"]:
        assert r["independent_verification"] == "NONE", r["finding_id"]
        assert r["status"] in doc["statuses"] and r["status"] != "CLOSED"
    assert "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED" in doc["statuses"]


def test_candidate_fixed_means_candidate_exists_not_verified():
    text = (F.ROOT / "docs" / "ops" / "phase-1.1-semantic" / "finding-status.md").read_text(encoding="utf-8")
    assert "CANDIDATE_FIXED" in text and "not independently verified" in text
    status_script = (F.ROOT / "scripts" / "phase1_1_semantic_status.py").read_text(encoding="utf-8")
    assert "NOT independently verified" in status_script
    assert "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED" in status_script


def _corrections():
    import json
    p = F.ROOT / "docs" / "ops" / "phase-1.1-semantic" / "finding-status-corrections.jsonl"
    return [x for x in p.read_text(encoding="utf-8").splitlines()], [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]


def test_corrections_log_is_append_only_chain_and_records_d001():
    import hashlib
    lines, recs = _corrections()
    assert [r["seq"] for r in recs] == list(range(1, len(recs) + 1))
    assert recs[0]["prev_line_sha256"] is None
    for i in range(1, len(lines)):
        assert recs[i]["prev_line_sha256"] == hashlib.sha256(lines[i - 1].encode("utf-8")).hexdigest()
    d = [r for r in recs if r["finding_id"] == "D-001"][0]
    assert d["corrects"]["status"] == "CANDIDATE_FIXED" and d["new"]["status"] == "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED"


# Digests of the lines of the log as first committed. A later commit may only add lines after these; rewriting a line (even with a consistent
# hash chain) or reordering them changes a digest and fails here. When a correction is appended, add the digest of its line to this tuple.
COMMITTED_LINE_SHA256 = (
    "da2287785aedd0119c3af2c1e9348d7315ef898593fece197fb355cad78f6542",
    "3072f2a523f8cf6c7b01f12144435d3dee789067e177ea5715cf303414939bad",
)


def test_corrections_log_keeps_every_previously_committed_line():
    import hashlib
    lines, _ = _corrections()
    assert len(lines) >= len(COMMITTED_LINE_SHA256)
    assert tuple(hashlib.sha256(x.encode("utf-8")).hexdigest() for x in lines[:len(COMMITTED_LINE_SHA256)]) == COMMITTED_LINE_SHA256


def test_append_corrections_adds_only_missing_records(tmp_path):
    spec = importlib.util.spec_from_file_location("p11_status", F.ROOT / "scripts" / "phase1_1_semantic_status.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    p = tmp_path / "c.jsonl"
    assert m.append_corrections(p) == ["COR-001", "COR-002"]
    first = p.read_text(encoding="utf-8")
    assert m.append_corrections(p) == [] and p.read_text(encoding="utf-8") == first
    committed, _ = _corrections()
    assert first.splitlines() == committed  # the committed log is exactly what the script produces

