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
from adp_helpers import NOW, make_record, make_registry, make_source

ROOT = Path(__file__).resolve().parents[2]
HUMAN = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2030-01-01T00:00:00Z"}


def granted_registry():
    src = make_source()
    src["publication_permission"] = dict(src["publication_permission"], state="GRANTED", basis=["LICENSE"])
    return make_registry(src)


def write_tree(root, edit=None, uid="syn-release-v1-0-0"):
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
    assert {c for c, _ in PC.check_published(str(ROOT / "data"))} <= {"NO_PUBLISHED_INDEX"}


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
    assert cli.main(["publish-check"]) == 1  # repo data/ has no published site data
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
    assert all(not s["enabled"] for s in Registry.load().doc["sources"])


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
