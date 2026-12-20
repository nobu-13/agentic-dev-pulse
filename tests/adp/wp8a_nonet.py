"""WP8-A: autouse fixture that makes a test fail when Python code in the test process opens a socket, resolves a host or starts a process.
Import `no_real_socket` in a test module.

What it guarantees (each call raises AssertionError):
- sockets: socket.socket (so http.client, ssl and urllib cannot connect), socket.create_connection, getaddrinfo, gethostbyname,
  gethostbyname_ex, gethostbyaddr, getnameinfo;
- processes: subprocess.Popen (which subprocess.run, call, check_call and check_output use), os.system, os.popen, os.posix_spawn,
  os.posix_spawnp, os.fork, os.forkpty, os.execv, os.execve, os.execvp, os.execvpe. A child process (gh, git, curl) is therefore never
  started from Python code in the test process.

What it does NOT guarantee: native extensions or ctypes calling libc directly, code that holds a reference taken before the patch
(`from socket import socket` at import time), `os.spawn*`, `os.exec*` variants not listed, and processes started outside the test
process. Tests that need a subprocess must not use this fixture. Paths that cannot be isolated are not run by the WP8-A tests.
"""
import os
import socket
import subprocess

import pytest


def _boom(what):
    def f(*a, **k):
        raise AssertionError("%s attempted in a synthetic test" % what)
    return f


@pytest.fixture(autouse=True)
def no_real_socket(monkeypatch):
    boom = _boom("real network access")

    class Guard(socket.socket):
        def __init__(self, *a, **k):
            boom()

    class NoPopen:
        def __init__(self, *a, **k):
            _boom("subprocess")()

    monkeypatch.setattr(socket, "socket", Guard)
    for name in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex", "gethostbyaddr", "getnameinfo"):
        monkeypatch.setattr(socket, name, boom)
    monkeypatch.setattr(subprocess, "Popen", NoPopen)
    for name in ("system", "popen", "posix_spawn", "posix_spawnp", "fork", "forkpty", "execv", "execve", "execvp", "execvpe"):
        if hasattr(os, name):
            monkeypatch.setattr(os, name, _boom("process start"))
    yield
