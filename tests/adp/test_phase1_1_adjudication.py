"""WP1: every one of the 530 audit findings is adjudicated with a reasoned verdict (scripts/phase1_1_adjudicate.py).

The private audit texts are not in the repository, so these tests read only the committed outputs: unified-findings.json,
finding-probes.json and the parse result (ids, line ranges and hashes only).
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / (name + ".py"))
    m = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, m)
    spec.loader.exec_module(m)
    return m


F = _mod("phase1_1_findings")
A = _mod("phase1_1_adjudicate")
DATA = json.loads((EVID / "unified-findings.json").read_text(encoding="utf-8"))
EXPECTED = ["JA-%03d" % i for i in range(1, 311)] + ["EN-%03d" % i for i in range(1, 221)]


def test_ids_are_ja_001_to_310_and_en_001_to_220_each_once():
    ids = [e["original_id"] for e in DATA]
    assert ids == EXPECTED
    assert len(set(ids)) == 530


def test_every_finding_has_a_verdict_and_a_non_empty_rationale():
    assert F.validate() == []
    assert A.validate_final(DATA) == []
    for e in DATA:
        assert e["verdict"] in F.VERDICTS
        assert len(e["rationale"].strip()) > 20, e["original_id"]
        assert e["summary"] and len(e["summary"]) <= A.SUMMARY_MAX


def test_no_finding_is_unverifiable_because_the_audit_text_was_missing():
    for e in DATA:
        text = " ".join(str(e[k] or "") for k in ("adjudication_detail", "status_detail", "rationale"))
        assert not (e["adjudication"] == "UNVERIFIABLE" and F.MISSING_TEXT_RX.search(text)), e["original_id"]
        assert not re.search(r"audit text not on disk|only the ID is known", text), e["original_id"]


def test_validate_rejects_missing_text_reason_and_empty_rationale(tmp_path):
    d = json.loads(json.dumps(DATA))
    d[0]["adjudication"], d[0]["adjudication_detail"] = "UNVERIFIABLE", "audit text not on disk; only the ID is known"
    d[1]["rationale"] = " "
    d[2]["verdict"] = "DEFERRED"
    p = tmp_path / "f.json"
    p.write_text(json.dumps(d))
    errs = F.validate(p)
    assert any(DATA[0]["original_id"] in x and "audit text is missing" in x for x in errs)
    assert any(DATA[1]["original_id"] in x and "rationale" in x for x in errs)
    assert any(DATA[2]["original_id"] in x and "verdict" in x for x in errs)


def test_open_and_candidate_findings_name_an_owner():
    for e in DATA:
        if e["verdict"] in ("OPEN", "FIXED_IN_CANDIDATE"):
            assert e["owner"] in A.OWNERS + ("UNASSIGNED",), e["original_id"]
        if e["verdict"] == "HUMAN_DECISION_REQUIRED":
            assert e["owner"] == "HUMAN" and e["final_status"] == "HUMAN_DECISION_REQUIRED"


def test_block_hashes_bind_each_entry_to_the_parsed_private_input():
    parsed = json.loads((EVID / "audit-parse-result.json").read_text(encoding="utf-8"))
    blocks = {f["id"]: f["block_sha256"] for lang in ("JA", "EN") for f in parsed["inputs"][lang]["findings"]}
    assert all(e["input_block_sha256"] == blocks[e["original_id"]] for e in DATA)


def test_no_audit_text_is_copied_into_the_public_outputs():
    blob = (EVID / "unified-findings.json").read_text(encoding="utf-8") + (EVID / "finding-probes.json").read_text(encoding="utf-8")
    assert not re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", blob), "Japanese text in public adjudication output"


def test_verdict_maps_to_the_required_vocabularies():
    for e in DATA:
        assert e["adjudication"] in F.ADJUDICATIONS and e["final_status"] in F.FINAL_STATUSES
        if e["verdict"] == "OPEN" or e["verdict"] == "FIXED_IN_CANDIDATE":
            assert e["final_status"] == "DEFERRED"
        if e["verdict"].startswith("FIXED_IN_CODE") or e["verdict"] == "FIXED_IN_DOCS":
            assert e["final_status"] == "FIXED"


def test_dedicated_probes_are_applied():
    probes = json.loads((EVID / "finding-probes.json").read_text(encoding="utf-8"))["findings"]
    by = {e["original_id"]: e for e in DATA}
    for fid, p in probes.items():
        assert by[fid]["verdict"] == p["verdict"], fid
        assert any(x["kind"] == "dedicated_probe" for x in by[fid]["evidence"])


def test_adjudication_doc_counts_match_the_matrix():
    m = json.loads((EVID / "remediation-matrix.json").read_text(encoding="utf-8"))
    doc = (ROOT / "docs" / "design" / "phase-1.1" / "content-quality-hardening" / "finding-adjudication.md").read_text(encoding="utf-8")
    for v in F.VERDICTS:
        row = re.search(r"^\| %s \|.*\| (\d+) \|$" % v, doc, re.M)
        assert row and int(row.group(1)) == m["verdict_counts"].get(v, 0), v
    assert "| Total | | | 530 |" in doc
    for e in DATA:
        if e["verdict"] == "HUMAN_DECISION_REQUIRED" or e["owner"] == "UNASSIGNED":
            assert "| %s |" % e["original_id"] in doc, e["original_id"]
