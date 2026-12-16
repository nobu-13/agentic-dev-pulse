"""Phase 1.1 FEAT-004: the recorded meaning review of the machine-drafted Japanese basis, the AWS impact decisions and the metadata-only review.
These files record an implementer review. They never claim independent or human verification, and the drafts they judge must be the ones in the candidates."""
import json
import re
import subprocess
import sys
from pathlib import Path

from adp.util import REPO_ROOT
from adp import publish_check as PC

EVID = REPO_ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"


def load(name):
    return json.loads((EVID / name).read_text(encoding="utf-8"))


def test_P_basis_review_covers_all_120_and_checks_offline():
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "phase1_1_basis_review.py"), "check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    d = load("basis-ja-review.json")
    assert d["counts"]["total"] == 120 and d["counts"]["OK"] + d["counts"]["FIXED"] + d["counts"]["ESCALATE"] == 120
    assert d["counts"]["ESCALATE"] >= 1 and d["counts"]["FIXED"] >= 1


def test_N_review_never_claims_independence_or_human_verification():
    for n in ("basis-ja-review.json", "aws-impact-decisions.json", "metadata-only-review.json"):
        d = load(n)
        assert d["review_kind"] == "IMPLEMENTER_REVIEW" and d["human_verified"] is False
        assert d["independent_review"].startswith("NOT_DONE")


def test_R_fixed_strings_are_in_the_candidates_and_old_text_is_gone():
    d = load("basis-ja-review.json")
    pairs = load("candidates/basis-ja-drafts.json")["pairs"]
    cand_ja = set()
    for f in (EVID / "candidates").glob("*/record.candidate.json"):
        for c in json.loads(f.read_text(encoding="utf-8")).get("claims") or []:
            if (c.get("basis_i18n") or {}).get("ja"):
                cand_ja.add(c["basis_i18n"]["ja"])
    for it in d["items"]:
        if it["ja_changed"]:
            assert pairs[it["index"]]["ja"] in cand_ja
            assert it["ja_before"] not in cand_ja
    assert not [j for j in cand_ja if re.search(r"は この分析", j)]


def test_B_every_candidate_basis_ja_is_one_of_the_reviewed_drafts():
    drafts = load("candidates/basis-ja-drafts.json")["pairs"]
    by_en = {p["en"]: i for i, p in enumerate(drafts)}
    rev = {it["index"]: it for it in load("basis-ja-review.json")["items"]}
    n = 0
    for f in (Path(p) for p in PC.registered_revision_paths(str(REPO_ROOT / "data"))):
        a = json.loads(f.read_text(encoding="utf-8"))
        cand = {c["claim_id"]: c for c in json.loads((EVID / "candidates" / a["update_id"] / "record.candidate.json").read_text(encoding="utf-8")).get("claims") or []}
        for c in a.get("claims") or []:
            if c.get("basis") in by_en:
                i = by_en[c["basis"]]
                assert cand[c["claim_id"]]["basis_i18n"]["ja"] in (drafts[i]["ja"], rev[i]["ja_in_candidate"])
                n += 1
    assert n == 120


def test_P_aws_decisions_match_candidates_and_name_a_human_decision():
    d = load("aws-impact-decisions.json")
    seen = {}
    for x in d["decisions"]:
        assert x["decision"] in ("KEEP_PROPOSAL", "KEEP_APPROVED", "HUMAN_DECISION") and len(x["rationale"]) > 80
        rec = json.loads((EVID / "candidates" / x["update_id"] / "record.candidate.json").read_text(encoding="utf-8"))
        c = [c for c in rec["claims"] if c["claim_id"] == x["claim_id"]][0]
        assert c.get("aws_impact_class") == x["candidate_class"]
        seen[(x["update_id"], x["claim_id"])] = x
    assert {k[0] for k in seen if seen[k]["candidate_class"]} >= {"aidlc-release-v0.1.7", "aidlc-release-v0.1.8", "aidlc-release-v2.10.0", "aidlc-release-v2.11.4", "aidlc-release-v2.9.0"}
    assert seen[("aidlc-tag-v2.1.5", "aws-developer-impact-1")]["decision"] == "HUMAN_DECISION"
    assert d["counts"]["decisions"] == len(d["decisions"])


def test_P_metadata_only_review_has_seven_without_analysis():
    d = load("metadata-only-review.json")
    assert len(d["items"]) == 7
    for i in d["items"]:
        assert i["has_claims_summary_or_analysis"] is False and i["claim_matches_source"] is True
        assert i["record_fields_changed_in_candidate"] == ["/approval/approval_ref", "/approval/approved_at", "/approval/approved_by", "/review_status"]


# --- pass 2: verdicts changed by measurement or reading (scripts/phase1_1_feat004_pass2.py)
def test_pass2_file_checks_offline_and_never_claims_independence():
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "phase1_1_feat004_pass2.py"), "check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    d = load("feat004-pass2.json")
    assert d["review_kind"] == "IMPLEMENTER_REVIEW" and d["independent_review"].startswith("NOT_DONE")
    assert all(e["verdict"] in ("FIXED_IN_CODE", "FIXED_IN_CANDIDATE", "OPEN") for e in d["findings"].values())


def test_pass2_verdicts_are_applied_to_findings_and_matrix():
    d = load("feat004-pass2.json")["findings"]
    by = {e["original_id"]: e for e in load("unified-findings.json")}
    mx = {e["original_id"]: e for e in load("remediation-matrix.json")["findings"]}
    for fid, p in d.items():
        assert by[fid]["verdict"] == p["verdict"], fid
        assert mx[fid]["verdict"] == p["verdict"], fid
        assert any(x["kind"] == "dedicated_probe" for x in by[fid]["evidence"]), fid
        if p["verdict"].startswith("FIXED"):
            assert by[fid]["remediation_id"] == "RM-23"


def test_pass2_no_high_finding_is_open_and_open_ones_are_not_marked_fixed():
    rows = load("unified-findings.json")
    assert not [e["original_id"] for e in rows if e["severity"] == "HIGH" and e["verdict"] == "OPEN"]
    d = load("feat004-pass2.json")["findings"]
    for fid, p in d.items():
        if p["verdict"] == "OPEN":
            assert next(e for e in rows if e["original_id"] == fid)["final_status"] == "DEFERRED"


def test_pass2_candidates_carry_the_f4_fixes_and_the_claims_stay_valid():
    m = load("article-revision-manifest.json")
    f4 = [a for a in m["articles"] if any(f.startswith("F4-") for f in a["finding_ids"])]
    assert len(f4) >= 15
    for a in f4:
        rev = json.loads((REPO_ROOT / a["candidate_record"]).read_text(encoding="utf-8"))["source_metadata"]["phase1_1_revision"]
        assert rev["feat004_fixes"] and rev["human_approved"] is False and rev["is_new_analysis"] is False
    # the added claims keep their kind and a basis (INFERENCE) or a reason (UNKNOWN)
    c = json.loads((EVID / "candidates" / "aidlc-release-v2.8.1" / "record.candidate.json").read_text(encoding="utf-8"))
    sec3 = next(x for x in c["claims"] if x["claim_id"] == "security-considerations-3")
    assert sec3["kind"] == "INFERENCE" and sec3["basis"] and sec3["basis_i18n"]["ja"] and sec3["evidence_refs"] == []
