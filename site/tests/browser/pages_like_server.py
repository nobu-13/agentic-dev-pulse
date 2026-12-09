#!/usr/bin/env python3
"""Static server that behaves like GitHub Pages for unknown paths (stdlib only, local use).

usage: pages_like_server.py <parent dir> <port> [mount]
Serves <parent dir>. Unknown paths under /<mount>/ (default agentic-dev-pulse) return <parent dir>/<mount>/404.html with status 404.
"""
import http.server
import os
import sys

ROOT = os.path.abspath(sys.argv[1])
PORT = int(sys.argv[2])
MOUNT = sys.argv[3] if len(sys.argv) > 3 else "agentic-dev-pulse"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)

    def send_error(self, code, message=None, explain=None):
        page = os.path.join(ROOT, MOUNT, "404.html")
        if code == 404 and self.path.startswith(f"/{MOUNT}/") and os.path.isfile(page):
            body = open(page, "rb").read()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
