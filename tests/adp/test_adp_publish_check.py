"""Publication boundary: publish-check rejects every negative case and accepts a valid published fixture.
The fixture is SYNTHETIC test data written to a temp dir; the explicit test flag is the only way to use a non-repo dir."""
import copy
import json
import re
from pathlib import Path

import pytest

from adp import cli
from adp import publish_check as PC
from adp.registry import Registry
from adp.util import write_json
from adp_helpers import NOW, make_record, make_registry, make_source, KIRO_DEV_ENABLED
from adp_helpers import registered_approval_only  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HUMAN = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2030-01-01T00:00:00Z"}


def granted_registry():
    src = make_source()
    src["publication_permission"] = dict(src["publication_permission"], state="GRANTED", basis=["LICENSE"])
    return make_registry(src)


def write_tree(root, edit=None, uid="syn-release-v1-0-0", bind=True):
    rec = make_record(uid, review_status="PUBLISHED", synthetic=False,
                      approval={"approved_by": "test-human", "approved_at": "2030-01-01T00:00:00Z", "approval_ref": "test-ref"},
                      publication={"published_at": "2030-01-02T00:00:00Z", "deployment_ref": "test-ref"})
    item = {"update_id": uid, "package": "syn", "title": rec["title"], "summary": rec["summary"], "review_status": "PUBLISHED",
            "data_origin": "REAL", "human_review": dict(HUMAN)}
    detail = {"schema_version": "adp-site-data/v1", "record": rec, "human_review": dict(HUMAN),
              "labels": {"unofficial": True, "data_origin": "REAL", "preview_not_published": False}}
    index = {"schema_version": "adp-site-data/v1", "published": True, "preview_not_published": False, "data_origin": "REAL",
             "items": [item]}
    if edit:
        edit(index, item, detail, rec)
    if bind:
        # the human marker binds the reviewed record (content hash and whole-record digest); computed after edits
        for m in (item.get("human_review"), detail.get("human_review")):
            if m is not None:
                m.update(reviewed_content_sha256=rec["content_sha256"],
                         reviewed_record_sha256=PC.review_digest(rec))
    site = Path(root) / "site-data"
    (site / "updates").mkdir(parents=True, exist_ok=True)
    write_json(str(site / "index.json"), index)
    write_json(str(site / "updates" / (uid + ".json")), detail)
    return str(root)


def codes(root, reg=None, allow=True):
    return {c for c, _ in PC.check_published(root, reg or granted_registry(), allow_any_dir=allow)}


def test_valid_published_fixture_accepted(tmp_path):
    assert PC.check_published(write_tree(tmp_path), granted_registry(), allow_any_dir=True) == []


def test_arbitrary_dir_rejected_without_test_flag(tmp_path):
    root = write_tree(tmp_path)
    assert codes(root, allow=False) == {"NOT_CANONICAL_DIR"}


def test_evidence_dir_rejected_even_with_test_flag(tmp_path):
    root = write_tree(tmp_path / "docs" / "evidence" / "x")
    assert codes(root) == {"EVIDENCE_PATH"}
    real = ROOT / "docs" / "evidence" / "phase-1" / "m3" / "aidlc-real-run"
    assert codes(str(real)) == {"EVIDENCE_PATH"}


def test_repo_data_dir_without_site_data_rejected():
    assert {c for c, _ in PC.check_published(str(ROOT / "data"), merge_context="main")} <= {"NO_PUBLISHED_INDEX"}


def test_missing_preview_flag_but_review_required_rejected(tmp_path):
    def edit(index, item, detail, rec):
        del index["preview_not_published"]
        del detail["labels"]["preview_not_published"]
        item["review_status"] = "REVIEW_REQUIRED"
        rec["review_status"] = "REVIEW_REQUIRED"
    c = codes(write_tree(tmp_path, edit))
    assert {"REVIEW_STATUS", "PREVIEW"} <= c


@pytest.mark.parametrize("name,edit,expected", [
    ("no published marker", lambda i, it, d, r: i.pop("published"), "NOT_MARKED_PUBLISHED"),
    ("preview", lambda i, it, d, r: i.update(preview_not_published=True), "PREVIEW"),
    ("synthetic origin", lambda i, it, d, r: i.update(data_origin="SYNTHETIC"), "DATA_ORIGIN"),
    ("synthetic record", lambda i, it, d, r: r.update(synthetic=True), "SYNTHETIC"),
    ("removed record", lambda i, it, d, r: r.update(removed=True), "REMOVED"),
    ("removed item", lambda i, it, d, r: it.update(removed=True), "REMOVED_OR_CORRECTED"),
    ("corrected item", lambda i, it, d, r: it.update(corrected=True), "REMOVED_OR_CORRECTED"),
    ("no human marker on item", lambda i, it, d, r: it.pop("human_review"), "NO_HUMAN_REVIEW"),
    ("no human marker on detail", lambda i, it, d, r: d.pop("human_review"), "NO_HUMAN_REVIEW"),
    ("pending human marker", lambda i, it, d, r: it["human_review"].update(decision="PENDING"), "NO_HUMAN_REVIEW"),
    ("schema failure", lambda i, it, d, r: r.pop("title"), "RECORD_SCHEMA"),
])
def test_negative_cases(tmp_path, name, edit, expected):
    assert expected in codes(write_tree(tmp_path, edit)), name


def test_source_without_publication_permission_rejected(tmp_path):
    root = write_tree(tmp_path)
    assert "PUBLICATION_NOT_GRANTED" in codes(root, make_registry(make_source(publication_permission={"state": "NOT_GRANTED", "basis": ["NONE"], "evidence": ""})))


def test_unknown_source_rejected(tmp_path):
    assert "UNKNOWN_SOURCE" in codes(write_tree(tmp_path, lambda i, it, d, r: r["source_references"][0].update(source_id="nope")))


def test_not_eligible_source_rejected(tmp_path):
    src = make_source(enabled=False, eligibility_status="PENDING")
    src["publication_permission"] = dict(src["publication_permission"], state="GRANTED", basis=["LICENSE"])
    assert "SOURCE_NOT_ELIGIBLE" in codes(write_tree(tmp_path), make_registry(src))


def test_missing_detail_rejected(tmp_path):
    root = write_tree(tmp_path)
    (Path(root) / "site-data" / "updates" / "syn-release-v1-0-0.json").unlink()
    assert "NO_DETAIL" in codes(root)


def test_cli_exit_codes(tmp_path, capsys, monkeypatch):
    assert cli.main(["publish-check", "--dir", str(tmp_path)]) == 1
    assert "NOT_CANONICAL_DIR" in capsys.readouterr().err
    # repo data/ has no published site data (fails closed), or exactly the approved registration (passes)
    assert cli.main(["publish-check", "--merge-context", "main"]) == (0 if registered_approval_only() else 1)
    capsys.readouterr()
    root = write_tree(tmp_path / "ok")
    assert cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests"]) == 1  # flag alone is ignored
    assert "NOT_CANONICAL_DIR" in capsys.readouterr().err
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    assert cli.main(["publish-check", "--dir", root, "--allow-any-dir-for-tests"]) == 1  # fixture source is not in the real registry
    err = capsys.readouterr().err
    assert "NOT_CANONICAL_DIR" not in err and "UNKNOWN_SOURCE" in err


def test_empty_items_rejected(tmp_path):
    root = write_tree(tmp_path)
    idx = Path(root) / "site-data" / "index.json"
    d = json.loads(idx.read_text()); d["items"] = []
    idx.write_text(json.dumps(d))
    assert "EMPTY_INDEX" in codes(root)


def test_missing_detail_data_origin_rejected(tmp_path):
    root = write_tree(tmp_path, lambda index, item, detail, rec: detail["labels"].pop("data_origin"))
    assert "DATA_ORIGIN" in codes(root)


def test_updates_symlink_rejected(tmp_path):
    root = write_tree(tmp_path)
    up = Path(root) / "site-data" / "updates"
    real = Path(root) / "elsewhere"; up.rename(real); up.symlink_to(real)
    assert "SYMLINK" in codes(root)


def test_exporter_never_marks_published(tmp_path):
    from adp import sitedata
    idx = sitedata.export_site_data([make_record(review_status="PUBLISHED", approval={"approved_by": "t", "approved_at": "t", "approval_ref": "t"}, publication={"published_at": "t", "deployment_ref": "t"})], str(tmp_path), NOW)
    assert idx["published"] is False
    assert all("human_review" not in i for i in idx["items"])


def test_exporter_output_is_not_publishable(tmp_path):
    from adp import sitedata
    sitedata.export_site_data([make_record(review_status="PUBLISHED", approval={"approved_by": "t", "approved_at": "t", "approval_ref": "t"}, publication={"published_at": "t", "deployment_ref": "t"})], str(tmp_path / "site-data"), NOW)
    assert "NOT_MARKED_PUBLISHED" in codes(str(tmp_path))


def test_registry_sources_stay_disabled():
    assert {s["source_id"] for s in Registry.load().doc["sources"] if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)


def test_deploy_workflow_is_main_only_and_checks_first():
    t = (ROOT / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
    lines = [ln for ln in t.splitlines() if not ln.strip().startswith("#")]
    ifs = [ln for ln in lines if ln.strip().startswith("if:")]
    assert len(ifs) == 2
    for ln in ifs:
        assert "github.ref == 'refs/heads/main'" in ln and "vars.ADP_PAGES_DEPLOY_ENABLED == 'true'" in ln
    body = "\n".join(lines)
    assert not re.search(r"^\s+(push|schedule|pull_request|workflow_run):", body, re.M)
    assert body.index("adp.cli publish-check") < body.index("npm run build")
    assert "ADP_SITE_DATA_DIR" not in body and 'ADP_REQUIRE_PUBLISHED: "1"' in body
    assert "docs/evidence" not in body


def _tree_changed_after_review(tmp_path, change):
    root = write_tree(tmp_path)
    p = Path(root) / "site-data" / "updates" / "syn-release-v1-0-0.json"
    d = json.loads(p.read_text())
    change(d["record"])
    write_json(str(p), d)
    return root


def test_review_binding_accepts_matching_digests(tmp_path):
    assert codes(write_tree(tmp_path)) == set()


def test_updated_article_content_requires_re_review(tmp_path):
    root = _tree_changed_after_review(tmp_path, lambda r: r.update(content_sha256="f" * 64))
    c = codes(root)
    assert {"STALE_REVIEW", "RECORD_CHANGED_AFTER_REVIEW"} <= c


def test_record_edited_after_review_rejected(tmp_path):
    root = _tree_changed_after_review(tmp_path, lambda r: r["title"].update(en="Edited title after the review"))
    c = codes(root)
    assert "RECORD_CHANGED_AFTER_REVIEW" in c and "STALE_REVIEW" not in c


def test_marker_without_digests_rejected(tmp_path):
    c = codes(write_tree(tmp_path, bind=False))
    assert {"STALE_REVIEW", "RECORD_CHANGED_AFTER_REVIEW"} <= c


def test_index_and_detail_markers_must_match(tmp_path):
    root = write_tree(tmp_path)
    idx = Path(root) / "site-data" / "index.json"
    d = json.loads(idx.read_text()); d["items"][0]["human_review"]["reviewed_by"] = "someone-else"
    idx.write_text(json.dumps(d))
    assert "MARKER_MISMATCH" in codes(root)


def test_index_must_describe_the_reviewed_record(tmp_path):
    root = write_tree(tmp_path)
    idx = Path(root) / "site-data" / "index.json"
    d = json.loads(idx.read_text()); d["items"][0]["summary"] = "different text than the reviewed record"
    idx.write_text(json.dumps(d))
    assert "INDEX_DETAIL_MISMATCH" in codes(root)


def test_marker_file_alone_is_not_proof_of_approval(tmp_path):
    """A well-formed marker with matching digests passes the check: the check cannot tell who wrote it.
    Authority stays with main branch protection and the Human Gate (documented in publication-boundary.md)."""
    assert codes(write_tree(tmp_path, lambda i, it, d, r: (it["human_review"].update(reviewed_by="anyone"), d["human_review"].update(reviewed_by="anyone")))) == set()
    doc = (ROOT / "docs" / "ops" / "publication-boundary.md").read_text(encoding="utf-8")
    assert "does not prove" in doc and "main" in doc


def test_correction_and_removal_fields_reject(tmp_path):
    assert "CORRECTED" in codes(write_tree(tmp_path, lambda i, it, d, r: r.update(correction={"note": "x"})))
    assert "CORRECTED" in codes(write_tree(tmp_path, lambda i, it, d, r: r.update(corrected=True)))


def test_local_dry_run_index_or_detail_is_rejected(tmp_path):
    """Data produced with --local-enable (sources enabled in memory) is a dry run and is never publishable."""
    root = write_tree(tmp_path / "a", lambda index, item, detail, rec: index.update(local_dry_run=True, registry_overrides=["syn-rel"]))
    assert "LOCAL_DRY_RUN" in codes(root)
    root = write_tree(tmp_path / "b", lambda index, item, detail, rec: detail["labels"].update(local_dry_run=True))
    assert "LOCAL_DRY_RUN" in codes(root)
    root = write_tree(tmp_path / "c", lambda index, item, detail, rec: (index.update(local_dry_run=False, registry_overrides=[]),
                                                                       detail["labels"].update(local_dry_run=False)))
    assert codes(root) == set()


def test_a_secret_or_an_email_in_published_data_is_refused(tmp_path):
    import shutil
    assert PC.secret_or_pii_hits("ssh git@github.com:o/r.git, noreply 1+u@users.noreply.github.com") == []
    assert PC.secret_or_pii_hits("contact maintainer@example.org") == ["email"]
    assert PC.secret_or_pii_hits("token ghp_" + "a" * 30) == ["secret"]
    d = tmp_path / "data"
    shutil.copytree(Path(__file__).resolve().parents[2] / "data", d)
    p = d / "site-data" / "index.json"
    p.write_text(p.read_text(encoding="utf-8").replace('"items"', '"note": "mail me at someone@example.org", "items"', 1), encoding="utf-8")
    assert "SECRET_OR_PII" in {c for c, _ in PC.check_published(str(d), allow_any_dir=True)}
