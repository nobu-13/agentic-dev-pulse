"""JA-013 verification: logic on synthetic lines, and the committed reproduction result (no upstream clone needed)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ja013", ROOT / "scripts" / "phase1_1_ja013_verify.py")
V = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V)


def test_blank_line_separates_project_and_plain_definitions():
    seg = ["alpha", "", "beta  "]
    v = V.variants(seg)
    assert v["project_strip_drop_blank_join_LF"] == V.sha("alpha\nbeta")
    assert v["plain_join_LF"] == V.sha("alpha\n\nbeta  ")
    assert v["project_strip_drop_blank_join_LF"] != v["plain_join_LF"]


def test_without_blank_line_both_definitions_agree():
    seg = ["alpha", "beta"]
    v = V.variants(seg)
    assert v["project_strip_drop_blank_join_LF"] == v["plain_join_LF"]


def test_git_blob_sha_matches_git_definition():
    assert V.git_blob_sha(b"") == "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391"


def test_committed_result_is_spec_documentation_gap():
    d = json.loads((ROOT / "docs/evidence/phase-1.1/content-quality-hardening/ja-013-reproduction-r3.json").read_text(encoding="utf-8"))
    assert d["classification"] == "SPEC_DOCUMENTATION_GAP" and d["private_audit_inputs_read"] is False
    c = d["checks"]
    assert c["blob_sha_matches_stored"] and c["project_definition_reproduces_stored"] and not c["plain_definition_reproduces_stored"]
    assert d["population"]["link_references_checked"] == 544 and d["population"]["reproduce_under_project_definition"] == 544
    assert d["search_L1_L45_matching_ranges"]["plain_join_LF"] == []
