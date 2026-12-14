#!/usr/bin/env python3
"""Evidence Integrity check. Exit 0 only if no violation (and, under CI, no STRICT_* gap).

Usage: python3 scripts/evidence_integrity_check.py [--root DIR] [--base-ref REF] [--require-approved-anchor]
The module is imported from next to this script, so a copy extracted from the base branch checks a pull request tree
with the base branch's rules. There is no flag to skip a check; strict mode follows GITHUB_ACTIONS, CI, ADP_EVIDENCE_STRICT=1.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from adp import evidence_integrity as E  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="repository to check (default: this repository)")
    ap.add_argument("--base-ref", default=None, help="base branch ref, e.g. origin/main")
    ap.add_argument("--require-approved-anchor", action="store_true", help="fail while the trust anchor is a candidate")
    ap.add_argument("--live-anchor", action="store_true", help="read an approved anchor's GitHub review from the API (GITHUB_TOKEN) instead of the committed copy")
    a = ap.parse_args(argv)
    src = None
    if a.live_anchor:
        import os
        from adp import anchor_approval as AA
        src = AA.live_review_source(os.environ.get("GITHUB_TOKEN"))
    res = E.verify(a.root, base_ref=a.base_ref, require_approved_anchor=a.require_approved_anchor, anchor_review_source=src)
    if a.base_ref:
        ch = E.validator_changes(a.root, a.base_ref)
        if ch:
            res.note("VALIDATOR_CHANGED_VS_BASE", "validator files differ from %s: %s. Review them as security-sensitive; CI also runs the base copy" % (a.base_ref, ", ".join(ch)))
    for line in res.lines():
        print(line)
    state = "PASSED" if res.ok else "FAILED"
    if res.ok and not res.ci_acceptable:
        state += " (LIMITED)"
    print("evidence-integrity %s: %d violations, %d notices, strict=%s" % (state, len(res.violations), len(res.notices), res.strict))
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
