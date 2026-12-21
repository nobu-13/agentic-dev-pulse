"""Phase 1.1 WP9: remediation candidates are REVIEW_REQUIRED, unregistered, isolated, and cannot weaken approval-check."""
import copy
import glob
import json
import os
import re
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
    # the WP9 checks concern the registered approvals, so they run on the data of the registered revision era (adp_helpers)
    from adp_helpers import registered_era_data
    return registered_era_data(tmp_path)


# Tree IDs of these paths at the base commit e2aea21. Pinned so the check needs no history, no fetch and cannot skip in a shallow clone.
BASE_TREE_IDS = {
    "data": "79f51a892b2b4068a7b282eee72931156545cd63",
    "docs/approvals": "2e9a2aba5d366d5b99c8bae174d3f7296e718c08",
    "docs/evidence/phase-0": "1aa4e13eaba9dcf632cce27aad56426dc78742e0",
    "docs/evidence/phase-1": "5bae4f4640c55a7dcf4e83664269b72c7f29d099",
}


def test_official_data_and_prior_evidence_unchanged_since_base():
    from adp_helpers import data_changes_beyond_content_updates, registered_era_tree
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    assert registered_era_tree() == BASE_TREE_IDS["data"] and data_changes_beyond_content_updates() == []
    paths = [p for p in BASE_TREE_IDS if p != "data"]
    for path in paths:
        tree = BASE_TREE_IDS[path]
        r = _git("rev-parse", "HEAD:" + path)
        assert r.returncode == 0 and r.stdout.strip() == tree, (path, r.stdout, r.stderr)
    d = _git("diff", "--stat", "HEAD", "--", *paths)
    assert d.returncode == 0 and d.stdout.strip() == "", d.stdout
    # untracked files in the same trees count as a change too
    u = _git("ls-files", "--others", "--exclude-standard", "--", *paths)
    assert u.stdout.strip() == "", u.stdout


def test_manifest_lists_all_34_candidates_as_review_required():
    m = rj(MANIFEST)
    official = {i["update_id"] for i in rj(os.path.join(DATA, "site-data", "index.json"))["items"] if i.get("package") == "aidlc"}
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


def test_candidates_are_not_in_site_data_or_registry(data):
    # Until the final publication closure (FEAT-004) published the canonical candidates as merge-gated content updates, no WP9
    # candidate was in the site data; the registry never holds one.
    site = os.path.join(data, "site-data")
    for f in glob.glob(os.path.join(site, "**", "*.json"), recursive=True):
        text = open(f, encoding="utf-8").read()
        assert "REVIEW_REQUIRED" not in rj(f).get("review_status", "") and "phase1_1_revision" not in text, f
    assert not glob.glob(os.path.join(site, "**", "record.candidate.json"), recursive=True)
    reg = open(os.path.join(ROOT, "docs", "approvals", "registry.json"), encoding="utf-8").read()
    for a in rj(MANIFEST)["articles"]:
        assert a["new_review_digest"] not in reg and a["candidate_record"] not in reg
    assert not any(a for a in glob.glob(os.path.join(DATA, "updates", "*", "*", "*")) if "candidate" in a)
    assert not any(a for a in glob.glob(os.path.join(data, "updates", "*", "*", "*")) if "candidate" in os.path.relpath(a, data))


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
            assert cand["source_metadata"]["phase1_1_revision"]["review_round"] == "independent-review-round-6"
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


# ---- Round 5 (independent-review-response-r5.md) ----

def _claims(c):
    return {x["claim_id"]: x for x in c["claims"]}


def _sections(c):
    return c["source_metadata"]["analysis"]["sections"]


def test_r5_v2110_states_the_removed_confirmation_and_windows_change_in_summary_key_point_and_security():
    c = _cand("aidlc-release-v2.11.0")
    assert "no longer ask `[y/N]` before they remove anything" in c["summary"]["en"] and "install.ps1" in c["summary"]["en"]
    assert "`[y/N]` の確認をしなくなった" in c["summary"]["ja"]
    cl = _claims(c)
    assert "proceed with no `[y/N]` question" in cl["security-considerations-5"]["text"]["en"] and cl["security-considerations-5"]["evidence_refs"] == ["r13"]
    assert "warns and asks instead of refusing" in cl["security-considerations-6"]["text"]["en"] and "e25" in cl["security-considerations-6"]["evidence_refs"]
    assert _sections(c)["security_considerations"][-2:] == ["security-considerations-5", "security-considerations-6"]
    qs = _qs(c)[-1]
    assert qs["claim_ids"] == ["security-considerations-5", "security-considerations-6"] and "Two confirmations changed." in qs["text"]["en"]
    refs = {e["ref_id"] for e in c["evidence_references"]}
    assert all(r in refs for x in ("security-considerations-5", "security-considerations-6") for r in cl[x]["evidence_refs"])


def test_r5_added_claims_are_listed_in_their_section_so_the_page_renders_them():
    """The round 3 claim of v2.11.1 was appended to the claims but not to the section list, so no page showed it."""
    c = _cand("aidlc-release-v2.11.1")
    assert "aws-developer-impact-4" in _sections(c)["aws_developer_impact"]
    for a, cand, _ in _cands():
        if cand.get("claims"):
            listed = {i for ids in _sections(cand).values() for i in ids}
            assert {x["claim_id"] for x in cand["claims"]} <= listed, a["update_id"]


def test_r5_v2120_repos_json_key_point_says_what_to_do():
    qs = _qs(_cand("aidlc-release-v2.12.0"))[5]["text"]
    blob = " ".join(x["text"]["en"] + x["text"]["ja"] for x in _qs(_cand("aidlc-release-v2.12.0")))
    assert "change scripts that read `./repos.json` to read `aidlc/repos.json`" in blob and "aidlc/repos.local.json" in blob
    assert "`aidlc/repos.json` を読むこと。" not in blob
    assert qs is not None


def test_r5_v280_does_not_say_provenance_steps_are_absent_from_the_changelog():
    blob = _all_text(_cand("aidlc-release-v2.8.0"))
    assert "are not described in the CHANGELOG and cannot be determined here" not in blob
    assert "2.7.2 section of the same pinned CHANGELOG (lines 13 to 20)" in blob and "13〜20 行目" in blob


def test_r5_v1_0_1_absence_reading_is_an_inference_with_a_basis():
    c = _claims(_cand("aidlc-release-v1.0.1"))["applicability-2"]
    assert c["kind"] == "INFERENCE" and c["basis"] and c["basis_i18n"]["ja"] and "not a statement that nothing breaks" in c["text"]["en"]


def test_r5_v2613_express_key_point_names_disabled_reviewers_and_is_not_no_action():
    item = [q for q in _qs(_cand("aidlc-tag-v2.6.18")) if q["text"]["en"].startswith("The new `express` scope")][0]
    assert "reviewers, Unit DAGs, skeleton ceremony and swarm dispatch are disabled" in item["text"]["en"] and item["action_needed"] == "RECOMMENDED"
    assert "is a lightweight route with reviewers" not in _all_text(_cand("aidlc-tag-v2.6.18"))


def test_r5_v213_keeps_the_not_for_a_real_run_warning_and_one_account_of_the_cap():
    blob = _all_text(_cand("aidlc-tag-v2.1.3"))
    assert blob.count("so they are not for a real run") >= 2 and "実際の実行には使わない" in blob
    assert "allows at most 2 nudges" not in blob and "released after one nudge" in blob


def test_r5_japanese_uses_deterministic_term_and_explains_new_starvation():
    for a, cand, _ in _cands():
        assert "決定的" not in _all_text(cand), a["update_id"]
    ja = _all_text(_cand("aidlc-tag-v2.2.0"))
    assert "NEW の入力不足" not in ja and "「NEW starvation」" in ja and "CHANGELOG はこの語句を定義していない" in ja
    assert "このタグのバージョンは GA" in ja and "に対して Conductor(コンダクター)が" in ja


def test_r5_no_internal_claim_ids_or_pipeline_words_in_candidate_text():
    rx = re.compile(r"\b(?:specific[-_]changes|applicability|constraints|compatibility|security[-_]considerations|how[-_]to[-_]use|use[-_]cases|aws[-_]developer[-_]impact|unknowns)-\d+\b|\bspecific_changes\b|\bfrom the bundle\b|\bbundle text\b|\bsupplement file\b|\bbundles fixes\b")
    for a, cand, _ in _cands():
        if not cand.get("claims"):
            continue
        shown = [cand["title"], cand["summary"]] + [q["text"] for q in _qs(cand)]
        for c in cand["claims"]:
            shown += [c["text"], c.get("basis_i18n") or {}, c.get("contextual") or {}]
        blob = json.dumps(shown, ensure_ascii=False)
        assert not rx.search(blob), (a["update_id"], rx.search(blob))


def test_r5_v270_unattended_variable_has_an_unknown_that_points_at_the_older_section():
    c = _cand("aidlc-release-v2.7.0")
    u = _claims(c)["unknowns-3"]
    assert u["kind"] == "UNKNOWN" and "lines 167 to 170" in u["text"]["en"] and "unknowns-3" in _sections(c)["unknowns"]


def test_r5_small_wording_fixes():
    assert "Bolt branches, refs and worktrees are scoped by intent" in _all_text(_cand("aidlc-release-v2.10.0"))
    assert "Copilot and Cursor projects configured by 2.8.0 work once the binary is updated" in _cand("aidlc-release-v2.8.1")["summary"]["en"]
    assert "2.8.0 で設定した Copilot と Cursor のプロジェクト" in _cand("aidlc-release-v2.8.1")["summary"]["ja"]
    assert "選択式の質問の選択肢" in _all_text(_cand("aidlc-release-v1.0.0")) and "複数選択式" not in _all_text(_cand("aidlc-release-v1.0.0"))
    assert "includes fixes to gates" in _cand("aidlc-release-v2.11.3")["summary"]["en"]
    assert "where noted below" in _all_text(_cand("aidlc-release-v2.9.0"))
    assert "the restored detection of the PR head branch" in _cand("aidlc-release-v0.1.8")["summary"]["en"]


def test_r5_long_japanese_applicability_list_is_separated_by_full_width_semicolons():
    ja = _claims(_cand("aidlc-release-v2.12.0"))["applicability-1"]["text"]["ja"]
    assert ja.count("；") == 11


def test_r5_candidate_fix_ids_are_recorded_in_the_revision_block():
    rev = _cand("aidlc-release-v2.11.0")["source_metadata"]["phase1_1_revision"]
    assert "R5 JA C-M1" in rev["round5_fixes"] and rev["review_round"] == "independent-review-round-6"
    assert "R5 EN C4" in _cand("aidlc-release-v1.0.1")["source_metadata"]["phase1_1_revision"]["round5_fixes"]


# ---- Round 6 (independent-review-response-r6.md) ----

def _qs(c):
    return c["source_metadata"]["analysis"]["quick_summary"]


def test_r6_v2110_three_changes_are_the_three_the_changelog_names():
    c = _cand("aidlc-release-v2.11.0")
    for lang in ("en", "ja"):
        s = c["summary"][lang]
        assert "--reapprove" in s and "install.ps1" in s and "[y/N]" in s
    assert "a composed plan writes no scope file" in c["summary"]["en"]
    # the JA update rule keeps its `--channel` limit
    assert "`--channel` なしの `aidlc update`" in _all_text(c) and "オプションなしの `aidlc update`" not in _all_text(c)
    assert "official glossary" in _claims(c)["unknowns-1"]["text"]["en"]


def test_r6_v216_key_point_names_the_bypass_limit_in_both_languages():
    c = _cand("aidlc-tag-v2.1.6")
    kp = [q for q in _qs(c) if "AIDLC_SKIP_HUMAN_PRESENCE_GUARD" in q["text"]["en"] and q["claim_ids"][0] == "how-to-use-3"][0]
    first_en = kp["text"]["en"].split(". ")[0]
    assert first_en.startswith("Only synthetic CI against bare fixtures") and "needs AIDLC" not in kp["text"]["en"]
    assert "だけが" in kp["text"]["ja"] and "テスト用データ" in kp["text"]["ja"].split("。")[0]
    assert len(first_en) <= 160, "the English first sentence must stay a key point (160 characters)"


def test_r6_v2115_advice_is_inference_with_a_basis_in_both_languages():
    c = _cand("aidlc-release-v2.11.5")
    cl = _claims(c)
    for cid in ("how-to-use-4", "how-to-use-5", "how-to-use-6"):
        assert cl[cid]["kind"] == "INFERENCE" and cl[cid]["basis_i18n"]["en"] and cl[cid]["basis_i18n"]["ja"], cid
    for q in _qs(c):
        if q["kind"] == "FACT":
            assert not [i for i in q["claim_ids"] if cl[i]["kind"] == "INFERENCE"], q["text"]["en"][:60]
    s = c["summary"]["en"]
    assert "as an inference" in s and "do not drop the extra word" not in s
    for apostrophe in ("the plan's own defaults", "the agent's retyping", "a teammate's clone", "in each other's diffs", "the Unit's earlier stages"):
        assert apostrophe in _all_text(c), apostrophe


def test_r6_v2114_copilot_key_point_has_its_condition_and_no_pc_wording():
    c = _cand("aidlc-release-v2.11.4")
    kp = [q for q in _qs(c) if "copilot -p" in q["text"]["en"]][0]
    assert "allows only `shell(bun)` or `shell(aidlc)`" in kp["text"]["en"] and "`shell(bun)` または `shell(aidlc)` だけを許可する" in kp["text"]["ja"]
    assert "PCs" not in c["summary"]["en"]


def test_r6_section_names_are_labels_not_field_names_in_japanese_text():
    old = ("（条件は applicability 参照）", "applicability と compatibility に記載します", "constraints に記載します", "compatibility の項目に", "(条件は適用条件の項目を参照)",
           "その意味は unknowns に記す", "(未確定事項を参照)")
    for uid in ("aidlc-release-v2.11.1", "aidlc-release-v2.11.2", "aidlc-release-v2.11.3", "aidlc-release-v2.12.0", "aidlc-release-v2.9.0", "aidlc-release-v2.11.0"):
        t = _all_text(_cand(uid))
        assert not [o for o in old if o in t], uid


def test_r6_terms_have_plain_readings_in_both_languages():
    assert "the CHANGELOG does not define the term" in _all_text(_cand("aidlc-release-v1.0.0"))
    assert "the CHANGELOG calls the v1 flow" in _all_text(_cand("aidlc-release-v2.9.0"))
    assert "(the check does not run and lets the action through)" in _all_text(_cand("aidlc-tag-v2.1.6"))
    assert "bare fixtures (minimal test data" in _all_text(_cand("aidlc-tag-v2.1.4"))
    assert "上流リポジトリ自身のワークフロー" in _all_text(_cand("aidlc-release-v0.1.8"))
    assert any("another Claude session" in q["text"]["en"] for q in _qs(_cand("aidlc-release-v2.11.3")))


def test_r6_product_name_casing_after_the_prefix():
    for uid in ("aidlc-release-v2.11.3",):
        t = _all_text(_cand(uid))
        assert "According to the CHANGELOG, claude Code" not in t and "According to the CHANGELOG, gitHub" not in t


def test_r6_fix_ids_are_recorded_in_the_revision_block():
    rev = _cand("aidlc-release-v2.11.5")["source_metadata"]["phase1_1_revision"]
    assert "R6 JA X-3" in rev["round6_fixes"] and rev["review_round"] == "independent-review-round-6"
    assert "R6 EN 6" in _cand("aidlc-release-v2.11.0")["source_metadata"]["phase1_1_revision"]["round6_fixes"]
