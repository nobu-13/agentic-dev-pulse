"""Boundaries of the simplified architecture (Option B): retired mechanisms are not part of the production path."""
import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "adp"
RETIRED_MODULES = {"verification_receipt", "anchor_approval", "evidence_integrity"}
LEGACY_ONLY = {"revision_contract", "candidate_lineage", "legacy_verification"}


def _imports(path):
    names = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.ImportFrom):
            names.add((n.module or "").split(".")[-1])
            names.update(a.name for a in n.names)
        elif isinstance(n, ast.Import):
            names.update(a.name.split(".")[-1] for a in n.names)
    return names


def test_retired_modules_do_not_exist_and_are_not_imported():
    for name in RETIRED_MODULES:
        assert not (SRC / (name + ".py")).exists(), name
    for p in SRC.glob("*.py"):
        assert not (_imports(p) & RETIRED_MODULES), p.name


def test_legacy_only_modules_are_not_imported_by_the_production_path():
    for p in SRC.glob("*.py"):
        if p.stem in LEGACY_ONLY:
            continue
        assert not (_imports(p) & LEGACY_ONLY), p.name


def test_the_cli_has_no_receipt_command():
    text = (SRC / "cli.py").read_text(encoding="utf-8")
    assert "run-receipt-check" not in text and "verification_receipt" not in text
    assert 'add_parser("run-targets-verify"' in text  # input validation and cap 3 stay


def test_ci_does_not_require_the_ledger_or_the_trust_anchor():
    wf = (ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    for word in ("evidence_integrity", "evidence-integrity", "anchor_approval", "live-anchor", "pull-requests: read"):
        assert word not in wf, word


@pytest.mark.parametrize("rel", ["docs/ops/scheduled-tasks/aidlc.json", "docs/ops/scheduled-tasks/kiro.json", "schemas/agentic-analysis.schema.json"])
def test_definition_and_schema_json_parse(rel):
    assert isinstance(json.loads((ROOT / rel).read_text(encoding="utf-8")), dict)


def test_the_run_prompt_and_instructions_are_readable_text():
    for rel in ("docs/ops/scheduled-tasks/run-prompt.md", "docs/ops/agentic-analysis-instructions.md"):
        assert (ROOT / rel).read_text(encoding="utf-8").strip()
