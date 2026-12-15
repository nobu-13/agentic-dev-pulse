"""WP-OPS-05.5.1: --base argument safety (handoff_delivery) and atomic extraction (handoff.extract_verified)."""
import os
import stat
import subprocess
import unittest.mock as um

import pytest

from adp import cli
from adp import handoff as H
from adp import handoff_delivery as HD

BAD_BASES = ["-Ofile", "--abbrev-ref", "-x", "", "\nmain", "main\n", "ma\0in", "ma\tin", "ma in", " main", "a" * 39, "a" * 41, "a..b", "a...b",
             "x@{1}", "origin/main:path", "/abs", ".hidden", "~1", "^main", "a//b", "main.lock", "main/", "x" * 201, "origin/main\r", None]
GOOD_BASES = ["origin/main", "main", "a" * 40, "refs/remotes/origin/main", "release-1.2"]


@pytest.mark.parametrize("base", BAD_BASES)
def test_invalid_base_is_blocked_without_any_git_call(base, tmp_path):
    with um.patch.object(subprocess, "run") as run, um.patch.object(HD, "git_readonly") as ro:
        res = HD.delivery_check(str(tmp_path), {}, {}, str(tmp_path), "d.json", "pre-commit", base_ref=base)
    assert res["verdict"] == "BLOCKED_BASE_REF_INVALID" and res["plan"] is None
    assert not run.called and not ro.called


@pytest.mark.parametrize("base", GOOD_BASES)
def test_valid_base_names_pass_the_validator(base):
    assert not HD.base_ref_problem(base)


@pytest.mark.parametrize("base", BAD_BASES)
def test_cli_rejects_invalid_base_with_exit_2(base, tmp_path, capsys):
    out = tmp_path / "payload"
    if base is None:
        return
    args = ["delivery-check", "--verified-dir", str(tmp_path), "--handoff-report", "h", "--refetch-report", "r", "--repo-dir", str(tmp_path),
            "--definition", "d", "--mode", "pre-commit", "--base=" + base]
    with um.patch.object(subprocess, "run") as run:
        assert cli.main(args) == 2
    assert not run.called and not out.exists()
    assert "BASE_REF_INVALID" in capsys.readouterr().out


def test_option_injection_payload_cannot_reach_git(tmp_path):
    payload = tmp_path / "written"
    repo = tmp_path / "r"
    repo.mkdir()
    for argv in (["git", "rev-parse", "--output=%s" % payload], ["git", "rev-parse", "--verify", "--end-of-options", "-Ofile"],
                 ["git", "rev-parse", "--verify", "--end-of-options", "--output=%s" % payload],
                 ["git", "diff", "--name-only", "--end-of-options", "--output=%s...HEAD" % payload],
                 ["git", "diff", "--name-only", "-Ofile...HEAD"], ["git", "cat-file", "blob", "-x:path"], ["git", "rev-parse", "-x"],
                 ["git", "rev-parse", "--abbrev-ref", "--output=x"], ["git", "rev-parse", "--abbrev-ref", "origin/main"]):
        with um.patch.object(subprocess, "run") as run:
            with pytest.raises(HD.GitRefused):
                HD.git_readonly(argv, str(repo))
        assert not run.called
    assert not payload.exists()


def test_allowed_argv_still_work():
    for argv in (["git", "rev-parse", "HEAD"], ["git", "rev-parse", "--abbrev-ref", "HEAD"], ["git", "rev-parse", "--verify", "--end-of-options", "origin/main"],
                 ["git", "rev-parse", "--verify", "--end-of-options", "a" * 40], ["git", "diff", "--name-only", "--end-of-options", "origin/main...HEAD"],
                 ["git", "cat-file", "blob", "origin/main:data/site-data/index.json"], ["git", "cat-file", "blob", "HEAD:a/b.json"]):
        with um.patch.object(subprocess, "run") as run:
            run.return_value = um.Mock(returncode=0, stdout=b"")
            HD.git_readonly(argv, ".")
        assert run.called


# ------------------------------------------------------------------------------------------------ extraction
FILES = {"run/plan.json": b"{}", "run/a/b.json": b"b", "z.txt": b"z"}


def listing(path):
    return sorted(os.listdir(path))


def tree(path):
    out = {}
    for root, dirs, fs in os.walk(path):
        for n in dirs + fs:
            p = os.path.join(root, n)
            out[os.path.relpath(p, path)] = (stat.S_IMODE(os.lstat(p).st_mode), open(p, "rb").read() if os.path.isfile(p) else None)
    return out


def test_success_has_exact_bytes_and_modes_and_no_temp(tmp_path):
    out = tmp_path / "p" / "o"
    H.extract_verified(FILES, str(out))
    t = tree(out)
    assert {k: v[1] for k, v in t.items() if v[1] is not None} == {k: v for k, v in FILES.items()}
    assert all(m == (0o700 if b is None else 0o600) for m, b in t.values())
    assert stat.S_IMODE(os.stat(out).st_mode) == 0o700
    assert listing(tmp_path / "p") == ["o"]


@pytest.mark.parametrize("n", [1, 2, 3])
def test_failure_at_nth_file_leaves_nothing(tmp_path, n):
    out = tmp_path / "p" / "o"
    real_open, count = os.open, {"n": 0}

    def failing(path, flags, mode=0o777, **kw):
        if flags & os.O_EXCL and flags & os.O_CREAT:
            count["n"] += 1
            if count["n"] == n:
                raise OSError("disk full")
        return real_open(path, flags, mode, **kw)
    with um.patch("os.open", failing):
        with pytest.raises(OSError):
            H.extract_verified(FILES, str(out))
    assert not out.exists() and listing(tmp_path / "p") == []


def test_failure_in_write_leaves_nothing(tmp_path):
    out = tmp_path / "o"
    with um.patch("os.fsync", side_effect=OSError("io")):
        with pytest.raises(OSError):
            H.extract_verified(FILES, str(out))
    assert listing(tmp_path) == []


def test_existing_dir_file_and_symlink_are_refused_and_untouched(tmp_path):
    d = tmp_path / "d"
    d.mkdir()
    (d / "keep").write_bytes(b"k")
    f = tmp_path / "f"
    f.write_bytes(b"f")
    target = tmp_path / "t"
    target.mkdir()
    s = tmp_path / "s"
    s.symlink_to(target)
    for p in (d, f, s):
        with pytest.raises(FileExistsError):
            H.extract_verified(FILES, str(p))
    assert (d / "keep").read_bytes() == b"k" and f.read_bytes() == b"f" and s.is_symlink() and listing(target) == []
    assert sorted(listing(tmp_path)) == ["d", "f", "s", "t"]


def test_out_dir_created_between_check_and_rename_is_refused(tmp_path):
    out = tmp_path / "o"
    real_mkdir = os.mkdir

    def racing(path, mode=0o777):
        if str(path) == str(out):
            real_mkdir(path, 0o700)
            with open(os.path.join(path, "theirs"), "wb") as f:
                f.write(b"t")
        return real_mkdir(path, mode)
    with um.patch("os.mkdir", racing):
        with pytest.raises(FileExistsError):
            H.extract_verified(FILES, str(out))
    assert listing(out) == ["theirs"] and (out / "theirs").read_bytes() == b"t"
    assert listing(tmp_path) == ["o"]


def test_rename_failure_cleans_temp_and_claim(tmp_path):
    out = tmp_path / "o"
    with um.patch("os.rename", side_effect=OSError("x")):
        with pytest.raises(OSError):
            H.extract_verified(FILES, str(out))
    assert listing(tmp_path) == []


def test_symlinked_parent_is_resolved_once(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real)
    other = tmp_path / "other"
    other.mkdir()
    real_rename = os.rename

    def swap(src, dst):
        link.unlink()
        link.symlink_to(other)  # parent swapped after resolution
        return real_rename(src, dst)
    with um.patch("os.rename", swap):
        H.extract_verified(FILES, str(link / "o"))
    assert listing(real) == ["o"] and listing(other) == []


def test_cleanup_does_not_remove_content_outside_temp(tmp_path):
    out = tmp_path / "p" / "o"
    (tmp_path / "p").mkdir()
    sibling = tmp_path / "p" / "sibling"
    sibling.mkdir()
    (sibling / "x").write_bytes(b"x")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "y").write_bytes(b"y")
    real_mkdir = os.mkdir

    def sneaky(path, mode=0o777):
        real_mkdir(path, mode)
        if str(path).endswith("/run"):
            os.rmdir(path)
            os.symlink(str(outside), path)
    with um.patch("os.mkdir", sneaky):
        with pytest.raises(OSError):
            H.extract_verified(FILES, str(out))
    assert (sibling / "x").read_bytes() == b"x" and (outside / "y").read_bytes() == b"y"
    assert listing(tmp_path / "p") == ["sibling"]


@pytest.mark.parametrize("name", ["../x", "/abs", "a\\b", "a/../b", "a//b", "./a", "", "a/./b", "C:x", "a\nb"])
def test_extract_verified_rechecks_names(tmp_path, name):
    out = tmp_path / "o"
    with pytest.raises(OSError):
        H.extract_verified({"ok.txt": b"1", name: b"2"}, str(out))
    assert listing(tmp_path) == []


def test_extract_verified_refuses_case_fold_collision(tmp_path):
    with pytest.raises(OSError):
        H.extract_verified({"a.txt": b"1", "A.TXT": b"2"}, str(tmp_path / "o"))
    assert listing(tmp_path) == []


def test_extract_refuses_work_tree_parent_without_leftovers(tmp_path):
    wt = tmp_path / "wt"
    (wt / ".git").mkdir(parents=True)
    with pytest.raises(PermissionError):
        H.extract_verified(FILES, str(wt / "sub" / "o"))
    assert listing(wt) == [".git"]


def test_interrupt_during_write_leaves_nothing(tmp_path):
    """Cleanup also runs for BaseException (KeyboardInterrupt), not only for Exception."""
    out = tmp_path / "o"
    with um.patch("os.fsync", side_effect=KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            H.extract_verified(FILES, str(out))
    assert listing(tmp_path) == []
