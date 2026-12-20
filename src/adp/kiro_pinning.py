"""Phase 2 WP4: non-Git source pin and Kiro input manifest (docs/design/phase-2/wp4/design.md section 1).

A pin describes one received HTTP response: body hash, fetch time and the ETag / Last-Modified validators. The validators
are transport hints. Change detection and identity use the body hash only. Nothing here performs a request or stores text.
Existing Git pinning (adp.pinning) and the AI-DLC input manifest (adp.input_manifest) are not changed.
"""
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

from . import schema
from .util import canonical_json, iso, sha256_bytes, sha256_text

PIN_SCHEMA = "adp-kiro-pin/v1"
MANIFEST_SCHEMA = "adp-kiro-input-manifest/v1"
MANIFEST_SCHEMA_FILE = "kiro-input-manifest.schema.json"
HASH_BASIS = "RAW_BODY_BYTES"
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")
_TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]")
MAX_VALIDATOR_CHARS = 256

UNCHANGED, VALIDATORS_CHANGED_CONTENT_SAME = "UNCHANGED", "VALIDATORS_CHANGED_CONTENT_SAME"
CONTENT_CHANGED, CONTENT_CHANGED_VALIDATORS_SAME = "CONTENT_CHANGED", "CONTENT_CHANGED_VALIDATORS_SAME"


class KiroPinError(ValueError):
    pass


def _validator(value, name):
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip() or len(value) > MAX_VALIDATOR_CHARS or _CTRL_RE.search(value):
        raise KiroPinError("%s must be a printable string of at most %d characters" % (name, MAX_VALIDATOR_CHARS))
    return value.strip()


def _check_url(url):
    p = urlsplit(url) if isinstance(url, str) else None
    if p is None or p.scheme != "https" or not p.hostname or p.username or p.password or p.fragment or p.query or "?" in url or _CTRL_RE.search(url):
        raise KiroPinError("url must be https without credentials, query string or fragment")
    return url


def parse_last_modified(value):
    """HTTP-date to UTC ISO string, or None when it does not parse. The original string is kept in the pin."""
    try:
        dt = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    if dt is None or dt.tzinfo is None:
        return None
    return iso(dt.astimezone(timezone.utc))


def pin_response(source_id, url, body, fetched_at, etag=None, last_modified=None, http_status=200):
    """Pin one response. `body` is bytes (or str, encoded as UTF-8). `fetched_at` is a datetime or a UTC ISO string."""
    if not isinstance(source_id, str) or not source_id:
        raise KiroPinError("source_id required")
    if isinstance(body, str):
        body = body.encode("utf-8")
    if not isinstance(body, (bytes, bytearray)):
        raise KiroPinError("body must be bytes")
    if isinstance(fetched_at, datetime):
        fetched_at = iso(fetched_at)
    if not isinstance(fetched_at, str) or not _TS_RE.match(fetched_at):
        raise KiroPinError("fetched_at must be UTC YYYY-MM-DDTHH:MM:SSZ")
    if not isinstance(http_status, int) or isinstance(http_status, bool) or not 200 <= http_status <= 299:
        raise KiroPinError("only 2xx responses are pinned")
    last_modified = _validator(last_modified, "last_modified")
    if last_modified is not None and parse_last_modified(last_modified) is None:
        raise KiroPinError("last_modified is not an HTTP-date")
    return {"schema_version": PIN_SCHEMA, "source_id": source_id, "url": _check_url(url),
            "content_sha256": sha256_bytes(bytes(body)), "hash_basis": HASH_BASIS, "byte_length": len(body),
            "fetched_at": fetched_at, "etag": _validator(etag, "etag"), "last_modified": last_modified,
            "http_status": http_status}


def verify_pin(pin):
    """Returns a list of (code, detail). Empty means the pin is well formed."""
    errs = []
    if not isinstance(pin, dict) or pin.get("schema_version") != PIN_SCHEMA:
        return [("PIN_SCHEMA", "schema_version")]
    for k in ("source_id", "url", "content_sha256", "fetched_at", "hash_basis", "byte_length", "http_status"):
        if k not in pin:
            errs.append(("PIN_FIELD_MISSING", k))
    if errs:
        return errs
    try:
        _check_url(pin["url"])
    except KiroPinError as e:
        errs.append(("PIN_URL", str(e)))
    if not isinstance(pin["content_sha256"], str) or not _SHA_RE.match(pin["content_sha256"]):
        errs.append(("PIN_HASH", "content_sha256"))
    if pin["hash_basis"] != HASH_BASIS:
        errs.append(("PIN_HASH_BASIS", str(pin["hash_basis"])[:40]))
    if not isinstance(pin["fetched_at"], str) or not _TS_RE.match(pin["fetched_at"]):
        errs.append(("PIN_FETCHED_AT", "fetched_at"))
    for k in ("etag", "last_modified"):
        try:
            _validator(pin.get(k), k)
        except KiroPinError as e:
            errs.append(("PIN_VALIDATOR", str(e)))
    if pin.get("last_modified") is not None and parse_last_modified(pin["last_modified"]) is None:
        errs.append(("PIN_VALIDATOR", "last_modified is not an HTTP-date"))
    return errs


def verify_body(pin, body):
    """True when `body` is exactly the pinned content."""
    if isinstance(body, str):
        body = body.encode("utf-8")
    return not verify_pin(pin) and sha256_bytes(bytes(body)) == pin["content_sha256"] and len(body) == pin["byte_length"]


def conditional_headers(pin):
    """Headers for a later conditional request. No request is made here."""
    h = {}
    if pin.get("etag"):
        h["If-None-Match"] = pin["etag"]
    if pin.get("last_modified"):
        h["If-Modified-Since"] = pin["last_modified"]
    return h


def compare(old, new):
    """Change classification between two pins of the same source and url. The content hash decides; validators never do."""
    if (old["source_id"], old["url"]) != (new["source_id"], new["url"]):
        raise KiroPinError("pins are for different sources or urls")
    same_hash = old["content_sha256"] == new["content_sha256"]
    same_validators = (old.get("etag"), old.get("last_modified")) == (new.get("etag"), new.get("last_modified"))
    if same_hash:
        return UNCHANGED if same_validators else VALIDATORS_CHANGED_CONTENT_SAME
    return CONTENT_CHANGED_VALIDATORS_SAME if same_validators and (old.get("etag") or old.get("last_modified")) else CONTENT_CHANGED


def to_web_pin(pin):
    """The three fields of the existing non-Git pin contract (adp.pinning.NON_GIT_REQUIRED)."""
    return {"url": pin["url"], "retrieved_at": pin["fetched_at"], "content_sha256": pin["content_sha256"]}


# ----------------------------------------------------------------------------------------------------- manifest

def manifest_sha256(manifest):
    return sha256_text(canonical_json({k: v for k, v in manifest.items() if k != "manifest_sha256"}))


def build_manifest(package, pins, generated_at):
    """Input manifest over pins, sorted by (source_id, url). Two pins of one (source_id, url) are refused."""
    pins = list(pins)
    for p in pins:
        errs = verify_pin(p)
        if errs:
            raise KiroPinError("invalid pin: %s" % errs[0][0])
    keys = [(p["source_id"], p["url"]) for p in pins]
    if len(keys) != len(set(keys)):
        raise KiroPinError("duplicate pin for one source and url")
    if isinstance(generated_at, datetime):
        generated_at = iso(generated_at)
    m = {"schema_version": MANIFEST_SCHEMA, "package": package, "generated_at": generated_at,
         "inputs": sorted(pins, key=lambda p: (p["source_id"], p["url"])),
         "inputs_sha256": sha256_text(canonical_json(sorted(pins, key=lambda p: (p["source_id"], p["url"]))))}
    m["manifest_sha256"] = manifest_sha256(m)
    return m


def verify_manifest(m):
    """Schema, per-pin checks, order, duplicates and both self hashes. Returns [(code, detail)]."""
    errs = [("MANIFEST_SCHEMA", e) for e in schema.validate(m, MANIFEST_SCHEMA_FILE)]
    if errs:
        return errs
    for p in m["inputs"]:
        for code, d in verify_pin(p):
            errs.append((code, "%s: %s" % (p.get("source_id"), d)))
    keys = [(p["source_id"], p["url"]) for p in m["inputs"]]
    if keys != sorted(keys):
        errs.append(("MANIFEST_ORDER", "inputs must be sorted by source_id and url"))
    if len(keys) != len(set(keys)):
        errs.append(("MANIFEST_DUPLICATE", "duplicate source_id and url"))
    if m["inputs_sha256"] != sha256_text(canonical_json(m["inputs"])):
        errs.append(("MANIFEST_INPUTS_HASH", "inputs_sha256"))
    if m["manifest_sha256"] != manifest_sha256(m):
        errs.append(("MANIFEST_HASH", "manifest_sha256"))
    return errs
