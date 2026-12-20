"""Content review rules (WP4) and complexity-aware analysis (WP5). Each regression case uses the wording that the integrated
review found in the real candidates (the `before` text of the change logs) and the corrected wording, so a test fails when the
rule is reverted. Deterministic checks do not show semantic correctness; these tests pin only what the rules are meant to catch."""
import copy
import hashlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import gate as G  # noqa: E402
from adp import quality as Q  # noqa: E402

REPO = os.path.join(os.path.dirname(__file__), "..", "..")
CAND = os.path.join(REPO, "docs", "evidence", "phase-1", "integrated-content-improvement", "candidates")


def L(en, ja):
    return {"en": en, "ja": ja}


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def rec(claims=None, summary=None, quick=None, sections=None, evidence=None, title=None, **kw):
    claims = claims if claims is not None else [
        {"claim_id": "specific-changes-1", "kind": "FACT", "text": L("A change.", "変更です。"), "evidence_refs": ["e1"]}]
    ev = evidence if evidence is not None else [
        {"ref_id": "e1", "update_id": "u", "locator": "CHANGELOG.md:section-line-1", "reference_type": "QUOTE", "excerpt": "a change",
         "quote_sha256": sha("a change"), "source_kind": "GIT_FILE"}]
    r = {"update_id": "u", "version": "v2.1.4", "product": "AI-DLC Workflows (x/y)", "package": "aidlc", "source_type": "github_release",
         "release_status": "stable", "title": title or L("AI-DLC v2.1.4: Main technical changes", "AI-DLC v2.1.4: 主な技術的変更"),
         "summary": summary or L("Summary.", "概要です。"), "claims": claims, "flagged_claims": [], "evidence_references": ev,
         "source_metadata": {"analysis": {"quick_summary": quick or [], "sections": sections or {"specific_changes": [c["claim_id"] for c in claims]}}}}
    r.update(kw)
    return r


def codes(rec_, sev=None, **kw):
    return sorted({f["code"] for f in Q.content_findings(rec_, include_conditions=False, **kw) if sev is None or f["severity"] == sev})


def one_claim(cid, section, en, ja, kind="FACT", **extra):
    c = {"claim_id": cid, "kind": kind, "text": L(en, ja), "evidence_refs": ["e1"]}
    c.update(extra)
    return rec(claims=[c], sections={section: [cid]})


# ---- 1. v2.11.5 dangerous deletion recommendation -------------------------------------------------------------------------

OLD_REMOVE_EN = "Remove words without a flag name from `aidlc engine worktree` commands (the `30` in `purge --slug payments 30`), or give them their flag name."
OLD_REMOVE_JA = "`aidlc engine worktree` コマンドから、フラグ名のない語(`purge --slug payments 30` の `30`)を取り除くか、フラグ名を付けます。"
NEW_REMOVE_EN = ("Do not make a failing call pass by deleting the word: a `purge` without the filter deleted every parked attempt for that slug. "
                 "Give the value with its own flag name as the printed message lists it, and check the call before you run it.")
NEW_REMOVE_JA = "失敗する呼び出しを、語を削除して通そうとしないでください。値には、表示されたメッセージが示すフラグ名を付け、実行する前に呼び出しを確認してください。"


def test_v2_11_5_dangerous_deletion_recommendation_is_a_distinct_review_finding():
    bad = one_claim("how-to-use-6", "how_to_use", OLD_REMOVE_EN, OLD_REMOVE_JA)
    fs = [f for f in Q.content_findings(bad, include_conditions=False) if f["code"] == "DANGEROUS_RECOMMENDATION"]
    assert fs and all(f["severity"] == "REVIEW" and f["safety_critical"] for f in fs)
    assert {"en", "ja"} <= {f["detail"][:2] for f in fs}
    assert "DANGEROUS_RECOMMENDATION" not in codes(one_claim("how-to-use-6", "how_to_use", NEW_REMOVE_EN, NEW_REMOVE_JA))


def test_dangerous_finding_never_yields_a_clean_verdict_and_is_not_buried():
    bad = one_claim("how-to-use-6", "how_to_use", OLD_REMOVE_EN, OLD_REMOVE_JA)
    v = Q.content_verdict(Q.content_findings(bad, include_conditions=False))
    assert v["verdict"] == "REVIEW_REQUIRED" and v["quality_clean"] is False and v["safety_critical"]
    # a warning-only record is clean, a BLOCK record is BLOCK
    assert Q.content_verdict([{"severity": "WARNING", "safety_critical": False}])["quality_clean"] is True
    assert Q.content_verdict([{"severity": "BLOCK", "safety_critical": False}, {"severity": "REVIEW", "safety_critical": False}])["verdict"] == "BLOCK"
    # the Gate gives it its own check id and a DANGER prefix; the verdict is not PASS
    res = G._Result(G.resolve_severity(G.DEFAULT_CONFIG))
    G._content_review(res, bad, "u")
    failed = {c["id"]: c for c in res.checks if c["result"] == "FAILED"}
    assert "content.dangerous_recommendation" in failed and failed["content.dangerous_recommendation"]["detail"].startswith("DANGER")
    assert res.verdict() == "REVIEW"


# ---- 2. v2.1.4 Artifact Guard offered in place of the approval gate ---------------------------------------------------------

OLD_GUARD_EN = ("If AI-DLC runs unattended from CI, auto-approval that relied on `--test-run` stops working, so the pipeline may need to "
                "drive gates normally or use `AIDLC_SKIP_ARTIFACT_GUARD=1`.")
OLD_GUARD_JA = "CI から非対話で実行している場合、ゲートを通常どおり駆動するか `AIDLC_SKIP_ARTIFACT_GUARD=1` を使うようにパイプラインの書き換えが必要になる可能性があります。"
NEW_GUARD_EN = ("A pipeline that relied on `--test-run` must now drive the gates normally. `AIDLC_SKIP_ARTIFACT_GUARD=1` is not a substitute for approval: "
                "it is the sole remaining bypass of the artifact guard, named only for synthetic CI runs.")
NEW_GUARD_JA = "`--test-run` に頼っていたパイプラインは、ゲートを通常どおり駆動する必要があります。`AIDLC_SKIP_ARTIFACT_GUARD=1` は承認の代わりにはなりません。"


def test_v2_1_4_artifact_guard_offered_for_the_approval_gate():
    bad = one_claim("aws-developer-impact-1", "aws_developer_impact", OLD_GUARD_EN, OLD_GUARD_JA)
    got = codes(bad)
    assert "APPROVAL_GUARD_CONFLATION" in got and "PROTECTION_DISABLE_RECOMMENDATION" in got
    good = codes(one_claim("aws-developer-impact-1", "aws_developer_impact", NEW_GUARD_EN, NEW_GUARD_JA))
    assert "APPROVAL_GUARD_CONFLATION" not in good and "PROTECTION_DISABLE_RECOMMENDATION" not in good


# ---- 3. v2.12.0 compatibility-8: EN and JA describe different things ----------------------------------------------------------

def test_v2_12_0_compatibility_8_swapped_code_tokens_block():
    en = ("After `aidlc update` on a native install, the first chat start in each project runs the same refresh as `aidlc config`. "
          "It ends with `Each project catches up the next time you open it.`")
    ja = ("リモートでの新しいチーム作業は、Unit の記録を `refs/aidlc/claims/<intent-id8>/<unit>` に、計画を `refs/aidlc/plans/<intent-id8>` に保持します。"
          "リードのプロジェクトでの `aidlc unit claim` は終了コード 1 になります。")
    bad = one_claim("compatibility-8", "compatibility", en, ja)
    f = [x for x in Q.content_findings(bad, include_conditions=False) if x["code"] == "ENJA_CODE_TOKEN_SWAP"]
    assert f and f[0]["severity"] == "BLOCK" and f[0]["category"] == "DETERMINISTIC"
    fixed_en = ("New team work keeps each Unit's record under `refs/aidlc/claims/<intent-id8>/<unit>` and the plan under `refs/aidlc/plans/<intent-id8>`. "
                "`aidlc unit claim` in the lead's project exits with code 1.")
    assert "ENJA_CODE_TOKEN_SWAP" not in codes(one_claim("compatibility-8", "compatibility", fixed_en, ja))


# ---- 4. v2.1.6 synthetic CI mistranslation ---------------------------------------------------------------------------------

def test_v2_1_6_synthetic_ci_mistranslation_is_a_review_candidate():
    en = "The variable is for synthetic CI runs that drive transitions against bare fixtures."
    bad = one_claim("specific-changes-5", "specific_changes", en, "この環境変数は、素の fixture に対して遷移を実行する同期的な CI 向けです。")
    f = [x for x in Q.content_findings(bad, include_conditions=False) if x["code"] in ("ENJA_SEMANTIC_CANDIDATE", "UNNATURAL_TRANSLATION")]
    assert any(x["code"] == "ENJA_SEMANTIC_CANDIDATE" and x["severity"] == "REVIEW" and "同期的な" in x["detail"] for x in f)
    assert any(x["code"] == "UNNATURAL_TRANSLATION" and x["severity"] == "WARNING" for x in f)
    good = one_claim("specific-changes-5", "specific_changes", en, "この環境変数は、最小限の fixture に対して遷移を実行する模擬 CI(テスト用の CI)向けです。")
    assert not [x for x in Q.content_findings(good, include_conditions=False) if x["code"] in ("ENJA_SEMANTIC_CANDIDATE", "UNNATURAL_TRANSLATION")]


# ---- 5. v2.11.2 over-claimed equivalence -------------------------------------------------------------------------------------

def test_v2_11_2_overclaimed_equivalence():
    old = one_claim("use-cases-1", "use_cases", "Teams that mix several coding tools can rely on the same approval behavior across tools.",
                    "複数のツールを併用するチームは、ツールをまたいで同じ承認の挙動を期待できます。", kind="INFERENCE", basis="b")
    new = one_claim("use-cases-1", "use_cases", "Teams that mix several coding tools may see fewer tool-specific refusals. Some per-tool differences remain.",
                    "複数のツールを併用するチームでは、ツール固有の拒否が減る可能性があります。ツールごとの違いは一部残ります。", kind="INFERENCE", basis="b")
    f = [x for x in Q.content_findings(old, include_conditions=False) if x["code"] == "OVERCLAIM_CANDIDATE"]
    assert f and f[0]["severity"] == "REVIEW"
    assert "OVERCLAIM_CANDIDATE" not in codes(new)
    unmeasured = one_claim("use-cases-1", "use_cases", "This cuts review time by 40%.", "レビュー時間が 40% 短縮されます。", kind="INFERENCE", basis="b")
    assert "OVERCLAIM_CANDIDATE" in codes(unmeasured)


# ---- 6. Tag-only invalid QUOTE Evidence ----------------------------------------------------------------------------------------

def tag_meta(excerpt="github_release_exists=false (tag only, no GitHub Release)"):
    return {"ref_id": "e2", "update_id": "u", "locator": "github-tag-commit-metadata:status-and-date", "reference_type": "QUOTE", "excerpt": excerpt,
            "quote_sha256": sha(excerpt), "source_kind": "TAG_META", "source_id": "aidlc-tags", "url": "https://github.com/o/r/commit/" + "a" * 40}


def test_tag_only_pipeline_status_line_is_not_a_valid_quote():
    ev = rec()["evidence_references"] + [tag_meta()]
    bad = rec(evidence=ev, source_type="github_tag", release_status="unknown")
    f = [x for x in Q.content_findings(bad, include_conditions=False) if x["code"] == "QUOTE_NOT_VERBATIM"]
    assert f and f[0]["severity"] == "BLOCK"
    link = {k: v for k, v in tag_meta().items() if k not in ("excerpt", "quote_sha256")}
    link["reference_type"] = "LINK"
    ok = rec(evidence=rec()["evidence_references"] + [link], source_type="github_tag", release_status="unknown")
    assert "QUOTE_NOT_VERBATIM" not in codes(ok)


def test_quote_must_match_its_hash_and_the_official_lines():
    e = copy.deepcopy(rec()["evidence_references"])
    e[0]["excerpt"] = "a changed excerpt"
    assert "QUOTE_MISMATCH" in codes(rec(evidence=e))
    r = rec()
    assert "QUOTE_MISMATCH" not in codes(r, source_lines={"e1": "- a   change was made"})
    assert "QUOTE_MISMATCH" in codes(r, source_lines={"e1": "- something else entirely"})


def test_invalid_evidence_references_block():
    c = [{"claim_id": "specific-changes-1", "kind": "FACT", "text": L("A.", "あ。"), "evidence_refs": ["e1", "e99"]}]
    assert "EVIDENCE_REF_INVALID" in codes(rec(claims=c), sev="BLOCK")
    q = rec(quick=[{"kind": "FACT", "text": L("A.", "あ。"), "claim_ids": ["nope-1"]}])
    assert "EVIDENCE_REF_INVALID" in codes(q, sev="BLOCK")


# ---- 7. Metadata-only valid title and 8. title rules for analyzed articles ------------------------------------------------------

def test_metadata_only_title_rule_accepts_version_centric_titles():
    assert Q.metadata_only_title_findings(L("v0.1.0", "v0.1.0"), "v0.1.0", "FORMAL_RELEASE") == []
    assert Q.metadata_only_title_findings(L("AI-DLC v0.1.0 (metadata only)", "AI-DLC v0.1.0(メタデータのみ)"), "v0.1.0", "FORMAL_RELEASE") == []
    bad = Q.metadata_only_title_findings(L("AI-DLC v0.1.0: Main technical changes", "AI-DLC v0.1.0: 主な技術的変更"), "v0.1.0", "FORMAL_RELEASE")
    assert bad and all(f["severity"] == "BLOCK" for f in bad)
    assert Q.metadata_only_title_findings(L("v2.1.1 (stable release)", "v2.1.1 安定版"), "v2.1.1", "TAG_ONLY")
    assert Q.metadata_only_title_findings(L("something", "something"), "v2.1.1", "TAG_ONLY")


@pytest.mark.parametrize("en,ja", [("v2.11.2", "v2.11.2"), ("AIDLC v2.11.2 (stable)", "AIDLC v2.11.2(安定版)"), ("AI-DLC v2.11.2", "AI-DLC v2.11.2")])
def test_version_number_only_title_blocks_for_an_analyzed_article(en, ja):
    assert "TITLE_VERSION_ONLY" in codes(rec(title=L(en, ja), version="v2.11.2"), sev="BLOCK")
    assert "TITLE_VERSION_ONLY" not in codes(rec(version="v2.11.2", title=L("AI-DLC v2.11.2: Main technical changes", "AI-DLC v2.11.2: 主な技術的変更")))


def test_release_class_must_be_consistent():
    assert "RELEASE_CLASS_WRONG" in codes(rec(source_type="github_tag", release_status="stable"), sev="BLOCK")
    assert "RELEASE_CLASS_WRONG" in codes(rec(source_type="github_release", release_status="unknown"), sev="BLOCK")
    tagged = rec(source_type="github_tag", release_status="unknown", title=L("AI-DLC v2.1.4 (stable release)", "AI-DLC v2.1.4(安定版)"))
    assert "RELEASE_CLASS_WRONG" in codes(tagged, sev="BLOCK")
    assert "RELEASE_CLASS_WRONG" not in codes(rec(source_type="github_tag", release_status="unknown"))


def test_versionless_kiro_dev_web_entry_needs_no_version_but_everything_else_does():
    web = dict(version=None, source_type="changelog_page", canonical_key="https://kiro.dev/changelog/web/x", release_status="unknown",
               published_date={"value": "2025-12-02", "precision": "day"})
    assert "REQUIRED_INFO_MISSING" not in codes(rec(**web), sev="BLOCK")
    assert "REQUIRED_INFO_MISSING" not in codes(rec(**{**web, "source_type": "blog_post"}), sev="BLOCK")
    for bad in ({"published_date": None}, {"canonical_key": ""}, {"source_type": "github_tag", "release_status": "stable"},
                {"source_type": "github_release", "release_status": "stable"}):
        assert "REQUIRED_INFO_MISSING" in codes(rec(**{**web, **bad}), sev="BLOCK"), bad
    assert "REQUIRED_INFO_MISSING" in codes(rec(**{**web, "update_id": ""}), sev="BLOCK")  # the other required fields still apply


def test_missing_required_information_blocks():
    r = rec()
    r["summary"] = L("", "概要")
    assert "REQUIRED_INFO_MISSING" in codes(r, sev="BLOCK")
    assert "REQUIRED_INFO_MISSING" in codes(rec(claims=[], sections={}), sev="BLOCK")


# ---- 9. legitimate EN/JA expression difference and grounded CONTEXTUAL_IMPACT -----------------------------------------------

def test_legitimate_enja_expression_differences_are_not_blocked():
    cases = [
        ("Run `aidlc update --version <release>`; it exits with code 1 on failure (since v2.12.0).",
         "`aidlc update --version <リリース>` を実行します。失敗すると終了コード 1 になります(v2.12.0 以降)。"),
        ("Set `AIDLC_UNATTENDED=1` for unattended runs.", "無人実行では AIDLC_UNATTENDED=1 を設定します。"),
        ("The file `.claude/settings.json` keeps the values.", "値は共有の設定ファイル(`.claude/settings.json`)に残り、`harness.json` には残りません。"),
    ]
    for en, ja in cases:
        r = one_claim("how-to-use-1", "how_to_use", en, ja)
        assert not [f for f in Q.content_findings(r, include_conditions=False) if f["severity"] == "BLOCK"], en
    # a one-sided extra token is a WARNING about notation, never a BLOCK
    partial = one_claim("how-to-use-1", "how_to_use", "Set `A_FLAG` and `B_FLAG`.", "`A_FLAG` を設定します。`C_FLAG` は不要です。")
    got = {f["code"]: f["severity"] for f in Q.content_findings(partial, include_conditions=False)}
    assert got.get("CODE_NOTATION_DIFFERENCE") == "WARNING" and "ENJA_CODE_TOKEN_SWAP" not in got
    # spelled-out numbers are not a mismatch
    assert not [f for f in Q.content_findings(one_claim("a-1", "specific_changes", "It adds one flag.", "フラグを 1 つ追加します。"), include_conditions=False)
                if f["code"] == "ENJA_SEMANTIC_CANDIDATE"]


def test_enja_number_and_exit_code_differences_are_review_candidates_not_block():
    r = one_claim("a-1", "specific_changes", "It exits with code 2 after 30 retries.", "30 回の再試行の後、終了コード 1 になります。")
    got = {f["code"]: f["severity"] for f in Q.content_findings(r, include_conditions=False)}
    assert got.get("ENJA_SEMANTIC_CANDIDATE") == "REVIEW" and "BLOCK" not in got.values()


def contextual(**over):
    c = {"claim_id": "aws-developer-impact-1", "kind": "INFERENCE", "classification": "CONTEXTUAL_IMPACT", "evidence_refs": ["e1"],
         "text": L("The CHANGELOG names no AWS service. If your AWS project uses unattended CI, approval now needs a human turn.",
                   "変更記録は AWS のサービスに言及していません。AWS のプロジェクトが無人 CI を使う場合、承認には人の操作が必要になります。"),
         "basis": "The CHANGELOG states the refusal condition; the link to AWS projects is an assumption.",
         "contextual": {"assumed_aws_context": L("An AWS project runs AI-DLC in CI.", "AWS のプロジェクトが CI で AI-DLC を実行している。"),
                        "reasoning": L("The same condition applies.", "同じ条件が当てはまる。"),
                        "applicability_conditions": [L("Only when unattended.", "無人の場合のみ。")],
                        "unverified_items": [L("Not verified on AWS.", "AWS では未確認。")]}}
    c.update(over)
    return c


def test_grounded_contextual_impact_is_allowed_without_an_aws_service_name():
    r = rec(claims=[contextual()], sections={"aws_developer_impact": ["aws-developer-impact-1"]})
    assert "AWS_RELEVANCE_WEAK" not in codes(r) and Q.aws_record_problems(r) == []
    weak = contextual(basis="")
    weak["contextual"] = {"reasoning": L("r", "r")}
    got = [f for f in Q.content_findings(rec(claims=[weak], sections={"aws_developer_impact": ["aws-developer-impact-1"]}), include_conditions=False)
           if f["code"] == "AWS_RELEVANCE_WEAK"]
    assert got and got[0]["severity"] == "REVIEW" and "basis" in got[0]["detail"] and "premises" in got[0]["detail"]
    as_fact = contextual(kind="FACT")
    assert "AWS_RELEVANCE_WEAK" in codes(rec(claims=[as_fact], sections={"aws_developer_impact": ["aws-developer-impact-1"]}))


# ---- Summary, style, severity discipline --------------------------------------------------------------------------------------

def test_mandatory_action_missing_in_the_summary_is_a_review_candidate():
    c = [{"claim_id": "how-to-use-1", "kind": "FACT", "evidence_refs": ["e1"],
          "text": L("Do not run `aidlc purge` on a shared slug.", "共有 slug に対して `aidlc purge` を実行しないでください。")}]
    r = rec(claims=c, sections={"how_to_use": ["how-to-use-1"]}, summary=L("A release.", "リリースです。"))
    assert "SUMMARY_MANDATORY_ACTION_MISSING" in codes(r, sev="REVIEW")
    r2 = rec(claims=c, sections={"how_to_use": ["how-to-use-1"]}, summary=L("A release. Do not run `aidlc purge` on a shared slug.", "リリースです。`aidlc purge` は共有 slug で実行しないでください。"))
    assert "SUMMARY_MANDATORY_ACTION_MISSING" not in codes(r2)


def test_style_findings_are_warnings_and_never_change_a_verdict():
    r = one_claim("a-1", "specific_changes", "The bundle schema is checked by the quality gate verdict.", "バンドルを確認します。")
    f = Q.content_findings(r, include_conditions=False)
    assert [x for x in f if x["code"] == "PIPELINE_TERM_EXPOSED" and x["severity"] == "WARNING"]
    res = G._Result(G.resolve_severity(G.DEFAULT_CONFIG))
    res.fail("content.pipeline_term_exposed", "x", "u")
    assert res.verdict() == "PASS" and res.as_dict()["reason_codes"] == []


def test_only_mechanically_certain_rules_are_block_and_locked():
    blocks = {c for c, (s, _) in Q.CONTENT_RULES.items() if s == "BLOCK"}
    assert blocks == {"EVIDENCE_REF_INVALID", "QUOTE_MISMATCH", "QUOTE_NOT_VERBATIM", "ENJA_CODE_TOKEN_SWAP", "RELEASE_CLASS_WRONG",
                      "REQUIRED_INFO_MISSING", "TITLE_VERSION_ONLY", "EDIT_MARKER_INVALID"}
    for c in blocks:
        assert Q.gate_check_id(c) in G.LOCKED_BLOCK
        with pytest.raises(G.ConfigError):
            G.resolve_severity({"severity": {Q.gate_check_id(c): "REVIEW"}})
    for c in Q.SAFETY_CRITICAL:
        assert Q.CONTENT_RULES[c][0] == "REVIEW" and Q.CONTENT_RULES[c][1] == "SEMANTIC_CANDIDATE"
    assert Q.CONTENT_RULES["UNNATURAL_TRANSLATION"][0] == "WARNING"


# ---- edited revision marker ------------------------------------------------------------------------------------------------------

def edited(**over):
    cr = {"kind": "LIMITED_EDIT_OF_AGENT_OUTPUT", "is_new_analysis": False, "reanalysis_run": False, "base_output_sha256": "a" * 64,
          "revised_output_sha256": "b" * 64, "finding_ids": ["INT-1"], "human_approved": False}
    cr.update(over)
    r = rec()
    r["source_metadata"]["analysis"]["output_sha256"] = "b" * 64
    r["source_metadata"]["content_revision"] = cr
    return r


def test_edited_revision_must_not_pose_as_a_new_analysis():
    assert Q.edit_marker_problems(edited()) == []
    assert Q.edit_marker_problems(rec()) == []
    assert Q.edit_marker_problems(edited(is_new_analysis=True))
    assert Q.edit_marker_problems(edited(base_output_sha256=None))
    assert Q.edit_marker_problems(edited(revised_output_sha256="c" * 64))
    assert Q.edit_marker_problems(edited(human_approved=True))
    assert "EDIT_MARKER_INVALID" in codes(edited(is_new_analysis=True), sev="BLOCK")


# ---- committed revised candidates ---------------------------------------------------------------------------------------------------

def _candidates():
    for v in sorted(os.listdir(CAND)):
        r = json.load(open(os.path.join(CAND, v, "record.json"), encoding="utf-8"))
        if "claims" in r:
            yield v, r


def test_revised_candidates_have_no_content_block_and_carry_the_edit_marker():
    n = 0
    for v, r in _candidates():
        n += 1
        assert [f for f in Q.content_findings(r, include_conditions=False) if f["severity"] == "BLOCK"] == [], v
        cr = r["source_metadata"]["content_revision"]
        assert cr["is_new_analysis"] is False and cr["base_output_sha256"] and r["review_status"] == "REVIEW_REQUIRED"
    assert n == 27


def test_the_old_tag_only_status_quotes_are_gone_from_the_revised_candidates():
    for v, r in _candidates():
        assert not [e for e in r["evidence_references"] if e.get("source_kind") == "TAG_META" and e.get("reference_type") == "QUOTE"
                    and e["locator"].endswith(":status-and-date")], v


# ---- WP5: complexity-aware analysis ---------------------------------------------------------------------------------------------------

def bundle(n_items, item_chars=300, risky_every=0, commit="c" * 40):
    lines, chunks, ln = [], [], 1
    unit = 0
    heads = max(1, n_items // 10)
    for h in range(heads):
        unit += 1
        lines.append({"ref_id": "e%d" % (len(lines) + 3), "text": "### Heading %d" % h, "file_line": ln, "unit_id": "u%d" % unit, "unit_kind": "head"})
        ln += 1
        for i in range(n_items // heads):
            unit += 1
            t = ("Item %d-%d only when X. " % (h, i)) + "x" * item_chars
            if risky_every and i % risky_every == 0:
                t = "breaking: purge removed. " + t
            lines.append({"ref_id": "e%d" % (len(lines) + 3), "text": t, "file_line": ln, "unit_id": "u%d" % unit, "unit_kind": "item"})
            ln += 1
    chars = sum(len(x["text"]) + 1 for x in lines)
    chunks.append({"chunk_id": "c1", "char_count": chars, "lines": lines})
    return {"changelog_section": {"chunks": chunks, "commit_sha": commit, "section_range": {"chars": chars}, "unanalyzed_ranges": [], "truncated": False}}


def test_normal_section_keeps_the_standard_flow():
    b = bundle(10, 100)
    cx = AG.assess_complexity(b)
    assert cx["mode"] == "STANDARD" and cx["reasons"] == []


def test_large_or_high_risk_sections_are_split_by_change_unit_without_truncation():
    big = bundle(80, 300)
    cx = AG.assess_complexity(big)
    assert cx["mode"] == "UNIT_SPLIT" and "SIZE" in cx["reasons"] and cx["provisional_threshold_chars"] == 20000
    many = bundle(70, 5)
    assert "COUNT" in AG.assess_complexity(many)["reasons"] and many["changelog_section"]["section_range"]["chars"] < 20000
    risky = bundle(40, 300, risky_every=5)
    assert AG.assess_complexity(risky)["reasons"] == ["RISK"]
    assert AG.assess_complexity(bundle(10, 100, risky_every=1))["mode"] == "STANDARD"  # risk alone in a small section does not split
    rows = AG.change_unit_worksheet(big)
    assert len(rows) > 1
    all_refs = [r for row in rows for r in row["evidence_refs"]]
    assert sorted(all_refs) == sorted(ln["ref_id"] for c in big["changelog_section"]["chunks"] for ln in c["lines"])  # every line once
    assert all(row["commit"] == "c" * 40 and all(row[k] is None for k in AG.UNIT_FIELDS) for row in rows)
    assert all(row["char_count"] <= AG.MAX_CHUNK_CHARS + 400 for row in rows)  # split at bullet boundaries only


def fill(rows, **over):
    out = []
    for r in rows:
        r = dict(r)
        r.update(change="c", applicability_conditions=["only when X"], exception_conditions=[], severity="LOW", breaking_change=False,
                 required_action="none", unconfirmed_items=[])
        r.update(over)
        out.append(r)
    return out


def test_unit_worksheet_checks_commit_refs_fields_and_conditions():
    b = bundle(40, 300)
    rows = AG.change_unit_worksheet(b)
    assert AG.unit_worksheet_problems(b, fill(rows)) == []
    assert AG.unit_worksheet_problems(b, rows)  # nothing filled
    assert any("commit" in e for e in AG.unit_worksheet_problems(b, fill(rows, commit="d" * 40)))
    assert any("no row" in e for e in AG.unit_worksheet_problems(b, fill(rows)[:-1]))
    assert any("condition words" in e for e in AG.unit_worksheet_problems(b, fill(rows, applicability_conditions=[], exception_conditions=[])))
    trunc = copy.deepcopy(b)
    trunc["changelog_section"]["unanalyzed_ranges"] = [{"first_line": 90, "last_line": 99, "reason": "INPUT_BUDGET"}]
    assert any("unanalyzed" in e for e in AG.unit_worksheet_problems(trunc, fill(rows)))


def test_conditions_must_survive_the_merge():
    rows = fill(AG.change_unit_worksheet(bundle(40, 300)), applicability_conditions=["only with `--keep` on v2.12.0"])
    assert AG.lost_condition_problems(rows, "The flag `--keep` keeps the file.") == []
    assert AG.lost_condition_problems(rows, "Nothing relevant here.")


def test_prompt_requirements_carry_the_evidence_first_order_and_the_unit_rule():
    text = " ".join(DU.REQUIREMENTS)
    for needle in ("1 confirm the official Evidence", "7 reflect the result", "basis, its premises, its reasoning", "method is unconfirmed",
                   "CONTEXTUAL_IMPACT", "UNIT_SPLIT", "AI-DLC vX.Y.Z: Main technical changes"):
        assert needle in text, needle
    doc = open(os.path.join(REPO, "docs", "ops", "agentic-analysis-instructions.md"), encoding="utf-8").read()
    for needle in ("## R. Content rules", "R.6 Small contextual glossary", "同期的な CI", "R.8 Large or high-risk sections", "independent semantic review"):
        assert needle in doc, needle
    run = open(os.path.join(REPO, "docs", "ops", "scheduled-tasks", "run-prompt.md"), encoding="utf-8").read()
    assert "sections B to H, I, J and R" in run and "UNIT_SPLIT" in run
