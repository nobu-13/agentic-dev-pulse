#!/usr/bin/env python3
"""Phase 1.1 unified findings scaffold: generate and validate (530 unique IDs: JA-001..JA-310, EN-001..EN-220).

The audit reports are not on disk. Only headline facts are known, so every detail field is null or UNVERIFIABLE.
Usage: python3 scripts/phase1_1_findings.py generate | validate
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
MANIFEST = EVID / "audit-input-manifest.json"
FINDINGS = EVID / "unified-findings.json"
JA_COUNT, EN_COUNT = 310, 220
FIELDS = ["original_id", "language", "version", "claim_id", "severity", "confidence", "root_cause", "evidence",
          "reproduction_result", "adjudication", "remediation_id", "affected_files", "regression_test", "final_status"]
KNOWN = {
    "EN-001": ("GA4 page_location carries ?q=", "RC-GA4-QUERY"),
    "JA-013": ("range_sha256 mismatch on v2.11.5 r1 (EN audit: 660/660 pass)", "RC-JA013-HASH"),
    "JA-245": ("AWS Direct impact badge contradicts text", "RC-AWS-BADGE"),
}


def expected_ids():
    return ["JA-%03d" % i for i in range(1, JA_COUNT + 1)] + ["EN-%03d" % i for i in range(1, EN_COUNT + 1)]


def build_findings():
    out = []
    for fid in expected_ids():
        e = dict.fromkeys(FIELDS)
        e.update(original_id=fid, language="JA" if fid.startswith("JA") else "EN",
                 reproduction_result="NOT_EXECUTED", adjudication="UNVERIFIABLE", final_status="OPEN_UNVERIFIED",
                 affected_files=[], evidence=[])
        if fid in KNOWN:
            e["evidence"] = [{"kind": "orchestrator_briefing_headline", "text": KNOWN[fid][0]}]
            e["root_cause"] = KNOWN[fid][1] + " (hypothesis)"
        out.append(e)
    return out


def build_manifest():
    ids = {}
    for fid in expected_ids():
        ids[fid] = {"detail_availability": "UNVERIFIABLE",
                    "note": "report not on disk; detail not reproducible from repo" if fid not in KNOWN else
                    "headline known from briefing only: " + KNOWN[fid][0]}
    return {
        "schema": "adp-phase1.1-audit-input-manifest/v1",
        "inputs": [
            {"file": "FINAL_REPORT_JA.md", "on_disk": False, "sha256": "NOT_AVAILABLE", "language": "JA",
             "headline": {"findings": JA_COUNT, "score": 74.6, "HIGH": 20, "MEDIUM": 178, "LOW": 98, "SUGGESTION": 14}},
            {"file": "adp-en-audit-2026-12-12.md", "on_disk": False, "sha256": "NOT_AVAILABLE", "language": "EN",
             "headline": {"findings": EN_COUNT, "score": 82.1, "HIGH": 5, "MEDIUM": 102, "LOW": 109, "SUGGESTION": 4}},
        ],
        "known_themes": [
            "EN-001 GA4 page_location carries ?q=",
            "AWS Direct impact badges contradict text (v0.1.7, v0.1.8, v2.11.4, JA-245)",
            "276 English sentences in JA pages",
            "Status line 'Human-approved / Facts not verified'",
            "Undefined AI-DLC jargon",
            "aidlc-release-notes source disabled (v2.8.0, v2.8.1, v2.8.2, v2.10.0)",
            "Safety-condition omissions in v2.11.x and v2.12.0",
            "JA-013 range_sha256 mismatch on v2.11.5 r1 vs EN 660/660 pass",
            "Metadata-only wording",
        ],
        "total_ids": len(ids),
        "ids": ids,
    }


def validate(path=FINDINGS):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    errs = []
    got = [e.get("original_id") for e in data]
    if len(got) != len(set(got)):
        errs.append("duplicate IDs")
    if set(got) != set(expected_ids()):
        errs.append("ID set differs from JA-001..310 + EN-001..220")
    if len(got) != JA_COUNT + EN_COUNT:
        errs.append("count %d != %d" % (len(got), JA_COUNT + EN_COUNT))
    for e in data:
        if list(e) != FIELDS:
            errs.append("%s: fields differ" % e.get("original_id"))
    return errs


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "validate"
    if cmd == "generate":
        EVID.mkdir(parents=True, exist_ok=True)
        FINDINGS.write_text(json.dumps(build_findings(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        MANIFEST.write_text(json.dumps(build_manifest(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return 0
    errs = validate()
    for e in errs:
        print("ERROR", e)
    print("OK 530 unique IDs" if not errs else "FAILED")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
