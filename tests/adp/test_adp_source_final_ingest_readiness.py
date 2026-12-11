"""Source eligibility final WP5: ingest readiness evidence (committed JSON) and the helpers of scripts/source_final_ingest_readiness.py.
Offline. The evidence was produced from the work tree outside git; these tests check what it says, not the work tree."""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
EVD = ROOT / "docs" / "evidence" / "phase-1" / "source-eligibility-final"
spec = importlib.util.spec_from_file_location("sfir", ROOT / "scripts" / "source_final_ingest_readiness.py")
S = importlib.util.module_from_spec(spec)
sys.modules["sfir"] = S
spec.loader.exec_module(S)
R = json.loads((EVD / "ingest-readiness" / "ingest-readiness.json").read_text(encoding="utf-8"))
PROPOSED = json.loads((EVD / "sources.proposed.json").read_text(encoding="utf-8"))


def test_synthetic_approval_makes_the_proposal_loadable_and_does_not_touch_the_files():
    before = (EVD / "sources.proposed.json").read_bytes()
    doc = S.approve_in_memory(PROPOSED)
    S.Registry(doc, S.parse_iso("2026-12-11T00:00:00Z"))
    assert (EVD / "sources.proposed.json").read_bytes() == before
    for s in PROPOSED["sources"]:
        assert s["enabled"] is False  # the proposal itself stays unapproved
    assert {s["enabled_by"] for s in doc["sources"] if s["enabled"]} == {"synthetic-human"}


def test_difference_classification():
    assert S.classify_path("/prepared_at") == "RUNTIME_METADATA"
    assert S.classify_path("/record_seed/source_references[0]/raw_sha256") == "API_PAGE_DEPENDENT"
    assert S.classify_path("/candidate/github_release_exists", tag_only=True) == "TOOL_VERSION_CHANGE"
    assert S.classify_path("/candidate/github_release_exists", tag_only=False) == "CONTENT"
    assert S.classify_path("/changelog_section/chunks[0]/lines[0]/text", tag_only=True) == "CONTENT"


def test_stored_budget_is_read_from_the_bundle_constraints():
    mk = lambda c: {"changelog_section": {"constraints": [c]}}  # noqa: E731
    assert S.stored_budget(mk("Input budget: %d chars per chunk, %d chars and %d chunks per bundle." % (8000, S.AG.MAX_INPUT_CHARS, S.AG.MAX_CHUNKS))) is None
    assert S.stored_budget(mk("Input budget: 8000 chars per chunk, 40000 chars and 12 chunks per bundle.")) == 40000


def test_stored_hashes_are_consistent_for_all_27_analyzed_versions():
    vs = R["versions"]
    assert len(vs) == 27
    for r in vs:
        a = r["A_bundle_hash"]
        assert a["equals_record"] and a["equals_dual_manifest"] and a["release_notes_body_used"] is False and a["supplements"] == 0 and a["pin_status"] == "PINNED"
        assert r["C_hashes"]["matches_closure_table"], r["version"]


def test_formal_registry_without_human_approval_blocks_every_candidate_and_approval_restores_review():
    s = R["summary"]
    assert s["current_registry_accepted_with_gate"] == {"PASS": 0, "REVIEW": 0, "BLOCK": 27}
    assert s["proposed_registry_gate"] == {"PASS": 0, "REVIEW": 0, "BLOCK": 27}
    assert s["approved_registry_gate"] == {"PASS": 0, "REVIEW": 27, "BLOCK": 0}
    assert s["approved_gate_matches_committed"] == 27 and s["approved_local_dry_run_true"] == 0
    assert R["synthetic_human_name"] == "synthetic-human"


def test_reingest_reproduces_the_record_with_the_original_clock_and_moves_only_retrieved_at_with_a_new_clock():
    s = R["summary"]
    assert s["approved_record_byte_equal_committed"] == 27
    assert s["new_clock_only_clock_fields_differ"] == 27 and s["new_clock_content_sha256_unchanged"] == 27 and s["new_clock_review_digest_changed"] == 27
    for r in R["versions"]:
        assert r["B_ingest"]["approved_new_clock"]["record_diff_paths"] == ["/retrieved_at"]


def test_bundle_rebuild_differences_are_explained_and_none_is_a_source_content_change():
    rb = R["rebuild"]
    assert len(rb) == 27
    for r in rb:
        assert r["blob_sha_equal"] and r["commit_sha_equal"] and r["changelog_chunks_equal"] and r["content_difference_count"] == 0
        assert set(r["differences"]) <= {"API_PAGE_DEPENDENT", "RUNTIME_METADATA", "TOOL_VERSION_CHANGE"}
    assert R["summary"]["rebuild"]["hash_identical"] == 0
    assert sorted(R["summary"]["rebuild"]["tool_version_change"]) == sorted(r["version"] for r in rb if r["differences"].get("TOOL_VERSION_CHANGE"))
    assert len(R["summary"]["rebuild"]["tool_version_change"]) == 10


def test_metadata_only_gate_needs_the_approval():
    mo = R["metadata_only"]
    assert len(mo) == 7
    for m in mo:
        assert m["contract_errors"] == [] and m["gate"]["approved"] == []
        assert m["gate"]["proposed"] == ["PUBLICATION_NOT_GRANTED", "SOURCE_NOT_ELIGIBLE"]
