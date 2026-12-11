#!/usr/bin/env python3
"""Deterministic metrics for the backfill readiness WP4 run (AI-DLC v2.12.0 re-analysed with the final instructions).

Reads files only. No model, no network. Reuses scripts/dual_pilot_metrics.py for the shared measures and adds the WP4 measures:
FACT claims repeating more than the quote limit of consecutive source characters (with ids), ja/en parity flags, reference
correspondence, MINOR reasons, high-priority units not analyzed, Gate verdict, review queue. The previous pilot numbers are read from
that pilot's committed metrics.json (never rewritten). Semantic support is NOT_MEASURED here; the spot check in wp4-report.md is an
INFERENCE by the evaluating agent.

Usage: python3 scripts/backfill_wp4_metrics.py --config CONFIG.json --out metrics.json
CONFIG.json: {"base": dir, "bundle", "a", "b", "integration", "gate", "ingest_summary", "pilot_metrics", "pilot_version", "timing": {...}}
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "src"))
import dual_pilot_metrics as DPM  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import coverage as COV  # noqa: E402
from adp import integration_checks as IC  # noqa: E402

JA_EN_CODES = ("NEGATION_PARITY", "CONDITION_PARITY", "HEDGE_PARITY", "CERTAINTY_PARITY")


def over_limit_claims(out, bundle):
    """[(claim_id, longest_run_chars, claim_en_chars)] for FACT claims with a run over the quote limit."""
    idx = AG.evidence_index(bundle)
    _, txt, _ = AG._check_references(out, bundle, True)
    limit = bundle.get("quote_limit_chars", 200)
    rows = []
    for cid, t in IC.claim_texts(out).items():
        if t["kind"] != "FACT":
            continue
        fld, i = cid.rsplit("-", 1)
        refs = out["fields"][fld.replace("-", "_")][int(i) - 1].get("evidence_refs") or []
        src = " ".join(txt.get(r) or (idx.get(r) or {}).get("text") or "" for r in refs)
        n = COV.longest_verbatim_run(t["en"], src)
        if n > limit:
            rows.append({"claim_id": cid, "longest_run_chars": n, "claim_en_chars": len(t["en"]), "whole_claim_is_the_run": n >= len(t["en"]) - 2})
    return rows


def final_block(final, bundle):
    flags = AG.quality_flags(final, bundle)
    by = collections.Counter(f["code"] for f in flags)
    corr = COV.correspondence_flags(final, bundle)
    sem = COV.semantic_coverage(final, bundle)
    rep = COV.coverage_report(final, bundle)
    over = over_limit_claims(final, bundle)
    facts = sum(1 for t in IC.claim_texts(final).values() if t["kind"] == "FACT")
    minor = [{"unit_ids": c["unit_ids"], "has_reason_ja_and_en": bool(c["reason"].get("ja")) and bool(c["reason"].get("en"))}
             for c in final.get("change_coverage") or [] if c["disposition"] == "MINOR"]
    return {
        "fact_claims": facts,
        "fact_claims_over_quote_limit": {"count": len(over), "of": facts, "claims": over, "longest_run_chars": max([r["longest_run_chars"] for r in over] or [0])},
        "ja_en_parity_flags": {c: by.get(c, 0) for c in JA_EN_CODES},
        "fact_hedged_flags": by.get("FACT_HEDGED", 0),
        "reference_unit_without_claim": {"flags": len(corr), "semantic_coverage_numerator": sem[0], "denominator": sem[1], "high_unmatched": sem[2]},
        "minor": {"count": len(minor), "items": minor},
        "high_priority": {"total": rep["high_priority"]["total"], "cited": rep["high_priority"]["cited"],
                          "not_analyzed": len(rep["high_priority"]["not_analyzed"]), "minor": len(rep["high_priority"]["minor"])},
        "not_analyzed_units": rep["not_analyzed"],
        "units_cited_only_via_broad_reference": len(rep["reference_breadth"]["units_cited_only_via_broad_reference"]),
        "quality_flags_by_code": dict(by),
        "quality_flags_total": sum(by.values()),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = DPM.load(a.config)
    base = cfg.get("base") or os.path.dirname(os.path.abspath(a.config))
    p = lambda k: os.path.normpath(os.path.join(base, cfg[k]))  # noqa: E731
    bundle, integ = DPM.load(p("bundle")), DPM.load(p("integration"))
    run = DPM.run_metrics({"label": "WP4 v2.12.0", "kind": "WP4", "version": cfg["version"], "agent_runs": 3, "bundle": cfg["bundle"],
                           "a": cfg["a"], "b": cfg["b"], "integration": cfg["integration"], "timing": cfg.get("timing")}, base)
    gate = DPM.load(p("gate"))
    run["WP4"] = final_block(integ["final_output"], bundle)
    run["A_over_quote_limit"] = len(over_limit_claims(DPM.load(p("a")), bundle))
    run["B_over_quote_limit"] = len(over_limit_claims(DPM.load(p("b")), bundle))
    run["gate"] = {"verdict": gate["verdict"], "reason_codes": gate["reason_codes"], "block_failures": [c["id"] for c in gate["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"]}
    run["review_queue_total"] = run["integration"]["review_queue"]["total"]
    prev = [r for r in DPM.load(os.path.normpath(os.path.join(base, cfg["pilot_metrics"])))["runs"] if r["kind"] == "PILOT" and r["version"] == cfg["pilot_version"]][0]["FINAL"]
    run["previous_pilot_same_version"] = {
        "label": "REPORTED from docs/evidence/phase-1/dual-agent-optimization/metrics.json (earlier instructions, different run)",
        "fact_claims": prev["claims"]["fact"], "fact_claims_over_quote_limit": prev["closeness_to_source"]["claims_over_quote_limit_chars"],
        "longest_run_chars": prev["closeness_to_source"]["longest_identical_char_run"], "minor": prev["coverage"]["minor"],
        "quality_flags_by_code": prev["quality_flags"]["by_code"]}
    out = {"schema_version": "adp-backfill-wp4-metrics/v1", "run": run,
           "labels": {"deterministic": "VERIFIED (computed from files)", "claim classes": "REPORTED (Integration AI judgment)",
                      "semantic support": "NOT_MEASURED here (see wp4-report.md spot check, INFERENCE)", "credits": "NOT_MEASURED",
                      "recall of important changes": "NOT_MEASURED"}}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, sort_keys=True)
    print("wrote %s" % a.out)


if __name__ == "__main__":
    main()
