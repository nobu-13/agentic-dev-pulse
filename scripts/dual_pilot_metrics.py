#!/usr/bin/env python3
"""Deterministic metrics for the dual-agent optimization pilot, computed the same way for the pilot runs and for the WP5 baseline.

Reads files only. No model, no network. Writes one JSON. Claim-class counts come from the Integration comparison (an AI judgment,
REPORTED). Semantic support, recall of important changes and credits cannot be computed from files: they are NOT_MEASURED here.
The baseline (AI-DLC v2.11.5 and v2.11.4, WP5) is a different pair of versions from the pilot (v2.12.0 and v2.10.0), so the
numbers are NOT a before/after comparison of one input. See docs/design/phase-1/dual-agent-optimization/pilot-report.md.

Usage: python3 scripts/dual_pilot_metrics.py --config CONFIG.json --out metrics.json
CONFIG.json: {"runs": [{"label", "kind", "version", "bundle", "a", "b", "integration", "final", "ingest_record", "timing": {...}}]}
"""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from adp import coverage as COV  # noqa: E402
from adp import integration_checks as IC  # noqa: E402
from adp import quality as Q  # noqa: E402

TICKS = re.compile(r"`([^`]+)`")
NUMS = re.compile(r"\d+(?:\.\d+)*")


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def ratio(n, d):
    return {"numerator": n, "denominator": d, "rate": round(n / d, 3) if d else None}


def output_block(out, bundle):
    ct = IC.claim_texts(out)
    rep = COV.coverage_report(out, bundle)
    hp = rep["high_priority"]
    na_reasons = [{"unit_ids": c["unit_ids"], "reason_en": c["reason"]["en"][:200]} for c in out.get("change_coverage") or [] if c["disposition"] == "NOT_ANALYZED"]
    jaen = sum(1 for t in ct.values() if set(TICKS.findall(t["ja"])) == set(TICKS.findall(t["en"])) and sorted(NUMS.findall(t["ja"])) == sorted(NUMS.findall(t["en"])))
    unknown_items = [c for c, t in ct.items() if t["kind"] == "UNKNOWN"]
    inference = [c for c, t in ct.items() if t["kind"] == "INFERENCE"]
    exit_claims = sum(1 for t in ct.values() if re.search(r"\bexit", t["en"], re.I))
    return {
        "coverage": {"analysis_coverage": rep["analysis_coverage"], "disposition_coverage": rep["disposition_coverage"], "minor": rep["minor"],
                     "not_analyzed": rep["not_analyzed"], "unmapped": rep["unmapped"], "not_analyzed_reasons": na_reasons,
                     "units_with_budget_excuse": rep["units_with_budget_excuse"],
                     "units_cited_only_via_broad_reference": len(rep["reference_breadth"]["units_cited_only_via_broad_reference"]),
                     "largest_reference_units": rep["reference_breadth"]["largest_reference_units"]},
        "important_change_proxy": {"label": "keyword heuristic, not ground truth: recall of important changes is NOT_MEASURED",
                                   "high_priority_units": hp["total"], "high_priority_cited": ratio(hp["cited"], hp["total"]),
                                   "high_priority_minor": len(hp["minor"]), "high_priority_not_analyzed": len(hp["not_analyzed"]),
                                   "claims_mentioning_exit": exit_claims},
        "claims": {"total": len(ct), "kinds": dict(collections.Counter(t["kind"] for t in ct.values())),
                   "fact": sum(1 for t in ct.values() if t["kind"] == "FACT"), "unknown_ids": unknown_items, "inference_ids": inference},
        "quotes": {"entries": rep["quotes"], "chars": rep["quote_chars"], "budget": 1500, "references": rep["references"]},
        "ja_en_token_proxy": ratio(jaen, len(ct)), "closeness_to_source": verbatim_proxy(out, bundle),
        "text_chars_ja_plus_en": sum(len(t["ja"]) + len(t["en"]) for t in ct.values()),
    }


def verbatim_proxy(out, bundle):
    """Longest run of identical words between each FACT claim (en) and the text of the lines it cites, as an informational check of
    how close the analysis text is to the upstream text. It is not a rule of the Gate and not a licensing finding."""
    import difflib
    from adp import agentic as AG
    idx = AG.evidence_index(bundle)
    _, txt, _ = AG._check_references(out, bundle, True)
    best, long_claims, n, best_c, over = 0, 0, 0, 0, 0
    for cid, t in IC.claim_texts(out).items():
        if t["kind"] != "FACT":
            continue
        fld, i = cid.rsplit("-", 1)
        refs = out["fields"][fld.replace("-", "_")][int(i) - 1].get("evidence_refs") or []
        srct = " ".join(txt.get(r) or (idx.get(r) or {}).get("text") or "" for r in refs)
        src, cl = srct.lower().split(), t["en"].lower().split()
        if not src or not cl:
            continue
        m = difflib.SequenceMatcher(None, cl, src, autojunk=False).find_longest_match(0, len(cl), 0, len(src)).size
        n += 1
        best = max(best, m)
        long_claims += m >= 25
        c = COV.longest_verbatim_run(t["en"], srct)
        best_c = max(best_c, c)
        over += c > bundle.get("quote_limit_chars", 200)
    return {"fact_claims_checked": n, "longest_identical_word_run": best, "claims_with_run_of_25_words_or_more": long_claims,
            "longest_identical_char_run": best_c, "claims_over_quote_limit_chars": over,
            "label": "informational proxy; not a Gate rule and not a licensing finding"}


def legacy_review_count(out, bundle):
    """The count used in the WP5 report: UNKNOWN items + INFERENCE items + NOT_ANALYZED groups."""
    ct = IC.claim_texts(out)
    return (sum(1 for t in ct.values() if t["kind"] == "UNKNOWN") + sum(1 for t in ct.values() if t["kind"] == "INFERENCE")
            + sum(1 for c in out.get("change_coverage") or [] if c["disposition"] == "NOT_ANALYZED"))


def run_metrics(r, base):
    p = lambda k: os.path.join(base, r[k]) if r.get(k) else None  # noqa: E731
    bundle, a, b = load(p("bundle")), load(p("a")), load(p("b"))
    integ = load(p("integration"))
    final = integ["final_output"]
    res = {"label": r["label"], "kind": r["kind"], "version": r["version"], "units_in_bundle": len(COV.unit_table(bundle)),
           "agent_runs": r.get("agent_runs"), "A": output_block(a, bundle), "B": output_block(b, bundle), "FINAL": output_block(final, bundle)}
    res["FINAL"]["legacy_review_item_count"] = legacy_review_count(final, bundle)
    comp = integ["comparison"]
    cls = collections.Counter(c["classification"] for c in comp)
    res["integration"] = {"comparison_items": len(comp), "classification_counts": dict(cls), "contradictions": cls.get("CONTRADICTION", 0),
                          "unsupported_dropped": cls.get("UNSUPPORTED", 0), "new_facts": len(integ["new_facts"]),
                          "ja_en_issues_reported": len(integ["ja_en_consistency"]["issues"]),
                          "checklist": dict(collections.Counter(x["answer"] for x in integ["semantic_checklist"]))}
    chk = IC.build_checks(integ, a, b, final, bundle)
    qf = collections.Counter(f["code"] for f in __import__("adp.agentic", fromlist=["x"]).quality_flags(final, bundle))
    res["integration"]["integration_flags"] = dict(collections.Counter(f["code"] for f in chk["integration_flags"]))
    res["integration"]["review_queue"] = chk["review_queue"]["counts"]
    res["FINAL"]["quality_flags"] = {"total": sum(qf.values()), "by_code": dict(qf)}
    if r.get("ingest_record"):
        rec = load(p("ingest_record"))
        res["gate"] = {"quality_flags_in_record": len((rec.get("source_metadata") or {}).get("quality_flags") or [])}
    if r.get("timing"):
        res["timing"] = r["timing"]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cfg = load(a.config)
    base = os.path.dirname(os.path.abspath(a.config)) if not cfg.get("base") else cfg["base"]
    out = {"schema_version": "adp-dual-pilot-metrics/v1", "runs": [run_metrics(r, base) for r in cfg["runs"]],
           "labels": {"deterministic": "VERIFIED (computed from files)", "claim classes": "REPORTED (Integration AI judgment)",
                      "semantic support": "NOT_MEASURED here", "credits": "NOT_MEASURED", "recall of important changes": "NOT_MEASURED"}}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False, sort_keys=True)
    print("wrote %s (%d runs)" % (a.out, len(out["runs"])))


if __name__ == "__main__":
    main()
