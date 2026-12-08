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
    return next(e for e in bundle["evidence_candidates"] if needle in e["excerpt"])["ref_id"]


def _out(bundle, **over):
    """A well-formed fixture output for the synthetic bundle."""
    found = bundle["changelog_section"]["found"]
    comp = _ref(bundle, "Compatibility") if found else "e1"
    quote = "Compatibility: breaking for scripts" if found else bundle["evidence_candidates"][0]["excerpt"]
    t = lambda en, ja: {"en": en, "ja": ja}  # noqa: E731
    o = {
        "schema_version": AG.OUTPUT_SCHEMA, "update_id": bundle["update_id"], "input_sha256": AG.input_sha256(bundle),
        "status": "ANALYZED", "model": {"name": "UNKNOWN", "produced_by": "kiro-agent", "ai_generated": True,
                                        "prompt_version": AG.PROMPT_VERSION},
        "summary": t("Version 1.1.0 lists a compatibility note.", "バージョン 1.1.0 には互換性に関する記載があります。"),
        "evidence": [{"ref_id": comp, "quote": quote}],
        "fields": {
            "specific_changes": [{"kind": "FACT", "text": t("The section has a compatibility line.", "該当節に互換性に関する行があります。"),
                                  "evidence_refs": [comp]}],
            "aws_developer_impact": [{"kind": "UNKNOWN", "text": t("No AWS relation is shown in the excerpts.", "抜粋には AWS との関係は示されていません。")}],
            "use_cases": [{"kind": "UNKNOWN", "text": t("Use cases are not stated.", "ユースケースは記載されていません。")}],
            "how_to_use": [{"kind": "UNKNOWN", "text": t("Usage is not stated.", "使い方は記載されていません。")}],
            "applicability": [{"kind": "INFERENCE", "basis": "The line says breaking.",
                               "text": t("Script users should check before upgrading.", "スクリプト利用者はアップグレード前に確認すべきです。"),
                               "evidence_refs": [comp]}],
            "constraints": [{"kind": "UNKNOWN", "text": t("Constraints are not stated.", "制約は記載されていません。")}],
            "compatibility": [{"kind": "FACT", "text": t("The line mentions breaking changes for scripts.", "この行はスクリプト向けの破壊的変更に言及しています。"),
                               "evidence_refs": [comp]}],
            "security_considerations": [{"kind": "UNKNOWN", "text": t("Security notes are not stated.", "セキュリティに関する記載はありません。")}],
            "unknowns": [{"kind": "UNKNOWN", "text": t("The behavior change itself is not described.", "変更された動作そのものは記載されていません。")}],
        },
        "sources": ["syn-rel", "syn-files"],
    }
    o.update(over)
    return o


def _errs(bundle, **over):
    return AG.validate_analysis_output(_out(bundle, **over), bundle)


def test_prepare_writes_bundle_with_limited_excerpts_and_no_release_notes(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    assert b["release_notes_body_used"] is False and "syn-release-notes" not in b["allowed_source_ids"]
    assert b["changelog_section"]["found"] is True and uid == "syn-release-v1.1.0"
    assert all(len(e["excerpt"]) <= b["quote_limit_chars"] for e in b["evidence_candidates"])
    assert "SECRET BODY TEXT" not in json.dumps(b) and "old" not in [e["excerpt"] for e in b["evidence_candidates"]]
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
        "en": "AWS developers benefit.", "ja": "AWS 開発者に利点があります。"}}]
    assert any("ungrounded AWS" in e for e in AG.validate_analysis_output(o, b))
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "evidence_refs": o["evidence"][0] and [o["evidence"][0]["ref_id"]], "text": {
        "en": "It works with AWS Lambda.", "ja": "AWS Lambda と連携します。"}}]
    assert any("mentions AWS" in e for e in AG.validate_analysis_output(o, b))
    # grounded: the cited quote itself mentions Amazon
    amz = _ref(b, "Amazon")
    o["evidence"].append({"ref_id": amz, "quote": "Uses the Amazon Bedrock runtime now"})
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "evidence_refs": [amz], "text": {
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
    s = _ingest(tmp_path, reg, out, _out(b))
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
