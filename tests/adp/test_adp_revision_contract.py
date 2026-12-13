"""Revision contract (WP3), Candidate Gate closure (WP4) and prompt contract stamp (WP8).

Offline. The parent is a COPY of an approved record read from data/ (never written back). Gate runs use the real source registry.
"""
import copy
import glob
import json

import pytest

from adp import analysis as AN
from adp import candidate_gate as CG
from adp import delivery as D
from adp import gate as G
from adp import generator_contracts as GC
from adp import publish_check as PC
from adp import registry as R
from adp import revision_contract as RC
from adp.util import REPO_ROOT, canonical_json, sha256_text
from adp_helpers import NOW, make_plan, make_record, make_registry, make_source, write_run

UID = "aidlc-release-v2.8.1"
REG = R.Registry.load()
FINDINGS = ["D-001"]
RATIONALE = {"D-001": "digest recomputed after a limited edit"}


def _parent():
    (f,) = glob.glob(str(REPO_ROOT / "data" / "updates" / UID / "*" / "data.json"))
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def _base():
    """The generated r7 revision candidate (docs/ops/phase-1.1-revision-candidates): the gate-clean record that the tests edit further."""
    with open(REPO_ROOT / "docs" / "ops" / "phase-1.1-revision-candidates" / UID / "record.candidate.json", encoding="utf-8") as fh:
        return json.load(fh)


def _edit(rec=None, **claim_over):
    rec = copy.deepcopy(rec or _base())
    c = next(c for c in rec["claims"] if c["kind"] == "INFERENCE")
    c["text"]["en"] = c["text"]["en"] + " (edited)"
    c["text"]["ja"] = c["text"]["ja"] + "(編集)"
    c.update(claim_over)
    return rec, c["claim_id"]


def _gen(edited=None, parent=None):
    parent = parent or _parent()
    edited = edited or _edit()[0]
    return parent, RC.generate_revision(parent, edited, FINDINGS, RATIONALE, REG, NOW)


# ------------------------------------------------------------------------------------------------ contract content

def test_revision_document_has_every_contract_field_and_verifies():
    parent, res = _gen()
    doc, cand = res["revision"], res["candidate"]
    assert res["proceed"] and doc["verification"]["verdict"] in ("PASS", "REVIEW")
    for k in ("parent_record_sha256", "parent_review_digest", "source_commit", "input", "finding_ids", "claim_ids", "changes", "rationale",
              "evidence_refs", "generator_contract", "prompt_contract", "revision_hash", "verification", "approval_state", "artifact_sha256"):
        assert doc.get(k), k
    assert doc["approval_state"] == "CANDIDATE_UNAPPROVED" and doc["is_new_analysis"] is False
    assert doc["parent_record_sha256"] == RC.artifact_sha256(parent) and doc["parent_review_digest"] == PC.approved_review_digest(parent)
    assert doc["prompt_contract"] == GC.prompt_contract_stamp()
    assert RC.verify_revision(doc, parent, cand, res["gate_result"]) == []
    cr = cand["source_metadata"]["content_revision"]
    assert cr["is_new_analysis"] is False and cr["human_approved"] is False and cand["review_status"] == "REVIEW_REQUIRED"
    assert cand["source_metadata"]["analysis"]["output_sha256"] == AN.analysis_digest(cand)
    assert cr["base_output_sha256"] == parent["source_metadata"]["content_revision"]["base_output_sha256"]  # the Agent output hash is kept


def test_before_after_is_computed_from_the_records_not_supplied():
    parent, res = _gen()
    edited, cid = _edit()
    assert cid in res["revision"]["claim_ids"]
    (ch,) = [c for c in res["revision"]["changes"] if c["claim_id"] == cid and c["field"] == "text"]
    assert ch["after"]["en"].endswith(" (edited)") and ch["before"] == next(c for c in parent["claims"] if c["claim_id"] == cid)["text"]


def test_no_change_and_bad_inputs_are_refused():
    parent = _parent()
    with pytest.raises(RC.RevisionError) as e:
        RC.generate_revision(parent, copy.deepcopy(parent), FINDINGS, RATIONALE, REG, NOW)
    assert e.value.code == "NO_CHANGE"
    for kw, code in (({"finding_ids": []}, "FINDING_ID_INVALID"), ({"finding_ids": ["nope"]}, "FINDING_ID_INVALID"),
                     ({"rationale": {}}, "RATIONALE_MISSING")):
        args = dict(finding_ids=FINDINGS, rationale=RATIONALE)
        args.update(kw)
        with pytest.raises(RC.RevisionError) as e:
            RC.generate_revision(parent, _edit()[0], args["finding_ids"], args["rationale"], REG, NOW)
        assert e.value.code == code


# ------------------------------------------------------------------------------------------------ hash verification is never bypassed

def test_tampered_revision_hash_and_content_are_detected():
    parent, res = _gen()
    doc, cand = res["revision"], res["candidate"]
    bad = dict(doc, rationale={"D-001": "something else"})
    assert "REVISION_HASH_MISMATCH" in RC.verify_revision(bad, parent, cand)
    bad = dict(doc, revision_hash="0" * 64)
    assert "REVISION_HASH_MISMATCH" in RC.verify_revision(bad, parent, cand)
    bad = RC.seal(dict(doc, approval_state="HUMAN_APPROVED"))  # resealed: the hash holds, the state does not
    assert "APPROVAL_STATE_INVALID" in RC.verify_revision(bad, parent, cand)
    tampered = copy.deepcopy(cand)
    tampered["claims"][0]["text"]["en"] += " changed after sealing"
    probs = RC.verify_revision(doc, parent, tampered)
    assert "ARTIFACT_HASH_MISMATCH" in probs and "REVISED_DIGEST_MISMATCH" in probs and "CHANGES_MISMATCH" in probs


def test_parent_with_edited_text_is_not_a_base():
    parent = _parent()
    broken = copy.deepcopy(parent)
    broken["claims"][0]["text"]["en"] += " x"
    with pytest.raises(RC.RevisionError) as e:
        RC.generate_revision(broken, _edit(parent)[0], FINDINGS, RATIONALE, REG, NOW)
    assert e.value.code == "PARENT_HASH_MISMATCH"


def test_gate_result_of_another_candidate_is_not_accepted():
    parent = _parent()
    edited, _ = _edit()
    other = _gen(parent=parent)[1]["gate_result"]
    edited2 = copy.deepcopy(edited)
    edited2["summary"]["en"] += " more"
    with pytest.raises(RC.RevisionError) as e:
        RC.generate_revision(parent, edited2, FINDINGS, RATIONALE, REG, NOW, gate_result=other)
    assert e.value.code == "GATE_ARTIFACT_MISMATCH"


# ------------------------------------------------------------------------------------------------ approval does not carry over

def test_old_approval_cannot_publish_a_new_candidate():
    parent, res = _gen()
    cand = res["candidate"]
    old_item = (UID, PC.approved_review_digest(parent))
    assert RC.approval_covers(parent, {old_item})
    assert not RC.approval_covers(cand, {old_item})
    assert PC.approved_review_digest(cand) != old_item[1]
    # the legacy publication contract is pinned to the approved digest; the new digest gets the stricter current contract
    legacy = {(UID, parent["content_sha256"], old_item[1])}
    assert GC.publication_contract_for(UID, cand["content_sha256"], PC.approved_review_digest(cand), legacy=legacy,
                                       registry_items={old_item}) == GC.PUBLICATION_CONTRACT_CURRENT


def test_candidate_never_carries_an_approval():
    parent = _parent()
    assert parent.get("approval") or parent["review_status"] != "REVIEW_REQUIRED"  # the parent is the approved record
    cand = _gen(parent=parent)[1]["candidate"]
    assert "approval" not in cand and "publication" not in cand and cand["review_status"] == "REVIEW_REQUIRED"


# ------------------------------------------------------------------------------------------------ BLOCK does not proceed, no weakening

def _unknown_without_reason(rec):
    rec = copy.deepcopy(rec)
    c = next(c for c in rec["claims"] if c["kind"] == "UNKNOWN")
    c.pop("unknown_reason")
    return rec


def _fact_without_evidence(rec):
    rec = copy.deepcopy(rec)
    c = next(c for c in rec["claims"] if c["kind"] == "FACT")
    c["evidence_refs"] = []
    return rec


@pytest.mark.parametrize("mutate,check", [(_unknown_without_reason, "analysis.unknown_reason"), (_fact_without_evidence, "evidence.fact")])
def test_block_candidate_does_not_proceed_and_is_not_written(mutate, check, tmp_path):
    parent = _parent()
    res = RC.generate_revision(parent, mutate(_base()), FINDINGS, RATIONALE, REG, NOW)
    assert res["proceed"] is False and check in res["revision"]["verification"]["blocking_checks"]
    with pytest.raises(RC.RevisionError) as e:
        RC.write_revision(str(tmp_path), res)
    assert e.value.code == "BLOCK_DOES_NOT_PROCEED" and list(tmp_path.iterdir()) == []


def test_quality_gate_cannot_be_weakened_by_configuration():
    for cid in ("analysis.agentic", "analysis.unknown_reason", "evidence.fact"):
        with pytest.raises(G.ConfigError):
            G.resolve_severity({"severity": {cid: "REVIEW"}})


def test_mutated_agent_text_without_recomputed_digest_blocks():
    parent = _parent()
    mutated, _ = _edit(parent)  # text edited, output_sha256 of the parent kept: the shape of the 27 structural BLOCKs
    gate = RC.run_gate_on([mutated], REG, NOW)
    assert gate["verdict"] == "BLOCK"
    assert [c for c in gate["checks"] if c["id"] == "analysis.agentic" and c["result"] == "FAILED"]


# ------------------------------------------------------------------------------------------------ prompt contract generation stamp

def _gate_for(rec):
    gate = RC.run_gate_on([rec], REG, NOW)
    return gate, [c for c in gate["checks"] if c["id"] == CG.CONTRACT_CHECK]


def test_current_stamp_passes_and_stale_or_missing_stamps_block():
    cand = _gen()[1]["candidate"]
    gate, (chk,) = _gate_for(cand)
    assert chk["result"] == "PASSED"
    legacy = GC.PROMPT_CONTRACTS[0]
    for label, stamp in (("stale generation", {k: legacy[k] for k in ("generation", "instructions_sha256", "run_prompt_sha256", "output_schema_sha256")}),
                         ("edited hash", dict(GC.prompt_contract_stamp(), instructions_sha256="0" * 64)),
                         ("extra key", dict(GC.prompt_contract_stamp(), extra=1)), ("not an object", "prompt-contract-v3-s"), ("missing", None)):
        stale = copy.deepcopy(cand)
        if stamp is None:
            stale["source_metadata"]["analysis"].pop("prompt_contract")
        else:
            stale["source_metadata"]["analysis"]["prompt_contract"] = stamp
        gate, (chk,) = _gate_for(stale)
        assert chk["result"] == "FAILED" and chk["severity"] == "BLOCK" and gate["verdict"] == "BLOCK", label


def test_revision_with_a_stale_stamp_is_detected_by_verify_revision():
    parent, res = _gen()
    cand = copy.deepcopy(res["candidate"])
    cand["source_metadata"]["analysis"]["prompt_contract"] = dict(cand["source_metadata"]["analysis"]["prompt_contract"], generation="prompt-contract-v3")
    assert "PROMPT_CONTRACT_STALE" in RC.verify_revision(res["revision"], parent, cand)


def test_instruction_text_change_without_a_new_generation_stops_the_gate(monkeypatch):
    cand = _gen()[1]["candidate"]

    def stale(root=None):
        raise GC.ContractError("PROMPT_CONTRACT_STALE", "changed")
    monkeypatch.setattr(GC, "current_prompt_contract", stale)
    gate, (chk,) = _gate_for(cand)
    assert chk["result"] == "FAILED" and gate["verdict"] == "BLOCK"


# ------------------------------------------------------------------------------------------------ deliver() binds the gate result

def _files(rec):
    return {"data/updates/%s/%s/data.json" % (rec["update_id"], rec["content_sha256"][:8]): json.dumps(rec).encode("utf-8")}


def test_e2e_review_delivers_block_is_refused_spoof_and_swap_are_refused():
    parent, res = _gen()
    cand, gate = res["candidate"], res["gate_result"]
    assert gate["verdict"] == "REVIEW"
    r = D.SimulatedRemote()
    assert D.deliver(r, UID, cand["content_sha256"], _files(cand), gate, "t", "b")["state"] == "DRY_RUN_OK"
    spoof = {"verdict": "PASS", "checks": gate["checks"], "binding": gate["binding"]}
    assert D.deliver(r, UID, cand["content_sha256"], _files(cand), spoof, "t", "b")["reason_code"] == "GATE_VERDICT_NOT_FROM_CHECKS"
    swapped = copy.deepcopy(cand)
    swapped["summary"]["en"] += " swapped after the gate"
    assert D.deliver(r, UID, cand["content_sha256"], _files(swapped), gate, "t", "b")["reason_code"] == "GATE_ARTIFACT_MISMATCH"
    blocked = RC.generate_revision(parent, _unknown_without_reason(_base()), FINDINGS, RATIONALE, REG, NOW)
    out = D.deliver(r, UID, blocked["candidate"]["content_sha256"], _files(blocked["candidate"]), blocked["gate_result"], "t", "b")
    assert out["state"] == "REFUSED_GATE" and out["reason_code"] == "GATE_BLOCK"
    assert r.log == []


def test_e2e_pass_with_a_synthetic_record():
    reg = make_registry(make_source())
    rec = make_record()
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        run = write_run(td, make_plan([rec]), [rec])
        gate = CG.run_candidate_gate(run, reg, None, None, None, NOW)
    assert gate["verdict"] == "PASS", gate["reason_codes"]
    assert D.deliver(D.SimulatedRemote(), rec["update_id"], rec["content_sha256"], _files(rec), gate, "t", "b")["state"] == "DRY_RUN_OK"
    other = dict(rec, content_sha256=sha256_text("x"))
    assert D.deliver(D.SimulatedRemote(), rec["update_id"], other["content_sha256"], _files(other), gate, "t", "b")["reason_code"] == "GATE_ARTIFACT_MISMATCH"


def test_run_candidate_gate_result_is_always_bound():
    gate = _gen()[1]["gate_result"]
    b = gate["binding"]
    assert b["schema"] == D.BINDING_SCHEMA and UID in b["artifacts"]
    assert sha256_text(canonical_json({"verdict": gate["verdict"], "checks": gate["checks"], "gate_version": gate["gate_version"],
                                       "artifacts": b["artifacts"]})) == b["result_sha256"]


# ------------------------------------------------------------------------------------------------ provenance (crew readiness WP1)

def _reseal_cand(parent, cand, mutate):
    """A candidate changed the way a forger would: digest recomputed, current stamp kept, so only the provenance checks can tell."""
    forged = copy.deepcopy(cand)
    mutate(forged)
    forged["source_metadata"]["analysis"]["output_sha256"] = AN.analysis_digest(forged)
    return forged


def test_hand_edited_candidate_with_current_stamp_is_hand_edited_unverified():
    parent, res = _gen()
    cand, doc = res["candidate"], res["revision"]
    assert cand["source_metadata"]["analysis"]["prompt_contract"] == GC.prompt_contract_stamp()  # current stamp
    assert cand["source_metadata"]["analysis"]["output_sha256"] == AN.analysis_digest(cand)  # recomputed digest
    assert doc["generation_path"] == RC.HAND_EDITED and doc["independent_verification"]["state"] == "NONE"
    assert doc["provenance_class"] == "hand_edited_unverified"
    assert RC.classify_provenance(cand, doc)["classification"] == "hand_edited_unverified"
    assert RC.verify_revision(doc, parent, cand, res["gate_result"]) == []


def test_stored_candidates_without_generation_path_are_hand_edited_unverified():
    for f in glob.glob(str(REPO_ROOT / "docs" / "ops" / "phase-1.1-revision-candidates" / "*" / "record.candidate.json")):
        with open(f, encoding="utf-8") as fh:
            c = json.load(fh)
        p = RC.classify_provenance(c)
        assert p["classification"] == "hand_edited_unverified" and p["problems"] == [], f


def test_forged_agent_generated_path_is_rejected():
    parent, res = _gen()
    forged = copy.deepcopy(res["candidate"])
    forged["source_metadata"]["content_revision"]["generation_path"] = RC.AGENT_GENERATED
    assert RC.classify_provenance(forged)["problems"] == ["GENERATION_PATH_FORGED"]
    assert "GENERATION_PATH_FORGED" in RC.verify_revision(RC.seal(dict(res["revision"], generation_path=RC.AGENT_GENERATED)), parent, forged)
    with pytest.raises(RC.RevisionError) as e:
        RC.generate_revision(parent, _edit()[0], FINDINGS, RATIONALE, REG, NOW, generation_path=RC.AGENT_GENERATED)
    assert e.value.code == "GENERATION_PATH_FORGED"
    with pytest.raises(RC.RevisionError) as e:
        RC.generate_revision(parent, _edit()[0], FINDINGS, RATIONALE, REG, NOW, generation_path="MAGIC")
    assert e.value.code == "GENERATION_PATH_INVALID"


def test_document_that_hides_the_hand_edit_is_rejected():
    parent, res = _gen()
    doc = RC.seal(dict(res["revision"], generation_path=RC.AGENT_GENERATED, provenance_class="agent_generated_verified"))
    probs = RC.verify_revision(doc, parent, res["candidate"])
    assert "GENERATION_PATH_MISMATCH" in probs and "PROVENANCE_CLASS_MISMATCH" in probs


def test_missing_revision_info_is_rejected():
    parent, res = _gen()
    bare = copy.deepcopy(res["candidate"])
    bare["source_metadata"].pop("content_revision")
    assert RC.classify_provenance(bare)["classification"] == "unclassified"
    assert "CONTENT_REVISION_MISSING" in RC.verify_revision(res["revision"], parent, bare)


def test_independent_verification_needs_a_named_verifier_bound_to_the_artifact():
    parent, res = _gen()
    cand, art = res["candidate"], res["revision"]["artifact_sha256"]
    def with_iv(iv):
        return RC.seal(dict(res["revision"], independent_verification=iv))
    ok = with_iv({"state": "VERIFIED", "by": "audit-team", "verified_artifact_sha256": art})
    assert RC.classify_provenance(cand, ok)["classification"] == "hand_edited_verified"
    for iv in ({"state": "VERIFIED", "by": "", "verified_artifact_sha256": art}, {"state": "VERIFIED", "by": "x", "verified_artifact_sha256": "0" * 64},
               {"state": "VERIFIED", "by": "x"}, {"state": "DONE"}, "VERIFIED"):
        d = with_iv(iv)
        assert "INDEPENDENT_VERIFICATION_INVALID" in RC.verify_revision(d, parent, cand), iv
        assert RC.classify_provenance(cand, d)["classification"] == "hand_edited_unverified"
    assert RC.classify_provenance(cand, with_iv({"state": "PENDING", "by": None}))["classification"] == "hand_edited_unverified"


def test_verification_bound_to_an_old_artifact_does_not_survive_a_modification():
    parent, res = _gen()
    art = res["revision"]["artifact_sha256"]
    doc = RC.seal(dict(res["revision"], independent_verification={"state": "VERIFIED", "by": "audit-team", "verified_artifact_sha256": art}))
    changed = _reseal_cand(parent, res["candidate"], lambda r: r["claims"][0]["text"].__setitem__("en", r["claims"][0]["text"]["en"] + " later"))
    probs = RC.verify_revision(doc, parent, changed)
    assert "INDEPENDENT_VERIFICATION_INVALID" in probs and "ARTIFACT_HASH_MISMATCH" in probs


def test_modified_artifact_after_the_gate_and_foreign_gate_result_are_rejected():
    parent, res = _gen()
    changed = _reseal_cand(parent, res["candidate"], lambda r: r["summary"].__setitem__("en", r["summary"]["en"] + " after the gate"))
    assert "GATE_RESULT_NOT_FOR_ARTIFACT" in RC.verify_revision(res["revision"], parent, changed, res["gate_result"])
    foreign = RC.run_gate_on([changed], REG, NOW)
    assert "GATE_RESULT_NOT_FOR_ARTIFACT" in RC.verify_revision(res["revision"], parent, res["candidate"], foreign)


def test_reused_approval_does_not_cover_a_revision_and_an_approval_marker_is_rejected():
    parent, res = _gen()
    approved = copy.deepcopy(res["candidate"])
    approved["approval"] = copy.deepcopy(parent.get("approval") or {"approved": True})
    assert "APPROVAL_STATE_INVALID" in RC.verify_revision(res["revision"], parent, approved)
    assert not RC.approval_covers(res["candidate"], {(UID, PC.approved_review_digest(parent))})
