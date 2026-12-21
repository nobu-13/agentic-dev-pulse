"""Phase 1.1 WP8: deterministic quality checks added next to (not inside) CONTENT_RULES. P/N/B/R.
These checks are keyword and structure checks. A clean result does not show semantic accuracy."""
import copy
import json

import pytest

from adp import quality as Q
from adp.util import REPO_ROOT
from adp_helpers import registered_era_details, registered_era_record

APPROVED = {"aidlc-git-files", "aidlc-tags", "aidlc-release-meta"}


# Since the final publication closure (FEAT-004) the analyzed items are merge-gated content updates; the R_ audits of the approved
# records describe the registered approved revisions (adp_helpers.registered_era_record).
def _rec(rid="aidlc-release-v2.11.4"):
    return registered_era_record(rid)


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
    era = registered_era_details()
    for _, d in era:
        n += sum(1 for p in Q.language_field_findings(d["record"]) if p["code"] == "MISSING_LANGUAGE_FIELD" and "basis_i18n" in p["detail"])
    assert n == sum(1 for _, d in era for c in d["record"].get("claims") or [] if (c.get("basis") or "").strip())
    # the merge-gated content updates fixed it: no English-only basis is left
    assert not [p for f in (REPO_ROOT / "data/site-data/updates").glob("*.json")
                for p in Q.language_field_findings(json.loads(f.read_text(encoding="utf-8"))["record"]) if p["code"] == "MISSING_LANGUAGE_FIELD"]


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
    for name, d in registered_era_details():
        assert Q.source_use_findings(d["record"], APPROVED) == [], name
    # the content updates also cite README at a pinned commit (aidlc-pinned-files, GRANTED in sources.json on 2026-12-14)
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        rec = json.loads(f.read_text(encoding="utf-8"))["record"]
        approved = APPROVED | {"aidlc-pinned-files"} if rec.get("package") == "aidlc" else Q.package_approved_source_ids(rec.get("package"))
        assert Q.source_use_findings(rec, approved) == [], f.name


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
    """Report over the candidates. Enforcement is in the Publication Gate (adp.publish_check, publication-contract/2, tests in
    test_adp_phase11_gate_contract.py); this test only reports. The Quality Gate (adp.gate, adp-gate/2) is unchanged on purpose.
    It asserts that the reporter ran over every candidate listed in the article revision manifest (the count is read from the manifest, not
    hard-coded), that each candidate yielded a result, and that the findings were written to a deterministic evidence file. Finding counts
    are recorded, never asserted, so a finding cannot fail the test and the verdict of any record is not changed."""
    import json
    import os
    from adp.util import REPO_ROOT
    ev = os.path.join(str(REPO_ROOT), "docs/evidence/phase-1.1/content-quality-hardening")
    with open(os.path.join(ev, "article-revision-manifest.json"), encoding="utf-8") as fh:
        manifest = json.load(fh)
    expected = [os.path.join(str(REPO_ROOT), a["candidate_record"]) for a in manifest["articles"]]
    assert len(expected) == manifest["article_count"] > 0
    per_candidate = {}
    total = {"BLOCK": 0, "REVIEW": 0}
    for a, f in zip(manifest["articles"], expected):
        with open(f, encoding="utf-8") as fh:
            rec = json.load(fh)
        rows = []
        for x in Q.phase11_findings(rec):
            assert x["code"] in Q.PHASE11_RULES
            assert x["severity"] in total
            total[x["severity"]] += 1
            rows.append({"code": x["code"], "severity": x["severity"]})
        per_candidate[a["update_id"]] = sorted(rows, key=lambda r: (r["code"], r["severity"]))
    assert len(per_candidate) == manifest["article_count"]
    report = {
        "mode": "report-only",
        "enforced_by_gate": False,  # adp.gate (Quality Gate, adp-gate/2) does not run PHASE11_RULES
        "enforced_by_publication_gate": "adp-publication-contract/2",
        "candidates_checked": len(per_candidate),
        "manifest_article_count": manifest["article_count"],
        "totals": total,
        "findings": per_candidate,
    }
    out = os.path.join(ev, "phase11-report-only-findings.json")
    text = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if os.path.exists(out):
        # Registered Evidence is append-only: compare, never overwrite (Phase 1.1 evidence ledger).
        with open(out, encoding="utf-8") as fh:
            assert fh.read() == text
    else:
        with open(out, "x", encoding="utf-8") as fh:
            fh.write(text)
    with open(out, encoding="utf-8") as fh:
        assert json.load(fh)["candidates_checked"] == manifest["article_count"]


# --- registry-driven approved set per package (Collection-first, no formal-permission condition)
def test_P_kiro_approved_set_is_registry_driven():
    ids = Q.package_approved_source_ids("kiro")
    assert {"kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md"} <= ids
    assert not ids & {"aidlc-git-files", "aidlc-tags"}


def test_N_kiro_disabled_unknown_and_foreign_sources_stay_unapproved():
    ids = Q.package_approved_source_ids("kiro")
    assert "kiro-docs" not in ids and "kiro-changelog-page" not in ids  # registered but disabled
    for sid in ("kiro-not-registered", "aidlc-git-files"):  # unregistered / another package's source
        r = _min()
        r["evidence_references"][0]["source_id"] = sid
        assert _codes(Q.source_use_findings(r, ids)) == ["UNAPPROVED_SOURCE_USE"]


def test_B_unknown_package_has_an_empty_approved_set():
    assert Q.package_approved_source_ids("no-such-package") == set()
