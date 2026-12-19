"""Canonical candidate lineage (C3) and current contract revalidation of the canonical line (C4).

The registry in docs/ops/phase-1.1-final-defect-closure is measured from the repository by adp.candidate_lineage. These tests check that the stored
registry still equals the repository, and that the checker rejects each way a wrong candidate could be chosen."""
import contextlib
import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from adp import candidate_lineage as CL
from adp import generator_contracts as GC
from adp import legacy_verification as LV

ROOT = Path(__file__).resolve().parents[2]
FD = ROOT / "docs" / "ops" / "phase-1.1-final-defect-closure"
OLD_MATRIX = ROOT / "docs" / "ops" / "phase-1.1-legacy-revalidation" / "candidate-migration-matrix.json"
UID = "aidlc-release-v1.0.0"  # Crew candidate, closure r1 and closure r2 all exist
UID_CREW_ONLY = "aidlc-release-v0.1.7"


@pytest.fixture(scope="module")
def m():
    return CL.measure()


@pytest.fixture(scope="module")
def stored_file():
    """The registry file as stored (with the v0.1.8 final-release edit)."""
    return json.loads((FD / "canonical-candidate-registry.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def stored(stored_file):
    """The stored registry as the measuring code produces it (see _before_final_release)."""
    return _before_final_release(stored_file)


@pytest.fixture(scope="module")
def baseline():
    return json.loads((FD / "baseline.json").read_text(encoding="utf-8"))


def _codes(problems):
    return {c for c, _, _ in problems}


def _entry(doc, uid):
    return next(e for e in doc["updates"] if e["update_id"] == uid)


def _cand(doc, uid, sid):
    return next(c for c in _entry(doc, uid)["candidates"] if c["set"] == sid)


@contextlib.contextmanager
def _edited(m, key, edit):
    """Edit one stored candidate (record, revision) in memory for a moment; the repository is never touched."""
    old = m["objects"][key]
    rec, doc = copy.deepcopy(old[0]), copy.deepcopy(old[1])
    edit(rec, doc)
    m["objects"][key] = (rec, doc)
    try:
        yield
    finally:
        m["objects"][key] = old


FINAL_RELEASE = "final-release"
FINAL_RELEASE_DIR = "docs/ops/phase-1.1-final-release-candidates"


def _before_final_release(doc):
    """The registry as adp.candidate_lineage measures it: the only hand edit of the stored registry is the v0.1.8 final-release candidate (final
    publication closure), which sits on top of closure-r2 and is not one of the measured sets. Undo that one edit, nothing else."""
    doc = copy.deepcopy(doc)
    e = _entry(doc, "aidlc-release-v0.1.8")
    assert e["canonical_set"] == FINAL_RELEASE and e["lineage"][-1] == FINAL_RELEASE
    e["candidates"] = [c for c in e["candidates"] if c["set"] != FINAL_RELEASE]
    for c in e["candidates"]:
        if c.get("carried_by") == FINAL_RELEASE:
            c["carried_by"] = "closure-r2"
        c["role"] = c["role"].replace("carried by " + FINAL_RELEASE, "carried by closure-r2")
    r2 = next(c for c in e["candidates"] if c["set"] == "closure-r2")
    r2.pop("carried_by")
    r2.update(state=CL.CANONICAL, role="head of the lineage revision-candidates > crew-candidates > closure-r2")
    e["canonical_set"] = "closure-r2"
    e["lineage"] = e["lineage"][:-1]
    doc["counts"] = dict(doc["counts"], HISTORICAL_REVISION=doc["counts"]["HISTORICAL_REVISION"] - 1)
    return doc


# ---- the stored registry holds -------------------------------------------------------------------------------------------------------------------------------

def test_stored_registry_equals_the_repository_and_passes_the_checker(m, stored_file, baseline):
    fresh = CL.build(m)
    for e in stored_file["updates"]:
        e.pop("current_contract_state", None)
    base = _before_final_release(stored_file)
    assert base["updates"] == fresh["updates"]
    assert base["counts"] == fresh["counts"]
    assert CL.check(base, m, CL.baseline_file_hashes(baseline)) == []


def test_the_v018_final_release_candidate_is_canonical_and_closure_r2_is_historical(stored_file):
    stored = stored_file
    e = _entry(stored, "aidlc-release-v0.1.8")
    assert e["canonical_set"] == FINAL_RELEASE and e["lineage"] == ["revision-candidates", "crew-candidates", "closure-r2", FINAL_RELEASE]
    canon = [c for c in e["candidates"] if c["state"] == CL.CANONICAL]
    assert [c["set"] for c in canon] == [FINAL_RELEASE] and canon[0]["path"] == FINAL_RELEASE_DIR + "/aidlc-release-v0.1.8/record.candidate.json"
    assert _cand(stored, "aidlc-release-v0.1.8", "closure-r2")["state"] == CL.HISTORICAL
    assert all(c["state"] == CL.HISTORICAL for c in e["candidates"] if c["set"] != FINAL_RELEASE)
    # the hashes of the final-release entry equal the files on disk
    cand = json.loads((ROOT / canon[0]["path"]).read_text(encoding="utf-8"))
    doc = json.loads((ROOT / FINAL_RELEASE_DIR / "aidlc-release-v0.1.8" / "revision.json").read_text(encoding="utf-8"))
    b = CL.LV.binding_of(cand, doc, "closure-r2")
    for k in ("record_hash", "revision_hash", "content_sha256", "review_digest", "evidence_hash", "source_commit", "generation_id"):
        assert canon[0][k] == b[k], k
    assert canon[0]["declared_base"] == "closure-r2" and canon[0]["review_status"] == "REVIEW_REQUIRED"


def test_every_approved_update_has_exactly_one_canonical_candidate(m, stored_file):
    stored = stored_file
    assert {e["update_id"] for e in stored["updates"]} == set(m["approved"]) and len(stored["updates"]) == 34
    for e in stored["updates"]:
        canon = [c for c in e["candidates"] if c["state"] == CL.CANONICAL]
        assert (len(canon) == 1 and e["conflict"] is None) or (not canon and e["conflict"]), e["update_id"]
        assert all(c["state"] in CL.STATES for c in e["candidates"])
    assert stored["counts"] == {CL.CANONICAL: 34, CL.HISTORICAL: 40, CL.SUPERSEDED: 0, CL.MIGRATION_REQUIRED: 0, CL.REVALIDATION_REQUIRED: 0, CL.CONFLICT: 0}
    assert sum(len(e["candidates"]) for e in stored["updates"]) == 74 == 1 + len(json.loads((ROOT / "src/adp/legacy_verification_registry.json").read_text())["entries"])


def test_the_crew_line_is_the_base_and_the_hashes_are_measured(m, stored):
    for uid, ds in m["descs"].items():
        if CL.CREW in ds:
            assert ds[CL.CREW]["previous_candidate_binding"] == "VERIFIED", uid  # the Crew record names the stored revision-candidates artifact
    for e in stored["updates"]:
        for c in e["candidates"]:
            d = m["descs"][e["update_id"]][c["set"]]
            for k in ("record_hash", "revision_hash", "content_sha256", "review_digest", "evidence_hash", "evidence_dir_sha256", "generation_id", "source_commit",
                      "parent_record_hash", "parent_review_digest", "parent_content_sha256", "independent_verification", "finding_ids"):
                assert c[k] == d[k], (e["update_id"], c["set"], k)
    heads = {e["update_id"]: e["canonical_set"] for e in stored["updates"]}
    assert heads[UID] == CL.R2 and heads["aidlc-release-v2.11.4"] == CL.R1 and heads[UID_CREW_ONLY] == CL.CREW
    assert sorted(set(heads.values())) == sorted([CL.CREW, CL.R1, CL.R2, CL.META])
    assert _entry(stored, UID)["lineage"] == [CL.REV, CL.CREW, CL.R1, CL.R2]


def test_closure_edits_keep_crew_claims_and_their_kind_evidence_aws_class_and_both_languages(m, stored):
    for e in stored["updates"]:
        for p in e.get("claim_preservation", []):
            assert p["undeclared"] == [] and p["quality_problems"] == [], (e["update_id"], p)
    r2 = _entry(stored, UID)["claim_preservation"][-1]
    assert set(r2["changed_claims"]) == {"aws-developer-impact-1", "constraints-1"}


def test_crew_baseline_is_carried(stored):
    cb = stored["crew_baseline"]
    assert cb["open_review_fails"] == [] and cb["review_fail_count_total"] == 0
    assert cb["prior_candidate_fixed_findings_not_fixed_in_crew"] == []
    assert cb["findings_by_severity_and_crew_status"]["HIGH"]["CANDIDATE_FIXED"] == 12


def test_independent_verification_state_is_never_upgraded_for_a_hand_edited_head(stored):
    ch = _entry(stored, UID)["independent_verification_change"]
    assert ch["crew"] == "VERIFIED" and ch["head"] == "NONE"
    assert _cand(stored, UID, CL.R2)["independent_verification"] == "NONE"


# ---- the checker rejects wrong choices -------------------------------------------------------------------------------------------------------------------

def test_stale_candidate_chosen_as_latest_is_rejected(m, stored):
    doc = copy.deepcopy(stored)
    e = _entry(doc, UID)
    for c in e["candidates"]:
        c["state"] = CL.CANONICAL if c["set"] == CL.CREW else CL.HISTORICAL
    e["canonical_set"] = CL.CREW
    assert "STALE_CANDIDATE_CHOSEN" in _codes(CL.check(doc, m))


def test_duplicate_canonical_candidates_for_one_update_are_rejected(m, stored):
    doc = copy.deepcopy(stored)
    _cand(doc, UID, CL.R1)["state"] = CL.CANONICAL
    assert "DUPLICATE_CANONICAL" in _codes(CL.check(doc, m))
    doc = copy.deepcopy(stored)
    for c in _entry(doc, UID_CREW_ONLY)["candidates"]:
        c["state"] = CL.HISTORICAL
    assert "NO_CANONICAL" in _codes(CL.check(doc, m))


def test_parent_hash_mismatch_is_rejected(m, stored):
    with _edited(m, (CL.CREW, UID_CREW_ONLY), lambda r, d: d.update(parent_record_sha256="0" * 64)):
        assert "PARENT_HASH_MISMATCH" in _codes(CL.check(stored, m))
    with _edited(m, (CL.R2, UID), lambda r, d: d.update(parent_review_digest="1" * 64)):
        assert "PARENT_HASH_MISMATCH" in _codes(CL.check(stored, m))
    assert CL.check(stored, m) == []


def test_revision_hash_mismatch_is_rejected(m, stored):
    def edit(r, d):
        d["rationale"] = dict(d["rationale"], B004="changed after sealing")
    with _edited(m, (CL.R2, UID), edit):
        assert "REVISION_HASH_MISMATCH" in _codes(CL.check(stored, m))


def test_a_lost_fixed_finding_or_claim_fix_is_rejected(m, stored):
    crew_text = m["objects"][(CL.CREW, UID)][0]["claims"]
    crew_sec = next(c for c in crew_text if c["claim_id"] == "security-considerations-1")

    def revert(r, d):  # the head silently returns to the Crew text that closure r1 had fixed
        next(c for c in r["claims"] if c["claim_id"] == "security-considerations-1")["text"] = crew_sec["text"]
    with _edited(m, (CL.R2, UID), revert):
        assert "LOST_FIXED_FINDING" in _codes(CL.check(stored, m))
    # the finding id of an ancestor is no longer carried
    saved = m["descs"][UID][CL.R2]["finding_ids"]
    m["descs"][UID][CL.R2]["finding_ids"] = [f for f in saved if f != "SA-001"]
    try:
        assert "LOST_FIXED_FINDING" in _codes(CL.check(stored, m))
    finally:
        m["descs"][UID][CL.R2]["finding_ids"] = saved
    assert CL.check(stored, m) == []


def test_a_fix_of_the_earlier_revision_candidates_that_the_head_lacks_is_rejected(m, stored):
    saved = m["descs"][UID_CREW_ONLY][CL.REV]["finding_ids"]
    m["descs"][UID_CREW_ONLY][CL.REV]["finding_ids"] = saved + ["X-999"]
    try:
        assert "LOST_FIXED_FINDING" in _codes(CL.check(stored, m))
    finally:
        m["descs"][UID_CREW_ONLY][CL.REV]["finding_ids"] = saved


def test_an_undeclared_or_quality_losing_change_in_a_closure_candidate_is_rejected(m, stored):
    def edit(r, d):
        c = next(c for c in r["claims"] if c["claim_id"] == "security-considerations-1")
        c["kind"] = "FACT" if c["kind"] != "FACT" else "INFERENCE"
        next(c for c in r["claims"] if c["claim_id"] == "specific-changes-1")["text"] = {"en": "x", "ja": "y"}
    with _edited(m, (CL.R2, UID), edit):
        codes = _codes(CL.check(stored, m))
    assert "CLAIM_QUALITY_LOST" in codes and "UNDECLARED_DELTA" in codes


def test_wrong_superseded_is_rejected_including_the_crew_case_of_the_earlier_revalidation(m, stored):
    doc = copy.deepcopy(stored)
    c = _cand(doc, UID_CREW_ONLY, CL.CREW)
    c.update(state=CL.SUPERSEDED, superseded_by=CL.REV)
    _cand(doc, UID_CREW_ONLY, CL.REV)["state"] = CL.CANONICAL
    doc_codes = _codes(CL.check(doc, m))
    assert "WRONG_SUPERSEDED" in doc_codes
    # the earlier record marked every Crew candidate SUPERSEDED by revision-candidates; the registry does not accept that line
    old = json.loads(OLD_MATRIX.read_text(encoding="utf-8"))
    assert sum(1 for r in old["rows"] if r["set"] == CL.CREW and r["class"] == "SUPERSEDED") == 27
    assert all(_cand(stored, r["update_id"], CL.CREW)["state"] != CL.SUPERSEDED for r in old["rows"] if r["set"] == CL.CREW)
    corr = stored["correction"]
    assert corr["old_record_sha256"] == LV.hashlib.sha256(OLD_MATRIX.read_bytes()).hexdigest()  # the old record is kept, not rewritten
    assert sum(1 for r in corr["old_to_new"] if r["old_judgment_wrong"]) == 27 + 17
    doc = copy.deepcopy(stored)
    _cand(doc, UID_CREW_ONLY, CL.REV)["state"] = CL.HISTORICAL
    _cand(doc, UID, CL.CREW)["state"] = CL.SUPERSEDED  # in the lineage of the head: not superseded
    assert "WRONG_SUPERSEDED" in _codes(CL.check(doc, m))


def test_a_forged_generation_is_rejected(m, stored):
    def edit(r, d):
        r["source_metadata"]["analysis"]["prompt_contract"] = dict(r["source_metadata"]["analysis"]["prompt_contract"], generation=GC.current_prompt_contract()["generation"])
    with _edited(m, (CL.CREW, UID_CREW_ONLY), edit):
        assert "FORGED_GENERATION" in _codes(CL.check(stored, m))
    doc = copy.deepcopy(stored)
    _cand(doc, UID_CREW_ONLY, CL.CREW)["generation_id"] = GC.current_prompt_contract()["generation"]
    assert "FORGED_GENERATION" in _codes(CL.check(doc, m))


def test_overwritten_past_evidence_is_rejected(m, stored, baseline):
    doc = copy.deepcopy(stored)
    _cand(doc, UID, CL.CREW)["record_hash"] = "2" * 64
    assert "OVERWRITTEN_EVIDENCE" in _codes(CL.check(doc, m))
    bh = CL.baseline_file_hashes(baseline)
    bh[(CL.R1, UID)] = dict(bh[(CL.R1, UID)], record="3" * 64)
    assert "OVERWRITTEN_EVIDENCE" in _codes(CL.check(stored, m, bh))
    doc = copy.deepcopy(stored)
    _cand(doc, UID, CL.R2)["evidence_dir_sha256"] = "4" * 64
    assert "OVERWRITTEN_EVIDENCE" in _codes(CL.check(doc, m))


def test_a_reused_old_approval_is_rejected(m, stored):
    # the approval of the approved parent covers (update_id, Review Digest) of the parent only. A candidate that carries the parent's digest, or a marker, is refused
    with _edited(m, (CL.CREW, UID_CREW_ONLY), lambda r, d: r.update(review_status="APPROVED", approval={"approved_by": "someone"})):
        assert "REUSED_OLD_APPROVAL" in _codes(CL.check(stored, m))
    saved = m["approved_items"]
    cand = m["objects"][(CL.CREW, UID_CREW_ONLY)][0]
    m["approved_items"] = saved | {(UID_CREW_ONLY, CL.PC.approved_review_digest(cand))}
    try:
        assert "REUSED_OLD_APPROVAL" in _codes(CL.check(stored, m))
    finally:
        m["approved_items"] = saved
    assert CL.check(stored, m) == []


def test_a_conflict_needs_a_reason_and_no_canonical_candidate(m, stored):
    doc = copy.deepcopy(stored)
    _entry(doc, UID_CREW_ONLY)["conflict"] = "   "
    assert {"CONFLICT_WITHOUT_REASON", "DUPLICATE_CANONICAL"} <= _codes(CL.check(doc, m))


def test_an_ambiguous_successor_is_a_conflict_not_a_guess(m):
    descs = copy.deepcopy(m["descs"][UID])
    descs[CL.R1]["declared_base"] = CL.CREW
    descs[CL.R2]["declared_base"] = CL.CREW  # two candidates claim the Crew candidate as base
    assert "?" in CL._chain(descs)


# ---- approved data, Metadata-only, isolation -------------------------------------------------------------------------------------------------------------

def _git(*a):
    return subprocess.run(["git", "-C", str(ROOT)] + list(a), capture_output=True, text=True).stdout.strip()


def test_approved_data_and_registered_evidence_are_unchanged(baseline):
    trees = baseline["git_tree_hashes"]
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    from adp_helpers import data_changes_beyond_content_updates, registered_era_tree
    for p in ("data", "data/updates", "data/site-data"):
        assert registered_era_tree(p) == trees[p], p
    assert data_changes_beyond_content_updates() == []
    for p in ("docs/approvals", "docs/evidence/phase-0", "docs/evidence/phase-1", "docs/evidence/phase-1.1"):
        assert _git("rev-parse", "HEAD:" + p) == trees[p], p
    # Since the integration of PR #18 docs/evidence also holds docs/evidence/phase-2. Everything else in docs/evidence stays the pinned tree
    # entry for entry; the PR #18 files of phase-2 stay byte for byte (additions of later Phase 2 work are governed by the evidence guard).
    from adp_helpers import evidence_entries_without_phase2, phase2_evidence_changes_since_pr18
    assert evidence_entries_without_phase2("HEAD") == evidence_entries_without_phase2(trees["docs/evidence"])
    assert phase2_evidence_changes_since_pr18() == []
    assert _git("status", "--porcelain", "--", "docs/evidence") == ""


def test_selection_logic_does_not_read_or_change_approved_data_files(m):
    for uid, ap in m["approved"].items():
        assert ap["review_status"] == "APPROVED", uid
    assert len(m["approved"]) == 34


def test_metadata_only_candidates_use_their_own_schema_and_stay_review_required(m, stored):
    metas = [e for e in stored["updates"] if e["kind"] == "METADATA_ONLY"]
    assert len(metas) == 7
    for e in metas:
        c = e["candidates"][0]
        assert e["canonical_set"] == CL.META and len(e["candidates"]) == 1
        mo = c["metadata_only"]
        assert mo["schema"] == "adp-closure-metadata-only-candidate/1" and mo["record_kind"] == "METADATA_ONLY" and mo["analysis_state"] == "NOT_ANALYZED"
        assert mo["approved_schema"] == "adp-metadata-only-record/v1" and mo["carries_NA-013"] and mo["follow_up_changelog_pinned"]
        assert mo["parent_content_matches_approved"] is True
        assert c["approval_state"] == "CANDIDATE_UNAPPROVED" and c["review_status"] == "REVIEW_REQUIRED"
        assert c["generation_id"] == LV.NOT_APPLICABLE and c["independent_verification"] == "NOT_APPLICABLE"
        cand, _ = m["objects"][(CL.META, e["update_id"])]
        assert "claims" not in cand and "source_metadata" not in cand  # not a technical analysis


def test_the_lineage_module_is_not_used_by_any_run_path():
    for p in (ROOT / "src" / "adp").glob("*.py"):
        if p.name != "candidate_lineage.py":
            assert "candidate_lineage" not in p.read_text(encoding="utf-8"), p.name


# ---- C4 revalidation -------------------------------------------------------------------------------------------------------------------------------------

def test_revalidation_keeps_the_generation_history_and_states(m):
    rev = json.loads((FD / "revalidation" / "canonical-revalidation.json").read_text(encoding="utf-8"))
    cur = GC.current_prompt_contract()["generation"]
    assert rev["current_generation"] != "prompt-contract-v3-s"
    assert len(rev["rows"]) == 34
    for r in rev["rows"]:
        d = m["descs"][r["update_id"]][r["set"]]
        assert r["original_generation"] == d["generation_id"]  # never rewritten to the current one
        assert r["independent_verification"] == d["independent_verification"]
        assert r["approval_state"] == "CANDIDATE_UNAPPROVED" and r["review_status"] == "REVIEW_REQUIRED"
        if r["set"] == CL.META:
            assert r["current_contract_state"] == "NOT_APPLICABLE"
            continue
        assert r["original_generation"] == "prompt-contract-v3-s" != cur
        assert r["verification_generation"] == "prompt-contract-v3-s" and r["generation_time_problems"] == []
        assert r["current_gate_as_stored"]["block_check_ids"] == ["candidate.prompt_contract"]
        assert r["current_gate_with_current_stamp_in_memory"] == {"verdict": "REVIEW", "block_check_ids": []}
        assert r["current_contract_state"] == CL.REVALIDATION_REQUIRED
        assert set(r["stamp_effect"]["changed"]) == {"record_hash", "review_digest", "revision_hash"}  # no needless hash change
        assert r["hashes"]["record_hash"] == d["record_hash"] and r["hashes"]["revision_hash"] == d["revision_hash"] and r["hashes"]["content_sha256"] == d["content_sha256"]
        assert _git("status", "--porcelain", "--", d["path"]) == ""  # the stored candidate is not restamped


def test_publication_gate_refuses_the_unapproved_canonical_candidates():
    probe = json.loads((FD / "revalidation" / "publication-gate-probe.json").read_text(encoding="utf-8"))
    assert probe["refused"] is True and probe["items"] == 27
    assert {"NO_HUMAN_REVIEW", "REVIEW_STATUS", "PREVIEW", "NOT_MARKED_PUBLISHED"} <= set(probe["error_codes"])


def test_outputs_are_reproducible_and_the_writer_refuses_to_overwrite(tmp_path):
    sys.path[:0] = [str(ROOT / "scripts")]
    import canonical_candidate_lineage as S
    out = tmp_path / "out"
    out.mkdir()
    shutil.copy(FD / "baseline.json", out / "baseline.json")
    assert S.main(["--out", str(out)]) == 0
    for name in S.OUTPUTS:
        if name == "canonical-candidate-registry.json":  # the stored file carries the v0.1.8 final-release edit on top of the measured registry
            stored = json.loads((FD / name).read_text(encoding="utf-8"))
            assert json.loads((out / name).read_text(encoding="utf-8")) == _before_final_release(stored), name
            continue
        if name in ("candidate-revalidation-report.md", "revalidation/canonical-revalidation.json"):
            # point-in-time record of the Candidate Gate before LEGACY v3-s/v3-t compatibility (BLOCK 27); the gate now gives REVIEW for the same files
            assert (out / name).read_text(encoding="utf-8").count("BLOCK") < (FD / name).read_text(encoding="utf-8").count("BLOCK")
            continue
        assert (out / name).read_bytes() == (FD / name).read_bytes(), name
    assert S.main(["--out", str(out)]) == 2  # append-only
    assert S.main(["--out", str(FD)]) == 2


def test_the_written_documents_have_no_em_dash_and_cite_hashes_from_the_registry(stored):
    for name in ("canonical-candidate-registry.md", "candidate-lineage-correction.md", "candidate-revalidation-report.md"):
        text = (FD / name).read_text(encoding="utf-8")
        assert "\u2014" not in text, name
    corr = (FD / "candidate-lineage-correction.md").read_text(encoding="utf-8")
    ex = _entry(stored, UID)
    for c in ex["candidates"]:
        assert c["record_hash"] in corr and c["revision_hash"] in corr
    assert ex["approved_parent"]["record_hash"] in corr and re.search(r"HISTORICAL_REVISION", corr)
