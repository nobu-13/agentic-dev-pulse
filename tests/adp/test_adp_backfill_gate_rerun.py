"""The committed Quality Gate results of the 27 backfill candidates can be reproduced offline by scripts/backfill_gate_rerun.py."""
import importlib.util
import os
from adp_helpers import KIRO_DEV_ENABLED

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
    Since the formal activation of 2026-12-11 the formal registry enables the three AI-DLC sources, so it gives the same result without any override
    (before it, every record was BLOCK on permission.collect). The verdict stays REVIEW: nothing is HUMAN_APPROVED."""
    from adp.util import read_json
    before = open(os.path.join(ROOT, "sources.json"), "rb").read()
    local = GR.run_all(local_enable=True)
    assert all(r["match"] and not r["source_disabled_checks"] for r in local.values())
    formal = GR.run_all()
    assert all(r["match"] and not r["source_disabled_checks"] and r["rerun_verdict_raw"] == "REVIEW" for r in formal.values())
    assert open(os.path.join(ROOT, "sources.json"), "rb").read() == before
    on = {s["source_id"] for s in read_json(os.path.join(ROOT, "sources.json"))["sources"] if s["enabled"]}
    assert on == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)


def test_formal_registry_grants_record_the_chat_approval_and_no_github_verified_identity():
    """The three sources are enabled on a chat approval of the project lead (2026-12-11). No person is named and nothing claims written permission."""
    from adp.util import read_json
    reg = read_json(os.path.join(ROOT, "sources.json"))
    for s in reg["sources"]:
        if s["package_id"] == "aidlc" and s["source_id"] in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta"):
            assert s["enabled"] is True and s["verified_by"].startswith("ROLE:") and s["enabled_by"].startswith("ROLE:")
            assert "WRITTEN_PERMISSION" not in str(s["automation_permission"]["basis"] + s["processing_permission"]["basis"] + s["publication_permission"]["basis"])
            assert "No individual permission was requested from or received from GitHub or AWS" in s["publication_permission"]["evidence"]
            assert "not a GitHub-verified" in s["publication_permission"]["evidence"]