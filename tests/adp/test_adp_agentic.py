"""Agentic analysis workflow on SYNTHETIC data. The outputs below are test fixtures, not AI output.
Python never calls a model: these tests only exercise preparation, validation, merge and the Gate."""
import copy
import json
import os

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import analysis as AN
from adp import gate as G
from adp import pipeline as PL
from adp.util import read_json, write_json
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp

REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = ("# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now\n\n"
             "## [1.0.0] - 2026-11-01\n\nold\n")
CFG = {"id": "syn", "product": "Synthetic", "repository": "example-org/example-repo", "display_name": "SYN",
       "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP", "changelog_file": "CHANGELOG.md"}
QUALITY = {"quote_limit_chars": 200, "max_string_chars": 1500, "prerelease_policy": "EXCLUDE_MVP"}


def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]),
                         make_source("syn-release-notes", role="AUXILIARY", endpoints=[REL]))


def _prepare(tmp_path, changelog=CHANGELOG):
    reg = _reg()
    client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)),
                         FILE: file_resp("CHANGELOG.md", changelog)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    out = str(tmp_path / "out")
    summary = AG.prepare(reg, CFG, QUALITY, ad, NOW, out, synthetic=True)
    uid = summary["selected"][0]
    return reg, out, uid, read_json(os.path.join(out, "analysis-input", uid + ".json"))


def _ref(bundle, needle):
    return next(r for r, v in AG.evidence_index(bundle).items() if needle in v["text"])


def _out(bundle, **over):
    """A well-formed fixture output for the synthetic bundle."""
    found = bundle["changelog_section"]["found"]
    comp = _ref(bundle, "Compatibility") if found else "e1"
    quote = "Compatibility: breaking for scripts" if found else bundle["evidence_candidates"][0]["excerpt"]
    t = lambda en, ja: {"en": en, "ja": ja}  # noqa: E731
    unk = {"unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES", "checked_sources": ["changelog" if found else "release-metadata"]}
    o = {
        "schema_version": AG.OUTPUT_SCHEMA, "update_id": bundle["update_id"], "input_sha256": AG.input_sha256(bundle),
        "status": "ANALYZED", "model": {"name": "UNKNOWN", "produced_by": "kiro-agent", "ai_generated": True,
                                        "prompt_version": AG.PROMPT_VERSION},
        "summary": t("Version 1.1.0 lists a compatibility note.", "バージョン 1.1.0 には互換性に関する記載があります。"),
        "evidence": [{"ref_id": comp, "quote": quote}],
        "fields": {
            "specific_changes": [{"kind": "FACT", "text": t("The section has a compatibility line.", "該当節に互換性に関する行があります。"),
                                  "evidence_refs": [comp]}],
            "aws_developer_impact": [{"kind": "UNKNOWN", "classification": "UNKNOWN", **unk, "text": t("No AWS relation is shown in the excerpts.", "抜粋には AWS との関係は示されていません。")}],
            "use_cases": [{"kind": "UNKNOWN", **unk, "text": t("Use cases are not stated.", "ユースケースは記載されていません。")}],
            "how_to_use": [{"kind": "UNKNOWN", **unk, "text": t("Usage is not stated.", "使い方は記載されていません。")}],
            "applicability": [{"kind": "INFERENCE", "basis": "The line says breaking.",
                               "text": t("Script users should check before upgrading.", "スクリプト利用者はアップグレード前に確認すべきです。"),
                               "evidence_refs": [comp]}],
            "constraints": [{"kind": "UNKNOWN", **unk, "text": t("Constraints are not stated.", "制約は記載されていません。")}],
            "compatibility": [{"kind": "FACT", "text": t("The line mentions breaking changes for scripts.", "この行はスクリプト向けの破壊的変更に言及しています。"),
                               "evidence_refs": [comp]}],
            "security_considerations": [{"kind": "UNKNOWN", **unk, "text": t("Security notes are not stated.", "セキュリティに関する記載はありません。")}],
            "unknowns": [{"kind": "UNKNOWN", **unk, "text": t("The behavior change itself is not described.", "変更された動作そのものは記載されていません。")}],
        },
        "sources": ["syn-rel", "syn-files"],
    }
    if found:
        o["coverage"] = {"chunks": [{"chunk_id": c["chunk_id"], "status": "ANALYZED"} for c in bundle["changelog_section"]["chunks"]]}
        if len(o["coverage"]["chunks"]) > 1:
            o["coverage"]["integration"] = {"performed": True, "chunks": [c["chunk_id"] for c in o["coverage"]["chunks"]]}
        rest = [u for u in AG._units_of(bundle) if u != AG.evidence_index(bundle)[comp]["unit_id"]]
        if rest:
            o["change_coverage"] = [{"unit_ids": rest, "disposition": "MINOR", "reason": t("Not relevant here.", "ここでは関係がありません。")}]
    o.update(over)
    return o


def _out_c2(bundle, **over):
    """`_out` that also meets publication-contract/2 (adp.candidate_gate): every shown `basis` has a `basis_i18n` with a Japanese text.
    `_out` itself stays unchanged because the Phase 2 golden record test (PR #18) builds its pinned record from it."""
    o = _out(bundle, **over)
    for items in o["fields"].values():
        for it in items:
            if it.get("basis") and "basis_i18n" not in it:
                it["basis_i18n"] = {"en": it["basis"], "ja": "この行は破壊的変更だと述べています。"}
    return o


def _minor_rest(bundle, cited_ref):
    """change_coverage that lists every item unit except the one of cited_ref as MINOR (test helper)."""
    rest = [u for u in AG._units_of(bundle) if u != AG.evidence_index(bundle)[cited_ref]["unit_id"]]
    return [{"unit_ids": rest, "disposition": "MINOR", "reason": {"en": "Not relevant here.", "ja": "ここでは関係がありません。"}}]


def _errs(bundle, **over):
    return AG.validate_analysis_output(_out(bundle, **over), bundle)


def test_prepare_writes_bundle_with_limited_excerpts_and_no_release_notes(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    assert b["release_notes_body_used"] is False and "syn-release-notes" not in b["allowed_source_ids"]
    assert b["changelog_section"]["found"] is True and uid == "syn-release-v1.1.0"
    assert all(len(e["excerpt"]) <= b["quote_limit_chars"] for e in b["evidence_candidates"])
    texts = [v["text"] for v in AG.evidence_index(b).values()]
    assert "SECRET BODY TEXT" not in json.dumps(b) and "old" not in texts and "Compatibility: breaking for scripts" in texts
    plan = read_json(os.path.join(out, "plan.json"))
    from adp import plan as P
    assert P.verify_plan(plan) == []


def test_valid_output_accepted_and_model_name_unknown_allowed(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    o = _out(b)
    assert AG.validate_analysis_output(o, b) == []
    assert o["model"]["name"] == "UNKNOWN"
    rec = AG.build_record_from_output(o, b, NOW)
    a = rec["source_metadata"]["analysis"]
    assert a["origin"] == "AGENT_INFERENCE" and a["ai_generated"] is True and a["accuracy"] == "NOT_MEASURED"
    assert a["fact_accuracy"] == AG.FACT_ACCURACY and a["model"]["name"] == "UNKNOWN"


def test_ungrounded_quote_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    o["evidence"][0]["quote"] = "Compatibility: fully safe"
    assert any("not verbatim" in e for e in AG.validate_analysis_output(o, b))
    o = _out(b)
    o["evidence"][0]["ref_id"] = "e99"
    assert any("not in the bundle" in e for e in AG.validate_analysis_output(o, b))


def test_missing_ja_or_en_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    del o["fields"]["use_cases"][0]["text"]["ja"]
    assert AG.validate_analysis_output(o, b)
    o = _out(b)
    o["summary"]["en"] = "  "
    assert any("both required" in e or "schema" in e for e in AG.validate_analysis_output(o, b))
    o = _out(b)
    o["fields"]["use_cases"][0]["text"]["ja"] = "Usage text without Japanese characters."
    assert any("no Japanese" in e for e in AG.validate_analysis_output(o, b))


def test_ungrounded_aws_impact_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    o["fields"]["aws_developer_impact"] = [{"kind": "INFERENCE", "basis": "Guess.", "text": {
        "en": "AWS developers benefit.", "ja": "AWS 開発者に利点があります。"}, "classification": "CONTEXTUAL_IMPACT"}]
    assert any("ungrounded AWS" in e for e in AG.validate_analysis_output(o, b))
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [o["evidence"][0]["ref_id"]], "text": {
        "en": "It works with AWS Lambda.", "ja": "AWS Lambda と連携します。"}}]
    assert any("mentions AWS" in e for e in AG.validate_analysis_output(o, b))
    # grounded: the cited quote itself mentions Amazon
    amz = _ref(b, "Amazon")
    o["evidence"].append({"ref_id": amz, "quote": "Uses the Amazon Bedrock runtime now"})
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [amz], "text": {
        "en": "The version uses the Amazon Bedrock runtime.", "ja": "このバージョンは Amazon Bedrock ランタイムを使います。"}}]
    assert AG.validate_analysis_output(o, b) == []


def test_fact_without_evidence_and_inference_without_basis_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    o["fields"]["specific_changes"][0].pop("evidence_refs")
    assert any("FACT without evidence" in e for e in AG.validate_analysis_output(o, b))
    o = _out(b)
    o["fields"]["applicability"][0]["basis"] = ""
    assert any("without basis" in e for e in AG.validate_analysis_output(o, b))
    o = _out(b)
    o["fields"]["specific_changes"][0]["evidence_refs"] = ["e7"]
    assert any("no entry in evidence" in e for e in AG.validate_analysis_output(o, b))


def test_output_for_another_input_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    b2 = copy.deepcopy(b)
    b2["quote_limit_chars"] = 150
    assert any("input_sha256" in e for e in AG.validate_analysis_output(o, b2))


def test_insufficient_sources_path(tmp_path):
    reg, out, uid, b = _prepare(tmp_path, changelog="# Changelog\n\n## [0.1.0]\n\nx\n")
    assert b["changelog_section"]["found"] is False
    assert any("INSUFFICIENT_SOURCES" in e for e in AG.validate_analysis_output(_out(b), b))
    o = _out(b, status="INSUFFICIENT_SOURCES", evidence=[])
    for f in AG.FIELDS:
        if f != "unknowns":
            o["fields"][f] = []
    assert AG.validate_analysis_output(o, b) == []
    o["fields"]["specific_changes"] = _out(b)["fields"]["use_cases"]
    assert any("must be empty" in e for e in AG.validate_analysis_output(o, b))


def test_release_notes_source_rejected(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    o = _out(b, sources=["syn-release-notes"])
    assert any("not an allowed source" in e for e in AG.validate_analysis_output(o, b))
    b2 = copy.deepcopy(b)
    b2["release_notes_body_used"] = True
    assert any("Release Notes body" in e for e in AG.validate_analysis_output(_out(b2), b2))
    # a candidate that came from a release-notes source cannot even become an input bundle
    from adp import collection as C
    client = FakeClient({REL: releases_resp(("v2.0.0", False, False))})
    col = C.collect_package(reg, "syn", {"syn-release-notes": A.GitHubAdapter(client)}, NOW)
    m = next(x for x in col.candidates if x.candidate.source_id == "syn-release-notes")
    with pytest.raises(AG.AgenticError):
        AG.build_analysis_input(m, {"decision": "NEW"}, reg, col, NOW, CFG, QUALITY)


def _ingest(tmp_path, reg, out, o):
    os.makedirs(os.path.join(out, "analysis-output"), exist_ok=True)
    write_json(os.path.join(out, "analysis-output", o["update_id"] + ".json"), o)
    return AG.ingest(reg, CFG, QUALITY, out, NOW)


def test_ingest_gate_and_tamper_detection(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    s = _ingest(tmp_path, reg, out, _out_c2(b))
    assert s["accepted"] == [uid] and s["gate_verdict"] == "REVIEW"  # UNKNOWN claims need review
    assert "analysis.agentic" not in s["gate_reason_codes"] and s["remote_writes"] == 0
    rec_path = os.path.join(out, "run", "updates", uid + ".json")
    rec = read_json(rec_path)
    rec["claims"][0]["text"]["en"] = "Edited after validation."
    write_json(rec_path, rec)
    res = G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)
    assert res["verdict"] == "BLOCK" and "analysis.agentic" in res["reason_codes"]


def test_ingest_records_rejection_without_record(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    o = _out(b)
    o["evidence"][0]["quote"] = "not in the bundle"
    s = _ingest(tmp_path, reg, out, o)
    assert s["accepted"] == [] and s["results"][0]["result"] == "REJECTED"
    assert not os.listdir(os.path.join(out, "run", "updates"))


def _template_like(rec_ai, origin):
    return {"origin": origin, "ai_generated": rec_ai}


def test_gate_fails_ai_generated_without_validated_output(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    _ingest(tmp_path, reg, out, _out(b))
    rec_path = os.path.join(out, "run", "updates", uid + ".json")
    base = read_json(rec_path)
    for mutate in (lambda a: a.update(validated=False), lambda a: a.update(ai_generated=False),
                   lambda a: a.update(origin="DETERMINISTIC_TEMPLATE"), lambda a: a.update(fact_accuracy="CONFIRMED"),
                   lambda a: a["model"].update(produced_by="python")):
        rec = copy.deepcopy(base)
        mutate(rec["source_metadata"]["analysis"])
        write_json(rec_path, rec)
        res = G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)
        assert "analysis.agentic" in res["reason_codes"] and res["verdict"] == "BLOCK"
    # a bare ai_generated true claim with no origin is rejected too
    rec = copy.deepcopy(base)
    rec["source_metadata"]["analysis"] = {"origin": "UNKNOWN", "ai_generated": True}
    write_json(rec_path, rec)
    assert "analysis.agentic" in G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)["reason_codes"]


def test_template_records_stay_non_ai():
    assert AN.TEMPLATE_ANALYSIS["origin"] == "DETERMINISTIC_TEMPLATE" and AN.TEMPLATE_ANALYSIS["ai_generated"] is False
    import inspect
    src = inspect.getsource(AG)
    assert "import requests" not in src and "urllib" not in src and "subprocess" not in src
    assert "model_called_by_python" in src


def test_selection_is_newest_stable_not_lowest_update_id(tmp_path):
    reg = _reg()
    items = [("v%d.0.0" % i, False, False) for i in range(1, 8)]
    resp = releases_resp(*items)
    body = json.loads(resp.body)
    for i, it in enumerate(body):  # the highest version is the newest
        it["published_at"] = "2026-12-%02dT00:00:00Z" % (i + 1)
    client = FakeClient({TAGS: tags_resp("v1.0.0"), REL: A.Response(200, json.dumps(body).encode()),
                         FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    s = AG.prepare(reg, CFG, QUALITY, ad, NOW, str(tmp_path / "o"), latest_stable=2, synthetic=True)
    assert s["selected"] == ["syn-release-v7.0.0", "syn-release-v6.0.0"]
    from adp import plan as P
    assert P.verify_plan(read_json(str(tmp_path / "o" / "plan.json"))) == []


def test_blocked_run_exports_no_site_data(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    plan = read_json(os.path.join(out, "plan.json"))
    plan["package_state"] = "NOT_ENABLED"  # a required source is not enabled: the Gate must BLOCK records
    write_json(os.path.join(out, "plan.json"), plan)
    s = _ingest(tmp_path, reg, out, _out(b))
    assert s["gate_verdict"] == "BLOCK" and s["exported_items"] == 0


# ----------------------------------------------------------------------------------------- WP1 impact classification

def _loc(en, ja):
    return {"en": en, "ja": ja}


def _contextual(b, **over):
    ref = _ref(b, "Compatibility")
    it = {"kind": "INFERENCE", "classification": "CONTEXTUAL_IMPACT", "evidence_refs": [ref], "perspectives": ["CI_CD", "TESTING"],
          "basis": "The line marks a breaking change for scripts.",
          "text": _loc("CI scripts that call the tool may need a check before upgrading.", "ツールを呼び出す CI スクリプトは、アップグレード前の確認が必要になる可能性があります。"),
          "contextual": {"reasoning": _loc("A breaking change for scripts can affect pipeline steps.", "スクリプト向けの破壊的変更はパイプラインの工程に影響し得ます。"),
                         "assumed_aws_context": _loc("A team that runs this tool inside a CI job for AWS IaC.", "AWS の IaC 向け CI ジョブでこのツールを実行するチーム。"),
                         "applicability_conditions": [_loc("The pipeline calls the tool from a script.", "パイプラインがスクリプトからツールを呼び出す。")],
                         "unverified_items": [_loc("Not verified in any AWS environment.", "AWS 環境では検証していません。")]}}
    it.update(over)
    return it


def _with_impact(b, item):
    o = _out(b)
    o["fields"]["aws_developer_impact"] = [item]
    return o


def test_three_impact_classifications_accepted(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    assert AG.validate_analysis_output(_out(b), b) == []  # UNKNOWN
    assert AG.validate_analysis_output(_with_impact(b, _contextual(b)), b) == []
    amz = _ref(b, "Amazon")
    o = _with_impact(b, {"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [amz],
                         "text": _loc("The version uses the Amazon Bedrock runtime.", "このバージョンは Amazon Bedrock ランタイムを使います。")})
    o["evidence"].append({"ref_id": amz, "quote": "Uses the Amazon Bedrock runtime now"})
    assert AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(_with_impact(b, _contextual(b)), b, NOW)
    cl = next(c for c in rec["claims"] if c["claim_id"] == "aws-developer-impact-1")
    assert cl["classification"] == "CONTEXTUAL_IMPACT" and cl["kind"] == "INFERENCE" and cl["contextual"]["unverified_items"]


def test_classification_required_and_kind_bound(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    del o["fields"]["aws_developer_impact"][0]["classification"]
    assert any("classification is required" in e for e in AG.validate_analysis_output(o, b))
    assert any("requires kind INFERENCE" in e for e in AG.validate_analysis_output(_with_impact(b, _contextual(b, kind="FACT")), b))
    o = _out(b)
    o["fields"]["aws_developer_impact"][0]["classification"] = "MAYBE"
    assert AG.validate_analysis_output(o, b)  # schema enum
    o = _out(b)
    o["fields"]["use_cases"][0]["classification"] = "UNKNOWN"
    assert any("belong to aws_developer_impact" in e for e in AG.validate_analysis_output(o, b))


def test_direct_impact_needs_aws_quote(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    item = {"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [_ref(b, "Compatibility")],
            "text": _loc("Scripts change.", "スクリプトに変更があります。")}
    assert any("DIRECT_IMPACT needs a cited quote" in e for e in AG.validate_analysis_output(_with_impact(b, item), b))


@pytest.mark.parametrize("drop", ["reasoning", "assumed_aws_context", "applicability_conditions", "unverified_items"])
def test_contextual_requires_each_item(tmp_path, drop):
    _, _, _, b = _prepare(tmp_path)
    it = _contextual(b)
    del it["contextual"][drop]
    assert any("contextual.%s" % drop in e for e in AG.validate_analysis_output(_with_impact(b, it), b))


def test_contextual_requires_basis_evidence_and_changelog_line(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    assert any("needs evidence_refs" in e for e in AG.validate_analysis_output(_with_impact(b, _contextual(b, evidence_refs=[])), b))
    o = _with_impact(b, _contextual(b, evidence_refs=["e1"]))
    o["evidence"].append({"ref_id": "e1", "quote": b["evidence_candidates"][0]["excerpt"]})
    assert any("at least one CHANGELOG line" in e for e in AG.validate_analysis_output(o, b))
    assert any("needs basis" in e for e in AG.validate_analysis_output(_with_impact(b, _contextual(b, basis="")), b))
    it = _contextual(b)
    del it["contextual"]
    assert any("needs contextual" in e for e in AG.validate_analysis_output(_with_impact(b, it), b))


@pytest.mark.parametrize("en,ja", [
    ("We verified this in an AWS environment.", "AWS 環境で動作確認しました。"),
    ("It was tested on AWS and works.", "AWS 上でテスト済みです。"),
    ("Confirmed against AWS CloudFormation deploys.", "AWS で検証済みです。"),
])
def test_verified_in_aws_wording_rejected(tmp_path, en, ja):
    _, _, _, b = _prepare(tmp_path)
    it = _contextual(b, text=_loc(en, ja))
    assert any("verification in an AWS environment" in e for e in AG.validate_analysis_output(_with_impact(b, it), b))


def test_negated_verification_wording_allowed(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    it = _contextual(b, text=_loc("This was not verified in an AWS environment.", "AWS 環境では動作確認していません。"))
    assert AG.validate_analysis_output(_with_impact(b, it), b) == []


@pytest.mark.parametrize("en,ja", [
    ("This does not break scripts. Tested in AWS.", "互換性は失われない。AWS 環境で動作確認済み。"),
    ("The change is not risky. Verified on AWS Lambda.", "問題はありません。AWS 上でテスト済みです。"),
])
def test_negation_in_previous_sentence_does_not_cancel_claim(en, ja):
    assert AG._claims_verification(en)
    assert AG._claims_verification(ja)


def test_negation_in_same_sentence_still_cancels_claim():
    assert not AG._claims_verification("It was not tested in AWS. Other text follows.")
    assert not AG._claims_verification("AWS 環境では動作確認していません。別の文。")


def test_prepare_skips_updates_with_open_pr_or_orphan_branch(tmp_path):
    from adp.delivery import branch_name
    _, out, uid, b = _prepare(tmp_path)
    cand = read_json(os.path.join(out, "plan.json"))["candidates"]
    d = next(c for c in cand if c["update_id"] == uid)
    branch = branch_name(uid, d["content_sha256"] if "content_sha256" in d else b["content_sha256"])
    client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)),
                         FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    for kw in ({"open_prs": {branch}}, {"orphan_branches": {branch}}):
        s = AG.prepare(_reg(), CFG, QUALITY, ad, NOW, str(tmp_path / "again"), synthetic=True, **kw)
        assert s["selected"] == []


def test_cli_analyze_prepare_reads_remote_state_with_repo(tmp_path, monkeypatch):
    from adp import cli
    seen = {}
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda client, repo: {"published": {}, "open_prs": {"b"}, "orphan_branches": {"o"}})
    monkeypatch.setattr(cli.AG, "prepare", lambda *a, **k: seen.update(k) or {"package": "aidlc", "package_state": "COMPLETE", "selected": []})
    monkeypatch.setattr(cli.PL, "github_adapters", lambda *a, **k: {})
    assert cli.main(["analyze-prepare", "--package", "aidlc", "--out", str(tmp_path), "--repo", "o/r"]) == 0
    assert seen["open_prs"] == {"b"} and seen["orphan_branches"] == {"o"}


def test_unknown_perspective_rejected(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    errs = AG.validate_analysis_output(_with_impact(b, _contextual(b, perspectives=["MAGIC"])), b)
    assert errs  # schema enum rejects it


# ------------------------------------------------------------------------------------------- WP2 input chunking

def _lines(n, width=80, neg=True):
    out = ["## [9.0.0] - 2026-12-01", ""]
    for i in range(n):
        if i % 10 == 0:
            out.append("### Group %d" % (i // 10))
        out.append("- item %d %s%s" % (i, "x" * width, " does NOT break anything" if neg and i % 7 == 0 else ""))
        if i % 5 == 0:
            out.append("  continuation of item %d without negation" % i)
    return out


def test_small_section_is_one_chunk_no_split():
    chunks, cov = AG.build_chunks(_lines(10))
    assert len(chunks) == 1 and cov["split"] is False and cov["unanalyzed_ranges"] == []


def test_large_section_split_at_boundaries_never_mid_line():
    lines = _lines(200, width=120)
    chunks, cov = AG.build_chunks(lines, max_chunk=3000, max_total=10 ** 6, max_chunks=100)
    assert len(chunks) > 1 and cov["split"] is True and cov["unanalyzed_ranges"] == []
    originals = {ln.strip() for ln in lines if ln.strip()}
    got = [ln["text"] for c in chunks for ln in c["lines"]]
    assert all(t in originals for t in got)  # every line is whole
    assert len(got) == len(originals)  # nothing dropped, order kept
    assert all(c["char_count"] <= 3000 for c in chunks)
    for c in chunks:  # a bullet and its continuation are never separated
        texts = [ln["text"] for ln in c["lines"]]
        for i, t in enumerate(texts):
            if t.startswith("continuation of item"):
                assert i > 0 and texts[i - 1].startswith("- item")


def test_negation_and_long_lines_preserved_whole():
    long = "- " + "word " * 120 + "does not apply to the legacy mode"
    chunks, _ = AG.build_chunks(["## [1.0.0]", long, "- short"])
    texts = [ln["text"] for c in chunks for ln in c["lines"]]
    assert long in texts and len(long) > 200


def test_budget_cap_enforced_and_unanalyzed_declared():
    chunks, cov = AG.build_chunks(_lines(400, width=150), max_chunk=2000, max_total=7000, max_chunks=100)
    assert sum(c["char_count"] for c in chunks) <= 7000
    assert cov["unanalyzed_ranges"] and cov["unanalyzed_ranges"][0]["reason"] == "INPUT_BUDGET"
    assert cov["unanalyzed_ranges"][0]["first_line"] == chunks[-1]["last_line"] + 1 or cov["unanalyzed_ranges"][0]["first_line"] > chunks[-1]["last_line"]
    chunks, cov = AG.build_chunks(_lines(400), max_chunk=500, max_total=10 ** 6, max_chunks=3)
    assert len(chunks) == 3 and cov["unanalyzed_ranges"]


BIG = "# Changelog\n\n" + "\n".join(_lines(120, width=100) + ["Compatibility: breaking for scripts"]).replace("9.0.0", "1.1.0") + "\n\n## [1.0.0] - 2026-11-01\n\nold\n"


def test_prepare_large_changelog_has_chunks_and_coverage(tmp_path, monkeypatch):
    monkeypatch.setattr(AG, "MAX_CHUNK_CHARS", 3000)
    _, out, uid, b = _prepare(tmp_path, changelog=BIG)
    sec = b["changelog_section"]
    assert sec["found"] and sec["split"] is True and len(sec["chunks"]) > 1
    assert sec["section_range"]["first_line"] == 3 and sec["analyzed_range"] and sec["constraints"]
    assert sec["unanalyzed_ranges"] == [] and sec["truncated"] is False
    assert not any(t in json.dumps(b["evidence_candidates"]) for t in ("item 5",))  # lines live in chunks only


def test_prepare_budget_exceeded_records_unanalyzed(tmp_path, monkeypatch):
    monkeypatch.setattr(AG, "MAX_CHUNK_CHARS", 1500)
    monkeypatch.setattr(AG, "MAX_INPUT_CHARS", 4000)
    _, out, uid, b = _prepare(tmp_path, changelog=BIG)
    sec = b["changelog_section"]
    assert sec["truncated"] is True and sec["unanalyzed_ranges"][0]["reason"] == "INPUT_BUDGET"
    assert sum(c["char_count"] for c in sec["chunks"]) <= 4000


def test_coverage_required_and_omitted_chunk_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(AG, "MAX_CHUNK_CHARS", 3000)
    _, out, uid, b = _prepare(tmp_path, changelog=BIG)
    ref = _ref(b, "item 1 ")
    quote = AG.evidence_index(b)[ref]["text"][:60]

    def mk():
        o = _out(b, evidence=[{"ref_id": ref, "quote": quote}])
        for f in ("specific_changes", "compatibility"):
            o["fields"][f][0]["evidence_refs"] = [ref]
        o["fields"]["applicability"][0]["evidence_refs"] = [ref]
        o["change_coverage"] = _minor_rest(b, ref)
        return o

    assert AG.validate_analysis_output(mk(), b) == []
    o = mk()
    del o["coverage"]
    assert any("coverage: required" in e for e in AG.validate_analysis_output(o, b))
    o = mk()
    o["coverage"]["chunks"].pop()
    assert any("is omitted" in e for e in AG.validate_analysis_output(o, b))
    o = mk()
    o["coverage"]["chunks"][-1] = {"chunk_id": o["coverage"]["chunks"][-1]["chunk_id"], "status": "UNANALYZED"}
    assert any("without a reason" in e for e in AG.validate_analysis_output(o, b))
    o = mk()
    last = o["coverage"]["chunks"][-1]
    last.update(status="UNANALYZED", reason="out of scope")
    o["coverage"]["integration"]["chunks"] = [c["chunk_id"] for c in o["coverage"]["chunks"][:-1]]
    assert AG.validate_analysis_output(o, b) == []
    o = mk()
    del o["coverage"]["integration"]
    assert any("integration" in e for e in AG.validate_analysis_output(o, b))


def test_record_keeps_coverage_ranges_without_changelog_text(tmp_path, monkeypatch):
    monkeypatch.setattr(AG, "MAX_CHUNK_CHARS", 3000)
    _, out, uid, b = _prepare(tmp_path, changelog=BIG)
    ref = _ref(b, "item 1 ")
    o = _out(b, evidence=[{"ref_id": ref, "quote": AG.evidence_index(b)[ref]["text"][:60]}])
    for f in ("specific_changes", "compatibility", "applicability"):
        o["fields"][f][0]["evidence_refs"] = [ref]
    o["change_coverage"] = _minor_rest(b, ref)
    rec = AG.build_record_from_output(o, b, NOW)
    cov = rec["source_metadata"]["changelog_coverage"]
    assert cov["split"] is True and cov["section_range"] and cov["integration_performed"] and cov["chunks"]
    assert "does NOT break anything" not in json.dumps(rec)
    assert all(len(e["excerpt"]) <= 200 for e in rec["evidence_references"])


# ----------------------------------------------------------------------------------------------- Tag-only candidates
TAG_CHANGELOG = ("# Changelog\n\n## [1.1.0] - 2026-12-01\n\nnew\n\n"
                 "## [1.0.0] - 2026-11-01\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now\n")


def _prepare_tag(tmp_path, select="syn-tag-v1.0.0"):
    reg = _reg()
    client = FakeClient({TAGS: tags_resp("v1.1.0", "v1.0.0"), REL: releases_resp(("v1.1.0", False, False)),
                         FILE: file_resp("CHANGELOG.md", TAG_CHANGELOG)})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    out = str(tmp_path / "out")
    summary = AG.prepare(reg, CFG, QUALITY, ad, NOW, out, select=[select], synthetic=True)
    uid = summary["selected"][0]
    return reg, out, uid, read_json(os.path.join(out, "analysis-input", uid + ".json"))


def test_tag_only_bundle_is_pinned_and_classified_without_a_date(tmp_path):
    _, _, uid, b = _prepare_tag(tmp_path)
    assert uid == "syn-tag-v1.0.0" and b["candidate"]["kind"] == "tag" and b["candidate"]["published"] is None
    assert b["provenance"]["pin_status"] == "PINNED" and b["provenance"]["tag_commit_sha"] == b["changelog_section"]["commit_sha"]
    assert b["changelog_section"]["found"] is True
    rc = b["release_classification"]
    assert rc["classification"] == "TAG_ONLY" and rc["github_release_exists"] is False
    assert rc["published_date"] is None and rc["published_date_state"] == "UNKNOWN"
    assert rc["changelog_heading_date"] == "2026-11-01" and "not a Release" in rc["changelog_heading_date_note"]
    assert b["record_seed"]["title"]["en"] == "SYN v1.0.0 (tag only)" and "タグのみ" in b["record_seed"]["title"]["ja"]
    assert b["record_seed"]["source_type"] == "github_tag"


def test_tag_only_bundle_status_line_says_no_github_release_and_does_not_conflict(tmp_path):
    """The old line `release_status=unknown; published=unknown` read as a Release of unknown status next to github_release_exists=false."""
    _, _, _, b = _prepare_tag(tmp_path)
    e2 = next(e for e in b["evidence_candidates"] if e["ref_id"] == "e2")
    assert e2["locator"] == "github-tag-metadata:status-and-date"
    assert "github_release_exists=false" in e2["excerpt"] and "no GitHub Release" in e2["excerpt"]
    assert "release_status=unknown" in e2["excerpt"] and "not a formal release classification" in e2["excerpt"]
    assert not e2["excerpt"].startswith("release_status=unknown; published=unknown")
    assert b["candidate"]["github_release_exists"] is False and b["release_classification"]["github_release_exists"] is False


def test_formal_release_status_line_is_unchanged(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    e2 = next(e for e in b["evidence_candidates"] if e["ref_id"] == "e2")
    assert e2["excerpt"] == "release_status=stable; published=2026-12-01" and "github_release_exists" not in b["candidate"]


def test_tag_only_classification_reaches_record_and_site_data(tmp_path):
    reg, out, uid, b = _prepare_tag(tmp_path)
    rec = AG.build_record_from_output(_out_c2(b), b, NOW)
    assert rec["published_date"] is None and rec["source_type"] == "github_tag"
    assert rec["source_metadata"]["release_classification"] == b["release_classification"]
    s = _ingest(tmp_path, reg, out, _out_c2(b))
    assert s["accepted"] == [uid] and s["exported_items"] == 1
    index = read_json(os.path.join(out, "site-data", "index.json"))
    assert index["items"][0]["release_classification"] == "TAG_ONLY" and index["items"][0]["published_date"] is None
    detail = read_json(os.path.join(out, "site-data", "updates", uid + ".json"))
    assert detail["labels"]["release_classification"] == "TAG_ONLY" and "record_kind" not in detail["labels"]


def test_formal_release_bundle_and_record_carry_no_tag_only_classification(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    assert uid == "syn-release-v1.1.0" and "release_classification" not in b
    assert b["record_seed"]["title"]["en"] == "SYN v1.1.0 (stable)" and b["candidate"]["published"] == "2026-12-01"
    rec = AG.build_record_from_output(_out_c2(b), b, NOW)
    assert "release_classification" not in rec["source_metadata"] and rec["published_date"]["value"] == "2026-12-01"
    _ingest(tmp_path, reg, out, _out_c2(b))
    item = read_json(os.path.join(out, "site-data", "index.json"))["items"][0]
    assert "release_classification" not in item


def test_tag_with_a_release_is_still_not_a_candidate(tmp_path):
    with pytest.raises(AG.AgenticError):
        _prepare_tag(tmp_path, select="syn-tag-v1.1.0")
