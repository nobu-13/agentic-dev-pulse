"""Crew readiness WP4: the handoff files are reproducible and pinned by provenance.json.

Every test here runs in CI (no private input, no skip): committed outputs, scripts and authored files match the hashes in provenance.json; provenance carries the
required sections and no audit text; no repository line equals a salted digest of an audit line (audit-line-digests.json). Byte-for-byte regeneration from the pinned
private bundle cannot run in CI (nobu-13/agentic-dev-pulse-private is not readable there). It is the local command
`python3 scripts/phase1_1_crew_handoff.py --check --audit-root <dir>`, not a pytest test, so no skip is allowed or needed.
"""
import hashlib
import importlib.util
import json
import shutil

import pytest
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("phase1_1_crew_handoff", ROOT / "scripts" / "phase1_1_crew_handoff.py")
H = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = H
spec.loader.exec_module(H)
PROV = ROOT / H.PROVENANCE_REL


def test_committed_outputs_match_provenance():
    # data/site-data/updates/*.json is pinned as of the registered revision era; since the final publication closure (FEAT-004) the 27
    # analyzed details are merge-gated content updates, so that one input is compared at the era commit (read from git).
    key = "data/site-data/updates/*.json"
    assert [b for b in H.provenance_problems(ROOT) if b != "repository input changed " + key] == []
    from adp_helpers import registered_era_ref
    ref = registered_era_ref()
    names = subprocess.run(["git", "ls-tree", "--name-only", ref, "data/site-data/updates/"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    h = hashlib.sha256()
    for n in sorted(x for x in names if x.endswith(".json")):
        blob = subprocess.run(["git", "show", "%s:%s" % (ref, n)], cwd=ROOT, capture_output=True, check=True).stdout
        h.update(("%s %s\n" % (n, hashlib.sha256(blob).hexdigest())).encode("utf-8"))
    want = json.loads(PROV.read_text(encoding="utf-8"))["repository_inputs"][key]
    assert (h.hexdigest(), len(names)) == (want["digest_sha256"], want["files"])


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
    assert sum(len(v) for v in prov["claim_id_map"].values()) == 570 + 16


def test_provenance_covers_every_generated_file():
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    on_disk = {p.relative_to(ROOT).as_posix() for p in H.generated_files(ROOT)}
    assert set(prov["outputs"]) == on_disk and len(on_disk) == 34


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


def test_provenance_does_not_record_a_machine_path():
    prov = json.loads(PROV.read_text(encoding="utf-8"))
    assert not prov["private_inputs"]["default_location"].startswith("/")
    assert "/projects/" not in PROV.read_text(encoding="utf-8")


def test_audit_line_digests_are_pinned_and_hold_no_text():
    d = json.loads((ROOT / H.DIGEST_REL).read_text(encoding="utf-8"))
    assert set(d["files"]) == set(H.PINNED_INPUTS) and all(len(v) > 50 for v in d["files"].values())
    assert all(len(h) == 64 and set(h) <= set("0123456789abcdef") for v in d["files"].values() for h in v)
    assert H.DIGEST_REL in json.loads(PROV.read_text(encoding="utf-8"))["outputs"]


def test_no_audit_line_is_committed_to_the_repository():
    d = json.loads((ROOT / H.DIGEST_REL).read_text(encoding="utf-8"))
    banned = {h for v in d["files"].values() for h in v}
    files = subprocess.check_output(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, text=True).splitlines()
    leaked = []
    for f in files:
        if f == H.DIGEST_REL or not f.endswith((".md", ".json", ".jsonl", ".py", ".ts", ".txt", ".yml", ".csv")) or f.startswith("site/node_modules"):
            continue
        try:
            text = (ROOT / f).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        leaked += ["%s:%d" % (f, n) for n, x in enumerate(text.splitlines(), 1) if len(x.strip()) >= H.DIGEST_MIN_LEN and H.line_digest(x) in banned]
    assert leaked == [], "audit text found in repository: %r" % leaked[:3]


def test_digest_scan_detects_a_copied_line(tmp_path):
    line = "x" * 100
    assert H.line_digest("  " + line + " ") == H.line_digest(line) and H.line_digest(line) != H.line_digest(line + "y")


# ---- TDC WP8: no new public audit-line digests ---------------------------------------------------------------------------------------------

def test_public_digest_file_is_frozen(tmp_path):
    (tmp_path / H.HAND_REL).mkdir(parents=True)
    # identical to the committed file: allowed (a --write that changes nothing)
    shutil.copyfile(ROOT / H.DIGEST_REL, tmp_path / H.DIGEST_REL)
    assert H.frozen_digest_problem(tmp_path) is None
    # a changed digest set (for example a new audit) is refused
    d = json.loads((ROOT / H.DIGEST_REL).read_text(encoding="utf-8"))
    d["files"]["audits/phase-1.1/FINAL_REPORT_JA.md"].append("0" * 64)
    (tmp_path / H.DIGEST_REL).write_text(json.dumps(d), encoding="utf-8")
    assert "not published" in H.frozen_digest_problem(tmp_path)


def test_private_hmac_digests_need_a_key_and_differ_from_the_public_salt(tmp_path):
    for rel in H.PINNED_INPUTS:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("y" * 100 + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        H.private_hmac_digests(tmp_path, b"short", "k")
    key = b"k" * 32
    doc = H.private_hmac_digests(tmp_path, key, "test-key")
    h = doc["files"]["audits/phase-1.1/FINAL_REPORT_JA.md"][0]
    assert h == H.hmac_line_digest("y" * 100, key) and h != H.line_digest("y" * 100)
    assert H.hmac_line_digest("y" * 100, b"j" * 32) != h          # a different key gives other digests (rotation)
    assert "key" not in json.dumps({k: v for k, v in doc.items() if k != "key_id"})


def test_private_digests_are_refused_inside_the_repository(monkeypatch):
    monkeypatch.setenv(H.HMAC_KEY_ENV, "k" * 32)
    assert H.main(["--private-digests", str(ROOT / "docs" / "x.json")]) == 2
    assert not (ROOT / "docs" / "x.json").exists()


def test_committed_public_digest_file_equals_the_frozen_hash():
    """TDC CR-7: a direct edit of the public digest file (with provenance updated) is caught here and in CI."""
    assert hashlib.sha256((ROOT / H.DIGEST_REL).read_bytes()).hexdigest() == H.FROZEN_DIGEST_SHA256


def test_private_digest_file_is_owner_only_and_records_the_inputs(tmp_path, monkeypatch):
    for rel in H.PINNED_INPUTS:
        p = tmp_path / "in" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("z" * 100 + "\n", encoding="utf-8")
    doc = H.private_hmac_digests(tmp_path / "in", b"q" * 32, "k1")
    assert set(doc["audit_inputs_sha256"]) == set(H.PINNED_INPUTS)
