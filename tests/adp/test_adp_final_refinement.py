"""Final content refinement (run A): exact-path doctor supplement and per-package supplement count, the optional Layer 1
`quick_summary` and `scope` marker, and the size/repetition METRIC. All data is SYNTHETIC. Mechanics only."""
import json
import os

import pytest

from adp import agentic as AG
from adp import gate as G
from adp import pinning as PIN
from adp import quality as Q
from adp import schema
from adp.cli import main as cli_main
from adp.package import load_package, validate_package
from adp.registry import Registry
from adp.util import read_json, write_json
from adp_helpers import NOW, file_resp
from test_adp_agentic import CFG, QUALITY, _loc, _out, _out_c2, _prepare
from test_adp_content_quality import CFG_DOCS, _prep

REPO = "example-org/example-repo"
DOCTOR = "core/tools/aidlc-doctor.ts"
SRC = {"endpoints": ["repos/%s/contents/CHANGELOG.md" % REPO]}


# ----------------------------------------------------------------------------------------------- WP4 supplements

def test_doctor_exact_path_is_allowed_and_siblings_are_refused():
    exact = (DOCTOR,)
    assert PIN.allowed_path(SRC, REPO, DOCTOR, ("docs/",), exact).endswith("/contents/" + DOCTOR)
    with pytest.raises(PIN.PinError, match="outside the eligible path allowlist"):
        PIN.allowed_path(SRC, REPO, DOCTOR, ("docs/",), ())  # without the config entry
    for other in ("core/tools/other.ts", "core/tools/aidlc-doctor.ts.bak", "core/tools/aidlc-doctor.js", "core/tools/", "core/tools",
                  "core/aidlc-common/rules.md", "core/aidlc.ts", "core/"):
        with pytest.raises((PIN.PinError, ValueError)):
            PIN.allowed_path(SRC, REPO, other, ("docs/",), exact)


def test_real_aidlc_config_has_exact_doctor_path_and_count_5():
    reg = Registry.load()
    cfg, gate_cfg = load_package("aidlc", reg)
    assert cfg["supplement_paths"] == ["core/scopes/aidlc-infra.md", "core/aidlc-common/stages/operation/environment-provisioning.md", DOCTOR]
    assert not any(p in ("core/", "core/tools/") for p in cfg["supplement_path_prefixes"])
    assert cfg["supplement_max_files"] == 5 == PIN.supplement_file_limit(cfg)
    for bad in (["core/tools/"], ["core/tools/x.sh"], ["core/tools/../x.ts"], ["/core/tools/x.ts"]):
        assert any(c == "SUPPLEMENT_PATH" for c, _ in validate_package(dict(cfg, supplement_paths=bad), gate_cfg, reg, "aidlc")), bad


@pytest.mark.parametrize("value,ok", [(1, True), (3, True), (5, True), (0, False), (6, False), (-1, False), (3.0, False), ("5", False), (True, False), (None, False)])
def test_supplement_max_files_is_validated_per_package(value, ok):
    reg = Registry.load()
    cfg, gate_cfg = load_package("aidlc", reg)
    errs = validate_package(dict(cfg, supplement_max_files=value), gate_cfg, reg, "aidlc")
    assert (not any(c == "SUPPLEMENT_MAX_FILES" for c, _ in errs)) is ok
    if not ok:
        with pytest.raises(PIN.PinError):
            PIN.supplement_file_limit({"supplement_max_files": value})


def test_default_is_3_without_code_change_and_ceiling_is_5(tmp_path):
    assert PIN.SUPPLEMENT_MAX_FILES == 3 and PIN.SUPPLEMENT_MAX_FILES_CEILING == 5
    assert PIN.supplement_file_limit(CFG) == 3  # a synthetic package with no supplement_max_files
    four = ["docs/%s.md@release" % n for n in "abcd"]
    with pytest.raises(AG.AgenticError, match="at most 3 --supplement files per run for package syn"):
        _prep(tmp_path, supplements=four)
    six = ["docs/%s.md@release" % n for n in "abcdef"]
    with pytest.raises(AG.AgenticError, match="at most 5 --supplement files"):
        _prep(tmp_path, supplements=six, cfg={**CFG_DOCS, "supplement_max_files": 5})
    with pytest.raises(AG.AgenticError, match="supplement_max_files must be an integer from 1 to 5"):
        _prep(tmp_path, supplements=four[:1], cfg={**CFG_DOCS, "supplement_max_files": 9})


def test_five_supplements_are_allowed_when_the_package_asks_and_fetch_only_needed(tmp_path):
    names = "abcde"
    routes = {"repos/%s/contents/docs/%s.md" % (REPO, n): file_resp("docs/%s.md" % n, "# %s\n\nRun on AWS only.\n" % n) for n in names}
    _, _, _, b, client = _prep(tmp_path, supplements=["docs/%s.md@release" % n for n in names], routes=routes,
                               cfg={**CFG_DOCS, "supplement_max_files": 5})
    assert [s["path"] for s in b["supplements"]] == ["docs/%s.md" % n for n in names]
    # one file only: nothing else is fetched
    _, _, _, b1, c1 = _prep(tmp_path / "one", supplements=["docs/a.md@release"], routes=routes, cfg={**CFG_DOCS, "supplement_max_files": 5})
    assert len(b1["supplements"]) == 1 and not any("docs/b.md" in c for c in c1.calls)


def _big_ts(lines=600):
    return "\n".join("export const line%d = '%s';" % (i, "x" * 60) for i in range(1, lines + 1))


def test_range_slice_of_a_file_over_the_cap_and_the_cap_applies_to_the_slice():
    text = _big_ts()
    assert len(text) > 2 * PIN.SUPPLEMENT_MAX_FILE_CHARS
    pf = PIN.PinnedFile(REPO, DOCTOR, "a" * 40, "b" * 40, "c" * 64, text, 200)
    whole = PIN.build_supplement(pf, "src", 1)
    assert whole["truncated"] is True and whole["first_line"] == 1 and whole["last_line"] < 600  # the head only
    sl = PIN.build_supplement(pf, "src", 1, 400, 440)
    assert (sl["first_line"], sl["last_line"], sl["truncated"]) == (400, 440, False) and sl["chars"] < PIN.SUPPLEMENT_MAX_FILE_CHARS
    assert PIN.parse_supplement(DOCTOR + "@release:400-440") == (DOCTOR, "release", 400, 440)
    wide = PIN.build_supplement(pf, "src", 1, 100, 600)  # a slice larger than the cap is cut at the cap, from its start
    assert wide["first_line"] == 100 and wide["truncated"] is True and wide["chars"] <= PIN.SUPPLEMENT_MAX_FILE_CHARS


def test_doctor_range_through_prepare(tmp_path):
    route = "repos/%s/contents/%s" % (REPO, DOCTOR)
    cfg = {**CFG, "supplement_paths": [DOCTOR], "supplement_max_files": 5}
    _, _, _, b, client = _prep(tmp_path, supplements=[DOCTOR + "@release:400-420"], cfg=cfg, routes={route: file_resp(DOCTOR, _big_ts())})
    sp = b["supplements"][0]
    assert sp["path"] == DOCTOR and (sp["first_line"], sp["last_line"]) == (400, 420) and sp["total_lines"] == 600
    assert sp["commit_sha"] == b["provenance"]["tag_commit_sha"]
    with pytest.raises(AG.AgenticError, match="outside the eligible path allowlist"):
        _prep(tmp_path / "x", supplements=["core/tools/other.ts@release"], cfg=cfg, routes={route: file_resp(DOCTOR, _big_ts())})


# ----------------------------------------------------------------------------------------------- WP2 quick_summary and scope

def _with_quick(b, **over):
    o = _out_c2(b)
    o["quick_summary"] = [
        {"kind": "FACT", "text": _loc("The section has a compatibility line.", "該当節に互換性に関する行があります。"),
         "claim_ids": ["specific-changes-1", "compatibility-1"], "action_needed": "RECOMMENDED"},
        {"kind": "INFERENCE", "text": _loc("Script users should check first.", "スクリプト利用者は先に確認すべきです。"),
         "claim_ids": ["applicability-1"], "action_needed": "REQUIRED"},
    ]
    o.update(over)
    return o


def test_old_output_without_quick_summary_still_validates_and_merges(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    assert "quick_summary" not in o and AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(o, b, NOW)
    a = rec["source_metadata"]["analysis"]
    assert "quick_summary" not in a and all("scope" not in c for c in rec["claims"])
    assert [f["code"] for f in rec["source_metadata"]["quality_flags"] if f["code"] == "QUICK_SUMMARY_COUNT"] == []


def test_quick_summary_is_validated_merged_and_digested(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _with_quick(b)
    assert AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(o, b, NOW)
    a = rec["source_metadata"]["analysis"]
    assert a["quick_summary"][0]["claim_ids"] == ["specific-changes-1", "compatibility-1"] and a["quick_summary"][1]["action_needed"] == "REQUIRED"
    ids = {c["claim_id"] for c in rec["claims"]}
    assert all(cid in ids for q in a["quick_summary"] for cid in q["claim_ids"])
    # the digest covers the Layer 1 text: editing it after validation is detected
    from adp import analysis as AN
    assert a["output_sha256"] == AN.analysis_digest(rec)
    a["quick_summary"][0]["text"]["en"] = "Edited."
    assert a["output_sha256"] != AN.analysis_digest(rec)
    # the schema of the record accepts it and the count flag is informational only (2 items, 5 to 8 recommended)
    assert [f for f in AG.quality_flags(o, b) if f["code"] == "QUICK_SUMMARY_COUNT"][0]["detail"].startswith("2 items")


def test_quick_summary_errors(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _with_quick(b)
    o["quick_summary"][0]["claim_ids"] = ["specific-changes-9"]
    assert any("does not name an item" in e for e in AG.validate_analysis_output(o, b))
    o = _with_quick(b)
    o["quick_summary"][0]["claim_ids"] = ["applicability-1"]  # INFERENCE item behind a FACT summary
    assert any("FACT items only" in e for e in AG.validate_analysis_output(o, b))
    o = _with_quick(b)
    o["quick_summary"][1]["kind"] = "UNKNOWN"
    assert any("UNKNOWN items only" in e for e in AG.validate_analysis_output(o, b))
    o = _with_quick(b)
    o["quick_summary"][1]["text"] = _loc("Same text", "Same text")
    assert any("ja equals en" in e or "no Japanese" in e for e in AG.validate_analysis_output(o, b))
    o = _with_quick(b)
    o["quick_summary"][0]["claim_ids"] = []
    assert AG.validate_analysis_output(o, b)  # schema: at least one id
    o = _with_quick(b)
    o["quick_summary"][0]["action_needed"] = "MAYBE"
    assert AG.validate_analysis_output(o, b)


def test_quick_summary_count_flag_is_soft_and_parity_is_a_gate_review(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    o = _with_quick(b)
    o["quick_summary"] = o["quick_summary"] * 5  # 10 items: over 8 is a flag, not an error
    assert AG.validate_analysis_output(o, b) == []
    assert any(f["code"] == "QUICK_SUMMARY_COUNT" for f in AG.quality_flags(o, b))
    o = _with_quick(b)
    o["quick_summary"][1]["text"] = _loc("Script users should check first, only after the upgrade.", "スクリプト利用者は先に確認すべきです。")
    rec = AG.build_record_from_output(o, b, NOW)
    assert any(x.startswith("quick_summary[1]: CONDITION_PARITY") for x in Q.parity_record_flags(rec))


def test_ingest_gate_and_site_export_with_quick_summary(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    o = _with_quick(b)
    os.makedirs(os.path.join(out, "analysis-output"), exist_ok=True)
    write_json(os.path.join(out, "analysis-output", uid + ".json"), o)
    s = AG.ingest(reg, CFG, QUALITY, out, NOW)
    assert s["accepted"] == [uid] and s["gate_verdict"] in ("PASS", "REVIEW") and "analysis.agentic" not in s["gate_reason_codes"]
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    assert rec["source_metadata"]["analysis"]["quick_summary"]
    from adp import sitedata
    idx_dir = str(tmp_path / "site")
    sitedata.export_site_data([dict(rec, review_status="PUBLISHED", approval={"approved_by": "t", "approved_at": "t", "approval_ref": "t"},
                                    publication={"published_at": "t", "deployment_ref": "t"})], idx_dir, NOW)
    d = read_json(os.path.join(idx_dir, "updates", uid + ".json"))
    assert d["labels"]["analysis"]["quick_summary"][0]["claim_ids"][0] == "specific-changes-1"
    rec["source_metadata"]["analysis"]["quick_summary"][0]["text"]["en"] = "Tampered."
    write_json(os.path.join(out, "run", "updates", uid + ".json"), rec)
    assert "analysis.agentic" in G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)["reason_codes"]


def test_scope_marker_is_optional_carried_and_validated(tmp_path):
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    o["fields"]["compatibility"][0]["scope"] = "EXISTING_CONTEXT"
    o["fields"]["specific_changes"][0]["scope"] = "CHANGED_IN_VERSION"
    assert AG.validate_analysis_output(o, b) == []
    rec = AG.build_record_from_output(o, b, NOW)
    by = {c["claim_id"]: c for c in rec["claims"]}
    assert by["compatibility-1"]["scope"] == "EXISTING_CONTEXT" and by["specific-changes-1"]["scope"] == "CHANGED_IN_VERSION"
    assert "scope" not in by["applicability-1"]
    o["fields"]["compatibility"][0]["scope"] = "NEW"
    assert AG.validate_analysis_output(o, b)
    assert schema.validate(rec, "update-record-v2.schema.json") == []


# ----------------------------------------------------------------------------------------------- WP2 size metric

def _sized_output():
    t = lambda en, ja: {"en": en, "ja": ja}  # noqa: E731
    return {
        "summary": t("Summary text here.", "要約です。"),
        "evidence": [{"ref_id": "e1", "quote": "Q" * 150}],
        "quick_summary": [{"kind": "FACT", "text": t("Quick point one.", "要点一。"), "claim_ids": ["specific-changes-1"]}],
        "fields": {
            "specific_changes": [{"kind": "FACT", "text": t("Doctor reports the guard policy of infra scopes.", "doctor は infra の guard policy を報告します。"),
                                  "evidence_refs": ["e1"], "basis": "B" * 500}],
            "use_cases": [{"kind": "FACT", "text": t("Doctor reports the guard policy of infra scopes.", "doctor は infra の guard policy を報告します。")}],
            "how_to_use": [{"kind": "INFERENCE", "text": t("Run the doctor tool before the upgrade and read its report.", "アップグレード前に doctor を実行して報告を読みます。"),
                            "contextual": {"reasoning": t("Reason text.", "理由。")}}],
        },
        "references": [{"ref_id": "r1", "note": "N" * 200}],
        "change_coverage": [{"unit_ids": ["u1"], "disposition": "MINOR", "reason": t("R" * 300, "理" * 300)}],
    }


def test_analysis_size_counts_body_only_and_reports_ratio_and_repetition():
    rep = Q.analysis_size(_sized_output(), 1000)
    en = rep["languages"]["en"]
    expected = sum(len(x) for x in ("Summary text here.", "Quick point one.", "Doctor reports the guard policy of infra scopes.",
                                    "Doctor reports the guard policy of infra scopes.",
                                    "Run the doctor tool before the upgrade and read its report.", "Reason text."))
    assert en["body_chars"] == expected  # no quotes, basis, notes or coverage reasons
    assert en["by_layer"]["layer1"] == len("Quick point one.") and en["ratio"] == round(expected / 1000, 3) and en["guideline_position"] == "BELOW"
    assert rep["metric_only"] is True and rep["layers"]["quick_summary_items"] == 1
    assert rep["repetition"]["en"]["exact_repeated_sentences"] == 1 and rep["repetition"]["ja"]["exact_repeated_sentences"] == 1
    assert Q.analysis_size(_sized_output(), None)["languages"]["en"].get("ratio") is None
    for chars, pos in ((expected / 0.6, "WITHIN"), (expected / 2, "ABOVE")):
        assert Q.analysis_size(_sized_output(), chars)["languages"]["en"]["guideline_position"] == pos


def test_analysis_size_near_duplicate_and_layer1_is_not_counted_as_repeat():
    o = _sized_output()
    o["fields"]["use_cases"][0]["text"]["en"] = "Doctor reports the guard policy of infra scopes now."
    o["fields"]["use_cases"][0]["text"]["ja"] = "別の文です。"
    rep = Q.analysis_size(o, 1000)["repetition"]["en"]
    assert rep["exact_repeated_sentences"] == 0 and rep["near_duplicate_sentences"] == 1
    o2 = _sized_output()
    o2["quick_summary"][0]["text"] = o2["fields"]["specific_changes"][0]["text"]
    assert Q.analysis_size(o2, 1000)["repetition"]["en"]["exact_repeated_sentences"] == 1  # only the Layer 2 pair


def test_analysis_size_cli_is_exit_0_metric(tmp_path, capsys):
    o = _sized_output()
    f, rf = str(tmp_path / "o.json"), str(tmp_path / "rep.json")
    write_json(f, o)
    assert cli_main(["analysis-size", "--package", "aidlc", "--output", f, "--changelog-chars", "1000", "--out", rf]) == 0
    printed = capsys.readouterr().out
    assert "analysis-size en body_chars=" in printed and "metric_only=true" in printed
    rep = read_json(rf)
    assert rep["package"] == "aidlc" and rep["changelog_chars"] == 1000
    bundle = {"changelog_section": {"chunks": [{"char_count": 400}, {"char_count": 600}]}}
    bf = str(tmp_path / "b.json")
    write_json(bf, bundle)
    assert Q.bundle_changelog_chars(bundle) == 1000
    assert cli_main(["analysis-size", "--package", "aidlc", "--output", f, "--bundle", bf]) == 0
    assert cli_main(["analysis-size", "--package", "nope", "--output", f]) == 2
    assert cli_main(["analysis-size", "--package", "aidlc", "--output", str(tmp_path / "missing.json")]) == 2


def test_size_metric_is_not_wired_into_gate_or_validation():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for mod in ("gate.py", "agentic.py", "publish_check.py", "delivery.py", "delivery_run.py"):
        src = open(os.path.join(root, "src", "adp", mod), encoding="utf-8").read()
        assert "analysis_size" not in src and "SIZE_GUIDELINE" not in src, mod


def test_committed_old_analyses_still_validate_against_the_schema():
    base = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "docs", "evidence", "phase-1", "content-quality", "aidlc-final", "analysis-output")
    files = [f for f in os.listdir(base) if f.endswith(".json")]
    assert files
    for f in files:
        o = read_json(os.path.join(base, f))
        assert "quick_summary" not in o
        assert schema.validate(o, "agentic-analysis.schema.json") == [], f
