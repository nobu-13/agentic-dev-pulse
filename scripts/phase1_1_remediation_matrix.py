#!/usr/bin/env python3
"""Phase 1.1 final status of the 530 unified findings and the remediation matrix.

Reads unified-findings.json, applies the few statuses that have evidence in this repository, writes remediation-matrix.json.
Nothing is marked VERIFIED_FIXED: no fix was confirmed by an independent audit, and the audit reports are not on disk.
Usage: python3 scripts/phase1_1_remediation_matrix.py write | check
"""
import collections
import json
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
FINDINGS = EVID / "unified-findings.json"
MATRIX = EVID / "remediation-matrix.json"

_spec = importlib.util.spec_from_file_location("phase1_1_findings", Path(__file__).resolve().parent / "phase1_1_findings.py")
_F = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("phase1_1_findings", _F)
_spec.loader.exec_module(_F)
ADJUDICATIONS, FINAL_STATUSES = _F.ADJUDICATIONS, _F.FINAL_STATUSES

# Final status of findings whose adjudication has repository evidence. Everything else stays UNVERIFIABLE / DEFERRED.
# adjudication and final_status use only the required vocabularies; nuance is in adjudication_detail and status_detail.
KNOWN = {
    "EN-001": dict(reproduction_result="NOT_REPRODUCED", adjudication="NOT_CONFIRMED", remediation_id="RM-01", final_status="NOT_APPLICABLE",
                   adjudication_detail="NOT_REPRODUCED for the query-string payload: dl and dr carried no query before or after. Real Google tag NOT_EXECUTED",
                   status_detail="No change needed for the stated payload. A separate Referer header gap was found and FIXED under RM-01 (see remediation note)",
                   regression_test="tests/adp (analytics) and site/tests analytics tests; browser: docs/evidence/phase-1.1/content-quality-hardening/analytics/after-default.log",
                   affected_files=["site/src/layouts/Base.astro", "site/src/lib/analytics.ts", "site/src/scripts/analytics-client.ts"],
                   evidence=[{"kind": "browser_reproduction", "text": "payload dl/dr carried no query in before and after runs; Referer header gap fixed; see analytics-privacy-report.md"}]),
    "JA-013": dict(reproduction_result="REPRODUCED_UNDER_PLAIN_LF_JOIN", adjudication="CONFIRMED", remediation_id="RM-10", final_status="FIXED",
                   adjudication_detail="CONFIRMED_REPRODUCIBILITY_DEFECT: reproduced with a plain LF join; not a content error, the stored hash is correct under the project definition (blank lines dropped)",
                   status_detail="FIXED for documentation only (range-sha256-definition.md and a test); approved evidence and stored hash unchanged",
                   regression_test="tests/adp/test_adp_phase11_range_hash_definition.py; ja-013-reproduction-r2.json; range-sha256-definition.md",
                   affected_files=["src/adp/pinning.py", "docs/evidence/phase-1.1/content-quality-hardening/range-sha256-definition.md", "docs/evidence/phase-1.1/content-quality-hardening/ja-013-reproduction-r2.json"],
                   evidence=[{"kind": "verify_refs", "text": "round 0: v2.11.5 r1 MATCH under the project definition; all 34 records: 660 MATCH, 7 NON_GIT (no git path)"},
                             {"kind": "recomputation_round_2", "text": "range_sha256 drops blank lines. L6-L8 of the pinned CHANGELOG has a blank L7, so a plain LF join gives 8048f124... and the stored value 348f3469... is reproduced only by the project definition. Of 544 LINK range hashes, 543 reproduce either way and only v2.11.5 r1 differs. The definition is now written down (range-sha256-definition.md). Approved evidence is unchanged."}]),
    "JA-245": dict(reproduction_result="NOT_EXECUTED", adjudication="PARTIALLY_CONFIRMED", remediation_id="RM-02", final_status="HUMAN_DECISION_REQUIRED",
                   adjudication_detail="Only the headline is known (AWS Direct badge contradicts text). The repository shows the badge and text disagreement class on 5 articles (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4), but the report text of JA-245 is not on disk, so the exact article is not confirmed",
                   status_detail="PROPOSED_PENDING_HUMAN_REVIEW: 5 candidate AWS impact class proposals exist, unregistered; a human must decide the classes",
                   regression_test="tests/adp/test_adp_phase11_aws_impact.py, tests/adp/test_wp9_candidates.py",
                   affected_files=["src/adp/aws_impact.py", "schemas/aws-impact-taxonomy.schema.json", "docs/evidence/phase-1.1/content-quality-hardening/candidates/"],
                   evidence=[{"kind": "candidate", "text": "5 AWS impact class proposals in candidates (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4); the v2.1.5 proposal was withdrawn in round 1 (the claim states a Bedrock model access requirement). Page badge and counts follow aws_impact_class (round 1). Unregistered, human review required"}]),
}

REMEDIATIONS = [
    ("RM-01", "WP1", "Analytics privacy: Referrer-Policy meta and no-referrer tag script, origin-only external page_referrer", "RC-GA4-QUERY", ["EN-001"], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "browser run on a stub tag with synthetic strings (Chrome 151); real Google tag NOT_EXECUTED. Referrer gap (EN-001 follow-up): FIXED"),
    ("RM-02", "WP4", "AWS impact taxonomy (6 classes), legacy map, 5 candidate class proposals (round 1 withdrew v2.1.5)", "RC-AWS-BADGE", ["JA-245"], "PROPOSED_PENDING_HUMAN_REVIEW", "unit tests; class decisions need a human reader"),
    ("RM-03", "WP5", "Language residue scan and marked English fallback in JA pages", "RC-JA-ENGLISH", [], "IMPLEMENTED_UNAUDITED", "scan: 192 scanned before (276 claimed in the audit), 0 unmarked after; browser residue check 7 pages, all one quoted UI label"),
    ("RM-04", "WP3", "Safety review of 11 versions (evidence only, no content change)", "RC-SAFETY", [], "EVIDENCE_COLLECTED_SEMANTIC_REVIEW_PENDING", "170 trigger lines, 167 cited; semantic judgment needs a human"),
    ("RM-05", "WP6", "Glossary (18 verified terms, 1 unverified), reader view, approval status wording", "RC-JARGON, RC-STATUS-LINE", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "unit tests, browser pages"),
    ("RM-06", "WP7", "UI hardening: version sort, 44 px tap targets, consent padding, TOC, markdown marks, labels", "RC-UI", [], "IMPLEMENTED_BROWSER_VERIFIED", "10 of 16 reproduced and fixed, 6 not reproduced; the 230 tap target hits of the first run were fixed in round 2 and 0 hits were recorded in rounds 2 to 6 (see browser-acceptance.md)"),
    ("RM-07", "WP8", "PHASE11_RULES in quality.py (not wired into the Gate)", "RC-SAFETY", [], "IMPLEMENTED_NOT_ENFORCED", "wiring needs a new generator contract generation and gate version (human decision)"),
    ("RM-08", "WP4", "Source coverage proposal (aidlc-release-notes), no source enabled", "RC-SOURCE-GAP", [], "PROPOSAL_ONLY", "enabling is a human decision"),
    ("RM-09", "WP9", "34 remediation candidates, human review package, isolated review build", "all content themes", [], "CANDIDATES_REVIEW_REQUIRED", "27 records changed, 7 unchanged; re-analyzed 0, avoided 34; JA basis drafts, titles and text fixes are machine drafts"),
    ("RM-11", "R1", "Independent review round 1, renderer: badge and counts follow aws_impact_class, approval wording follows status, FACT legend, unknown count labels, metadata-only labels, glossary link, Privacy wording, package labels, git_tag type name", "R1-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round1-review.test.ts renders the candidate build; official data unchanged"),
    ("RM-12", "R1", "Independent review round 1, candidates: reader titles for 27 articles, v2.11.4 NOT_STATED, v2.1.5 proposal withdrawn, 27 literal text fixes, JA draft voice and internal terms", "R1-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 1 tests; the remaining findings are justified in independent-review-response-r1.md"),
    ("RM-10", "WP2+R2", "JA-013: round 0 verify-refs adjudication, round 2 recomputation and written definition of range_sha256 (blank lines dropped)", "RC-JA013-HASH", ["JA-013"], "CONFIRMED_DEFINITION_DOCUMENTED_NO_CONTENT_ERROR", "reproduced with a plain LF join; stored hash correct under the project definition; approved record not changed"),
    ("RM-13", "R2", "Independent review round 2, renderer and shared content: plain methodology box, metadata-only reason text, one Kiro status vocabulary, privacy first paragraph, glossary Claim/Board/Fence/Lead's project, canonical and noindex rules, readable evidence locations, tag-only date reason, tap targets, --help for the review build", "R2-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round2-review.test.ts renders the candidate build; official data unchanged; browser acceptance rerun (browser-acceptance.md, Round 2)"),
    ("RM-14", "R2", "Independent review round 2, candidates: v2.1.1/v2.1.3/v2.1.7 jargon, v2.8.1 Copilot and Cursor, v2.9.0 reference, v2.11.3 collector condition, v2.12.0 missing-or-changed and intent delete action label, AIDA and State Version notes", "R2-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 2 tests; findings that need a human or approved-record change are justified in independent-review-response-r2.md"),
    ("RM-15", "R3", "Independent review round 3, renderer and shared content: Markdown link stripping limited to real links outside code spans (v2.1.5 model IDs), AWS status never says none (undetermined or not stated), related updates by package and version adjacency, source collection status from published data, metadata-only text by reason code (NO_CHANGELOG_FILE and NO_CHANGELOG_SECTION), privacy intro and Google tag wording, one analysis-note wording, no disabled Discussions button, counts with Unknown inside the total, badge spacing", "R3-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round3-review.test.ts and extract.test.ts (regression from the exact v2.1.5 string); official data unchanged; browser acceptance rerun (browser-acceptance.md, Round 3)"),
    ("RM-16", "R3", "Independent review round 3, candidates: v2.8.0 coverage, v2.11.1 hedge moved to an UNKNOWN claim, v2.11.2 inference conditions split, v2.1.3 unsupported advice removed, v2.1.6 labels and terms, v2.2.0 terms, v2.10.0 title, JA shell, glosses and spacing, English spelling and attribution form", "R3-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 3 tests; findings that need a human or an approved-record change are justified in independent-review-response-r3.md"),
    ("RM-17", "R4", "Independent review round 4, renderer and shared content: metadata-only reason attributed to the recorded reason (v0.1.5), CHANGELOG coverage line on every analyzed article, terms box with official glossary quotes and a note for words the glossary does not define, long items shown as a list, home card label AWS impact claims, no repeated lead sentence, Kiro package note and labels, methodology note", "R4-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round4-review.test.ts; official data unchanged; browser acceptance rerun (browser-acceptance.md, Round 4); correction candidate for the v0.1.5 reason in correction-candidate-v0.1.5-reason.md"),
    ("RM-18", "R4", "Independent review round 4, candidates: v2.7.0 pipeline wording and Security gate skip, v2.8.2 re-confirmation condition, v2.10.0 unsupported FACT removed, v2.11.5 newer-project meaning, v2.1.3 and v2.1.6 conditions, v2.12.0 repair removal, action labels of v2.8.0 and v2.2.0, spelling and JA term fixes", "R4-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 4 tests; findings that need a human or an approved-record change are justified in independent-review-response-r4.md"),
    ("RM-19", "R5", "Independent review round 5, renderer and shared content: glossary entries quote only the term they define (Construction UNVERIFIED_DEFINITION, Phase, complete Harness sentence), glossary terms with an ordinary sense need product context, claim ids shown as section names, long multi-sentence claims shown one sentence per line, related update titles, v0.1.5 later-section commit named with a link, terms box note on stage numbers, home note wording", "R5-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "vitest site/tests/round5-review.test.ts and glossary.test.ts; pytest glossary tests; v0.1.5-changelog-evidence.json; official data unchanged; browser acceptance rerun (browser-acceptance.md, Round 5)"),
    ("RM-20", "R5", "Independent review round 5, candidates: v2.11.0 confirmation removal and Windows administrator change (summary, key point, Security), v2.12.0 repos.json action, v2.8.0 2.7.2 section, v2.6.18 express reviewers and label, v1.0.1 inference, v2.1.3 dry-run warning and cap, v2.7.0 AIDLC_UNATTENDED unknown, JA 決定論的 and NEW starvation, internal ids and pipeline words, small wording fixes, added claims listed in their sections", "R5-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 5 tests; findings that need a human or an approved-record change are justified in independent-review-response-r5.md"),
    ("RM-21", "R6", "Independent review round 6, renderer and shared content: key points, lead and term cards chosen on the English text for both languages and ranked by action (REQUIRED first), glossary headings with the official term names and an ellipsis on opening-only quotes (quote_scope), Japanese glossary text aligned with the verified quote, source collection line follows the review state (drafts pending human review), AWS tag legend on the article, About page date wording, later-section check wording", "R6-RENDERER", [], "IMPLEMENTED_PENDING_HUMAN_REVIEW", "site/tests/round6-review.test.ts (official and candidate builds, 34 articles, EN and JA), extract.test.ts, tests/adp glossary tests; real browser rerun in Chrome 151 (0 overflow, 0 tap target hits); changes the official pages too once deployed (R6, R41)"),
    ("RM-22", "R6", "Independent review round 6, candidates: v2.11.0 three scripts-breaking changes named and --channel limit, v2.11.5 advice relabelled INFERENCE with a basis and an inferred-advice key point plus possessive apostrophes, v2.11.4 copilot -p condition, v2.1.6 bypass limit in the key point, v2.11.3 approval-spoofing key point, v0.1.8 upstream CI, ghost stage and v1 flow, glosses in English, section labels in Japanese text, product name casing", "R6-CANDIDATES", [], "CANDIDATES_REVIEW_REQUIRED", "tests/adp/test_wp9_candidates.py round 6 tests; 14 of 27 changed candidates carry round 6 fixes; official-only findings stay open until the candidates are approved (R45)"),
]


def check_vocabulary(entries):
    """Errors for adjudication or final_status values outside the required vocabularies."""
    return _F.check_vocabulary(entries)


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
                        "adjudication_detail": f["adjudication_detail"], "status_detail": f["status_detail"],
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
    errs = check_vocabulary(cur["findings"])
    for e in errs:
        print("ERROR", e)
    ok = m == cur and m["findings_total"] == 530 and "VERIFIED_FIXED" not in json.dumps(m["status_counts"]) and not errs
    print("remediation matrix", "OK" if ok else "STALE", m["status_counts"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
