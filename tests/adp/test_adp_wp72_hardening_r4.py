"""Final hardening (FEAT-005, Track G): tests that close the survivors of the first mutation run of harness r4 (synthetic, no network).

Each test names the mutation it kills. None of these tests replaces or loosens an existing test."""
import pytest

from adp import kiro_revision_compat as RC
from adp import kiro_run_state as RS
from adp.util import canonical_json, sha256_text

from test_adp_wp72_provenance import pair, rec
from test_adp_wp72_revision_wiring import CHANGED, candidate, seen  # noqa: F401
from test_adp_wp72_github_e2e import DAY, NOW, no_network, ok, run, set_file_statements, tmp_path  # noqa: F401


def record_for(artifact):
    prev, cur = pair()
    return prev, cur, rec(prev, cur, reanalysis_artifact_sha256=sha256_text(canonical_json(artifact)))


@pytest.mark.parametrize("artifact", [["not", "an", "object"], "text", 7])
def test_a_non_object_artifact_is_unbound_even_when_its_hash_matches(artifact):
    prev, cur, r = record_for(artifact)
    codes = RC.verify_reanalysis_record(r, prev, cur, artifact)
    assert "ARTIFACT_UNBOUND" in codes and "ARTIFACT_HASH_MISMATCH" not in codes


def test_an_artifact_that_cannot_be_hashed_is_a_hash_mismatch():
    prev, cur = pair()
    r = rec(prev, cur)
    codes = RC.verify_reanalysis_record(r, prev, cur, {"synthetic": True, "claims": {"a", "b"}})  # a set has no canonical JSON
    assert "ARTIFACT_HASH_MISMATCH" in codes


def test_a_recorded_preview_file_that_was_changed_on_disk_stops_a_no_update_run(tmp_path):
    d, out, r1 = ok(tmp_path)
    p = out / r1["preview"]
    p.write_bytes(p.read_bytes() + b" ")  # the view and the recorded hash are unchanged; the file on disk is not what was recorded
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "PREVIEW_CHANGED_WITHOUT_UPDATE" and r2["stop"]["step"] == 15


@pytest.mark.parametrize("drop", ["observed", "analysis"])
def test_a_changed_record_without_a_stored_previous_state_stops_at_step_13(tmp_path, drop):
    d, out = candidate(tmp_path)
    s = RS.load(out / "kiro-run")
    for rid in list(s["dryrun"][drop]):
        s["dryrun"][drop].pop(rid)
    RS.save(out / "kiro-run", s, NOW)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] != "COMPLETED" and r2["preview"] is None
    assert r2["stop"]["code"] == "REVISION_PREVIOUS_UNAVAILABLE" and r2["stop"]["step"] == 13
