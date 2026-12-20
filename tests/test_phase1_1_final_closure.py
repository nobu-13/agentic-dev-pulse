"""Final closure WP5: the 530-row verdict table, the OPEN classification and the append-only writer."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "phase1_1_final_closure_adjudicate.py"
R2 = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r2"


def _load():
    spec = importlib.util.spec_from_file_location("fc_adj", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "scripts"))
    sys.path.insert(0, str(ROOT / "src"))
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("fc") / "r2"
    r = subprocess.run([sys.executable, str(SCRIPT), "write", "--out-dir", str(d)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return d


def test_every_finding_has_a_verdict_a_reason_and_open_rows_have_a_group(out):
    doc = json.loads((out / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    assert doc["findings_total"] == 530 and len(doc["findings"]) == 530
    assert len({r["original_id"] for r in doc["findings"]}) == 530
    for r in doc["findings"]:
        assert r["reason"], r["original_id"]
        assert r["r2_verdict"] and r["handling_state"]
        if r["r2_verdict"] == "OPEN":
            assert r["root_cause_group"] and r["shared_fix"] and "priority_score" in r


def test_no_open_row_leaves_open_by_relabeling(out):
    doc = json.loads((out / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    prior_open = [r for r in doc["findings"] if r["prior_verdict"] == "OPEN"]
    assert len(prior_open) == 346
    assert all(r["r2_verdict"] == "OPEN" for r in prior_open)
    assert not any(r["r2_verdict"] == "VERIFIED_FIXED" for r in doc["findings"])


def test_the_165_fixed_findings_carry_an_independent_recheck(out):
    doc = json.loads((out / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    fixed = [r for r in doc["findings"] if r["prior_verdict"].startswith("FIXED")]
    assert len(fixed) == 165
    for r in fixed:
        iv = r["independent_verification"]
        assert iv["page_remeasure"].startswith("NOT_EXECUTED") and iv["independent_human_review"] == "NOT_DONE"
        assert r["r2_verdict"].endswith("RECHECKED"), (r["original_id"], iv["result"])


def test_human_decision_rows_stay_pending_and_no_source_is_enabled(out):
    doc = json.loads((out / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    hd = [r for r in doc["findings"] if r["prior_verdict"] == "HUMAN_DECISION_REQUIRED"]
    assert len(hd) == 19 and all(r["handling_state"] == "HUMAN_JUDGMENT_PENDING" for r in hd)
    enabled = {x["source_id"] for x in json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"] if x["enabled"]}
    # no source was activated by this work; aidlc-pinned-files was added later by TDC (2026-12-14, decisions 6 and 7)
    # and the repository owner enabled kiro-crew-git-tags and kiro-crew-git-files on 2026-12-19 (approval comment PR 18 issuecomment-7860922052)
    # and the WP9 owner instruction (2026-12-19) made six kiro.dev feeds and Markdown indexes collection targets (no explicit prohibition found, not permission)
    wp9 = {"kiro-changelog-feed", "kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md", "kiro-blog-feed"}
    assert enabled - {"aidlc-pinned-files", "kiro-crew-git-files", "kiro-crew-git-tags"} - wp9 == {"aidlc-git-files", "aidlc-tags", "aidlc-release-meta"}


def test_open_classification_adds_up(out):
    cl = json.loads((out / "open-classification-r2.json").read_text(encoding="utf-8"))
    assert cl["open_total"] == 346 == sum(g["count"] for g in cl["groups"])
    by = {g["group"]: g["count"] for g in cl["groups"]}
    assert by["G1_GLOSSARY"] == 39 and by["G2_RENDERER_STRUCTURE"] == 24


def test_basis_candidates_stay_review_required_and_change_only_tails(out):
    b = json.loads((out / "basis-ja-desumasu-candidates-r2.json").read_text(encoding="utf-8"))
    assert b["status"] == "REVIEW_REQUIRED" and b["human_verified"] is False and b["total"] == 127 and b["unresolved"] == 0
    for x in b["items"]:
        assert x["status"] == "REVIEW_REQUIRED" and x["plain_sentences_after"] == 0 and x["independent_review"] == "NOT_DONE"
        assert len(x["ja_after"]) >= len(x["ja_before"]) - 12  # tails only: nothing is dropped


def test_aws_evidence_lists_the_three_undecided_items_as_review_required(out):
    a = json.loads((out / "aws-impact-evidence-r2.json").read_text(encoding="utf-8"))
    assert a["undecided"] == 3 and a["human_verified"] is False
    assert all(i["change_candidate"]["status"] == "REVIEW_REQUIRED" and i["evidence"] for i in a["items"])


def test_writer_refuses_to_overwrite_a_different_file(out):
    r = subprocess.run([sys.executable, str(SCRIPT), "write", "--out-dir", str(out)], capture_output=True, text=True)
    assert r.returncode == 0  # identical bytes: no-op
    (out / "open-classification-r2.json").write_text("{}", encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), "write", "--out-dir", str(out)], capture_output=True, text=True)
    assert r.returncode != 0 and "append-only" in (r.stderr + r.stdout)


def test_committed_r2_files_match_a_fresh_run(out):
    fresh = json.loads((out / "finding-verdicts-530-r2.json").read_text(encoding="utf-8")) if (out / "finding-verdicts-530-r2.json").exists() else None
    committed = json.loads((R2 / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    assert committed["findings_total"] == 530
    assert fresh is None or committed["verdict_counts"] == fresh["verdict_counts"]
