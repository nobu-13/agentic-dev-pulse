"""Technical evidence audit (WP3 to WP7): the AI-DLC candidate revision, its hashes, and the guarantees around it.

Offline and deterministic. No network. Checks that the candidate validates, that its hashes match the files, that nothing is
approved or published, and that past Evidence is byte-identical to the baseline commit. The fact check itself was done by an AI
agent and is not human verification; these tests do not check that the claims are true.
"""
import hashlib
import json
import os
import subprocess
import warnings
from pathlib import Path

import pytest

from adp import analysis as AN
from adp import evidence_guard
from adp import pinning as PIN
from adp import publish_check as PC
from adp import quality as Q
from adp import record as Rec
from adp import urlcheck as U
from adp.registry import Registry
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EV = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit"
CAND = EV / "aidlc-candidate"
BASE = ROOT / "docs" / "evidence" / "phase-1" / "final-refinement" / "aidlc-final"
BASELINE_COMMIT = "1b6337484964e30044b762930d2f59ea1ee5e51b"
MANIFEST_COMMIT = "6ea297476d3b7aad5c40212da124b3d25450ed58"
EV_R2 = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit-r2"
VERSIONS = ("11.5", "11.4")
PHASE1_PREFIXES = ("docs/evidence/phase-1/technical-evidence-audit", "docs/evidence/phase-1/dual-agent/", "docs/evidence/phase-1/dual-agent-optimization/", "docs/evidence/phase-1/backfill-readiness/", "docs/evidence/phase-1/backfill-closure/", "docs/evidence/phase-1/source-eligibility-final/", "docs/evidence/phase-1/source-registry-activation/", "docs/evidence/phase-1/reproducible-recovery/", "docs/evidence/phase-1/independent-content-review/", "docs/evidence/phase-1/integrated-content-improvement/", "docs/evidence/phase-1/final-publication-readiness/", "docs/evidence/phase-1/approved-content-registration/")
CLASSES = {"SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED", "INFERENCE", "UNKNOWN"}


def _uid(v):
    return "aidlc-release-v2.%s" % v


def _load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _cand(v):
    return _load(CAND / "candidate-site-data" / "updates" / (_uid(v) + ".json"))


def _base(v):
    return _load(BASE / "site-data" / "updates" / (_uid(v) + ".json"))


@pytest.mark.parametrize("v", VERSIONS)
def test_candidate_record_validates_and_urls_are_https(v):
    rec = _cand(v)["record"]
    assert Rec.validate_record(rec) == []
    assert U.external_url_problems(rec) == []
    an = rec["source_metadata"]["analysis"]
    assert an["output_sha256"] == AN.analysis_digest(rec)  # same digest rule the Quality Gate recomputes
    assert Q.pin_problems(rec) == []
    assert Q.unknown_record_problems(rec) == []
    assert Q.aws_record_problems(rec) == []
    assert Q.coverage_record_problems(rec) == []
    for c in rec["claims"]:
        assert c["text"]["en"].strip() and c["text"]["ja"].strip()
        assert all(r in {e["ref_id"] for e in rec["evidence_references"]} for r in c.get("evidence_refs", []))


def test_hashes_match_files_and_records():
    h = _load(EV / "candidate-hashes.json")
    assert h["status"] == "CANDIDATE_NOT_PUBLISHED" and h["human_review"] == "NOT_DONE"
    assert {r["update_id"] for r in h["records"]} == {_uid(v) for v in VERSIONS}
    for r in h["records"]:
        p = CAND.parent / r["file"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == r["file_sha256"]
        rec = _load(p)["record"]
        assert PC.review_digest(rec) == r["record_sha256"]
        assert PC.review_digest(_base(r["update_id"].replace("aidlc-release-v2.", ""))["record"]) == r["base_record_sha256"]
        assert r["record_sha256"] != r["base_record_sha256"]  # the candidate really is a revision
    idx = CAND / "candidate-site-data" / "index.json"
    assert hashlib.sha256(idx.read_bytes()).hexdigest() == h["index_file_sha256"]


def test_nothing_is_approved_or_published():
    for p in CAND.rglob("*"):
        if p.is_file():
            assert "HUMAN_APPROVED" not in p.read_text(encoding="utf-8"), p
    for v in VERSIONS:
        d = _cand(v)
        assert d["record"]["review_status"] == "REVIEW_REQUIRED"
        assert "human_review" not in d and d["labels"]["preview_not_published"] is True and d["labels"]["candidate_not_published"] is True
    assert not (ROOT / "data" / "site-data").exists() or registered_approval_only()
    probe = _load(EV / "publication-gate-probe.json")
    assert probe["refused"] is True and "NO_HUMAN_REVIEW" in probe["codes"]
    assert not probe["https_error"] and not probe["schema_error"]


def test_publication_gate_refuses_the_candidate_by_design(tmp_path):
    site = tmp_path / "site-data"
    (site / "updates").mkdir(parents=True)
    items = []
    for v in VERSIONS:
        d = _cand(v)
        (site / "updates" / (_uid(v) + ".json")).write_text(json.dumps(d), encoding="utf-8")
        items.append({"update_id": d["record"]["update_id"], "review_status": "REVIEW_REQUIRED", "data_origin": "REAL"})
    (site / "index.json").write_text(json.dumps({"schema_version": "adp-site-data/v1", "published": False, "preview_not_published": True,
                                                 "data_origin": "REAL", "items": items}), encoding="utf-8")
    codes = {c for c, _ in PC.check_published(str(tmp_path), Registry.load(), allow_any_dir=True)}
    assert {"NO_HUMAN_REVIEW", "REVIEW_STATUS", "PREVIEW"} <= codes
    assert not codes & {"EXTERNAL_URL_NOT_HTTPS", "RECORD_SCHEMA"}


@pytest.mark.parametrize("v", VERSIONS)
def test_every_claim_has_one_of_the_six_classes_with_evidence_state(v):
    audit = _load(EV / "claim-audit.json")["claims"][v]
    base_ids = [c["claim_id"] for c in _base(v)["record"]["claims"]]
    assert [r["claim_id"] for r in audit] == base_ids
    for r in audit:
        assert r["classification"] in CLASSES
        assert r["evidence_state"]
        if r["kind"] == "FACT":
            assert r["evidence_refs"] and r["behavior_execution"] == "NOT_EXECUTED" and r["verification_depth"] in ("AI_READ", "AI_TOKEN_CHECK")
        if r["kind"] == "UNKNOWN":
            assert r["classification"] == "UNKNOWN"
        if r["kind"] == "INFERENCE":
            assert r["classification"] == "INFERENCE"


def test_corrections_only_touch_the_listed_claims():
    diff = _load(CAND / "before-after-diff.json")
    assert diff["original_unchanged"] is True
    for v in VERSIONS:
        listed = {c["claim_id"] for c in diff["changes"][v]}
        base = {c["claim_id"]: c for c in _base(v)["record"]["claims"]}
        cand = {c["claim_id"]: c for c in _cand(v)["record"]["claims"]}
        removed = set(base) - set(cand)
        assert removed <= listed and set(cand) <= set(base)
        changed = {k for k in cand if cand[k] != base[k]}
        assert changed <= listed
        assert _cand(v)["record"]["summary"] == _base(v)["record"]["summary"]
        assert _cand(v)["record"]["evidence_references"] == _base(v)["record"]["evidence_references"]


def test_weak_aws_inference_is_removed_and_quick_summary_follows():
    cand = _cand("11.5")["record"]
    assert "aws-developer-impact-2" not in {c["claim_id"] for c in cand["claims"]}
    for q in cand["source_metadata"]["analysis"]["quick_summary"]:
        assert "aws-developer-impact-2" not in q["claim_ids"]
    assert any(q["claim_ids"] == ["aws-developer-impact-1"] and q["kind"] == "UNKNOWN" for q in cand["source_metadata"]["analysis"]["quick_summary"])


def test_unmeasured_metrics_are_not_measured():
    m = _load(EV / "quality-metrics.json")
    assert m["generalization"].startswith("NONE")
    by = {x["id"]: x for x in m["metrics"]}
    assert set(by) == set(range(1, 8))
    for i in (1, 2, 4, 5, 6, 7):
        assert by[i]["status"] == "NOT_MEASURED" and by[i]["value"] is None and by[i]["reason_code"]
    assert by[3]["status"] == "MEASURED" and by[3]["denominator"] > 0
    assert by[2]["ai_cross_check_indicative"]["not_a_substitute"] is True


def test_every_reference_of_the_original_records_was_audited_and_matches():
    audit = _load(EV / "evidence-audit.json")
    assert audit["human_verification"] == "NOT_DONE" and audit["ai_cross_check_only"] is True
    for v in VERSIONS:
        refs = {r["ref_id"] for r in _base(v)["record"]["evidence_references"]}
        rows = audit["references"][v]
        assert {r["ref_id"] for r in rows} == refs
        for r in rows:
            assert r["verification"] == "MATCH" and r["permalink_https"] and r["source_permitted_and_eligible"]
            assert r["source_id"] in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta")
            if r["quote_chars"] is not None:
                assert r["quote_within_limit"] is True


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, text=True)


def _tree_blobs(commit):
    listing = _git("ls-tree", "-r", commit, "--", "docs/evidence")
    assert listing.returncode == 0 and listing.stdout.strip()
    out = {}
    for line in listing.stdout.splitlines():
        meta, path = line.split("\t", 1)
        out[path] = meta.split()[2]
    return out


def test_past_evidence_is_byte_identical_to_the_baseline_commit():
    """Past Evidence (everything under docs/evidence at the baseline commit) must not change.

    This used to skip silently in a shallow clone, which is exactly what CI checks out. It now compares the working tree with a manifest of
    blob SHAs that is committed with the audit (past-evidence-manifest.json), so it never skips. When git history is available the manifest
    is also compared with `git ls-tree`, so the manifest itself cannot drift without being noticed. If the history is missing, the manifest
    check still runs and a warning says that the cross-check did not.
    """
    manifest = _load(EV_R2 / "past-evidence-manifest.json")
    assert manifest["baseline_commit"] == MANIFEST_COMMIT and manifest["file_count"] == len(manifest["files"]) > 150
    for path, blob in manifest["files"].items():
        f = ROOT / path
        assert f.is_file(), "past evidence file missing: %s" % path
        assert PIN.git_blob_sha(f.read_bytes()) == blob, "past evidence changed: %s" % path
    # new files under docs/evidence are allowed only in the technical-evidence-audit directories
    for f in (ROOT / "docs" / "evidence").rglob("*"):
        rel = f.relative_to(ROOT).as_posix()
        if f.is_file() and rel not in manifest["files"] and "__pycache__" not in rel:
            if rel.startswith("docs/evidence/phase-2/"):
                continue  # governed by evidence_guard (ledger rules), checked once below
            if rel.startswith("docs/evidence/phase-1.1/") or rel in evidence_guard.P11_LEDGER_FILES:
                continue  # governed by evidence_guard (append-only against the merge base), checked once below
            assert rel.startswith(PHASE1_PREFIXES), "unexpected new file under docs/evidence: %s" % rel
    guard = evidence_guard.check_evidence(ROOT, manifest["files"], PHASE1_PREFIXES)
    assert guard.violations == [], "evidence guard violations: %s" % guard.violations
    for w in guard.warnings:
        warnings.warn(w)
    for commit in (MANIFEST_COMMIT, BASELINE_COMMIT):
        if _git("cat-file", "-e", commit + "^{commit}").returncode != 0:
            warnings.warn("git history for %s is not available in this clone: the manifest check ran, the git cross-check did not" % commit[:7])
            continue
        blobs = _tree_blobs(commit)
        if commit == MANIFEST_COMMIT:
            assert blobs == manifest["files"], "the manifest differs from git ls-tree at the baseline commit"
        for path, blob in blobs.items():
            f = ROOT / path
            assert f.is_file(), "past evidence file missing: %s" % path
            assert PIN.git_blob_sha(f.read_bytes()) == blob, "past evidence changed: %s" % path
    new = _git("status", "--porcelain", "--", "docs/evidence")
    for line in new.stdout.splitlines():
        if line[3:].startswith("docs/evidence/phase-2/"):
            continue  # the guard's porcelain rule governs phase-2 paths
        if line[3:].startswith("docs/evidence/phase-1.1/"):
            continue  # the guard's porcelain rule governs phase-1.1 paths (additions only)
        assert "technical-evidence-audit" in line or "docs/evidence/phase-1/dual-agent/" in line or "docs/evidence/phase-1/dual-agent-optimization/" in line, "unexpected change under docs/evidence: %s" % line


_P11_ADDITIONS = ("A ", "AM", " A", "??")


def _phase11_uncommitted_changes(root):
    """Uncommitted modification, deletion, rename or type change of an existing Phase 1.1 evidence file or ledger file in the working tree of root.

    The guard's porcelain rule lets the append-only ledger files change (they grow), and the past-evidence test above skips Phase 1.1 status lines.
    This closes the gap at test time: only additions (new or untracked files) may be uncommitted there. Static, nothing is verified at runtime."""
    raw = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "-z", "--untracked-files=all", "--", "docs/evidence"],
                         capture_output=True, check=True).stdout
    out = []
    for xy, path, orig in evidence_guard.parse_porcelain_z(raw):
        if any(p is not None and (p.startswith(evidence_guard.PHASE11_ROOT) or p in evidence_guard.P11_LEDGER_FILES) for p in (path, orig)):
            if xy not in _P11_ADDITIONS:
                out.append("%s %s" % (xy, path))
    return out


def test_no_uncommitted_change_to_existing_phase11_evidence_or_ledgers():
    assert _phase11_uncommitted_changes(ROOT) == []


def test_uncommitted_phase11_change_detection_sees_modify_delete_and_rename(tmp_path):
    def run(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid"] + list(a), check=True, capture_output=True)

    ev, led = "docs/evidence/phase-1.1/a/f.json", evidence_guard.P11_LEDGER_FILES[0]
    for rel in (ev, led, "docs/evidence/phase-1.1/a/g.json"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("{}\n", encoding="utf-8")
    run("init", "-q")
    run("add", ".")
    run("commit", "-q", "-m", "base")
    assert _phase11_uncommitted_changes(tmp_path) == []
    (tmp_path / "docs/evidence/phase-1.1/a/new.json").write_text("{}\n", encoding="utf-8")  # an addition stays allowed
    assert _phase11_uncommitted_changes(tmp_path) == []
    (tmp_path / ev).write_text('{"x": 1}\n', encoding="utf-8")
    (tmp_path / led).write_text('{"x": 1}\n', encoding="utf-8")
    assert sorted(_phase11_uncommitted_changes(tmp_path)) == sorted([" M " + ev, " M " + led]), _phase11_uncommitted_changes(tmp_path)
    run("checkout", "--", ".")
    (tmp_path / "docs/evidence/phase-1.1/a/g.json").unlink()
    assert _phase11_uncommitted_changes(tmp_path) == [" D docs/evidence/phase-1.1/a/g.json"]
    run("checkout", "--", ".")
    run("mv", ev, "docs/evidence/phase-1.1/a/h.json")
    assert len(_phase11_uncommitted_changes(tmp_path)) == 1 and _phase11_uncommitted_changes(tmp_path)[0].startswith("R")


def test_audit_documents_exist_and_state_the_limits():
    d = ROOT / "docs" / "design" / "phase-1" / "technical-evidence-audit"
    text = (d / "wp7-release-candidate.md").read_text(encoding="utf-8")
    for needle in ("not published data", "HUMAN_APPROVED", "Kiro official site", "two-package MVP", "Human review procedure"):
        assert needle in text or needle.lower() in text.lower(), needle
    for name in ("wp3-aidlc-fact-check.md", "wp4-evidence-quality.md", "wp5-ja-en-consistency.md", "wp6-quality-metrics.md"):
        assert (d / name).is_file()
    assert "NOT human verification" in (d / "wp3-aidlc-fact-check.md").read_text(encoding="utf-8")
    assert "No generalisation" in (d / "wp6-quality-metrics.md").read_text(encoding="utf-8") or "No generalisation".lower() in (d / "wp6-quality-metrics.md").read_text(encoding="utf-8").lower()
