"""Operational-readiness evidence (WP2): the fact-checked AI-DLC analysis. Static checks of committed files, no network."""
import json
import re
from pathlib import Path

import pytest

from adp import agentic as AG
from adp import publish_check as PC
from adp.util import read_json

ROOT = Path(__file__).resolve().parents[2]
OR = ROOT / "docs" / "evidence" / "phase-1" / "operational-readiness" / "aidlc-final"
IDS = ("aidlc-release-v2.11.5", "aidlc-release-v2.11.4")
PINS = {"aidlc-release-v2.11.5": "30d674ed196c7051222130ce344bf513c82eff2b", "aidlc-release-v2.11.4": "61fdb122428d86b56b7e8d598787095f2c97d3e1"}


@pytest.mark.parametrize("uid", IDS)
def test_outputs_obey_quote_policy_and_are_grounded(uid):
    o = read_json(str(OR / "analysis-output" / (uid + ".json")))
    quotes = {e["ref_id"]: e["quote"] for e in o["evidence"]}
    assert sum(map(len, quotes.values())) <= AG.RECORD_QUOTE_BUDGET and max(map(len, quotes.values())) <= 200
    assert len(set(quotes.values())) == len(quotes)
    cited = {r for items in o["fields"].values() for it in items for r in (it.get("evidence_refs") or [])}
    assert set(quotes) == cited
    man = {i["update_id"]: i for i in read_json(str(OR / "input-manifest.json"))["items"]}[uid]
    assert o["input_sha256"] == man["input_sha256"] and man["unanalyzed_ranges"] == []
    assert o["model"]["name"] == "UNKNOWN" and o["model"]["produced_by"] == "kiro-agent"
    for items in o["fields"].values():
        for it in items:
            assert it["text"]["ja"].strip() and it["text"]["en"].strip() and it["text"]["ja"] != it["text"]["en"]
            assert not (it["kind"] == "FACT" and not it["evidence_refs"]) and not (it["kind"] == "INFERENCE" and not it["basis"].strip())
            assert not AG._claims_verification(it["text"]["en"]) and not AG._claims_verification(it["text"]["ja"])
    assert not any(i["classification"] == "DIRECT_IMPACT" for i in o["fields"]["aws_developer_impact"])


def test_upstream_pins_are_commit_shas_and_recorded_with_blobs():
    m = read_json(str(OR / "input-manifest.json"))
    for uid, sha in PINS.items():
        it = {i["update_id"]: i for i in m["items"]}[uid]
        assert it["tag_commit_sha"] == sha and re.fullmatch(r"[0-9a-f]{40}", sha)
    assert m["pins"]["v2.11.5"]["commit_sha"] == PINS["aidlc-release-v2.11.5"] and m["pins"]["v2.11.4"]["commit_sha"] == PINS["aidlc-release-v2.11.4"]
    assert m["pins"]["v2.11.4_section_identical_in_both_files"] is True
    t = (OR / "review-table.md").read_text(encoding="utf-8")
    for sha in PINS.values():
        assert sha in t


def test_review_table_is_bilingual_lists_corrections_and_records_no_approval():
    t = (OR / "review-table.md").read_text(encoding="utf-8")
    assert "No human approval is recorded" in t and "人間による承認は記録されていません" in t and "APPROVED" not in t
    assert "neither an independent verification nor a human approval" in t
    n = sum(sum(len(v) for v in read_json(str(OR / "analysis-output" / (u + ".json")))["fields"].values()) for u in IDS)
    assert t.count("☐ OK") == n
    for kind in ("CORRECTED", "ADDED", "REMOVED"):
        assert kind in t
    for uid in IDS:
        assert "(%s) / " % uid in t


def test_corrected_claims_keep_their_upstream_conditions():
    """Regression for the corrections: each claim keeps the condition that the upstream line states."""
    a5 = json.dumps(read_json(str(OR / "analysis-output" / "aidlc-release-v2.11.5.json")), ensure_ascii=False)
    a4 = json.dumps(read_json(str(OR / "analysis-output" / "aidlc-release-v2.11.4.json")), ensure_ascii=False)
    assert "Claude Code or Codex CLI project" in a5 and "aidlc engine plugin sync" in a5
    assert "On a native install" in a5
    assert "plugin author" in a5.lower() or "author of an AI-DLC plugin" in a5
    assert "the exit code are unchanged" in a5
    assert "Environment Provisioning applies what you approved" in a4
    assert "While a team project's file has Way of Working words but no `Integration branch` line" in a4
    assert "must check the harness name" not in a4 and "should check whether the script passes" in a4
    assert "--allow-tool='shell(.aidlc/bin/aidlc-engine)'" in a4


def test_site_data_preview_is_not_publishable_and_labelled():
    idx = read_json(str(OR / "site-data" / "index.json"))
    assert idx["published"] is False and idx["preview_not_published"] is True and idx["local_dry_run"] is True
    assert {i["update_id"] for i in idx["items"]} == set(IDS)
    errs = {c for c, _ in PC.check_published(str(OR.parent), allow_any_dir=True)}
    assert errs  # under docs/evidence: never publishable
