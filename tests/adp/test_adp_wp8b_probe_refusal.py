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
