"""JSON Schema access. Reuses the PoC validator (scripts/poc-04d/schema_lite.py) without copying it."""
import importlib.util
import sys

from .util import REPO_ROOT, SCHEMA_DIR, read_json

_LITE_PATH = REPO_ROOT / "scripts" / "poc-04d" / "schema_lite.py"
_mod = None


def _lite():
    global _mod
    if _mod is None:
        spec = importlib.util.spec_from_file_location("adp_schema_lite", _LITE_PATH)
        _mod = importlib.util.module_from_spec(spec)
        sys.modules.setdefault("adp_schema_lite", _mod)
        spec.loader.exec_module(_mod)
    return _mod


V1_SCHEMA_PATH = REPO_ROOT / "docs" / "evidence" / "phase-0" / "poc-04d" / "update-schema.json"
_cache = {}


def load_schema(name):
    """name: file name under schemas/, or 'v1' for the frozen Phase 0 update schema."""
    if name not in _cache:
        _cache[name] = read_json(V1_SCHEMA_PATH if name == "v1" else SCHEMA_DIR / name)
    return _cache[name]


def validate(instance, name):
    """Return a list of 'path: message' strings. Empty means valid."""
    v = _lite().Validator(load_schema(name))
    return ["%s: %s" % e for e in v.validate(instance)]
