"""Final closure: the five content-fix revision candidates (scripts/closure_content_revisions.py). Candidates only, never approved."""
import glob
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from adp import revision_contract as RC  # noqa: E402
import closure_content_revisions as CC  # noqa: E402

OUT = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates"
UIDS = sorted(CC.PLAN)


def load(uid):
    return (json.loads((OUT / uid / "record.candidate.json").read_text(encoding="utf-8")),
            json.loads((OUT / uid / "revision.json").read_text(encoding="utf-8")))


def claim(rec, cid):
    return next(c for c in rec["claims"] if c["claim_id"] == cid)


@pytest.mark.parametrize("uid", UIDS)
def test_revision_verifies_against_approved_parent(uid):
    cand, doc = load(uid)
    assert RC.verify_revision(doc, CC.parent_of(uid), cand) == []
    assert doc["approval_state"] == "CANDIDATE_UNAPPROVED"
    assert cand["review_status"] == "REVIEW_REQUIRED" and "approval" not in cand
    assert doc["independent_verification"]["state"] == "NONE"
    assert doc["verification"]["verdict"] == "REVIEW" and doc["verification"]["blocking_checks"] == []
    assert doc["finding_ids"] == sorted(CC.PLAN[uid])
    assert all(doc["rationale"][f].strip() for f in doc["finding_ids"])
    assert doc["is_new_analysis"] is False and doc["generation_path"] == "HAND_EDITED"


@pytest.mark.parametrize("uid", UIDS)
def test_only_the_named_fields_differ_from_the_crew_candidate(uid):
    cand, _ = load(uid)
    crew = json.loads((CC.CREW / uid / "record.candidate.json").read_text(encoding="utf-8"))
    delta = CC.delta_vs_crew(crew, cand)
    assert delta and all(d["before"] != d["after"] for d in delta)
    assert [c["claim_id"] for c in cand["claims"]] == [c["claim_id"] for c in crew["claims"]]
    assert {c["claim_id"]: c["kind"] for c in cand["claims"]} == {c["claim_id"]: c["kind"] for c in crew["claims"]}
    assert cand["evidence_references"] == crew["evidence_references"]


def test_sa001_semgrep_sentence_has_no_unsupported_assertion():
    cand, _ = load("aidlc-release-v1.0.0")
    t = claim(cand, "security-considerations-1")["text"]
    assert "does not describe disabling security checks" not in t["en"]
    assert "セキュリティチェックを無効にするという趣旨ではなく" not in t["ja"]
    assert "does not say what effect this has on security checking" in t["en"]
    assert "どのような影響を与えるかは書かれていません" in t["ja"]


def test_sa002_summary_names_the_bedrock_dependency_in_both_languages():
    cand, _ = load("aidlc-release-v1.0.0")
    assert "AWS Bedrock" in cand["summary"]["en"] and "AWS Bedrock" in cand["summary"]["ja"]
    assert "Design Reviewer" in cand["summary"]["en"] and "Design Reviewer" in cand["summary"]["ja"]
    # the statement rests on evidence the record already carries (README L734-738, ref p1)
    assert any(e["ref_id"] == "p1" and e["path"] == "README.md" and e["line_start"] == 734 and e["line_end"] == 738 for e in cand["evidence_references"])
    assert "p1" in claim(cand, "aws-developer-impact-3")["evidence_refs"]


def test_sc010_ja_names_untrusted_repository_hooks():
    cand, _ = load("aidlc-release-v2.11.1")
    t = claim(cand, "security-considerations-5")["text"]
    assert "its hooks could run as well" in t["en"]
    assert "そのリポジトリのフックも実行される可能性があります" in t["ja"]


def test_sc014_ja_says_remote_script_named_for_two_kinds_of_pc():
    cand, _ = load("aidlc-release-v2.11.4")
    t = claim(cand, "applicability-5")["text"]
    assert "one-line remote script" in t["en"]
    assert "1 行のリモートスクリプト" in t["ja"] and "2 種類の PC についてだけ" in t["ja"]


def test_sc036_ja_keeps_the_unknown_about_other_approval_routes():
    cand, _ = load("aidlc-tag-v2.1.4")
    t = claim(cand, "applicability-1")["text"]
    assert "does not say an agent can no longer approve by any other means" in t["en"]
    assert "他の手段で承認できなくなったとは、CHANGELOG は述べていません" in t["ja"]


def test_no_em_dash_in_changed_text():
    for uid in UIDS:
        cand, _ = load(uid)
        crew = json.loads((CC.CREW / uid / "record.candidate.json").read_text(encoding="utf-8"))
        for d in CC.delta_vs_crew(crew, cand):
            assert "\u2014" not in d["after"]


def test_stale_base_is_refused():
    crew = json.loads((CC.CREW / "aidlc-release-v2.11.1" / "record.candidate.json").read_text(encoding="utf-8"))
    once = CC.edit("aidlc-release-v2.11.1", crew)
    with pytest.raises(SystemExit):
        CC.edit("aidlc-release-v2.11.1", once)


def test_generator_refuses_a_non_empty_output_directory():
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "closure_content_revisions.py"), "--out", str(OUT)], capture_output=True, text=True)
    assert p.returncode == 2 and "append-only" in p.stderr


def test_approved_records_are_untouched_by_the_candidates():
    for uid in UIDS:
        files = glob.glob(str(ROOT / "data" / "updates" / uid / "*" / "data.json"))
        assert len(files) == 1
        _, doc = load(uid)
        assert Path(files[0]).parent.name == doc["parent_content_sha256"][:8]
