#!/usr/bin/env python3
"""Deterministic metrics for the Historical Backfill (WP6) over the 27 analyzed versions. Reads files only. No model, no network.

Two steps, because the input bundles hold raw source text and are not committed:

  source-measures  recompute the measures that need the source text (FACT claims over the quote limit, high priority units, broad
                   references, REFERENCE_UNIT_WITHOUT_CLAIM, review queue, units total) from the input bundles in the work tree
                   (v2.12.0: from its committed WP4 bundle) and write them with each bundle's sha256 to source-measures.json.
  metrics          read the committed evidence (index.json, records, Integration outputs, gate results, timings) plus
                   source-measures.json and write metrics.json. This step needs no bundle and is what the test recomputes.

Usage:
  python3 scripts/backfill_wp6_metrics.py source-measures [--work-root DIR] [--out PATH]
  python3 scripts/backfill_wp6_metrics.py metrics [--out PATH]
Reuses scripts/backfill_wp4_metrics.py (final_block) and scripts/dual_pilot_metrics.py. Labels: computed values VERIFIED; claim classes,
comparison counts and agent seconds REPORTED (written by agents); credits and semantic support NOT_MEASURED.
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import backfill_wp4_metrics as WP4  # noqa: E402
import dual_pilot_metrics as DPM  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import integration_checks as IC  # noqa: E402

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1", "backfill-readiness")
BF = os.path.join(EVID, "backfill")
DEFAULT_WORK = "/projects/sandbox/adp-backfill-work"
PARITY = ("NEGATION_PARITY", "CONDITION_PARITY", "HEDGE_PARITY", "CERTAINTY_PARITY")
ROLES = ("A", "B", "INTEGRATION")


def version_key(v):
    return tuple(int(x) for x in v[1:].split("."))


def load_index():
    return DPM.load(os.path.join(BF, "index.json"))


def paths(idx, v):
    """Absolute paths of the committed files of one version (v2.12.0 points to the WP4 revision 1 evidence)."""
    e = idx["versions"][v]
    if "base" in e:
        j = lambda k: os.path.join(EVID, e[k])  # noqa: E731
        return {"record": j("record"), "integration": j("integration_output"), "a": j("agent_a_output"), "b": j("agent_b_output"),
                "gate": j("gate_result"), "manifest": j("dual_run_manifest")}
    d = os.path.join(BF, "versions", v)
    return {"record": os.path.join(d, "record.json"), "integration": os.path.join(d, "integration-output.json"), "a": os.path.join(d, "agent-a-output.json"),
            "b": os.path.join(d, "agent-b-output.json"), "gate": os.path.join(d, "gate-result.json"), "manifest": os.path.join(d, "dual-run-manifest.json"),
            "timings": os.path.join(d, "timings.json"), "result": os.path.join(d, "result.json")}


def record_of(p):
    r = DPM.load(p)
    return r["record"] if "record" in r and "claims" not in r else r


def seconds_of(idx, v, p):
    """({role: seconds}, revisions {role: seconds}) REPORTED by the agents."""
    if "base" in idx["versions"][v]:
        t = DPM.load(os.path.join(EVID, "wp4-rev1", "metrics-config.json"))["timing"]
        return ({r: t[r]["seconds"] for r in ROLES}, {"INTEGRATION_REV1": t["INTEGRATION_REV1"]["seconds"]})
    t = DPM.load(p["timings"])
    return ({r: t[r] for r in ROLES}, {k: t[k] for k in sorted(t) if k not in ROLES})


def integration_revisions(idx, v, p):
    return 1 if "base" in idx["versions"][v] else DPM.load(p["result"])["revision"]


# ------------------------------------------------------------------------------------------------ source-dependent part
def cmd_source_measures(a):
    idx = load_index()
    out = {"schema_version": "adp-backfill-wp6-source-measures/v1",
           "note": "computed from the input bundles, which hold raw source text and are not committed; only each bundle's sha256 is kept",
           "versions": {}}
    for v in sorted(idx["versions"], key=version_key):
        e, p = idx["versions"][v], paths(idx, v)
        if "base" in e:
            bpath = os.path.join(EVID, "wp4-rev1", "analysis-input", e["uid"] + ".json")
        else:
            bpath = os.path.join(a.work_root, "wp6", v, "work", "analysis-input", e["uid"] + ".json")
        bundle = DPM.load(bpath)
        integ, a_out, b_out = DPM.load(p["integration"]), DPM.load(p["a"]), DPM.load(p["b"])
        block = WP4.final_block(integ["final_output"], bundle)
        chk = IC.build_checks(integ, a_out, b_out, integ["final_output"], bundle)
        hp = block["high_priority"]
        out["versions"][v] = {
            "bundle_input_sha256": AG.input_sha256(bundle),
            "bundle_file_sha256": _sha(bpath),
            "units_total": block["reference_unit_without_claim"]["denominator"],
            "fact_claims": block["fact_claims"],
            "fact_claims_over_quote_limit": block["fact_claims_over_quote_limit"],
            "high_priority": hp,
            "units_cited_only_via_broad_reference": block["units_cited_only_via_broad_reference"],
            "reference_unit_without_claim": block["reference_unit_without_claim"],
            "minor_items": block["minor"],
            "quality_flags_by_code": block["quality_flags_by_code"],
            "review_queue": chk["review_queue"]["counts"],
        }
    _write(a.out, out)


def _sha(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _write(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=1, ensure_ascii=False, sort_keys=True)
        f.write("\n")
    print("wrote %s" % path)


# ------------------------------------------------------------------------------------------------ evidence part
def evidence_measures(idx, v, src):
    p = paths(idx, v)
    rec = record_of(p["record"])
    integ = DPM.load(p["integration"])
    final = integ["final_output"]
    ct = IC.claim_texts(final)
    kinds = dict(sorted(collections.Counter(t["kind"] for t in ct.values()).items()))
    cc = rec["source_metadata"]["change_coverage"]
    flags = collections.Counter(f["code"] for f in rec["source_metadata"].get("quality_flags") or [])
    disp = final.get("change_coverage") or []
    minor = [c for c in disp if c["disposition"] == "MINOR"]
    na = [c for c in disp if c["disposition"] == "NOT_ANALYZED"]
    cmp_ = collections.Counter(c["classification"] for c in integ["comparison"])
    gate = DPM.load(p["gate"])
    secs, revs = seconds_of(idx, v, p)
    rc = rec["source_metadata"].get("release_classification") or {"classification": "FORMAL_RELEASE", "github_release_exists": True}
    s = src["versions"][v]
    return {
        "version": v, "uid": idx["versions"][v]["uid"], "release_classification": rc["classification"],
        "github_release_exists": rc["github_release_exists"], "record_release_status": rec["release_status"], "review_status": rec["review_status"],
        "claims": {"total": len(ct), "by_kind": kinds},
        "units": {"cited": cc["cited"], "total": cc["units_total"], "minor": cc["minor"], "not_analyzed": cc["not_analyzed"], "unmapped": len(cc["unmapped_units"])},
        "minor": {"count": sum(len(c["unit_ids"]) for c in minor), "groups": len(minor),
                  "groups_with_reason_ja_and_en": sum(1 for c in minor if (c.get("reason") or {}).get("ja") and (c.get("reason") or {}).get("en"))},
        "not_analyzed": {"units": sum(len(c["unit_ids"]) for c in na), "groups": len(na)},
        "high_priority": {"total": s["high_priority"]["total"], "cited": s["high_priority"]["cited"],
                          "not_analyzed": s["high_priority"]["not_analyzed"], "minor": s["high_priority"]["minor"]},
        "fact_claims": s["fact_claims"], "fact_claims_over_200_consecutive_source_chars": {
            "count": s["fact_claims_over_quote_limit"]["count"], "longest_run_chars": s["fact_claims_over_quote_limit"]["longest_run_chars"],
            "claims": [c["claim_id"] for c in s["fact_claims_over_quote_limit"]["claims"]]},
        "units_cited_only_via_broad_reference": s["units_cited_only_via_broad_reference"],
        "reference_unit_without_claim": s["reference_unit_without_claim"]["flags"],
        "ja_en_parity_flags": {c: flags.get(c, 0) for c in PARITY},
        "quality_flags_in_record": dict(sorted(flags.items())),
        "integration": {"comparison_items": len(integ["comparison"]), "classification_counts": dict(sorted(cmp_.items())),
                        "contradictions": cmp_.get("CONTRADICTION", 0), "unsupported": cmp_.get("UNSUPPORTED", 0),
                        "new_facts": len(integ["new_facts"]), "ja_en_issues_reported": len(integ["ja_en_consistency"]["issues"])},
        "gate": {"verdict": gate["verdict"], "reason_codes": sorted(gate["reason_codes"]),
                 "block_failures": [c["id"] for c in gate["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]},
        "review_queue": {k: s["review_queue"].get(k, 0) for k in ("P1", "P2", "P3", "P4", "total")},
        "agent_seconds_reported": dict(secs, revisions=revs, total=sum(secs.values()) + sum(revs.values())),
        "agent_revisions": len(idx["versions"][v].get("agent_revisions") or []) + integration_revisions(idx, v, p),
    }


def cmd_metrics(a):
    idx = load_index()
    src = DPM.load(os.path.join(BF, "source-measures.json"))
    rows = [evidence_measures(idx, v, src) for v in sorted(idx["versions"], key=version_key, reverse=True)]
    tot = {"versions": len(rows), "claims_total": sum(r["claims"]["total"] for r in rows),
           "claims_by_kind": dict(sorted(sum((collections.Counter(r["claims"]["by_kind"]) for r in rows), collections.Counter()).items())),
           "units_cited": sum(r["units"]["cited"] for r in rows), "units_total": sum(r["units"]["total"] for r in rows),
           "minor_units": sum(r["minor"]["count"] for r in rows), "not_analyzed_units": sum(r["not_analyzed"]["units"] for r in rows),
           "high_priority_units": sum(r["high_priority"]["total"] for r in rows),
           "high_priority_not_analyzed": sum(r["high_priority"]["not_analyzed"] for r in rows),
           "high_priority_minor": sum(r["high_priority"]["minor"] for r in rows),
           "fact_claims": sum(r["fact_claims"] for r in rows),
           "fact_claims_over_200": sum(r["fact_claims_over_200_consecutive_source_chars"]["count"] for r in rows),
           "versions_with_fact_claims_over_200": sorted((r["version"] for r in rows if r["fact_claims_over_200_consecutive_source_chars"]["count"]), key=version_key),
           "units_cited_only_via_broad_reference": sum(r["units_cited_only_via_broad_reference"] for r in rows),
           "reference_unit_without_claim": sum(r["reference_unit_without_claim"] for r in rows),
           "ja_en_parity_flags": {c: sum(r["ja_en_parity_flags"][c] for r in rows) for c in PARITY},
           "contradictions": sum(r["integration"]["contradictions"] for r in rows), "unsupported": sum(r["integration"]["unsupported"] for r in rows),
           "gate_verdicts": dict(sorted(collections.Counter(r["gate"]["verdict"] for r in rows).items())),
           "gate_reason_codes": dict(sorted(sum((collections.Counter(r["gate"]["reason_codes"]) for r in rows), collections.Counter()).items())),
           "gate_block_failures": sum(len(r["gate"]["block_failures"]) for r in rows),
           "review_queue": {k: sum(r["review_queue"][k] for r in rows) for k in ("P1", "P2", "P3", "P4", "total")},
           "agent_seconds_reported": {"A": sum(r["agent_seconds_reported"]["A"] for r in rows), "B": sum(r["agent_seconds_reported"]["B"] for r in rows),
                                      "INTEGRATION": sum(r["agent_seconds_reported"]["INTEGRATION"] for r in rows),
                                      "revisions": sum(sum(r["agent_seconds_reported"]["revisions"].values()) for r in rows),
                                      "total": sum(r["agent_seconds_reported"]["total"] for r in rows)},
           "agent_revisions": sum(r["agent_revisions"] for r in rows),
           "versions_with_revisions": sorted((r["version"] for r in rows if r["agent_revisions"]), key=version_key)}
    out = {"schema_version": "adp-backfill-wp6-metrics/v1", "snapshot_sha256": DPM.load(os.path.join(BF, "backfill-state-final.json"))["snapshot_sha256"], "totals": tot, "versions": rows,
           "labels": {"units, flags, coverage, quote runs, review queue, gate": "VERIFIED (computed from committed files and source-measures.json)",
                      "source-measures.json": "VERIFIED at generation from bundles that are not committed; bundle sha256 recorded, recomputable only with the bundles",
                      "claim kinds, comparison counts": "REPORTED (Integration AI judgment)", "agent seconds": "REPORTED (by the agents)",
                      "credits": "NOT_MEASURED", "semantic support of claims": "NOT_MEASURED (human fact checking not done)",
                      "recall of important changes": "NOT_MEASURED"}}
    _write(a.out, out)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("source-measures")
    s.add_argument("--work-root", default=DEFAULT_WORK)
    s.add_argument("--out", default=os.path.join(BF, "source-measures.json"))
    m = sub.add_parser("metrics")
    m.add_argument("--out", default=os.path.join(BF, "metrics.json"))
    a = ap.parse_args()
    {"source-measures": cmd_source_measures, "metrics": cmd_metrics}[a.cmd](a)


if __name__ == "__main__":
    main()
