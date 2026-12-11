#!/usr/bin/env python3
"""Re-run the Quality Gate on the committed backfill candidate records and compare with the committed gate results.

Offline and read-only for the repository: it needs no network, no model and writes only to a temporary directory.
The plan.json of the original runs lives in the work tree and is not committed, so a minimal plan is rebuilt from each
committed record (one NEW candidate, COMPLETE state). Verdict and reason codes are compared with the committed
`gate-result.json`. The only expected difference is `permission.*` failures that say SOURCE_DISABLED: the current
registry has the collection sources disabled while the committed runs used a local enable. That difference is
reported separately and is not counted as a mismatch.

With `--local-enable-in-memory` the registry is the formal one with the package's ELIGIBLE GitHub sources enabled in memory, as the original
runs did (`adp.pipeline.local_enable`, who `adp-local-dry-run`). sources.json is never changed. This shows that the SOURCE_DISABLED difference
comes from the formal registry (enabled false for every source) and not from the records. It is a verification setting, not a decision to
enable a source.

Usage: python3 scripts/backfill_gate_rerun.py [--json] [--local-enable-in-memory]   (exit 0 when all records match, 1 otherwise)
"""
import json
import os
import sys
import tempfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import gate as G  # noqa: E402
from adp.plan import derive_outcome  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import utc_now  # noqa: E402

BF = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
V2120 = (os.path.join(BF, "wp4-rev1", "record", "aidlc-release-v2.12.0.json"), os.path.join(BF, "wp4-rev1", "gate-result.json"))


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_record(p):
    """The v2.12.0 file is a site-data wrapper (`record` key); the others are plain update records."""
    d = rj(p)
    return d["record"] if "record" in d and "update_id" not in d else d


def candidates():
    """(version, record path, committed gate result path) for the 27 analyzed candidates."""
    out = []
    vd = os.path.join(BF, "backfill", "versions")
    for v in sorted(os.listdir(vd)):
        rp = os.path.join(vd, v, "record.json")
        if os.path.isfile(rp):
            out.append((v, rp, os.path.join(vd, v, "gate-result.json")))
    out.append(("v2.12.0", V2120[0], V2120[1]))
    return out


def build_plan(rec):
    sids = sorted({s["source_id"] for s in rec["source_references"]})
    cand = {"update_id": rec["update_id"], "content_sha256": rec["content_sha256"], "canonical_key": rec["canonical_key"],
            "source_ids": sids, "decision": "NEW", "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}
    counts = {"candidates": 1, "new": 1, "content_update": 0, "unchanged": 0, "pending": 0, "excluded": 0, "to_process": 1}
    return {"schema_version": "adp-plan/v1", "package": "aidlc", "session_id": "gate-rerun",
            "generated_at": "2026-01-01T00:00:00Z", "package_state": "COMPLETE",
            "source_completeness": {"required": [{"source_id": sids[0], "status": "OK", "inventory_count": 1, "scope": "COMPLETE_HISTORY"}], "auxiliary": []},
            "candidates": [cand], "limits": {"max_updates_per_session": 5, "deferred": []},
            "outcome": derive_outcome("COMPLETE", ["OK"], counts, ["COMPLETE_HISTORY"]), "counts": counts}


def rerun(rec, reg, now):
    with tempfile.TemporaryDirectory(prefix="adp-gate-rerun-") as d:
        os.makedirs(os.path.join(d, "updates"))
        with open(os.path.join(d, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(build_plan(rec), f)
        with open(os.path.join(d, "updates", rec["update_id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f)
        # These records were gated before the content rules existed; the re-run reproduces that gate (content_review off).
        return G.run_gate(d, reg, config={"content_review": False}, now=now)


def split_disabled(res):
    """Return (result without SOURCE_DISABLED permission failures, sorted codes of those failures)."""
    dis = [c for c in res["checks"] if c["result"] != "PASSED" and c["id"].startswith("permission.") and "SOURCE_DISABLED" in c["detail"]]
    codes = sorted({c["id"] for c in dis})
    keep = [c for c in res["checks"] if c not in dis]
    reasons = sorted({c["id"] for c in keep if c["result"] != "PASSED"})
    return keep, reasons, codes


def compare(committed, fresh):
    keep, reasons, disabled = split_disabled(fresh)
    old_reasons = sorted(committed.get("reason_codes", []))
    new_reasons = sorted(set(fresh.get("reason_codes", [])) - set(disabled)) if "reason_codes" in fresh else reasons
    # Verdict without the registry difference: the worst severity among the remaining failed checks.
    sev = {"PASS": 0, "REVIEW": 1, "BLOCK": 2}
    worst = "PASS"
    for c in keep:
        if c["result"] != "PASSED" and sev.get(c["severity"], 0) > sev[worst]:
            worst = c["severity"]
    return {"committed_verdict": committed["verdict"], "rerun_verdict_without_registry_difference": worst,
            "rerun_verdict_raw": fresh["verdict"], "committed_reasons": old_reasons, "rerun_reasons": new_reasons,
            "source_disabled_checks": disabled,
            "match": committed["verdict"] == worst and old_reasons == new_reasons}


def run_all(now=None, local_enable=False):
    now = now or utc_now()
    if local_enable:
        from adp.pipeline import local_enable as _le
        from adp.registry import REGISTRY_PATH
        from adp.util import read_json
        reg, _ = _le(read_json(REGISTRY_PATH), "aidlc", now)
    else:
        reg = Registry.load(now=now)
    rows = {}
    for v, rp, gp in candidates():
        rows[v] = compare(rj(gp), rerun(load_record(rp), reg, now))
    return rows


def main(argv):
    rows = run_all(local_enable="--local-enable-in-memory" in argv)
    bad = [v for v, r in rows.items() if not r["match"]]
    dis = [v for v, r in rows.items() if r["source_disabled_checks"]]
    if "--json" in argv:
        print(json.dumps(rows, indent=2, sort_keys=True))
    else:
        for v, r in rows.items():
            print("%-9s %-6s committed=%s rerun=%s%s" % (v, "MATCH" if r["match"] else "DIFF", r["committed_verdict"],
                  r["rerun_verdict_without_registry_difference"], " [registry: %s]" % ",".join(r["source_disabled_checks"]) if r["source_disabled_checks"] else ""))
    print("records=%d match=%d mismatch=%d registry_source_disabled=%d (reported separately, not a mismatch)" % (len(rows), len(rows) - len(bad), len(bad), len(dis)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
