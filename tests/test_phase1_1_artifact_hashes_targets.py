"""phase1_1_artifact_hashes.py `write` keeps registered Evidence and regenerated output apart (CI push failure of f6ce96a, r5)."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "phase1_1_artifact_hashes.py"
REGISTERED = "docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json"
R4 = "docs/evidence/phase-1.1/content-quality-hardening-r4/artifact-hashes-r4.json"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=REPO, capture_output=True, text=True)


def digest(rel):
    return hashlib.sha256((REPO / rel).read_bytes()).hexdigest()


def test_write_without_out_is_refused_and_registered_file_is_untouched():
    before = digest(REGISTERED)
    p = run("write")
    assert p.returncode != 0 and "needs --out" in p.stderr
    assert digest(REGISTERED) == before


def test_write_to_registered_or_tracked_paths_is_refused_even_with_identical_bytes():
    for rel in (REGISTERED, R4):
        before = digest(rel)
        p = run("write", "--out", rel)
        assert p.returncode != 0 and "registered Evidence" in p.stderr, (rel, p.stderr)
        assert digest(rel) == before


def test_write_inside_repo_outside_phase11_evidence_is_refused(tmp_path):
    p = run("write", "--out", "site/artifact-hashes-tmp.json")
    assert p.returncode != 0 and "outside docs/evidence/phase-1.1/" in p.stderr
    assert not (REPO / "site" / "artifact-hashes-tmp.json").exists()


def test_write_to_temporary_file_outside_repo_and_check_it(tmp_path):
    out = tmp_path / "hashes.json"
    p = run("write", "--out", str(out))
    assert p.returncode == 0, p.stderr
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["file_count"] == len(doc["files"]) > 0
    assert REGISTERED in doc["files"]  # a regenerated index hashes the registered file, it never replaces it
    assert not any(k.startswith(str(tmp_path)) for k in doc["files"])


def test_default_check_still_targets_current_index():
    p = run("check")
    assert p.returncode == 0, p.stdout + p.stderr
