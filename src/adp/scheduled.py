"""Target repository check for a Scheduled Task run. Pure checks, no network, no writes.

A scheduled run reads and (through a reviewed Pull Request) proposes changes in exactly one tracker repository. The check
refuses a run whose --repo, clone origin or definition point at another repository (for example the upstream project).
"""
import json
import re

REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
ORIGIN_RE = re.compile(r"^(?:https://github\.com/|git@github\.com:)([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
FAILURE_CODE = "FAILED_REPO_MISMATCH"


def origin_slug(url):
    """owner/name of a GitHub clone URL (https or ssh form), or None."""
    m = ORIGIN_RE.match((url or "").strip())
    return m.group(1) if m else None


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
