"""WP8-B: the offline gh probe refuses any binary that is not `gh.real` (ELF). Nothing is executed here."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import wp8b_gh_behavior_probe as PR  # noqa: E402


def _file(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data)
    return str(p)


def test_only_an_elf_named_gh_real_is_accepted(tmp_path):
    assert PR.refuse_reason(_file(tmp_path, "gh.real", b"\x7fELF\x02\x01")) is None
    assert "gh.real" in PR.refuse_reason(_file(tmp_path, "gh", b"\x7fELF\x02\x01"))
    assert "gh.real" in PR.refuse_reason(_file(tmp_path, "gh.real.bak", b"\x7fELF\x02\x01"))
    assert "ELF" in PR.refuse_reason(_file(tmp_path, "gh.real", b"#!/bin/sh\nexec gh.real\n"))
    assert PR.refuse_reason(str(tmp_path / "missing" / "gh.real")) is not None


def test_main_refuses_wrapper_shim_and_wrongly_named_paths_without_running_them(tmp_path, capsys, monkeypatch):
    import subprocess
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("gh must not run")))
    for name, data in (("gh", b"#!/bin/sh\n"), ("gh.real", b"#!/bin/sh\n"), ("gh", b"\x7fELF\x02\x01")):
        d = tmp_path / name.replace(".", "_") / str(len(data))
        d.mkdir(parents=True)
        assert PR.main(["--gh", _file(d, name, data)]) == 2
    assert "refusing to run gh" in capsys.readouterr().err


def test_a_symlink_named_gh_real_to_a_script_or_other_name_is_refused(tmp_path):
    real = _file(tmp_path, "gh", b"\x7fELF\x02\x01")
    link = tmp_path / "gh.real"
    os.symlink(real, link)
    assert PR.main(["--gh", str(link)]) == 2


def test_the_mise_shim_and_the_wrapper_path_strings_are_refused_even_as_elf_files(tmp_path):
    """Paths shaped like the mise shim and the wrapper install dir (fake files in a temp dir, never executed)."""
    for rel in ("mise/shims/gh", "mise/installs/github-cli/2.95.0/gh_2.95.0_linux_amd64/bin/gh"):
        d = tmp_path / rel
        d.parent.mkdir(parents=True)
        for data in (b"#!/bin/sh\nexec gh.real\n", b"\x7fELF\x02\x01"):
            d.write_bytes(data)
            assert "gh.real" in PR.refuse_reason(str(d))
            assert PR.main(["--gh", str(d)]) == 2


def test_the_probe_child_env_drops_every_gh_and_github_variable_and_carries_only_the_dummy_token(monkeypatch):
    import subprocess
    seen = {}

    def fake_run(argv, env=None, **kw):
        seen["env"] = env
        return subprocess.CompletedProcess(argv, 0, "", "")
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GH_HOST", "GITHUB_ENTERPRISE_TOKEN", "GH_CONFIG_DIR"):
        monkeypatch.setenv(k, "REAL-LOOKING-VALUE-NOT-A-SECRET")
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.invalid:1")
    monkeypatch.setattr(subprocess, "run", fake_run)
    PR.run_gh("/x/gh.real", "/cfg", ["repos/x/y/ok"])
    env = seen["env"]
    assert env["GH_ENTERPRISE_TOKEN"] == PR.DUMMY_TOKEN and env["GH_HOST"] == "localhost" and env["GH_CONFIG_DIR"] == "/cfg"
    assert not [k for k, v in env.items() if v == "REAL-LOOKING-VALUE-NOT-A-SECRET"]
    assert not [k for k in env if k.startswith(("GH_", "GITHUB_")) and k not in ("GH_CONFIG_DIR", "GH_HOST", "GH_ENTERPRISE_TOKEN", "GH_NO_UPDATE_NOTIFIER", "GH_PROMPT_DISABLED")]
    assert "HTTPS_PROXY" not in env and env["NO_PROXY"] == "*"
