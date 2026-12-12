"""Dual-agent optimization: coverage helpers, integration checks, per-role workspaces. Uses the committed WP5 evidence as real data."""
import copy
import json
import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from adp import agentic as AG  # noqa: E402
from adp import coverage as COV  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import integration_checks as IC  # noqa: E402
from adp import workspace as WS  # noqa: E402
from adp.util import utc_now  # noqa: E402

REPO = os.path.join(os.path.dirname(__file__), "..", "..")
WP5 = os.path.join(REPO, "docs", "evidence", "phase-1", "dual-agent", "wp5")
UID = "aidlc-release-v2.11.5"


def load(*parts):
    with open(os.path.join(WP5, *parts), encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def bundle():
    return load("analysis-input", UID + ".json")


# ------------------------------------------------------------------------------------------------ WP1 coverage

def test_unit_table_covers_every_item_unit_and_marks_priority(bundle):
    rows = COV.unit_table(bundle)
    assert len(rows) == 64 and {r["priority"] for r in rows} == {"HIGH", "NORMAL"}
    assert all(r["priority_reasons"] for r in rows if r["priority"] == "HIGH")


def test_priority_is_keyword_based_and_never_marks_plain_text_high():
    assert COV.unit_priority("The doctor now fails with exit code 2 when the file is missing")[0] == "HIGH"
    assert COV.unit_priority("Fixed a typo in the guide page")[0] == "NORMAL"
    assert COV.unit_priority("Small wording change", heading="Breaking changes")[0] == "HIGH"


def test_reference_plan_covers_all_units_and_hashes_match_the_validator(bundle):
    plan = COV.reference_plan(bundle)
    assert sorted(u for p in plan for u in p["unit_ids"]) == sorted(r["unit_id"] for r in COV.unit_table(bundle))
    assert all(p["last_line"] - p["first_line"] + 1 <= 60 for p in plan)
    # a reference built from the plan passes the validator's own reference check
    p = plan[0]
    out = {"evidence": [], "references": [{"ref_id": "r1", "source": "changelog", "first_line": p["first_line"], "last_line": p["last_line"],
                           "range_sha256": p["range_sha256"]}], "fields": {"specific_changes": [{"evidence_refs": ["r1"]}]}}
    errs, texts, meta = AG._check_references(out, bundle, True)
    assert errs == [] and sorted(meta["r1"]["unit_ids"]) == sorted(p["unit_ids"])


def test_reference_plan_respects_a_smaller_span(bundle):
    plan = COV.reference_plan(bundle, max_span=5)
    assert all(p["last_line"] - p["first_line"] + 1 <= 5 for p in plan)
    assert sorted(u for p in plan for u in p["unit_ids"]) == sorted(r["unit_id"] for r in COV.unit_table(bundle))


def test_coverage_report_reproduces_wp5_numbers(bundle):
    final = load("dual-final", UID + ".json")
    rep = COV.coverage_report(final, bundle)
    assert rep["units_total"] == 64 and rep["analysis_coverage"] == {"numerator": 45, "denominator": 64}
    assert rep["minor"] == 6 and rep["not_analyzed"] == 13 and rep["unmapped"] == 0
    assert rep["disposition_coverage"]["numerator"] == 51
    assert rep["quote_chars"] <= rep["quote_budget_chars"] == 1500


def test_budget_excuse_in_a_coverage_reason_is_refused(bundle):
    final = copy.deepcopy(load("dual-final", UID + ".json"))
    final["change_coverage"][1]["reason"] = {"ja": "引用の上限のため分析していません。", "en": "Not analyzed because the quote budget is used up."}
    errs = AG._check_change_coverage(final, bundle, AG.evidence_index(bundle), AG._check_references(final, bundle, True)[2])
    assert any("blames the quote budget" in e for e in errs)


@pytest.mark.parametrize("en", ["No room left in the quote budget.", "Evidence limit reached, so not analyzed.", "Skipped: not enough space for quotes."])
def test_budget_excuse_variants(en):
    assert COV.budget_excuse({"ja": "未分析", "en": en})


def test_legitimate_reasons_are_not_budget_excuses():
    assert not COV.budget_excuse({"ja": "文言のみの変更です。", "en": "Wording change only. No behavior changes."})
    assert not COV.budget_excuse({"ja": "未読", "en": "The related document was not read."})


def test_important_units_not_analyzed_raise_non_blocking_flags(bundle):
    final = load("dual-final", UID + ".json")
    codes = {f["code"] for f in COV.important_unit_flags(final, bundle)}
    assert codes == {"IMPORTANT_UNIT_NOT_ANALYZED", "IMPORTANT_UNIT_MARKED_MINOR"}
    flags = AG.quality_flags(final, bundle)
    assert "IMPORTANT_UNIT_NOT_ANALYZED" in {f["code"] for f in flags}


def test_quote_budget_cap_is_unchanged():
    assert AG.RECORD_QUOTE_BUDGET == 1500


# ------------------------------------------------------------------------------------------------ WP2 integration checks

def _parts():
    integ = load("integration-output", UID + ".json")
    return integ, load("analysis-output-a", UID + ".json"), load("analysis-output-b", UID + ".json"), load("analysis-input", UID + ".json")


def test_review_queue_lists_every_unresolved_item_and_hides_none():
    integ, a, b, bundle = _parts()
    res = IC.build_checks(integ, a, b, integ["final_output"], bundle)
    q = res["review_queue"]
    assert q["counts"]["total"] == len(q["items"]) and q["counts"]["entries_before_grouping"] >= len(q["items"])
    refs = {i["ref"] for i in q["items"]}
    tf = IC.claim_texts(integ["final_output"])
    # every INFERENCE and UNKNOWN final item is in the queue
    assert {c for c, t in tf.items() if t["kind"] in ("INFERENCE", "UNKNOWN")} <= refs
    # P1 items are first
    prios = [i["priority"] for i in q["items"]]
    assert prios == sorted(prios)
    assert any(i["code"] == "UNSUPPORTED_DROPPED" for i in [{"code": c} for it in q["items"] for c in it["codes"]])


def test_queue_shows_unresolved_issue_even_when_minor():
    integ, a, b, bundle = _parts()
    integ = copy.deepcopy(integ)
    e = integ["comparison"][0]
    e.update(classification="CONTRADICTION", severity="MINOR")
    res = IC.build_checks(integ, a, b, integ["final_output"], bundle)
    assert any(e["comparison_id"] == i["ref"] and "CONTRADICTION_MINOR" in i["codes"] for i in res["review_queue"]["items"])


def test_condition_dropped_flag_when_merge_loses_a_condition_word():
    integ, a, b, bundle = _parts()
    integ, a, b = copy.deepcopy(integ), copy.deepcopy(a), copy.deepcopy(b)
    fin = integ["final_output"]
    e = next(x for x in integ["comparison"] if x["a_claims"] and x["final_claim_ids"] and x["resolution"]["status"] == "RESOLVED")
    f, n = e["final_claim_ids"][0].rsplit("-", 1)
    fin["fields"][f.replace("-", "_")][int(n) - 1]["text"]["en"] = "The setting changes."
    for c in e["a_claims"]:
        fa, na = c.rsplit("-", 1)
        a["fields"][fa.replace("-", "_")][int(na) - 1]["text"]["en"] = "The setting changes only when the flag is set unless disabled."
    flags = IC.integration_flags(integ, a, b, fin)
    assert any(x["code"] == "CONDITION_DROPPED" and x["where"] == e["comparison_id"] for x in flags)


def test_agreement_with_different_code_tokens_is_flagged():
    integ, a, b, bundle = _parts()
    integ, a, b = copy.deepcopy(integ), copy.deepcopy(a), copy.deepcopy(b)
    e = next(x for x in integ["comparison"] if x["classification"] == "AGREEMENT")
    fa, na = e["a_claims"][0].rsplit("-", 1)
    fb, nb = e["b_claims"][0].rsplit("-", 1)
    a["fields"][fa.replace("-", "_")][int(na) - 1]["text"]["en"] = "The tool exits with code `2`."
    b["fields"][fb.replace("-", "_")][int(nb) - 1]["text"]["en"] = "The tool exits with code `3`."
    flags = IC.integration_flags(integ, a, b, integ["final_output"])
    assert any(x["code"] == "AGREEMENT_DETAIL_MISMATCH" and x["where"] == e["comparison_id"] for x in flags)


def test_duplicate_final_claims_flagged():
    integ, a, b, bundle = _parts()
    integ = copy.deepcopy(integ)
    items = integ["final_output"]["fields"]["specific_changes"]
    dup = copy.deepcopy(items[0])
    items.append(dup)
    flags = IC.integration_flags(integ, a, b, integ["final_output"])
    assert any(x["code"] == "DUPLICATE_FINAL_CLAIMS" for x in flags)


def test_ja_en_token_mismatch_flagged():
    integ, a, b, bundle = _parts()
    integ = copy.deepcopy(integ)
    it = integ["final_output"]["fields"]["specific_changes"][0]
    it["text"]["en"] += " See `aidlc doctor`."
    flags = IC.integration_flags(integ, a, b, integ["final_output"])
    assert any(x["code"] == "JA_EN_TOKEN_MISMATCH" and x["where"] == "specific-changes-1" for x in flags)


def test_checklist_has_merge_and_contradiction_items():
    ids = [c["item_id"] for c in DU.SEMANTIC_CHECKLIST]
    assert ids[-2:] == ["SC11", "SC12"]
    assert any("merged" in r or "Merge" in r for r in DU.REQUIREMENTS)


def test_old_integration_input_with_ten_items_still_validates_its_checklist():
    inp = {"semantic_checklist": DU.SEMANTIC_CHECKLIST[:10]}
    integ = {"semantic_checklist": [{"item_id": c["item_id"], "answer": "YES"} for c in DU.SEMANTIC_CHECKLIST[:10]]}
    assert DU._check_checklist(integ, inp) == []
    assert DU._check_checklist(integ) != []


# ------------------------------------------------------------------------------------------------ WP3 workspaces

@pytest.fixture
def run(tmp_path):
    out = tmp_path / "out"
    (out / "analysis-input").mkdir(parents=True)
    shutil.copy(os.path.join(WP5, "analysis-input", UID + ".json"), out / "analysis-input" / (UID + ".json"))
    DU.dual_prepare(str(out), utc_now(), "dual-test0001")
    return str(out), str(tmp_path / "ws")


def test_workspaces_hold_only_the_bundle_and_instructions(run):
    out, root = run
    s = WS.prepare_agent_workspaces(out, root, utc_now())
    for role in ("A", "B"):
        files = s["roles"][role]["files"]
        assert set(files) == {"INSTRUCTIONS.md", "agentic-analysis.schema.json", "input/%s.json" % UID, "worksheet/%s.json" % UID}
        assert WS.audit_workspace(os.path.join(root, WS.ROLE_DIRS[role])) == []
    a_dir, b_dir = (os.path.join(root, WS.ROLE_DIRS[r]) for r in ("A", "B"))
    assert a_dir != b_dir and not os.path.exists(os.path.join(a_dir, "analysis-output-b"))
    man = DU.load_manifest(out)
    assert man["runs"]["B"]["run_id"] not in open(os.path.join(a_dir, "ROLE_BRIEF.md")).read()


def test_workspace_root_inside_out_is_refused(run):
    out, _ = run
    with pytest.raises(WS.WorkspaceError):
        WS.prepare_agent_workspaces(out, os.path.join(out, "ws"), utc_now())


def test_workspace_is_built_once(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    with pytest.raises(WS.WorkspaceError):
        WS.prepare_agent_workspaces(out, root, utc_now())


def test_audit_detects_foreign_file_changed_input_and_other_role_marker(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    man = DU.load_manifest(out)
    marker = man["runs"]["B"]["run_id"]
    assert WS.audit_workspace(a_dir, [marker]) == []
    with open(os.path.join(a_dir, "notes-from-b.json"), "w") as f:
        f.write("{}")
    assert any("unknown file" in p for p in WS.audit_workspace(a_dir))
    os.remove(os.path.join(a_dir, "notes-from-b.json"))
    p = os.path.join(a_dir, "input", UID + ".json")
    txt = open(p).read()
    open(p, "w").write(txt.replace("AI-DLC", "AI-DLX", 1))
    assert any("changed after" in x for x in WS.audit_workspace(a_dir))
    open(p, "w").write(txt + " " + marker)
    assert any("marker of another role" in x for x in WS.audit_workspace(a_dir, [marker]))


def test_check_output_is_sanitized_and_bounded(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    res = WS.check_output(a_dir)
    assert res["ok"] is False and "missing" in res["updates"][UID]["errors"][0]
    bad = load("analysis-output-a", UID + ".json")
    bad["fields"]["specific_changes"][0]["evidence_refs"] = ["nope"]
    json.dump(bad, open(os.path.join(a_dir, "output", UID + ".json"), "w"))
    res = WS.check_output(a_dir)
    errs = res["updates"][UID]["errors"]
    assert res["ok"] is False and 0 < len(errs) <= WS.MAX_ERRORS + 1
    assert all(len(e) <= WS.MAX_ERROR_CHARS and "/projects" not in e and "src/adp" not in e for e in errs)
    # the validator feedback for A never contains the other role's run id
    assert DU.load_manifest(out)["runs"]["B"]["run_id"] not in json.dumps(res)


def test_check_output_applies_the_url_rule_of_integration_prepare(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    ws = json.load(open(os.path.join(a_dir, WS.WS_FILE)))
    obj = load("analysis-output-a", UID + ".json")
    obj["run"] = {"run_id": ws["run_id"], "role": "A"}
    obj["input_sha256"] = ws["input_sha256"][UID]
    bundle = json.load(open(os.path.join(a_dir, "input", UID + ".json")))
    path = os.path.join(a_dir, "output", UID + ".json")
    json.dump(obj, open(path, "w"))
    assert WS.check_output(a_dir)["ok"] is True
    obj["fields"]["specific_changes"][0]["text"]["en"] += " Use the `http://` and `https://` schemes."
    assert DU.url_problems(obj, bundle)  # what dual-integration-prepare would refuse
    json.dump(obj, open(path, "w"))
    res = WS.check_output(a_dir)
    assert res["ok"] is False and any(e.startswith("url check:") for e in res["updates"][UID]["errors"])


def test_collect_copies_only_after_audit(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    with pytest.raises(WS.WorkspaceError):
        WS.collect_output(out, root, "A")  # no output yet
    shutil.copy(os.path.join(WP5, "analysis-output-a", UID + ".json"), os.path.join(a_dir, "output", UID + ".json"))
    res = WS.collect_output(out, root, "A")
    assert res["copied"] == [UID] and os.path.isfile(os.path.join(out, "analysis-output-a", UID + ".json"))
    assert not os.listdir(os.path.join(out, "analysis-output-b"))
    open(os.path.join(a_dir, "extra.txt"), "w").write("x")
    with pytest.raises(WS.WorkspaceError):
        WS.collect_output(out, root, "A")


def test_brief_separates_enforced_from_instruction_only(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    brief = open(os.path.join(root, "agent-A", "ROLE_BRIEF.md")).read()
    assert "Enforced by the operator's tooling" in brief and "Instruction only" in brief
    assert "access_token" in brief and "/tmp" in brief
    assert "full isolation" not in brief.lower() or "not" in brief.lower()


def test_broad_reference_is_reported_and_flagged(bundle):
    plan = COV.reference_plan(bundle)
    p = max(plan, key=lambda q: len(q["unit_ids"]))
    assert len(p["unit_ids"]) > COV.BROAD_REF_UNITS
    out = {"evidence": [], "references": [{"ref_id": "r1", "source": "changelog", "first_line": p["first_line"], "last_line": p["last_line"],
                                           "range_sha256": p["range_sha256"]}],
           "fields": {"specific_changes": [{"kind": "FACT", "text": {"ja": "x", "en": "x"}, "evidence_refs": ["r1"]}]}}
    rep = COV.coverage_report(out, bundle)
    assert rep["analysis_coverage"]["numerator"] == len(p["unit_ids"])
    assert sorted(rep["reference_breadth"]["units_cited_only_via_broad_reference"]) == sorted(p["unit_ids"])
    assert "BROAD_REFERENCE_COVERAGE" in {f["code"] for f in COV.important_unit_flags(out, bundle)}
    narrow = COV.reference_plan(bundle, max_span=3)[0]
    out["references"][0].update(first_line=narrow["first_line"], last_line=narrow["last_line"], range_sha256=narrow["range_sha256"])
    assert COV.coverage_report(out, bundle)["reference_breadth"]["units_cited_only_via_broad_reference"] == []


def test_backfill_section_link_uses_the_snapshot_hash_of_real_wp5_data():
    """The pilot found that backfill-complete compared two unrelated hashes. The link is the fixed commit and the section hash."""
    from adp import backfill as BF
    snap = json.load(open(os.path.join(REPO, "docs", "evidence", "phase-1", "dual-agent", "inventory", "aidlc-inventory-snapshot.json")))
    v = next(x for x in snap["versions"] if x["version"] == "v2.11.5")
    bundle = load("analysis-input", UID + ".json")
    item = {"commit_sha": v["commit_sha"], "section_sha256": v["section"]["section_sha256"]}
    assert BF.section_sha256_of_bundle(bundle) == v["section"]["section_sha256"]
    assert BF.bundle_link_problems(bundle, item) == []
    assert BF.bundle_link_problems(bundle, dict(item, commit_sha="0" * 40))
    assert BF.bundle_link_problems(bundle, dict(item, section_sha256="0" * 64))
    assert BF.bundle_link_problems(bundle, {"commit_sha": v["commit_sha"]})


def test_backfill_init_stores_the_section_hash():
    from adp import backfill as BF
    snap = json.load(open(os.path.join(REPO, "docs", "evidence", "phase-1", "dual-agent", "inventory", "aidlc-inventory-snapshot.json")))
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        st = BF.init_state(d, snap, utc_now(), "x" * 64, ["v2.11.5", "v0.1.0"])
    by = {i["version"]: i for i in st["items"].values()}
    assert by["v2.11.5"]["section_sha256"] == next(x for x in snap["versions"] if x["version"] == "v2.11.5")["section"]["section_sha256"]
    assert by["v0.1.0"]["section_sha256"] is None


def test_backfill_init_never_overwrites_an_existing_state(tmp_path):
    """Found in the pilot: a second backfill-init reset DONE items to PENDING (duplicate analysis)."""
    from adp import backfill as BF
    snap = json.load(open(os.path.join(REPO, "docs", "evidence", "phase-1", "dual-agent", "inventory", "aidlc-inventory-snapshot.json")))
    wd = str(tmp_path / "bf")
    st = BF.init_state(wd, snap, utc_now(), "x" * 64, ["v2.11.5"])
    k = next(iter(st["items"]))
    st["items"][k]["status"] = "DONE"
    BF.save_state(wd, st)
    with pytest.raises(BF.BackfillError):
        BF.init_state(wd, snap, utc_now(), "x" * 64, ["v2.11.5"])
    assert BF.load_state(wd)["items"][k]["status"] == "DONE"


def test_long_verbatim_claim_is_flagged_and_a_paraphrase_is_not(bundle):
    final = copy.deepcopy(load("dual-final", UID + ".json"))
    idx = AG.evidence_index(bundle)
    _, txt, _ = AG._check_references(final, bundle, True)
    claims = IC.claim_texts(final)
    # take the first FACT claim with a reference and replace its en text by 260 characters copied from its cited text
    cid = next(c for c, t in claims.items() if t["kind"] == "FACT" and final["fields"][c.rsplit("-", 1)[0].replace("-", "_")][int(c.rsplit("-", 1)[1]) - 1].get("evidence_refs"))
    fld, n = cid.rsplit("-", 1)
    item = final["fields"][fld.replace("-", "_")][int(n) - 1]
    src = " ".join(txt.get(r) or (idx.get(r) or {}).get("text") or "" for r in item["evidence_refs"])
    item["text"]["en"] = src[:260]
    flags = COV.verbatim_flags(final, bundle, IC.claim_texts(final), txt, idx)
    assert flags and flags[0]["code"] == "VERBATIM_RUN_OVER_QUOTE_LIMIT" and cid in flags[0]["detail"]
    item["text"]["en"] = "A short paraphrase that shares no long run with the source line."
    assert not any(cid in f["detail"] for f in COV.verbatim_flags(final, bundle, IC.claim_texts(final), txt, idx))
    assert COV.longest_verbatim_run("abc def ghi", "xx def gh yy") == 7


def test_agent_check_warns_about_long_verbatim_runs_without_blocking(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    obj = load("analysis-output-a", UID + ".json")
    ws = json.load(open(os.path.join(a_dir, WS.WS_FILE)))
    obj["run"] = {"run_id": ws["run_id"], "role": "A"}
    obj["input_sha256"] = ws["input_sha256"][UID]
    bundle = json.load(open(os.path.join(a_dir, "input", UID + ".json")))
    idx = AG.evidence_index(bundle)
    _, txt, _ = AG._check_references(obj, bundle, True)
    claims = AG._claim_texts_en(obj)
    cid = next(c for c, t in claims.items() if t["kind"] == "FACT" and obj["fields"][c.rsplit("-", 1)[0].replace("-", "_")][int(c.rsplit("-", 1)[1]) - 1].get("evidence_refs"))
    fld, n = cid.rsplit("-", 1)
    item = obj["fields"][fld.replace("-", "_")][int(n) - 1]
    src = " ".join(txt.get(r) or (idx.get(r) or {}).get("text") or "" for r in item["evidence_refs"])
    item["text"]["en"], item["text"]["ja"] = src[:260], "変更: " + src[:260]
    expected = COV.longest_verbatim_run(src[:260], src)
    json.dump(obj, open(os.path.join(a_dir, "output", UID + ".json"), "w"))
    res = WS.check_output(a_dir)
    hits = [w for w in res["updates"][UID]["warnings"] if w.startswith("VERBATIM_RUN_OVER_QUOTE_LIMIT")]
    assert res["ok"] is True and expected > 200, res["updates"][UID]["errors"]
    assert len(hits) == 2 and all(cid in w and str(expected) in w and len(w) < 200 for w in hits)
    assert {" en " in w for w in hits} == {True, False}
    # the same number as the Gate flag
    assert str(expected) in COV.verbatim_flags(obj, bundle, AG._claim_texts_en(obj), txt, idx)[0]["detail"]
    item["text"]["en"], item["text"]["ja"] = "A short paraphrase that shares no long run with the source line.", "出典の行と長く重ならない短い言い換え。"
    json.dump(obj, open(os.path.join(a_dir, "output", UID + ".json"), "w"))
    assert not [w for w in WS.check_output(a_dir)["updates"][UID]["warnings"] if w.startswith("VERBATIM")]


def test_estimate_prefers_reported_agent_seconds_over_replay_elapsed():
    from adp import backfill as BF
    it = {"status": "DONE", "tier": "STANDARD", "elapsed_seconds": 1, "credits": {"status": "NOT_MEASURED"}, "agent_seconds": {"status": "REPORTED", "value": 262}}
    it2 = {"status": "DONE", "tier": "DETAILED", "elapsed_seconds": 2, "credits": {"status": "NOT_MEASURED"}, "agent_seconds": {"status": "REPORTED", "value": 645}}
    est = BF.estimate({"items": {"a": it, "b": it2}})
    assert est["wall_seconds"]["mean_per_version"] == (262 + 645) / 2


# ------------------------------------------------------------------------------------------------ review round 1 fixes

def test_record_ingested_before_integration_checks_still_passes_delivery_verification(tmp_path):
    import test_adp_dual as T
    f = T.full(tmp_path)
    f.ingest()
    rec = T.read_json(os.path.join(f.out, "run", "updates", f.uid + ".json"))
    assert "integration_checks" in rec["source_metadata"]["dual_analysis"]
    assert DU.delivery_problems(f.out, f.uid, rec, expect_dual=True) == []
    old = copy.deepcopy(rec)
    del old["source_metadata"]["dual_analysis"]["integration_checks"]
    assert DU.delivery_problems(f.out, f.uid, old, expect_dual=True) == []          # an older record is still verified on everything else
    forged = copy.deepcopy(old)
    forged["source_metadata"]["dual_analysis"]["comparison_counts"]["AGREEMENT"] += 1
    assert DU.delivery_problems(f.out, f.uid, forged) == ["DUAL_SUMMARY_MISMATCH"]
    tampered = copy.deepcopy(rec)
    tampered["source_metadata"]["dual_analysis"]["integration_checks"]["review_queue"]["items"] = []
    assert DU.delivery_problems(f.out, f.uid, tampered) == ["DUAL_SUMMARY_MISMATCH"]  # a present block must match


def test_collect_refuses_symlink_directory_and_extra_files_in_output(run):
    out, root = run
    WS.prepare_agent_workspaces(out, root, utc_now())
    a_dir = os.path.join(root, WS.ROLE_DIRS["A"])
    secret = os.path.join(root, "not-an-output.json")
    open(secret, "w").write("{}")
    os.symlink(secret, os.path.join(a_dir, "output", UID + ".json"))
    with pytest.raises(WS.WorkspaceError):
        WS.collect_output(out, root, "A")
    assert not os.listdir(os.path.join(out, "analysis-output-a"))
    os.remove(os.path.join(a_dir, "output", UID + ".json"))
    shutil.copy(os.path.join(WP5, "analysis-output-a", UID + ".json"), os.path.join(a_dir, "output", UID + ".json"))
    open(os.path.join(a_dir, "output", "scratch.txt"), "w").write("x")
    with pytest.raises(WS.WorkspaceError):
        WS.collect_output(out, root, "A")
    os.remove(os.path.join(a_dir, "output", "scratch.txt"))
    assert WS.collect_output(out, root, "A")["copied"] == [UID]


@pytest.mark.parametrize("en", [
    "Not analyzed: the related document was not read.",
    "Wording change only. No behavior changes.",
    "The change is limited to the documentation pages.",
    "Internal refactoring with no user-visible effect; no evidence is needed.",
    "Test-only change in the harness folder.",
    "The release notes space is unchanged; this is a typo fix."])
def test_legitimate_reasons_are_not_refused_as_budget_excuses(en):
    assert not COV.budget_excuse({"ja": "対象外です。", "en": en})


def test_coverage_inflation_flags_are_in_the_second_review_priority():
    integ, a, b, bundle = _parts()
    flags = [{"code": "BROAD_REFERENCE_COVERAGE", "where": "references", "detail": "x"}, {"code": "VERBATIM_RUN_OVER_QUOTE_LIMIT", "where": "claims", "detail": "y"}]
    q = IC.review_queue(integ, integ["final_output"], bundle, [], flags, None)
    by_ref = {i["ref"]: i for i in q["items"]}
    assert by_ref["references"]["priority"] == "P2" and by_ref["claims"]["priority"] == "P2"
