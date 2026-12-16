"""WP6: the script audit covers every script, and Phase 2 code does not write frozen evidence."""
import json
import re
import subprocess
from pathlib import Path

from adp.evidence_guard import FROZEN_ROOTS

REPO = Path(__file__).resolve().parents[2]
DOC = REPO / "docs/design/phase-2/wp6/script-audit.md"
DOC_R2 = REPO / "docs/design/phase-2/wp6/script-audit-r2.md"


def classes():
    m = re.search(r"```json\n(.*?)\n```", DOC_R2.read_text(encoding="utf-8"), re.S)
    return json.loads(m.group(1))


def counts():
    blocks = re.findall(r"```json\n(.*?)\n```", DOC_R2.read_text(encoding="utf-8"), re.S)
    return json.loads(blocks[1])["counts"]


def test_every_script_is_classified_exactly_once():
    c = classes()
    listed = [n for v in c.values() for n in v]
    actual = sorted(p.stem for p in (REPO / "scripts").glob("*.py"))
    assert sorted(listed) == actual and len(set(listed)) == len(listed)
    # the number of scripts is not pinned (main and later work add scripts); the audit must state exactly the number that exists
    assert counts()["scripts"] == len(actual) == len(listed)


def test_unwritten_class_has_no_write_constructs():
    pat = re.compile(r"write_text|write_bytes|open\([^)]*[\"'][wa]b?[\"']|json\.dump\(|shutil\.(copy|move)|\.write\(")
    for n in classes()["N_no_write"]:
        assert not pat.search((REPO / "scripts" / (n + ".py")).read_text(encoding="utf-8"))


def test_script_audit_names_frozen_roots_and_defers_changes():
    t = DOC.read_text(encoding="utf-8")
    assert "Changed: nothing under `scripts/`." in t and "\u2014" not in t
    assert all(r.rstrip("/") in t for r in FROZEN_ROOTS)


def test_scripts_dir_unchanged_by_wp6():
    out = subprocess.run(["git", "diff", "--name-only", "HEAD", "--", "scripts"], cwd=REPO, capture_output=True, text=True).stdout
    assert out.strip() == ""


def test_kiro_runbook_exists_and_has_no_em_dash():
    t = (REPO / "docs/ops/kiro-operations-runbook.md").read_text(encoding="utf-8")
    assert "\u2014" not in t and "NOT_REGISTERED" in t and "403" in t and "429" in t
    for p in ("docs/design/phase-2/wp6/design.md", "docs/design/phase-2/wp6/implementation-plan.md"):
        assert "\u2014" not in (REPO / p).read_text(encoding="utf-8")
