"""Strict JSON loading, primitive validators and strict schema validation (POC-07C-2, PoC only).

Standard library only. Reuses schema_lite.Validator from POC-04D without modifying it:
StrictValidator subclasses it and adds (a) a fail-closed schema lint, (b) type-sensitive
enum/const comparison (bool != int != float), (c) failure when unsupported/ignored keywords are seen.
"""
import json
import math
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "poc-04d"))
import adp_common as C  # noqa: E402,F401  (reused: sha256_bytes)
import schema_lite  # noqa: E402

# PoC provisional limits (POC-07C-2-R1). Not production values.
MAX_JSON_BYTES = 1048576
MAX_JSON_DEPTH = 32
MAX_NUMBER_DIGITS = 4300  # enforced here, independent of the interpreter's int-string conversion limit


class StrictError(Exception):
    def __init__(self, code, detail=""):
        super().__init__("%s: %s" % (code, detail))
        self.code = code
        self.detail = detail


# ------------------------------------------------------------------ strict JSON

def _pairs_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise StrictError("json.duplicate_key", repr(k)[:80])
        d[k] = v
    return d


def _reject_constant(name):
    raise StrictError("json.nan_rejected", name)


def _parse_int(text):
    digits = text[1:] if text.startswith("-") else text
    if len(digits) > MAX_NUMBER_DIGITS:
        raise StrictError("json.number_invalid", "integer literal longer than %d digits" % MAX_NUMBER_DIGITS)
    return int(text)


def _parse_float(text):
    if len(text) > MAX_NUMBER_DIGITS:
        raise StrictError("json.number_invalid", "number literal longer than %d characters" % MAX_NUMBER_DIGITS)
    f = float(text)
    if not math.isfinite(f):
        raise StrictError("json.nan_rejected", "non-finite number %s" % text[:40])
    return f


def _walk_check(obj, max_depth):
    """Iterative walk: depth limit and encodable (no lone surrogate) strings, keys included."""
    stack = [(obj, 1)]
    while stack:
        cur, depth = stack.pop()
        if depth > max_depth:
            raise StrictError("json.too_deep", "nesting deeper than %d" % max_depth)
        if isinstance(cur, str):
            try:
                cur.encode("utf-8")
            except UnicodeEncodeError:
                raise StrictError("json.surrogate", "lone surrogate in string")
        elif isinstance(cur, list):
            stack.extend((x, depth + 1) for x in cur)
        elif isinstance(cur, dict):
            for k, v in cur.items():
                stack.append((k, depth + 1))
                stack.append((v, depth + 1))


def load_json_bytes(data, max_bytes=MAX_JSON_BYTES, max_depth=MAX_JSON_DEPTH):
    """Parse bytes as strict JSON. Raises StrictError(code). Never returns partial data."""
    if not isinstance(data, (bytes, bytearray)):
        raise StrictError("json.not_bytes", type(data).__name__)
    data = bytes(data)
    if len(data) == 0:
        raise StrictError("json.empty", "zero bytes")
    if len(data) > max_bytes:
        raise StrictError("json.too_large", "%d bytes > %d" % (len(data), max_bytes))
    if data.startswith(b"\xef\xbb\xbf"):
        raise StrictError("json.bom", "UTF-8 BOM rejected")
    try:
        text = data.decode("utf-8")  # strict: invalid sequences and encoded surrogates raise
    except UnicodeDecodeError as e:
        raise StrictError("json.utf8", str(e)[:120])
    try:
        obj = json.loads(text, object_pairs_hook=_pairs_hook, parse_constant=_reject_constant,
                         parse_float=_parse_float, parse_int=_parse_int)
    except StrictError:
        raise
    except RecursionError:
        raise StrictError("json.too_deep", "parser recursion limit")
    except json.JSONDecodeError as e:
        raise StrictError("json.invalid", str(e)[:120])
    except ValueError as e:  # e.g. integer string conversion limit
        raise StrictError("json.number_invalid", str(e)[:120])
    _walk_check(obj, max_depth)
    return obj


# ------------------------------------------------------------------ primitives

_UTC_RE = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")
_RUN_RE = re.compile(r"([0-9]{8})T([0-9]{6})Z-([0-9a-f]{8})")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")
_COMMIT_RE = re.compile(r"[0-9a-f]{40}")


def _build_dt(y, mo, d, h, mi, s):
    dt = datetime(y, mo, d, h, mi, s, tzinfo=timezone.utc)  # raises ValueError for non-existent values
    if not 1970 <= dt.year <= 2100:
        raise ValueError("year out of range")
    return dt


def fmt_utc(dt):
    return "%04d-%02d-%02dT%02d:%02d:%02dZ" % (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)


def parse_utc(s):
    """ASCII-only fullmatch, then construct the datetime, then require an exact round trip."""
    if not isinstance(s, str):
        raise StrictError("datetime.type", type(s).__name__)
    m = _UTC_RE.fullmatch(s)
    if not m:
        raise StrictError("datetime.format", repr(s)[:60])
    try:
        dt = _build_dt(*[int(x) for x in m.groups()])
    except ValueError as e:
        raise StrictError("datetime.invalid", "%r: %s" % (s[:40], e))
    if fmt_utc(dt) != s:
        raise StrictError("datetime.roundtrip", repr(s)[:60])
    return dt


def parse_run_id(s):
    """YYYYMMDDTHHMMSSZ-<8 lowercase hex>. Returns the embedded UTC datetime."""
    if not isinstance(s, str):
        raise StrictError("run_id.invalid", "not a string")
    m = _RUN_RE.fullmatch(s)
    if not m:
        raise StrictError("run_id.invalid", repr(s)[:60])
    d, t, _ = m.groups()
    try:
        dt = _build_dt(int(d[0:4]), int(d[4:6]), int(d[6:8]), int(t[0:2]), int(t[2:4]), int(t[4:6]))
    except ValueError as e:
        raise StrictError("run_id.invalid", "%r: %s" % (s[:40], e))
    return dt


def is_sha256(s):
    return isinstance(s, str) and _SHA256_RE.fullmatch(s) is not None


def is_commit_sha(s):
    return isinstance(s, str) and _COMMIT_RE.fullmatch(s) is not None


# ------------------------------------------------------------------ schema lint

_TYPES = {"string", "integer", "number", "boolean", "array", "object", "null"}
_BAD_CLASS_RE = re.compile(r"\\[dDwWsS]")


def lint_schema(schema):
    """Return a list of problems. Empty list means every keyword is enforced by schema_lite and the
    schema is closed (additionalProperties:false) with patterns anchored by ^ and \\Z (ASCII classes only)."""
    errs = []
    root_defs = schema.get("definitions") if isinstance(schema, dict) else None
    if not isinstance(root_defs, dict):
        root_defs = {}

    def pat_ok(p, path):
        if not isinstance(p, str):
            errs.append("%s: pattern must be a string" % path)
            return
        if not p.startswith("^") or not p.endswith("\\Z"):
            errs.append("%s: pattern must start with ^ and end with \\Z" % path)
        if _BAD_CLASS_RE.search(p):
            errs.append("%s: pattern must not use \\d \\w \\s classes (Unicode-sensitive)" % path)
        try:
            re.compile(p)
        except re.error as e:
            errs.append("%s: pattern does not compile: %s" % (path, e))

    def node(n, path):
        if not isinstance(n, dict):
            errs.append("%s: schema node must be an object" % path)
            return
        for k, v in n.items():
            kp = "%s.%s" % (path, k)
            if k == "definitions":
                if not isinstance(v, dict):
                    errs.append("%s: definitions must be an object" % kp)
                else:
                    for name, sub in v.items():
                        node(sub, "%s.%s" % (kp, name))
            elif k in schema_lite.ANNOTATIONS:
                continue
            elif k in schema_lite.IGNORED:
                errs.append("%s: keyword is not enforced by schema_lite" % kp)
            elif k not in schema_lite.SUPPORTED:
                errs.append("%s: unsupported keyword" % kp)
            elif k in ("minLength", "maxLength", "minItems", "maxItems"):
                if not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
                    errs.append("%s: must be a non-negative integer" % kp)
            elif k in ("minimum", "maximum"):
                if not (isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)):
                    errs.append("%s: must be a finite number" % kp)
            elif k == "type":
                ts = v if isinstance(v, list) else [v]
                if not ts or any(not isinstance(t, str) or t not in _TYPES for t in ts):
                    errs.append("%s: unknown type" % kp)
            elif k == "properties":
                if not isinstance(v, dict):
                    errs.append("%s: properties must be an object" % kp)
                else:
                    for name, sub in v.items():
                        node(sub, "%s.%s" % (kp, name))
            elif k == "items":
                if isinstance(v, dict):
                    node(v, kp)
                else:
                    errs.append("%s: items must be a single schema object" % kp)
            elif k in ("allOf", "anyOf"):
                if not isinstance(v, list) or not v:
                    errs.append("%s: must be a non-empty list" % kp)
                else:
                    for i, sub in enumerate(v):
                        node(sub, "%s[%d]" % (kp, i))
            elif k in ("if", "then", "else"):
                node(v, kp)
            elif k == "additionalProperties":
                if v is not False:
                    errs.append("%s: only false is enforced (open or schema-valued objects are not)" % kp)
            elif k == "$ref":
                if not (isinstance(v, str) and v.startswith("#/definitions/") and v[len("#/definitions/"):] in root_defs):
                    errs.append("%s: unresolvable $ref" % kp)
            elif k == "pattern":
                pat_ok(v, kp)
            elif k == "required":
                if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
                    errs.append("%s: required must be a list of strings" % kp)
                elif isinstance(n.get("properties"), dict) and any(x not in n["properties"] for x in v):
                    errs.append("%s: required names a property that is not declared" % kp)
            elif k == "enum":
                if not isinstance(v, list) or not v:
                    errs.append("%s: enum must be a non-empty list" % kp)
        if (n.get("type") == "object" or "properties" in n) and n.get("additionalProperties") is not False:
            errs.append("%s: object schema must set additionalProperties:false" % path)

    try:
        node(schema, "$")
    except Exception as e:  # a malformed schema must never escape as an exception
        errs.append("$: lint raised %s" % type(e).__name__)
    return errs


def _same(a, b):
    """Type-sensitive equality: True != 1 != 1.0."""
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    return a == b


class StrictValidator(schema_lite.Validator):
    """schema_lite.Validator + fail-closed lint + type-sensitive enum/const."""

    def __init__(self, schema):
        super().__init__(schema)
        self.lint_errors = lint_schema(schema)

    def _v(self, inst, sch, path, errors):
        if isinstance(sch, dict):
            if "enum" in sch and not any(_same(inst, e) for e in sch["enum"]):
                errors.append((path, "strict: value %r not in enum (type-sensitive)" % (inst,)))
            if "const" in sch and not _same(inst, sch["const"]):
                errors.append((path, "strict: value %r != const %r (type-sensitive)" % (inst, sch["const"])))
        super()._v(inst, sch, path, errors)

    def validate_strict(self, instance):
        if self.lint_errors:
            return [("$", "schema.lint: " + m) for m in self.lint_errors]
        try:
            errs = list(self.validate(instance))
        except Exception as e:  # RecursionError (cyclic $ref), TypeError (bad keyword value), ...
            return [("$", "schema.lint: validation raised %s" % type(e).__name__)]
        if self.unsupported or self.ignored:
            errs.append(("$", "schema.lint: unsupported=%s ignored=%s encountered during validation" % (
                sorted(self.unsupported), sorted(self.ignored))))
        return errs


def validate_with_schema(instance, schema):
    return StrictValidator(schema).validate_strict(instance)


def load_schema_file(path):
    with open(path, "rb") as f:
        return load_json_bytes(f.read())
