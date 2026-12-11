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
