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


def actual_origin(cwd=None):
    """The real clone origin: `git remote get-url origin` run in cwd. None when it cannot be read (read only, no network)."""
    try:
        r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=cwd, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    out = r.stdout.strip()
    return out if r.returncode == 0 and out else None


def verify_actual_origin(definition, repo, claimed_origin=None, cwd=None):
    """verify_target against the origin git reports. A claimed --origin-url is only an assertion: it must equal the real
    origin, so it can never substitute for it. A missing real origin is a failure, never a pass."""
    real = actual_origin(cwd)
    if real is None:
        return ["clone origin could not be read with `git remote get-url origin`; the origin is not verified"]
    problems = []
    if claimed_origin is not None and claimed_origin.strip() != real:
        problems.append("--origin-url does not match the actual git origin")
    return problems + verify_target(definition, repo, real)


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
