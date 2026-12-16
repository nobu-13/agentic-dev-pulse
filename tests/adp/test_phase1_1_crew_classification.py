import json
import subprocess
import sys
from pathlib import Path

import pytest

from adp import crew_classification as CC

ROOT = Path(__file__).resolve().parents[2]
HAND = ROOT / "docs" / "handoff" / "phase-1.1-crew"
PKG = HAND / "claim-work-packages"


def _ch(field, before, after, cid="c-1"):
    return {"where": "claim", "claim_id": cid, "field": field, "before": before, "after": after}


def _txt(en, ja):
    return {"en": en, "ja": ja}


def _cls(changes, kind="FACT", cid="specific-changes-1", reasons=("JA_ONLY_TEXT_CHANGE",)):
    return CC.classify_deterministic("u", cid, changes, kind, list(reasons))


# ---- classification rules ------------------------------------------------------------------------------------------------------------------
def test_register_only_change_is_sampled():
    r = _cls([_ch("text", _txt("A.", "設定を保存する。"), _txt("A.", "設定を保存します。"))])
    assert r["class"] == CC.STYLE_SAMPLE and r["style_class"] == CC.STYLE_REGISTER and r["technical_categories"] == []


def test_notation_only_change_is_sampled():
    r = _cls([_ch("text", _txt("A.", "ひとつの手順に従います。"), _txt("A.", "1つの手順に従います。"))])
    assert r["class"] == CC.STYLE_SAMPLE and r["style_class"] == CC.STYLE_NOTATION
    r = _cls([_ch("text", _txt("A.", "あなたが実行します。"), _txt("A.", "利用者が実行します。"))])
    assert r["class"] == CC.STYLE_SAMPLE


@pytest.mark.parametrize("before,after", [
    ("複数選択式の選択肢を表示します。", "選択式の質問の選択肢を表示します。"),   # terminology
    ("Guard Policy は off です。", "Guard Policy は strict です。"),               # identifier changed
    ("承認は必要です。", "承認は必要ありません。"),                                  # negation added
    ("起動します。", "起動します(対象は CI のみ)。"),                              # condition added
])
def test_wording_identifier_or_condition_change_is_evidence_check(before, after):
    r = _cls([_ch("text", _txt("A.", before), _txt("A.", after))])
    assert r["class"] == CC.EVIDENCE_CHECK_ALL and CC.TECHNICAL_MEANING in r["technical_categories"]


def test_english_text_change_is_evidence_check():
    r = _cls([_ch("text", _txt("A.", "あ。"), _txt("B.", "あ。"))])
    assert r["class"] == CC.EVIDENCE_CHECK_ALL


def test_removed_claim_is_evidence_check():
    r = _cls([_ch("claim", {"x": 1}, None)], reasons=("REMOVED",))
    assert r["class"] == CC.EVIDENCE_CHECK_ALL and CC.TECHNICAL_MEANING in r["technical_categories"]


def test_hand_written_semantic_item_is_evidence_check():
    r = _cls([_ch("text", _txt("A.", "あ。"), _txt("A.", "あ。"))], reasons=("SEMANTIC_ITEM_OFFICIAL_CHECK_CONFIRMED",))
    assert r["class"] == CC.EVIDENCE_CHECK_ALL and CC.HAND_WRITTEN in r["technical_categories"]


def test_inference_basis_is_evidence_check():
    r = _cls([_ch("basis_i18n", None, _txt("b", "根拠"))], kind="INFERENCE", reasons=("METADATA_ONLY",))
    assert r["class"] == CC.EVIDENCE_CHECK_ALL
    assert {CC.KIND_STATE, CC.HAND_WRITTEN} <= set(r["technical_categories"])


@pytest.mark.parametrize("field,cat", [("kind", CC.KIND_STATE), ("evidence_refs", CC.EVIDENCE_REF), ("scope", CC.APPLICABILITY),
                                       ("classification", CC.APPLICABILITY), ("unknown_reason", CC.KIND_STATE)])
def test_each_technical_field_maps_to_its_category(field, cat):
    r = _cls([_ch(field, "a", "b")])
    assert r["class"] == CC.EVIDENCE_CHECK_ALL and cat in r["technical_categories"]


def test_applicability_and_safety_topics_are_tagged_when_changed():
    changes = [_ch("text", _txt("A.", "あ。"), _txt("B.", "あ。"))]
    assert CC.APPLICABILITY in _cls(changes, cid="applicability-2")["technical_categories"]
    assert CC.SAFETY in _cls(changes, cid="security-considerations-1")["technical_categories"]
    safety = [_ch("text", _txt("Plan Approval is off.", "あ。"), _txt("Plan Approval is on.", "あ。"))]
    assert CC.SAFETY in _cls(safety)["technical_categories"]


def test_register_only_edit_to_safety_or_applicability_claim_is_all_item():
    reg = [_ch("text", _txt("A.", "設定を保存する。"), _txt("A.", "設定を保存します。"))]
    for cid, cat in (("security-considerations-1", CC.SAFETY), ("applicability-1", CC.APPLICABILITY), ("compatibility-1", CC.APPLICABILITY),
                     ("constraints-2", CC.APPLICABILITY)):
        r = _cls(reg, cid=cid)
        assert r["class"] == CC.EVIDENCE_CHECK_ALL and cat in r["technical_categories"], cid
    word = [_ch("text", _txt("Plan Approval is required.", "承認が必要である。"), _txt("Plan Approval is required.", "承認が必要です。"))]
    assert _cls(word)["class"] == CC.EVIDENCE_CHECK_ALL and CC.SAFETY in _cls(word)["technical_categories"]


# ---- sample and escalation ----------------------------------------------------------------------------------------------------------------
def _style_rows(n_by_update):
    return [{"update_id": u, "claim_id": "c-%d" % i, "class": CC.STYLE_SAMPLE, "style_class": CC.STYLE_REGISTER if i % 2 else CC.STYLE_NOTATION,
             "technical_categories": [], "reason": "x", "triage_reasons": []} for u, n in n_by_update.items() for i in range(n)]


def test_sample_is_seeded_stratified_and_at_least_twenty_percent():
    rows = _style_rows({"u1": 1, "u2": 4, "u3": 11})
    s = CC.draw_sample(rows)
    assert s == CC.draw_sample(list(reversed(rows)))
    per = {u: sum(1 for x in s if x[0] == u) for u in ("u1", "u2", "u3")}
    assert per == {"u1": 1, "u2": 1, "u3": 3}
    assert s != CC.draw_sample(rows, seed="other")


def test_sample_defect_switches_the_style_class_to_every_item():
    rows = _style_rows({"u1": 10, "u2": 10})
    s = CC.draw_sample(rows)
    bad = sorted(s)[0]
    cls = next(r["style_class"] for r in rows if (r["update_id"], r["claim_id"]) == bad)
    new, switched = CC.escalate(rows, s, [bad])
    assert switched == [cls]
    for r in new:
        orig = next(o for o in rows if (o["update_id"], o["claim_id"]) == (r["update_id"], r["claim_id"]))
        assert (r["class"] == CC.EVIDENCE_CHECK_ALL) == (orig["style_class"] == cls)
    same, none = CC.escalate(rows, s, [])
    assert none == [] and same == rows
    with pytest.raises(ValueError):
        CC.escalate(rows, s, [("u9", "zz")])


# ---- Japanese register targets ------------------------------------------------------------------------------------------------------------
def test_plain_sentence_exclusions():
    c = CC.classify_plain_sentence
    t = "設定を保つ。"
    assert c(t, 0, len(t)) is None
    q = "文は「設定を保つ。次へ進む。」と表示されます。"
    assert c(q, q.index("設"), q.index("。") + 1) == CC.EXCLUDE_QUOTE
    assert c("`a`。", 0, 4) == CC.EXCLUDE_CODE
    h = "# 設定を保つ"
    assert c(h, 0, len(h)) == CC.EXCLUDE_HEADING
    n = "対象は一つ"
    assert c(n, 0, len(n)) == CC.EXCLUDE_NOUN
    i = "/aidlc config -v"
    assert c(i, 0, len(i)) == CC.EXCLUDE_IDENT


def test_register_targets_summary_is_consistent():
    cands = {"u": {"claims": [{"claim_id": "a", "kind": "FACT", "text": {"ja": "保つ。使います。一つ"}}]}}
    s, t = CC.japanese_register_targets(cands)
    assert s["plain_form_sentences_total"] == 2 and s["correction_targets"] == 1 and s["excluded"][CC.EXCLUDE_NOUN] == 1
    assert t[0]["sentence"] == "保つ。"


# ---- committed outputs ---------------------------------------------------------------------------------------------------------------------
def _load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def test_committed_classification_covers_all_194_with_a_reason_and_technical_set_is_complete():
    d = _load(HAND / "deterministic-classification.json")
    items = d["items"]
    assert len(items) == 194 and len({(i["update_id"], i["claim_id"]) for i in items}) == 194
    assert all(i["reason"].strip() for i in items)
    for i in items:
        if i["class"] == CC.STYLE_SAMPLE:
            assert i["technical_categories"] == [] and i["style_class"] in (CC.STYLE_REGISTER, CC.STYLE_NOTATION)
        else:
            assert i["class"] == CC.EVIDENCE_CHECK_ALL and i["technical_categories"]
    # every removal, hand-written claim and INFERENCE basis edit is in the all-item set
    for i in items:
        if i["triage_reasons"] in (["REMOVED"], ["SEMANTIC_ITEM_OFFICIAL_CHECK_CONFIRMED"], ["METADATA_ONLY"]):
            assert i["class"] == CC.EVIDENCE_CHECK_ALL
    sample = {(i["update_id"], i["claim_id"]) for i in items if i["sampled"]}
    assert all(i["class"] == CC.STYLE_SAMPLE for i in items if i["sampled"])
    assert sample == CC.draw_sample(items) and d["sample"]["size"] == len(sample) and d["sample"]["state"] == "NOT_VERIFIED"


def test_final_counts_reproduce_586_and_packages_match():
    d = _load(HAND / "deterministic-classification.json")
    c = d["counts"]
    assert c["changed_claims"] == 586 and c["full_reanalysis"] == 64 and c["focused_recheck"] == 328 and c["deterministic_total"] == 194
    assert c["deterministic_evidence_check_all"] + c["deterministic_style"] == 194
    idx = _load(PKG / "index.json")
    assert idx["total_claim_packages"] == 392 + c["deterministic_evidence_check_all"] == c["crew_claim_packages"]
    assert idx["scope_counts"] == {"FULL_REANALYSIS": 64, "FOCUSED_RECHECK": 325, "EVIDENCE_RECHECK": 3 + c["deterministic_evidence_check_all"]}
    assert idx["deterministic_not_packaged"]["count"] == c["deterministic_style"]
    n, promoted = 0, 0
    for f in idx["files"]:
        pk = _load(PKG / Path(f["file"]).name)["packages"]
        assert f["packages"] == len(pk)
        n += len(pk)
        promoted += sum(1 for p in pk if any(q["code"] == "PROMOTED_FROM_DETERMINISTIC" for q in p["problem"]))
    assert n == idx["total_claim_packages"] and promoted == c["deterministic_evidence_check_all"]
    tg = _load(HAND / "semantic-regeneration-targets.json")
    assert tg["totals"]["changed_claims"] == 586 and tg["totals"]["crew_claim_packages"] == n
    assert sum(t["deterministic_claims"] for t in tg["targets"]) == 194


def test_open_findings_carry_a015_a019_57_open_and_8_inference():
    of = _load(PKG / "open-findings.json")
    ids = {f["finding_id"] for f in of["findings"]}
    cr = of["carried"]
    assert len(of["findings"]) == 57 and cr["open_findings"]["count"] == 57 and set(cr["open_findings"]["ids"]) == ids
    assert {"A-015", "A-019"} <= ids and cr["A-015"]["state"] == "NOT_DONE" and cr["A-019"]["state"] == "DEFERRED"
    assert cr["unsupported_inference"]["count"] == 8 and all(c["in_claim_package"] for c in cr["unsupported_inference"]["claims"])
    assert "D-001" in of["awaiting_independent_verification"]["ids"] and "D-001" not in ids


def test_japanese_targets_file_states_the_actual_target_count():
    d = _load(HAND / "japanese-register-targets.json")
    s = d["summary"]
    assert s["plain_form_sentences_total"] == 1615
    assert s["correction_targets"] == len(d["targets"]) == 1615 - sum(s["excluded"].values())
    assert sum(s["by_claim_state"].values()) == s["correction_targets"]


def test_reclassify_script_is_idempotent_with_committed_outputs(monkeypatch, capsys):
    # the script is hash-pinned (provenance); it reads the registered approved revisions, not the merge-gated content updates
    sys.path[:0] = [str(ROOT / "scripts")]
    import phase1_1_crew_reclassify as CR
    from adp_helpers import RegisteredGlob
    monkeypatch.setattr(CR, "glob", RegisteredGlob())
    assert CR.main(["--check"]) in (0, None)
    got = json.loads(capsys.readouterr().out)
    assert got == _load(HAND / "deterministic-classification.json")["counts"]
