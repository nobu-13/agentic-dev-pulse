"""Phase 1.1 WP9: remediation candidates are REVIEW_REQUIRED, unregistered, isolated, and cannot weaken approval-check."""
import copy
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

from adp import approval_check as AC
from adp import publish_check as PC
from adp.util import REPO_ROOT, write_json

sys.path.insert(0, os.path.join(str(REPO_ROOT), "scripts", "_wp9"))
import round1 as R1  # noqa: E402

ROOT = str(REPO_ROOT)
DATA = os.path.join(ROOT, "data")
EVID = os.path.join(ROOT, "docs", "evidence", "phase-1.1", "content-quality-hardening")
MANIFEST = os.path.join(EVID, "article-revision-manifest.json")
BASE = "e2aea21"
JA = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _git(*a):
    return subprocess.run(["git", "-C", ROOT] + list(a), capture_output=True, text=True)


def codes(errs):
    return {c for c, _ in errs}


@pytest.fixture
def data(tmp_path):
    d = tmp_path / "data"
    shutil.copytree(DATA, d)
    return str(d)


def test_official_data_and_prior_evidence_unchanged_since_base():
    if _git("cat-file", "-e", BASE + "^{commit}").returncode != 0:
        pytest.skip("base commit %s is not in this (shallow) clone" % BASE)
    paths = ["data", "docs/approvals", "docs/evidence/phase-0", "docs/evidence/phase-1"]
    d = _git("diff", "--stat", BASE, "--", *paths)
    assert d.stdout.strip() == "", d.stdout
    # untracked files in the same trees count as a change too
    u = _git("ls-files", "--others", "--exclude-standard", "--", *paths)
    assert u.stdout.strip() == "", u.stdout


def test_manifest_lists_all_34_candidates_as_review_required():
    m = rj(MANIFEST)
    official = {i["update_id"] for i in rj(os.path.join(DATA, "site-data", "index.json"))["items"]}
    assert len(official) == 34
    assert {a["update_id"] for a in m["articles"]} == official
    assert m["article_count"] == 34 and m["human_approved"] is False and m["registered"] is False
    assert m["counts"]["reanalyzed"] == 0
    for a in m["articles"]:
        assert a["status"] == "REVIEW_REQUIRED" and a["human_approved"] is False and a["registered"] is False
        for k in ("old_record_hash", "new_record_hash", "old_approved_review_digest", "new_review_digest", "classification", "change_reason", "finding_ids", "evidence", "diff"):
            assert k in a, (a["update_id"], k)
        # an unchanged body (metadata-only) has the same reviewed form; a changed body must have a new digest
        assert (a["new_review_digest"] != a["old_approved_review_digest"]) == a["record_changed"]
        assert any(c in a["classification"] for c in ("renderer_fix", "common_content"))


def test_old_hash_matches_the_approved_record_and_candidate_is_a_separate_revision():
    for a in rj(MANIFEST)["articles"]:
        rec = rj(os.path.join(ROOT, a["approved_record"]))
        assert PC.review_digest(rec) == a["old_record_hash"]
        assert PC.approved_review_digest(rec) == a["old_approved_review_digest"]
        cand = rj(os.path.join(ROOT, a["candidate_record"]))
        assert cand["review_status"] == "REVIEW_REQUIRED"
        assert "approval" not in cand and "publication" not in cand and "human_review" not in cand
        assert PC.review_digest(cand) == a["new_review_digest"]
        assert a["candidate_record"].startswith("docs/evidence/phase-1.1/")
        assert not a["candidate_record"].startswith("data/")


def test_candidates_are_not_in_site_data_or_registry():
    site = os.path.join(DATA, "site-data")
    for f in glob.glob(os.path.join(site, "**", "*.json"), recursive=True):
        text = open(f, encoding="utf-8").read()
        assert "REVIEW_REQUIRED" not in rj(f).get("review_status", "") and "phase1_1_revision" not in text, f
    assert not glob.glob(os.path.join(site, "**", "record.candidate.json"), recursive=True)
    reg = open(os.path.join(ROOT, "docs", "approvals", "registry.json"), encoding="utf-8").read()
    for a in rj(MANIFEST)["articles"]:
        assert a["new_review_digest"] not in reg and a["candidate_record"] not in reg
    assert not any(a for a in glob.glob(os.path.join(DATA, "updates", "*", "*", "*")) if "candidate" in a)


def test_every_english_only_basis_has_a_marked_japanese_draft():
    n = 0
    for a in rj(MANIFEST)["articles"]:
        cand = rj(os.path.join(ROOT, a["candidate_record"]))
        rec = rj(os.path.join(ROOT, a["approved_record"]))
        for c, o in zip(cand.get("claims") or [], rec.get("claims") or []):
            if o.get("basis"):
                n += 1
                # No new facts or evidence. The only text change allowed is a documented round 1 or round 2 literal replacement (scripts/_wp9/round1.py, round2.py),
                # which applies to the English basis in the same way as to the claim text.
                expected = copy.deepcopy({"text": o["text"], "basis": o["basis"]})
                R1.apply_text_fixes(a["update_id"], expected, check=False)
                assert c["basis_i18n"]["en"] == expected["basis"] and JA.search(c["basis_i18n"]["ja"])
                assert c["text"] == expected["text"] and c["evidence_refs"] == o["evidence_refs"]
        if a["claims_ja_basis_added"]:
            rev = cand["source_metadata"]["phase1_1_revision"]
            assert rev["human_approved"] is False and "claims[].basis_i18n.ja" in rev["machine_drafted_fields"]
    assert n == 120


def test_approval_check_still_passes_on_official_data():
    assert AC.check(DATA) == []


def _first_analyzed(data):
    idx = rj(os.path.join(data, "site-data", "index.json"))
    return next(i["update_id"] for i in idx["items"] if i.get("record_kind") != "METADATA_ONLY")


@pytest.mark.parametrize("where", ["record_basis_i18n", "labels_note", "labels_quick_summary", "index_summary", "candidate_swapped_in"])
def test_display_fields_outside_approval_scope_cannot_bypass_approval_check(data, where):
    uid = _first_analyzed(data)
    p = os.path.join(data, "site-data", "updates", uid + ".json")
    d = rj(p)
    if where == "record_basis_i18n":
        c = next(c for c in d["record"]["claims"] if c.get("basis"))
        c["basis_i18n"] = {"en": c["basis"], "ja": "日本語の追加"}
    elif where == "labels_note":
        d["labels"]["analysis"]["note"] = "Edited display note."
    elif where == "labels_quick_summary":
        d["labels"]["analysis"]["quick_summary"][0]["text"]["ja"] = "何もしなくてよい。"
    elif where == "candidate_swapped_in":
        cand = next(rj(os.path.join(ROOT, a["candidate_record"])) for a in rj(MANIFEST)["articles"] if a["update_id"] == uid)
        cand["review_status"] = "APPROVED"
        d["record"] = cand
    if where == "index_summary":
        ip = os.path.join(data, "site-data", "index.json")
        idx = rj(ip)
        next(i for i in idx["items"] if i["update_id"] == uid)["summary"]["ja"] = "表示だけ変更"
        write_json(ip, idx)
    else:
        write_json(p, d)
    assert AC.check(data) != [], where


def test_review_build_data_is_temp_only_and_not_deployable(tmp_path):
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    import phase1_1_review_build as RB
    out = tmp_path / "review-site-data"
    idx = RB.export_review_data(out)
    assert len(idx["items"]) == 34
    assert idx["preview_not_published"] is True and idx.get("published") is not True
    states = {i["review_status"] for i in idx["items"] if i.get("record_kind") != "METADATA_ONLY"}
    assert states == {"REVIEW_REQUIRED"}
    for bad in (os.path.join(ROOT, "data", "site-data"), os.path.join(ROOT, "docs", "x")):
        with pytest.raises(ValueError):
            RB.export_review_data(bad)
    wf = "".join(open(f, encoding="utf-8").read() for f in glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml")))
    assert "phase1_1_review_build" not in wf and "candidates" not in wf


# ---- independent review round 1 ----

def _cands():
    for a in rj(MANIFEST)["articles"]:
        yield a, rj(os.path.join(ROOT, a["candidate_record"])), rj(os.path.join(ROOT, a["approved_record"]))


def test_round1_titles_are_distinct_reader_facing_and_only_in_candidates():
    titles = {}
    for a, cand, rec in _cands():
        if not rec.get("claims"):
            assert cand.get("title") == rec.get("title")  # metadata-only: not changed
            continue
        assert "Main technical changes" not in cand["title"]["en"] and "主な技術的変更" not in cand["title"]["ja"]
        assert cand["title"]["en"].startswith("AI-DLC %s: " % rec["version"]) and cand["title"]["ja"].startswith("AI-DLC %s: " % rec["version"])
        assert cand["title"]["en"] not in titles.values()
        titles[a["update_id"]] = cand["title"]["en"]
        assert "Main technical changes" in rec["title"]["en"]  # the approved record is untouched
    assert len(titles) == 27


def test_round1_aws_classes_withdraw_v215_and_use_not_stated_for_v2114():
    by = {a["update_id"]: cand for a, cand, _ in _cands()}
    c = next(c for c in by["aidlc-release-v2.11.4"]["claims"] if c["claim_id"] == "aws-developer-impact-1")
    assert c["aws_impact_class"] == "NOT_STATED"
    c = next(c for c in by["aidlc-tag-v2.1.5"]["claims"] if c["claim_id"] == "aws-developer-impact-1")
    assert "aws_impact_class" not in c
    for uid in ("aidlc-release-v0.1.7", "aidlc-release-v0.1.8"):
        assert next(c for c in by[uid]["claims"] if c["claim_id"] == "aws-developer-impact-1")["aws_impact_class"] == "UPSTREAM_REPO_CI_CD"


def test_round1_candidates_keep_review_required_and_no_internal_process_words():
    bad = re.compile(r"両エージェント|統合エージェント|統合時の解釈|筆者|私たち|分析者の")
    for a, cand, _ in _cands():
        assert cand["review_status"] == "REVIEW_REQUIRED" and "approval" not in cand and "\u2014" not in json.dumps(cand, ensure_ascii=False)
        assert not bad.search(json.dumps(cand, ensure_ascii=False)), a["update_id"]
        if cand.get("claims"):
            assert cand["source_metadata"]["phase1_1_revision"]["review_round"] == "independent-review-round-4"
            assert cand["source_metadata"]["phase1_1_revision"]["human_approved"] is False


def test_round1_v2110_summary_names_the_guard_policy_default_change():
    cand = next(c for a, c, _ in _cands() if a["update_id"] == "aidlc-release-v2.11.0")
    blob = json.dumps(cand, ensure_ascii=False)
    assert "This lowers the earlier `strict` default of `security-patch` and `infra`." in blob
    assert "Mode: strict" in blob


def _cand(uid):
    return next(c for a, c, _ in _cands() if a["update_id"] == uid)


def _all_text(c):
    return json.dumps({k: v for k, v in c.items() if k not in ("evidence_references",)}, ensure_ascii=False)


def test_round2_intent_delete_key_point_asks_for_attention_not_no_action():
    c = _cand("aidlc-release-v2.12.0")
    qs = [q for q in c["source_metadata"]["analysis"]["quick_summary"] if q["text"]["en"].startswith("`/aidlc intent delete")]
    assert len(qs) == 1 and qs[0]["action_needed"] == "RECOMMENDED"


def test_round2_v2120_uses_missing_or_changed_not_damaged_or_broken():
    c = _cand("aidlc-release-v2.12.0")
    t = _all_text(c)
    assert "壊れた" not in t and "Damaged or modified" not in t and "damaged release files" not in t
    assert "欠けている、または変更された" in t and "Missing or changed release files" in t


def test_round2_v281_separates_the_copilot_and_cursor_failures():
    t = _all_text(_cand("aidlc-release-v2.8.1"))
    assert "hooks were dead" not in t and "hook was dead" not in t and "the dead " not in t
    assert "failClosed" in t and "a different failure" in t


def test_round2_tag_article_jargon_is_explained():
    t11, t13, t17 = (_all_text(_cand("aidlc-tag-v2.1.%d" % n)) for n in (1, 3, 7))
    assert "Compile now auto-seeds" not in t11 and "stage-graph.json (the list of stages the runtime runs)" in t11
    assert "Stop hook (the hook that nudges the agent to keep working)" in t13 and "Stop hook (which nudges the agent to keep working)" in t13
    assert "宙に浮く" not in t17 and "consumes_absent" in t17 and "only if it exists" in t17


def test_round2_v2113_names_the_http_collector_condition_and_has_no_verbless_list():
    t = _all_text(_cand("aidlc-release-v2.11.3"))
    assert "AIDLC_METRICS_ENDPOINT" in t and "CISA lists the bug as exploited in the wild" in t
    assert "unattended runs whose agent installs system packages;" not in t


def test_round2_titles_start_with_a_capital_and_stay_distinct():
    titles = [c["title"]["en"] for a, c, _ in _cands() if c.get("claims")]
    assert len(set(titles)) == 27
    assert not [t for t in titles if t.split(": ", 1)[1][0].islower()]  # a title may start with a digit or a symbol, never a lowercase word


def test_round2_candidate_records_stay_unapproved_and_unregistered():
    for a, c, _ in _cands():
        assert c["review_status"] == "REVIEW_REQUIRED" and "approval" not in c
        assert a["human_approved"] is False and a["registered"] is False


# ---- Independent review round 3 (independent-review-response-r3.md) ----

def _strings(o, skip=("evidence_references", "dual_analysis", "checked_sources", "source_labels")):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in skip:
                yield from _strings(v, skip)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v, skip)
    elif isinstance(o, str):
        yield o


def test_r3_v280_coverage_says_only_the_280_section_was_analyzed():
    blob = _all_text(_cand("aidlc-release-v2.8.0"))
    assert "not in the analyzed CHANGELOG, which holds only the 2.8.0 section" not in blob
    assert "Only the 2.8.0 section of the pinned CHANGELOG was analyzed" in blob and "2.7.2, 2.7.1 and 2.7.0 sections" in blob


def test_r3_v2111_hedge_is_an_unknown_claim_not_part_of_a_fact():
    c = _cand("aidlc-release-v2.11.1")
    by = {x["claim_id"]: x for x in c["claims"]}
    assert "was not verified" not in by["aws-developer-impact-1"]["text"]["en"]
    new = by["aws-developer-impact-4"]
    assert new["kind"] == "UNKNOWN" and new["evidence_refs"] == [] and "was not verified" in new["text"]["en"]


def test_r3_v2112_inference_no_longer_bundles_four_conditions_and_quotes_the_answer():
    c = _cand("aidlc-release-v2.11.2")
    inf = next(x for x in c["claims"] if x["claim_id"] == "aws-developer-impact-3")
    assert "exits 4" not in inf["text"]["en"] and "Stop hook" not in inf["text"]["en"]
    conds = " ".join(x["en"] for x in inf["contextual"]["applicability_conditions"])
    assert "exits 4" in conds and "Stop hook" in conds
    blob = _all_text(c)
    assert "answer keep current" not in blob and 'answer \\"keep current\\"' in blob


def test_r3_v2100_title_has_no_aida_note_and_quick_summary_carries_it():
    c = _cand("aidlc-release-v2.10.0")
    assert "AIDA" in c["title"]["en"] and "(" not in c["title"]["en"] and "(" not in c["title"]["ja"]
    qs = [q["text"]["en"] for q in c["source_metadata"]["analysis"]["quick_summary"] if "AIDA pull-request and issue" in q["text"]["en"]]
    assert qs and "does not say what AIDA stands for" in qs[0]


def test_r3_v216_kiro_hook_label_dangling_phrase_and_v213_advice():
    c = _cand("aidlc-tag-v2.1.6")
    item = next(q for q in c["source_metadata"]["analysis"]["quick_summary"] if q["text"]["en"].startswith("Kiro CLI and Kiro IDE add a preToolUse hook"))
    assert item["action_needed"] == "RECOMMENDED"
    assert "Calling them deliberate" not in _all_text(c)
    assert "use them only for such dry runs" not in _all_text(_cand("aidlc-tag-v2.1.3"))


def test_r3_shell_of_the_harness_files_is_not_called_a_shell():
    for a, cand, _ in _cands():
        blob = " ".join(_strings(cand))
        assert not re.search(r"(dist/<harness>/`?|dist/claude/\.claude/) ?(の)?シェル|古いシェル|ワークスペースシェル|新しいシェルは", blob), a["update_id"]


def test_r3_english_spelling_attribution_and_first_person():
    for a, cand, _ in _cands():
        blob = " ".join(_strings(cand))
        assert not re.search(r"\bBehaviour\b|\bbehaviour\b|\bsummarise\b|\bhonour\b|\bPer the CHANGELOG\b|\bour (interpretation|suggestion|reasoning|judgment)\b|\bFrom this I infer\b", blob), a["update_id"]


def test_r3_ja_titles_do_not_end_without_a_noun():
    for a, cand, _ in _cands():
        if cand.get("title"):
            assert not cand["title"]["ja"].endswith("破壊的"), a["update_id"]


def test_r3_candidate_fix_ids_are_recorded_in_the_revision_block():
    c = _cand("aidlc-release-v2.8.0")
    assert "R3 EN C1" in c["source_metadata"]["phase1_1_revision"]["round3_fixes"]


# ---- Independent review round 4 (independent-review-response-r4.md) ----

def _qs(c):
    return c["source_metadata"]["analysis"]["quick_summary"]


def test_r4_no_pipeline_agent_wording_in_reader_text():
    for a, cand, _ in _cands():
        blob = " ".join(_strings(cand))
        assert not re.search(r"\bboth agents\b|\b[Ii]ntegration agent\b|\bintegration agent's", blob), a["update_id"]


def test_r4_v270_security_states_the_autonomous_mode_gate_skip_with_its_evidence():
    c = _cand("aidlc-release-v2.7.0")
    sec = next(x for x in c["claims"] if x["claim_id"] == "security-considerations-1")
    assert "In autonomous mode the remaining stage gates are skipped" in sec["text"]["en"]
    assert "自律モードは、最終バッチ契約のもとで残りのステージゲートを省略する" in sec["text"]["ja"]
    assert "r5" in sec["evidence_refs"] and any(e["ref_id"] == "r5" for e in c["evidence_references"])
    # r5 is an existing reference of the approved record (cited by another claim): nothing was added to the evidence list
    a_, _, approved = next(t for t in _cands() if t[0]["update_id"] == "aidlc-release-v2.7.0")
    assert any(e["ref_id"] == "r5" for e in approved["evidence_references"])
    assert [e["ref_id"] for e in c["evidence_references"]] == [e["ref_id"] for e in approved["evidence_references"]]


def test_r4_v282_re_confirmation_keeps_its_condition_everywhere():
    c = _cand("aidlc-release-v2.8.2")
    cond = "over a body that already contained the newly excluded divider"
    assert cond in c["summary"]["en"] and cond in _qs(c)[2]["text"]["en"]
    assert any(cond in x["text"]["en"] for x in c["claims"] if x["claim_id"] == "compatibility-1")
    assert "wave-stage" not in c["title"]["en"]
    how = next(x for x in c["claims"] if x["claim_id"] == "how-to-use-2")
    assert "needs to use" not in how["text"]["en"] and "Check any automation" not in _qs(c)[0]["text"]["en"]


def test_r4_v2100_bedrock_fact_does_not_claim_updating_alone_is_safe():
    c = _cand("aidlc-release-v2.10.0")
    blob = _all_text(c)
    assert "updating alone does not move a project to Bedrock" not in blob and "更新しただけでプロジェクトが Bedrock に移ることはありません" not in blob
    comp = next(x for x in c["claims"] if x["claim_id"] == "compatibility-1")
    assert "must be updated" not in comp["text"]["en"] and "更新が必要である" not in comp["text"]["ja"]


def test_r4_action_labels_follow_what_the_item_asks():
    q = {x["text"]["en"]: x["action_needed"] for x in _qs(_cand("aidlc-release-v2.8.0"))}
    assert next(v for k, v in q.items() if k.startswith("2.7.2 workflow records need no migration.")) == "REQUIRED"
    assert next(v for k, v in q.items() if k.startswith("When upgrading from before 2.7.2,")) == "RECOMMENDED"
    item = next(x for x in _qs(_cand("aidlc-tag-v2.2.0")) if x["text"]["en"].startswith("A maintainer `compile` still drops"))
    assert item["action_needed"] == "RECOMMENDED"


def test_r4_v2115_newer_project_means_newer_than_this_computer_and_plugin_sync_has_its_condition():
    c = _cand("aidlc-release-v2.11.5")
    assert "このコンピューターより新しい AI-DLC で設定されたプロジェクトでの `aidlc config`(終了コード 5)" in _qs(c)[0]["text"]["ja"]
    assert "プラグインが入っていないプロジェクトでの plugin sync(終了コード 0)" in _qs(c)[0]["text"]["ja"]
    assert "新しい AI-DLC のプロジェクトを引き下げず" not in c["summary"]["ja"]
    assert "set up by an AI-DLC newer than this computer's" in _qs(c)[0]["text"]["en"]


def test_r4_v213_conversational_exception_has_its_condition():
    c = _cand("aidlc-tag-v2.1.3")
    en = _qs(c)[2]["text"]["en"]
    ja = _qs(c)[2]["text"]["ja"]
    assert "answered without calling the workflow engine" in en and "を呼ばずに応答された場合" in ja


def test_r4_v216_separates_the_two_conditions_and_the_aws_section_names_the_human_turn_condition():
    c = _cand("aidlc-tag-v2.1.6")
    assert "so unattended runs do not deadlock. An empty ledger fails open" in _qs(c)[4]["text"]["en"]
    assert "無人実行がデッドロックしないようになっている。空の台帳" in _qs(c)[4]["text"]["ja"]
    aws = next(x for x in c["claims"] if x["claim_id"] == "aws-developer-impact-1")
    assert "once a HUMAN_TURN has been recorded" in aws["text"]["en"] and "台帳に HUMAN_TURN が一度記録された後は拒否" in aws["text"]["ja"]


def test_r4_v2120_repair_summary_says_added_runtime_files_are_removed():
    c = _cand("aidlc-release-v2.12.0")
    assert "a file you added inside the runtime folder is removed" in c["summary"]["en"]
    assert "runtime フォルダー内に自分で追加したファイルは削除される" in c["summary"]["ja"]


def test_r4_spelling_terms_and_references():
    for a, cand, _ in _cands():
        blob = " ".join(_strings(cand))
        assert not re.search(r"\b(catalogues?|labelled|recognised?|recognises)\b|\bWe infer\b", blob), a["update_id"]
        assert not re.search(r"フィクスチャ|あなた|三つ|AWS の identity|AWS identity ?[\u3040-\u30ff\u4e00-\u9fff]", blob), a["update_id"]
    assert "このリポジトリ自身の" not in _all_text(_cand("aidlc-release-v0.1.7"))
    assert "Conductor(コンダクター)" in _all_text(_cand("aidlc-tag-v2.1.6"))


def test_r4_candidate_fix_ids_are_recorded_in_the_revision_block():
    rev = _cand("aidlc-release-v2.7.0")["source_metadata"]["phase1_1_revision"]
    assert "R4 EN S-1" in rev["round4_fixes"] and "R4 EN S-2" in rev["round4_fixes"]
