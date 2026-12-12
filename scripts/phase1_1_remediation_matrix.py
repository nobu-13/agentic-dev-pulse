#!/usr/bin/env python3
"""Phase 1.1 final status of the 530 unified findings and the remediation matrix.

Reads unified-findings.json, applies the few statuses that have evidence in this repository, writes remediation-matrix.json.
Nothing is marked VERIFIED_FIXED: no fix was confirmed by an independent audit, and the audit reports are not on disk.
Usage: python3 scripts/phase1_1_remediation_matrix.py write | check
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
FINDINGS = EVID / "unified-findings.json"
MATRIX = EVID / "remediation-matrix.json"

# Final status of findings whose adjudication has repository evidence. Everything else stays UNVERIFIABLE / OPEN_UNVERIFIED.
KNOWN = {
    "EN-001": dict(reproduction_result="NOT_REPRODUCED", adjudication="NOT_REPRODUCED", remediation_id="RM-01", final_status="NOT_REPRODUCED_REFERRER_GAP_FIXED",
                   regression_test="tests/adp (analytics) and site/tests analytics tests; browser: docs/evidence/phase-1.1/content-quality-hardening/analytics/after-default.log",
                   affected_files=["site/src/layouts/Base.astro", "site/src/lib/analytics.ts", "site/src/scripts/analytics-client.ts"],
                   evidence=[{"kind": "browser_reproduction", "text": "payload dl/dr carried no query in before and after runs; Referer header gap fixed; see analytics-privacy-report.md"}]),
    "JA-013": dict(reproduction_result="NOT_REPRODUCED", adjudication="NOT_REPRODUCED", remediation_id="RM-10", final_status="NOT_REPRODUCED",
                   regression_test="verify-refs: docs/evidence/phase-1.1/content-quality-hardening/regression/verify-refs.log (660 MATCH, 7 NON_GIT)",
                   affected_files=[],
                   evidence=[{"kind": "verify_refs", "text": "v2.11.5 r1 MATCH; all 34 records: 660 MATCH, 7 NON_GIT (no git path)"}]),
    "JA-245": dict(reproduction_result="NOT_EXECUTED", adjudication="UNVERIFIABLE", remediation_id="RM-02", final_status="PROPOSED_PENDING_HUMAN_REVIEW",
                   regression_test="tests/adp/test_adp_phase11_aws_impact.py, tests/adp/test_wp9_candidates.py",
                   affected_files=["src/adp/aws_impact.py", "schemas/aws-impact-taxonomy.schema.json", "docs/evidence/phase-1.1/content-quality-hardening/candidates/"],
                   evidence=[{"kind": "candidate", "text": "5 AWS impact class proposals in candidates (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4); the v2.1.5 proposal was withdrawn in round 1 (the claim states a Bedrock model access requirement). Page badge and counts follow aws_impact_class (round 1). Unregistered, human review required"}]),
}

REMEDIATIONS = [
    ("RM-01", "WP1", "Analytics privacy: Referrer-Policy meta and no-referrer tag script, origin-only external page_referrer", "RC-GA4-QUERY", ["EN-001"], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "browser run on a stub tag with synthetic strings (Chrome 151); real Google tag NOT_EXECUTED"),
    ("RM-02", "WP4", "AWS impact taxonomy (6 classes), legacy map, 5 candidate class proposals (round 1 withdrew v2.1.5)", "RC-AWS-BADGE", ["JA-245"], "PROPOSED_PENDING_HUMAN_REVIEW", "unit tests; class decisions need a human reader"),
    ("RM-03", "WP5", "Language residue scan and marked English fallback in JA pages", "RC-JA-ENGLISH", [], "IMPLEMENTED_UNAUDITED", "scan: 192 scanned before (276 claimed in the audit), 0 unmarked after; browser residue check 7 pages, all one quoted UI label"),
    ("RM-04", "WP3", "Safety review of 11 versions (evidence only, no content change)", "RC-SAFETY", [], "EVIDENCE_COLLECTED_SEMANTIC_REVIEW_PENDING", "170 trigger lines, 167 cited; semantic judgment needs a human"),
    ("RM-05", "WP6", "Glossary (12 verified terms), reader view, approval status wording", "RC-JARGON, RC-STATUS-LINE", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "unit tests, browser pages"),
    ("RM-06", "WP7", "UI hardening: version sort, 44 px tap targets, consent padding, TOC, markdown marks, labels", "RC-UI", [], "IMPLEMENTED_PARTIAL", "10 of 16 reproduced and fixed; 230 tap target hits remain (see browser-acceptance.md)"),
    ("RM-07", "WP8", "PHASE11_RULES in quality.py (not wired into the Gate)", "RC-SAFETY", [], "IMPLEMENTED_NOT_ENFORCED", "wiring needs a new generator contract generation and gate version (human decision)"),
    ("RM-08", "WP4", "Source coverage proposal (aidlc-release-notes), no source enabled", "RC-SOURCE-GAP", [], "PROPOSAL_ONLY", "enabling is a human decision"),
    ("RM-09", "WP9", "34 remediation candidates, human review package, isolated review build", "all content themes", [], "CANDIDATES_REVIEW_REQUIRED", "27 records changed, 7 unchanged; re-analyzed 0, avoided 34; JA basis drafts, titles and text fixes are machine drafts"),
    ("RM-11", "R1", "Independent review round 1, renderer: badge and counts follow aws_impact_class, approval wording follows status, FACT legend, unknown count labels, metadata-only labels, glossary link, Privacy wording, package labels, git_tag type name", "R1-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round1-review.test.ts renders the candidate build; official data unchanged"),
    ("RM-12", "R1", "Independent review round 1, candidates: reader titles for 27 articles, v2.11.4 NOT_STATED, v2.1.5 proposal withdrawn, 27 literal text fixes, JA draft voice and internal terms", "R1-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 1 tests; the remaining findings are justified in independent-review-response-r1.md"),
    ("RM-10", "WP2", "JA-013 adjudication (verify-refs on the published record)", "RC-JA013-HASH", ["JA-013"], "NOT_REPRODUCED", "report detail UNVERIFIABLE"),
]


def load():
    return json.loads(FINDINGS.read_text(encoding="utf-8"))


def apply(findings):
    for f in findings:
        k = KNOWN.get(f["original_id"])
        if k:
            keep = [e for e in f["evidence"] if e["kind"] == "orchestrator_briefing_headline"]  # the original headline stays
            f.update(k)
            f["evidence"] = keep + k["evidence"]
    return findings


def build():
    findings = apply(load())
    rm_by_finding = {}
    for rid, _, _, _, fids, _, _ in REMEDIATIONS:
        for fid in fids:
            rm_by_finding.setdefault(fid, []).append(rid)
    entries = []
    for f in findings:
        entries.append({"original_id": f["original_id"], "language": f["language"], "adjudication": f["adjudication"],
                        "reproduction_result": f["reproduction_result"], "remediation_ids": rm_by_finding.get(f["original_id"], []),
                        "final_status": f["final_status"],
                        "note": "" if f["original_id"] in KNOWN else "finding detail not available (audit report not on disk); no remediation can be mapped and none is claimed"})
    return {
        "schema": "adp-phase1.1-remediation-matrix/v1",
        "findings_total": len(entries),
        "verified_fixed": 0,
        "verified_fixed_note": "VERIFIED_FIXED is not used: no independent audit has re-run (post-fix score NOT_EXECUTED)",
        "status_counts": dict(sorted(collections.Counter(e["final_status"] for e in entries).items())),
        "adjudication_counts": dict(sorted(collections.Counter(e["adjudication"] for e in entries).items())),
        "remediations": [{"id": r[0], "wp": r[1], "description": r[2], "root_cause": r[3], "findings": r[4], "status": r[5], "evidence_or_limit": r[6]} for r in REMEDIATIONS],
        "findings": entries,
    }


def main(argv):
    cmd = argv[0] if argv else "check"
    if cmd == "write":
        findings = apply(load())
        FINDINGS.write_text(json.dumps(findings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")  # keep key order: findings.validate checks it
        MATRIX.write_text(json.dumps(build(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("written", FINDINGS.name, MATRIX.name)
        return 0
    m = build()
    cur = json.loads(MATRIX.read_text(encoding="utf-8"))
    ok = m == cur and m["findings_total"] == 530 and "VERIFIED_FIXED" not in json.dumps(m["status_counts"])
    print("remediation matrix", "OK" if ok else "STALE", m["status_counts"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
