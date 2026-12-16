"""Closed legacy verification registry and revalidation of legacy candidates under the current contract."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from adp import generator_contracts as GC
from adp import legacy_verification as LV
from adp import publish_check as PC

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts")]
REVAL = ROOT / "docs" / "ops" / "phase-1.1-legacy-revalidation"
CANDIDATE_DIRS = ["docs/ops/phase-1.1-crew-candidates", "docs/ops/phase-1.1-revision-candidates", "docs/ops/phase-1.1-closure-revision-candidates",
                  "docs/ops/phase-1.1-closure-revision-candidates-r2"]
# PR #19 head commit (an ancestor of this branch). A commit id, not the local ref name "pr-19", which a CI checkout does not have.
PR19 = "34fbe617a8ed9fa690ea4e610ebc39aaf19c7032"


def _git(*a):
    return subprocess.run(["git", "-C", str(ROOT)] + list(a), capture_output=True, text=True)


def _first(set_id):
    uid, path, cand, doc = LV.load_set(set_id)[0]
    return uid, cand, doc


def test_registry_is_closed_and_covers_the_stored_candidates_exactly():
    entries = LV.load_registry()
    by_set = {s: sum(1 for e in entries if e["set"] == s) for s in LV.SETS}
    assert by_set == {"crew-candidates": 27, "revision-candidates": 27, "closure-r1": 4, "closure-r2": 8, "closure-r2-metadata-only": 7}
    for sid in LV.SETS:
        for uid, path, cand, doc in LV.load_set(sid):
            assert LV.lookup(LV.binding_of(cand, doc, sid), entries)["path"] == path
    assert {e["generation_id"] for e in entries} == {"prompt-contract-v3-s", LV.NOT_APPLICABLE}
    assert all(set(e) == set(LV.BINDING_FIELDS) | {"set", "path"} for e in entries)


@pytest.mark.parametrize("field", LV.BINDING_FIELDS)
def test_every_bound_field_matters(field):
    sid = "closure-r2"
    uid, path, cand, doc = LV.load_set(sid)[0]
    b = LV.binding_of(cand, doc, sid)
    b[field] = "0" * 64 if field not in ("update_id", "generation_id", "source_commit") else b[field] + "x"
    with pytest.raises(LV.LegacyError) as e:
        LV.lookup(b)
    assert e.value.code == "LEGACY_NOT_REGISTERED"


def test_an_unlisted_or_edited_candidate_is_refused():
    sid = "closure-r2"
    uid, path, cand, doc = LV.load_set(sid)[0]
    parent = json.loads(Path(PC.registered_revision_paths(str(ROOT / "data"), uid)[0]).read_text(encoding="utf-8"))
    assert LV.verify_legacy_revision(cand, doc, parent, sid) == []
    edited = copy.deepcopy(cand)
    edited["summary"]["en"] += " edited"
    with pytest.raises(LV.LegacyError):
        LV.verify_legacy_revision(edited, doc, parent, sid)
    other = copy.deepcopy(cand)
    other["update_id"] = "aidlc-release-v9.9.9"
    with pytest.raises(LV.LegacyError):
        LV.verify_legacy_revision(other, doc, parent, sid)


def test_a_forged_current_stamp_on_a_legacy_artifact_is_not_registered_and_not_current():
    sid = "closure-r2"
    uid, path, cand, doc = LV.load_set(sid)[0]
    forged = copy.deepcopy(cand)
    forged["source_metadata"]["analysis"]["prompt_contract"] = GC.prompt_contract_stamp(GC.current_prompt_contract())
    with pytest.raises(LV.LegacyError):
        LV.lookup(LV.binding_of(forged, doc, sid))
    legacy = copy.deepcopy(cand)
    legacy["source_metadata"]["analysis"]["prompt_contract"]["run_prompt_sha256"] = "0" * 64
    with pytest.raises(LV.LegacyError):
        LV.lookup(LV.binding_of(legacy, doc, sid))


def _doc(**over):
    d = LV.load_registry()
    base = {"schema": LV.SCHEMA, "closed": True, "entries": [dict(d[0])]}
    base["entries"][0].update(over)
    return base


@pytest.mark.parametrize("over", [{"update_id": "*"}, {"record_hash": "*"}, {"source_commit": ""}, {"evidence_hash": "ab*"},
                                  {"generation_id": "prompt-contract-v3-u"}, {"generation_id": "prompt-contract-v9"}, {"set": "all"},
                                  {"review_digest": LV.NOT_APPLICABLE}, {"content_sha256": "abc"}])
def test_wildcards_blanks_and_current_generation_entries_are_refused(over):
    with pytest.raises(LV.LegacyError):
        LV.validate_registry(_doc(**over))


def test_registry_must_be_marked_closed_and_free_of_duplicates():
    with pytest.raises(LV.LegacyError):
        LV.validate_registry(dict(_doc(), closed=False))
    d = _doc()
    d["entries"].append(dict(d["entries"][0]))
    with pytest.raises(LV.LegacyError):
        LV.validate_registry(d)


def test_legacy_verification_is_isolated_from_new_work_paths():
    users = []
    for p in (ROOT / "src" / "adp").glob("*.py"):
        text = p.read_text(encoding="utf-8")
        # candidate_lineage.py is the offline lineage checker; test_adp_candidate_lineage pins that no other module imports it
        if p.name not in ("legacy_verification.py", "candidate_lineage.py") and ("legacy_verification" in text or "legacy_verification_registry" in text):
            users.append(p.name)
    assert users == []  # prepare, agentic, pipeline, run_state, delivery_run, cli, scheduled never import it
    from adp import cli
    assert "legacy" not in " ".join(a for a in dir(cli) if a.startswith("cmd_"))


def test_verification_does_not_create_a_current_stamp_or_change_the_current_generation():
    sid = "closure-r1"
    uid, path, cand, doc = LV.load_set(sid)[0]
    parent = json.loads(Path(PC.registered_revision_paths(str(ROOT / "data"), uid)[0]).read_text(encoding="utf-8"))
    assert LV.verify_legacy_revision(cand, doc, parent, sid) == []
    assert GC.verification_entry()["generation"] == "prompt-contract-v3-u" == GC.current_prompt_contract()["generation"]
    assert cand["source_metadata"]["analysis"]["prompt_contract"]["generation"] == "prompt-contract-v3-s"


def test_historical_pin_unavailable_fails_closed(tmp_path):
    sid = "closure-r1"
    uid, path, cand, doc = LV.load_set(sid)[0]
    parent = json.loads(Path(PC.registered_revision_paths(str(ROOT / "data"), uid)[0]).read_text(encoding="utf-8"))
    with pytest.raises(GC.ContractError) as e:
        LV.verify_legacy_revision(cand, doc, parent, sid, repo=str(tmp_path))
    assert e.value.code == "HISTORICAL_UNAVAILABLE"


def test_stored_candidates_are_unchanged_against_pr19():
    r = _git("diff", "--stat", PR19, "HEAD", "--", *CANDIDATE_DIRS)
    assert r.returncode == 0 and r.stdout.strip() == ""


def test_old_generation_entries_are_byte_identical_to_pr19():
    old = _git("show", f"{PR19}:src/adp/generator_contracts.py").stdout
    new = (ROOT / "src" / "adp" / "generator_contracts.py").read_text(encoding="utf-8")
    start = old.index('    {"generation": "prompt-contract-v3", "status"')
    tail = 'once the human reviewer accepts the migration plan."},\n'
    block = old[start:old.index(tail) + len(tail)]
    # only the status token of prompt-contract-v3-s changed (CURRENT -> LEGACY, recorded in PROMPT_CONTRACT_TRANSITIONS)
    assert block.replace('"prompt-contract-v3-s", "status": CURRENT', '"prompt-contract-v3-s", "status": LEGACY') in new


def test_revalidation_artifacts_are_reproducible_and_classify_every_candidate(tmp_path, monkeypatch):
    import legacy_candidate_revalidation as LR
    from adp_helpers import RegisteredGlob, registered_era_ref
    # hash-pinned script (canonical-candidate-registry.json): it reads the registered approved revisions and the data tree of their era
    monkeypatch.setattr(LR, "glob", RegisteredGlob())
    real_git, era = LR._git, registered_era_ref()
    monkeypatch.setattr(LR, "_git", lambda *a: real_git(*[era + ":data" if x == "HEAD:data" else x for x in a]))
    # The stored current-contract-gate.json names prompt-contract-v3-t as the CURRENT generation of the time it was produced. It is frozen
    # evidence and is not rewritten for prompt-contract-v3-u. Every other artifact is reproduced byte for byte. For the gate file, the stored
    # generation is checked and the per-candidate verdicts are compared with a run under the real CURRENT generation.
    assert LR.main(["--out", str(tmp_path / "o")]) == 0
    frozen = REVAL / "current-contract-gate.json"
    for f in sorted(REVAL.glob("*.json")):
        if f.name == "candidate-migration-matrix.json":
            # Frozen point-in-time evidence too: it records the gate verdict BLOCK of the 27 LEGACY v3-s candidates. The gate now accepts LEGACY
            # v3-s/v3-t whose instructions, schema and publication contract equal the CURRENT ones, so only the verdict fields may differ.
            old, new = (json.loads(x.read_text(encoding="utf-8")) for x in (f, tmp_path / "o" / f.name))
            drop = lambda r: {k: v for k, v in r.items() if not k.startswith("current_gate_")}  # noqa: E731
            assert [drop(r) for r in old["rows"]] == [drop(r) for r in new["rows"]]
            assert {k: v for k, v in old.items() if k != "rows"} == {k: v for k, v in new.items() if k != "rows"}
            assert {r["current_gate_verdict_as_stored"] for r in new["rows"]} <= {"REVIEW", "PASSED", None, "NOT_APPLICABLE"}, new["rows"][0]
        elif f.name != frozen.name:
            assert (tmp_path / "o" / f.name).read_bytes() == f.read_bytes(), f.name
    old_gate = json.loads(frozen.read_text(encoding="utf-8"))
    new_gate = json.loads((tmp_path / "o" / frozen.name).read_text(encoding="utf-8"))
    assert old_gate["current_generation"] == "prompt-contract-v3-t" and new_gate["current_generation"] == GC.current_prompt_contract()["generation"]
    key = lambda g: [(r["update_id"], r["applies"], [c["id"] for c in r["as_stored"]["block_checks"]] if r["applies"] else None) for r in g["rows"]]  # noqa: E731
    # the stored gate had candidate.prompt_contract as the only BLOCK cause; LEGACY v3-s compatibility removes it, nothing else changes
    assert [(u, a) for u, a, _ in key(old_gate)] == [(u, a) for u, a, _ in key(new_gate)]
    assert all(c == [] for _, a, c in key(new_gate) if a)
    m = json.loads((REVAL / "candidate-migration-matrix.json").read_text(encoding="utf-8"))
    assert m["total_candidates"] == 73 and sum(m["counts"].values()) == 73
    assert {r["class"] for r in m["rows"]} <= set(m["classes"]) and set(m["classes"]) == set(LR.CLASSES)
    gate = json.loads((REVAL / "current-contract-gate.json").read_text(encoding="utf-8"))
    for row in gate["rows"]:
        if row["applies"]:
            assert [c["id"] for c in row["as_stored"]["block_checks"]] == ["candidate.prompt_contract"]  # explained, not excepted
            assert row["stamp_effect"]["changed"] == ["record_hash", "review_digest", "revision_hash"]
    v = json.loads((REVAL / "legacy-verification.json").read_text(encoding="utf-8"))
    assert v["verified"] == v["entries"] == 73 and v["not_verified"] == 0
