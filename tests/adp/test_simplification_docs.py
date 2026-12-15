"""Stage 2 documents exist, carry no em dash, and the migration doc holds the exact current prompt. The scheduled prompt and definitions
have no receipt, ledger or anchor dependency and keep cap 3 and the no-merge rules."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "ops" / "simplification"
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"
NAMES = ["SCHEDULED_TASK_MIGRATION.md", "AUTOMATED_DEPLOYMENT_RUNBOOK.md", "OPERATIONS_AND_RECOVERY_RUNBOOK.md", "HUMAN_ACTIVATION_CHECKLIST.md"]


@pytest.mark.parametrize("name", NAMES)
def test_doc_exists_without_em_dash(name):
    t = (DOCS / name).read_text(encoding="utf-8")
    assert t.strip() and "\u2014" not in t


def test_migration_doc_holds_the_current_prompt_verbatim():
    prompt = (SCHED / "run-prompt.md").read_text(encoding="utf-8").rstrip("\n")
    assert prompt in (DOCS / "SCHEDULED_TASK_MIGRATION.md").read_text(encoding="utf-8")


def test_runbook_cases_and_limits_are_documented():
    ops = (DOCS / "OPERATIONS_AND_RECOVERY_RUNBOOK.md").read_text(encoding="utf-8").lower()
    for case in ("scheduled task did not run", "generation failure", "quality gate failure", "pr creation failure", "ci failure",
                 "deploy failure", "wrong article published", "duplicate article", "source fetch failure", "git revert"):
        assert case in ops, case
    dep = (DOCS / "AUTOMATED_DEPLOYMENT_RUNBOOK.md").read_text(encoding="utf-8")
    assert "previously published site untouched" in dep and "Same-identity limit" in dep and "NOT_MEASURED" in dep
    chk = (DOCS / "HUMAN_ACTIVATION_CHECKLIST.md").read_text(encoding="utf-8")
    for word in ("ADP_AUTO_DEPLOY", "ADP_PAGES_DEPLOY_ENABLED", "build", "PUBLIC_GA_MEASUREMENT_ID", "github-pages"):
        assert word in chk, word


def _texts():
    d = {k: json.loads((SCHED / (k + ".json")).read_text(encoding="utf-8")) for k in ("aidlc", "kiro")}
    return {"run-prompt.md": (SCHED / "run-prompt.md").read_text(encoding="utf-8"),
            **{k + ".json": json.dumps(v, ensure_ascii=False) for k, v in d.items()}}, d


def test_scheduled_prompt_and_definitions_have_no_retired_dependency():
    texts, _ = _texts()
    for name, t in texts.items():
        assert not re.search(r"receipt|ledger|trust.anchor|anchor_approval|evidence_integrity|run-receipt", t, re.I), name


def test_scheduled_prompt_keeps_cap_and_no_merge_rules():
    texts, defs = _texts()
    p = texts["run-prompt.md"]
    assert "never approve or merge a Pull Request" in p and "Never set HUMAN_APPROVED" in p
    assert "never merge, approve, enable auto-merge" in p
    assert "--scheduled-definition" in p and "cap of 3" in p
    for name, d in defs.items():
        assert d["enabled"] is False and d["status"] == "NOT_REGISTERED"
        assert d["session"]["session_cap"] == 3
        assert "never merge, approve, enable auto-merge" in json.dumps(d, ensure_ascii=False)
