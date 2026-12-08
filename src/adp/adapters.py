"""Adapters: fetch and parse one source into candidates. No network code lives here except GhApiClient.

Every request goes through EndpointGuard, which rejects anything outside the registry `endpoints`.
Raw and normalized text stay on the Candidate object (in memory) and are written only by PrivateStore.
"""
import base64
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlsplit

from .util import canonical_json, canonical_key, make_update_id, normalize_text, sha256_bytes, sha256_text


class AdapterError(Exception):
    """kind: ENDPOINT_NOT_ALLOWED, HTTP_ERROR, ACCESS_RESTRICTED, PARSE_ERROR, NETWORK, CLIENT_REFUSED, SOURCE_NOT_ALLOWED."""

    def __init__(self, kind, message_code, http_status=None):
        super().__init__("%s/%s" % (kind, message_code))
        self.kind, self.message_code, self.http_status = kind, message_code, http_status


@dataclass
class Response:
    status: int
    body: bytes = b""
    headers: dict = field(default_factory=dict)

    def json(self):
        try:
            return json.loads(self.body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise AdapterError("PARSE_ERROR", "INVALID_JSON", self.status)


@dataclass
class Candidate:
    update_id: str
    kind: str
    source_id: str
    canonical_key: str
    url: str
    title: str
    version: Optional[str]
    published: Optional[str]
    content_sha256: str
    raw_sha256: Optional[str]
    release_status: str = "unknown"
    origin: str = "AUTO"
    http_status: Optional[int] = None
    text: str = field(default="", repr=False)  # private: never serialized into public outputs

    def public(self):
        """Identifiers and hashes only."""
        return {"update_id": self.update_id, "kind": self.kind, "source_id": self.source_id,
                "canonical_key": self.canonical_key, "url": self.url, "version": self.version,
                "published": self.published, "content_sha256": self.content_sha256,
                "release_status": self.release_status, "origin": self.origin}


@dataclass
class AdapterResult:
    source_id: str
    candidates: list
    requests: list


def _path_only(endpoint):
    return endpoint.split("?", 1)[0].split("#", 1)[0]


class EndpointGuard:
    """Wraps a client. Only exact registry endpoints (query string ignored) may be requested."""

    def __init__(self, client, source):
        self.client, self.source = client, source
        self.allowed = {_path_only(e) for e in source["endpoints"]}
        self.requests = []
        self.max_requests = source["rate_limit"]["self_imposed"]["max_requests_per_run"]

    def get(self, endpoint):
        if _path_only(endpoint) not in self.allowed:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", "ENDPOINT_NOT_IN_REGISTRY")
        if len(self.requests) >= self.max_requests:
            raise AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXCEEDED")
        self.requests.append(_path_only(endpoint))
        resp = self.client.get(endpoint)
        if resp.status in (403, 429):
            raise AdapterError("ACCESS_RESTRICTED", "HTTP_%d" % resp.status, resp.status)
        if resp.status >= 400 or resp.status < 200:
            raise AdapterError("HTTP_ERROR", "HTTP_%d" % resp.status, resp.status)
        return resp


class GhApiClient:
    """Production client: `gh api` REST only (GET). GraphQL is refused. The runner is injectable for tests."""

    def __init__(self, runner=None):
        self.runner = runner or self._run

    @staticmethod
    def _run(args):
        p = subprocess.run(args, capture_output=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def get(self, endpoint):
        ep = endpoint.lstrip("/")
        if "graphql" in ep.lower() or ep.startswith("http") or ".." in ep or not re.match(r"^[A-Za-z0-9._/%?=&-]+$", ep):
            raise AdapterError("CLIENT_REFUSED", "ONLY_REST_PATHS")
        code, out, err = self.runner(["gh", "api", "--method", "GET", ep])
        if code == 0:
            return Response(200, out)
        m = re.search(rb"HTTP (\d{3})", err or b"")
        status = int(m.group(1)) if m else 0
        if status == 0:
            raise AdapterError("NETWORK", "GH_API_FAILED")
        return Response(status, b"")


# ----------------------------------------------------------------------- GitHub

PRERELEASE_TAG_RE = re.compile(r"^v?\d+(\.\d+){1,3}-[0-9A-Za-z][0-9A-Za-z.-]*$")


def _day(ts):
    return ts[:10] if isinstance(ts, str) and re.match(r"^\d{4}-\d{2}-\d{2}", ts) else None


class GitHubAdapter:
    """Parses GitHub REST list/content responses. Release bodies and issue text are never read."""

    def __init__(self, client):
        self.client = client

    def fetch(self, source):
        guard = EndpointGuard(self.client, source)
        cands = []
        for ep in source["endpoints"]:
            p = _path_only(ep)
            resp = guard.get(ep)
            repo = "/".join(p.split("/")[1:3])
            if p.endswith("/tags"):
                cands += self._tags(source, repo, resp)
            elif p.endswith("/releases"):
                cands += self._releases(source, repo, resp)
            elif "/contents/" in p:
                cands.append(self._file(source, repo, p, resp))
            else:
                raise AdapterError("PARSE_ERROR", "UNSUPPORTED_ENDPOINT_SHAPE")
        return AdapterResult(source["source_id"], cands, list(guard.requests))

    def _tags(self, source, repo, resp):
        data = resp.json()
        if not isinstance(data, list):
            raise AdapterError("PARSE_ERROR", "EXPECTED_LIST", resp.status)
        out = []
        for t in data:
            try:
                name, sha = t["name"], t["commit"]["sha"]
            except (KeyError, TypeError):
                raise AdapterError("PARSE_ERROR", "TAG_SHAPE", resp.status)
            url = "https://github.com/%s/releases/tag/%s" % (repo, name)
            h = sha256_text(canonical_json({"name": name, "commit": sha}))
            # A semver pre-release suffix (v1.2.3-rc.1, -preview.2026...) marks a tag-only prerelease (INFERENCE from the name).
            status = "prerelease" if PRERELEASE_TAG_RE.match(name) else "unknown"
            out.append(Candidate(make_update_id(source["package_id"], "tag", name), "tag", source["source_id"],
                                 canonical_key(url), url, name, name, None, h, sha256_bytes(resp.body), status,
                                 "AUTO", resp.status))
        return out

    def _releases(self, source, repo, resp):
        data = resp.json()
        if not isinstance(data, list):
            raise AdapterError("PARSE_ERROR", "EXPECTED_LIST", resp.status)
        out = []
        for r in data:
            try:
                tag = r["tag_name"]
                url = r["html_url"]
                draft, pre = bool(r.get("draft")), bool(r.get("prerelease"))
            except (KeyError, TypeError):
                raise AdapterError("PARSE_ERROR", "RELEASE_SHAPE", resp.status)
            meta = {"tag_name": tag, "published_at": r.get("published_at"), "prerelease": pre, "draft": draft, "html_url": url}
            status = "draft" if draft else ("prerelease" if pre else "stable")
            out.append(Candidate(make_update_id(source["package_id"], "release", tag), "release", source["source_id"],
                                 canonical_key(url), url, r.get("name") or tag, tag, _day(r.get("published_at")),
                                 sha256_text(canonical_json(meta)), sha256_bytes(resp.body), status, "AUTO", resp.status))
        return out

    def _file(self, source, repo, path, resp):
        d = resp.json()
        try:
            raw = base64.b64decode(d["content"])
            text = normalize_text(raw.decode("utf-8"))
            html_url = d["html_url"]
            name = d["path"]
        except (KeyError, TypeError, ValueError):
            raise AdapterError("PARSE_ERROR", "FILE_SHAPE", resp.status)
        return Candidate(make_update_id(source["package_id"], "file", name), "file", source["source_id"],
                         canonical_key(html_url), html_url, name, None, None, sha256_text(text), sha256_bytes(raw),
                         "unknown", "AUTO", resp.status, text)


# ----------------------------------------------------------------------- manual

class ManualAdapter:
    """Human-entered entries. origin=MANUAL. No network. Allowed only where the registry permits manual registration."""

    def __init__(self, entries):
        self.entries = entries

    def fetch(self, source):
        if not source["manual_registration"]["allowed"]:
            raise AdapterError("SOURCE_NOT_ALLOWED", "MANUAL_NOT_ALLOWED")
        out = []
        for e in self.entries:
            try:
                url, title, text = e["url"], e["title"], e["text"]
            except KeyError:
                raise AdapterError("PARSE_ERROR", "MANUAL_ENTRY_SHAPE")
            if not re.match(r"^https?://", url):
                raise AdapterError("PARSE_ERROR", "MANUAL_URL")
            norm = normalize_text(text)
            key = e.get("key") or urlsplit(url).path
            out.append(Candidate(make_update_id(source["package_id"], "manual", key), "manual", source["source_id"],
                                 canonical_key(url), url, title, e.get("version"), e.get("published"),
                                 sha256_text(norm), None, e.get("release_status", "unknown"), "MANUAL", None, norm))
        return AdapterResult(source["source_id"], out, [])


# ----------------------------------------------------------------------- feed (synthetic only)

SYNTHETIC_HOST_SUFFIXES = (".invalid", ".example", ".test")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


class FeedAdapter:
    """RSS 2.0 and Atom parser. SYNTHETIC ONLY in Phase 1: refuses any endpoint whose host is not a reserved
    synthetic host, so it cannot be pointed at a real site (the Kiro official feeds stay disabled)."""

    def __init__(self, client):
        self.client = client

    def fetch(self, source):
        for ep in source["endpoints"]:
            host = (urlsplit(ep).hostname or "").lower()
            if not host.endswith(SYNTHETIC_HOST_SUFFIXES):
                raise AdapterError("SOURCE_NOT_ALLOWED", "FEED_ADAPTER_SYNTHETIC_ONLY")
        guard = EndpointGuard(self.client, source)
        cands = []
        for ep in source["endpoints"]:
            resp = guard.get(ep)
            cands += self._parse(source, resp)
        return AdapterResult(source["source_id"], cands, list(guard.requests))

    def _parse(self, source, resp):
        body = resp.body
        if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
            raise AdapterError("PARSE_ERROR", "DTD_NOT_ALLOWED", resp.status)
        try:
            root = ET.fromstring(body)
        except ET.ParseError:
            raise AdapterError("PARSE_ERROR", "INVALID_XML", resp.status)
        kind = _local(root.tag)
        if kind == "rss":
            items = [i for ch in root for i in ch if _local(i.tag) == "item"]
        elif kind == "feed":
            items = [i for i in root if _local(i.tag) == "entry"]
        else:
            raise AdapterError("PARSE_ERROR", "NOT_A_FEED", resp.status)
        out = []
        for it in items:
            f = {}
            for ch in it:
                n = _local(ch.tag)
                if n == "link":
                    f.setdefault("link", ch.get("href") or (ch.text or "").strip())
                elif n in ("title", "guid", "id", "pubDate", "updated", "published", "description", "summary"):
                    f[n] = (ch.text or "").strip()
            link = f.get("link")
            if not link or not re.match(r"^https?://", link) or not f.get("title"):
                raise AdapterError("PARSE_ERROR", "ENTRY_SHAPE", resp.status)
            text = normalize_text(f.get("description") or f.get("summary") or "")
            key = urlsplit(link).path
            date = f.get("published") or f.get("updated") or f.get("pubDate")
            out.append(Candidate(make_update_id(source["package_id"], "feed", key), "feed", source["source_id"],
                                 canonical_key(link), link, f["title"], None, _day(date),
                                 sha256_text(canonical_json({"title": f["title"], "text": text})),
                                 sha256_bytes(body), "unknown", "AUTO", resp.status, text))
        return out
