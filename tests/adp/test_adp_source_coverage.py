"""Phase 1.1 WP2: eligibility classification, pinned observations and conflict resolution. Synthetic data only; no network."""
import pytest

from adp import schema
from adp import source_coverage as SC
from adp import source_proposal as SP
from adp.util import REPO_ROOT, read_json
from adp_helpers import KIRO_DEV_ENABLED

DIR = REPO_ROOT / "docs" / "design" / "phase-2-ready" / "source-coverage"
DOC = read_json(DIR / "assessment.json")
SRC = read_json(REPO_ROOT / "sources.json")
T = "https://example.invalid/terms"
SHA = "a" * 40


def _checks(state="OK", url=T, **over):
    c = {n: {"state": state, "terms_url": url, "note": "x"} for n in SC.CHECKS}
    c.update(over)
    return c


def test_classify_all_ok_is_eligible():
    assert SC.classify(_checks()) == (SC.ELIGIBLE, [])


def test_classify_priority_fail_over_unknown_over_condition():
    cond = {"license_and_scope": {"state": "CONDITION", "terms_url": T, "note": "x"}}
    unk = {"redistribution": {"state": "UNKNOWN", "terms_url": None, "note": "x"}}
    fail = {"storage": {"state": "FAIL", "terms_url": T, "note": "x"}}
    assert SC.classify(_checks(**cond))[0] == SC.CONDITIONAL
    assert SC.classify(_checks(**cond, **unk))[0] == SC.UNKNOWN
    assert SC.classify(_checks(**cond, **unk, **fail))[0] == SC.INELIGIBLE


def test_ok_without_cited_terms_page_is_unknown():
    cls, why = SC.classify(_checks(license_and_scope={"state": "OK", "terms_url": None, "note": "x"}))
    assert cls == SC.UNKNOWN and "without a cited terms page" in " ".join(why)


def test_missing_check_is_unknown():
    c = _checks()
    del c["rate_limit"]
    assert SC.classify(c)[0] == SC.UNKNOWN


def test_assessment_file_matches_schema_and_computed_classes():
    assert schema.validate(DOC, "source-coverage.schema.json") == []
    assert DOC["checks"] == list(SC.CHECKS)
    for a in DOC["assessments"]:
        assert set(a["checks"]) == set(SC.CHECKS)
        assert SC.classify(a["checks"]) == (a["classification"], a["open_reasons"])
        for c in a["checks"].values():
            if c["state"] in ("OK", "FAIL"):
                assert c["terms_url"]


def test_expected_classes_and_no_unconditional_license_transfer():
    cls = {a["source_kind"]: a["classification"] for a in DOC["assessments"]}
    assert cls["CHANGELOG"] == SC.ELIGIBLE
    assert cls["RELEASE_NOTES"] == SC.UNKNOWN  # the CHANGELOG license is not applied to Release bodies
    assert cls["README"] == SC.CONDITIONAL and cls["IMPLEMENTATION"] == SC.CONDITIONAL
    assert cls["ISSUE_PR"] == SC.INELIGIBLE and cls["OFFICIAL_DOCS"] == SC.INELIGIBLE
    rn = next(a for a in DOC["assessments"] if a["source_kind"] == "RELEASE_NOTES")
    assert rn["checks"]["license_and_scope"]["state"] == "UNKNOWN"


def test_finding_needs_name_sources():
    ids = " ".join(f["finding_id"] for f in DOC["finding_needs"])
    for f in ("B-001", "B-002", "JA-026", "JA-034"):
        assert f in ids
    b1 = next(f for f in DOC["finding_needs"] if f["finding_id"] == "B-001")
    assert {s["kind"] for s in b1["sources"]} >= {"RELEASE_NOTES", "CHANGELOG"}


def test_nothing_is_enabled():
    assert SP.enabled_source_ids(SRC) == sorted(["aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"] + list(KIRO_DEV_ENABLED))  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)
    prop = read_json(DIR / "registry-proposal.json")
    assert all(e["enabled"] is False for e in prop["entries"])
    assert {e["source_id"] for e in prop["entries"]} - {s["source_id"] for s in SRC["sources"]} == {"aidlc-readme-pinned", "aidlc-implementation-pinned"}


def test_usable_requires_enabled_and_conditions():
    a = lambda c: {"classification": c}
    assert not SC.usable(a(SC.ELIGIBLE))
    assert SC.usable(a(SC.ELIGIBLE), enabled=True)
    assert not SC.usable(a(SC.CONDITIONAL), enabled=True)
    assert SC.usable(a(SC.CONDITIONAL), enabled=True, conditions_satisfied=True)
    for c in (SC.UNKNOWN, SC.INELIGIBLE):
        assert not SC.usable(a(c), enabled=True, conditions_satisfied=True)


def test_observations_are_pinned_and_synthetic_is_not_evidence():
    r = SC.release_notes_observation({"tag_name": "v9.9.9", "body": "Synthetic body"}, "o/r", synthetic=True)
    assert r["location"] == "o/r/releases/tags/v9.9.9" and len(r["content_sha256"]) == 64 and not SC.is_evidence_grade(r)
    rd = SC.readme_observation("o/r", "README.md", SHA, "line1\nline2", version="v9.9.9")
    assert rd["commit"] == SHA and rd["line_count"] == 2 and SC.is_evidence_grade(rd)
    with pytest.raises(SC.SourceCoverageError):
        SC.readme_observation("o/r", "README.md", "main", "x")


def test_quote_limit_and_hash():
    o = SC.implementation_observation("o/r", "a.py", SHA, "x" * 500)
    q = SC.quote(o, 0, 200)
    assert len(q["quote"]) == 200 and q["commit"] == SHA and len(q["quote_sha256"]) == 64
    with pytest.raises(SC.SourceCoverageError):
        SC.quote(o, 0, 201)


def test_detect_change():
    a = SC.docs_observation("https://example.invalid/d", "one", synthetic=True)
    assert SC.detect_change(a, SC.docs_observation("https://example.invalid/d", "one", synthetic=True)) == "UNCHANGED"
    assert SC.detect_change(a, SC.docs_observation("https://example.invalid/d", "two", synthetic=True)) == "CHANGED"
    i = SC.issue_observation("o/r", 3, "pr", "t", "2026-01-01T00:00:00Z", synthetic=True)
    assert i["location"] == "o/r/pull/3"


def _s(kind, value, usable=True, version="v1"):
    return {"kind": kind, "value": value, "usable": usable, "location": kind + "-loc", "version": version}


def test_conflict_between_usable_sources_is_review_not_a_winner():
    for order in (("CHANGELOG", "README"), ("README", "CHANGELOG"), ("IMPLEMENTATION", "RELEASE_NOTES")):
        r = SC.resolve("aws", [_s(order[0], "AWS_SPECIFIC"), _s(order[1], "NOT_AWS_SPECIFIC")])
        assert r["status"] == SC.REVIEW and r["value"] is None


def test_unusable_source_is_ignored_and_cannot_create_conflict():
    r = SC.resolve("aws", [_s("CHANGELOG", "AWS_SPECIFIC"), _s("RELEASE_NOTES", "NOT_AWS_SPECIFIC", usable=False)])
    assert r["status"] == SC.RESOLVED and r["value"] == "AWS_SPECIFIC" and r["corroborated"] is False
    assert r["ignored"][0]["kind"] == "RELEASE_NOTES"


def test_negative_claim_needs_required_kinds_read():
    st = [_s("CHANGELOG", "NOT_AWS_SPECIFIC")]
    r = SC.resolve("aws", st, required_kinds=("CHANGELOG", "RELEASE_NOTES", "README"), negative=True)
    assert r["status"] == SC.UNKNOWN and "RELEASE_NOTES" in r["reason"]
    st += [_s("RELEASE_NOTES", SC.SILENT), _s("README", "NOT_AWS_SPECIFIC")]
    r = SC.resolve("aws", st, required_kinds=("CHANGELOG", "RELEASE_NOTES", "README"), negative=True)
    assert r["status"] == SC.RESOLVED and r["corroborated"] is True


def test_silence_and_no_sources_are_unknown():
    assert SC.resolve("t", [_s("README", SC.SILENT)])["status"] == SC.UNKNOWN
    assert SC.resolve("t", [])["status"] == SC.UNKNOWN
    assert SC.resolve("t", [_s("README", "X", usable=False)])["status"] == SC.UNKNOWN


def test_version_mismatch_is_review():
    r = SC.resolve("t", [_s("CHANGELOG", "X", version="v1"), _s("README", "X", version="v2")])
    assert r["status"] == SC.REVIEW and "different versions" in r["reason"]
