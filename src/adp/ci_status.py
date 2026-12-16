"""CI result for ONE commit SHA, read through GET only (`gh api`). Used by the Scheduled Task twice: for TARGET_SHA (the main
the run started from) and for the head SHA of the Draft PR it created. A success of any other commit is never reused:
every check run must carry the asked SHA as its head_sha, otherwise it is ignored.

States (distinct on purpose):
  CI_PASSED    every required check run exists for the SHA and concluded success
  CI_FAILED    a required check run concluded with anything but success (failure, cancelled, timed_out, skipped, ...)
  CI_NOT_RUN   at least one required check run does not exist for the SHA (and none failed)
  CI_PENDING   a required check run exists but is queued or in progress (single look, no waiting)
  CI_TIMEOUT   waiting was requested and the wait time ran out while checks were missing or pending
CI_PENDING, CI_NOT_RUN and CI_TIMEOUT mean: keep the Draft PR, report, stop. Nothing is retried, merged or approved here.
"""
import re
import time

REQUIRED_CHECKS = ("publication-check", "python", "site")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
STATES = ("CI_PASSED", "CI_FAILED", "CI_NOT_RUN", "CI_PENDING", "CI_TIMEOUT")


class CiError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


def pr_head_sha(api, repo, number):
    d = api("repos/%s/pulls/%d" % (repo, int(number)))
    sha = ((d or {}).get("head") or {}).get("sha") if isinstance(d, dict) else None
    if not isinstance(sha, str) or not SHA_RE.match(sha.lower()):
        raise CiError("PR_HEAD_UNREADABLE")
    return sha.lower()


def classify(check_runs, sha, required=REQUIRED_CHECKS):
    """(state, {name: "success"|"failure:<conclusion>"|"pending:<status>"|"missing"}) for one SHA."""
    latest = {}
    for r in check_runs or ():
        if not isinstance(r, dict) or str(r.get("head_sha", "")).lower() != sha or r.get("name") not in required:
            continue
        if r["name"] not in latest or (r.get("id") or 0) > (latest[r["name"]].get("id") or 0):
            latest[r["name"]] = r  # a re-run replaces the older run of the same check
    detail, failed, pending, missing = {}, False, False, False
    for name in required:
        r = latest.get(name)
        if r is None:
            detail[name], missing = "missing", True
        elif r.get("status") != "completed":
            detail[name], pending = "pending:%s" % r.get("status"), True
        elif r.get("conclusion") == "success":
            detail[name] = "success"
        else:
            detail[name], failed = "failure:%s" % r.get("conclusion"), True
    if failed:
        return "CI_FAILED", detail
    if missing:
        return "CI_NOT_RUN", detail
    return ("CI_PENDING" if pending else "CI_PASSED"), detail


def check_sha(api, repo, sha, required=REQUIRED_CHECKS, wait_s=0, interval_s=30, clock=time.monotonic, sleep=time.sleep):
    """Returns {"sha", "state", "checks", "requests"}. Raises CiError when the API cannot be read (never a pass)."""
    if not REPO_RE.match(repo or "") or not SHA_RE.match(str(sha).lower()):
        raise CiError("BAD_INPUT")
    sha = sha.lower()
    start, requests = clock(), 0
    while True:
        d = api("repos/%s/commits/%s/check-runs?per_page=100" % (repo, sha))
        requests += 1
        if not isinstance(d, dict) or not isinstance(d.get("check_runs"), list):
            raise CiError("CHECK_RUNS_UNREADABLE")
        state, detail = classify(d["check_runs"], sha, required)
        if state in ("CI_PASSED", "CI_FAILED") or wait_s <= 0:
            return {"sha": sha, "state": state, "checks": detail, "requests": requests}
        if clock() - start >= wait_s:
            return {"sha": sha, "state": "CI_TIMEOUT", "checks": detail, "requests": requests}
        sleep(interval_s)
