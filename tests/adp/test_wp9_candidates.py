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
                assert c["basis_i18n"]["en"] == o["basis"] and JA.search(c["basis_i18n"]["ja"])
                # No new facts or evidence. The only text change allowed is a documented round 1 literal replacement (scripts/_wp9/round1.py).
                expected = copy.deepcopy({"text": o["text"]})
                R1.apply_text_fixes(a["update_id"], expected, check=False)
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
            assert cand["source_metadata"]["phase1_1_revision"]["review_round"] == "independent-review-round-1"
            assert cand["source_metadata"]["phase1_1_revision"]["human_approved"] is False


def test_round1_v2110_summary_names_the_guard_policy_default_change():
    cand = next(c for a, c, _ in _cands() if a["update_id"] == "aidlc-release-v2.11.0")
    blob = json.dumps(cand, ensure_ascii=False)
    assert "This lowers the earlier `strict` default of `security-patch` and `infra`." in blob
    assert "Mode: strict" in blob
