"""Scheduled Task product parameters, applied by code (no manual transcription).

`docs/ops/scheduled-task-parameters/<package>.json` holds what a package adds to the COMMON definition (`docs/ops/scheduled-tasks/run-prompt.md` and
`<package>.json`): the state root, the source-acquisition request limit, the CLI arguments and the sentences appended to the agent prompts.
`compose` reads the common definition (read only, never rewritten) and the parameter file and returns the effective prompts and arguments.

A package without a parameter file (the AI-DLC package) gets the common prompts byte for byte and no extra arguments: loading parameters for
another package never changes it. Nothing here registers, enables or starts a Scheduled Task, and nothing is written unless `write` is called with
a directory outside the repository.
"""
import os
import re

from .util import REPO_ROOT, read_json, write_json

PARAMS_DIR = os.path.join("docs", "ops", "scheduled-task-parameters")
SCHED_DIR = os.path.join("docs", "ops", "scheduled-tasks")
SCHEMA = "adp-scheduled-task-product-parameters/v1"
AGENT_MARK, INTEGRATION_MARK, OUTPUT_MARK = "AGENT PROMPT (step 8 and 9", "INTEGRATION PROMPT (step 11", "OUTPUT: finish"
REQUIRED = ("schema_version", "package", "status", "enabled", "state_root", "request_budget", "cli_arguments", "prompt_additions")
COMMANDS = ("plan", "analyze-prepare", "kiro-run")


class ParamsError(ValueError):
    """`code` is a stable reason: PARAMS_INVALID (default), STATE_ROOT_MISMATCH, REQUEST_BUDGET_MISMATCH, REQUEST_BUDGET_REQUIRED, PARAMS_NOT_COMPOSED, PROMPT_ADDITIONS_ABSENT."""

    def __init__(self, msg, code="PARAMS_INVALID"):
        super().__init__(msg)
        self.code = code


def _path(root, *parts):
    return os.path.join(str(root or REPO_ROOT), *parts)


def load(package, root=None):
    """The parameter dict of a package, or None when the package has none (it then runs exactly the common definition)."""
    if not re.fullmatch(r"[a-z][a-z0-9-]*", str(package)):
        raise ParamsError("package name %r" % (package,))
    p = _path(root, PARAMS_DIR, package + ".json")
    return read_json(p) if os.path.isfile(p) else None


def validate(params, package):
    """Problems (list of strings) of a parameter dict: required fields, package binding, not registered, state root, budget semantics, arguments, prompt additions."""
    if not isinstance(params, dict):
        return ["parameters are not an object"]
    probs = ["missing field %s" % k for k in REQUIRED if k not in params]
    if probs:
        return probs
    if params["schema_version"] != SCHEMA:
        probs.append("schema_version")
    if params["package"] != package:
        probs.append("package %r is not %r" % (params["package"], package))
    if params["status"] != "NOT_REGISTERED" or params["enabled"] is not False:
        probs.append("a parameter file registers and enables nothing (status NOT_REGISTERED, enabled false)")
    sr = params["state_root"] if isinstance(params["state_root"], dict) else {}
    path = sr.get("path")
    if not isinstance(path, str) or not path.startswith("<WORK>/") or ".." in path.split("/") or not os.path.basename(path).startswith(package + "-"):
        probs.append("state_root.path must be <WORK>/%s-* (the package state root, never the shared <WORK>/state)" % package)
    cmds = sr.get("every_command")
    if not isinstance(cmds, list) or not cmds or not set(cmds) <= set(COMMANDS):
        probs.append("state_root.every_command must name commands of %s" % ", ".join(COMMANDS))
    elif sr.get("argument") != "--state-root " + str(path):
        probs.append("state_root.argument must be '--state-root <path>'")
    rb = params["request_budget"] if isinstance(params["request_budget"], dict) else {}
    v = rb.get("value")
    if type(v) is not int or v < 1:
        probs.append("request_budget.value must be a positive int")
    elif rb.get("argument") != "--request-budget %d" % v:
        probs.append("request_budget.argument must be '--request-budget %d'" % v)
    rule = str(rb.get("rule", ""))
    if "SOURCE-ACQUISITION" not in rule or "BUDGET_CONFLICT" not in rule:
        probs.append("request_budget.rule must state the source-acquisition hard limit and BUDGET_CONFLICT")
    if re.search(r"total[- ]request (limit|cap)|limit on all requests as a total", rule, re.I) and "not a limit on all requests" not in rule:
        probs.append("request_budget.rule presents the limit as a total request limit")
    ca = params["cli_arguments"] if isinstance(params["cli_arguments"], dict) else {}
    for c in (cmds if isinstance(cmds, list) else ()):
        if c in COMMANDS and "--state-root " + str(path) not in str(ca.get(c, "")):
            probs.append("cli_arguments.%s lacks the state root" % c)
    if isinstance(v, int) and "--request-budget %d" % v not in str(ca.get("plan", "")):
        probs.append("cli_arguments.plan lacks the request budget")
    pa = params["prompt_additions"] if isinstance(params["prompt_additions"], dict) else {}
    for k in ("reading_list", "agent", "integration"):
        if not isinstance(pa.get(k), str) or not pa[k].strip():
            probs.append("prompt_additions.%s missing" % k)
    if "\u2014" in repr(params):
        probs.append("em dash in parameters")
    return probs


def _blocks(prompt_md):
    for m in (AGENT_MARK, INTEGRATION_MARK, OUTPUT_MARK):
        if prompt_md.count(m) != 1:
            raise ParamsError("run-prompt.md: marker %r must appear exactly once" % m)
    head, rest = prompt_md.split(AGENT_MARK, 1)
    agent, rest = rest.split(INTEGRATION_MARK, 1)
    integ, tail = rest.split(OUTPUT_MARK, 1)
    return head, AGENT_MARK + agent, INTEGRATION_MARK + integ, OUTPUT_MARK + tail


def compose(package, work, root=None, state_root=None, request_budget=None):
    """The effective definition of a run of `package` under the persistent work directory `work`.

    Returns {"package", "product_parameters" (bool), "agent_prompt", "integration_prompt", "commands" {name: [args]}, "state_root", "request_budget",
    "registers": False}. For a package without a parameter file the prompts are the common blocks unchanged and `commands` is empty. `state_root` and
    `request_budget`, when given, must equal the parameters (a mismatch is refused, never silently replaced). Raises ParamsError."""
    if not isinstance(work, str) or not os.path.isabs(work):
        raise ParamsError("--work must be an absolute path")
    common = open(_path(root, SCHED_DIR, "run-prompt.md"), encoding="utf-8").read()
    _head, agent, integ, _tail = _blocks(common)
    base = {"package": package, "registers": False, "agent_prompt": agent, "integration_prompt": integ, "commands": {}, "state_root": None, "request_budget": None}
    params = load(package, root)
    if params is None:
        if state_root is not None or request_budget is not None:
            raise ParamsError("package %s has no product parameters; --state-root and --request-budget are not checked against any" % package)
        return dict(base, product_parameters=False)
    probs = validate(params, package)
    if probs:
        raise ParamsError("; ".join(probs))
    sr = work.rstrip("/") + params["state_root"]["path"][len("<WORK>"):]
    budget = params["request_budget"]["value"]
    if state_root is not None and os.path.normpath(state_root) != os.path.normpath(sr):
        raise ParamsError("--state-root %s is not the parameter state root %s" % (state_root, sr), "STATE_ROOT_MISMATCH")
    if request_budget is not None and request_budget != budget:
        raise ParamsError("--request-budget %s is not the parameter value %s" % (request_budget, budget), "REQUEST_BUDGET_MISMATCH")
    pa = params["prompt_additions"]
    head = "\n\nADDITIONAL INSTRUCTIONS (package %s only):\n" % package
    cmds = {c: ["--state-root", sr] for c in params["state_root"]["every_command"]}
    if "plan" in cmds:
        cmds["plan"] += ["--request-budget", str(budget)]  # the first process fixes the budget; later commands use the stored one
    return dict(base, product_parameters=True, state_root=sr, request_budget=budget, commands=cmds,
                agent_prompt=agent.rstrip("\n") + head + pa["reading_list"] + "\n" + pa["agent"] + "\n\n",
                integration_prompt=integ.rstrip("\n") + head + pa["reading_list"] + "\n" + pa["integration"] + "\n\n")


def write(composed, out_dir):
    """Writes composed.json, agent-prompt.md and integration-prompt.md into a NEW directory outside the repository."""
    out = os.path.abspath(out_dir)
    if os.path.commonpath([out, str(REPO_ROOT)]) == str(REPO_ROOT):
        raise ParamsError("--out must be outside the repository")
    os.makedirs(out, exist_ok=True)
    for name, key in (("agent-prompt.md", "agent_prompt"), ("integration-prompt.md", "integration_prompt")):
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(composed[key])
    write_json(os.path.join(out, "composed.json"), {k: v for k, v in composed.items() if k not in ("agent_prompt", "integration_prompt")})
    return out


def enforce(package, command, state_root, request_budget, composed_dir, manual=False, root=None):
    """Runtime check of the product parameters of a scheduled run (called by the CLI before plan, analyze-prepare, kiro-run and deliver of such a package).

    A package without a parameter file (AI-DLC) is never affected, whatever is passed. `manual=True` is the explicit manual mode (`--manual-run`: the
    Pilot script, local experiments): nothing is enforced and the caller says so. Otherwise: the state root must be <WORK>/<package>-state of the parameter
    file, `plan` must carry the parameter request budget (the other commands carry the same value or none: the stored one applies), and `composed_dir`
    (the --out of `scheduled-compose`) must exist and hold exactly the prompts the parameters compose for this WORK. Anything else raises ParamsError
    with a code (the CLI exits 2). Returns None when the package has no parameters or manual, else the composed dict."""
    if manual or load(package, root) is None:
        return None
    if not isinstance(state_root, str) or not state_root:
        raise ParamsError("--state-root is required", "STATE_ROOT_MISMATCH")
    work = os.path.dirname(os.path.abspath(state_root))
    comp = compose(package, work, root=root, state_root=os.path.abspath(state_root), request_budget=request_budget)
    if command == "plan" and request_budget is None:
        raise ParamsError("plan must carry --request-budget %d" % comp["request_budget"], "REQUEST_BUDGET_REQUIRED")
    if not composed_dir or not os.path.isfile(os.path.join(composed_dir, "composed.json")):
        raise ParamsError("the parameters were not composed: run `scheduled-compose --package %s --work %s --out <dir>` and pass --composed <dir> (or --manual-run for a manual run)" % (package, work), "PARAMS_NOT_COMPOSED")
    try:
        rec = read_json(os.path.join(composed_dir, "composed.json"))
        got = {}
        for name, key in (("agent-prompt.md", "agent_prompt"), ("integration-prompt.md", "integration_prompt")):
            with open(os.path.join(composed_dir, name), encoding="utf-8") as f:
                got[key] = f.read()
    except (OSError, ValueError):
        raise ParamsError("composed record unreadable", "PARAMS_NOT_COMPOSED")
    for k in ("package", "state_root", "request_budget"):
        if rec.get(k) != comp[k]:
            raise ParamsError("composed.json %s %r differs from the parameters %r" % (k, rec.get(k), comp[k]), "PARAMS_NOT_COMPOSED")
    pa = load(package, root)["prompt_additions"]
    for key, add in (("agent_prompt", pa["agent"]), ("integration_prompt", pa["integration"])):
        if got[key] != comp[key] or add not in got[key] or pa["reading_list"] not in got[key]:
            raise ParamsError("the effective %s lacks the prompt additions of the parameters" % key.replace("_", " "), "PROMPT_ADDITIONS_ABSENT")
    return comp


# ------------------------------------------------------------------------------------------------ unified daily task (WP12)
DAILY_FILE = "daily.json"
DAILY_SCHEMA = "adp-scheduled-task-definition/v3"
# Final per-package outcomes, the same names and order as `package_outcomes` in docs/ops/scheduled-tasks/daily.json.
PACKAGE_OUTCOMES = ("NO_UPDATES", "SUCCESS_DRAFT_PR_READY", "CI_PENDING", "CI_FAILED", "CARRIED_OVER", "FAILED", "INCOMPLETE")


def discover_packages(root=None):
    """Package ids of packages/*/package.json, daily.json `package_order` first, the rest sorted. A new package joins the daily run by existing."""
    base = _path(root, "packages")
    found = sorted(d for d in os.listdir(base) if os.path.isfile(os.path.join(base, d, "package.json"))) if os.path.isdir(base) else []
    order = [p for p in (read_json(_path(root, SCHED_DIR, DAILY_FILE)).get("package_order") or []) if p in found]
    return order + [p for p in found if p not in order]


def daily_plan(work, root=None):
    """One entry per discovered package: its sub-definition, session cap and the composed commands (`compose`). Nothing is requested or written.

    An entry that cannot be built has `problem` (reason code) and is reported as that package's FAILED outcome; the others are unaffected."""
    entries = []
    for pkg in discover_packages(root):
        rel = os.path.join(SCHED_DIR, pkg + ".json")
        e = {"package": pkg, "definition": rel.replace(os.sep, "/"), "problem": None}
        try:
            if not os.path.isfile(_path(root, rel)):
                raise ParamsError("no sub-definition %s" % rel, "DEFINITION_MISSING")
            d = read_json(_path(root, rel))
            comp = compose(pkg, work, root=root)
            pc = read_json(_path(root, "packages", pkg, "package.json"))
            e.update(session_cap=d["session"]["session_cap"], max_updates_per_session=pc["max_updates_per_session"],
                     state_root=comp["state_root"], request_budget=comp["request_budget"], commands=comp["commands"], product_parameters=comp["product_parameters"])
        except (ParamsError, OSError, ValueError, KeyError) as ex:
            e["problem"] = getattr(ex, "code", "PARAMS_INVALID")
        entries.append(e)
    return entries


def run_daily(entries, runner):
    """Contract of the unified run with an injected `runner(package, stage)` (fake in tests; the Scheduled Task agent in production).

    Stages per package: "detect" -> {"updates": n} (0 means NO_UPDATES: no "analyze" call), "analyze" (A, B, Integration, gates), then "deliver" for every
    analyzed package, one after the other in plan order (the shared index allows ONE adp/ PR; `deliver` itself reports CARRIED_OVER for the others).
    A raised exception or an entry `problem` is that package's FAILED outcome and never stops another package. Returns {package: {"outcome", "detail"}}."""
    out, analyzed = {}, []
    for e in entries:
        p = e["package"]
        if e.get("problem"):
            out[p] = {"outcome": "FAILED", "detail": e["problem"]}
            continue
        try:
            if int((runner(p, "detect") or {}).get("updates", 0)) <= 0:
                out[p] = {"outcome": "NO_UPDATES", "detail": "NO_AI_ANALYSIS"}
                continue
            runner(p, "analyze")
            out[p] = {"outcome": "ANALYZED", "detail": ""}
            analyzed.append(p)
        except Exception as ex:  # one package failing must not stop the others
            out[p] = {"outcome": "FAILED", "detail": type(ex).__name__}
    for p in analyzed:
        try:
            r = runner(p, "deliver") or {}
            o = r.get("outcome")
            if o in PACKAGE_OUTCOMES and o not in ("NO_UPDATES", "CI_FAILED", "FAILED"):
                out[p] = {"outcome": o, "detail": r.get("detail", "")}
            else:  # CI_FAILED, FAILED, unknown or missing: never reported as delivered
                out[p] = {"outcome": "FAILED", "detail": r.get("detail") or (o if o in PACKAGE_OUTCOMES else "UNKNOWN_DELIVER_OUTCOME")}
        except Exception as ex:
            out[p] = {"outcome": "FAILED", "detail": type(ex).__name__}
    return out
