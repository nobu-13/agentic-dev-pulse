"""Safety of scripts/phase1_1_review_build.py --out. Destructive cases run only against synthetic trees under tmp_path.

Each dangerous --out value must exit non-zero and leave the whole synthetic tree byte-identical (path, type, mode, content, link target).
The script is copied into a synthetic repository so that its ROOT is the synthetic tree, never the real repository.
"""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REAL_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "phase1_1_review_build.py"

STUB_SD = '''
import json
from pathlib import Path
def export_site_data(records, out, now, states=(), preview=False):
    out = Path(out)
    (out / "updates").mkdir(parents=True)
    idx = {"items": []}
    (out / "index.json").write_text(json.dumps(idx))
    return idx
'''


def snapshot(base):
    """Hash of everything below base: relative path, type, mode, content or link target. Does not follow links."""
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(base, followlinks=False):
        dns.sort()
        for name in sorted(dns + fns):
            p = Path(dp) / name
            st = os.lstat(p)
            rel = str(p.relative_to(base))
            if p.is_symlink():
                h.update(("L %s %s\n" % (rel, os.readlink(p))).encode())
            elif p.is_dir():
                h.update(("D %s %o\n" % (rel, st.st_mode)).encode())
            else:
                h.update(("F %s %o " % (rel, st.st_mode)).encode() + p.read_bytes() + b"\n")
    return h.hexdigest()


@pytest.fixture
def world(tmp_path):
    """tmp/world/{keep.txt, repo/{site,data/site-data,src/adp,docs,scripts}, elsewhere/}"""
    w = tmp_path / "world"
    repo = w / "repo"
    for d in ("site/dist", "data/site-data", "src/adp", "docs/evidence", "scripts", "elsewhere", "homedir"):
        (repo / d if d not in ("elsewhere", "homedir") else w / d).mkdir(parents=True)
    (w / "keep.txt").write_text("sibling of the repository\n")
    (repo / "site" / "page.txt").write_text("site\n")
    (repo / "site" / "dist" / "index.html").write_text("<html>\n")
    (repo / "data" / "site-data" / "index.json").write_text('{"items": []}\n')
    (repo / "docs" / "evidence" / "e.json").write_text("{}\n")
    (repo / "docs" / "ops" / "phase-1.1-final-defect-closure").mkdir(parents=True)
    (repo / "docs" / "ops" / "phase-1.1-final-defect-closure" / "canonical-candidate-registry.json").write_text('{"updates": []}\n')
    (repo / "src" / "adp" / "__init__.py").write_text("")
    (repo / "src" / "adp" / "sitedata.py").write_text(STUB_SD)
    shutil.copy(REAL_SCRIPT, repo / "scripts" / "phase1_1_review_build.py")
    (w / "link-to-site").symlink_to(repo / "site")
    (repo / "elsewhere-link").symlink_to(w / "elsewhere")
    return w


def run(world, out, cwd=None, extra=()):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HOME=str(world / "homedir"))
    return subprocess.run([sys.executable, str(world / "repo" / "scripts" / "phase1_1_review_build.py"), "--data-only", "--out", out, *extra],
                          cwd=str(cwd or world / "repo"), env=env, capture_output=True, text=True, timeout=60)


def dangerous(world):
    repo = world / "repo"
    return [
        ("relative site", "site", repo),
        ("relative site slash", "site/", repo),
        ("relative dot", ".", repo),
        ("relative dotdot", "..", repo),
        ("relative dotdot from site", "..", repo / "site"),
        ("dot from site", ".", repo / "site"),
        ("traversal back into site", "../site", repo / "src"),
        ("traversal inside", "elsewhere/../site", repo),
        ("traversal with name", "x/../../repo/site", world / "elsewhere"),
        ("absolute root", str(repo), world),
        ("absolute site", str(repo / "site"), world),
        ("absolute site dist", str(repo / "site" / "dist"), world),
        ("absolute new dir inside site", str(repo / "site" / "new-out"), world),
        ("absolute data", str(repo / "data"), world),
        ("absolute data site-data", str(repo / "data" / "site-data"), world),
        ("absolute src", str(repo / "src"), world),
        ("absolute docs", str(repo / "docs"), world),
        ("absolute docs evidence child", str(repo / "docs" / "evidence" / "fresh"), world),
        ("absolute scripts", str(repo / "scripts"), world),
        ("absolute new dir at repo root", str(repo / "review-out"), world),
        ("absolute parent of repo", str(world), world),
        ("relative parent of repo", "../..", world / "elsewhere"),
        ("grandparent", str(world.parent), world),
        ("filesystem root", "/", world),
        ("home", str(world / "homedir"), world),  # HOME is set to world/homedir in run()
        ("parent of home", str(world), world),
        ("symlink to site", str(world / "link-to-site"), world),
        ("symlink to site, child", str(world / "link-to-site" / "child"), world),
        ("symlink inside repo", str(world / "repo" / "elsewhere-link"), world),
        ("existing file", str(world / "keep.txt"), world),
        ("empty string", "", world),
    ]


def test_dangerous_out_values_change_nothing(world):
    cases = dangerous(world)
    assert len(cases) >= 25
    for label, out, cwd in cases:
        before = snapshot(world.parent)
        r = run(world, out, cwd=cwd)
        after = snapshot(world.parent)
        assert r.returncode != 0, "%s: exit %s %s" % (label, r.returncode, r.stdout)
        assert after == before, "%s: tree changed" % label
        assert "refused" in r.stderr or "usage" in r.stderr, (label, r.stderr)


def test_nonempty_existing_directory_is_never_reused_or_deleted(world):
    d = world / "elsewhere"
    (d / "precious.txt").write_text("do not touch\n")
    before = snapshot(world.parent)
    r = run(world, str(d))
    assert r.returncode == 2
    assert snapshot(world.parent) == before


def test_missing_parent_is_not_created(world):
    before = snapshot(world.parent)
    r = run(world, str(world / "no" / "such" / "out"))
    assert r.returncode == 2
    assert snapshot(world.parent) == before


def test_safe_out_is_created_and_never_deleted(world):
    out = world / "elsewhere" / "review"
    r = run(world, str(out))
    assert r.returncode == 0, r.stderr
    assert (out / "site-data" / "index.json").is_file()
    assert out.is_dir()  # kept without --keep: a --out directory is never deleted
    # the repository itself is untouched
    assert (world / "repo" / "site" / "page.txt").read_text() == "site\n"


def test_empty_existing_dir_is_accepted_and_kept(world):
    out = world / "elsewhere"
    r = run(world, str(out))
    assert r.returncode == 0, r.stderr
    assert (out / "site-data").is_dir()


def test_relative_safe_out_from_outside_the_repository(world):
    r = run(world, "fresh", cwd=world / "elsewhere")
    assert r.returncode == 0, r.stderr
    assert (world / "elsewhere" / "fresh" / "site-data" / "index.json").is_file()


def test_default_temp_dir_is_deleted_but_only_its_own(world, tmp_path):
    tmpdir = tmp_path / "tmpbase"
    tmpdir.mkdir()
    (tmpdir / "adp-review-build-foreign").mkdir()
    (tmpdir / "adp-review-build-foreign" / "x.txt").write_text("not ours\n")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(tmpdir), HOME=str(world / "homedir"))
    r = subprocess.run([sys.executable, str(world / "repo" / "scripts" / "phase1_1_review_build.py"), "--data-only"], cwd=str(world / "repo"),
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert [p.name for p in tmpdir.iterdir()] == ["adp-review-build-foreign"]
    assert (tmpdir / "adp-review-build-foreign" / "x.txt").read_text() == "not ours\n"


def test_temp_dir_inside_repository_is_refused(world):
    bad = world / "repo" / "site"
    before = snapshot(world.parent)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(bad), HOME=str(world / "homedir"))
    r = subprocess.run([sys.executable, str(world / "repo" / "scripts" / "phase1_1_review_build.py"), "--data-only"], cwd=str(world / "repo"),
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2
    assert snapshot(world.parent) == before


def _load(world):
    spec = importlib.util.spec_from_file_location("rb_under_test", REAL_SCRIPT)
    sys.dont_write_bytecode = True
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_replacement_after_validation_is_detected_and_not_deleted(world):
    """TOCTOU: the validated directory is swapped for a symlink to site before the delete. Nothing in site may be removed."""
    m = _load(world)
    base = world / "elsewhere"
    path = base / "adp-review-build-x"
    path.mkdir()
    fd, ident = m.open_dir(path)
    (path / m.MARKER).write_text("tok")
    path.rename(base / "moved")
    path.symlink_to(world / "repo" / "site")
    before = snapshot(world.parent)
    assert not m.still_same(path, ident)
    assert m.delete_owned_temp(path, ident, "tok", Path(os.path.realpath(base))) is False
    assert snapshot(world.parent) == before
    os.close(fd)


def test_delete_refuses_wrong_marker(world):
    m = _load(world)
    base = Path(os.path.realpath(world / "elsewhere"))
    path = base / "adp-review-build-y"
    path.mkdir()
    fd, ident = m.open_dir(path)
    (path / m.MARKER).write_text("other")
    (path / "f.txt").write_text("x")
    assert m.delete_owned_temp(path, ident, "tok", base) is False
    assert (path / "f.txt").exists()
    os.close(fd)


def test_validate_out_unit_cases(world):
    m = _load(world)
    repo = world / "repo"
    for bad in ("", ".", "..", "a/../b", str(repo), str(world), str(repo / "docs")):
        with pytest.raises(m.OutputRejected):
            m.validate_out(bad, root=repo, cwd=str(repo), home=str(world / "homedir"))
    ok = m.validate_out(str(world / "elsewhere" / "new"), root=repo, cwd=str(world), home=str(world / "nohome"))
    assert ok == world / "elsewhere" / "new"


def test_swap_during_npm_build_is_detected_and_not_reported_as_ok(world):
    """The build writes by path for a long time. A directory swapped for a link during it must fail the run (exit 2, no 'ok')."""
    bindir = world / "fakebin"
    bindir.mkdir()
    npm = bindir / "npm"
    npm.write_text('#!/bin/sh\nout="$(dirname "$ADP_OUT_DIR")"\nmv "$out" "$out.moved"\nln -s "%s" "$out"\n' % (world / "elsewhere"))
    npm.chmod(0o755)
    out = world / "elsewhere" / "swapped-out"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", HOME=str(world / "homedir"), PATH="%s:%s" % (bindir, os.environ["PATH"]))
    r = subprocess.run([sys.executable, str(world / "repo" / "scripts" / "phase1_1_review_build.py"), "--out", str(out)],
                       cwd=str(world / "repo"), env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2, (r.stdout, r.stderr)
    assert "replaced during the build" in r.stderr
    assert "review build ok" not in r.stdout
    assert (world / "keep.txt").exists()
