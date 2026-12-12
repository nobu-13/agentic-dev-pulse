"""Phase 1.1 WP3: the safety review script (offline, synthetic CHANGELOG). The real review needs the official CHANGELOG fetched by a person."""
import importlib.util
import json

from adp.util import REPO_ROOT

spec = importlib.util.spec_from_file_location("safety_review", REPO_ROOT / "scripts" / "phase1_1_safety_review.py")
SR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SR)

LINES = ["# Changelog", "", "## [2.9.9] - 2026-01-01", "intro", "* Changed default: Guard Policy is `off`.", "* Plain note.", "## [2.9.8]", "* Breaking old"]


def test_P_section_range_and_triggers():
    s, e = SR.section_range(LINES, "v2.9.9")
    assert (s, e) == (2, 6)
    assert [l for l in LINES[s:e] if SR.TRIGGERS.search(l)] == ["* Changed default: Guard Policy is `off`."]


def test_N_missing_section_returns_none():
    assert SR.section_range(LINES, "v9.9.9") is None


def test_B_last_section_runs_to_the_end():
    assert SR.section_range(LINES, "v2.9.8") == (6, len(LINES))


def test_R_audit_named_versions_are_all_in_the_review_and_have_changelog_evidence():
    names = {v for _k, v in SR.VERSIONS}
    for v in ("v2.1.6", "v2.2.0", "v2.7.0", "v2.8.1", "v2.11.0", "v2.11.1", "v2.11.2", "v2.11.3", "v2.11.4", "v2.11.5", "v2.12.0"):
        assert v in names
    for kind, v in SR.VERSIONS:
        rec = json.loads((REPO_ROOT / "data/site-data/updates" / ("aidlc-%s-%s.json" % (kind, v) + "")).read_text(encoding="utf-8"))["record"]
        assert any(e.get("path") == "CHANGELOG.md" and e.get("line_start") for e in rec["evidence_references"]), v
        assert rec["source_metadata"]["provenance"]["tag_commit_sha"]
