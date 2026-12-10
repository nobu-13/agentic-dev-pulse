"""Deterministic syntax check for external URLs in public records (WP1, F-SEC-01 follow-up). Pure functions, no network, no DNS.

What a pass means: the string is an absolute https URL with a well-formed ASCII host name of at least two labels, no
userinfo, no whitespace or control character (raw or percent-encoded), and no IP literal.

What a pass does NOT mean:
  - HTTPS does not establish that a source is trustworthy, accurate, official or safe. Source trust stays with the Source
    Eligibility registry (eligibility_status, publication_permission) and the Human Gate. This check complements them and
    replaces neither.
  - "The host does not exist" is decided SYNTACTICALLY only (empty host, single label, invalid label, IP literal).
    Whether a syntactically valid host resolves in DNS is NOT_EXECUTED: nothing here touches the network.

Internal routes ("/updates/x"), in-page anchors ("#claim-1") and relative paths are not external URLs. `external_url_problems`
leaves them alone in url-named fields that are not required to be external; `https_url_problem` itself always rejects them.
"""
import re
from urllib.parse import urlsplit

MAX_URL_CHARS = 2048
# C0 controls, DEL, C1 controls, Unicode line/paragraph separators and any whitespace; and their percent-encoded forms.
_CONTROL_RAW = re.compile(r"[\x00-\x20\x7f-\x9f\u2028\u2029\s\\]")
_CONTROL_ENCODED = re.compile(r"%(?:[01][0-9a-f]|7f|[89][0-9a-f])", re.I)
_LABEL = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$", re.I)

# Record fields that must hold an external https URL when present.
REQUIRED_EXTERNAL = ("source_url", "source_references[].url", "evidence_references[].url")


def https_url_problem(value):
    """None when value is a well-formed external https URL, else a short reason string."""
    if not isinstance(value, str) or not value:
        return "not a non-empty string"
    if len(value) > MAX_URL_CHARS:
        return "longer than %d characters" % MAX_URL_CHARS
    if _CONTROL_RAW.search(value):
        return "contains whitespace, a control character or a backslash"
    if _CONTROL_ENCODED.search(value):
        return "contains a percent-encoded control character"
    if value.startswith("//"):
        return "protocol-relative URL"
    try:
        parts = urlsplit(value)
        port = parts.port
        host = parts.hostname
    except ValueError:
        return "malformed URL"
    if not parts.scheme:
        return "no scheme (relative or internal reference)"
    if parts.scheme.lower() != "https":
        return "scheme %s is not https" % parts.scheme.lower()[:20]
    if "@" in parts.netloc:
        return "userinfo in URL"
    if not host:
        return "empty host"
    if port not in (None, 443):
        return "port %s is not allowed" % port
    if not host.isascii() or host.endswith("."):
        return "host is not a plain ASCII host name"
    labels = host.split(".")
    if len(host) > 253 or len(labels) < 2 or not all(_LABEL.match(x) for x in labels):
        return "host is not a valid multi-label host name"
    if labels[-1].isdigit():
        return "host is an IP address or has a numeric top-level label"
    return None


def _is_internal(value):
    """True only for a legitimate internal reference in an optional url field: an in-page anchor (`#c1`), a query-only
    reference (`?x=1`), a site-absolute path (`/updates/x`, not `//host`), a dot-relative path (`./x`, `../x`) or a relative
    path whose first segment cannot be read as a host name (`updates/x`). A schemeless string that could be a host
    (`evil.example/x`, `evil.example`) is NOT internal: a browser or a consumer may resolve it to another site, so it
    must pass `https_url_problem` and then fails (no scheme). Whitespace, control characters and backslashes are never
    internal: browsers strip tabs and newlines and read `/\\host` as `//host`."""
    if not isinstance(value, str) or not value:
        return False
    if _CONTROL_RAW.search(value) or _CONTROL_ENCODED.search(value):
        return False
    if value.startswith("//"):
        return False
    if value.startswith(("#", "?", "/", "./", "../")) or value in (".", ".."):
        return True
    first = re.split(r"[/?#]", value, maxsplit=1)[0]
    return ":" not in first and "." not in first


def external_url_problems(rec):
    """List of 'path: reason' strings for a v2 record. Required-external fields (source_url, source_references[].url,
    evidence_references[].url when present) must pass `https_url_problem`. Any other key named `url` or ending in `_url`
    anywhere in the record (discussion.url, source_metadata.*) is checked too, except that null, empty, internal routes,
    anchors and relative paths there are accepted because they are not external URLs."""
    out = []
    required = set()
    if "source_url" in rec:
        required.add("$.source_url")
    for i, s in enumerate(rec.get("source_references") or []):
        if isinstance(s, dict):
            required.add("$.source_references[%d].url" % i)
    for i, e in enumerate(rec.get("evidence_references") or []):
        if isinstance(e, dict) and "url" in e:
            required.add("$.evidence_references[%d].url" % i)

    def walk(obj, path):
        if isinstance(obj, dict):
            for k, v in obj.items():
                p = "%s.%s" % (path, k)
                if isinstance(v, str) and (k == "url" or k.endswith("_url")):
                    if p in required or not (v == "" or _is_internal(v)):
                        why = https_url_problem(v)
                        if why:
                            out.append("%s: %s" % (p, why))
                elif v is None and p in required:
                    out.append("%s: not a non-empty string" % p)
                else:
                    walk(v, p)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, "%s[%d]" % (path, i))

    walk(rec, "$")
    return sorted(out)
