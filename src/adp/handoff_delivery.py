"""Human delivery check, candidate B of WP-OPS-05.5 section 10: a READ-ONLY check of the human's own trusted clone.

The human copies the fixed delivery files of ONE update (from the verified directory of handoff-verify) into their own clone, commits,
pushes and opens the pull request with normal GitHub tooling. This module only looks. It never runs the commands it prints, never writes to
the clone, never contacts a remote and never changes the Write Gate: `deliver --execute` stays WRITE_GATE_BLOCKED and api_endpoint
verification stays NOT_VERIFIABLE. Nothing here approves anything: the verdict DELIVERY_READY_FOR_HUMAN says only that the files in the clone
are exactly the independently verified files and that the checks listed below passed. The Human Gate and the Quality Gate are untouched.

Git access is limited to an argv allowlist (rev-parse, status --porcelain, diff --name-only, cat-file blob) run with GIT_OPTIONAL_LOCKS=0 so
that not even the index is refreshed. Refs are never options: --base is validated once (BASE_REF_INVALID, no git call) and every ref argv uses --end-of-options. Everything else (including any command that could change the clone or a remote) is refused.
Guarantee scope: the two reports are unsigned JSON. Their hash binding detects accidental mismatch only. delivery_check recomputes what it can
(consistency of the verified directory, set of update ids, every check status, counts, identity fields) and never trusts the 'overall' or
'verdict' fields alone, but a forger who can write the verified directory and both reports can still produce consistent files. Independent
verification means re-running handoff-verify and handoff-refetch yourself on the trusted Mac, and a human confirming. DELIVERY_READY_FOR_HUMAN is
never a publication approval and nothing promotes it automatically.
The origin check reuses scheduled.verify_actual_origin (fetch URL and every push URL must be the tracker repository).
"""
import hashlib
import json
import os
import re
import shlex
import subprocess

from . import delivery_run as DR
from . import handoff as HO
from . import handoff_refetch as RF
from . import scheduled as SC
from .util import branch_name, canonical_json, is_inside_git_repo, read_json

PLAN_SCHEMA = "adp-delivery-plan/v1"
VERDICT_NOTE = ("Not a publication approval. Reports are unsigned, so this check detects mistakes, not a forger with write access to the verified "
                "directory. Re-run handoff-verify and handoff-refetch on the trusted Mac and confirm as a human.")
READY = "DELIVERY_READY_FOR_HUMAN"
PROTECTED = ("docs/approvals/", "docs/evidence/", "src/", ".github/")
# "plan" reads only the verified directory and the two reports (no git call, no clone access): the branch name, the file list and the commands
# are known BEFORE pre-commit, so nothing in the order of the runbook refers to a result that only exists after the copy.
MODES = ("plan", "pre-commit", "post-commit")
# Priority of the block codes in the headline verdict; every problem is still listed.
BLOCK_ORDER = ("REPORT_BINDING", "HANDOFF_NOT_CONSISTENT", "HUMAN_GATE_MARKER", "QUALITY_GATE_NOT_PASSED", "HUMAN_DECISION_REQUIRED",
               "ORIGIN_NOT_TRACKER", "UPDATE_ID_REQUIRED", "REPO_UNREADABLE", "BASE_NOT_ORIGIN_MAIN", "PROTECTED_PATH_CHANGED",
               "DELIVERY_TARGET_MISMATCH", "BASE_INDEX_DIFFERS", "BRANCH_NAME_MISMATCH", "BASE_REF_INVALID")
_GIT_ENV = {"GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
# A ref or revision is never an option: first character alphanumeric, so nothing that starts with '-' (or '.', '/', '^', '~', '@') can pass.
_REF = r"[A-Za-z0-9][A-Za-z0-9._/@^~-]{0,199}"
# Base ref given by the human: stricter still, no '..', no '@{', no trailing '.lock' or '/', no whitespace or control characters.
_BASE_REF_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,199}")
_ALLOWED_ARGV = (
    re.compile(r"^git rev-parse HEAD$"),
    re.compile(r"^git rev-parse --abbrev-ref HEAD$"),
    re.compile(r"^git rev-parse --verify --end-of-options %s$" % _REF),
    re.compile(r"^git status --porcelain --untracked-files=all$"),
    re.compile(r"^git diff --name-only --end-of-options %s\.\.\.%s$" % (_REF, _REF)),
    re.compile(r"^git cat-file blob %s:[A-Za-z0-9._/-]{1,200}$" % _REF),
)

# The exact human commands, as TEXT only. Python never runs them. Placeholders are filled by human_commands().
HUMAN_COMMAND_TEMPLATES = (
    "git fetch origin main",
    "BASE=$(git rev-parse --verify origin/main)   # the fetched base commit; every delivery-check below gets it as --base",
    "git switch -c {branch} \"$BASE\"",
    "tar -C {delivery_dir} -cf - {paths} | tar -C {repo_dir} -xf -",
    "PYTHONPATH=src python3 -m adp.cli delivery-check --mode pre-commit --base \"$BASE\" {check_opts}",
    "git add {paths}",
    "git commit -m {commit_message}",
    "PYTHONPATH=src python3 -m adp.cli delivery-check --mode post-commit --base \"$BASE\" {check_opts}   # prints commit=<sha>",
    "git push origin <COMMIT_SHA printed by post-commit>:refs/heads/{branch}",
    "gh pr create --draft --base main --head {branch} --title {title} --body-file {body_file}",
)


class GitRefused(Exception):
    pass


def base_ref_problem(base_ref):
    """True when base_ref is not an acceptable --base value (checked before any git call)."""
    if not isinstance(base_ref, str) or not _BASE_REF_RE.fullmatch(base_ref):  # fullmatch: '$' would accept a trailing newline
        return True
    if re.fullmatch(r"[0-9a-fA-F]+", base_ref) and len(base_ref) != 40:
        return True  # hex-only names are commit ids and must be complete; anything else is ambiguous with an abbreviated id
    return ".." in base_ref or base_ref.endswith(("/", ".lock", ".")) or "//" in base_ref or "@{" in base_ref


def git_readonly(args, cwd):
    """Run an allowlisted read-only git command. Returns (exit code, stdout bytes). Raises GitRefused for any other argv."""
    line = " ".join(args)
    if not args or args[0] != "git" or not any(rx.match(line) for rx in _ALLOWED_ARGV) or any(c in line for c in "\n\r\0"):
        raise GitRefused(line[:60])
    try:
        env = {**os.environ, **_GIT_ENV}
        r = subprocess.run(list(args), cwd=cwd, capture_output=True, timeout=60, env=env)
    except (OSError, subprocess.SubprocessError):
        return 127, b""
    return r.returncode, r.stdout


def _git_text(args, cwd):
    code, out = git_readonly(args, cwd)
    return out.decode("utf-8", "replace") if code == 0 else None


def human_commands(branch, uid, paths, delivery_dir, repo_dir, title, body_file, check_opts=None):
    q = shlex.quote
    if check_opts is None:
        check_opts = "--update-id %s <same --verified-dir, --handoff-report, --refetch-report, --repo-dir and --definition options as before>" % q(uid)
    sub = {"branch": q(branch), "update_id": q(uid), "paths": " ".join(q(p) for p in paths), "delivery_dir": q(delivery_dir),
           "repo_dir": q(repo_dir), "check_opts": check_opts, "commit_message": q(title), "title": q(title), "body_file": q(body_file)}
    return [t.format(**sub) for t in HUMAN_COMMAND_TEMPLATES]


def _porcelain_paths(text):
    out = []
    for ln in text.splitlines():
        if len(ln) < 4:
            continue
        p = ln[3:]
        out.append(p.split(" -> ")[-1].strip('"'))
    return sorted(out)


def _base_index_problem(base_text, delivery_index, uid):
    """The main index at origin/main must equal the delivered index except for the item of this update (the gateway built it from its own view of main)."""
    try:
        new = json.loads(delivery_index.decode("utf-8"))
        base = json.loads(base_text) if base_text else {"items": []}
        rest = lambda d: sorted(canonical_json(i) for i in d.get("items", []) if isinstance(i, dict) and i.get("update_id") != uid)  # noqa: E731
        strip = lambda d: {k: v for k, v in d.items() if k != "items"}  # noqa: E731
        return not (rest(new) == rest(base) and (not base_text or strip(new) == strip(base)))
    except (ValueError, AttributeError, UnicodeDecodeError, TypeError):
        return True


def delivery_check(verified_dir, handoff_report, refetch_report, repo_dir, definition_path, mode, update_id=None, base_ref="origin/main"):
    """See _delivery_check. The result also names the commits that were read: base_sha (what --base resolved to) and head_sha (HEAD), or None."""
    seen = {}
    res = _delivery_check(verified_dir, handoff_report, refetch_report, repo_dir, definition_path, mode, update_id, base_ref, seen)
    res["base_sha"], res["head_sha"] = seen.get("base"), seen.get("head")
    return res


def _delivery_check(verified_dir, handoff_report, refetch_report, repo_dir, definition_path, mode, update_id, base_ref, seen):
    """Returns a result dict: verdict (DELIVERY_READY_FOR_HUMAN or BLOCKED_<CODE>), problems [(code, detail)], and, when ready, the plan.
    Raises RF.RefetchError when the verified directory cannot be read at all. Read-only on repo_dir."""
    if mode not in MODES:
        raise ValueError("mode")
    if base_ref_problem(base_ref):
        return _result([("BASE_REF_INVALID", "--base is not a plain ref name or 40-hex commit")], None)
    files, man, hprobs = RF.load_verified(verified_dir)
    problems = []

    def add(code, detail=""):
        problems.append((code, detail[:160]))

    for c in hprobs:
        add("HUMAN_GATE_MARKER" if c in ("HUMAN_REVIEW_MARKER_PRESENT", "NOT_REVIEW_REQUIRED") else "HANDOFF_NOT_CONSISTENT", c)
    sha = man["manifest_sha256"]
    if not RF.report_bound_to(handoff_report, sha) or not RF.report_bound_to(refetch_report, sha):
        add("REPORT_BINDING", "a report is not bound to this handoff manifest")
    if not isinstance(handoff_report, dict) or handoff_report.get("verdict") != HO.VERDICT_CONSISTENT or handoff_report.get("problems"):
        add("HANDOFF_NOT_CONSISTENT", "handoff-verify report is not HANDOFF_CONSISTENT")
    elif handoff_report.get("schema") != HO.REPORT_SCHEMA or handoff_report.get("provenance_manifest_sha256") != man["provenance_manifest_sha256"] \
            or handoff_report.get("write_gate") != "BLOCKED" or handoff_report.get("publication_approval") != "NONE":
        add("REPORT_BINDING", "handoff-verify report header differs from the manifest")
    if not isinstance(refetch_report, dict) or refetch_report.get("schema") != RF.REPORT_SCHEMA:
        add("REPORT_BINDING", "not an independent verification report")
    elif refetch_report.get("provenance_manifest_sha256") != man["provenance_manifest_sha256"] \
            or refetch_report.get("original_trust_state") != man["trust_state"]:
        add("REPORT_BINDING", "refetch report names another provenance or trust state")
    else:
        for code, detail in RF.report_problems(refetch_report, man):
            add(code, detail)
    if man["quality_gate"]["verdict"] not in HO.GATE_OK:
        add("QUALITY_GATE_NOT_PASSED", man["quality_gate"]["verdict"])
    uids = [u["update_id"] for u in man["updates"]]
    uid = update_id
    if uid is None and len(uids) == 1:
        uid = uids[0]
    if uid not in uids:
        add("UPDATE_ID_REQUIRED", "--update-id must name one of the %d update(s) of the archive (one PR per update)" % len(uids))
        return _result(problems, None)
    rec = json.loads(files["run/records/%s.json" % uid].decode("utf-8"))
    delivery = {d["repo_path"]: files[d["archive_path"]] for d in man["delivery"] if d["update_id"] == uid}
    want_paths = sorted(delivery)
    fixed = {p: hashlib.sha256(delivery[p]).hexdigest() for p in want_paths}
    branch = branch_name(uid, rec["content_sha256"])

    def make_plan():
        gate = json.loads(files["run/gate-result.json"].decode("utf-8"))
        return {"update_id": uid, "branch": branch, "content_sha256": rec["content_sha256"], "mode": mode, "pr_title": DR.pr_title(rec),
                "pr_body": DR.pr_body(rec, gate, {p: delivery[p] for p in want_paths}), "files": [{"path": p, "sha256": fixed[p]} for p in want_paths],
                "handoff_manifest_sha256": sha, "trust_state": man["trust_state"], "refetch_overall": refetch_report["overall"],
                "refetched_at": refetch_report.get("refetched_at"), "environment_claim": refetch_report.get("environment_claim")}

    if mode == "plan":  # no git, no clone access: only the verified directory and the two reports
        return _result(problems, None if problems else make_plan())

    # origin: fetch URL and every push URL must be the tracker repository
    try:
        definition = read_json(definition_path)
        origin_problems = SC.verify_actual_origin(definition, (definition.get("repository") or {}).get("tracker") or "", None, repo_dir)
    except (OSError, ValueError, AttributeError):
        origin_problems = ["definition unreadable"]
    if origin_problems:
        add("ORIGIN_NOT_TRACKER", "; ".join(origin_problems[:2]))
    if not is_inside_git_repo(os.path.abspath(repo_dir)):
        add("REPO_UNREADABLE", "repo dir is not a git work tree")
        return _result(problems, None)
    head = _git_text(["git", "rev-parse", "HEAD"], repo_dir)
    base = _git_text(["git", "rev-parse", "--verify", "--end-of-options", base_ref], repo_dir)
    status = _git_text(["git", "status", "--porcelain", "--untracked-files=all"], repo_dir)
    seen["base"], seen["head"] = (base or "").strip() or None, (head or "").strip() or None
    if None in (head, base, status):
        add("REPO_UNREADABLE", "HEAD, %s or status could not be read" % base_ref)
        return _result(problems, None)
    if mode == "pre-commit":
        if head.strip() != base.strip():
            add("BASE_NOT_ORIGIN_MAIN", "HEAD is not %s" % base_ref)
        changed = _porcelain_paths(status)
    else:
        if status.strip():
            add("DELIVERY_TARGET_MISMATCH", "the work tree is not clean after the commit")
        diff = _git_text(["git", "diff", "--name-only", "--end-of-options", "%s...HEAD" % base_ref], repo_dir)
        if diff is None:
            add("REPO_UNREADABLE", "diff against %s could not be read" % base_ref)
            return _result(problems, None)
        changed = sorted(x for x in diff.splitlines() if x)
        name = _git_text(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo_dir)
        if (name or "").strip() != branch:
            add("BRANCH_NAME_MISMATCH", "branch name is not %s" % branch)
    if any(p.lower().startswith(PROTECTED) for p in changed):
        add("PROTECTED_PATH_CHANGED", "changes under a protected path")
    if changed != want_paths:
        add("DELIVERY_TARGET_MISMATCH", "changed paths differ from the delivery set (extra: %d, missing: %d)" % (
            len(set(changed) - set(want_paths)), len(set(want_paths) - set(changed))))
    for p in want_paths:
        if mode == "pre-commit":
            full = os.path.join(repo_dir, *p.split("/"))
            try:
                if os.path.islink(full) or not os.path.isfile(full):
                    raise OSError
                got = RF.sha256_file(full)
            except OSError:
                got = None
        else:
            code, blob = git_readonly(["git", "cat-file", "blob", "HEAD:%s" % p], repo_dir)
            got = hashlib.sha256(blob).hexdigest() if code == 0 else None
        if got != fixed[p]:
            add("DELIVERY_TARGET_MISMATCH", "%s differs from the verified file" % p)
    code, blob = git_readonly(["git", "cat-file", "blob", "%s:%s" % (base_ref, DR.SITE_INDEX_PATH)], repo_dir)
    if _base_index_problem(blob.decode("utf-8", "replace") if code == 0 else "", delivery[DR.SITE_INDEX_PATH], uid):
        add("BASE_INDEX_DIFFERS", "data/site-data/index.json at %s differs from the index the gateway merged into" % base_ref)
    plan = None if problems else make_plan()
    return _result(problems, plan)


def _result(problems, plan):
    codes = [c for c, _ in problems]
    verdict = READY
    if codes:
        verdict = "BLOCKED_" + next((b for b in BLOCK_ORDER if b in codes), codes[0])
    return {"verdict": verdict, "problems": problems, "plan": plan, "write_gate": "BLOCKED (unchanged)", "human_gate": "REQUIRED",
            "note": VERDICT_NOTE}


def pr_body_text(plan):
    """The existing delivery_run.pr_body text plus a short provenance block. No new body wording beyond the block."""
    return plan["pr_body"] + "\n\n" + "\n".join([
        "Provenance (separate from the archived Trust Provenance, nothing here is an approval):",
        "- trust_state as recorded: `%s`" % plan["trust_state"],
        "- independent refetch on the human machine: `%s` at %s" % (plan["refetch_overall"], plan["refetched_at"]),
        "- handoff_manifest_sha256: `%s`" % plan["handoff_manifest_sha256"], ""])


def plan_document(plan, verified_dir, repo_dir, body_file, check_opts=None):
    paths = [f["path"] for f in plan["files"]]
    return {"schema": PLAN_SCHEMA, "update_id": plan["update_id"], "branch": plan["branch"], "content_sha256": plan["content_sha256"],
            "pr_title": plan["pr_title"], "files": plan["files"], "handoff_manifest_sha256": plan["handoff_manifest_sha256"],
            "verdict": READY, "write_gate": "BLOCKED (unchanged)", "human_gate": "REQUIRED",
            "commands_note": "TEXT ONLY. Python never runs these. The human runs them in their own clone.",
            "commands": human_commands(plan["branch"], plan["update_id"], paths, os.path.join(os.path.abspath(verified_dir), "delivery", plan["update_id"]),
                                       os.path.abspath(repo_dir), plan["pr_title"], body_file, check_opts)}
