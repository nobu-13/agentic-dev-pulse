"""Test helpers: a local HTTP server and small synthetic fixtures (no official text)."""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import adp_common as C  # noqa: E402,F401
import collect  # noqa: E402,F401
import quality_gate  # noqa: E402,F401

COMMIT = "a" * 40


class Server:
    """routes: path -> dict(status=200, headers={}, body=str|bytes, delay=0)"""

    def __init__(self, routes):
        routes_ref = routes

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                r = routes_ref.get(self.path.split("?")[0])
                if r is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                time.sleep(r.get("delay", 0))
                body = r.get("body", "")
                body = body.encode("utf-8") if isinstance(body, str) else body
                self.send_response(r.get("status", 200))
                for k, v in r.get("headers", {}).items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # client gave up (timeout test)

            def log_message(self, *a):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=lambda: self.httpd.serve_forever(poll_interval=0.02), daemon=True)

    @property
    def base(self):
        return "http://127.0.0.1:%d" % self.httpd.server_address[1]

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *a):
        self.httpd.shutdown()
        self.httpd.server_close()


def kiro_html(date="March 3, 2027", title="Synthetic Release Title", badge="9.9.9", cats="CLI",
              body="<p>Synthetic body: adds feature X and fixes Y. See <code>/foo</code>.</p>",
              time_attr=None, with_article=True, with_h1=True, with_body=True):
    time_el = ""
    if date is not None:
        time_el = '<time%s>%s</time>' % (' datetime="%s"' % time_attr if time_attr else "", date)
    cat = ' data-content-categories="%s"' % cats if cats is not None else ""
    inner = '<span hidden="" data-page-context=""%s></span>%s' % (cat, time_el)
    if with_h1:
        inner += '<div><h1>%s</h1><span>%s</span></div>' % (title, badge)
    if with_body:
        inner += '<div class="changelog prose">%s</div>' % body
    art = "<article>%s</article>" % inner if with_article else "<div>%s</div>" % inner
    return ('<!DOCTYPE html><html><head><title>%s - Site</title><link rel="canonical" href="https://example.invalid/c/"/>'
            '<meta property="og:title" content="%s"/></head><body>%s</body></html>') % (title, title, art)


def release_json(tag="v9.9.9-preview.1", prerelease=True, draft=False, body=None, published="2027-03-03T10:11:12Z",
                 updated="2027-03-04T00:00:00Z", name="Synthetic Release"):
    if body is None:
        body = ("Merged:\n- fix(a): something (#12)\n- fix(b): other (#34)\n\nSource commit: org/repo@%s\n" % COMMIT)
    return json.dumps({"tag_name": tag, "name": name, "html_url": "https://example.invalid/r/" + tag,
                       "published_at": published, "created_at": published, "updated_at": updated,
                       "prerelease": prerelease, "draft": draft, "body": body, "target_commitish": COMMIT})


class Workdir:
    def setUpWork(self):
        self.work = tempfile.mkdtemp(prefix="adp-test-")

    def tearDownWork(self):
        for root, dirs, files in os.walk(self.work):
            os.chmod(root, 0o700)
        shutil.rmtree(self.work, ignore_errors=True)
