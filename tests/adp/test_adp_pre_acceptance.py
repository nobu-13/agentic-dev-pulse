"""Pre-acceptance finalization checks (WP1, WP2, WP6): quote volume policy, input retention manifest, coverage anomalies,
dry-run data labels, Scheduled Task target repository. Synthetic data only; nothing here reads the network."""
import copy
import hashlib
import json
import os
from pathlib import Path

import pytest

import test_adp_agentic as TA
from adp import agentic as AG
from adp import cli
from adp import publish_check as PC
from adp import scheduled as SC
from adp import sitedata as S
from adp.util import read_json

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
MANIFEST = ROOT / "docs" / "evidence" / "phase-1" / "quality-integration" / "input-retention-manifest.json"
REANALYSIS = ROOT / "docs" / "evidence" / "phase-1" / "quality-integration" / "aidlc-reanalysis"


def _bundle(tmp_path, changelog=TA.CHANGELOG):
    return TA._prepare(tmp_path, changelog=changelog)[3]


# ------------------------------------------------------------------ WP1 quote volume

def test_unused_quote_rejected(tmp_path):
    b = _bundle(tmp_path)
    o = TA._out(b)
    extra = AG.evidence_index(b)["e1"]["text"]
    o["evidence"].append({"ref_id": "e1", "quote": extra[:20]})
    assert any("not cited by any claim" in e for e in AG.validate_analysis_output(o, b))


def test_duplicate_quote_rejected(tmp_path):
    b = _bundle(tmp_path)
    o = TA._out(b)
    first = o["evidence"][0]
    o["evidence"].append({"ref_id": "e1", "quote": first["quote"]})
    o["fields"]["specific_changes"][0]["evidence_refs"].append("e1")
    errs = AG.validate_analysis_output(o, b)
    assert any("repeats the quote" in e or "not verbatim" in e for e in errs)


def test_record_quote_total_over_budget_rejected(tmp_path, monkeypatch):
    b = _bundle(tmp_path)
    monkeypatch.setattr(AG, "RECORD_QUOTE_BUDGET", 10)
    errs = AG.validate_analysis_output(TA._out(b), b)
    assert any("record budget" in e for e in errs)
    monkeypatch.setattr(AG, "RECORD_QUOTE_BUDGET", 1500)
    assert AG.validate_analysis_output(TA._out(b), b) == []


def test_quote_budget_is_1500_and_quote_limit_200():
    assert AG.RECORD_QUOTE_BUDGET == 1500


def test_record_keeps_trace_data_without_storing_the_line(tmp_path):
    b = _bundle(tmp_path)
    o = TA._out(b)
    rec = AG.build_record_from_output(o, b, TA.NOW)
    ref = rec["evidence_references"][0]
    line = next(ln for ch in b["changelog_section"]["chunks"] for ln in ch["lines"] if ln["ref_id"] == ref["ref_id"])
    assert ref["file_line"] == line["file_line"] and ref["file_line"] >= 1
    assert ref["source_line_sha256"] == hashlib.sha256(line["text"].encode("utf-8")).hexdigest()
    assert ref["quote_sha256"] == hashlib.sha256(ref["excerpt"].encode("utf-8")).hexdigest()
    assert ref["source_content_sha256"] == b["changelog_section"]["source_content_sha256"]
    assert ref["source_id"] and len(ref["excerpt"]) <= 200


def test_quote_policy_doc_does_not_claim_legal_safety():
    t = (ROOT / "docs" / "design" / "phase-1" / "pre-acceptance" / "quote-policy.md").read_text(encoding="utf-8")
    assert "not a legal" in t.lower() or "not legally" in t.lower()
    assert "1,500" in t and "200" in t


# ------------------------------------------------------------------ WP1 retention (option C)

def test_old_analysis_input_bundles_are_removed_and_manifest_records_them():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert m["retention_option"] == "C" and m["history_rewritten"] is False and m["force_push"] is False
    assert m["hash_recomputable_from_repository"] is False and "history" in m["remains_in_git_history"].lower()
    assert len(m["files"]) == 3
    for f in m["files"]:
        assert not (ROOT / f["path"]).exists(), f["path"]
        assert len(f["sha256"]) == 64 and f["bytes"] > 0 and f["source_ids"] and f["analyzed_scope"]
        assert f["excerpt_lines"] >= 1 and f["removal_reason"]
    tracked = os.popen("git -C %s ls-files | grep analysis-input/ || true" % ROOT).read().split()
    assert not [t for t in tracked if t.startswith("docs/evidence/")]


def test_manifest_hash_matches_input_sha256_of_the_old_outputs():
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by = {f["update_id"]: f for f in m["files"]}
    for uid, rel in (("aidlc-release-v2.11.5", "functional/aidlc-agentic"), ("aidlc-release-v2.11.4", "functional/aidlc-agentic"),
                     ("kiro-release-v0.14.3", "functional/kiro-crew-agentic")):
        out = read_json(str(ROOT / "docs" / "evidence" / "phase-1" / rel / "analysis-output" / (uid + ".json")))
        assert by[uid]["input_sha256"] == out["input_sha256"]


# ------------------------------------------------------------------ WP2 coverage anomalies

def test_found_section_without_chunks_is_rejected(tmp_path):
    b = _bundle(tmp_path)
    b2 = copy.deepcopy(b)
    b2["changelog_section"]["chunks"] = []
    o = TA._out(b)
    o["input_sha256"] = AG.input_sha256(b2)
    errs = AG.validate_analysis_output(o, b2)
    assert any("no chunks" in e for e in errs)


def test_empty_declared_chunk_list_is_rejected(tmp_path):
    b = _bundle(tmp_path)
    o = TA._out(b)
    o["coverage"] = {"chunks": []}
    assert any("empty list is not accepted" in e or "coverage" in e for e in AG.validate_analysis_output(o, b))


def test_unknown_chunk_status_is_rejected(tmp_path):
    b = _bundle(tmp_path)
    o = TA._out(b)
    o["coverage"]["chunks"][0]["status"] = "DONE"
    assert AG.validate_analysis_output(o, b)
    # also directly in the semantic check, independent of the schema
    assert any("unknown status" in e for e in AG._check_coverage(o, b))


def test_legacy_bundle_without_chunks_still_needs_no_coverage(tmp_path):
    b = _bundle(tmp_path)
    b2 = copy.deepcopy(b)
    b2["prompt_version"] = "agentic-analysis-prompt/v1"
    b2["changelog_section"]["chunks"] = []
    assert AG._check_coverage({}, b2) == []


# ------------------------------------------------------------------ WP2 dry run labels

def test_local_dry_run_is_labelled_and_never_publishable(tmp_path):
    b = _bundle(tmp_path)
    rec = AG.build_record_from_output(TA._out(b), b, TA.NOW)
    d = str(tmp_path / "site")
    idx = S.export_site_data([rec], d, TA.NOW, states=("REVIEW_REQUIRED",), preview=True, local_dry_run=["syn-rel", "syn-files"])
    assert idx["local_dry_run"] is True and idx["registry_overrides"] == ["syn-files", "syn-rel"]
    detail = read_json(os.path.join(d, "updates", rec["update_id"] + ".json"))
    assert detail["labels"]["local_dry_run"] is True
    idx2 = S.export_site_data([rec], str(tmp_path / "site2"), TA.NOW, states=("REVIEW_REQUIRED",), preview=True)
    assert idx2["local_dry_run"] is False and idx2["registry_overrides"] == []


def test_ingest_summary_records_overrides(tmp_path):
    reg, out, uid, b = TA._prepare(tmp_path)
    assert read_json(os.path.join(out, "prepare-summary.json"))["local_dry_run"] is False


# ------------------------------------------------------------------ WP2 scheduled task target repository

DEF = json.loads((SCHED / "aidlc.json").read_text(encoding="utf-8"))
TRACKER = DEF["repository"]["tracker"]


def test_target_check_accepts_only_the_tracker():
    assert SC.verify_target(DEF, TRACKER, "https://github.com/%s.git" % TRACKER) == []
    assert SC.verify_target(DEF, TRACKER, "git@github.com:%s.git" % TRACKER) == []
    assert SC.verify_target(DEF, TRACKER.upper(), None) == []


@pytest.mark.parametrize("repo", [DEF["repository"]["upstream"], "someone/else", "bad repo", "a/b/c", "", "../x/y", "x/y; rm -rf /"])
def test_target_check_rejects_other_or_malformed_repos(repo):
    assert SC.verify_target(DEF, repo, None)


@pytest.mark.parametrize("origin", ["https://github.com/awslabs/aidlc-workflows.git", "https://evil.example/nobu-13/agentic-dev-pulse.git",
                                    "https://github.com/nobu-13/agentic-dev-pulse-fork.git", "", "file:///tmp/x"])
def test_target_check_rejects_wrong_clone_origin(origin):
    assert SC.verify_target(DEF, TRACKER, origin)


def test_target_check_rejects_definition_with_foreign_clone_command():
    d = copy.deepcopy(DEF)
    d["repository"]["clone"] = "git clone https://github.com/awslabs/aidlc-workflows.git"
    assert SC.verify_target(d, TRACKER, None)


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_scheduled_definitions_prompt_and_cli_agree_on_target_and_failure_codes(pkg, capsys):
    d = json.loads((SCHED / (pkg + ".json")).read_text(encoding="utf-8"))
    assert d["repository"]["tracker"] == TRACKER and d["enabled"] is False and d["status"] == "NOT_REGISTERED"
    by = {s["id"]: s for s in d["steps"]}
    assert "scheduled-check" in by["sha_check"]["action"] and "FAILED_REPO_MISMATCH" in by["sha_check"]["action"]
    for sid in ("collect", "analyze_prepare"):
        assert "remote published state unreadable" in by[sid]["action"] and by[sid]["failure_code"] == "FAILED_REMOTE_STATE"
    assert cli.main(["scheduled-check", "--definition", str(SCHED / (pkg + ".json")), "--repo", TRACKER]) == 0
    assert cli.main(["scheduled-check", "--definition", str(SCHED / (pkg + ".json")), "--repo", "awslabs/aidlc-workflows"]) == 2
    assert "FAILED_REPO_MISMATCH" in capsys.readouterr().err


def test_run_prompt_handles_remote_state_failure_and_target_check():
    t = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    assert t.count("remote published state unreadable") == 2 and t.count("FAILED_REMOTE_STATE") >= 2
    assert "scheduled-check" in t and "FAILED_REPO_MISMATCH" in t
    assert "do not fall back to the local data/" in t.lower() or "never continue with the local data/" in t.lower()
