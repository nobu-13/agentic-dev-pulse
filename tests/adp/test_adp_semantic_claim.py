"""Semantic claim structures (WP5), re-analysis triage and the FEAT-003 candidate revisions.

Offline. The base records are rebuilt from the approved parents and the r1/r6/r7 overlay in memory; nothing under data/ is written.
"""
import copy
import importlib.util
import json
import subprocess
import sys

import pytest

from adp import reanalysis_triage as TR
from adp import semantic_claim as SC
from adp.util import REPO_ROOT
from adp_helpers import KIRO_DEV_ENABLED

SEM_DIR = REPO_ROOT / "docs" / "ops" / "phase-1.1-semantic"
CAND = REPO_ROOT / "docs" / "ops" / "phase-1.1-revision-candidates"
DOC = json.loads((SEM_DIR / "claim-structures.json").read_text(encoding="utf-8"))
STATUS = json.loads((SEM_DIR / "finding-status.json").read_text(encoding="utf-8"))

_spec = importlib.util.spec_from_file_location("prc", REPO_ROOT / "scripts" / "phase1_1_revision_candidates.py")
PRC = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(PRC)
BASE = {r["update_id"]: PRC.edited_of(r) for r in PRC.RR.load_overlaid() if r.get("schema_version") == "adp-update-record/v2"}


def _item(uid, cid):
    return copy.deepcopy(next(i for i in DOC["items"] if i["update_id"] == uid and i["claim_id"] == cid))


def _cand(uid):
    return json.loads((CAND / uid / "record.candidate.json").read_text(encoding="utf-8"))


def _claim(rec, cid):
    return next(c for c in rec["claims"] if c["claim_id"] == cid)


def test_every_item_validates_against_its_base():
    for it in DOC["items"]:
        assert SC.validate_item(it, BASE[it["update_id"]]) == [], (it["update_id"], it["claim_id"])
    for uid in {e["update_id"] for e in DOC["record_edits"] + DOC["quick_summary_edits"]}:
        assert SC.validate_record_edits(DOC, BASE[uid]) == []


def test_generated_text_equals_rendered_propositions():
    for it in DOC["items"]:
        cand = _cand(it["update_id"])
        for cl in it["claims"]:
            assert _claim(cand, cl["claim_id"])["text"] == SC.render(cl["propositions"])
            assert _claim(cand, cl["claim_id"])["kind"] == cl["kind"] == SC.derive_kind(cl["propositions"])


def test_stale_base_is_refused():
    it = _item("aidlc-release-v2.11.1", "aws-developer-impact-1")
    rec = copy.deepcopy(BASE["aidlc-release-v2.11.1"])
    _claim(rec, "aws-developer-impact-1")["text"]["en"] += " More."
    assert any(p.startswith("STALE_BASE") for p in SC.validate_item(it, rec))
    with pytest.raises(ValueError):
        SC.apply_item(rec, it)


def test_mechanical_append_is_refused():
    uid, cid = "aidlc-release-v2.11.1", "aws-developer-impact-1"
    rec = BASE[uid]
    it = _item(uid, cid)
    old = _claim(rec, cid)["text"]
    props = [{"id": "p1", "role": "FACT", "en": old["en"] + " Extra sentence about nothing in particular.", "ja": old["ja"] + "補足の文です。"}]
    it["claims"][0]["propositions"] = props
    codes = SC.validate_item(it, rec)
    assert any(c.startswith("MECHANICAL_APPEND") for c in codes)
    assert any(c.startswith("TEMPLATED_CAVEAT") for c in codes)  # the old text carried the templated sentence


def test_fact_claim_cannot_hold_advice_and_needs_evidence():
    uid, cid = "aidlc-release-v2.11.4", "how-to-use-11"
    it = _item(uid, cid)
    it["claims"][0]["propositions"].append({"id": "p9", "role": "INFERENCE", "en": "Remove the flag.", "ja": "フラグを外してください。"})
    codes = SC.validate_item(it, BASE[uid])
    assert any(c.startswith("FACT_CLAIM_HOLDS_NON_FACT") for c in codes) or any(c.startswith("KIND_MISMATCH") for c in codes)
    it = _item(uid, cid)
    it["claims"][0]["evidence_refs"] = ["nope"]
    assert any(c.startswith("FACT_EVIDENCE_INVALID") for c in SC.validate_item(it, BASE[uid]))


def test_inference_needs_basis_and_unknown_needs_reason():
    it = _item("aidlc-release-v2.11.5", "how-to-use-3")
    it["claims"][0]["basis_i18n"] = {"en": "x", "ja": ""}
    assert any(c.startswith("INFERENCE_BASIS_MISSING") for c in SC.validate_item(it, BASE["aidlc-release-v2.11.5"]))
    it = _item("aidlc-release-v1.0.0", "aws-developer-impact-1")
    del it["claims"][0]["unknown_reason"]
    assert any(c.startswith("UNKNOWN_REASON_MISSING") for c in SC.validate_item(it, BASE["aidlc-release-v1.0.0"]))


def test_plain_japanese_and_transplant_are_refused():
    uid = "aidlc-release-v2.11.2"
    it = _item(uid, "specific-changes-5")
    it["claims"][0]["propositions"][1]["ja"] = "そのエージェントに最初に作業を渡す前に Kiro が確認する。"
    assert any(c.startswith("JA_REGISTER_PLAIN") for c in SC.validate_item(it, BASE[uid]))
    # a sentence that exists only in another claim of the record must not be moved in
    other = next(c for c in BASE[uid]["claims"] if c["claim_id"] != "specific-changes-5" and len(c["text"]["en"]) > 80 and c["text"]["en"].endswith("."))
    it = _item(uid, "specific-changes-5")
    it["claims"][0]["propositions"][1]["en"] = other["text"]["en"]
    assert any(c.startswith("TRANSPLANT") for c in SC.validate_item(it, BASE[uid]))


def test_official_check_is_required():
    it = _item("aidlc-release-v2.11.1", "aws-developer-impact-1")
    it["official_check"]["commit"] = "abc"
    assert "OFFICIAL_CHECK_INVALID" in SC.validate_item(it, BASE["aidlc-release-v2.11.1"])
    it = _item("aidlc-release-v2.11.1", "aws-developer-impact-1")
    it["findings"] = []
    assert "FINDINGS_MISSING" in SC.validate_item(it, BASE["aidlc-release-v2.11.1"])


def test_split_creates_a_new_claim_in_the_same_section():
    c = _cand("aidlc-release-v2.11.4")
    fact, adv = _claim(c, "how-to-use-11"), _claim(c, "how-to-use-18")
    assert fact["kind"] == "FACT" and adv["kind"] == "INFERENCE" and (adv["basis_i18n"]["ja"] and adv["basis_i18n"]["en"])
    sec = c["source_metadata"]["analysis"]["sections"]["how_to_use"]
    assert sec.index("how-to-use-18") == sec.index("how-to-use-11") + 1
    assert "drop" not in adv["text"]["en"].lower().split("advice")[0] and "フラグを外" not in fact["text"]["ja"] + adv["text"]["ja"]
    # the new id may not exist already
    it = _item("aidlc-release-v2.11.4", "how-to-use-11")
    it["claims"][1]["claim_id"] = "how-to-use-3"
    assert any(p.startswith("NEW_CLAIM_ID_EXISTS") for p in SC.validate_item(it, BASE["aidlc-release-v2.11.4"]))


def test_high_findings_removed_wrong_sentences():
    assert "does not mention AWS" not in _claim(_cand("aidlc-release-v2.11.1"), "aws-developer-impact-1")["text"]["en"]
    assert "Accepted risk" in _claim(_cand("aidlc-release-v2.11.2"), "specific-changes-25")["text"]["ja"].split("Approved autonomously")[1]
    assert "treats that stage" not in _claim(_cand("aidlc-release-v2.11.2"), "specific-changes-5")["text"]["en"]
    assert "human approval" not in _claim(_cand("aidlc-release-v2.7.0"), "specific-changes-5")["text"]["en"].replace("human-gated", "")
    assert "not AWS-specific" not in _claim(_cand("aidlc-release-v2.8.0"), "aws-developer-impact-1")["text"]["en"]
    assert "three" not in _claim(_cand("aidlc-release-v2.11.0"), "constraints-1")["text"]["en"]


def test_candidates_stay_unapproved_and_gate_clean():
    summary = json.loads((CAND / "revision-summary.json").read_text(encoding="utf-8"))
    assert summary["counts"] == {"blocked": 0, "blocking_check_instances": 0, "written": 27}
    assert summary["batch_gate"]["block_checks"] == [] and summary["verify_problems"] == {}
    for uid in BASE:
        rev = json.loads((CAND / uid / "revision.json").read_text(encoding="utf-8"))
        assert rev["approval_state"] == "CANDIDATE_UNAPPROVED" and rev["verification"]["verdict"] in ("PASS", "REVIEW")


def test_candidates_regenerate_identically(tmp_path):
    """The stored candidates were written under prompt-contract-v3-s. They regenerate byte-identically under that generation (verified against
    its pinned commit). Nothing is rewritten: the current generation is covered by the next test."""
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "phase1_1_revision_candidates.py"), "--out", str(out),
                        "--generation", "prompt-contract-v3-s"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    for f in CAND.rglob("*.json"):
        assert (out / f.relative_to(CAND)).read_bytes() == f.read_bytes(), f


def test_candidates_regenerate_under_the_current_generation_with_a_new_stamp_only(tmp_path):
    """Without --generation the same inputs yield CURRENT-generation candidates: a new artifact set whose stamp differs from the stored legacy
    one and which passes the Candidate Gate. The stored candidates stay legacy evidence."""
    out = tmp_path / "out"
    r = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "phase1_1_revision_candidates.py"), "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    from adp import generator_contracts as GC
    cur = GC.prompt_contract_stamp(GC.current_prompt_contract())
    for f in sorted(CAND.glob("*/record.candidate.json")):
        old = json.loads(f.read_text(encoding="utf-8"))["source_metadata"]["analysis"]["prompt_contract"]
        new = json.loads((out / f.relative_to(CAND)).read_text(encoding="utf-8"))["source_metadata"]["analysis"]["prompt_contract"]
        assert old["generation"] == "prompt-contract-v3-s" and new == cur and old != new
    assert json.loads((out / "revision-summary.json").read_text(encoding="utf-8"))["batch_gate"]["block_checks"] == []


def test_approved_records_untouched():
    # docs/evidence/phase-2 is Phase 2 evidence (integration of PR #18): the PR #18 files stay unchanged, later additions are governed by the guard
    r = subprocess.run(["git", "diff", "--stat", "b45371c", "--", "docs/evidence", ":(exclude)docs/evidence/phase-2", "docs/approvals"], cwd=REPO_ROOT,
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == ""
    from adp_helpers import phase2_evidence_changes_since_pr18
    assert phase2_evidence_changes_since_pr18() == []
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    from adp_helpers import data_changes_beyond_content_updates, registered_era_ref
    e = subprocess.run(["git", "diff", "--stat", "b45371c", registered_era_ref(), "--", "data"], cwd=REPO_ROOT, capture_output=True, text=True)
    assert e.returncode == 0 and e.stdout.strip() == "" and data_changes_beyond_content_updates() == []
    # sources.json: the only change since b45371c is the added aidlc-pinned-files entry (TDC 2026-12-14, decisions 6 and 7)
    old = subprocess.run(["git", "show", "b45371c:sources.json"], cwd=REPO_ROOT, capture_output=True, text=True)
    assert old.returncode == 0
    cur = json.loads((REPO_ROOT / "sources.json").read_text(encoding="utf-8"))
    # and the owner's enablement of the two Crew sources (2026-12-19, approval comment PR 18 issuecomment-7860922052), which changes only the enablement record and the permission evidence text
    crew = ("kiro-crew-git-files", "kiro-crew-git-tags")
    wp9 = tuple(KIRO_DEV_ENABLED)  # WP9 (2026-12-19) changed the kiro.dev feed entries and added the .md index entries (tests/adp/test_adp_wp9_kiro_sources.py checks them)
    assert [s for s in cur["sources"] if s["source_id"] not in ("aidlc-pinned-files",) + crew + wp9] == [s for s in json.loads(old.stdout)["sources"] if s["source_id"] not in crew + wp9]
    changed = {"enabled", "enabled_at", "enabled_by", "verified_at", "verified_by", "automation_permission", "processing_permission", "publication_permission"}
    old_by = {s["source_id"]: s for s in json.loads(old.stdout)["sources"]}
    for s in cur["sources"]:
        if s["source_id"] in crew:
            assert {k for k in s if s[k] != old_by[s["source_id"]][k]} <= changed and s["enabled"] is True


# ---- triage -------------------------------------------------------------------------------------------------------------------------------
def _ch(field, before, after, cid="c-1"):
    return {"where": "claim", "claim_id": cid, "field": field, "before": before, "after": after}


def test_triage_rules():
    t = lambda en, ja: {"en": en, "ja": ja}  # noqa: E731
    assert TR.classify_claim([_ch("claim", None, {"x": 1})])[0] == TR.INDEPENDENT
    assert TR.classify_claim([_ch("claim", {"x": 1}, None)]) == (TR.DETERMINISTIC, ["REMOVED"])
    assert TR.classify_claim([_ch("kind", "FACT", "INFERENCE")])[0] == TR.INDEPENDENT
    assert TR.classify_claim([_ch("evidence_refs", ["a"], ["a", "b"])])[0] == TR.INDEPENDENT
    assert TR.classify_claim([_ch("text", t("A.", "あ。"), t("A. B.", "あ。い。"))]) == (TR.INDEPENDENT, ["EN_TEXT_APPENDED"])
    assert TR.classify_claim([_ch("text", t("A b.", "あ。"), t("A c.", "あ。"))]) == (TR.INDEPENDENT, ["EN_TEXT_EDITED"])
    assert TR.classify_claim([_ch("text", t("A.", "あ。"), t("A.", "あです。"))]) == (TR.DETERMINISTIC, ["JA_ONLY_TEXT_CHANGE"])
    assert TR.classify_claim([_ch("basis_i18n", {}, {"ja": "x"})]) == (TR.DETERMINISTIC, ["METADATA_ONLY"])
    edit = [_ch("text", t("A b.", "あ。"), t("A c.", "あ。"))]
    assert TR.classify_claim(edit, "CONFIRMED") == (TR.DETERMINISTIC, ["SEMANTIC_ITEM_OFFICIAL_CHECK_CONFIRMED"])
    assert TR.classify_claim(edit, "NOT_CONFIRMABLE")[0] == TR.INDEPENDENT
    # a confirmed item never covers a changed kind
    assert TR.classify_claim(edit + [_ch("kind", "FACT", "UNKNOWN")], "CONFIRMED")[0] == TR.INDEPENDENT


def test_triage_summary_is_consistent_with_revisions():
    summary = json.loads((CAND / "revision-summary.json").read_text(encoding="utf-8"))
    tri = summary["triage"]
    assert tri["deterministic_sufficient"] + tri["needs_independent"] > 0
    for uid, t in tri["by_update"].items():
        rev = json.loads((CAND / uid / "revision.json").read_text(encoding="utf-8"))
        assert not set(t["deterministic"]) & set(t["independent"])
        assert set(t["deterministic"]) | set(t["independent"]) == {c["claim_id"] for c in rev["changes"] if c["where"] == "claim" and c["claim_id"]}
    # a NOT_CONFIRMABLE item is never counted as a deterministic fix
    assert "aws-developer-impact-1" in tri["by_update"]["aidlc-release-v1.0.0"]["independent"]


# ---- finding status -----------------------------------------------------------------------------------------------------------------------
HIGH = {"A-001", "A-002", "A-003", "A-004", "A-005", "B-001", "B-002", "D-001", "JA-015", "JA-026", "JA-034"}
SAFETY = {"A-009", "A-010", "A-011", "A-012", "A-016", "A-017", "B-004"}


def test_every_high_and_safety_finding_has_status_and_severity_is_kept():
    rows = {r["finding_id"]: r for r in STATUS["findings"]}
    assert (HIGH | SAFETY) <= set(rows)
    for f in HIGH:
        assert rows[f]["severity"] == "HIGH" or f == "B-003", f
    assert rows["B-003"]["severity"] == "MEDIUM" and rows["A-006"]["severity"] == "HIGH"  # A-006 is not lowered to MEDIUM
    for r in rows.values():
        assert r["status"] in STATUS["statuses"] and r["note"].strip()
    # items without an official check for the claim stay out of CANDIDATE_FIXED
    checks = {(i["update_id"], i["claim_id"]): i["official_check"]["result"] for i in DOC["items"]}
    for r in rows.values():
        if r["status"] == "CANDIDATE_FIXED" and r["claim_id"]:
            assert checks[(r["update_id"], r["claim_id"])] == "CONFIRMED", r["finding_id"]
        if checks.get((r["update_id"], r["claim_id"])) == "NOT_CONFIRMABLE":
            assert r["status"] == "HANDED_OFF_KIRO_CREW", r["finding_id"]


def test_c_series_is_complete():
    ids = {r["finding_id"] for r in STATUS["c_series"]}
    assert ids == {"C-%03d" % i for i in range(1, 35)}
    assert all(r["status"] == "NEEDS_INDEPENDENT" for r in STATUS["c_series"])
