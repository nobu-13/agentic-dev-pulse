"""FEAT-004 Track D: verifiable reanalysis records instead of a self-asserted independent_reanalysis boolean (synthetic only).

These tests check hash binding and contractual refusal. They do not show that an independent semantic reanalysis happened: no model runs
and the reviewer identity is a self-reported string."""
import json
import subprocess
from pathlib import Path

import pytest

from adp import kiro_revision_compat as RC
from adp.util import canonical_json, sha256_text

from test_adp_wp72_review import C1, C2, st

ROOT = Path(__file__).resolve().parents[2]
PHASE11 = "cdfc918f0719ef72d7c42dd640553851d1e73ab5"
INPUT = "a" * 64
ARTIFACT = {"synthetic": True, "kind": "reanalysis", "claims": [C1, C2]}
ART_SHA = sha256_text(canonical_json(ARTIFACT))


def pair(**cur):
    prev = st([C1], analysis_input_sha256=INPUT)
    cur = st([C1, C2], **dict({"analysis_input_sha256": INPUT, "evidence_sha256": "e2"}, **cur))
    return prev, cur


def rec(prev, cur, **kw):
    args = dict(reviewer_identity="synthetic-reviewer-1", verdict="CONFIRMED", reanalysis_artifact_sha256=ART_SHA)
    args.update(kw)
    return RC.make_reanalysis_record(prev, cur, **args)


def reseal(r, **over):
    r = dict(r, **over)
    r["record_sha256"] = RC.reanalysis_record_sha256(r)
    return r


# ------------------------------------------------------------------------------------------------------- self assertion
def test_the_boolean_alone_never_yields_independence():
    prev, cur = pair(independent_reanalysis=True)
    r = RC.classify_revision(prev, cur)
    assert r["awaiting_independent_reanalysis"] is True and r["independence"] == "NOT_PROVEN"
    assert r["independence_verified"] is False and r["independence_blocker"] == "BLOCKED_NO_TRUST_ANCHOR"
    assert r["self_asserted_flag"] == {"value": True, "effect": "IGNORED"} and r["reanalysis_record"]["status"] == "ABSENT"


def test_flipping_the_boolean_does_not_change_the_revision_hash():
    prev, cur = pair()
    assert RC.revision_sha256(cur) == RC.revision_sha256(dict(cur, independent_reanalysis=True))
    r = rec(prev, cur)
    assert RC.verify_reanalysis_record(r, prev, dict(cur, independent_reanalysis=True), ARTIFACT) == []


# --------------------------------------------------------------------------------------------------------- valid record
def test_a_bound_record_is_hash_bound_but_independence_stays_blocked():
    prev, cur = pair()
    r = rec(prev, cur)
    assert RC.verify_reanalysis_record(r, prev, cur, ARTIFACT) == []
    res = RC.classify_revision(prev, cur, r, ARTIFACT)
    assert res["reanalysis_record"] == {"status": "HASH_BOUND", "codes": []}
    assert res["independence"] == "HASH_BOUND_INDEPENDENCE_UNPROVEN" and res["independence_verified"] is False
    assert res["awaiting_independent_reanalysis"] is True and res["independence_blocker"] == "BLOCKED_NO_TRUST_ANCHOR"
    assert res["approval"] is None and res["state"] == "CANDIDATE_UNAPPROVED"


@pytest.mark.parametrize("verdict", ["CHANGES_REQUESTED", "REJECTED"])
def test_a_bound_record_with_a_negative_verdict_is_not_confirmed(verdict):
    prev, cur = pair()
    res = RC.classify_revision(prev, cur, rec(prev, cur, verdict=verdict), ARTIFACT)
    assert res["reanalysis_record"]["status"] == "HASH_BOUND_NOT_CONFIRMED" and res["independence"] == "NOT_PROVEN"


def test_a_first_analysis_record_binds_the_zero_previous_hash():
    cur = st([C1], origin="HAND_EDIT", analysis_input_sha256=INPUT)
    r = rec(None, cur)
    assert r["previous_revision_sha256"] == RC.NO_PREVIOUS
    assert RC.verify_reanalysis_record(r, None, cur, ARTIFACT) == ["HAND_EDIT_NOT_REANALYSIS"]


def test_a_record_for_an_unchanged_revision_is_not_required():
    s = st([C1], analysis_input_sha256=INPUT)
    res = RC.classify_revision(s, s, rec(s, s))
    assert res["reanalysis_record"] == {"status": "REJECTED", "codes": ["REANALYSIS_NOT_REQUIRED"]}
    assert res["independence"] == "NOT_APPLICABLE"


# ------------------------------------------------------------------------------------------------------------ rejection
def test_a_record_for_another_record_id_is_rejected():
    prev, cur = pair()
    other_prev, other_cur = dict(prev, record_id="kiro-ide-other"), dict(cur, record_id="kiro-ide-other")
    codes = RC.verify_reanalysis_record(rec(other_prev, other_cur), prev, cur)
    assert {"RECORD_ID_MISMATCH", "STALE_PREVIOUS_REVISION", "STALE_CURRENT_REVISION"} <= set(codes)
    res = RC.classify_revision(prev, cur, rec(other_prev, other_cur))
    assert res["reanalysis_record"]["status"] == "REJECTED" and res["independence"] == "NOT_PROVEN"


def test_a_previous_state_of_another_record_id_is_rejected_even_when_hash_bound():
    prev, cur = pair()
    foreign_prev = dict(prev, record_id="kiro-ide-other")
    r = rec(foreign_prev, cur)  # the record binds the foreign previous by its real hash, so only the id comparison can refuse it
    assert RC.verify_reanalysis_record(r, foreign_prev, cur, ARTIFACT) == ["PREVIOUS_RECORD_ID_MISMATCH"]
    assert RC.verify_reanalysis_record(rec(prev, cur), prev, cur, ARTIFACT) == []


def test_an_old_revision_record_cannot_be_reused():
    prev, cur = pair()
    old = rec(prev, cur)
    newer = st([C1, C2, dict(C1, id="c3")], analysis_input_sha256=INPUT, evidence_sha256="e2")
    codes = RC.verify_reanalysis_record(old, cur, newer)
    assert "STALE_PREVIOUS_REVISION" in codes and "STALE_CURRENT_REVISION" in codes
    # a newer previous with the old current is refused too
    assert "STALE_PREVIOUS_REVISION" in RC.verify_reanalysis_record(old, newer, cur)


@pytest.mark.parametrize("field,value,code", [
    ("evidence_sha256", "b" * 64, "EVIDENCE_MISMATCH"),
    ("analysis_input_sha256", "c" * 64, "ANALYSIS_INPUT_MISMATCH"),
    ("prompt_contract_version", "g9", "PROMPT_CONTRACT_MISMATCH"),
    ("current_revision_sha256", "d" * 64, "STALE_CURRENT_REVISION"),
    ("previous_revision_sha256", "e" * 64, "STALE_PREVIOUS_REVISION"),
    ("record_id", "kiro-ide-x", "RECORD_ID_MISMATCH"),
])
def test_each_bound_field_is_checked(field, value, code):
    prev, cur = pair()
    assert code in RC.verify_reanalysis_record(reseal(rec(prev, cur), **{field: value}), prev, cur)


def test_an_edited_record_without_a_new_seal_is_rejected():
    prev, cur = pair()
    r = dict(rec(prev, cur), verdict="REJECTED")
    assert "RECORD_HASH_MISMATCH" in RC.verify_reanalysis_record(r, prev, cur)


def test_the_artifact_must_match_and_be_distinct():
    prev, cur = pair()
    assert RC.verify_reanalysis_record(rec(prev, cur), prev, cur, {"other": 1}) == ["ARTIFACT_HASH_MISMATCH"]
    same = rec(prev, cur, reanalysis_artifact_sha256=RC.revision_sha256(cur))
    assert "ARTIFACT_NOT_DISTINCT" in RC.verify_reanalysis_record(same, prev, cur)
    same_prev = rec(prev, cur, reanalysis_artifact_sha256=RC.revision_sha256(prev))
    assert "ARTIFACT_NOT_DISTINCT" in RC.verify_reanalysis_record(same_prev, prev, cur)


def test_an_unbound_analysis_input_is_rejected():
    prev, cur = st([C1]), st([C1, C2])
    r = rec(prev, cur, analysis_input_sha256=INPUT)
    assert RC.verify_reanalysis_record(r, prev, cur, ARTIFACT) == ["ANALYSIS_INPUT_UNBOUND"]


def test_a_hand_edit_is_never_a_reanalysis():
    prev, cur = pair(origin="HAND_EDIT")
    assert "HAND_EDIT_NOT_REANALYSIS" in RC.verify_reanalysis_record(rec(prev, cur), prev, cur)


@pytest.mark.parametrize("reviewer,code", [
    ({"identity": "synthetic-reviewer-1", "claim": "VERIFIED_INDEPENDENT"}, "REVIEWER_CLAIM_UNSUPPORTED"),
    ({"identity": "synthetic-reviewer-1", "claim": "TRUST_ANCHORED"}, "REVIEWER_CLAIM_UNSUPPORTED"),
    ({"identity": "", "claim": "SELF_REPORTED"}, "REVIEWER_MALFORMED"),
    ("synthetic-reviewer-1", "REVIEWER_MALFORMED"),
    ({"identity": "x", "claim": "SELF_REPORTED", "independent": True}, "REVIEWER_MALFORMED"),
])
def test_a_reviewer_name_or_claim_is_not_proof(reviewer, code):
    prev, cur = pair()
    assert code in RC.verify_reanalysis_record(reseal(rec(prev, cur), reviewer=reviewer), prev, cur)


@pytest.mark.parametrize("mutate", [
    lambda r: dict(r, schema_version="adp-revision/1"),
    lambda r: dict(r, synthetic=False),
    lambda r: dict(r, independent=True),
    lambda r: {k: v for k, v in r.items() if k != "evidence_sha256"},
    lambda r: dict(r, analysis_input_sha256="not-a-hash"),
    lambda r: "not a record",
])
def test_malformed_records_are_rejected(mutate):
    prev, cur = pair()
    assert "RECORD_MALFORMED" in RC.verify_reanalysis_record(mutate(rec(prev, cur)), prev, cur)


def test_an_invalid_verdict_is_rejected():
    prev, cur = pair()
    assert "VERDICT_INVALID" in RC.verify_reanalysis_record(reseal(rec(prev, cur), verdict="APPROVED"), prev, cur)


def test_a_malformed_analysis_input_in_the_state_is_refused():
    with pytest.raises(RC.CompatError) as e:
        RC.classify_revision(None, st([C1], analysis_input_sha256="xyz"))
    assert e.value.code == "INPUT_MALFORMED"


# ---------------------------------------------------------------------------------------------- Phase 1.1 adp-revision/1
SYNTH_PHASE11 = {"schema": "adp-revision/1", "update_id": "syn-1", "parent_record_sha256": "1" * 64, "revision_hash": "2" * 64,
                 "input": {"input_sha256": "3" * 64, "input_manifest_sha256": None}, "prompt_contract": {"generation": "g"},
                 "artifact_sha256": "4" * 64, "approval_state": "CANDIDATE_UNAPPROVED",
                 "independent_verification": {"state": "VERIFIED", "by": "someone", "verified_artifact_sha256": "4" * 64}}


def test_phase11_shape_maps_onto_the_record_fields_and_is_not_ingested():
    r = RC.phase11_compat(SYNTH_PHASE11)
    assert r["ingested"] is False and all(r["mapped"].values()) and r["unmapped"] == ["evidence_sha256"] and r["null_fields"] == []
    assert r["independence"] == "HASH_BOUND_INDEPENDENCE_UNPROVEN" and r["independence_verified"] is False
    with pytest.raises(RC.CompatError) as e:
        RC.classify_revision(None, SYNTH_PHASE11)
    assert e.value.code == "PHASE11_CANDIDATE_NOT_INGESTED"
    prev, cur = pair()
    assert "RECORD_MALFORMED" in RC.verify_reanalysis_record(SYNTH_PHASE11, prev, cur)
    with pytest.raises(RC.CompatError):
        RC.phase11_compat({"schema": "other"})


def _git_show(path):
    r = subprocess.run(["git", "show", "%s:%s" % (PHASE11, path)], cwd=str(ROOT), capture_output=True)
    return r.stdout if r.returncode == 0 else None


def test_phase11_revision_documents_at_cdfc918_are_compatible_read_only():
    listing = subprocess.run(["git", "ls-tree", "-r", "--name-only", PHASE11, "docs/ops/phase-1.1-revision-candidates/"],
                             cwd=str(ROOT), capture_output=True, text=True)
    if listing.returncode != 0:
        return  # git history not available in this clone (same convention as test_adp_source_final_proposal); synthetic test above covers the shape
    paths = [p for p in listing.stdout.split() if p.endswith("/revision.json")]
    assert paths
    for p in paths:
        doc = json.loads(_git_show(p))
        r = RC.phase11_compat(doc)
        assert doc["schema"] == "adp-revision/1" and doc["approval_state"] == "CANDIDATE_UNAPPROVED", p
        assert all(r["mapped"].values()), (p, r["mapped"])
        if doc["independent_verification"]["state"] != "VERIFIED":
            assert "reviewer.identity" in r["null_fields"] and r["independence"] == "NOT_PROVEN", p
        assert r["independence_verified"] is False and r["ingested"] is False


def test_revision_compat_has_no_phase11_contract_dependency_and_cannot_write_files():
    # Merge-stable read-only guard (replaces the former "revision_contract.py does not exist" check, which failed on any merge with
    # Phase 1.1 where that file legitimately exists). The compat module must neither depend on the Phase 1.1 contract module nor
    # contain any way to write files, so it cannot create or change Phase 1.1 documents.
    import ast
    tree = ast.parse((ROOT / "src" / "adp" / "kiro_revision_compat.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update((node.module or "") + "." + a.name for a in node.names)
    assert not any("revision_contract" in m for m in imported), imported
    assert not any(m.split(".")[0] in ("subprocess", "shutil", "os", "pathlib", "tempfile", "io") for m in imported), imported
    called = {n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", "") for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert not (called & {"open", "write", "write_text", "write_bytes", "unlink", "remove", "rename", "replace", "mkdir", "makedirs", "system", "run"}), called
