"""Guards of the automatic Pages deployment (.github/workflows/auto-deploy-pages.yml). No network call except `smoke`, no write.

  guard: decides from git alone whether the commit may be deployed. Only the tip of main is deployed. A commit that is an ancestor
         of a newer main is skipped (an older run must never overwrite a newer site). A commit not reachable from main is refused.
  smoke: after the deployment, the public page must answer 200 and carry the site name.

Usage: python3 -m adp.deploy_guard guard --sha <sha> [--main-ref origin/main]
       python3 -m adp.deploy_guard smoke --url <page url>
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.request

DEPLOY, SKIP_SUPERSEDED, REFUSE = "DEPLOY", "SKIP_SUPERSEDED", "REFUSE_NOT_ON_MAIN"
SITE_NAME = "Agentic Dev Pulse"


def decide(sha, main_sha, is_ancestor_of_main):
    """sha: the commit that triggered the run. main_sha: the current tip of main. is_ancestor_of_main(sha): bool."""
    if not sha or not main_sha:
        return REFUSE
    if sha == main_sha:
        return DEPLOY
    return SKIP_SUPERSEDED if is_ancestor_of_main(sha) else REFUSE


def _git(*args):
    return subprocess.run(("git",) + args, capture_output=True, text=True)


def git_decide(sha, main_ref="origin/main"):
    tip = _git("rev-parse", "--verify", main_ref + "^{commit}")
    if tip.returncode != 0:
        return REFUSE
    return decide(sha, tip.stdout.strip(), lambda s: _git("merge-base", "--is-ancestor", s, main_ref).returncode == 0)


def smoke_check(fetch, url, attempts=5, wait=10, sleep=time.sleep):
    """fetch(url) -> (status, text). Returns (ok, detail). A new Pages deployment can take a moment to answer, hence the retries."""
    detail = "no attempt"
    for n in range(attempts):
        try:
            status, text = fetch(url)
            if status == 200 and SITE_NAME in text:
                return True, "HTTP 200 and site name present"
            detail = "HTTP %s, site name %s" % (status, "present" if SITE_NAME in (text or "") else "missing")
        except Exception as e:  # network error: retry, then fail
            detail = "request failed: %s" % str(e)[:80]
        if n + 1 < attempts:
            sleep(wait)
    return False, detail


def _fetch(url):
    if not url.startswith("https://"):
        raise ValueError("smoke url must be https")
    with urllib.request.urlopen(url, timeout=20) as r:  # noqa: S310 (https enforced above)
        return r.status, r.read(2_000_000).decode("utf-8", "replace")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="adp.deploy_guard")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("guard")
    g.add_argument("--sha", required=True)
    g.add_argument("--main-ref", default="origin/main")
    s = sub.add_parser("smoke")
    s.add_argument("--url", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "guard":
        verdict = git_decide(a.sha, a.main_ref)
        print("deploy-guard %s %s" % (verdict, a.sha))
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write("proceed=%s\n" % ("true" if verdict == DEPLOY else "false"))
        # a superseded run is a normal end; a commit outside main is an error
        return 1 if verdict == REFUSE else 0
    ok, detail = smoke_check(_fetch, a.url)
    print("deploy-smoke %s: %s" % ("PASSED" if ok else "FAILED", detail))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
