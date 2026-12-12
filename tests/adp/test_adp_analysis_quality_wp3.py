"""Backfill readiness WP3: claim-to-item correspondence, MINOR reasons, ja/en semantic parity. All flags are non-blocking."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from adp import coverage as COV  # noqa: E402
from adp import quality as Q  # noqa: E402

REPO = os.path.join(os.path.dirname(__file__), "..", "..")
UID = "aidlc-release-v2.11.5"


@pytest.fixture
def bundle():
    with open(os.path.join(REPO, "docs", "evidence", "phase-1", "dual-agent", "wp5", "analysis-input", UID + ".json"), encoding="utf-8") as f:
        return json.load(f)


def L(ja, en):
    return {"ja": ja, "en": en}


def test_semantic_parity_agrees_on_matching_numbers_commands_and_exit_codes():
    t = L("`aidlc doctor` は終了コード 2 で失敗します (v2.12.0 以降)", "`aidlc doctor` fails with exit code 2 (since v2.12.0)")
    assert Q.semantic_parity_flags(t, "FACT") == []


@pytest.mark.parametrize("ja,en,code", [
    ("3 つのファイル", "4 files", "NUMBER_PARITY"),
    ("v2.12.0 で追加", "added in v2.11.0", "VERSION_PARITY"),
    ("`aidlc init` を実行", "run `aidlc update`", "COMMAND_PARITY"),
    ("終了コード 1 を返す", "exits with code 2", "EXIT_CODE_PARITY"),
    ("すべての場合に適用", "applies in all cases except Windows", "EXCEPTION_PARITY"),
])
def test_semantic_parity_flags_each_kind(ja, en, code):
    assert code in [c for c, _ in Q.semantic_parity_flags(L(ja, en), "FACT")]


def test_semantic_parity_ignores_translated_placeholder_names():
    t = L("`aidlc update --version <リリース>`", "`aidlc update --version <release>`")
    assert Q.semantic_parity_flags(t) == []


def test_semantic_parity_is_not_a_similarity_score():
    # identical length and shape, different meaning: still flagged; different length, same meaning: not flagged
    assert Q.semantic_parity_flags(L("5 個", "6 items"))
    assert not Q.semantic_parity_flags(L("5 個の項目が追加されました、詳細は省略します", "5 items"))


def test_corresponds_needs_an_anchor_or_two_content_words():
    unit = "- The `doctor` command now exits with code 2 when config.yaml is missing"
    assert COV.corresponds("doctor exits 2 for a missing config", unit)
    assert COV.corresponds("The `doctor` command changed", unit)
    assert not COV.corresponds("Release packaging was reorganized", unit)


def test_reference_range_without_a_matching_claim_is_not_semantic_coverage(bundle):
    plan = max(COV.reference_plan(bundle), key=lambda p: len(p["unit_ids"]))
    out = {"evidence": [], "references": [{"ref_id": "r1", "source": "changelog", "first_line": plan["first_line"],
                                           "last_line": plan["last_line"], "range_sha256": plan["range_sha256"]}],
           "fields": {"specific_changes": [{"kind": "FACT", "text": L("全く無関係の話", "Completely unrelated zebra topic"),
                                            "evidence_refs": ["r1"]}]}, "change_coverage": []}
    corr = COV.reference_correspondence(out, bundle)
    assert set(corr) == set(plan["unit_ids"]) and not any(corr.values())
    flags = COV.correspondence_flags(out, bundle)
    assert [f["code"] for f in flags] == ["REFERENCE_UNIT_WITHOUT_CLAIM"]
    num, den, _ = COV.semantic_coverage(out, bundle)
    assert num == 0 and den > 0


def test_matching_claim_makes_range_units_count(bundle):
    plan = COV.reference_plan(bundle)[0]
    texts = {ln["unit_id"]: ln["text"] for _, ln in COV._section_lines(bundle) if ln.get("unit_kind") == "item"}
    claim = " ".join(texts[u] for u in plan["unit_ids"])
    out = {"evidence": [], "references": [{"ref_id": "r1", "source": "changelog", "first_line": plan["first_line"],
                                           "last_line": plan["last_line"], "range_sha256": plan["range_sha256"]}],
           "fields": {"specific_changes": [{"kind": "FACT", "text": L(claim, claim), "evidence_refs": ["r1"]}]}, "change_coverage": []}
    assert COV.correspondence_flags(out, bundle) == []


def test_minor_reason_must_say_why():
    def out(ja, en):
        return {"change_coverage": [{"unit_ids": ["u1"], "disposition": "MINOR", "reason": L(ja, en)}]}
    assert COV.minor_reason_flags(out("マイナー", "minor"))[0]["code"] == "MINOR_REASON_WEAK"
    assert COV.minor_reason_flags(out("same text here ok", "same text here ok"))
    assert COV.minor_reason_flags(out("テストのみの変更でユーザーに影響しない", "Test-only change with no user-facing effect")) == []
    nm = {"change_coverage": [{"unit_ids": ["u1"], "disposition": "NOT_ANALYZED", "reason": L("x", "x")}]}
    assert COV.minor_reason_flags(nm) == []


def test_semantic_parity_warnings_aggregate_and_never_block():
    out = {"fields": {"specific_changes": [{"kind": "FACT", "text": L("3 件", "4 items")}]}}
    w = COV.semantic_parity_warnings(out)
    assert w and w[0]["code"] == "SEMANTIC_PARITY"
    assert COV.semantic_parity_warnings({"fields": {}}) == []


def test_coverage_report_lists_important_units_first(bundle):
    out = {"evidence": [], "references": [], "fields": {}, "change_coverage": []}
    rep = COV.coverage_report(out, bundle, cited=set())
    assert set(rep["review_first"]) == {"high_not_analyzed", "high_unmapped", "high_minor"}
    assert rep["review_first"]["high_unmapped"] == rep["high_priority"]["unmapped"]
