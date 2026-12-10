#!/usr/bin/env python3
"""Deterministic counts for the WP5 dual-agent run (AI-DLC v2.11.5 and v2.11.4) versus the single-agent r2 baseline.

Reads files only. Calls no model, no network. Writes one JSON (metrics.json).
Claim-class counts come from the Integration comparison, which is an AI judgment (REPORTED), not computed here.
Nothing here is human fact checking. Semantic metrics that cannot be computed from files are NOT_MEASURED.

Usage: python3 scripts/dual_wp5_metrics.py --work <dir> --r2 <r2 analysis-output dir> --out <metrics.json>
"""
import argparse
import collections
import json
import os
import re
import sys

FIELDS = ("specific_changes", "aws_developer_impact", "use_cases", "how_to_use", "applicability", "constraints",
          "compatibility", "security_considerations", "unknowns")
VERSIONS = ("aidlc-release-v2.11.5", "aidlc-release-v2.11.4")
TICKS = re.compile(r"`([^`]+)`")
NUMS = re.compile(r"\d+(?:\.\d+)*")


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def claims(out):
    res = {}
    for f in FIELDS:
        for i, it in enumerate(out["fields"].get(f, []), 1):
            res["%s-%d" % (f.replace("_", "-"), i)] = it
    return res


def ratio(num, den):
    return {"numerator": num, "denominator": den, "rate": (round(num / den, 3) if den else None)}


def kinds(out):
    return dict(collections.Counter(it["kind"] for it in claims(out).values()))


def text_chars(out):
    n = len(out["summary"]["ja"]) + len(out["summary"]["en"])
    for it in claims(out).values():
        n += len(it["text"]["ja"]) + len(it["text"]["en"])
    return n


def attachment(out):
    ids = {e["ref_id"] for e in out.get("evidence", [])} | {r["ref_id"] for r in out.get("references") or []}
    facts = [it for it in claims(out).values() if it["kind"] == "FACT"]
    ok = sum(1 for it in facts if any(r in ids for r in it.get("evidence_refs") or []))
    return ratio(ok, len(facts))


def ja_en_proxy(out):
    """Mechanical proxy only: same set of code spans and same multiset of numbers in ja and en. Not a semantic check."""
    cs = list(claims(out).values())
    ok = 0
    for it in cs:
        ja, en = it["text"]["ja"], it["text"]["en"]
        if set(TICKS.findall(ja)) == set(TICKS.findall(en)) and sorted(NUMS.findall(ja)) == sorted(NUMS.findall(en)):
            ok += 1
    return ratio(ok, len(cs))


def quote_chars(out):
    return sum(len(e["quote"]) for e in out.get("evidence", []))


def not_analyzed_units(out):
    return sum(len(c["unit_ids"]) for c in out["change_coverage"] if c["disposition"] == "NOT_ANALYZED")


def size_block(out, path):
    return {"claims": len(claims(out)), "kinds": kinds(out), "evidence_entries": len(out.get("evidence", [])),
            "quote_chars": quote_chars(out), "text_chars_ja_plus_en": text_chars(out), "file_bytes": os.path.getsize(path),
            "units_not_analyzed": not_analyzed_units(out), "coverage_groups": len(out["change_coverage"]),
            "claims_mentioning_exit_in_any_field": sum(1 for it in claims(out).values() if re.search(r"\bexit", it["text"]["en"], re.I))}


def integration_block(integ, a, b, final):
    comp = integ["comparison"]
    cls = collections.Counter(c["classification"] for c in comp)
    ca, cb, cf = claims(a), claims(b), claims(final)
    a_ids = {x for c in comp for x in c["a_claims"]}
    b_ids = {x for c in comp for x in c["b_claims"]}
    same_a = same_b = rewritten = 0
    seen = set()
    for c in comp:
        for fid in c["final_claim_ids"]:
            if fid in seen or fid not in cf:
                continue
            seen.add(fid)
            t = cf[fid]["text"]
            if any(ca[x]["text"] == t for x in c["a_claims"] if x in ca):
                same_a += 1
            elif any(cb[x]["text"] == t for x in c["b_claims"] if x in cb):
                same_b += 1
            else:
                rewritten += 1
    unmatched_final = len([k for k in cf if k not in seen])
    return {"comparison_items": len(comp), "classification_counts": dict(cls),
            "agreement_strict": ratio(cls.get("AGREEMENT", 0), len(comp)),
            "agreement_incl_partial": ratio(cls.get("AGREEMENT", 0) + cls.get("PARTIAL_AGREEMENT", 0), len(comp)),
            "a_claims_in_comparison": ratio(len(a_ids & set(ca)), len(ca)), "b_claims_in_comparison": ratio(len(b_ids & set(cb)), len(cb)),
            "contradictions": cls.get("CONTRADICTION", 0) + cls.get("CONTRADICTED", 0), "unsupported": cls.get("UNSUPPORTED", 0),
            "resolutions": dict(collections.Counter(c["resolution"]["basis"] for c in comp)),
            "new_facts_added_by_integration": len(integ["new_facts"]),
            "final_claims_text_identical_to_A": same_a, "final_claims_text_identical_to_B": same_b,
            "final_claims_rewritten_or_merged": rewritten, "final_claims_not_in_any_comparison_item": unmatched_final,
            "ja_en_consistency_reported": integ["ja_en_consistency"], "checklist_answers": dict(collections.Counter(x["answer"] for x in integ["semantic_checklist"]))}


def cited_lines(out, bundle):
    """Set of CHANGELOG file lines that FACT claims stand on: reference ranges plus evidence quote lines (bundle ref id to file line)."""
    by_ref = {}
    for c in bundle["changelog_section"]["chunks"]:
        for ln in c["lines"]:
            by_ref[ln["ref_id"]] = ln["file_line"]
    rng = {r["ref_id"]: r for r in out.get("references") or [] if r.get("source") == "changelog"}
    ev = {e["ref_id"] for e in out.get("evidence", [])}
    res = set()
    for it in claims(out).values():
        if it["kind"] != "FACT":
            continue
        for r in it.get("evidence_refs") or []:
            if r in rng:
                res |= set(range(rng[r]["first_line"], rng[r]["last_line"] + 1))
            elif r in ev and r in by_ref:
                res.add(by_ref[r])
    return res


def coverage_overlap(left, right, bundle):
    f, r = cited_lines(left, bundle), cited_lines(right, bundle)
    return {"left_cited_lines": len(f), "right_cited_lines": len(r), "shared": len(f & r), "left_only": len(f - r), "right_only": len(r - f),
            "note": "CHANGELOG file lines cited by FACT claims (left = first argument: final or A; right = r2 or B) through reference ranges and evidence ids. Proxy for shared facts. Citing the same line does not mean the same claim."}


def seconds(a, b):
    from datetime import datetime
    f = "%Y-%m-%dT%H:%M:%SZ"
    return int((datetime.strptime(b, f) - datetime.strptime(a, f)).total_seconds())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    ap.add_argument("--r2", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--timing-dir", help="directory holding dual-wp5-timing-* files (optional)")
    args = ap.parse_args()
    w = args.work
    res = {"schema": "adp-dual-wp5-metrics/v1", "labels": {"counts_from_files": "VERIFIED", "integration_classes": "REPORTED (AI integration run)",
           "kiro_credits": "NOT_MEASURED", "human_fact_check": "NOT_DONE"}, "versions": {}}
    for uid in VERSIONS:
        fn = uid + ".json"
        paths = {"A": os.path.join(w, "analysis-output-a", fn), "B": os.path.join(w, "analysis-output-b", fn),
                 "final": os.path.join(w, "dual-final", fn), "r2": os.path.join(args.r2, fn)}
        o = {k: load(p) for k, p in paths.items()}
        integ = load(os.path.join(w, "integration-output", fn))
        v = {"sizes": {k: size_block(o[k], paths[k]) for k in o},
             "fact_counts": {"A": kinds(o["A"]).get("FACT", 0), "B": kinds(o["B"]).get("FACT", 0), "final": kinds(o["final"]).get("FACT", 0), "r2": kinds(o["r2"]).get("FACT", 0)},
             "evidence_attachment_fact": {k: attachment(o[k]) for k in o},
             "ja_en_mechanical_proxy": {k: ja_en_proxy(o[k]) for k in o},
             "cited_line_overlap_final_vs_r2": coverage_overlap(o["final"], o["r2"], load(os.path.join(w, "analysis-input", fn))),
             "cited_line_overlap_A_vs_B": coverage_overlap(o["A"], o["B"], load(os.path.join(w, "analysis-input", fn))),
             "integration": integration_block(integ, o["A"], o["B"], o["final"]),
             "human_review_items": {"UNKNOWN_claims": kinds(o["final"]).get("UNKNOWN", 0), "INFERENCE_claims": kinds(o["final"]).get("INFERENCE", 0),
                                    "units_not_analyzed": not_analyzed_units(o["final"])}}
        res["versions"][uid] = v
    gate = os.path.join(w, "gate-result.json")
    if os.path.exists(gate):
        g = load(gate)
        res["gate"] = {"verdict": g["verdict"], "reason_codes": g["reason_codes"]}
    summ = os.path.join(w, "ingest-summary.json")
    if os.path.exists(summ):
        s = load(summ)
        res["quality_flags_by_code"] = {r["update_id"]: dict(collections.Counter(q["code"] for q in r.get("quality_flags", []))) for r in s["results"]}
    if args.timing_dir:
        t = {}
        for k in ("A", "B", "fixA", "fixB", "I"):
            try:
                st = open(os.path.join(args.timing_dir, "dual-wp5-timing-%s-start" % k)).read().strip()
                en = open(os.path.join(args.timing_dir, "dual-wp5-timing-%s-end" % k)).read().strip()
                t[k] = {"start": st, "end": en, "seconds": seconds(st, en), "label": "REPORTED (orchestrator stamps)"}
            except OSError:
                t[k] = "NOT_MEASURED"
        res["timing"] = t
    res["kiro_credits"] = "NOT_MEASURED"
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
