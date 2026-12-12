"""scripts/recovery_batch.py prepare-new (Route N). SYNTHETIC data only, no network."""
import importlib.util
import pathlib
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("recovery_batch", ROOT / "scripts" / "recovery_batch.py")
RB = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RB)

ENTRY = {"update_id": "aidlc-tag-v9.9.9", "fixed_commit": "a" * 40}


def bundle(**kw):
    b = {"update_id": "aidlc-tag-v9.9.9", "release_notes_body_used": False, "supplements": [],
         "provenance": {"pin_status": "PINNED", "tag_commit_sha": "a" * 40},
         "changelog_section": {"found": True, "truncated": False, "unanalyzed_ranges": [], "commit_sha": "a" * 40, "blob_sha": "b" * 40}}
    b.update(kw)
    return b


def test_good_bundle_has_no_problems():
    assert RB.new_bundle_problems(bundle(), ENTRY) == []


@pytest.mark.parametrize("mutate,word", [
    (lambda b: b.update(update_id="aidlc-tag-v1.0.0"), "update_id"),
    (lambda b: b["provenance"].update(pin_status="UNPINNED"), "PINNED"),
    (lambda b: b["provenance"].update(tag_commit_sha="c" * 40), "fixed commit"),
    (lambda b: b["changelog_section"].update(commit_sha="c" * 40), "fixed commit"),
    (lambda b: b["changelog_section"].update(blob_sha=None), "blob"),
    (lambda b: b["changelog_section"].update(found=False), "section"),
    (lambda b: b["changelog_section"].update(truncated=True), "section"),
    (lambda b: b["changelog_section"].update(unanalyzed_ranges=[{"first_line": 1}]), "section"),
    (lambda b: b.update(release_notes_body_used=True), "Release Notes"),
    (lambda b: b.update(supplements=[{"path": "x"}]), "supplements"),
])
def test_bad_bundles_are_refused(mutate, word):
    b = bundle()
    mutate(b)
    assert any(word in p for p in RB.new_bundle_problems(b, ENTRY))


def test_prepare_new_is_registered_and_refuses_an_existing_run(tmp_path, monkeypatch):
    (tmp_path / "run").mkdir()
    monkeypatch.setattr(RB, "entry", lambda v: ENTRY)
    with pytest.raises(SystemExit, match="exists"):
        RB.main(["prepare-new", "v9.9.9", "--work", str(tmp_path)])


def test_prepare_new_refuses_a_work_directory_inside_the_repository():
    with pytest.raises(SystemExit, match="outside the repository"):
        RB.work_dir(types.SimpleNamespace(work=str(ROOT / "x"), version="v1"))
