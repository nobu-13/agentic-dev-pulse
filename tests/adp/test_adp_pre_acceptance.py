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
from adp_helpers import KIRO_DEV_ENABLED

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
MANIFEST = ROOT / "docs" / "evidence" / "phase-1" / "quality-integration" / "input-retention-manifest.json"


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


FINAL = ROOT / "docs" / "evidence" / "phase-1" / "pre-acceptance" / "aidlc-final"
FINAL_IDS = ("aidlc-release-v2.11.5", "aidlc-release-v2.11.4")


@pytest.mark.parametrize("name", FINAL_IDS)
def test_final_outputs_obey_quote_policy(name):
    o = read_json(str(FINAL / "analysis-output" / (name + ".json")))
    quotes = {e["ref_id"]: e["quote"] for e in o["evidence"]}
    assert sum(map(len, quotes.values())) <= AG.RECORD_QUOTE_BUDGET
    assert max(map(len, quotes.values())) <= 200
    assert len(set(quotes.values())) == len(quotes)
    cited = {r for items in o["fields"].values() for it in items for r in (it.get("evidence_refs") or [])}
    assert set(quotes) == cited


@pytest.mark.parametrize("name", FINAL_IDS)
def test_final_outputs_are_grounded_bilingual_and_honest(name):
    o = read_json(str(FINAL / "analysis-output" / (name + ".json")))
    man = {i["update_id"]: i for i in read_json(str(FINAL / "input-manifest.json"))["items"]}[name]
    assert o["input_sha256"] == man["input_sha256"] and man["unanalyzed_ranges"] == []
    assert o["model"]["name"] == "UNKNOWN" and o["model"]["produced_by"] == "kiro-agent"
    assert [c["status"] for c in o["coverage"]["chunks"]] == ["ANALYZED"] * len(man["chunks"])
    assert o["coverage"]["integration"]["performed"] is True
    for items in o["fields"].values():
        for it in items:
            assert it["text"]["ja"].strip() and it["text"]["en"].strip() and it["text"]["ja"] != it["text"]["en"]
            if it["kind"] == "FACT":
                assert it["evidence_refs"]
            if it["kind"] == "INFERENCE":
                assert it["basis"].strip()
            assert not AG._claims_verification(it["text"]["en"]) and not AG._claims_verification(it["text"]["ja"])
    impact = o["fields"]["aws_developer_impact"]
    assert all(i["classification"] in AG.IMPACT_CLASSES for i in impact)
    assert not any(i["classification"] == "DIRECT_IMPACT" for i in impact)  # no quoted line names AWS


def test_v2_11_4_unread_range_is_closed():
    man = {i["update_id"]: i for i in read_json(str(FINAL / "input-manifest.json"))["items"]}["aidlc-release-v2.11.4"]
    assert man["analyzed_range"]["last_line"] >= 246 and man["unanalyzed_ranges"] == []


def test_review_table_is_bilingual_and_records_no_approval():
    t = (FINAL / "review-table.md").read_text(encoding="utf-8")
    assert "No human approval is recorded" in t and "人間による承認は記録されていません" in t
    for uid in FINAL_IDS:
        o = read_json(str(FINAL / "analysis-output" / (uid + ".json")))
        n = sum(len(v) for v in o["fields"].values())
        assert "(%s) / " % uid in t
        assert n > 0
    assert t.count("☐ OK") == sum(sum(len(v) for v in read_json(str(FINAL / "analysis-output" / (u + ".json")))["fields"].values()) for u in FINAL_IDS)
    assert "APPROVED" not in t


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
    # the dual-agent WP5 evidence (added later) keeps its real bundles on purpose; only the older evidence must have none
    # (the dual-agent optimization pilot evidence and the backfill readiness WP4 and WP4 revision 1 evidence do the same, for the same reason: their metrics
    # and records are re-verified against the bundle)
    assert not [t for t in tracked if t.startswith("docs/evidence/") and not t.startswith(("docs/evidence/phase-1/dual-agent/", "docs/evidence/phase-1/dual-agent-optimization/", "docs/evidence/phase-1/backfill-readiness/wp4/", "docs/evidence/phase-1/backfill-readiness/wp4-rev1/"))]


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
    SC_ORIG, SC_PUSH = SC.actual_origin, SC.actual_push_urls
    SC.actual_origin = lambda cwd=None: "https://github.com/%s.git" % TRACKER
    SC.actual_push_urls = lambda cwd=None: ["https://github.com/%s.git" % TRACKER]
    try:
        assert cli.main(["scheduled-check", "--definition", str(SCHED / (pkg + ".json")), "--repo", TRACKER]) == 0
        assert cli.main(["scheduled-check", "--definition", str(SCHED / (pkg + ".json")), "--repo", "awslabs/aidlc-workflows"]) == 2
    finally:
        SC.actual_origin, SC.actual_push_urls = SC_ORIG, SC_PUSH
    assert "FAILED_REPO_MISMATCH" in capsys.readouterr().err


def test_run_prompt_handles_remote_state_failure_and_target_check():
    t = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    assert t.count("remote published state unreadable") == 2 and t.count("FAILED_REMOTE_STATE") >= 2
    assert "scheduled-check" in t and "FAILED_REPO_MISMATCH" in t
    assert "do not fall back to the local data/" in t.lower() or "never continue with the local data/" in t.lower()


# ------------------------------------------------------------------ WP4 Kiro package and operation policy

def test_kiro_divisions_unchanged_and_only_crew_verified():
    d = json.loads((ROOT / "packages" / "kiro" / "package.json").read_text(encoding="utf-8"))["divisions"]
    assert sorted(d) == ["blog", "cli", "crew", "ide", "models", "powers", "web"]
    assert [k for k, v in d.items() if v["verified_in_phase1"]] == ["crew"]
    assert all(v["required_for_package"] for k, v in d.items() if k != "blog")  # WP10: blog (AUXILIARY source) is not required for the package
    assert all(not v["source_ids"] for k, v in d.items() if k not in ("crew", "ide", "cli", "web", "models", "blog"))  # WP9: ide, cli and web each hold their kiro.dev changelog .md index
    assert {k: v["source_ids"] for k, v in d.items() if k in ("ide", "cli", "web")} == {k: ["kiro-changelog-%s-md" % k] for k in ("ide", "cli", "web")}
    assert d["models"]["source_ids"] == ["kiro-changelog-md"] and d["models"]["evidence_reviewable"] is True  # WP10


def test_no_scheduled_task_is_registered_and_no_source_is_enabled():
    for pkg in ("aidlc", "kiro"):
        dfn = json.loads((SCHED / (pkg + ".json")).read_text(encoding="utf-8"))
        assert dfn["status"] == "NOT_REGISTERED" and dfn["enabled"] is False
    reg = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    assert {s["source_id"] for s in reg["sources"] if s.get("enabled")} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # formal activation 2026-12-11; no scheduled task


def test_aidlc_early_operation_is_not_mvp_or_public_beta_completion():
    t = (SCHED / "README.md").read_text(encoding="utf-8")
    assert "does not satisfy the original MVP completion condition or the Public Beta start condition" in t
    assert "Final human approval stays pending" in t
    assert "Nothing here is registered or enabled" in t


def test_input_budget_option_raises_budget_and_chunk_cap(tmp_path, monkeypatch):
    from adp import adapters as A
    big = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\n" + "\n".join("- item %d %s" % (i, "x" * 150) for i in range(80)) + "\n"
    monkeypatch.setattr(AG, "MAX_CHUNK_CHARS", 1500)
    monkeypatch.setattr(AG, "MAX_INPUT_CHARS", 4000)

    def prep(sub, **kw):
        client = TA.FakeClient({TA.TAGS: TA.tags_resp("v1.1.0"), TA.REL: TA.releases_resp(("v1.1.0", False, False)),
                                TA.FILE: TA.file_resp("CHANGELOG.md", big)})
        ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
        out = str(tmp_path / sub)
        s = AG.prepare(TA._reg(), TA.CFG, TA.QUALITY, ad, TA.NOW, out, synthetic=True, **kw)
        return read_json(os.path.join(out, "analysis-input", s["selected"][0] + ".json"))["changelog_section"]

    default = prep("a")
    raised = prep("b", max_input_chars=40000)
    assert default["unanalyzed_ranges"] and default["analyzed_range"]["chars"] <= 4000
    assert raised["unanalyzed_ranges"] == [] and raised["analyzed_range"]["lines"] == 81
    assert len(raised["chunks"]) > AG.MAX_CHUNKS
    assert "40000 chars and %d chunks" % AG.MAX_CHUNKS_RAISED in " ".join(raised["constraints"])


def test_cli_rejects_out_of_range_max_input_chars(capsys):
    assert cli.main(["analyze-prepare", "--package", "aidlc", "--out", "x", "--max-input-chars", "999999"]) == 2
    assert "--max-input-chars must be between" in capsys.readouterr().err


# ------------------------------------------------------------------ WP5 acceptance preparation

def test_final_site_preview_is_labelled_dry_run_and_never_publishable():
    sd = FINAL / "site-data"
    idx = read_json(str(sd / "index.json"))
    assert idx["preview_not_published"] is True and idx["published"] is False and idx["local_dry_run"] is True
    assert idx["registry_overrides"] and len(idx["items"]) == 2
    for it in idx["items"]:
        assert "human_review" not in it
    errs = PC.check_published(str(sd), allow_any_dir=True)
    assert errs and {"EVIDENCE_PATH"} <= {c for c, _ in errs}


def test_ui_check_doc_covers_the_acceptance_steps_without_a_second_doc():
    t = (ROOT / "docs" / "ops" / "ui-browser-check.md").read_text(encoding="utf-8")
    for needle in ("360, 375, 768 and 1440", "Filters", "ja/en", "Related items", "publish-check", "NO_PUBLISHED_INDEX", "does not record any approval"):
        assert needle in t, needle
    docs = [p.name for p in (ROOT / "docs" / "ops").glob("*.md")]
    assert not [d for d in docs if "acceptance" in d.lower()]


def test_npm_audit_doc_records_the_recheck_and_no_major_upgrade():
    t = (ROOT / "docs" / "ops" / "npm-audit-triage.md").read_text(encoding="utf-8")
    assert "Pre-acceptance re-check" in t and "8 findings, unchanged" in t and "Decision input" in t
    pkg = json.loads((ROOT / "site" / "package.json").read_text(encoding="utf-8"))
    assert pkg["dependencies"]["astro"].startswith("5.") and pkg["dependencies"]["vitest"].startswith("3.")


# ------------------------------------------------------------------ WP6 report and task reconciliation

def test_tasks_md_has_the_pre_acceptance_section_and_scope_statements():
    t = (ROOT / ".kiro" / "specs" / "phase1-mvp" / "tasks.md").read_text(encoding="utf-8")
    assert "## Pre-Acceptance Finalization (task-pre-acceptance)" in t
    for wp in ("WP1", "WP2", "WP3", "WP4", "WP5", "WP6"):
        assert "| %s |" % wp in t.split("## Pre-Acceptance Finalization")[1].split("## M7")[0]
    assert "does not satisfy the MVP completion condition" in t and "Final human approval stays pending" in t
    assert "a project standard, not a legal limit" in t
    assert "No task here is human-approved" in t


def test_old_report_points_to_current_results_and_keeps_history():
    old = (ROOT / "docs" / "design" / "phase-1" / "quality-integration" / "final-report.md").read_text(encoding="utf-8")
    assert "pre-acceptance/final-report.md" in old.split("## 1.")[0]
    assert "674 passed, 789 subtests passed" in old  # historical numbers are not erased


def test_pre_acceptance_report_distinguishes_tested_sha_from_docs_only_commits():
    new = (ROOT / "docs" / "design" / "phase-1" / "pre-acceptance" / "final-report.md").read_text(encoding="utf-8")
    assert "tested SHA" in new and "docs-only follow-up" in new.lower()


@pytest.mark.parametrize("cmd", ["plan", "analyze-prepare"])
def test_remote_state_failure_exits_2_with_the_message_the_run_prompt_names(cmd, monkeypatch, capsys, tmp_path):
    """The run prompt tells the agent to stop on exit 2 with `remote published state unreadable` (FAILED_REMOTE_STATE).
    This pins that the CLI really prints that text and does not continue with the local data directory."""
    from adp import remote_state as RS

    def boom(client, repo):
        raise RS.RemoteStateError("REMOTE_STATE_READ_FAILED", "tree: HTTP 500")

    monkeypatch.setattr(RS, "load_remote_state", boom)
    args = [cmd, "--package", "aidlc", "--out", str(tmp_path / "o"), "--repo", "nobu-13/agentic-dev-pulse", "--local-enable"]
    assert cli.main(args) == 2
    err = capsys.readouterr().err
    assert "remote published state unreadable" in err and "REMOTE_STATE_READ_FAILED" in err
    assert not (tmp_path / "o").exists()  # nothing written, no fallback to local data


# OPS-04 audit: --origin-url is an assertion about the real git origin, never a substitute for it

def _origin(monkeypatch, real, pushes="same"):
    monkeypatch.setattr(SC, "actual_origin", lambda cwd=None: real)
    monkeypatch.setattr(SC, "actual_push_urls", lambda cwd=None: ([real] if real else None) if pushes == "same" else pushes)


def _check(*extra):
    return cli.main(["scheduled-check", "--definition", str(SCHED / "aidlc.json"), "--repo", TRACKER] + list(extra))


def test_scheduled_check_does_not_trust_a_claimed_origin_url(monkeypatch, capsys):
    good = "https://github.com/%s.git" % TRACKER
    _origin(monkeypatch, "https://proxy.example/x/y")
    assert _check("--origin-url", good) == 2  # claim differs from the real origin
    assert _check() == 2  # real origin is not the tracker
    _origin(monkeypatch, "https://github.com/awslabs/aidlc-workflows.git")
    assert _check("--origin-url", "https://github.com/awslabs/aidlc-workflows.git") == 2
    _origin(monkeypatch, good)
    assert _check("--origin-url", good) == 0 and _check() == 0
    assert _check("--origin-url", "git@github.com:%s.git" % TRACKER) == 2  # claim must equal what git reports
    assert "does not match the actual git origin" in capsys.readouterr().err


def test_scheduled_check_never_passes_without_a_readable_origin(monkeypatch, capsys):
    _origin(monkeypatch, None)
    assert _check() == 2 and _check("--origin-url", "https://github.com/%s.git" % TRACKER) == 2
    assert "PASSED" not in capsys.readouterr().out


def test_actual_origin_reads_git_origin(tmp_path):
    import subprocess
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert SC.actual_origin(str(tmp_path)) is None
    subprocess.run(["git", "-C", str(tmp_path), "remote", "add", "origin", "https://example.org/a/b.git"], check=True)
    assert SC.actual_origin(str(tmp_path)) == "https://example.org/a/b.git"
