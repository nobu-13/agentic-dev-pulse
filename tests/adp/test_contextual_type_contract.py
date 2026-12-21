"""TDC WP2: type contract of claims[].contextual in the Candidate Gate and the Publication Gate (adp.quality.contextual_type_findings).

The site renders contextual.reasoning and contextual.assumed_aws_context as {en, ja} text and maps applicability_conditions and
unverified_items (site/src/lib/validate.ts contextualErrors, site/tests/contextual-types.test.ts). The Candidate Gate used to accept any
shape there, for example a one-item list. Malformed shapes are now a BLOCK (MISSING_LANGUAGE_FIELD) and are never stringified."""
import copy
import glob
import json
import os

import pytest

from adp import publish_check as PC
from adp import quality as Q
from adp import registry as R
from adp import revision_contract as RC

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOC = {"en": "Reasoning text.", "ja": "理由の文です。"}
BAD = {
    "list_of_localized": [LOC],
    "localized_with_list_values": {"en": ["Reasoning text."], "ja": ["理由の文です。"]},
    "object_values": {"en": {"t": 1}, "ja": {"t": 1}},
    "number": 42,
    "boolean": True,
    "null": None,
    "number_values": {"en": 1, "ja": 2},
    "boolean_values": {"en": True, "ja": False},
    "null_values": {"en": None, "ja": None},
    "empty_strings": {"en": "", "ja": " "},
    "plain_string": "Reasoning text.",
    "en_only": {"en": "Reasoning text."},
}


def _sample():
    for p in sorted(glob.glob(os.path.join(ROOT, "docs/ops/phase-1.1-crew-candidates/*/record.candidate.json"))):
        with open(p, encoding="utf-8") as f:
            rec = json.load(f)
        for i, c in enumerate(rec.get("claims") or []):
            if c.get("classification") == "CONTEXTUAL_IMPACT" and isinstance(c.get("contextual"), dict):
                # The stored candidate is a legacy-generation artifact (prompt-contract-v3-s) and stays untouched on disk. This test is about the
                # type contract, so the in-memory copy carries the CURRENT generation stamp, as a candidate written today would.
                from adp import generator_contracts as GC
                rec["source_metadata"]["analysis"]["prompt_contract"] = GC.prompt_contract_stamp(GC.current_prompt_contract())
                return rec, i
    pytest.skip("no candidate with a CONTEXTUAL_IMPACT claim")


def _rec(ctx):
    return {"claims": [{"claim_id": "c-1", "kind": "INFERENCE", "classification": "CONTEXTUAL_IMPACT", "contextual": ctx}]}


def _valid():
    return {"reasoning": dict(LOC), "assumed_aws_context": dict(LOC), "applicability_conditions": [dict(LOC)], "unverified_items": [dict(LOC)]}


def _codes(rec):
    return [(f["code"], f["severity"]) for f in Q.contextual_type_findings(rec)]


def test_valid_contextual_has_no_finding():
    assert Q.contextual_type_findings(_rec(_valid())) == []


@pytest.mark.parametrize("key", Q.CONTEXTUAL_TEXT_KEYS)
@pytest.mark.parametrize("name", sorted(BAD))
def test_text_keys_refuse_every_malformed_shape(key, name):
    ctx = _valid()
    ctx[key] = copy.deepcopy(BAD[name])
    fs = Q.contextual_type_findings(_rec(ctx))
    assert fs and all(f["code"] == "MISSING_LANGUAGE_FIELD" and f["severity"] == "BLOCK" for f in fs)
    assert "contextual.%s" % key in fs[0]["detail"]


@pytest.mark.parametrize("key", Q.CONTEXTUAL_LIST_KEYS)
@pytest.mark.parametrize("name", sorted(BAD))
def test_list_items_refuse_every_malformed_shape(key, name):
    ctx = _valid()
    ctx[key] = [copy.deepcopy(BAD[name])]
    assert _codes(_rec(ctx)) == [("MISSING_LANGUAGE_FIELD", "BLOCK")]


@pytest.mark.parametrize("key", Q.CONTEXTUAL_LIST_KEYS)
@pytest.mark.parametrize("value", [LOC, "x", None, 3, True])
def test_list_keys_must_be_lists(key, value):
    ctx = _valid()
    ctx[key] = copy.deepcopy(value)
    assert _codes(_rec(ctx)) == [("MISSING_LANGUAGE_FIELD", "BLOCK")]


@pytest.mark.parametrize("key", Q.CONTEXTUAL_TEXT_KEYS + Q.CONTEXTUAL_LIST_KEYS)
def test_missing_required_key_is_refused(key):
    ctx = _valid()
    del ctx[key]
    fs = Q.contextual_type_findings(_rec(ctx))
    assert [f["code"] for f in fs] == ["MISSING_LANGUAGE_FIELD"] and "is missing" in fs[0]["detail"]


def test_allowed_omissions_stay_allowed():
    # no contextual at all on a CONTEXTUAL_IMPACT claim: REVIEW (AWS_RELEVANCE_WEAK) only, not a type BLOCK
    rec = {"claims": [{"claim_id": "c-1", "kind": "INFERENCE", "classification": "CONTEXTUAL_IMPACT", "basis": "b"}]}
    assert Q.contextual_type_findings(rec) == []
    assert [f["code"] for f in Q.aws_relevance_findings(rec)] == ["AWS_RELEVANCE_WEAK"]
    # empty lists are type-correct; their weakness is the REVIEW finding
    ctx = _valid()
    ctx["applicability_conditions"] = []
    ctx["unverified_items"] = []
    assert Q.contextual_type_findings(_rec(ctx)) == []


@pytest.mark.parametrize("value", [None, [], "x", 1, [_valid()]])
def test_contextual_itself_must_be_an_object(value):
    assert _codes(_rec(value)) == [("MISSING_LANGUAGE_FIELD", "BLOCK")]


def test_never_stringifies_or_mutates():
    ctx = _valid()
    ctx["reasoning"] = [dict(LOC)]
    rec = _rec(ctx)
    before = json.dumps(rec, sort_keys=True)
    assert Q.contextual_type_findings(rec)
    assert json.dumps(rec, sort_keys=True) == before


def test_claim_text_with_list_values_is_a_block_not_an_exception():
    rec = {"summary": {"en": ["x"], "ja": ["y"]}, "claims": [{"claim_id": "c-1", "kind": "FACT", "text": {"en": 1, "ja": True}}]}
    fs = Q.language_field_findings(rec)
    assert {(f["where"], f["code"]) for f in fs} >= {("summary", "MISSING_LANGUAGE_FIELD"), ("c-1", "MISSING_LANGUAGE_FIELD")}


def test_phase11_findings_carry_the_type_block():
    ctx = _valid()
    ctx["assumed_aws_context"] = ["one item"]
    assert ("MISSING_LANGUAGE_FIELD", "BLOCK") in [(f["code"], f["severity"]) for f in Q.phase11_findings(_rec(ctx))]


# --- end to end through the real gates ---------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def reg():
    return R.Registry.load()


def _resealed(parent, mutate):
    """A forged candidate: the malformed record re-sealed through the regular revision path, so digest and edit marker are consistent and only
    the type contract can catch it."""
    m = copy.deepcopy(parent)
    mutate(m)
    return RC.apply_revision_marker(parent, m, [], generation_path=RC.AGENT_GENERATED)


@pytest.mark.parametrize("key,value", [("reasoning", "list"), ("assumed_aws_context", "list"), ("reasoning", "number"),
                                       ("assumed_aws_context", "null"), ("applicability_conditions", "object")])
def test_candidate_gate_blocks_a_resealed_malformed_candidate(reg, key, value):
    rec, i = _sample()
    assert RC.run_gate_on([rec], reg)["verdict"] in ("PASS", "REVIEW")

    def mutate(m):
        c = m["claims"][i]["contextual"]
        c[key] = {"list": [c[key]], "number": 7, "null": None, "object": {"en": "x", "ja": "y"}}[value]

    g = RC.run_gate_on([_resealed(rec, mutate)], reg)
    assert g["verdict"] == "BLOCK"
    failed = [c for c in g["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]
    assert [c["id"] for c in failed] == ["phase11.missing_language_field"], failed
    assert "contextual.%s" % key in failed[0]["detail"]


def test_generate_revision_does_not_proceed_with_a_malformed_candidate(reg):
    rec, i = _sample()

    def mutate(m):
        m["claims"][i]["contextual"]["reasoning"] = [m["claims"][i]["contextual"]["reasoning"]]

    m = copy.deepcopy(rec)
    mutate(m)
    # a change to contextual alone is NO_CHANGE for the revision contract; a real edit also changes the claim text
    m["claims"][i]["text"] = {"en": m["claims"][i]["text"]["en"] + " (edited)", "ja": m["claims"][i]["text"]["ja"] + "(編集)"}
    res = RC.generate_revision(rec, m, ["D-901"], {"D-901": "negative test (TDC WP2)"}, reg, generation_path=RC.HAND_EDITED)
    assert res["proceed"] is False
    assert res["revision"]["verification"]["verdict"] == "BLOCK"


def test_publication_gate_refuses_the_same_shape(reg):
    rec, i = _sample()
    m = copy.deepcopy(rec)
    m["claims"][i]["contextual"]["reasoning"] = [m["claims"][i]["contextual"]["reasoning"]]
    errs = []
    PC._check_phase11(m, PC.review_digest(m), reg, lambda code, detail: errs.append((code, detail)))
    assert ("PHASE11_MISSING_LANGUAGE_FIELD" in [c for c, _ in errs]), errs
    # and the unchanged candidate has no such error
    ok = []
    PC._check_phase11(rec, PC.review_digest(rec), reg, lambda code, detail: ok.append(code))
    assert "PHASE11_MISSING_LANGUAGE_FIELD" not in ok


def test_all_27_candidates_and_34_approved_records_pass_the_type_contract():
    paths = glob.glob(os.path.join(ROOT, "docs/ops/phase-1.1-crew-candidates/*/record.candidate.json"))
    assert len(paths) == 27
    for p in paths:
        with open(p, encoding="utf-8") as f:
            assert Q.contextual_type_findings(json.load(f)) == [], p
    approved = glob.glob(os.path.join(ROOT, "data/site-data/updates/*.json"))
    from adp_helpers import aidlc_ids
    assert len(aidlc_ids()) == 34  # the AI-DLC approved records; any other package's approved record must pass the same contract
    assert len(approved) >= 34
    for p in approved:
        with open(p, encoding="utf-8") as f:
            assert Q.contextual_type_findings(json.load(f)["record"]) == [], p


@pytest.mark.parametrize("value", [[LOC], "text", 3, True])
def test_full_candidate_gate_blocks_a_malformed_contextual_object_without_an_exception(reg, value):
    """TDC CR-3: other gate checks read contextual too; a non-object must give the structured BLOCK, never an AttributeError."""
    rec, i = _sample()

    def mutate(m):
        m["claims"][i]["contextual"] = copy.deepcopy(value)

    assert Q.aws_relevance_findings(_resealed(rec, mutate)) is not None
    g = RC.run_gate_on([_resealed(rec, mutate)], reg)
    assert g["verdict"] == "BLOCK"
    assert "phase11.missing_language_field" in [c["id"] for c in g["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]
