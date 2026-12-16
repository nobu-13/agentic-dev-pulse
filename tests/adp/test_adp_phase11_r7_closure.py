"""Phase 1.1 recovery r7: the 14 open fixable findings, the re-examined deferred findings, and the final states of all 530 findings."""
import json
import re
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "docs" / "evidence" / "phase-1.1"
R7 = EV / "content-quality-hardening-r7"
R6 = EV / "content-quality-hardening-r6"
R1 = EV / "content-quality-hardening" / "candidates"
STATES = {
    "FIXED_IN_CANDIDATE_RECHECKED", "FIXED_IN_REPO_RECHECKED", "FIXED_IN_CANDIDATE_R6", "FIXED_IN_CANDIDATE_R7", "FIXED_AWAITING_INDEPENDENT_VERIFICATION",
    "ADDRESSED_BY_EXISTING_RENDERER_OR_GLOSSARY", "ADDRESSED_BY_EXISTING_CANDIDATE_TEXT", "NO_DEFECT_FOUND_ON_RECHECK", "DEFERRED_WITH_GROUNDS", "NEEDS_HUMAN"}


def _v7():
    return json.loads((R7 / "finding-verdicts-530-r7.json").read_text(encoding="utf-8"))


def _prior(uid):
    for base in (R6 / "candidates-r6", R1):
        p = base / uid / "record.candidate.json"
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8"))
    raise FileNotFoundError(uid)


def _r7_dirs():
    return sorted(p for p in (R7 / "candidates-r7").iterdir() if p.is_dir())


def test_all_530_findings_have_a_final_state_and_nothing_is_left_open_fixable():
    d = _v7()
    rows = d["findings"]
    assert len(rows) == 530 and len({r["original_id"] for r in rows}) == 530 and d["findings_total"] == 530
    for r in rows:
        assert r["final_state"] in STATES, r
        assert r["rationale"].strip(), r
    assert sum(d["final_state_counts"].values()) == 530
    assert "OPEN_FIXABLE_NOT_REACHED" not in d["final_state_counts"]


def test_nothing_is_marked_independently_verified():
    d = _v7()
    assert d["independently_verified_count"] == 0
    assert not any(r["independently_verified"] for r in d["findings"])


def test_every_r6_open_or_deferred_finding_got_a_disposition_with_its_reason():
    r6 = json.loads((R6 / "finding-verdicts-530-r6.json").read_text(encoding="utf-8"))
    old = {r["original_id"]: r for r in r6["findings"]}
    assert sum(1 for r in old.values() if r["final_state"] == "OPEN_FIXABLE_NOT_REACHED") == 14
    assert sum(1 for r in old.values() if r["final_state"] == "DEFERRED_WITH_GROUNDS") == 62
    new = {r["original_id"]: r for r in _v7()["findings"]}
    for i, r in old.items():
        n = new[i]
        assert n["r6_state"] == r["final_state"]
        if r["final_state"] in ("OPEN_FIXABLE_NOT_REACHED", "DEFERRED_WITH_GROUNDS"):
            assert n["rationale"] != r["rationale"], i
            assert n["verified_by"].startswith("r7 session"), i
        elif i in ("EN-151", "EN-154"):  # re-examined on request: statements kept after a support check against the pinned CHANGELOG
            assert n["final_state"] == "FIXED_IN_CANDIDATE_R7" and "ref-verification-r7.json" in n["rationale"], i
        else:
            assert n["final_state"] == r["final_state"] and n["rationale"] == r["rationale"], i  # untouched states are not rewritten
    # a deferral that stays names a number or a registry or a source, not just "not done"
    for i, n in new.items():
        if n["final_state"] == "DEFERRED_WITH_GROUNDS" and old[i]["final_state"] == "DEFERRED_WITH_GROUNDS":
            assert len(n["rationale"]) > 150, i


def test_candidate_fix_findings_name_their_claim_targets():
    for r in _v7()["findings"]:
        if r["final_state"] == "FIXED_IN_CANDIDATE_R7":
            assert r["claim_targets"], r["original_id"]


def test_r7_candidates_change_only_text_references_and_quick_summary():
    dirs = _r7_dirs()
    assert dirs
    allowed_top = {"claims", "summary", "evidence_references", "source_metadata"}
    for d in dirs:
        new = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
        old = _prior(d.name)
        assert new["review_status"] == "REVIEW_REQUIRED" and "approval" not in new
        assert {k: v for k, v in new.items() if k not in allowed_top} == {k: v for k, v in old.items() if k not in allowed_top}, d.name
        sm_new, sm_old = dict(new["source_metadata"]), dict(old["source_metadata"])
        an_new, an_old = dict(sm_new.pop("analysis")), dict(sm_old.pop("analysis"))
        assert sm_new == sm_old, d.name  # change_coverage, provenance and the rest are untouched
        assert {k: v for k, v in an_new.items() if k not in ("quick_summary", "sections")} == {k: v for k, v in an_old.items() if k not in ("quick_summary", "sections")}, d.name
        # references are only added, never edited or dropped
        olds = {e["ref_id"]: e for e in old["evidence_references"]}
        news = {e["ref_id"]: e for e in new["evidence_references"]}
        assert set(olds) <= set(news), d.name
        for k, e in olds.items():
            assert news[k] == e, (d.name, k)
        for k in set(news) - set(olds):
            e = news[k]
            assert e["reference_type"] == "LINK" and e["update_id"] == d.name, (d.name, k)
            assert e.get("range_sha256") if e["source_kind"] == "GIT_FILE" else (k == "e2" and e["source_kind"] == "TAG_META" and d.name.startswith("aidlc-tag-")), (d.name, k)
        text = (d / "record.candidate.json").read_text(encoding="utf-8")
        assert "\u2014" not in text and "\u2014" not in (d / "diff-vs-prior.json").read_text(encoding="utf-8")


def test_r7_candidates_validate_and_are_internally_consistent():
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from adp import record as REC
    for d in _r7_dirs():
        rec = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
        assert REC.validate_record(rec) == [], d.name
        ids = [c["claim_id"] for c in rec["claims"]]
        assert len(ids) == len(set(ids)), d.name
        secs = [x for v in rec["source_metadata"]["analysis"]["sections"].values() for x in v]
        assert sorted(secs) == sorted(ids), d.name
        have = {e["ref_id"] for e in rec["evidence_references"]}
        for c in rec["claims"]:
            assert set(c["evidence_refs"]) <= have, (d.name, c["claim_id"])
            assert c["text"]["en"].strip() and c["text"]["ja"].strip()
        for q in rec["source_metadata"]["analysis"]["quick_summary"]:
            assert q["claim_ids"] and set(q["claim_ids"]) <= set(ids), (d.name, q["claim_ids"])
            assert q["text"]["en"].strip() and q["text"]["ja"].strip()


def test_every_changelog_reference_was_verified_against_the_pinned_file():
    v = json.loads((R7 / "ref-verification-r7.json").read_text(encoding="utf-8"))
    assert v["totals"]["problems"] == 0 and v["totals"]["changelog_refs_ok"] > 600
    for uid, rec in v["records"].items():
        assert rec["bad"] == [] and rec["dangling_claim_refs"] == [], uid
    assert v["EN-151"]["statement_supported_by_approved_source"] is True
    assert v["EN-154"]["statement_supported_by_approved_source"] is True
    assert all(v["EN-151"]["line_contains"].values()) and all(v["EN-154"]["line_contains"].values())


def test_tag_only_status_rests_on_a_recorded_lookup_and_no_candidate_asserts_the_heading_date_is_not_a_publication_date():
    ext = json.loads((R7 / "external-checks-r7.json").read_text(encoding="utf-8"))
    tags = ext["github_releases_by_tag"]
    assert [t for t, x in tags.items() if x["http"] == "404"] == sorted(t for t in tags if t != "v2.12.0")
    assert tags["v2.12.0"]["http"] == "200"
    for d in sorted(p for p in _r7_dirs() if p.name.startswith("aidlc-tag-")):
        rec = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
        joined_en = " ".join(c["text"]["en"] for c in rec["claims"])
        joined_ja = " ".join(c["text"]["ja"] for c in rec["claims"])
        assert "HTTP 404" in joined_en and "HTTP 404" in joined_ja, d.name
        assert not re.search(r"is not a (Release or )?publication date|is not a Release date", joined_en), d.name
        assert "公開日ではない" not in joined_ja and "公開日でもない" not in joined_ja and "Release 日ではない" not in joined_ja and "Release日ではない" not in joined_ja, d.name


def test_no_japanese_numeral_word_follows_a_stray_space_in_any_candidate():
    pat = re.compile(r"[ぁ-んァ-ヶ一-龥] (ひとつ|ふたつ|みっつ|[一二三四五六七八九十](つ|回|度|件|個))")
    for base in (R7 / "candidates-r7", R6 / "candidates-r6"):
        for d in sorted(p for p in base.iterdir() if p.is_dir()):
            rec = json.loads((d / "record.candidate.json").read_text(encoding="utf-8"))
            texts = [rec["summary"]["ja"]] + [c["text"]["ja"] for c in rec["claims"]]
            assert not any(pat.search(t) for t in texts), d.name


def test_render_check_r7_measured_the_fixed_pages():
    """Checks recorded evidence only. It is NOT a regression guard for extract.ts/view.ts/load.ts; site/tests/r7-recovery.test.ts is."""
    m = json.loads((R7 / "render-check-r7.json").read_text(encoding="utf-8"))
    assert m["page_count"] == 83
    assert m["JA-006"]["ja_count_of_phrase"] == 1 and m["JA-006"]["en_count_of_phrase"] == 1
    tags = m["JA-010"]["tag_rows"]
    assert tags == sorted(tags, key=lambda i: [int(x) for x in i.rsplit("-v", 1)[1].split(".")], reverse=True)
    assert m["JA-012"]["auto_phrase_rule"] and m["JA-012"]["text_wrap_balance"]
    assert m["EN-109"]["min_height_var_tap"] and m["EN-109"]["measured_in_browser"] is False
    assert m["JA-181_JA-239"]["kana_or_kanji_numeral_after_space_not_after_sentence_end"] == {}
    assert all(all(v.values()) for k, v in m["tag_only_group"].items())
    assert all(m[k][s] for k in ("JA-023", "EN-126", "EN-124", "EN-024") for s in m[k])


def test_approved_data_and_registered_evidence_are_untouched():
    def git(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    # Tree IDs at the base commit e2aea21c420b76867e6718f86115508d95a11359, pinned: no history, no fetch, no skip in a shallow checkout.
    pinned = {
        "data": "79f51a892b2b4068a7b282eee72931156545cd63",
        "docs/approvals": "2e9a2aba5d366d5b99c8bae174d3f7296e718c08",
        "docs/evidence/phase-0": "1aa4e13eaba9dcf632cce27aad56426dc78742e0",
        "docs/evidence/phase-1": "5bae4f4640c55a7dcf4e83664269b72c7f29d099",
    }
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    from adp_helpers import data_changes_beyond_content_updates, registered_era_tree
    assert registered_era_tree() == pinned.pop("data") and data_changes_beyond_content_updates() == []
    for path, tree in pinned.items():
        r = git("rev-parse", "HEAD:" + path)
        assert r.returncode == 0 and r.stdout.strip() == tree, (path, r.stderr)
    assert git("diff", "--quiet", "HEAD", "--", *pinned).returncode == 0
