"""Shared helpers. Standard library only."""
import hashlib
import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO_ROOT / "schemas"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
UPDATE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,119}$")
ISO_Z_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value):
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_text(text):
    return sha256_bytes(text.encode("utf-8"))


def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def normalize_text(text):
    """NFC, LF line ends, no trailing spaces, at most one blank line in a row."""
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [ln.rstrip() for ln in text.split("\n")]
    out, blank = [], 0
    for ln in lines:
        blank = blank + 1 if not ln else 0
        if blank <= 1:
            out.append(ln)
    return "\n".join(out).strip()


def slug(value):
    return re.sub(r"[^a-z0-9._]+", "-", str(value).lower()).strip("-")


def make_update_id(package, kind, key):
    uid = "%s-%s-%s" % (package, kind, slug(key))
    if not UPDATE_ID_RE.match(uid):
        raise ValueError("invalid update id: %r" % uid)
    return uid


def content8(content_sha256):
    if not SHA256_RE.match(content_sha256 or ""):
        raise ValueError("invalid content_sha256")
    return content_sha256[:8]


def canonical_key(url):
    """Lower-case host, no fragment, no utm_* parameters, no trailing slash."""
    from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
    p = urlsplit(url)
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not k.startswith("utm_")]
    path = p.path.rstrip("/")
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), path, urlencode(q), ""))


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def is_inside_git_repo(path):
    cur = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            return True
        parent = os.path.dirname(cur)
        if parent == cur:
            return False
        cur = parent


def ensure_outside_repo(path):
    if is_inside_git_repo(path):
        raise ValueError("private temp root must be outside any git repository")


def branch_name(update_id, content_sha256):
    """Delivery branch is a pure function of (update_id, content8)."""
    return "adp/%s/%s" % (update_id, content8(content_sha256))
