"""Hardening of the Evidence writer: parent symlink rejection, atomic ledger replace, no overwrite."""
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from _evidence_write import replace_atomic, write_evidence  # noqa: E402


def test_new_file_is_created_and_identical_rewrite_is_noop(tmp_path):
    p = tmp_path / "a" / "f.txt"
    assert write_evidence(p, "x") is True
    assert write_evidence(p, "x") is False


def test_overwrite_with_different_bytes_is_refused(tmp_path):
    p = tmp_path / "f.txt"
    write_evidence(p, "x")
    with pytest.raises(SystemExit):
        write_evidence(p, "y")
    assert p.read_text() == "x"


def test_parent_directory_symlink_is_refused(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real, target_is_directory=True)
    with pytest.raises(SystemExit):
        write_evidence(tmp_path / "link" / "f.txt", "x")
    assert not (real / "f.txt").exists()


def test_replace_atomic_parent_symlink_refused(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    (real / "l.json").write_text("old")
    (tmp_path / "link").symlink_to(real, target_is_directory=True)
    with pytest.raises(SystemExit):
        replace_atomic(tmp_path / "link" / "l.json", "new")
    assert (real / "l.json").read_text() == "old"


def test_replace_atomic_replaces_and_leaves_no_temp(tmp_path):
    p = tmp_path / "l.json"
    p.write_text("old")
    replace_atomic(p, "new")
    assert p.read_text() == "new"
    assert [x.name for x in tmp_path.iterdir()] == ["l.json"]


def test_replace_atomic_failure_keeps_old_bytes(tmp_path, monkeypatch):
    p = tmp_path / "l.json"
    p.write_text("old")

    def boom(a, b):
        raise OSError("simulated crash")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        replace_atomic(p, "new")
    assert p.read_text() == "old"
    assert [x.name for x in tmp_path.iterdir()] == ["l.json"]


def test_replace_atomic_refuses_symlink_and_missing_file(tmp_path):
    t = tmp_path / "t"
    t.write_text("old")
    (tmp_path / "s").symlink_to(t)
    with pytest.raises(SystemExit):
        replace_atomic(tmp_path / "s", "new")
    with pytest.raises(SystemExit):
        replace_atomic(tmp_path / "missing", "new")
    assert t.read_text() == "old"
