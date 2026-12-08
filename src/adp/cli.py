"""Command line entry: python3 -m adp.cli run --package aidlc --out DIR [--repo owner/name] [--local-enable]

Reads GitHub only through `gh api` GET. Delivery is a dry run. Remote writes cannot be enabled from here.
--local-enable enables the package's ELIGIBLE GitHub sources in memory for this run only (sources.json is not changed).
"""
import argparse
import sys

from . import adapters as A
from . import delivery as D
from . import pipeline as PL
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
    a = ap.parse_args(argv)
    now = utc_now()
    reg = Registry.load(now=now)
    overrides = []
    if a.local_enable:
        reg, overrides = PL.local_enable(read_json(REGISTRY_PATH), a.package, now)
    cfg, gate_cfg = load_package(a.package, reg)
    client = A.GhApiClient()
    remote, target = None, "NONE"
    if a.repo:
        # enabled=True allows reads; env={} means ADP_ENABLE_REMOTE_WRITES is never seen, so every write is refused.
        remote = D.GhApiRemote(a.repo, A.GhApiClient._run, enabled=True, env={})
        target = "REAL_REMOTE_READ_ONLY:" + a.repo
    published = PL.load_published(a.data_dir)
    try:
        s = PL.run_package(reg, cfg, gate_cfg, PL.github_adapters(reg, a.package, client), now, a.out, remote=remote,
                           published=published, overrides=overrides, delivery_target=target)
    except D.DeliveryError as e:
        # Fails closed: no run-summary.json is written, so the non-zero exit is the failure signal.
        print("package=%s state=FAILED reason_code=%s (remote read failed, no summary written)" % (a.package, e.code),
              file=sys.stderr)
        return 2
    print("package=%s state=%s outcome=%s gate=%s delivery=%s records=%d" % (
        s["package"], s["package_state"], s["outcome"], s["gate_verdict"], s["delivery"], len(s["records"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
