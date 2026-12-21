"""Publication contract v2 (APPROVED) and the approved content registration of the 34 candidates.

Every mutation runs on a copy of data/ in a temp directory; the repository data/ is never written by these tests.
"""
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

import pytest

from adp import deployment_record as DR
from adp import metadata_only as MO
from adp import publish_check as PC
from adp.util import REPO_ROOT, write_json
from adp_helpers import registered_era_data

ROOT = str(REPO_ROOT)
EVD = os.path.join(ROOT, "docs/evidence/phase-1/approved-content-registration")
DATA = os.path.join(ROOT, "data")


def _load_script(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


GV = _load_script("approved_content_gate_verify")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def tree(tmp_path):
    # the registration evidence describes the registered revision era (adp_helpers.registered_era_data)
    return GV.Tree(registered_era_data(tmp_path))


@pytest.fixture(scope="module")
def era(tmp_path_factory):
    return registered_era_data(tmp_path_factory.mktemp("era"))


def codes(t):
    return GV.codes(t.root)


# 1. a valid approved record set passes
def test_registered_data_passes_publish_check(era):
    assert PC.check_published(era, allow_any_dir=True) == []
    assert PC.check_published(DATA, merge_context="main") == []
    idx = rj(os.path.join(DATA, "site-data/index.json"))
    assert len([i for i in idx["items"] if i.get("package") == "aidlc"]) == 34
    assert {i["review_status"] for i in idx["items"]} == {"APPROVED"}


def test_cli_publish_check_passes_on_the_repository():
    p = subprocess.run([sys.executable, "-m", "adp.cli", "publish-check", "--merge-context", "main"], cwd=ROOT, capture_output=True, text=True,
                       env=dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src")))
    assert p.returncode == 0 and "PASSED" in p.stdout


# 2 to 7 and the other refusals: each case must yield its expected code
@pytest.mark.parametrize("name,fn,want", GV.CASES, ids=[c[0] for c in GV.CASES])
def test_negative_case_is_refused(tree, name, fn, want):
    fn(tree)
    assert want in codes(tree)


def test_approved_requires_the_approval_target_digest(tree):
    uid = tree.pick("ANALYZED")
    tree.edit_marker(uid, lambda m: m.pop("approved_review_digest"))
    assert "APPROVAL_TARGET_MISMATCH" in codes(tree)


def test_metadata_only_reviewed_version_still_required(tree):
    tree.edit_marker(tree.pick("METADATA_ONLY"), lambda m: m.pop("reviewed_version"))
    assert "MO_VERSION_NOT_ATTESTED" in codes(tree)


def test_metadata_only_approved_without_approval_fails_schema():
    rec = rj(os.path.join(ROOT, "docs/evidence/phase-1/integrated-content-improvement/candidates/v0.1.0/record.json"))
    rec["review_status"] = "APPROVED"
    rec["content_sha256"] = MO.content_hash(rec)
    assert any(c == "SCHEMA" for c, _ in MO.validate_record(rec))


# 8. a deployment record does not touch data/ or any approval digest
def test_deployment_record_is_independent_of_the_approval_digest(tree):
    before = {p: open(os.path.join(b, p), "rb").read() for b, _, fs in os.walk(tree.root) for p in fs}
    run = {"id": 1, "html_url": "https://example.invalid/run/1", "head_sha": "a" * 40, "head_branch": "main", "status": "completed",
           "conclusion": "success", "run_started_at": "2030-01-01T00:00:00Z", "updated_at": "2030-01-01T00:05:00Z",
           "path": ".github/workflows/deploy-pages.yml", "run_attempt": 1}
    doc = DR.build(run, tree.root)
    after = {p: open(os.path.join(b, p), "rb").read() for b, _, fs in os.walk(tree.root) for p in fs}
    assert before == after and codes(tree) == []
    man = {i["update_id"]: i["review_digest"] for i in rj(os.path.join(EVD, "approval-manifest.json"))["items"]}
    assert {i["update_id"]: i["approved_review_digest"] for i in doc["data_set"]["items"]} == man
    assert doc["deployed"] is True and doc["deployed_at"] == "2030-01-01T00:05:00Z"
    failed = DR.build(dict(run, conclusion="failure"), tree.root)
    assert failed["deployed"] is False and failed["deployed_at"] is None
    with pytest.raises(ValueError):
        DR.build(dict(run, path=".github/workflows/deploy-preview-pages.yml"), tree.root)


# 10. the earlier PUBLISHED contract still works, and a present approved_review_digest is verified there too
def _to_published(tree, uid, keep_digest):
    def fn(r):
        r["review_status"] = "PUBLISHED"
        r["publication"] = {"published_at": "2030-01-02T00:00:00Z", "deployment_ref": "test-ref"}
    tree.edit_record(uid, fn)
    idx = tree.index()
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["review_status"] = "PUBLISHED"
    tree.save_index(idx)
    d = tree.detail(uid)
    def upd(m):
        m.update(reviewed_record_sha256=PC.review_digest(d["record"]))
        if not keep_digest:
            m.pop("approved_review_digest")
            m.pop("approval_ref")
    tree.edit_marker(uid, upd)


def test_published_record_of_the_earlier_contract_is_accepted(tree):
    _to_published(tree, tree.pick("ANALYZED"), keep_digest=False)
    assert codes(tree) == []


def test_published_record_with_a_wrong_approved_digest_is_refused(tree):
    uid = tree.pick("ANALYZED")
    _to_published(tree, uid, keep_digest=True)
    assert codes(tree) == []
    tree.edit_marker(uid, lambda m: m.update(approved_review_digest="0" * 64))
    assert "APPROVAL_TARGET_MISMATCH" in codes(tree)


# Evidence of this registration: checked, not excluded
def test_approval_set_equals_the_manifest(era):
    assert GV.approval_set_problems(era) == []


def test_extra_item_with_the_pr16_approval_is_reported(tree):
    uid = tree.pick("ANALYZED")
    d = tree.detail(uid)
    d["record"]["update_id"] = uid + "-copy"
    tree.save_detail(uid + "-copy", d)
    idx = tree.index()
    it = dict(next(i for i in idx["items"] if i["update_id"] == uid), update_id=uid + "-copy")
    idx["items"].append(it)
    tree.save_index(idx)
    assert ("NOT_IN_APPROVAL_SET", uid + "-copy") in GV.approval_set_problems(tree.root)


def test_edit_with_every_marker_digest_recomputed_is_caught_by_the_manifest_check(tree):
    """publish-check cannot tell a recomputed marker from a reviewed one (the marker is a claim); the manifest check can."""
    uid = tree.pick("ANALYZED")
    tree.edit_record(uid, lambda r: r["evidence_references"][0].update(excerpt="changed after approval"))
    d = tree.detail(uid)
    tree.edit_marker(uid, lambda m: m.update(reviewed_record_sha256=PC.review_digest(d["record"]),
                                             approved_review_digest=PC.approved_review_digest(d["record"])))
    # An edited record is no longer the pinned legacy revision, so contract 2 judges it (PHASE11_ codes only). Nothing else is refused: the
    # remaining documented limit of publish-check, which the manifest check below closes.
    pc = {c for c, _ in PC.check_published(tree.root, allow_any_dir=True)}
    assert pc and all(c.startswith("PHASE11_") for c in pc)
    assert codes(tree) == []  # GV.codes hides PHASE11_ codes to keep the contract-1 evidence reproducible
    assert ("APPROVED_DIGEST_NOT_IN_MANIFEST", uid) in GV.approval_set_problems(tree.root)


def test_approval_comment_evidence_is_consistent(era):
    c = rj(os.path.join(EVD, "approval-comment.json"))
    assert c["result"] == "CONFIRMED" and all(c["checks"].values())
    assert hashlib.sha256(c["body"].encode("utf-8")).hexdigest() == c["body_sha256"]
    f = c["derived_fields"]
    idx = rj(os.path.join(era, "site-data/index.json"))
    for it in idx["items"]:
        m = it["human_review"]
        assert (m["reviewed_by"], m["reviewed_at"], m["approval_ref"]) == (f["reviewed_by"], f["reviewed_at"], f["approval_ref"])


@pytest.mark.parametrize("script", ["approved_content_bind", "approved_content_register", "approved_content_gate_verify"])
def test_registration_evidence_is_reproducible(script, era):
    extra = [] if script == "approved_content_bind" else ["--data", era]
    p = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", script + ".py"), "--check"] + extra, cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0, p.stdout + p.stderr


def test_registration_results_prove_every_record():
    r = rj(os.path.join(EVD, "registration-results.json"))
    assert r["summary"]["registered"] == 34 and r["summary"]["publication_fields_written"] == 0
    for row in r["rows"]:
        p = row["proof"]
        assert p["approved_digest_equals_manifest"] and p["before_digest_equals_manifest"] and p["body_invariant"]
        assert p["approved_evidence_invariant"] and p["changed_fields_limited_to_approval_metadata"] and p["no_publication_field"]
        assert not row["quality_gate_record_level"]["block"]


def test_evidence_artifact_hashes():
    path = os.path.join(EVD, "artifact-sha256.txt")
    assert os.path.exists(path), "artifact list is missing"
    listed = {}
    for line in open(path, encoding="utf-8"):
        h, name = line.rstrip("\n").split("  ", 1)
        listed[name] = h
    files = sorted(f for f in os.listdir(EVD) if f != "artifact-sha256.txt" and os.path.isfile(os.path.join(EVD, f)))
    assert sorted(listed) == files
    for name, h in listed.items():
        assert hashlib.sha256(open(os.path.join(EVD, name), "rb").read()).hexdigest() == h, name


def test_closure_evidence_artifact_hashes():
    """The closure round (final publication integrity) adds files under closure/ and leaves the earlier files unchanged."""
    d = os.path.join(EVD, "closure")
    path = os.path.join(d, "artifact-sha256.txt")
    assert os.path.exists(path), "closure artifact list is missing"
    listed = dict(reversed(line.rstrip("\n").split("  ", 1)) for line in open(path, encoding="utf-8"))
    assert sorted(listed) == sorted(f for f in os.listdir(d) if f != "artifact-sha256.txt")
    for name, h in listed.items():
        assert hashlib.sha256(open(os.path.join(d, name), "rb").read()).hexdigest() == h, name
