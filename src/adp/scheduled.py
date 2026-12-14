"""Target repository check for a Scheduled Task run. Pure checks, no network, no writes.

A scheduled run reads and (through a reviewed Pull Request) proposes changes in exactly one tracker repository. The check
refuses a run whose --repo, clone origin or definition point at another repository (for example the upstream project).
"""
import json
import re
import subprocess

REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
ORIGIN_RE = re.compile(r"^(?:https://github\.com/|git@github\.com:)([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
FAILURE_CODE = "FAILED_REPO_MISMATCH"


def origin_slug(url):
    """owner/name of a GitHub clone URL (https or ssh form), or None."""
    m = ORIGIN_RE.match((url or "").strip())
    return m.group(1) if m else None


def _git_urls(args, cwd):
    """Output lines of a git command, or None when it cannot be read (read only, no network)."""
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = [x.strip() for x in r.stdout.splitlines() if x.strip()]
    return lines if r.returncode == 0 and lines else None


def actual_origin(cwd=None):
    """The real clone (fetch) origin: `git remote get-url origin` run in cwd. None when it cannot be read.
    git applies url.<base>.insteadOf rewriting here, so this is the URL git would really read from."""
    lines = _git_urls(["remote", "get-url", "origin"], cwd)
    return lines[0] if lines and len(lines) == 1 else None


def actual_push_urls(cwd=None):
    """Every URL `git push origin` would write to (`git remote get-url --push --all origin`, pushInsteadOf applied).
    Without a configured pushurl git pushes to the fetch URL. None when it cannot be read."""
    return _git_urls(["remote", "get-url", "--push", "--all", "origin"], cwd)


def _inside_work_tree(cwd):
    out = _git_urls(["rev-parse", "--is-inside-work-tree"], cwd)
    return out == ["true"]


def verify_actual_origin(definition, repo, claimed_origin=None, cwd=None):
    """verify_target against the origin git reports, for the fetch URL and for every push URL. A claimed --origin-url is
    only an assertion: it must equal the real fetch origin, so it can never substitute for it. A missing real origin or
    push URL is a failure, never a pass. Problem texts never contain the URLs themselves (they may carry credentials
    or an internal gateway host)."""
    if cwd is not None and not _inside_work_tree(cwd):
        return ["the checked directory is not a git work tree; the origin is not verified"]
    real = actual_origin(cwd)
    if real is None:
        return ["clone origin could not be read with `git remote get-url origin` (missing or several fetch URLs); the origin is not verified"]
    pushes = actual_push_urls(cwd)
    if pushes is None:
        return ["push URL could not be read with `git remote get-url --push --all origin`; the push target is not verified"]
    problems = []
    if claimed_origin is not None and claimed_origin.strip() != real:
        problems.append("--origin-url does not match the actual git origin")
    problems += verify_target(definition, repo, real)
    tracker = ((definition.get("repository") if isinstance(definition, dict) else None) or {}).get("tracker")
    for i, url in enumerate(pushes, 1):
        slug = origin_slug(url)
        if slug is None or not tracker or slug.lower() != str(tracker).lower():
            problems.append("push URL %d of %d is not the tracker repository %s" % (i, len(pushes), tracker))
    return problems


def verify_target(definition, repo, origin_url=None):
    """Returns a list of problems (empty: the run may continue). `definition` is a scheduled-task JSON object."""
    problems = []
    if not isinstance(repo, str) or not REPO_RE.match(repo):
        return ["--repo is not a valid owner/name"]
    block = definition.get("repository") if isinstance(definition, dict) else None
    tracker = (block or {}).get("tracker")
    upstream = (block or {}).get("upstream")
    if not tracker or not REPO_RE.match(str(tracker)):
        problems.append("definition has no valid repository.tracker")
        return problems
    if repo.lower() != tracker.lower():
        problems.append("--repo %s is not the tracker repository %s of the definition" % (repo, tracker))
    if upstream and repo.lower() == str(upstream).lower():
        problems.append("--repo is the upstream project, which this task never writes to")
    if (block or {}).get("clone") != "git clone https://github.com/%s.git" % tracker:
        problems.append("definition clone command does not match the tracker repository")
    if origin_url is not None:
        slug = origin_slug(origin_url)
        if slug is None or slug.lower() != tracker.lower():
            problems.append("clone origin is not the tracker repository %s" % tracker)
    return problems


def verify_target_file(path, repo, origin_url=None):
    with open(path, encoding="utf-8") as f:
        return verify_target(json.load(f), repo, origin_url)


def verify_actual_origin_file(path, repo, claimed_origin=None, cwd=None):
    with open(path, encoding="utf-8") as f:
        return verify_actual_origin(json.load(f), repo, claimed_origin, cwd)
