#!/usr/bin/env python3
"""Offline probe of `gh api` request behavior (WP8-B FEAT-001). Not part of pytest.

Starts a fake HTTP server on a Unix socket inside a temp dir, builds a throwaway
GH_CONFIG_DIR whose config.yml sets `http_unix_socket` so that gh dials that
socket for every request, and runs `gh api --method GET [-i] ...` against it.
GH_HOST is "localhost" (gh uses plain http for it), GH_ENTERPRISE_TOKEN is a
dummy value. Proxy variables are removed for the child and NO_PROXY is set. The
real gh config and token are never read; no non-local request is made.

Usage: python3 scripts/wp8b_gh_behavior_probe.py [--gh PATH] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import socketserver
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler

# The mise shim `gh` is a sandbox wrapper script that overrides GH_HOST and
# GH_ENTERPRISE_TOKEN with gateway values. The probe therefore refuses wrapper
# scripts and runs the real Go binary (gh.real) so only the dummy token is used.
DEFAULT_GH = "/root/.local/share/mise/installs/github-cli/2.95.0/gh_2.95.0_linux_amd64/bin/gh.real"
DUMMY_TOKEN = "dummy-token-not-real-0000"
OTHER_HOST = "other.invalid"

LOG: list[dict] = []
LOCK = threading.Lock()


def _scenario(path: str) -> str:
    # gh may prefix /api/v3 for non-github.com hosts; strip it for routing.
    p = path.split("?", 1)[0]
    if p.startswith("/api/v3"):
        p = p[len("/api/v3"):]
    return p


def _classify_auth(value):
    if not value:
        return "none"
    return "dummy" if DUMMY_TOKEN in value else "OTHER"


def refuse_reason(path):
    """None when `path` may be executed, else why not. The basename must be exactly `gh.real` and the file must be an ELF binary (not a wrapper
    script, not a mise shim): the PATH `gh` wrapper replaces the dummy token with a real credential. Never executes the file."""
    if os.path.basename(path) != "gh.real":
        return "basename must be exactly gh.real"
    try:
        if not _is_binary(path):
            return "not an ELF binary (script or shim)"
    except OSError:
        return "cannot be read"
    return None


def _is_binary(path):
    with open(path, "rb") as f:
        return f.read(4) == b"\x7fELF"


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):  # silence
        pass

    def _send(self, code, body=b'{"ok":true}', headers=None):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        with LOCK:
            LOG.append({"path": self.path, "host": self.headers.get("Host"),
                        # Never keep the raw credential; record only its classification.
                        "auth": _classify_auth(self.headers.get("Authorization")),
                        "inm": self.headers.get("If-None-Match"),
                        "method": "GET"})
        p = _scenario(self.path)
        if p == "/repos/x/y/ok":
            return self._send(200)
        if p == "/repos/x/y/link":
            return self._send(200, b"[1]", {"Link": '<http://localhost/repos/x/y/link?page=2>; rel="next"'})
        if p == "/repos/x/y/dest":
            return self._send(200, b'{"dest":true}')
        if p.startswith("/repos/x/y/redir-"):
            kind = p.rsplit("-", 1)[1]
            code, where = kind.split("_")[0], kind.split("_")[1] if "_" in kind else "same"
            target = "/repos/x/y/dest" if where == "same" else f"http://{OTHER_HOST}/repos/x/y/dest"
            return self._send(int(code), b"", {"Location": target})
        if p == "/repos/x/y/304":
            return self._send(304, b"", {"ETag": '"abc"'})
        if p == "/repos/x/y/403":
            return self._send(403, b'{"message":"forbidden"}', {"X-RateLimit-Remaining": "0"})
        if p == "/repos/x/y/429":
            return self._send(429, b'{"message":"slow down"}', {"Retry-After": "1"})
        if p.startswith("/repos/x/y/5"):
            return self._send(int(p[-3:]), b'{"message":"server"}')
        if p == "/repos/x/y/reset":
            self.connection.setsockopt(__import__("socket").SOL_SOCKET, __import__("socket").SO_LINGER,
                                       b"\x01\x00\x00\x00\x00\x00\x00\x00")
            self.connection.close()
            self.close_connection = True
            return
        return self._send(404, b'{"message":"nf"}')


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True

    def get_request(self):
        req, _ = super().get_request()
        return req, ("local", 0)


def run_gh(gh, cfg, args, debug=False, timeout=60):
    env = {k: v for k, v in os.environ.items()
           if k.lower() not in ("https_proxy", "http_proxy", "all_proxy", "no_proxy")
           and not k.startswith(("GH_", "GITHUB_"))}
    env.update({"GH_CONFIG_DIR": cfg, "GH_HOST": "localhost", "GH_ENTERPRISE_TOKEN": DUMMY_TOKEN,
                "NO_PROXY": "*", "no_proxy": "*", "GH_NO_UPDATE_NOTIFIER": "1",
                "GH_PROMPT_DISABLED": "1", "HOME": cfg, "XDG_CONFIG_HOME": cfg})
    if debug:
        env["GH_DEBUG"] = "api"
    try:
        r = subprocess.run([gh, "api", "--method", "GET", *args], env=env, capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -9, "", "TIMEOUT"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gh", default=DEFAULT_GH)
    ap.add_argument("--json", action="store_true")
    ns = ap.parse_args(argv)
    gh = os.path.realpath(ns.gh)
    why = refuse_reason(gh)
    if why or os.path.basename(ns.gh) != "gh.real":
        print(f"refusing to run gh: {why or 'the given path must be named gh.real'}: {gh}", file=sys.stderr)
        return 2
    ns.gh = gh
    tmp = tempfile.mkdtemp(prefix="adp-ghprobe-", dir="/tmp")
    sock = os.path.join(tmp, "s.sock")
    cfg = os.path.join(tmp, "cfg")
    os.makedirs(cfg)
    with open(os.path.join(cfg, "config.yml"), "w") as f:
        f.write(f"version: 1\nhttp_unix_socket: {sock}\nprompt: disabled\n")
    with open(os.path.join(cfg, "hosts.yml"), "w") as f:
        f.write("localhost:\n    user: dummy\n    git_protocol: https\n")
    srv = Server(sock, Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    cases = [
        ("200", ["repos/x/y/ok"], False),
        ("200 -i", ["-i", "repos/x/y/ok"], False),
        ("200 Link next (no --paginate)", ["-i", "repos/x/y/link"], False),
        ("301 same host", ["-i", "repos/x/y/redir-301_same"], False),
        ("302 same host", ["-i", "repos/x/y/redir-302_same"], False),
        ("307 same host", ["-i", "repos/x/y/redir-307_same"], False),
        ("308 same host", ["-i", "repos/x/y/redir-308_same"], False),
        ("301 other host", ["-i", "repos/x/y/redir-301_other"], False),
        ("302 other host", ["-i", "repos/x/y/redir-302_other"], False),
        ("307 other host", ["-i", "repos/x/y/redir-307_other"], False),
        ("308 other host", ["-i", "repos/x/y/redir-308_other"], False),
        ("304 If-None-Match", ["-i", "-H", 'If-None-Match: "abc"', "repos/x/y/304"], False),
        ("403", ["-i", "repos/x/y/403"], False),
        ("429", ["-i", "repos/x/y/429"], False),
        ("500", ["-i", "repos/x/y/500"], False),
        ("502", ["-i", "repos/x/y/502"], False),
        ("503", ["-i", "repos/x/y/503"], False),
        ("connection reset", ["repos/x/y/reset"], False),
        ("GH_DEBUG=api 200", ["repos/x/y/ok"], True),
        ("GH_DEBUG=api 302 same", ["repos/x/y/redir-302_same"], True),
    ]
    rows = []
    try:
        for name, args, dbg in cases:
            with LOCK:
                LOG.clear()
            rc, out, err = run_gh(ns.gh, cfg, args, debug=dbg)
            with LOCK:
                reqs = list(LOG)
            leak = DUMMY_TOKEN in err or DUMMY_TOKEN in out
            rows.append({
                "case": name, "exit": rc, "requests": len(reqs),
                "paths": [r["path"].replace("/api/v3", "") for r in reqs],
                "hosts": [r["host"] for r in reqs],
                "auth": [r["auth"] for r in reqs],
                "inm": [r["inm"] for r in reqs],
                "status_line_count": sum(1 for l in out.splitlines() if l.startswith("HTTP/")),
                "stdout_first": out.splitlines()[0] if out else "",
                "stderr": err.strip().replace(DUMMY_TOKEN, "<TOKEN>")[:600],
                "token_in_output": leak,
                "debug_requests": (sum(1 for l in err.splitlines() if l.startswith("* Request to ")) if dbg else None),
                "debug_auth_redacted": (all("\u2588" in l for l in err.splitlines()
                                            if l.startswith("> Authorization")) if dbg else None),
            })
    finally:
        srv.shutdown()
        srv.server_close()
        shutil.rmtree(tmp, ignore_errors=True)
    if ns.json:
        print(json.dumps(rows, indent=1))
    else:
        print("| case | exit | server reqs | hosts | auth per req | -i status line | token leaked | debug reqs | stderr |")
        print("|---|---|---|---|---|---|---|---|---|")
        for r in rows:
            print(f"| {r['case']} | {r['exit']} | {r['requests']} | {','.join(map(str, r['hosts']))} | "
                  f"{','.join(r['auth'])} | {r['stdout_first'] if r['stdout_first'].startswith('HTTP/') else '-'} | "
                  f"{r['token_in_output']} | {r['debug_requests'] if r['debug_requests'] is not None else '-'} | "
                  f"{r['stderr'][:150].replace(chr(10), ' / ')} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
