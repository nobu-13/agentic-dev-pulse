"""scripts/phase1_1_render_diff.py: text comparison of two builds, exclusive-create output. Temporary directories only."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase1_1_render_diff.py"


def _page(root, rel, body):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("<html><head><style>x{}</style><script>var a=1;</script></head><body>%s</body></html>" % body, encoding="utf-8")


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT)] + [str(a) for a in args], capture_output=True, text=True)


def test_counts_update_pages_and_text_only_differences(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    _page(a, "updates/x/index.html", "<p>Same.</p> <p>Old line.</p>")
    _page(b, "updates/x/index.html", "<p>Same.</p>\n<div>New line.</div>")
    _page(a, "ja/updates/index.html", "<p>List.</p>")
    _page(b, "ja/updates/index.html", "<p>List.</p><script>changed()</script>")  # script-only change is not reader text
    out = tmp_path / "out.json"
    r = _run("--main", a, "--branch", b, "--main-commit", "m", "--branch-commit", "b", "--out", out)
    assert r.returncode == 0, r.stdout + r.stderr
    doc = json.loads(out.read_text(encoding="utf-8"))
    assert doc["summary"] == {"pages_total": 2, "pages_differing": 1, "update_pages": 1, "update_pages_differing": 1,
                              "pages_only_main": 0, "pages_only_branch": 0}
    row = next(p for p in doc["pages"] if p["page"] == "updates/x/index.html")
    assert row["examples_only_main"] == ["Old line."] and row["examples_only_branch"] == ["New line."]
    # identical rerun is a no-op; a different result never overwrites
    assert _run("--main", a, "--branch", b, "--main-commit", "m", "--branch-commit", "b", "--out", out).returncode == 0
    before = out.read_bytes()
    r = _run("--main", a, "--branch", b, "--main-commit", "other", "--branch-commit", "b", "--out", out)
    assert r.returncode != 0 and out.read_bytes() == before


def test_missing_build_directory_is_refused(tmp_path):
    out = tmp_path / "out.json"
    r = _run("--main", tmp_path / "nope", "--branch", tmp_path, "--main-commit", "m", "--branch-commit", "b", "--out", out)
    assert r.returncode == 2 and not out.exists()
