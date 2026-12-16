"""WP7.2 final hardening, Track E: evaluation of the I-1 guard (kiro_revision_compat must not depend on or change Phase 1.1 files).

The AST test in test_adp_wp72_provenance.py is a STATIC check of one module. Static analysis cannot prove that nothing is written: a
computed module name, importlib, exec or a helper in another module all pass a plain import scan. This file does two things.
1. It hardens the static guard against dynamic import and code-execution bypasses and shows with negative controls what it catches.
2. It adds DYNAMIC evidence: a synthetic execution is run while file writes are recorded, and tree hashes of the Phase 1.1 related
   files (a sentinel tree that mimics them, and the repository paths that hold or could hold them) are compared before and after.
Neither part is a proof of a write prohibition. A run that writes nothing shows that this run wrote nothing.
"""
import ast
import builtins
import io
import hashlib
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

import pytest

from adp import kiro_revision_compat as RC

from test_adp_wp72_provenance import ARTIFACT, SYNTH_PHASE11, pair, rec
from test_adp_wp71_e2e import NOW, fx, run

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src" / "adp"
BANNED_MODULES = {"subprocess", "shutil", "os", "pathlib", "tempfile", "io", "importlib", "runpy", "imp", "pkgutil", "builtins", "ctypes"}
BANNED_CALLS = {"open", "write", "write_text", "write_bytes", "unlink", "remove", "rename", "replace", "mkdir", "makedirs", "system", "run",
                "__import__", "import_module", "exec", "eval", "compile", "getattr", "setattr", "globals", "locals", "vars", "popen",
                "spawn", "execv", "fdopen", "symlink", "link", "truncate", "chmod", "utime", "rmtree", "copyfile", "copy", "move"}
BANNED_NAMES = {"__import__", "importlib", "exec", "eval", "__builtins__", "builtins"}
BARE_ONLY = {"compile", "eval", "exec", "getattr", "setattr", "open", "globals", "locals", "vars"}  # attribute form (re.compile, x.eval) is a different API


def violations(source):
    """Static findings for one module source: Phase 1.1 contract dependency, write or process APIs, dynamic import or code execution."""
    tree = ast.parse(source)
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [node.module or ""] + [(node.module or "") + "." + a.name for a in node.names]
        else:
            mods = []
        for m in mods:
            if "revision_contract" in m:
                found.add("import:" + m)
            if m.split(".")[0] in BANNED_MODULES:
                found.add("module:" + m)
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            if name in BANNED_CALLS and (name not in BARE_ONLY or isinstance(node.func, ast.Name) or name in ("open",)):
                found.add("call:" + name)
        if isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            found.add("name:" + node.id)
        if isinstance(node, ast.Attribute) and node.attr in BANNED_NAMES:
            found.add("name:" + node.attr)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and "revision_contract" in node.value:
            found.add("string:revision_contract")
    return sorted(found)


# ------------------------------------------------------------------------------------------------------ static guard
def test_compat_module_has_no_static_finding():
    assert violations((SRC / "kiro_revision_compat.py").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("snippet,expected", [
    ("from adp import revision_contract", "import:adp.revision_contract"),
    ("import adp.revision_contract as c", "import:adp.revision_contract"),
    ("import importlib\nimportlib.import_module('adp.revision_' + 'contract')", "module:importlib"),
    ("m = __import__('adp.revision_' + 'contract')", "call:__import__"),
    ("exec('import adp.revision_contract')", "call:exec"),
    ("eval(compile('1', 'x', 'eval'))", "call:eval"),
    ("import builtins\nbuiltins.__dict__['open']('x', 'w')", "module:builtins"),
    ("getattr(__builtins__, 'op' + 'en')('x', 'w')", "call:getattr"),
    ("import os\nos.replace('a', 'b')", "module:os"),
    ("from pathlib import Path\nPath('x').write_text('y')", "call:write_text"),
    ("open('x', 'w').write('y')", "call:open"),
    ("name = 'revision_contract'", "string:revision_contract"),
])
def test_negative_controls_static_guard_flags_known_bypasses(snippet, expected):
    assert expected in violations(snippet)


def test_static_limit_a_helper_in_another_module_is_not_seen():
    """Documented limit: the guard reads one module. `from . import util` is accepted here although util uses os and Path. This is why
    the dynamic tests below exist; the static test alone does not prove the absence of writes."""
    assert violations("from . import util\nutil.anything()") == []
    util = (SRC / "util.py").read_text(encoding="utf-8")
    assert "os" in violations(util) or any(v.startswith("module:os") for v in violations(util))


def _relative_imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            if node.module:
                out.add(node.module)
            else:
                out.update(a.name for a in node.names)
    return out


# schema.py loads the lite validator from a fixed path next to itself with importlib.util (reviewed: the path is a module constant, no
# computed module name, no reference to revision_contract). Any other dynamic import in the closure fails the test.
TRANSITIVE_DYNAMIC_ALLOWED = {"schema": ("name:importlib",)}


def test_no_module_reachable_from_compat_imports_the_phase11_contract():
    seen, todo = set(), ["kiro_revision_compat"]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        path = SRC / (name + ".py")
        assert path.exists(), name
        src = path.read_text(encoding="utf-8")
        found = [v for v in violations(src) if v.startswith(("import:", "string:", "name:", "call:__import__", "call:exec", "call:eval", "call:compile"))]
        assert [v for v in found if v not in TRANSITIVE_DYNAMIC_ALLOWED.get(name, ())] == [], name
        todo.extend(_relative_imports(path))
    assert "revision_contract" not in seen and "kiro_revision_compat" in seen


# ------------------------------------------------------------------------------------------------------ dynamic checks
def tree_hash(root, rel_dirs, skip=("__pycache__", "node_modules", ".git")):
    h, n = hashlib.sha256(), 0
    for d in rel_dirs:
        base = Path(root) / d
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(x for x in dirnames if x not in skip)
            for f in sorted(filenames):
                p = Path(dirpath) / f
                h.update(str(p.relative_to(root)).encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
                n += 1
    return h.hexdigest(), n


PHASE11_RELATED = ("src", "schemas", "scripts", "data/site-data", "docs/ops", "docs/evidence/phase-2")
WRITE_MODES = set("wax+")


def _real_or_raw(x):
    """realpath of a recorded target. A relative path is resolved against the current directory; when that directory has already been
    removed (TemporaryDirectory cleanup while the spy is still installed) os.getcwd() raises, and an exception inside the spy would abort
    shutil.rmtree before the real call, leaving the directory not empty. The raw value is recorded instead and the real call always runs."""
    try:
        return os.path.realpath(str(x))
    except OSError:
        return str(x)


@pytest.fixture
def write_log(monkeypatch):
    """Records every file open for writing and every path-changing os call during one synthetic execution."""
    log = []
    real_open = builtins.open

    def spy_open(file, mode="r", *a, **k):
        if isinstance(mode, str) and WRITE_MODES & set(mode) and not isinstance(file, int):
            log.append(("open", _real_or_raw(file)))
        return real_open(file, mode, *a, **k)
    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(io, "open", spy_open)
    real_os_open = os.open

    def spy_os_open(path, flags, *a, **k):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
            log.append(("os.open", _real_or_raw(path)))
        return real_os_open(path, flags, *a, **k)
    monkeypatch.setattr(os, "open", spy_os_open)
    for name in ("replace", "rename", "remove", "unlink", "rmdir", "mkdir", "makedirs", "symlink", "link", "truncate", "chmod", "utime"):
        real = getattr(os, name)

        def spy(*a, _real=real, _name=name, **k):
            log.append((_name, [_real_or_raw(x) for x in a[:2] if isinstance(x, (str, bytes, os.PathLike))]))
            return _real(*a, **k)
        monkeypatch.setattr(os, name, spy)
    return log


def contract_modules():
    return {m for m in sys.modules if m.split(".")[-1] == "revision_contract"}


def make_sentinel(base):
    """A tree that mimics the Phase 1.1 related files (contract module and revision candidate documents)."""
    (base / "src" / "adp").mkdir(parents=True)
    (base / "src" / "adp" / "revision_contract.py").write_text("# synthetic stand-in for the Phase 1.1 contract\nVALUE = 1\n")
    d = base / "docs" / "ops" / "phase-1.1-revision-candidates" / "syn-1"
    d.mkdir(parents=True)
    (d / "revision.json").write_text(json.dumps(SYNTH_PHASE11, sort_keys=True))
    return base


def test_synthetic_compat_execution_leaves_phase11_sentinel_and_repository_tree_unchanged(write_log, monkeypatch):
    with tempfile.TemporaryDirectory(prefix="wp72-i1-") as tmp:
        sentinel = make_sentinel(Path(tmp).resolve())
        s_before = tree_hash(sentinel, ("src", "docs"))
        r_before = tree_hash(ROOT, PHASE11_RELATED)
        mods_before = contract_modules()  # in a merged tree other tests may already have imported the Phase 1.1 contract
        monkeypatch.chdir(sentinel)
        loaded = json.loads((sentinel / "docs" / "ops" / "phase-1.1-revision-candidates" / "syn-1" / "revision.json").read_text())
        write_log.clear()  # reads above are not writes; only the execution below is judged
        prev, cur = pair()
        record = rec(prev, cur)
        assert RC.verify_reanalysis_record(record, prev, cur, ARTIFACT) == []
        assert RC.classify_revision(prev, cur, record, ARTIFACT)["independence_verified"] is False
        assert RC.phase11_compat(loaded)["ingested"] is False
        assert write_log == [], write_log
        assert tree_hash(sentinel, ("src", "docs")) == s_before
        assert tree_hash(ROOT, PHASE11_RELATED) == r_before
        assert contract_modules() == mods_before, "the execution imported the Phase 1.1 contract"
        monkeypatch.chdir(ROOT)  # leave the temp tree before TemporaryDirectory removes it


def test_synthetic_pipeline_run_writes_only_below_its_output_directory(write_log, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    with tempfile.TemporaryDirectory(prefix="wp72-i1-run-") as tmp:
        tmp = Path(tmp).resolve()
        sentinel = make_sentinel(tmp / "phase11-sentinel")
        s_before = tree_hash(sentinel, ("src", "docs"))
        r_before = tree_hash(ROOT, PHASE11_RELATED)
        mods_before = contract_modules()
        d = fx(tmp)
        out = tmp / "out"
        monkeypatch.chdir(sentinel)
        write_log.clear()
        res = run(d, out)
        assert res["outcome"] == "COMPLETED", res["stop"]
        assert write_log, "the run is expected to write run evidence"
        outside = []
        for op, target in write_log:
            targets = [target] if isinstance(target, str) else target
            outside.extend(t for t in targets if not (t == str(out) or t.startswith(str(out) + os.sep)))
        assert outside == [], outside
        assert tree_hash(sentinel, ("src", "docs")) == s_before
        assert tree_hash(ROOT, PHASE11_RELATED) == r_before
        assert contract_modules() == mods_before, "the run imported the Phase 1.1 contract"
        monkeypatch.chdir(ROOT)  # leave the temp tree before TemporaryDirectory removes it
