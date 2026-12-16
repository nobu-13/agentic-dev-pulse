"""Final closure: the five content-fix revision candidates (scripts/closure_content_revisions.py). Candidates only, never approved."""
import glob
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from adp import legacy_verification as LV  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import revision_contract as RC  # noqa: E402
import closure_content_revisions as CC  # noqa: E402

OUT = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates"
UIDS = sorted(CC.PLAN)


def _verify_as_stored(doc, parent, cand, set_id):
    """A stored closure revision was written under prompt-contract-v3-s. It verifies under that generation through the closed legacy registry
    (pinned commit, exact binding). Under the CURRENT generation the only problem is the stale stamp, and it is never excepted."""
    assert RC.verify_revision(doc, parent, cand) == ["PROMPT_CONTRACT_STALE"]
    return LV.verify_legacy_revision(cand, doc, parent, set_id)


def load(uid):
    return (json.loads((OUT / uid / "record.candidate.json").read_text(encoding="utf-8")),
            json.loads((OUT / uid / "revision.json").read_text(encoding="utf-8")))


def claim(rec, cid):
    return next(c for c in rec["claims"] if c["claim_id"] == cid)


@pytest.mark.parametrize("uid", UIDS)
def test_revision_verifies_against_approved_parent(uid):
    cand, doc = load(uid)
    assert _verify_as_stored(doc, CC.parent_of(uid), cand, "closure-r1") == []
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
        files = PC.registered_revision_paths(str(ROOT / "data"), uid)
        assert len(files) == 1
        _, doc = load(uid)
        assert Path(files[0]).parent.name == doc["parent_content_sha256"][:8]


# ---------------------------------------------------------------------------------------------------------------------------------------
# Batch 2 (reopened items): scripts/closure_content_revisions.py --batch 2
# ---------------------------------------------------------------------------------------------------------------------------------------
OUT2 = ROOT / "docs" / "ops" / "phase-1.1-closure-revision-candidates-r2"
UIDS2 = sorted(CC.PLAN2)


def load2(uid):
    return (json.loads((OUT2 / uid / "record.candidate.json").read_text(encoding="utf-8")),
            json.loads((OUT2 / uid / "revision.json").read_text(encoding="utf-8")))


def quick_texts(rec):
    return [q["text"] for q in rec["source_metadata"]["analysis"]["quick_summary"]]


@pytest.mark.parametrize("uid", UIDS2)
def test_batch2_revision_verifies_against_approved_parent(uid):
    cand, doc = load2(uid)
    assert _verify_as_stored(doc, CC.parent_of(uid), cand, "closure-r2") == []
    assert doc["approval_state"] == "CANDIDATE_UNAPPROVED"
    assert cand["review_status"] == "REVIEW_REQUIRED" and "approval" not in cand
    assert doc["independent_verification"]["state"] == "NONE"
    assert doc["verification"]["verdict"] == "REVIEW" and doc["verification"]["blocking_checks"] == []
    assert doc["finding_ids"] == sorted(CC.PLAN2[uid]) and all(doc["rationale"][f].strip() for f in doc["finding_ids"])
    assert doc["is_new_analysis"] is False and doc["generation_path"] == "HAND_EDITED"


@pytest.mark.parametrize("uid", UIDS2)
def test_batch2_candidate_equals_its_base_plus_the_named_edits(uid):
    cand, _ = load2(uid)
    base = CC.base_of(uid)
    delta = CC.field_delta(base, cand)
    assert delta and all(d["before"] != d["after"] for d in delta)
    if uid != "aidlc-release-v1.0.0":  # the v1.0.0 edit reads the pinned README over the network
        assert CC.edit2(uid, base)["claims"] == cand["claims"]
    assert {c["claim_id"] for c in base["claims"]} <= {c["claim_id"] for c in cand["claims"]}
    # nothing of the delta is a dash that the project style forbids
    assert "\u2014" not in json.dumps(delta, ensure_ascii=False)


@pytest.mark.parametrize("uid,v", [("aidlc-release-v2.8.0", "2.8.0"), ("aidlc-release-v2.8.1", "2.8.1")])
def test_nb001_nb002_scope_in_title_summary_and_quick_summary(uid, v):
    cand, _ = load2(uid)
    for lang, needle in (("en", "CHANGELOG"), ("ja", "CHANGELOG")):
        assert needle in cand["title"][lang] and "Release Notes" in cand["title"][lang]
        assert "Release" in cand["summary"][lang] and "CHANGELOG" in cand["summary"][lang]
    first = quick_texts(cand)[0]
    assert "Release Notes" in first["en"] and "Release Notes" in first["ja"]
    assert "does not show that AWS is unaffected" in first["en"] and "AWS への影響がないことを示すものではありません" in first["ja"]
    assert "does not show that AWS is unaffected" in cand["summary"]["en"] and "AWS への影響がないことを示すものではありません" in cand["summary"]["ja"]
    # no Release Notes text is used as evidence: every reference is a pinned file of the record's one commit
    commits = {e["source_commit_sha"] for e in cand["evidence_references"]}
    assert len(commits) == 1
    assert {e["source_id"] for e in cand["evidence_references"]} <= {"aidlc-git-files", "aidlc-pinned-files"}


@pytest.mark.parametrize("uid,v", [("aidlc-release-v2.8.0", "2.8.0"), ("aidlc-release-v2.8.1", "2.8.1"), ("aidlc-release-v2.8.2", "2.8.2")])
def test_na001_na002_ja132_install_commands_are_history_not_advice(uid, v):
    cand, doc = load2(uid)
    k = claim(cand, "how-to-use-1")["text"]
    assert "not a current recommendation" in k["en"] and "現在の推奨ではありません" in k["ja"]
    assert any("not a current recommendation" in t["en"] and "現在の推奨ではありません" in t["ja"] for t in quick_texts(cand))
    assert "not a current recommendation" in cand["summary"]["en"] or "historical procedure" in cand["summary"]["en"]
    u = claim(cand, "unknowns-92")
    assert u["kind"] == "UNKNOWN" and u["evidence_refs"] == []
    for lang in ("en", "ja"):
        assert "CVE-2026-111497" in u["text"][lang] and "2.11.3" in u["text"][lang] and "2.11.2" in u["text"][lang]
    # the later commit is named in the basis only, never as an evidence reference of this record
    assert CC.LATER_CL["commit"] in u["basis_i18n"]["en"] and CC.LATER_CL["commit"] in u["basis_i18n"]["ja"]
    assert CC.LATER_CL["commit"] not in json.dumps(cand["evidence_references"])
    assert "unknowns-92" in cand["source_metadata"]["analysis"]["sections"]["unknowns"]
    assert "install is safe" not in json.dumps(k) and "recommend" not in u["text"]["en"].replace("not a current recommendation", "")


def test_cve_facts_match_the_pinned_2_11_3_record():
    rec = CC.parent_of("aidlc-release-v2.11.3")
    refs = {e["ref_id"]: e for e in rec["evidence_references"]}
    e9 = refs["e9"]
    assert "CVE-2026-111497" in e9["excerpt"] and e9["source_commit_sha"] == CC.LATER_CL["commit"]
    assert e9["blob_sha"] == CC.LATER_CL["blob_sha"] and e9["line_start"] == CC.LATER_CL["line"]
    text = " ".join(c["text"]["en"] for c in rec["claims"])
    assert "2.11.2 or earlier" in text and "Bun 1.4.4" in text


def test_nc001_copy_install_condition_in_both_languages():
    cand, _ = load2("aidlc-release-v2.12.0")
    k = claim(cand, "how-to-use-11")
    assert "On a copy install" in k["text"]["en"] and "where Bun still loads a project's `.env`" in k["text"]["en"]
    assert "コピーインストール" in k["text"]["ja"] and "Bun がプロジェクトの `.env` を読み込む場合" in k["text"]["ja"]
    assert "not a pinned file" in k["basis_i18n"]["en"] and "固定ファイルではない" in k["basis_i18n"]["ja"]
    # the README of this commit is not cited (it is not one of the six pinned files)
    assert all(e["path"] == "CHANGELOG.md" for e in cand["evidence_references"])


def test_na004_aws_wording_names_subject_and_source_scope():
    cand, _ = load2("aidlc-release-v1.0.0")
    k = claim(cand, "aws-developer-impact-1")["text"]
    assert "no AWS connection was found in the sources read" not in k["en"]
    assert "were not read" in k["en"] and "読んでいない" in k["ja"]
    q = quick_texts(cand)[6]
    assert "depends on AWS" not in q["en"] and "AWS に依存します" not in q["ja"]
    assert "according to the README" in q["en"] and "README によれば" in q["ja"]


def test_nb005_alpha_caution_from_the_pinned_readme():
    cand, _ = load2("aidlc-release-v1.0.0")
    p3 = next(e for e in cand["evidence_references"] if e["ref_id"] == "p3")
    pin = next(p for p in json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"] if p["source_id"] == "aidlc-pinned-files")
    pins = {(p["path"], p["commit"], p["blob_sha"], p["content_sha256"]) for p in pin["final_eligibility"]["use_scope_pins"]}
    assert (p3["path"], p3["source_commit_sha"], p3["blob_sha"], p3["source_content_sha256"]) in pins
    assert (p3["line_start"], p3["line_end"]) == (3, 5) and p3["source_id"] == "aidlc-pinned-files"
    k = claim(cand, "constraints-1")
    assert "p3" in k["evidence_refs"]
    assert "Preview" in k["text"]["en"] and "Preview" in k["text"]["ja"] and "GA" in k["text"]["en"] and "GA" in k["text"]["ja"]


def test_na008_cumulative_claims_are_existing_context():
    cand, _ = load2("aidlc-release-v2.7.0")
    existing = sorted(c["claim_id"] for c in cand["claims"] if c.get("scope") == "EXISTING_CONTEXT")
    assert existing == sorted(["specific-changes-%d" % i for i in range(2, 10)] + ["security-considerations-1", "security-considerations-2"])
    assert claim(cand, "specific-changes-1")["scope"] == "CHANGED_IN_VERSION" and claim(cand, "how-to-use-2")["scope"] == "CHANGED_IN_VERSION"


def test_na005_summary_carries_the_not_shipped_plugin_condition():
    cand, _ = load2("aidlc-release-v2.11.1")
    assert "plugin AI-DLC does not ship" in cand["summary"]["en"]
    assert "同梱していないプラグイン" in cand["summary"]["ja"] and "AI-DLC 自身のプラグインの名前は変わりません" in cand["summary"]["ja"]
    assert len(cand["summary"]["en"]) <= 1500


def test_b004_quick_summary_separates_the_readme_caution_from_the_missing_information():
    cand, _ = load2("aidlc-release-v0.1.8")
    t = quick_texts(cand)[7]
    assert "come from the README" in t["en"] and "separate from the missing compatibility information" in t["en"]
    assert "README によるもの" in t["ja"] and "別の事柄" in t["ja"]


def test_batch2_stale_base_is_refused():
    once = CC.edit2("aidlc-release-v2.8.2", CC.base_of("aidlc-release-v2.8.2"))
    with pytest.raises(SystemExit):
        CC.edit2("aidlc-release-v2.8.2", once)


def test_batch2_generator_refuses_a_non_empty_output_directory():
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "closure_content_revisions.py"), "--batch", "2", "--out", str(OUT2)], capture_output=True, text=True)
    assert p.returncode == 2 and "append-only" in p.stderr


# NA-013: Metadata-only candidates
MO_FILES = sorted((OUT2 / "metadata-only").glob("*.candidate.json"))


def mo_load(version):
    return json.loads((OUT2 / "metadata-only" / ("aidlc-metadata-only-%s.candidate.json" % version)).read_text(encoding="utf-8"))


def test_metadata_only_candidates_cover_the_seven_versions():
    assert [p.name for p in MO_FILES] == ["aidlc-metadata-only-%s.candidate.json" % v for v in CC.MO_VERSIONS]


@pytest.mark.parametrize("version", CC.MO_VERSIONS)
def test_metadata_only_candidate_evidence_and_consistency(version):
    import hashlib
    d = mo_load(version)
    rec = CC.parent_of("aidlc-metadata-only-" + version)
    assert d["schema"] == CC.MO_SCHEMA and d["record_kind"] == "METADATA_ONLY" and d["analysis_state"] == "NOT_ANALYZED"
    assert d["review_status"] == "REVIEW_REQUIRED" and d["approval_state"] == "CANDIDATE_UNAPPROVED" and "approval" not in d
    assert d["parent_content_sha256"] == rec["content_sha256"] and d["finding_ids"] == ["NA-013"]
    own, later = d["own_tag_commit"], d["follow_up_changelog"]
    # the version's own tag commit and the later commit are different and are not mixed
    assert own["commit"] == rec["commit_sha"] and later["commit"] != own["commit"] and own["has_section"] is False
    assert later["commit"] in dict((c, c) for _, c in CC.LATER_TAGS) and later["tag"] in dict(CC.LATER_TAGS)
    assert dict(CC.LATER_TAGS)[later["tag"]] == later["commit"]
    order = [t for t, _ in CC.LATER_TAGS]
    assert order.index(later["tag"]) > (order.index(version) if version in order else -1)
    assert later["heading"].startswith("## [%s]" % version.lstrip("v")) and later["line_start"] <= later["line_end"]
    for h in ("blob_sha",):
        assert len(later[h]) == 40
    for h in ("file_sha256", "range_sha256"):
        assert len(later[h]) == 64
    assert later["url"].endswith("/blob/%s/CHANGELOG.md#L%d-L%d" % (later["commit"], later["line_start"], later["line_end"])) or later["line_start"] == later["line_end"]
    assert d["unanalyzed_reason"]["code"] == rec["reason_not_analyzable"]["code"]
    # JA and EN carry the same facts
    for lang in ("en", "ja"):
        t = d["display_text"][lang]
        for fact in (own["commit"][:8], later["commit"][:8], later["tag"], later["blob_sha"][:8], "L%d-L%d" % (later["line_start"], later["line_end"])):
            assert fact in t
        assert "\u2014" not in t
    # nothing is said about the content of the later section
    assert "No analysis" in d["display_text"]["en"] and "分析なし" in d["display_text"]["ja"]
    body = {k: v for k, v in d.items() if k != "candidate_hash"}
    assert d["candidate_hash"] == hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def test_metadata_only_v015_matches_the_existing_evidence_file():
    d = mo_load("v0.1.5")
    ev = json.loads((ROOT / "packages" / "aidlc" / "metadata-only-evidence.json").read_text(encoding="utf-8"))["entries"]["aidlc-metadata-only-v0.1.5"]["later_section"]
    assert (d["follow_up_changelog"]["tag"], d["follow_up_changelog"]["commit"], d["follow_up_changelog"]["line_start"]) == (ev["tag"], ev["commit"], ev["line"])


def test_section_range_and_fetch_failure_paths():
    lines = ["# Changelog", "", "## [0.1.2] - x", "a", "", "## [0.1.1] - y", "b", ""]
    assert CC.section_range(lines, "0.1.2") == (3, 4)
    assert CC.section_range(lines, "0.1.1") == (6, 7)
    assert CC.section_range(lines, "0.1.0") is None
    rec = {"update_id": "u", "commit_sha": "c0", "content_sha256": "x", "release_classification": "FORMAL_RELEASE", "reason_not_analyzable": {"code": "NO_CHANGELOG_FILE"}}
    files = {"c0": None}
    with pytest.raises(SystemExit):
        CC.build_metadata_only("v0.1.0", rec, lambda c: files.get(c))  # no later CHANGELOG has a section: refused, nothing is invented
