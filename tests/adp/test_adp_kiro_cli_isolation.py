"""WP8-A final, Track B: the default CLI never starts Kiro code. Property test in a clean subprocess (replaces the text check
'cli.py does not name a kiro module'). A stronger statement: at run time no adp.kiro_* module is imported by any default command."""
import json
import os
import subprocess
import sys

import pytest
from adp.util import REPO_ROOT

SRC = os.path.join(REPO_ROOT, "src")

PROBE = r"""
import json, sys
from adp import cli
argv = json.loads(sys.argv[1])
try:
    rc = cli.main(argv)
except SystemExit as e:
    rc = e.code
print(json.dumps({"rc": rc, "kiro": sorted(m for m in sys.modules if m.startswith("adp.kiro_"))}))
"""


def probe(argv, tmp_path):
    env = {"PYTHONPATH": SRC, "PATH": "/nonexistent", "HOME": str(tmp_path), "http_proxy": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9"}
    p = subprocess.run([sys.executable, "-c", PROBE, json.dumps(argv)], capture_output=True, text=True, env=env, cwd=str(tmp_path), timeout=120)
    assert p.returncode == 0, p.stderr[-500:]
    return json.loads(p.stdout.strip().splitlines()[-1])


def test_importing_the_cli_and_building_the_parser_loads_no_kiro_module(tmp_path):
    assert probe(["--help"], tmp_path)["kiro"] == []


@pytest.mark.parametrize("argv", [
    ["run-state-verify", "--state-root", "does-not-exist", "--package", "aidlc"],
    ["run-targets-verify", "--decision", "d.json", "--plan", "p.json", "--scheduled-definition", "s.json", "--analyze-dir", "a"],
    ["run-state-decide", "--plan", "p.json", "--state-root", "nowhere"],
])
def test_default_aidlc_commands_never_import_a_kiro_module(argv, tmp_path):
    assert probe(argv, tmp_path)["kiro"] == []


def test_only_the_explicit_kiro_run_command_imports_kiro_modules(tmp_path):
    r = probe(["kiro-run", "--plan", "missing.json", "--state-root", str(tmp_path / "kiro-s"),
               "--scheduled-definition", os.path.join(REPO_ROOT, "docs", "ops", "scheduled-tasks", "kiro.json"), "--manual-run", "--out", str(tmp_path / "o")], tmp_path)
    assert r["rc"] == 2 and "adp.kiro_cli" in r["kiro"]
