"""Tests for scripts/preview_artifact.py (assemble and inspect). All data here is SYNTHETIC."""
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "preview_artifact.py"
BASE = "/agentic-dev-pulse/preview/"
HEAD = '<meta name="robots" content="noindex, nofollow, noarchive">'
BANNER = '<div data-banner="pages-preview">SYNTHETIC</div>'


def page(body="", head=HEAD, banner=BANNER):
    return f"<!doctype html><html><head>{head}</head><body>{banner}{body}</body></html>"


def make_site(site):
    """A tiny fake built site."""
    (site / "ja").mkdir(parents=True)
    (site / "_astro").mkdir()
    (site / "_astro" / "a.css").write_text("body{}")
    (site / "index.html").write_text(page(
        f'<a href="{BASE}ja/">ja</a><link href="{BASE}_astro/a.css">'
        '<a href="https://github.com/nobu-13/agentic-dev-pulse">repo</a><a href="https://example.invalid/x">x</a>'))
    (site / "ja" / "index.html").write_text(page(f'<a href="{BASE}">home</a><a href="{BASE}ja/#top">top</a>'))
    (site / "404.html").write_text(page(f'<a href="{BASE}">home</a>'))
    (site / "robots.txt").write_text("User-agent: *\nDisallow: /\n")


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


@pytest.fixture
def artifact(tmp_path):
    site = tmp_path / "site"
    make_site(site)
    out = tmp_path / "artifact"
    r = run("assemble", "--site-out", str(site), "--out", str(out), "--base", BASE)
    assert r.returncode == 0, r.stderr
    return out


def inspect(art):
    return run("inspect", "--artifact", str(art), "--base", BASE)


def test_assemble_layout_and_inspect_passes(artifact):
    assert sorted(p.name for p in artifact.iterdir()) == [".nojekyll", "404.html", "index.html", "preview", "robots.txt"]
    root = (artifact / "index.html").read_text()
    assert "data-adp-preview-root" in root and "SYNTHETIC PREVIEW" in root and "noindex" in root
    assert f'href="{BASE}"' in root
    assert "Disallow: /" in (artifact / "robots.txt").read_text()
    assert (artifact / "404.html").read_bytes() == (artifact / "preview" / "404.html").read_bytes()
    r = inspect(artifact)
    assert r.returncode == 0, r.stdout
    assert "RESULT: PASS" in r.stdout and "files: " in r.stdout and "hosts: example.invalid, github.com" in r.stdout


def test_assemble_in_place_when_site_out_is_artifact_preview(tmp_path):
    out = tmp_path / "build"
    make_site(out / "preview")
    assert run("assemble", "--site-out", str(out / "preview"), "--out", str(out), "--base", BASE).returncode == 0
    assert inspect(out).returncode == 0


def expect_fail(art, rule):
    r = inspect(art)
    assert r.returncode == 1, r.stdout
    assert f"[{rule}]" in r.stdout, r.stdout


def test_rule_sitemap(artifact):
    (artifact / "preview" / "sitemap-index.xml").write_text("<x/>")
    expect_fail(artifact, "sitemap")


def test_rule_map_file(artifact):
    (artifact / "preview" / "_astro" / "a.js.map").write_text("{}")
    expect_fail(artifact, "forbidden-extension")


def test_rule_secret_token(artifact):
    (artifact / "preview" / "_astro" / "a.css").write_text("/* ghp_" + "A" * 20 + " */")
    expect_fail(artifact, "secret-pattern")


def test_rule_missing_banner(artifact):
    (artifact / "preview" / "ja" / "index.html").write_text(page(banner=""))
    expect_fail(artifact, "banner")


def test_rule_missing_noindex(artifact):
    (artifact / "preview" / "ja" / "index.html").write_text(page(head=""))
    expect_fail(artifact, "noindex")


def test_rule_forbidden_path(artifact):
    d = artifact / "preview" / "docs" / "evidence"
    d.mkdir(parents=True)
    (d / "a.txt").write_text("x")
    expect_fail(artifact, "forbidden-path")


def test_rule_host_outside_allowlist(artifact):
    p = artifact / "preview" / "ja" / "index.html"
    p.write_text(page('<a href="https://evil.example.org/">x</a>'))
    expect_fail(artifact, "host-allowlist")


def test_rule_non_https_link(artifact):
    p = artifact / "preview" / "ja" / "index.html"
    p.write_text(page('<a href="http://github.com/x">x</a>'))
    expect_fail(artifact, "external-scheme")


def test_rule_broken_internal_link(artifact):
    p = artifact / "preview" / "ja" / "index.html"
    p.write_text(page(f'<a href="{BASE}missing/">x</a>'))
    expect_fail(artifact, "internal-link")


def test_rule_forbidden_text_and_absolute_path(artifact):
    (artifact / "preview" / "_astro" / "a.css").write_text("/* HUMAN_APPROVED */")
    expect_fail(artifact, "forbidden-text")
    (artifact / "preview" / "_astro" / "a.css").write_text("/* /home/user/x */")
    expect_fail(artifact, "absolute-path")


def test_rule_root_files(artifact):
    (artifact / "extra.txt").write_text("x")
    expect_fail(artifact, "root-files")


def test_rule_root_marker(artifact):
    (artifact / "index.html").write_text("<html><head>" + HEAD + "</head><body>SYNTHETIC PREVIEW</body></html>")
    expect_fail(artifact, "root-marker")


def test_rule_size(artifact, monkeypatch):
    spec = importlib.util.spec_from_file_location("preview_artifact", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "MAX_BYTES", 10)
    assert mod.inspect(artifact, BASE) == 1


SITE = ROOT / "site"


def test_real_preview_build_passes_inspection(tmp_path):
    if not (SITE / "node_modules").is_dir():
        # The site CI job installs site/node_modules and sets ADP_REQUIRE_PREVIEW_BUILD=1, so there this cannot be a skip.
        if os.environ.get("ADP_REQUIRE_PREVIEW_BUILD") == "1":
            pytest.fail("ADP_REQUIRE_PREVIEW_BUILD=1 but site/node_modules is missing")
        pytest.skip("local-only variant: site/node_modules missing. Alternative: the site CI job runs this test after npm ci; the synthetic-site tests above always run")
    env = dict(os.environ, HOME=str(tmp_path), ASTRO_TELEMETRY_DISABLED="1", ADP_PREVIEW_DEPLOY="1",
               ADP_SITE_DATA="preview-data/synthetic-v1", ADP_BASE=BASE, ADP_SITE_URL="https://nobu-13.github.io",
               ADP_OUT_DIR=str(tmp_path / "build" / "preview"))
    env.pop("ADP_REQUIRE_PUBLISHED", None)
    b = subprocess.run(["npm", "run", "build"], cwd=SITE, env=env, capture_output=True, text=True, timeout=300)
    assert b.returncode == 0, b.stdout[-2000:] + b.stderr[-2000:]
    out = tmp_path / "build"
    a = run("assemble", "--site-out", str(out / "preview"), "--out", str(out), "--base", BASE)
    assert a.returncode == 0, a.stderr
    r = inspect(out)
    assert r.returncode == 0, r.stdout
