"""The committed Quality Gate results of the 27 backfill candidates can be reproduced offline by scripts/backfill_gate_rerun.py."""
import importlib.util
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
_spec = importlib.util.spec_from_file_location("backfill_gate_rerun", os.path.join(ROOT, "scripts", "backfill_gate_rerun.py"))
GR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(GR)


def test_covers_the_27_analyzed_candidates():
    names = [v for v, _, _ in GR.candidates()]
    assert len(names) == 27 and len(set(names)) == 27 and "v2.12.0" in names


def test_rerun_matches_committed_verdicts_and_reason_codes():
    rows = GR.run_all()
    assert len(rows) == 27
    bad = {v: r for v, r in rows.items() if not r["match"]}
    assert not bad
    assert all(r["committed_verdict"] == "REVIEW" for r in rows.values())


def test_registry_difference_is_only_source_disabled_permission_checks():
    for r in GR.run_all().values():
        assert set(r["source_disabled_checks"]) <= {"permission.collect", "permission.process", "permission.publish"}


def test_compare_flags_a_changed_reason_code():
    committed = {"verdict": "REVIEW", "reason_codes": ["review.unknowns"]}
    fresh = {"verdict": "REVIEW", "reason_codes": ["review.unknowns", "quality.x"],
             "checks": [{"id": "review.unknowns", "result": "FAILED", "severity": "REVIEW", "detail": ""},
                        {"id": "quality.x", "result": "FAILED", "severity": "REVIEW", "detail": ""}]}
    assert GR.compare(committed, fresh)["match"] is False


def test_in_memory_local_enable_explains_the_difference_and_changes_nothing_on_disk():
    """The original runs used an in-memory enable. With it the re-run matches exactly and no SOURCE_DISABLED remains.
    With the formal registry (every source enabled false) the raw verdict of every record is BLOCK (permission.collect)."""
    from adp.util import read_json
    before = open(os.path.join(ROOT, "sources.json"), "rb").read()
    local = GR.run_all(local_enable=True)
    assert all(r["match"] and not r["source_disabled_checks"] for r in local.values())
    formal = GR.run_all()
    assert all(r["rerun_verdict_raw"] == "BLOCK" and r["source_disabled_checks"] == ["permission.collect"] for r in formal.values())
    assert open(os.path.join(ROOT, "sources.json"), "rb").read() == before
    assert not any(s["enabled"] for s in read_json(os.path.join(ROOT, "sources.json"))["sources"] if s["package_id"] == "aidlc")


def test_formal_registry_grants_are_agent_proposed_and_unverified():
    """Nothing in the repository registry is human-verified or enabled; this is the state the human decisions start from."""
    from adp.util import read_json
    reg = read_json(os.path.join(ROOT, "sources.json"))
    for s in reg["sources"]:
        if s["package_id"] == "aidlc" and s["source_id"] in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta"):
            assert s["enabled"] is False and s["verified_by"] is None and s["enabled_by"] is None
            assert "Not verified by a human" in s["publication_permission"]["evidence"]
