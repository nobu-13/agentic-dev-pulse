"""Parser tests use small synthetic fixtures only. The private audit originals are not needed and not present."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("audit_parse", ROOT / "scripts" / "phase1_1_audit_parse.py")
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

JA_FIELDS = ["対象URL・Version: https://example.test/ja/x/（x（元ID G01-00{n}））", "該当箇所: loc", "現在の記述: a", "問題点: b",
             "読者が誤解する可能性: c", "根拠となるEvidence: d", "日本語の修正案: e", "Severity: {sev}", "Confidence: High"]
EN_FIELDS = ["**Target URL / version:** https://example.test/x/ — v1", "**Location:** loc", "**Current wording:** a", "**Issue:** b",
             "**Potential reader misunderstanding:** c", "**Supporting evidence:** d", "**Proposed English correction:** e",
             "**Severity / Confidence:** {sev} / HIGH"]


def ja_doc(n, drop=None, dup=None, stray=True):
    out = ["# t", "## 5. score", "### JA-999（HIGH）", "| table |", "## 7. 全指摘事項", "### 7-1. cross"]
    for i in range(1, n + 1):
        fid = dup if (dup and i == n) else i
        out.append("### JA-%03d（LOW）" % fid)
        for f in JA_FIELDS:
            if drop and f.startswith(drop) and i == 2:
                continue
            out.append("- " + f.format(n=i, sev="LOW"))
        out.append("")
        if stray and i == 2:
            out += ["---", "note that is not a finding", "", "#### sub heading", ""]
    out += ["## 8. UI", "### JA-998（LOW）"]
    return "\n".join(out)


def en_doc(n):
    out = ["# t", "## 7. Complete finding inventory"]
    for i in range(1, n + 1):
        out.append("### EN-%03d — LOW — scope" % i)
        out += ["- " + f.format(sev="LOW") for f in EN_FIELDS]
        out.append("")
    out += ["### Unverifiable items", "- **v1** note", "## 8. UI"]
    return "\n".join(out)


def test_ja_parses_unique_ordered_and_ignores_stray_and_other_sections():
    r = P.parse_text(ja_doc(4), "JA")
    assert [f["id"] for f in r["findings"]] == ["JA-001", "JA-002", "JA-003", "JA-004"]
    assert r["problems"] == [] and r["heading_count"] == 4
    assert r["findings"][0]["original_id"] == "G01-001" and r["findings"][0]["target_url"] == "https://example.test/ja/x/"
    assert {s["after"] for s in r["stray"]} == {"JA-002"}
    assert P.completeness(r["findings"], "JA", 4) == []


def test_stray_lines_do_not_change_block_hash():
    a = P.parse_text(ja_doc(3, stray=True), "JA")["findings"][1]
    b = P.parse_text(ja_doc(3, stray=False), "JA")["findings"][1]
    assert a["block_sha256"] == b["block_sha256"] and a["line_end"] - a["line_start"] == 9


def test_missing_field_is_reported_as_truncation():
    r = P.parse_text(ja_doc(3, drop="Confidence"), "JA")
    assert any("JA-002" in p and "Confidence" in p for p in r["problems"])


def test_duplicate_and_gap_are_reported():
    r = P.parse_text(ja_doc(3, dup=2), "JA")
    assert any("duplicate id" in p for p in r["problems"])
    assert any("gaps" in p for p in P.completeness(r["findings"], "JA", 3))


def test_en_parses_and_block_ends_before_subheading():
    r = P.parse_text(en_doc(3), "EN")
    assert r["problems"] == [] and len(r["findings"]) == 3
    assert r["findings"][2]["confidence"] == "HIGH" and r["findings"][2]["scope"] == "scope"
    assert r["findings"][2]["line_end"] == r["findings"][2]["line_start"] + 8


def test_run_on_synthetic_files_and_counts(tmp_path):
    (tmp_path / P.JA_FILE).write_text(ja_doc(5), encoding="utf-8")
    (tmp_path / P.EN_FILE).write_text(en_doc(4), encoding="utf-8")
    ok = P.run(tmp_path, expected_ja=5, expected_en=4)
    assert ok["status"] == "PASS" and ok["inputs"]["JA"]["count"] == 5
    bad = P.run(tmp_path, expected_ja=6, expected_en=4)
    assert bad["status"] == "FAIL"


def test_committed_parse_result_is_pass_with_exact_counts_and_no_finding_text():
    d = json.loads((ROOT / "docs/evidence/phase-1.1/content-quality-hardening/audit-parse-result.json").read_text(encoding="utf-8"))
    assert d["status"] == "PASS" and d["problems"] == []
    assert d["inputs"]["JA"]["count"] == 310 and d["inputs"]["EN"]["count"] == 220
    ids = [f["id"] for k in ("JA", "EN") for f in d["inputs"][k]["findings"]]
    assert len(set(ids)) == 530
    for k in ("JA", "EN"):
        for f in d["inputs"][k]["findings"]:
            assert len(f.get("location", "")) <= P.LOCATION_MAX
            assert "current_wording" not in f and "issue" not in f


def test_extract_ids_respects_alphanumeric_boundaries():
    text = "JA-001、JA-002は重複。JA-002 XJA-003 JA-0044 JA-005x JA-0 (JA-006) EN-007 aJA-008 JA-009日本語"
    assert P.extract_ids(text, "JA") == ["JA-001", "JA-002", "JA-005", "JA-006", "JA-009"]
    assert P.extract_ids(text, "EN") == ["EN-007"]
