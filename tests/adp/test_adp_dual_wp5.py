"""WP5 dual-agent run: the committed metrics.json must be reproducible from the committed run artifacts.

Offline and deterministic. This checks counts only. It does not check that any claim is true and it is not human fact checking."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WP5 = ROOT / "docs" / "evidence" / "phase-1" / "dual-agent" / "wp5"
R2 = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit-r2" / "aidlc-candidate-r2" / "analysis-output"


def test_metrics_reproduce_from_committed_artifacts(tmp_path):
    out = tmp_path / "m.json"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "dual_wp5_metrics.py"), "--work", str(WP5), "--r2", str(R2), "--out", str(out)], check=True)
    got = json.loads(out.read_text(encoding="utf-8"))
    want = json.loads((WP5 / "metrics.json").read_text(encoding="utf-8"))
    want.pop("timing", None)
    assert got == want


def test_metrics_headline_values_and_labels():
    m = json.loads((WP5 / "metrics.json").read_text(encoding="utf-8"))
    assert m["kiro_credits"] == "NOT_MEASURED" and m["labels"]["human_fact_check"] == "NOT_DONE"
    v5, v4 = m["versions"]["aidlc-release-v2.11.5"], m["versions"]["aidlc-release-v2.11.4"]
    assert (v5["fact_counts"]["A"], v5["fact_counts"]["B"]) == (47, 43)
    assert (v4["fact_counts"]["A"], v4["fact_counts"]["B"]) == (50, 46)
    assert v5["integration"]["unsupported"] == 1 and v4["integration"]["unsupported"] == 0
    assert v5["integration"]["contradictions"] == 0 and v4["integration"]["contradictions"] == 0


def test_report_exists_and_states_limits():
    t = (ROOT / "docs" / "design" / "phase-1" / "dual-agent" / "wp5-comparison.md").read_text(encoding="utf-8")
    for needle in ("NOT_MEASURED", "REPORTED", "INFERENCE", "not human fact check", "HUMAN_APPROVED"):
        assert needle.lower() in t.lower(), needle
    assert "\u2014" not in t
