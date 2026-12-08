"""Command line entry: python3 -m adp.cli run --package aidlc --out DIR [--repo owner/name] [--local-enable]

Reads GitHub only through `gh api` GET. Delivery is a dry run. Remote writes cannot be enabled from here.
--local-enable enables the package's ELIGIBLE GitHub sources in memory for this run only (sources.json is not changed).
"""
import argparse
import os
import sys

from . import adapters as A
from . import agentic as AG
from . import delivery as D
from . import pipeline as PL
from . import publish_check as PC
from . import remote_state as RS
from . import scheduled as SC
from .package import load_package
from .registry import Registry
from .util import read_json, utc_now
from .registry import REGISTRY_PATH


def main(argv=None):
    ap = argparse.ArgumentParser(prog="adp")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--package", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--repo", default=None, help="owner/name for read-only delivery re-checks (dry run)")
    r.add_argument("--data-dir", default="data", help="published records directory (read for re-run dedupe)")
    r.add_argument("--local-enable", action="store_true")
    r.add_argument("--mode", choices=("initial", "incremental"), default="initial",
                   help="initial: read all pages up to --max-pages (full, bounded). incremental: read releases newest "
                        "first and stop at the first page with an already published item (cheap, usually 1 page per source)")
    r.add_argument("--max-pages", type=int, default=10, help="page cap per endpoint (100 items per page); a hit cap means a non-exhaustive scope")
    pl = sub.add_parser("plan", help="collect and plan only (no records, no template path); writes plan.json and plan-summary.json")
    pl.add_argument("--package", required=True)
    pl.add_argument("--out", required=True)
    pl.add_argument("--repo", default=None, help="owner/name; read the remote main published state (read-only)")
    pl.add_argument("--data-dir", default="data")
    pl.add_argument("--local-enable", action="store_true")
    pl.add_argument("--max-pages", type=int, default=10)
    pr = sub.add_parser("analyze-prepare", help="collect, plan and write analysis-input/<update_id>.json for the Kiro agent")
    pr.add_argument("--package", required=True)
    pr.add_argument("--out", required=True)
    pr.add_argument("--select", action="append", default=None, help="update_id to analyze (repeatable); default: latest stable")
    pr.add_argument("--latest-stable", type=int, default=1)
    pr.add_argument("--data-dir", default="data")
    pr.add_argument("--repo", default=None, help="owner/name; read the remote main published state, open PRs and orphan "
                    "branches (read-only) so already proposed updates are not analyzed again")
    pr.add_argument("--local-enable", action="store_true")
    pr.add_argument("--max-pages", type=int, default=10)
    pr.add_argument("--max-input-chars", type=int, default=None,
                    help="raise the bundle budget (default %d, ceiling %d) to read a larger CHANGELOG section whole; costs more credits"
                    % (AG.MAX_INPUT_CHARS, AG.MAX_INPUT_CHARS_CEILING))
    ing = sub.add_parser("analyze-ingest", help="validate analysis-output/<update_id>.json, build records, Gate, dry run, site preview")
    ing.add_argument("--package", required=True)
    ing.add_argument("--out", required=True)
    ing.add_argument("--repo", default=None, help="owner/name for read-only delivery re-checks (dry run)")
    ing.add_argument("--local-enable", action="store_true")
    pc = sub.add_parser("publish-check", help="decide publishability of the repository data/ directory by positive evidence")
    pc.add_argument("--dir", default=str(PC.CANONICAL_DATA_DIR), help="must be the repository data/ directory")
    pc.add_argument("--allow-any-dir-for-tests", action="store_true", help=argparse.SUPPRESS)
    sc = sub.add_parser("scheduled-check", help="verify that --repo and the clone origin are the tracker repository of a Scheduled Task definition")
    sc.add_argument("--definition", required=True, help="docs/ops/scheduled-tasks/<package>.json")
    sc.add_argument("--repo", required=True)
    sc.add_argument("--origin-url", default=None, help="output of `git remote get-url origin`")
    a = ap.parse_args(argv)
    if a.cmd == "scheduled-check":
        try:
            probs = SC.verify_target_file(a.definition, a.repo, a.origin_url)
        except (OSError, ValueError) as e:
            probs = ["definition unreadable: %s" % str(e)[:80]]
        for p in probs:
            print("scheduled-check %s: %s" % (SC.FAILURE_CODE, p), file=sys.stderr)
        print("scheduled-check %s" % ("FAILED (%d problem(s))" % len(probs) if probs else "PASSED"))
        return 2 if probs else 0
    if a.cmd == "publish-check":
        # The test seam needs both the flag and an environment variable, so a stray flag alone cannot disable the rule.
        allow = a.allow_any_dir_for_tests and os.environ.get("ADP_TEST_ALLOW_ANY_DIR") == "1"
        errs = PC.check_published(a.dir, allow_any_dir=allow)
        for code, detail in errs:
            print("publish-check REJECTED %s: %s" % (code, detail), file=sys.stderr)
        print("publish-check %s" % ("FAILED (%d problem(s))" % len(errs) if errs else "PASSED"))
        return 1 if errs else 0
    now = utc_now()
    if a.cmd in ("analyze-prepare", "analyze-ingest"):
        return _agentic(a, now)
    if a.cmd == "plan":
        return _plan(a, now)
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    if a.max_pages < 1:
        ap.error("--max-pages must be at least 1")
    client = A.GhApiClient(include_headers=True)
    remote, target = None, "NONE"
    published, open_prs, orphans, origin = None, None, None, "LOCAL_DATA_DIR"
    if a.repo:
        # The remote main branch is the canonical published state. A read failure stops the run (exit 2).
        try:
            st = RS.load_remote_state(client, a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable, no summary written)" % (
                a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
        origin = "REMOTE_MAIN:%s" % a.repo
    if a.repo:
        # enabled=True allows reads; env={} means ADP_ENABLE_REMOTE_WRITES is never seen, so every write is refused.
        remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env={})
        target = "REAL_REMOTE_READ_ONLY:" + a.repo
    if published is None:
        published = PL.load_published(a.data_dir)
    adapters = PL.github_adapters(reg, a.package, client, a.mode, a.max_pages, set(published))
    try:
        s = PL.run_package(reg, cfg, gate_cfg, adapters, now, a.out, remote=remote,
                           published=published, overrides=overrides, delivery_target=target, open_prs=open_prs,
                           orphan_branches=orphans, refresh_mode=a.mode, max_pages=a.max_pages, published_origin=origin)
    except D.DeliveryError as e:
        # Fails closed: no run-summary.json is written, so the non-zero exit is the failure signal.
        print("package=%s state=FAILED reason_code=%s (remote read failed, no summary written)" % (a.package, e.code),
              file=sys.stderr)
        return 2
    print("package=%s state=%s outcome=%s gate=%s delivery=%s records=%d" % (
        s["package"], s["package_state"], s["outcome"], s["gate_verdict"], s["delivery"], len(s["records"])))
    return 0


def _plan(a, now):
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, _ = load_package(a.package, reg)
    if a.max_pages < 1:
        print("--max-pages must be at least 1", file=sys.stderr)
        return 2
    client = A.GhApiClient(include_headers=True)
    published, open_prs, orphans, origin = None, None, None, "LOCAL_DATA_DIR"
    if a.repo:
        try:
            st = RS.load_remote_state(client, a.repo)
        except RS.RemoteStateError as e:
            print("package=%s state=FAILED reason_code=%s (remote published state unreadable)" % (a.package, e.code), file=sys.stderr)
            return 2
        published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
        origin = "REMOTE_MAIN:%s" % a.repo
    if published is None:
        published = PL.load_published(a.data_dir)
    adapters = PL.github_adapters(reg, a.package, client, "initial", a.max_pages, set(published))
    s = PL.plan_only(reg, cfg, adapters, now, a.out, published=published, open_prs=open_prs, orphan_branches=orphans,
                     overrides=overrides, published_origin=origin)
    print("package=%s state=%s outcome=%s to_process=%d" % (s["package"], s["package_state"], s["outcome"], len(s["to_process"])))
    return 0


def _agentic(a, now):
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    if a.cmd == "analyze-prepare":
        if a.max_pages < 1 or a.latest_stable < 1:
            print("--max-pages and --latest-stable must be at least 1", file=sys.stderr)
            return 2
        if a.max_input_chars is not None and not 1000 <= a.max_input_chars <= AG.MAX_INPUT_CHARS_CEILING:
            print("--max-input-chars must be between 1000 and %d" % AG.MAX_INPUT_CHARS_CEILING, file=sys.stderr)
            return 2
        client = A.GhApiClient(include_headers=True)
        published, open_prs, orphans = None, None, None
        if a.repo:
            try:
                st = RS.load_remote_state(client, a.repo)
            except RS.RemoteStateError as e:
                print("package=%s state=FAILED reason_code=%s (remote published state unreadable)" % (a.package, e.code), file=sys.stderr)
                return 2
            published, open_prs, orphans = st["published"], st["open_prs"], st["orphan_branches"]
        if published is None:
            published = PL.load_published(a.data_dir)
        adapters = PL.github_adapters(reg, a.package, client, "initial", a.max_pages, set(published))
        try:
            s = AG.prepare(reg, cfg, gate_cfg, adapters, now, a.out, select=a.select, latest_stable=a.latest_stable,
                           published=published, open_prs=open_prs, orphan_branches=orphans, max_input_chars=a.max_input_chars,
                           overrides=overrides)
        except AG.AgenticError as e:
            print("analyze-prepare failed: %s" % e, file=sys.stderr)
            return 2
        print("package=%s state=%s selected=%s" % (s["package"], s["package_state"], ",".join(s["selected"]) or "none"))
        return 0
    remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env={}) if a.repo else None
    published = PL.load_published("data")
    s = AG.ingest(reg, cfg, gate_cfg, a.out, now, remote=remote, published=published, overrides=overrides)
    print("package=%s accepted=%d gate=%s results=%s" % (
        s["package"], len(s["accepted"]), s["gate_verdict"], ",".join("%s:%s" % (r["update_id"], r["result"]) for r in s["results"])))
    return 0 if s["accepted"] and s["gate_verdict"] in ("PASS", "REVIEW") else 1


if __name__ == "__main__":
    sys.exit(main())
