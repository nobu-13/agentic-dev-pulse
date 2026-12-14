"""FEAT-003 Track B (WP7.2 final hardening): revision candidate verification is part of the default run_dry pipeline.

`classify_revision` and `verify_reanalysis_record` are reached from run_dry (step 13, before the preview). A record that needs an
independent reanalysis cannot pass without a reanalysis record AND its artifact, the hash is recomputed from the artifact, and even a
fully hash bound record leaves the independence BLOCKED_NO_TRUST_ANCHOR (no approved trust anchor), so the run stops. Synthetic only."""
import json

import pytest

from adp import kiro_dryrun as DR
from adp import kiro_revision_compat as RC
from adp.util import canonical_json, sha256_text

from test_adp_wp72_github_e2e import DAY, NOW, gfx, no_network, ok, run, set_file_statements, tmp_path  # noqa: F401
from test_adp_wp72_review import C1, C2, st

CHANGED = "Release status: prerelease (product: ide; version: 1.1.0). Release status: stable (product: ide; version: 1.0.0)."


@pytest.fixture
def seen(monkeypatch):
    calls = {"classify": [], "verify": []}
    oc, ov = RC.classify_revision, RC.verify_reanalysis_record

    def classify(*a, **k):
        calls["classify"].append((a, k))
        return oc(*a, **k)

    def verify(*a, **k):
        calls["verify"].append((a, k))
        return ov(*a, **k)
    monkeypatch.setattr(DR.RC, "classify_revision", classify)
    monkeypatch.setattr(RC, "verify_reanalysis_record", verify)
    return calls


def candidate(tmp_path):
    """A first run, then a source change that changes evidence (EVIDENCE_CHANGED): returns (fixtures, out, refused run 2, run id)."""
    d, out, r1 = ok(tmp_path)
    set_file_statements(d, CHANGED)
    return d, out


def no_preview(out, res):
    """No preview of THIS run (the first run's preview of the previous revision stays and is not touched)."""
    from pathlib import Path
    assert res["preview"] is None and not (Path(out) / "preview" / res["run_id"]).exists()


def supply(d, rid, record, artifact):
    p = d / DR.REANALYSIS_DIR
    p.mkdir(exist_ok=True)
    (p / (rid + ".json")).write_text(json.dumps({"synthetic": True, "record": record, "artifact": artifact}), encoding="utf-8")


def pair_of(calls):
    (a, k) = calls["classify"][-1]
    return a[0], a[1]


def bound_artifact(prev, cur, **over):
    art = {"synthetic": True, "kind": "reanalysis", "record_id": cur["record_id"], "previous_revision_sha256": RC.revision_sha256(prev),
           "current_revision_sha256": RC.revision_sha256(cur), "analysis_input_sha256": cur["analysis_input_sha256"],
           "evidence_sha256": cur["evidence_sha256"], "prompt_contract_version": cur["prompt_generation"], "claims": ["independent"]}
    art.update(over)
    return art


def refused_pair(tmp_path, seen):
    d, out = candidate(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["stop"]["code"] == "REVISION_REANALYSIS_UNVERIFIED" and "REANALYSIS_RECORD_ABSENT" in r2["stop"]["detail"]
    prev, cur = pair_of(seen)
    return d, out, r2, prev, cur


def retry(d, out, n):
    return run(d, out, "run-%03d" % n, NOW + n * DAY)


# ------------------------------------------------------------------------------------------------ the pipeline reaches the verifier
def test_run_dry_calls_classify_revision_for_every_analysed_record(tmp_path, seen):
    d, out, r1 = ok(tmp_path)
    assert len(seen["classify"]) == len(r1["analysed"]) and r1["analysed"]
    assert all(a[0] is None for a, _ in seen["classify"])  # first analysis: previous is None, scenario NEW, nothing to reanalyse
    assert all(k.get("require_binding") is True for _, k in seen["classify"])


def test_a_candidate_that_needs_reanalysis_reaches_the_verifier_and_stops_without_a_preview(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    assert "EVIDENCE_CHANGED" in r2["stop"]["detail"] and r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 13
    no_preview(out, r2)


def test_the_verifier_is_called_with_the_supplied_record_and_artifact(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="synthetic-reviewer-1", verdict="CONFIRMED",
                                    reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    supply(d, cur["record_id"], rec, art)
    seen["verify"].clear()
    retry(d, out, 3)
    assert seen["verify"] and seen["verify"][-1][0][3] == art


# ------------------------------------------------------------------------------------------------------------------ rejections
def stop_of(res):
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 13
    return res["stop"]["code"], res["stop"]["detail"]


def test_a_record_without_the_artifact_is_refused(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    supply(d, cur["record_id"], rec, None)
    code, detail = stop_of(retry(d, out, 3))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "ARTIFACT_MISSING" in detail


def test_a_forged_64_hex_string_alone_is_refused(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256="f" * 64)
    supply(d, cur["record_id"], rec, None)
    assert stop_of(retry(d, out, 3))[0] == "REVISION_REANALYSIS_UNVERIFIED"
    supply(d, cur["record_id"], rec, bound_artifact(prev, cur))  # an artifact that does not hash to the forged value
    code, detail = stop_of(retry(d, out, 4))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "ARTIFACT_HASH_MISMATCH" in detail
    res5 = retry(d, out, 5)
    assert res5["outcome"] == "REFUSED"
    no_preview(out, res5)


def test_a_tampered_artifact_is_refused(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    supply(d, cur["record_id"], rec, dict(art, claims=["tampered"]))
    code, detail = stop_of(retry(d, out, 3))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "ARTIFACT_HASH_MISMATCH" in detail


def test_a_stale_artifact_of_another_revision_is_refused_even_with_a_matching_hash(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur, current_revision_sha256="1" * 64)  # made for another revision, then reused
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    supply(d, cur["record_id"], rec, art)
    code, detail = stop_of(retry(d, out, 3))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "ARTIFACT_STALE" in detail


def test_an_unbound_artifact_is_refused_by_the_pipeline(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = {"synthetic": True, "kind": "reanalysis", "claims": ["x"]}
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    supply(d, cur["record_id"], rec, art)
    code, detail = stop_of(retry(d, out, 3))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "ARTIFACT_UNBOUND" in detail


@pytest.mark.parametrize("field,value,code", [
    ("evidence_sha256", "b" * 64, "EVIDENCE_MISMATCH"),
    ("analysis_input_sha256", "c" * 64, "ANALYSIS_INPUT_MISMATCH"),
    ("prompt_contract_version", "g9", "PROMPT_CONTRACT_MISMATCH"),
    ("current_revision_sha256", "d" * 64, "STALE_CURRENT_REVISION"),
    ("previous_revision_sha256", "e" * 64, "STALE_PREVIOUS_REVISION"),
    ("record_id", "kiro-ide-x", "RECORD_ID_MISMATCH"),
])
def test_each_bound_field_mismatch_is_refused(tmp_path, seen, field, value, code):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    rec = dict(rec, **{field: value})
    rec["record_sha256"] = RC.reanalysis_record_sha256(rec)
    supply(d, cur["record_id"], rec, art)
    scode, detail = stop_of(retry(d, out, 3))
    assert scode == "REVISION_REANALYSIS_UNVERIFIED" and code in detail


def test_a_self_declared_independence_claim_is_refused(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    rec = dict(rec, reviewer={"identity": "r", "claim": "VERIFIED_INDEPENDENT"})
    rec["record_sha256"] = RC.reanalysis_record_sha256(rec)
    supply(d, cur["record_id"], rec, dict(art, independent_reanalysis=True))
    code, detail = stop_of(retry(d, out, 3))
    assert code == "REVISION_REANALYSIS_UNVERIFIED" and "REVIEWER_CLAIM_UNSUPPORTED" in detail


# ------------------------------------------------------------------------------------------- hash ok is still not independence
def test_a_fully_hash_bound_record_still_leaves_independence_blocked_and_stops(tmp_path, seen):
    d, out, r2, prev, cur = refused_pair(tmp_path, seen)
    art = bound_artifact(prev, cur)
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    assert RC.verify_reanalysis_record(rec, prev, cur, art, require_binding=True) == []
    supply(d, cur["record_id"], rec, art)
    res = retry(d, out, 3)
    assert stop_of(res) == ("REVISION_INDEPENDENCE_BLOCKED", "%s %s" % (cur["record_id"], RC.INDEPENDENCE_BLOCKED))
    no_preview(out, res)
    final = RC.classify_revision(prev, cur, rec, art, require_binding=True)
    assert final["independence"] == "HASH_BOUND_INDEPENDENCE_UNPROVEN" and final["independence_verified"] is False
    assert final["independence_blocker"] == "BLOCKED_NO_TRUST_ANCHOR" and final["awaiting_independent_reanalysis"] is True


# ------------------------------------------------------------------------------------------------ unit level of the verifier
def test_the_artifact_is_mandatory_in_the_verifier():
    prev, cur = st([C1], analysis_input_sha256="a" * 64), st([C1, C2], analysis_input_sha256="a" * 64, evidence_sha256="e2")
    art = {"x": 1}
    rec = RC.make_reanalysis_record(prev, cur, reviewer_identity="r", verdict="CONFIRMED", reanalysis_artifact_sha256=sha256_text(canonical_json(art)))
    assert RC.verify_reanalysis_record(rec, prev, cur) == ["ARTIFACT_MISSING"]
    assert RC.verify_reanalysis_record(rec, prev, cur, art) == []
    res = RC.classify_revision(prev, cur, rec)
    assert res["reanalysis_record"]["status"] == "REJECTED" and "ARTIFACT_MISSING" in res["reanalysis_record"]["codes"]


def test_unchanged_revision_needs_no_record_in_the_pipeline(tmp_path, seen):
    d, out, r1 = ok(tmp_path)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["analysed"] == []
