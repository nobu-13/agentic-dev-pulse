"""Crew readiness WP4: the handoff files are reproducible and pinned by provenance.json.

Always runs (no private input): committed outputs, scripts and authored files match the hashes in provenance.json; provenance carries the required sections and no
audit text. Runs only when the pinned private inputs exist: byte-for-byte regeneration, twice, and a scan that no audit line is in the repository. The private test
skips with a recorded reason when the inputs are absent (CI has no access to nobu-13/agentic-dev-pulse-private); it is listed in conftest.ALLOWED_SKIPS and the skip
is never a pass of the regeneration check. The always-run hash test is the substitute check in that case.
"""
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("phase1_1_crew_handoff", ROOT / "scripts" / "phase1_1_crew_handoff.py")
H = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = H
spec.loader.exec_module(H)
PROV = ROOT / H.PROVENANCE_REL


def _audit_root():
    return H.DEFAULT_AUDIT_ROOT


def _private_ready():
    return not H.check_inputs(_audit_root())


def test_committed_outputs_match_provenance():
    assert H.provenance_problems(ROOT) == []


def test_provenance_has_every_required_section():
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    for key in ("private_inputs", "repository_inputs", "generation_method", "scripts", "outputs", "authored_not_generated", "classification_rationale",
                "finding_id_map", "claim_id_map"):
        assert prov[key], key
    pi = prov["private_inputs"]
    assert pi["commit"] == "970d2a340a4fb559d731a14f3278255ee522acf5" and pi["audit_originals_in_repository"] is False
    assert {f["path"]: f["sha256"] for f in pi["pinned_files"]} == H.PINNED_INPUTS
    assert "scripts/phase1_1_crew_handoff.py" in prov["scripts"]
    assert all(v["found_in_private_inputs"] for v in prov["finding_id_map"].values())
    assert sum(len(v) for v in prov["claim_id_map"].values()) == 545 + 41


def test_provenance_covers_every_generated_file():
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    on_disk = {p.relative_to(ROOT).as_posix() for p in H.generated_files(ROOT)}
    assert set(prov["outputs"]) == on_disk and len(on_disk) == 33


def test_changed_output_is_detected(monkeypatch):
    real = H.sha256_file
    target = ROOT / H.HAND_REL / "claim-work-packages" / "index.json"
    monkeypatch.setattr(H, "sha256_file", lambda p: "0" * 64 if Path(p) == target else real(p))
    assert any("index.json" in m for m in H.provenance_problems(ROOT))


def test_unlisted_generated_file_is_detected(monkeypatch):
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    del prov["outputs"]["docs/handoff/phase-1.1-crew/deterministic-classification.json"]
    real = H.RC.load
    monkeypatch.setattr(H.RC, "load", lambda p: prov if Path(p) == PROV else real(p))
    assert any("not in provenance" in m for m in H.provenance_problems(ROOT))


def test_wrong_private_input_is_refused(tmp_path):
    rel = next(iter(H.PINNED_INPUTS))
    (tmp_path / rel).parent.mkdir(parents=True)
    (tmp_path / rel).write_bytes(b"not the pinned audit")
    problems = H.check_inputs(tmp_path)
    assert any("sha256 mismatch" in p for p in problems) and any("missing" in p for p in problems)


def test_regeneration_from_private_inputs_is_byte_identical():
    if not _private_ready():
        pytest.skip("pinned private audit inputs are not available at %s (nobu-13/agentic-dev-pulse-private @970d2a3); "
                    "alternative check: test_committed_outputs_match_provenance" % _audit_root())
    for _ in range(2):
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "phase1_1_crew_handoff.py"), "--check", "--audit-root", _audit_root()],
                           capture_output=True, text=True, env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin:/usr/local/bin"})
        assert r.returncode == 0 and "byte-identical" in r.stdout, r.stdout + r.stderr


def test_no_audit_line_is_committed_to_the_repository():
    if not _private_ready():
        pytest.skip("pinned private audit inputs are not available at %s; the scan needs the originals" % _audit_root())
    files = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, text=True).splitlines()
    corpus = []
    for f in files:
        if f.endswith((".md", ".json", ".jsonl", ".py", ".ts", ".txt", ".yml", ".csv")) and not f.startswith("site/node_modules"):
            try:
                corpus.append((ROOT / f).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
    big = "\n".join(corpus)
    for rel in H.PINNED_INPUTS:
        lines = [x.strip() for x in (Path(_audit_root()) / rel).read_text(encoding="utf-8").splitlines() if len(x.strip()) >= 80]
        assert lines
        leaked = [x[:60] for x in lines if x in big]
        assert leaked == [], "audit text found in repository: %r" % leaked[:3]
