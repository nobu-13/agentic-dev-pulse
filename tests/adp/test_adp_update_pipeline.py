"""Update of a published item through the common PR pipeline (FEAT-003). Temp git repositories stand in for the base ref (main)."""
import copy
import json
import os
import subprocess
from pathlib import Path

import pytest

from adp import approval_check as AC
from adp import delivery_run as DR
from adp import publish_check as PC
from adp import revision_contract as RC
from adp.util import read_json, sha256_text
from adp_helpers import NOW
from test_adp_delivery_run import _ingested


def git(repo, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], cwd=str(repo), check=True,
                          capture_output=True, text=True).stdout


def write_files(repo, files):
    for p, b in files.items():
        f = Path(repo) / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b)


def index_of(repo):
    return read_json(str(Path(repo) / DR.SITE_INDEX_PATH))


def revise(parent, text, seed):
    """A hand edit of the parent summary as an update record: revision marker, new content hash, supersedes the parent."""
    edited = copy.deepcopy(parent)
    edited["summary"] = {"en": text, "ja": "更新後の要約です。" + seed}
    cand = RC.apply_revision_marker(parent, edited, ["INT-001"])
    cand["content_sha256"] = sha256_text("update-" + seed)
    cand["supersedes_content_sha256"] = parent["content_sha256"]
    return cand


@pytest.fixture
def world(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write_files(repo, DR.build_files(rec, None, NOW))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "base")
    return {"repo": repo, "reg": reg, "uid": uid, "parent": rec}


def apply_update(w, upd, base_index=None):
    """The files of the update PR on top of the base (what the delivery code writes for the revised record)."""
    write_files(w["repo"], DR.build_files(upd, base_index or index_of(w["repo"]), NOW))


def check(w, merge_context="pr", base="HEAD"):
    data = str(Path(w["repo"]) / "data")
    errs = PC.check_updates(data, base, w["reg"], root=str(w["repo"]))
    return errs


def codes(errs):
    return {c for c, _ in errs}


def test_new_article_is_not_judged_as_an_update(world):
    assert check(world) == []


def test_legitimate_update_passes_and_is_merge_gated(world):
    w = world
    upd = revise(w["parent"], "Version 1.1.0 lists a compatibility note, rewritten.", "a")
    apply_update(w, upd)
    assert check(w) == []
    d = PC.check_published(str(w["repo"] / "data"), w["reg"], allow_any_dir=True, merge_context="pr")
    assert d == [], d
    assert PC.pending_merge_ids(str(w["repo"] / "data")) == [w["uid"]]


def all_errs(w, ctx="pr"):
    data = str(w["repo"] / "data")
    return PC.check_published(data, w["reg"], allow_any_dir=True, merge_context=ctx) + check(w)


def test_update_is_approved_only_in_main_context(world):
    w = world
    apply_update(w, revise(w["parent"], "Version 1.1.0 lists a compatibility note, rewritten.", "a"))
    assert all_errs(w, "pr") == [] and all_errs(w, "main") == []
    assert "MERGE_APPROVAL_CONTEXT" in codes(PC.check_published(str(w["repo"] / "data"), w["reg"], allow_any_dir=True))


def test_updated_article_can_be_corrected_again_and_stale_revision_cannot_overwrite_it(world):
    w = world
    first = revise(w["parent"], "First correction of the summary.", "a")
    apply_update(w, first)
    assert all_errs(w) == []
    git(w["repo"], "add", "-A")
    git(w["repo"], "commit", "-q", "-m", "first correction merged")
    # a second correction chains on the first
    second = revise(first, "Second correction of the summary.", "b")
    apply_update(w, second)
    assert all_errs(w) == []
    # a revision still based on the original must not overwrite the newer correction
    stale = revise(w["parent"], "Late edit of the original.", "c")
    apply_update(w, stale)
    assert "UPDATE_STALE_PARENT" in codes(check(w))


def test_parent_hash_mismatch_is_refused(world):
    w = world
    upd = revise(w["parent"], "Changed.", "a")
    upd["supersedes_content_sha256"] = sha256_text("not the parent")
    apply_update(w, upd)
    assert "UPDATE_PARENT_MISMATCH" in codes(check(w))
    upd.pop("supersedes_content_sha256")
    apply_update(w, upd)
    assert "UPDATE_PARENT_MISMATCH" in codes(check(w))


@pytest.mark.parametrize("field,value", [("version", "9.9.9"), ("source_url", "https://example.invalid/other"), ("canonical_key", "https://example.invalid/other-key")])
def test_identity_change_is_refused(world, field, value):
    w = world
    upd = revise(w["parent"], "Changed.", "a")
    upd[field] = value
    apply_update(w, upd)
    assert "UPDATE_IDENTITY_CHANGED" in codes(check(w))


def test_approval_state_only_relabel_is_refused(world):
    w = world
    same = copy.deepcopy(w["parent"])
    same["supersedes_content_sha256"] = same["content_sha256"]
    same["content_sha256"] = sha256_text("hash only")
    apply_update(w, same)
    assert "UPDATE_NO_CONTENT_CHANGE" in codes(check(w))
    # the unchanged record with only another approval time
    write_files(w["repo"], DR.build_files(w["parent"], index_of(w["repo"]), NOW.replace(year=NOW.year + 1)))
    assert "UPDATE_NO_CONTENT_CHANGE" in codes(check(w))


def test_update_without_revision_info_store_record_or_merge_marker_is_refused(world):
    w = world
    upd = revise(w["parent"], "Changed.", "a")
    bare = copy.deepcopy(upd)
    bare["source_metadata"].pop("content_revision")
    apply_update(w, bare)
    assert "UPDATE_REVISION_INFO" in codes(check(w))
    apply_update(w, upd)
    os.remove(str(w["repo"] / DR.record_path(upd)))
    assert "UPDATE_RECORD_STORE" in codes(check(w))
    apply_update(w, upd)
    p = w["repo"] / "data" / "site-data" / "updates" / (w["uid"] + ".json")
    d = read_json(str(p))
    d["human_review"].pop("approval_mode")
    p.write_text(json.dumps(d))
    assert "UPDATE_NOT_MERGE_GATED" in codes(check(w))


def test_schema_quality_and_evidence_violations_are_refused(world):
    w = world
    upd = revise(w["parent"], "Changed.", "a")
    apply_update(w, upd)
    p = w["repo"] / "data" / "site-data" / "updates" / (w["uid"] + ".json")
    d = read_json(str(p))
    d["record"].pop("claims")
    p.write_text(json.dumps(d))
    assert "RECORD_SCHEMA" in codes(PC.check_published(str(w["repo"] / "data"), w["reg"], allow_any_dir=True, merge_context="pr"))
    english = copy.deepcopy(upd)
    english["summary"] = {"en": "Only English text here.", "ja": "Only English text here again for the reader page."}
    english = RC.apply_revision_marker(w["parent"], english, ["INT-001"])
    english["content_sha256"], english["supersedes_content_sha256"] = upd["content_sha256"], upd["supersedes_content_sha256"]
    apply_update(w, english)
    assert "UPDATE_QUALITY_GATE" in codes(check(w))
    mutated = copy.deepcopy(upd)
    mutated["evidence_references"][0]["excerpt"] = "an invented quote"
    mutated = RC.apply_revision_marker(w["parent"], mutated, ["INT-001"])
    mutated["content_sha256"], mutated["supersedes_content_sha256"] = upd["content_sha256"], upd["supersedes_content_sha256"]
    apply_update(w, mutated)
    assert "UPDATE_QUALITY_GATE" in codes(check(w))


def test_duplicate_update_id_is_refused(world):
    w = world
    apply_update(w, revise(w["parent"], "Changed.", "a"))
    p = w["repo"] / DR.SITE_INDEX_PATH
    idx = read_json(str(p))
    idx["items"].append(copy.deepcopy(idx["items"][0]))
    p.write_text(json.dumps(idx))
    assert "DUPLICATE_UPDATE_ID" in codes(all_errs(w))


def test_unavailable_base_and_metadata_only_are_refused(world):
    w = world
    assert codes(PC.check_updates(str(w["repo"] / "data"), "no-such-ref", w["reg"], root=str(w["repo"]))) == {"UPDATE_BASE_UNAVAILABLE"}
    apply_update(w, revise(w["parent"], "Changed.", "a"))
    p = w["repo"] / "data" / "site-data" / "updates" / (w["uid"] + ".json")
    d = read_json(str(p))
    d["metadata_only_record"] = {}
    p.write_text(json.dumps(d))
    assert "UPDATE_UNSUPPORTED" in codes(check(w))


def test_cli_base_ref_runs_update_validation(world, monkeypatch, capsys):
    from adp import cli
    w = world
    monkeypatch.setenv("ADP_TEST_ALLOW_ANY_DIR", "1")
    monkeypatch.setattr(PC.Registry, "load", classmethod(lambda cls, *a, **k: w["reg"]))
    upd = revise(w["parent"], "Changed.", "a")
    upd["supersedes_content_sha256"] = sha256_text("wrong")
    apply_update(w, upd)
    rc = cli.main(["publish-check", "--dir", str(w["repo"] / "data"), "--merge-context", "pr", "--base-ref", "HEAD", "--allow-any-dir-for-tests"])
    assert rc == 1 and "UPDATE_PARENT_MISMATCH" in capsys.readouterr().err
