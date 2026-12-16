"""Static write scan of scripts/*.py used by the WP6 audit test (read only, nothing is imported or run).

For every write-like call (write_text, open(..., "w"), json dump targets, shutil copy and move, mkdir, helper functions named
write_*) the path expression is traced back through assignments, function parameters (bound to call-site arguments) and
argparse options to the string constants that can flow into it. This is identifier based, not scope aware, so it can
over-approximate (a reused variable name can add a constant) but it does not need the script to run.

Result per script (see `scan_script`):
  fixed:  write sinks whose path can contain a Phase 0 or Phase 1 evidence constant and depends on no command line option
  via_option: the same, but the path also depends on a command line option (the constant is a default or a base)
  option_only: write sinks whose path depends on a command line option and holds no frozen constant
  data: write sinks whose path can contain a `data/` constant
  phase11: write sinks whose path can contain a Phase 1.1 evidence directory constant (reported, never classed as frozen)
"""
import ast
import re
from pathlib import Path

FROZEN = re.compile(r"phase-[01]\b(?!\.\d)|^docs/evidence/?$")  # phase-1.1 is not a frozen root
# Phase 1.1 evidence is append-only against the merge base (evidence_guard.PHASE11_CHANGED_VS_BASE), not frozen. The scan only REPORTS write sinks that can
# reach a docs/evidence/phase-1.1 path (key `phase11`); the append-only rule itself lives in evidence_guard and is not repeated here.
PHASE11 = re.compile(r"(^|/)phase-1\.1(/|$)")
DATA = re.compile(r"(^|/)data(/|$)")
_WRITE_METHODS = {"write_text", "write_bytes", "mkdir", "touch", "unlink"}
_DEST_LAST = {"copy", "copy2", "copyfile", "copytree", "move", "rename", "replace"}
_DEST_FIRST = {"rmtree", "makedirs"}
_HELPER = re.compile(r"^_?(write|save|emit)_?(text|json|file|bytes|md|markdown|output)?$")
_ARGS_NAMES = ("args", "a", "ns", "opts", "options")


def _call_name(call):
    f = call.func
    return (f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None), isinstance(f, ast.Attribute)


def _os_call(call):
    """os.replace(...) or shutil.copy(...) or a bare imported name, but not str.replace(...)"""
    f = call.func
    return isinstance(f, ast.Name) or (isinstance(f.value, ast.Name) and f.value.id in ("os", "shutil", "path"))


def write_sinks(tree):
    """(lineno, path expression) for every write-like call."""
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name, is_attr = _call_name(n)
        if name in _WRITE_METHODS and is_attr:
            yield n.lineno, n.func.value
        elif name in _DEST_FIRST and n.args and _os_call(n):
            yield n.lineno, n.args[0]
        elif name in _DEST_LAST and n.args and _os_call(n):
            yield n.lineno, n.args[-1] if len(n.args) > 1 else n.args[0]
        elif name == "open":
            node = n.args[0] if (n.args and not is_attr) else (n.func.value if is_attr else None)
            mode = n.args[1] if (len(n.args) > 1 and not is_attr) else (n.args[0] if (is_attr and n.args) else None)
            mode = mode or next((k.value for k in n.keywords if k.arg == "mode"), None)
            if node is not None and isinstance(mode, ast.Constant) and isinstance(mode.value, str) and re.search(r"[wax+]", mode.value):
                yield n.lineno, node
        elif name and _HELPER.match(name) and n.args and not is_attr:  # plain helper call; f.write(x) is a handle, not a path
            yield n.lineno, n.args[0]


class _Flow:
    """Scope aware (function level) assignment table. Keys are (scope, name); scope is a tuple of enclosing function names."""

    def __init__(self, tree, modules=None):
        self.modules = modules if modules is not None else {}  # script module name -> _Flow (for Mod.NAME constants)
        self.assign, self.options, self.scope_of, self.aliases = {}, {}, {}, {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    self.aliases[a.asname or a.name] = a.name
        for n in ast.walk(tree):  # X = importlib.util.module_from_spec(spec); spec = spec_from_file_location(.., ".../name.py")
            if (isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and _call_name(n.value)[0] == "module_from_spec"
                    and n.value.args and isinstance(n.value.args[0], ast.Name) and isinstance(n.targets[0], ast.Name)):
                for m in ast.walk(tree):
                    if isinstance(m, ast.Assign) and any(isinstance(t, ast.Name) and t.id == n.value.args[0].id for t in m.targets):
                        files = [c.value for c in ast.walk(m.value) if isinstance(c, ast.Constant) and isinstance(c.value, str)
                                 and c.value.endswith(".py")]
                        if files:
                            self.aliases[n.targets[0].id] = files[0][:-3]
        self.funcs = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        self._walk(tree, ())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                self._call(n)

    def _walk(self, node, scope):
        self.scope_of[id(node)] = scope
        inner = scope
        if isinstance(node, ast.FunctionDef):
            inner = scope + (node.name,)
            a = node.args
            pos = a.posonlyargs + a.args
            for p, d in zip(pos[len(pos) - len(a.defaults):], a.defaults):
                self._add(inner, p.arg, d)
            for p, d in zip(a.kwonlyargs, a.kw_defaults):
                if d is not None:
                    self._add(inner, p.arg, d)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                self._bind(scope, t, node.value)
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and getattr(node, "value", None) is not None:
            self._bind(scope, node.target, node.value)
        elif isinstance(node, (ast.For, ast.comprehension)):
            self._bind(scope, node.target, node.iter)
        elif isinstance(node, ast.With):
            for it in node.items:
                if it.optional_vars is not None:
                    self._bind(scope, it.optional_vars, it.context_expr)
        elif isinstance(node, ast.NamedExpr):
            self._bind(scope, node.target, node.value)
        for c in ast.iter_child_nodes(node):
            self._walk(c, inner if isinstance(node, ast.FunctionDef) and c not in node.decorator_list else scope)

    def _add(self, scope, name, value):
        self.assign.setdefault((scope, name), []).append(value)

    def _call(self, n):
        fn = n.func.id if isinstance(n.func, ast.Name) else None
        if fn in self.funcs:
            f = self.funcs[fn]
            inner = self._scope_of_func(f)
            params = [p.arg for p in f.args.posonlyargs + f.args.args]
            if params and params[0] in ("self", "cls"):
                params = params[1:]
            caller = self.scope_of.get(id(n), ())
            for p, a in zip(params, n.args):
                self._add(inner, p, _Ref(a, caller))
            for k in n.keywords:
                if k.arg:
                    self._add(inner, k.arg, _Ref(k.value, caller))
        if isinstance(n.func, ast.Attribute) and n.func.attr == "add_argument":
            flags = [a.value for a in n.args if isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("-")]
            kw = {k.arg: k.value for k in n.keywords}
            if flags:
                dest = kw["dest"].value if isinstance(kw.get("dest"), ast.Constant) else flags[-1].lstrip("-").replace("-", "_")
                self.options.setdefault(dest, []).append(kw.get("default"))

    def _scope_of_func(self, f):
        return self.scope_of[id(f)] + (f.name,)

    def _bind(self, scope, target, value):
        if isinstance(target, ast.Name):
            self._add(scope, target.id, value)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for e in target.elts:
                self._bind(scope, e, value)
        elif isinstance(target, ast.Starred):
            self._bind(scope, target.value, value)
        elif isinstance(target, ast.Attribute):
            self._add((), "." + target.attr, _Ref(value, scope))  # self.x = ... is tracked by attribute name

    def _lookup(self, scope, name):
        for i in range(len(scope), -1, -1):
            hit = self.assign.get((scope[:i], name))
            if hit:
                return [(h.node, h.scope) if isinstance(h, _Ref) else (h, scope[:i] if i else ()) for h in hit]
        return []

    def trace(self, node, scope=None):
        """(string constants, option names) that can flow into node"""
        scope = self.scope_of.get(id(node), ()) if scope is None else scope
        consts, opts, seen, stack = set(), set(), set(), [(node, scope)]
        while stack:
            x, sc = stack.pop()
            if isinstance(x, ast.Constant):
                if isinstance(x.value, str) and len(x.value) < 200 and not re.search(r"\s", x.value):
                    consts.add(x.value)
                continue
            if isinstance(x, ast.Name):
                key = (sc, x.id)
                if key not in seen:
                    seen.add(key)
                    stack.extend(self._lookup(sc, x.id))
                continue
            if isinstance(x, ast.Attribute):
                mod = self.modules.get(self.aliases.get(x.value.id)) if isinstance(x.value, ast.Name) else None
                if mod is not None and mod is not self and (id(mod), x.attr) not in seen:
                    seen.add((id(mod), x.attr))
                    for node2, sc2 in mod._lookup((), x.attr):
                        c2, o2 = mod.trace(node2, sc2)
                        consts |= c2
                        opts |= o2
                    continue
                if isinstance(x.value, ast.Name) and x.value.id in _ARGS_NAMES and x.attr in self.options:
                    opts.add(x.attr)
                    stack.extend((d, ()) for d in self.options[x.attr] if d is not None)
                    continue
                key = ((), "." + x.attr)
                if key not in seen:
                    seen.add(key)
                    stack.extend(self._lookup((), "." + x.attr))
            if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in self.funcs:
                f = self.funcs[x.func.id]  # what a local helper returns also flows into the call result
                fs = self._scope_of_func(f)
                stack.extend((r.value, fs) for r in ast.walk(f) if isinstance(r, ast.Return) and r.value is not None)
            stack.extend((c, sc) for c in ast.iter_child_nodes(x))
        return consts, opts


class _Ref:
    """A value together with the scope it must be evaluated in (a call-site argument or an attribute assignment)."""

    def __init__(self, node, scope):
        self.node, self.scope = node, scope


def writer_functions(tree):
    """Names of functions that contain a write-like call themselves."""
    return {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and any(True for _ in write_sinks(n))}


def _delegated_calls(tree, flow, writers):
    """(line, arg expressions, callee stem) for calls `Mod.fn(...)` where Mod is a sibling script whose fn writes."""
    for n in ast.walk(tree):
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)):
            stem = flow.aliases.get(n.func.value.id)
            if stem in writers and n.func.attr in writers[stem] and flow.modules.get(stem) is not flow:
                yield n.lineno, list(n.args) + [k.value for k in n.keywords], stem


def _result(tree, flow, writers=None):
    res = {"sinks": 0, "fixed": [], "via_option": [], "option_only": [], "data": [], "phase11": [], "delegates": []}
    exprs = [(line, [expr], None) for line, expr in write_sinks(tree)]
    direct = _classify(tree, flow, exprs)
    if direct["fixed"] or direct["via_option"] or direct["option_only"]:
        return direct
    # no direct write with a frozen or option path: the writes may be delegated to a sibling script (see scan_dir)
    return _classify(tree, flow, exprs + list(_delegated_calls(tree, flow, writers or {})))


def _classify(tree, flow, exprs):
    res = {"sinks": 0, "fixed": [], "via_option": [], "option_only": [], "data": [], "phase11": [], "delegates": []}
    for line, es, callee in exprs:
        res["sinks"] += 1
        consts, opts = set(), set()
        for e in es:
            c, o = flow.trace(e)
            consts |= c
            opts |= o
        if callee:
            res["delegates"].append(callee)
        frozen = sorted(c for c in consts if FROZEN.search(c))
        if frozen:
            res["via_option" if opts else "fixed"].append((line, frozen[0]))
        elif opts:
            res["option_only"].append((line, sorted(opts)))
        if any(DATA.search(c) for c in consts):
            res["data"].append(line)
        if any(PHASE11.search(c) for c in consts):
            res["phase11"].append(line)
    res["delegates"] = sorted(set(res["delegates"]))
    return res


def scan_dir(scripts_dir):
    """{script stem: result} for every scripts/*.py; `Mod.NAME` constants and writes delegated to sibling scripts are resolved."""
    trees = {p.stem: ast.parse(p.read_text(encoding="utf-8")) for p in sorted(Path(scripts_dir).glob("*.py"))}
    modules = {}
    for name, tree in trees.items():
        modules[name] = _Flow(tree, modules)
    for name, tree in trees.items():  # X = Y.Z where Y is a sibling script that itself holds an alias Z
        for n in ast.walk(tree):
            if (isinstance(n, ast.Assign) and isinstance(n.value, ast.Attribute) and isinstance(n.value.value, ast.Name)
                    and isinstance(n.targets[0], ast.Name)):
                other = modules.get(modules[name].aliases.get(n.value.value.id))
                if other is not None and n.value.attr in other.aliases:
                    modules[name].aliases[n.targets[0].id] = other.aliases[n.value.attr]
    writers = {name: writer_functions(tree) for name, tree in trees.items()}
    out = {name: _result(tree, modules[name], writers) for name, tree in trees.items()}
    calls = {name: _classify(tree, modules[name], list(_delegated_calls(tree, modules[name], writers)))
             for name, tree in trees.items()}
    for name, r in out.items():  # a library script whose write function is called with a frozen path argument
        r["called_with_frozen_by"] = sorted(c for c, cr in calls.items() if name in cr["delegates"] and (cr["fixed"] or cr["via_option"]))
    return out


def scan_source(src):
    tree = ast.parse(src)
    return _result(tree, _Flow(tree))


def scan_script(path):
    return scan_source(Path(path).read_text(encoding="utf-8"))


def sink_details(path):
    src = Path(path).read_text(encoding="utf-8")
    tree = ast.parse(src)
    flow = _Flow(tree)
    for line, expr in write_sinks(tree):
        consts, opts = flow.trace(expr)
        yield line, ast.unparse(expr)[:70], sorted(c for c in consts if FROZEN.search(c) or DATA.search(c))[:3], sorted(opts)
