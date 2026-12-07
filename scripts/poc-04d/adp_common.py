"""Shared helpers for POC-04D. Python standard library only."""
import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_ID_RE = re.compile(r"^\d{8}T\d{6}Z-[0-9a-f]{8}$")
UPDATE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,119}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def utc_now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_text(text):
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def new_run_id(now=None):
    return (now or utc_now()).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(4)


def load_registry(path=None):
    with open(path or os.path.join(HERE, "registry.json"), encoding="utf-8") as f:
        return json.load(f)


def slug(value):
    return re.sub(r"[^a-z0-9._]+", "-", value.lower()).strip("-")


def make_update_id(product, source_type, key, registry=None):
    """Stable ID from product + source kind + canonical source key.

    The key is a URL path or release tag, never a title or body, so edits to
    the article keep the same ID (and the same Discussion association).
    """
    reg = registry or load_registry()
    try:
        prefix = reg["update_id_prefix"][product]
        kind = reg["update_id_kind"][source_type]
    except KeyError as e:
        raise ValueError("unknown product/source_type: %s" % e)
    uid = "%s-%s-%s" % (prefix, kind, slug(key))
    if not UPDATE_ID_RE.match(uid):
        raise ValueError("invalid update id: %r" % uid)
    return uid


def ensure_outside_repo(path):
    """Refuse a private run root that sits inside any git working tree."""
    cur = os.path.realpath(path)
    while True:
        if os.path.exists(os.path.join(cur, ".git")):
            raise ValueError("run root must be outside any git repository: %s" % path)
        parent = os.path.dirname(cur)
        if parent == cur:
            return
        cur = parent


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def select_view(updates, view, value=None):
    """Single data source, three views.

    overview: every update. product: all updates of a product (including
    unclassified ones). category: (product, category) in primary or related.
    """
    if view == "overview":
        return list(updates)
    if view == "product":
        return [u for u in updates if u.get("product") == value]
    if view == "category":
        product, category = value
        return [
            u for u in updates
            if u.get("product") == product
            and category in ([u.get("primary_category")] + list(u.get("related_categories") or []))
        ]
    raise ValueError("unknown view: %s" % view)
