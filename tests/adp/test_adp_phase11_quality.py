"""Phase 1.1 WP8: deterministic quality checks added next to (not inside) CONTENT_RULES. P/N/B/R.
These checks are keyword and structure checks. A clean result does not show semantic accuracy."""
import copy
import json

import pytest

from adp import quality as Q
from adp.util import REPO_ROOT

APPROVED = {"aidlc-git-files", "aidlc-tags", "aidlc-release-meta"}


def _rec(rid="aidlc-release-v2.11.4"):
    return json.loads((REPO_ROOT / "data/site-data/updates" / (rid + ".json")).read_text(encoding="utf-8"))["record"]


def _codes(findings):
    return sorted({f["code"] for f in findings})


def _min(**kw):
    rec = {"claims": [{"claim_id": "c1", "kind": "FACT", "text": {"en": "The tool now reads the file.", "ja": "ツールはファイルを読む。"}, "evidence_refs": ["e1"]}],
           "evidence_references": [{"ref_id": "e1", "source_id": "aidlc-git-files", "path": "CHANGELOG.md", "excerpt": "x", "line_start": 1, "line_end": 1}],
           "summary": {"en": "Summary text here.", "ja": "要約。"}, "source_metadata": {"analysis": {"quick_summary": []}}}
    rec.update(kw)
    return rec


def test_P_clean_minimal_record_has_no_phase11_findings():
    assert Q.phase11_findings(_min(), APPROVED) == []


def test_P_rule_table_is_separate_from_the_pinned_content_rules():
    assert not set(Q.PHASE11_RULES) & set(Q.CONTENT_RULES)


# --- missing language field / unintended fallback
def test_N_missing_ja_and_empty_en_are_blocked():
    r = _min()
    r["claims"][0]["text"] = {"en": "The tool now reads the file."}
    assert "MISSING_LANGUAGE_FIELD" in _codes(Q.language_field_findings(r))
    r["claims"][0]["text"] = {"en": " ", "ja": "あ"}
    assert "MISSING_LANGUAGE_FIELD" in _codes(Q.language_field_findings(r))


def test_N_english_in_ja_is_unintended_fallback():
    r = _min()
    r["claims"][0]["text"]["ja"] = "The tool now reads the file."
    assert "UNINTENDED_LANGUAGE_FALLBACK" in _codes(Q.language_field_findings(r))
    r["claims"][0]["text"]["ja"] = "This is a separate English sentence only."
    assert "UNINTENDED_LANGUAGE_FALLBACK" in _codes(Q.language_field_findings(r))


def test_B_short_identical_token_is_not_a_fallback():
    r = _min()
    r["claims"][0]["text"] = {"en": "v2.11.4", "ja": "v2.11.4"}
    assert Q.language_field_findings(r) == []


def test_R_basis_without_ja_is_flagged_and_with_basis_i18n_is_clean():
    r = _min()
    r["claims"][0]["basis"] = "The changelog gives no concrete scenario, so this is a suggestion."
    assert "MISSING_LANGUAGE_FIELD" in _codes(Q.language_field_findings(r))
    r["claims"][0]["basis_i18n"] = {"en": r["claims"][0]["basis"], "ja": "変更履歴には具体的な場面の記載がないため、これは提案です。"}
    assert Q.language_field_findings(r) == []


def test_R_audit_defect_95_english_only_basis_strings_are_all_detected():
    n = 0
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))["record"]
        n += sum(1 for p in Q.language_field_findings(rec) if p["code"] == "MISSING_LANGUAGE_FIELD" and "basis_i18n" in p["detail"])
    assert n == sum(1 for f in (REPO_ROOT / "data/site-data/updates").glob("*.json")
                    for c in json.loads(f.read_text(encoding="utf-8"))["record"].get("claims") or [] if (c.get("basis") or "").strip())


# --- classification
def test_N_invalid_classification_values():
    r = _min()
    r["claims"][0]["classification"] = "MAYBE"
    r["claims"][0]["aws_impact_class"] = "DIRECT"
    assert len([f for f in Q.classification_findings(r) if f["code"] == "INVALID_CLASSIFICATION"]) == 2


def test_B_direct_must_be_fact_and_contextual_must_be_inference():
    r = _min()
    r["claims"][0].update(classification="DIRECT_IMPACT", kind="INFERENCE")
    assert "INVALID_CLASSIFICATION" in _codes(Q.classification_findings(r))
    r["claims"][0].update(classification="CONTEXTUAL_IMPACT", kind="FACT")
    assert "INVALID_CLASSIFICATION" in _codes(Q.classification_findings(r))
    r["claims"][0].update(classification="CONTEXTUAL_IMPACT", kind="INFERENCE")
    assert "INVALID_CLASSIFICATION" not in _codes(Q.classification_findings(r))


@pytest.mark.parametrize("rid", ["aidlc-release-v0.1.7", "aidlc-release-v0.1.8", "aidlc-release-v2.11.4"])
def test_R_audit_aws_direct_badge_contradictions_are_review_findings(rid):
    f = [x for x in Q.classification_findings(_rec(rid)) if x["code"] == "AWS_IMPACT_CLASS_MISMATCH"]
    assert f and f[0]["severity"] == Q.REVIEW


# --- summary reference
def test_N_summary_cites_missing_claim_or_none():
    r = _min()
    r["source_metadata"]["analysis"]["quick_summary"] = [{"kind": "FACT", "claim_ids": ["zz"]}, {"kind": "FACT", "claim_ids": []}]
    assert len(Q.summary_reference_findings(r)) == 2


def test_B_summary_kind_must_match_cited_claim():
    r = _min()
    r["source_metadata"]["analysis"]["quick_summary"] = [{"kind": "INFERENCE", "claim_ids": ["c1"]}]
    assert "SUMMARY_REFERENCE_MISMATCH" in _codes(Q.summary_reference_findings(r))
    r["source_metadata"]["analysis"]["quick_summary"] = [{"kind": "FACT", "claim_ids": ["c1"]}]
    assert Q.summary_reference_findings(r) == []


def test_P_approved_records_have_no_summary_reference_mismatch():
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        assert Q.summary_reference_findings(json.loads(f.read_text(encoding="utf-8"))["record"]) == [], f.name


# --- source use
def test_N_unapproved_source_and_scope_violation():
    r = _min()
    r["evidence_references"][0]["source_id"] = "aidlc-release-notes"
    r["source_references"] = [{"source_id": "aidlc-pages"}]
    f = Q.source_use_findings(r, APPROVED)
    assert [x["code"] for x in f] == ["UNAPPROVED_SOURCE_USE", "UNAPPROVED_SOURCE_USE"]
    r = _min()
    r["evidence_references"][0]["path"] = "core/secret.ts"
    assert _codes(Q.source_use_findings(r, APPROVED, lambda p: p.startswith("docs/") or p == "CHANGELOG.md")) == ["SOURCE_SCOPE_VIOLATION"]


def test_B_source_checks_run_only_when_the_approved_set_is_given():
    r = _min()
    r["evidence_references"][0]["source_id"] = "aidlc-release-notes"
    assert Q.phase11_findings(r) == [] or "UNAPPROVED_SOURCE_USE" not in _codes(Q.phase11_findings(r))
    assert "UNAPPROVED_SOURCE_USE" in _codes(Q.phase11_findings(r, APPROVED))


def test_R_approved_records_use_only_approved_sources():
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))["record"]
        assert Q.source_use_findings(rec, APPROVED) == [], f.name


# --- evidence mutation
def test_P_adding_evidence_is_allowed_and_identical_passes():
    base = _rec()
    new = copy.deepcopy(base)
    new["evidence_references"].append({"ref_id": "zz", "path": "README.md"})
    assert Q.evidence_mutation_findings(base, new) == []


def test_N_changed_or_removed_approved_evidence_is_blocked():
    base = _rec()
    new = copy.deepcopy(base)
    new["evidence_references"][0]["excerpt"] = "changed"
    del new["evidence_references"][1]
    f = Q.evidence_mutation_findings(base, new)
    assert [x["code"] for x in f] == ["EVIDENCE_MUTATED", "EVIDENCE_MUTATED"]


def test_B_unlisted_field_change_is_not_a_mutation():
    base = _rec()
    new = copy.deepcopy(base)
    new["evidence_references"][0]["aws_terms"] = ["X"]
    assert Q.evidence_mutation_findings(base, new) == []


# --- existing deterministic checks stay (command / number / exit code parity, evidence refs)
def test_R_existing_parity_and_ref_checks_still_catch_swaps_and_bad_refs():
    r = _min()
    r["claims"][0]["text"] = {"en": "Run `aidlc --doctor` and expect exit code 2.", "ja": "`aidlc --status` を実行する。終了コードは 3。"}
    r["claims"][0]["evidence_refs"] = ["nope"]
    codes = _codes(Q.content_findings(r))
    assert "ENJA_CODE_TOKEN_SWAP" in codes and "EVIDENCE_REF_INVALID" in codes


def test_report_mode_runs_phase11_findings_over_all_candidates_without_blocking():
    """Review r7 issue 1: PHASE11_RULES are not wired into the Publication Gate (human decision). This is a report-only check that runs them
    over every unregistered candidate. It never changes a verdict: findings are collected and counted, and only a crash fails the test."""
    import glob
    import json
    import os
    from adp.util import REPO_ROOT
    pat = os.path.join(str(REPO_ROOT), "docs/evidence/phase-1.1/content-quality-hardening/candidates/*/record.candidate.json")
    files = sorted(glob.glob(pat))
    assert len(files) == 34
    total = {"BLOCK": 0, "REVIEW": 0}
    for f in files:
        with open(f, encoding="utf-8") as fh:
            rec = json.load(fh)
        for x in Q.phase11_findings(rec):
            assert x["code"] in Q.PHASE11_RULES
            total[x["severity"]] = total.get(x["severity"], 0) + 1
    assert set(total) <= {"BLOCK", "REVIEW"}
