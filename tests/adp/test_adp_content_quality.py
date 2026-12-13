"""Content quality improvement (run 1): commit pinning, supplements, reference links, UNKNOWN reasons, change coverage,
AWS impact guard, re-verification of stored references, and the reviewed withdrawal of every published item.
All data is SYNTHETIC. These tests check mechanics. They do not show that any analysis is correct."""
import copy
import json
import os

import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import gate as G
from adp import pinning as PIN
from adp import quality as Q
from adp.cli import main as cli_main
from adp.util import read_json, sha256_text, write_json
from adp_helpers import NOW, FakeClient, file_resp, releases_resp, tags_resp
from test_adp_agentic import CFG, FILE, QUALITY, REL, TAGS, _ingest, _loc, _out, _out_c2, _ref, _reg

DOC = "repos/example-org/example-repo/contents/docs/guide.md"
GUIDE = "# Guide\n\nRun on AWS CodeBuild only when the stage is enabled.\nOther text.\n"
CFG_DOCS = {**CFG, "supplement_path_prefixes": ["docs/"]}


def _prep(tmp_path, supplements=None, cfg=CFG_DOCS, routes=None, changelog=None):
    from test_adp_agentic import CHANGELOG
    reg = _reg()
    r = {TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)), FILE: file_resp("CHANGELOG.md", changelog or CHANGELOG),
         DOC: file_resp("docs/guide.md", GUIDE)}
    r.update(routes or {})
    client = FakeClient(r)
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    out = str(tmp_path / "out")
    summary = AG.prepare(reg, cfg, QUALITY, ad, NOW, out, synthetic=True, supplements=supplements)
    uid = summary["selected"][0]
    return reg, out, uid, read_json(os.path.join(out, "analysis-input", uid + ".json")), client


def _err_text(errs):
    return " | ".join(errs)


# ----------------------------------------------------------------------------------------------- pinning

def test_prepare_reads_the_changelog_at_the_tag_commit(tmp_path):
    _, _, _, b, client = _prep(tmp_path)
    commit = b["provenance"]["tag_commit_sha"]
    assert b["provenance"]["pin_status"] == "PINNED" and PIN.COMMIT_RE.match(commit)
    assert any(c == "%s?ref=%s" % (FILE, commit) for c in client.calls)
    sec = b["changelog_section"]
    assert sec["commit_sha"] == commit and sec["blob_sha"] and sec["url"] == "https://github.com/example-org/example-repo/blob/%s/CHANGELOG.md" % commit
    assert b["prompt_version"] == AG.PROMPT_VERSION
    ln = next(iter(AG.evidence_index(b).values()))
    assert {c["label"] for c in b["source_catalog"]} == {"release-metadata", "changelog"} and ln


def test_unresolved_tag_means_no_changelog_use(tmp_path):
    _, _, uid, b, _ = _prep(tmp_path, routes={TAGS: tags_resp("v0.0.1")})
    assert b["provenance"]["pin_status"] == "UNPINNED" and b["changelog_section"]["found"] is False
    assert any("not used" in c or "no commit" in c for c in b["changelog_section"]["constraints"])
    # an output that claims analysis cannot pass: status must be INSUFFICIENT_SOURCES
    assert any("INSUFFICIENT_SOURCES" in e for e in AG.validate_analysis_output(_out(b, status="ANALYZED"), b))


def test_record_evidence_carries_commit_blob_lines_and_a_matching_permalink(tmp_path):
    reg, out, uid, b, _ = _prep(tmp_path)
    rec = AG.build_record_from_output(_out(b), b, NOW)
    commit = b["provenance"]["tag_commit_sha"]
    git = [e for e in rec["evidence_references"] if e["source_kind"] == "GIT_FILE"]
    assert git
    for e in git:
        assert e["source_commit_sha"] == commit and e["blob_sha"] == b["changelog_section"]["blob_sha"] and e["reference_type"] == "QUOTE"
        assert e["line_start"] == e["line_end"] == e["file_line"]
        assert e["url"] == "https://github.com/example-org/example-repo/blob/%s/CHANGELOG.md#L%d" % (commit, e["file_line"])
    meta = [e for e in rec["evidence_references"] if e["source_kind"] != "GIT_FILE"]
    assert all(e["retrieved_at"] and e["source_content_sha256"] and e["url"] for e in meta)
    assert Q.pin_problems(rec) == []
    assert rec["source_metadata"]["analysis"]["rules_prompt_version"] == AG.PROMPT_VERSION
    assert {s["tag_commit_sha"] for s in rec["source_references"] if "tag_commit_sha" in s} == {commit}
    cl = next(s for s in rec["source_references"] if s.get("path") == "CHANGELOG.md")
    assert cl["commit_sha"] == commit and cl["blob_sha"] and "/blob/%s/" % commit in cl["url"]


def test_gate_blocks_unpinned_evidence_and_a_forged_permalink(tmp_path):
    reg, out, uid, b, _ = _prep(tmp_path)
    s = _ingest(tmp_path, reg, out, _out(b))
    assert s["accepted"] == [uid] and "evidence.pinning" not in s["gate_reason_codes"]
    rp = os.path.join(out, "run", "updates", uid + ".json")
    base = read_json(rp)
    for mutate in (lambda e: e.pop("source_commit_sha"), lambda e: e.update(url=e["url"].replace("#L", "#L9")),
                   lambda e: e.update(blob_sha="0" * 40), lambda e: e.pop("line_start")):
        rec = copy.deepcopy(base)
        mutate(next(e for e in rec["evidence_references"] if e["source_kind"] == "GIT_FILE"))
        write_json(rp, rec)
        res = G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)
        assert res["verdict"] == "BLOCK" and "evidence.pinning" in res["reason_codes"], mutate


def test_non_git_reference_keeps_url_retrieved_at_and_content_hash(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _out(b)
    o["evidence"].append({"ref_id": "e1", "quote": b["evidence_candidates"][0]["excerpt"]})
    o["fields"]["specific_changes"][0]["evidence_refs"].append("e1")
    rec = AG.build_record_from_output(o, b, NOW)
    assert Q.pin_problems(rec) == []
    meta = next(e for e in rec["evidence_references"] if e["source_kind"] == "RELEASE_META")
    meta.pop("retrieved_at")
    assert any("retrieved_at" in p for p in Q.pin_problems(rec))


# ----------------------------------------------------------------------------------------------- supplements

def test_supplement_is_read_at_the_release_commit_and_can_be_quoted(tmp_path):
    _, _, uid, b, client = _prep(tmp_path, supplements=["docs/guide.md@release:1-4"])
    commit = b["provenance"]["tag_commit_sha"]
    assert "%s?ref=%s" % (DOC, commit) in client.calls
    sp = b["supplements"][0]
    assert sp["commit_sha"] == commit and sp["path"] == "docs/guide.md" and sp["blob_sha"] == PIN.git_blob_sha(GUIDE.encode())
    ref = next(r for r, v in AG.evidence_index(b).items() if "CodeBuild" in v["text"])
    o = _out(b)
    o["evidence"].append({"ref_id": ref, "quote": "Run on AWS CodeBuild only when the stage is enabled."})
    o["fields"]["constraints"] = [{"kind": "FACT", "evidence_refs": [ref], "text": _loc("The stage must be enabled.", "ステージを有効にしておく必要があります。")}]
    o["fields"]["applicability"][0]["evidence_refs"].append(ref)
    assert AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(o, b, NOW)
    e = next(x for x in rec["evidence_references"] if x["ref_id"] == ref)
    assert e["path"] == "docs/guide.md" and e["source_commit_sha"] == commit and e["url"].endswith("/docs/guide.md#L3")
    assert "AWS" in e["aws_terms"] and "only" in e["condition_words"]


@pytest.mark.parametrize("arg,msg", [
    ("src/app.py@release", "outside the eligible path allowlist"),
    ("../x.md@release", "unsafe path"),
    ("docs/guide.md@main", "--supplement must look like"),
    ("docs/guide.md@" + "a" * 40, "no --supplement matches"),
])
def test_supplement_path_and_commit_rules(tmp_path, arg, msg):
    with pytest.raises(AG.AgenticError, match=msg):
        _prep(tmp_path, supplements=[arg])


def test_supplement_without_package_prefix_is_not_allowed_and_count_is_capped(tmp_path):
    with pytest.raises(AG.AgenticError, match="outside the eligible path allowlist"):
        _prep(tmp_path, supplements=["docs/guide.md@release"], cfg=CFG)
    with pytest.raises(AG.AgenticError, match="at most"):
        _prep(tmp_path, supplements=["docs/a.md@release", "docs/b.md@release", "docs/c.md@release", "docs/d.md@release"])
    # the registry endpoint itself (README.md style exact endpoints) stays allowed without a prefix
    assert PIN.allowed_path({"endpoints": [FILE]}, "example-org/example-repo", "CHANGELOG.md", ()) == FILE


def test_exact_supplement_paths_are_allowed_but_core_prefix_is_not():
    src = {"endpoints": [FILE]}
    exact = ("core/scopes/aidlc-infra.md", "core/aidlc-common/stages/operation/environment-provisioning.md")
    for p in exact:
        assert PIN.allowed_path(src, "example-org/example-repo", p, ("docs/",), exact).endswith("/contents/" + p)
        with pytest.raises(PIN.PinError, match="outside the eligible path allowlist"):
            PIN.allowed_path(src, "example-org/example-repo", p, ("docs/",), ())
    for other in ("core/scopes/aidlc-enterprise.md", "core/aidlc-common/stages/operation/other.md", "core/scopes/aidlc-infra.md.bak", "core/"):
        with pytest.raises((PIN.PinError, ValueError)):
            PIN.allowed_path(src, "example-org/example-repo", other, ("docs/",), exact)


def test_package_validation_of_supplement_paths_and_real_aidlc_config():
    from adp.package import load_package, validate_package
    from adp.registry import Registry
    reg = Registry.load()
    cfg, gate_cfg = load_package("aidlc", reg)
    assert cfg["supplement_paths"][:2] == ["core/scopes/aidlc-infra.md", "core/aidlc-common/stages/operation/environment-provisioning.md"]
    assert "core/" not in cfg["supplement_path_prefixes"]
    for bad in (["core/"], ["core/scopes/../x.md"], ["/core/x.md"], ["core/x.sh"]):
        errs = validate_package(dict(cfg, supplement_paths=bad), gate_cfg, reg, "aidlc")
        assert any(c == "SUPPLEMENT_PATH" for c, _ in errs), bad


def test_supplement_bytes_are_bounded():
    pf = PIN.PinnedFile("o/r", "docs/x.md", "a" * 40, "b" * 40, "c" * 64, "\n".join("line %d %s" % (i, "x" * 80) for i in range(500)), 200)
    sp = PIN.build_supplement(pf, "src", 1)
    assert sp["truncated"] is True and sp["chars"] <= PIN.SUPPLEMENT_MAX_FILE_CHARS and sp["last_line"] < 500


# ----------------------------------------------------------------------------------------------- reference links

def _link_output(b, **over):
    """An output where one claim is supported by a reference link (no quote) to the CHANGELOG lines of the section."""
    sec = b["changelog_section"]
    lines = [ln for ch in sec["chunks"] for ln in ch["lines"] if "Compatibility" in ln["text"] or "Amazon" in ln["text"]]
    a, z = lines[0]["file_line"], lines[-1]["file_line"]
    texts = [ln["text"] for ch in sec["chunks"] for ln in ch["lines"] if a <= ln["file_line"] <= z]
    ref = {"ref_id": "r1", "source": "changelog", "first_line": a, "last_line": z, "range_sha256": PIN.range_sha256(texts)}
    ref.update(over)
    o = _out(b)
    o["references"] = [ref]
    o["fields"]["compatibility"][0]["evidence_refs"] = ["r1"]
    o["change_coverage"] = []
    comp = o["evidence"][0]["ref_id"]
    rest = [u for u in AG._units_of(b) if u != AG.evidence_index(b)[comp]["unit_id"]]
    o["change_coverage"] = [{"unit_ids": rest, "disposition": "MINOR", "reason": _loc("Not relevant here.", "ここでは関係がありません。")}]
    return o


def test_reference_link_with_matching_range_hash_is_accepted_and_stored_as_a_permalink(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _link_output(b)
    assert AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(o, b, NOW)
    e = next(x for x in rec["evidence_references"] if x["ref_id"] == "r1")
    commit = b["provenance"]["tag_commit_sha"]
    assert e["reference_type"] == "LINK" and "excerpt" not in e and e["range_sha256"]
    assert e["url"] == "https://github.com/example-org/example-repo/blob/%s/CHANGELOG.md#L%d-L%d" % (commit, e["line_start"], e["line_end"])
    assert Q.pin_problems(rec) == []
    assert e["unit_ids"] and e["line_end"] > e["line_start"]


@pytest.mark.parametrize("over,needle", [
    ({"range_sha256": "0" * 64}, "REF_UNVERIFIED"),
    ({"source": "s9"}, "REF_UNVERIFIED"),
    ({"first_line": 1}, "REF_UNVERIFIED"),
    ({"last_line": 9999}, "REF_UNVERIFIED"),
])
def test_unverified_reference_is_rejected(tmp_path, over, needle):
    _, _, _, b, _ = _prep(tmp_path)
    errs = AG.validate_analysis_output(_link_output(b, **over), b)
    assert any(needle in e for e in errs), errs


def test_a_link_to_an_unfetched_source_cannot_support_a_fact(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _link_output(b, source="docs-guide")
    assert any("REF_UNVERIFIED" in e and "was not fetched" in e for e in AG.validate_analysis_output(o, b))
    # and a claim citing a reference id that does not exist is rejected as well
    o2 = _out(b)
    o2["fields"]["compatibility"][0]["evidence_refs"] = ["r7"]
    assert any("r7" in e for e in AG.validate_analysis_output(o2, b))


def test_unused_reference_is_rejected(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _link_output(b)
    o["fields"]["compatibility"][0]["evidence_refs"] = [o["evidence"][0]["ref_id"]]
    assert any("not cited by any claim" in e and "r1" in e for e in AG.validate_analysis_output(o, b))


# ----------------------------------------------------------------------------------------------- UNKNOWN reasons

def _with_unknown(b, **item):
    o = _out(b)
    o["fields"]["use_cases"] = [{"kind": "UNKNOWN", "text": _loc("Use cases are not stated.", "ユースケースは記載されていません。"), **item}]
    return o


def test_unknown_needs_an_accepted_reason_and_checked_sources(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    ok = {"unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES", "checked_sources": ["changelog"]}
    assert AG.validate_analysis_output(_with_unknown(b, **ok), b) == []
    assert any("needs unknown_reason" in e for e in AG.validate_analysis_output(_with_unknown(b), b))
    for bad in ("QUOTE_BUDGET", "QUOTE_LIMIT", "MISSED_CHANGE", "DOC_NOT_CHECKED"):
        errs = AG.validate_analysis_output(_with_unknown(b, unknown_reason=bad, checked_sources=["changelog"]), b)
        assert any("is not allowed" in e for e in errs), bad
    assert any("not one of" in e for e in AG.validate_analysis_output(_with_unknown(b, unknown_reason="WHY_NOT", checked_sources=["changelog"]), b))
    assert any("checked_sources" in e for e in AG.validate_analysis_output(_with_unknown(b, unknown_reason=ok["unknown_reason"]), b))
    assert any("checked_sources" in e for e in AG.validate_analysis_output(_with_unknown(b, unknown_reason=ok["unknown_reason"], checked_sources=["nope"]), b))


def test_source_unavailable_and_out_of_scope_record_what_was_tried(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    assert AG.validate_analysis_output(_with_unknown(b, unknown_reason="SOURCE_UNAVAILABLE", checked_sources=["changelog", "unavailable:docs/setup.md"]), b) == []
    assert any("SOURCE_UNAVAILABLE needs" in e for e in AG.validate_analysis_output(_with_unknown(b, unknown_reason="SOURCE_UNAVAILABLE", checked_sources=["changelog"]), b))
    assert AG.validate_analysis_output(_with_unknown(b, unknown_reason="OUT_OF_SCOPE", checked_sources=["changelog"]), b) == []


def test_unknown_text_that_blames_the_quote_limit_is_rejected(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _with_unknown(b, unknown_reason="NOT_DETERMINABLE_FROM_PRIMARY_SOURCES", checked_sources=["changelog"])
    o["fields"]["use_cases"][0]["text"] = _loc("Could not be shown because the quote limit was reached.", "引用の文字数上限のため示せません。")
    assert any("quote limit or budget" in e for e in AG.validate_analysis_output(o, b))


def test_gate_blocks_a_record_whose_unknown_lost_its_reason(tmp_path):
    reg, out, uid, b, _ = _prep(tmp_path)
    _ingest(tmp_path, reg, out, _out(b))
    rp = os.path.join(out, "run", "updates", uid + ".json")
    rec = read_json(rp)
    next(c for c in rec["claims"] if c["kind"] == "UNKNOWN")["unknown_reason"] = "QUOTE_BUDGET"
    write_json(rp, rec)
    assert "analysis.unknown_reason" in G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)["reason_codes"]


# ----------------------------------------------------------------------------------------------- change coverage

def test_every_changelog_item_is_cited_or_listed_with_a_reason(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    o = _out(b)
    assert AG.validate_analysis_output(o, b) == []
    del o["change_coverage"]
    errs = AG.validate_analysis_output(o, b)
    assert any("change_coverage" in e and "not cited by a claim" in e for e in errs)
    o = _out(b)
    o["change_coverage"][0]["disposition"] = "SKIPPED"
    assert any("disposition" in e for e in AG.validate_analysis_output(o, b))
    o = _out(b)
    o["change_coverage"][0]["reason"] = {"ja": "", "en": "x"}
    assert any("reason" in e for e in AG.validate_analysis_output(o, b))


def test_record_keeps_the_change_coverage_without_changelog_text(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    rec = AG.build_record_from_output(_out(b), b, NOW)
    cc = rec["source_metadata"]["change_coverage"]
    assert cc["units_total"] == cc["cited"] + cc["minor"] + cc["not_analyzed"] and cc["unmapped_units"] == []
    assert "Uses the Amazon Bedrock runtime now" not in json.dumps(cc)
    rec["source_metadata"]["change_coverage"]["unmapped_units"] = ["u9"]
    assert Q.coverage_record_problems(rec)


# ----------------------------------------------------------------------------------------------- AWS impact guard

def test_direct_impact_needs_an_aws_term_in_the_cited_text(tmp_path):
    _, _, _, b, _ = _prep(tmp_path)
    comp, amz = _ref(b, "Compatibility"), _ref(b, "Amazon")
    item = {"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [comp], "text": _loc("Scripts change.", "スクリプトに変更があります。")}
    o = _out(b)
    o["fields"]["aws_developer_impact"] = [item]
    assert any("AWS term" in e for e in AG.validate_analysis_output(o, b))
    # Bedrock and Amazon are on the documented list; a quote with one of them passes
    o = _out(b)
    o["evidence"].append({"ref_id": amz, "quote": "Uses the Amazon Bedrock runtime now"})
    o["fields"]["aws_developer_impact"] = [{**item, "evidence_refs": [amz], "text": _loc("It uses the Amazon Bedrock runtime.", "Amazon Bedrock ランタイムを使います。")}]
    o["fields"]["applicability"][0]["evidence_refs"].append(amz)
    assert AG.validate_analysis_output(o, b) == []
    assert Q.aws_terms("uses s3 and S3 and AWS and lambda") == ["AWS", "Lambda", "S3"]
    assert Q.aws_path("docs/aws/setup.md") and not Q.aws_path("docs/setup.md")


def test_direct_impact_may_rest_on_a_verified_reference_text_or_an_aws_path(tmp_path):
    _, _, _, b, _ = _prep(tmp_path, supplements=["docs/guide.md@release:1-4"])
    ref = next(r for r, v in AG.evidence_index(b).items() if "CodeBuild" in v["text"])
    o = _out(b)
    o["evidence"].append({"ref_id": ref, "quote": "Run on AWS CodeBuild only when the stage is enabled."})
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [ref],
                                            "text": _loc("The guide describes running on AWS CodeBuild.", "ガイドは AWS CodeBuild での実行を説明しています。")}]
    o["fields"]["applicability"][0]["evidence_refs"].append(ref)
    assert AG.validate_analysis_output(o, b) == []


def test_gate_blocks_direct_impact_without_aws_evidence_in_the_record(tmp_path):
    reg, out, uid, b, _ = _prep(tmp_path)
    amz = _ref(b, "Amazon")
    o = _out(b)
    o["evidence"].append({"ref_id": amz, "quote": "Uses the Amazon Bedrock runtime now"})
    o["fields"]["aws_developer_impact"] = [{"kind": "FACT", "classification": "DIRECT_IMPACT", "evidence_refs": [amz],
                                            "text": _loc("It uses the Amazon Bedrock runtime.", "Amazon Bedrock ランタイムを使います。")}]
    o["fields"]["applicability"][0]["evidence_refs"].append(amz)
    _ingest(tmp_path, reg, out, o)
    rp = os.path.join(out, "run", "updates", uid + ".json")
    rec = read_json(rp)
    e = next(x for x in rec["evidence_references"] if x["ref_id"] == amz)
    e["excerpt"], e["aws_terms"] = "Uses the runtime now", []
    assert Q.aws_record_problems(rec)


# ----------------------------------------------------------------------------------------------- flags (heuristics)

def test_condition_without_applicability_and_ja_en_markers_are_flagged_not_rejected(tmp_path):
    _, _, _, b, _ = _prep(tmp_path, supplements=["docs/guide.md@release:1-4"], changelog=None)
    ref = next(r for r, v in AG.evidence_index(b).items() if "CodeBuild" in v["text"])
    o = _out(b)
    o["evidence"].append({"ref_id": ref, "quote": "Run on AWS CodeBuild only when the stage is enabled."})
    o["fields"]["constraints"] = [{"kind": "FACT", "evidence_refs": [ref], "text": _loc("It may run on CodeBuild.", "CodeBuild で実行します。")}]
    assert AG.validate_analysis_output(o, b) == []  # not an error
    codes = {f["code"] for f in AG.quality_flags(o, b)}
    assert {"CONDITION_WITHOUT_APPLICABILITY", "HEDGE_PARITY", "FACT_HEDGED"} <= codes
    o["fields"]["applicability"][0]["evidence_refs"].append(ref)
    assert "CONDITION_WITHOUT_APPLICABILITY" not in {f["code"] for f in AG.quality_flags(o, b)}


def test_gate_reports_flags_as_review_not_block(tmp_path):
    reg, out, uid, b, _ = _prep(tmp_path)
    o = _out_c2(b)
    o["fields"]["constraints"] = [{"kind": "INFERENCE", "basis": "reasoning", "evidence_refs": [_ref(b, "Compatibility")],
                                   "basis_i18n": _loc("reasoning", "推論です。"),  # publication-contract/2 needs a Japanese basis
                                   "text": _loc("It may fail on old scripts.", "古いスクリプトで失敗します。")}]
    s = _ingest(tmp_path, reg, out, o)
    assert "quality.certainty_parity" in s["gate_reason_codes"] and s["gate_verdict"] == "REVIEW"


def test_parity_helpers_do_not_flag_matching_text():
    assert Q.parity_flags(_loc("It works only on Linux.", "Linux でのみ動作します。"), "FACT") == []
    assert Q.parity_flags(_loc("It does not run.", "実行できません。"), "FACT") == []


# ----------------------------------------------------------------------------------------------- re-verification (read only)

def test_verify_reference_detects_a_shifted_line_and_uses_the_version_section():
    lines = ["# Changelog", "", "## [2.0.0]", "a", "same", "## [1.0.0]", "same", "b"]
    h = PIN.line_hash("same")
    ref = {"file_line": 7, "source_line_sha256": h, "excerpt": "same"}
    assert PIN.verify_reference(ref, lines, PIN.version_section(lines, "1.0.0"))["status"] == "MATCH"
    r = PIN.verify_reference({**ref, "file_line": 107}, lines, PIN.version_section(lines, "1.0.0"))
    assert r["status"] == "LINE_SHIFTED" and r["correct_file_line"] == 7
    assert PIN.verify_reference(ref, lines)["status"] == "MATCH"  # no section: the stored line itself still matches
    assert PIN.verify_reference({**ref, "file_line": 100}, lines)["status"] == "HASH_AMBIGUOUS"  # two lines share the hash
    assert PIN.verify_reference({**ref, "source_line_sha256": "0" * 64}, lines)["status"] == "HASH_MISMATCH"
    assert PIN.verify_reference({**ref, "excerpt": "not there"}, lines, PIN.version_section(lines, "1.0.0"))["status"] == "QUOTE_NOT_IN_LINE"


def test_verify_refs_cli_reports_mismatches_offline(tmp_path, capsys):
    text = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n"
    commit = "a" * 40
    d = tmp_path / "files" / commit
    d.mkdir(parents=True)
    (d / "CHANGELOG.md").write_text(text)
    h = sha256_text("Compatibility: breaking for scripts")
    rec = {"update_id": "aidlc-release-v1.1.0", "version": "1.1.0", "evidence_references": [
        {"ref_id": "e1", "locator": "github-release-metadata:name", "excerpt": "v1.1.0", "url": "https://x"},
        {"ref_id": "e3", "locator": "CHANGELOG.md:section-line-2", "excerpt": "breaking for scripts", "file_line": 105,
         "source_line_sha256": h, "url": "https://github.com/awslabs/aidlc-workflows/blob/main/CHANGELOG.md"}]}
    f = tmp_path / "detail.json"
    f.write_text(json.dumps({"record": rec}))
    rep = tmp_path / "report.json"
    code = cli_main(["verify-refs", "--package", "aidlc", "--detail", str(f), "--pin", "aidlc-release-v1.1.0=" + commit,
                     "--files-dir", str(tmp_path / "files"), "--out", str(rep)])
    assert code == 1
    r = read_json(str(rep))
    assert r["read_only"] is True and r["summary"] == {"LINE_SHIFTED": 1, "NON_GIT": 1}
    shifted = next(x for x in r["results"] if x["status"] == "LINE_SHIFTED")
    assert shifted["correct_file_line"] == 5 and shifted["permalink"].endswith("%s/CHANGELOG.md#L5" % commit)
    assert cli_main(["verify-refs", "--package", "aidlc", "--detail", str(f), "--files-dir", str(tmp_path / "files"),
                     "--out", str(rep)]) == 1  # no pin: reported, not guessed
    assert read_json(str(rep))["summary"]["NO_PIN"] == 1
