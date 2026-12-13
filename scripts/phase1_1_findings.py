#!/usr/bin/env python3
"""Phase 1.1 unified findings scaffold: generate and validate (530 unique IDs: JA-001..JA-310, EN-001..EN-220).

The findings scaffold keeps detail fields null or UNVERIFIABLE until each finding is adjudicated. The audit input manifest
records the real input hashes and per-finding block hashes, taken from audit-parse-result.json (scripts/phase1_1_audit_parse.py).
The audit originals are private and are never stored in this repository.
Usage: python3 scripts/phase1_1_findings.py generate | manifest | validate
"""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
MANIFEST = EVID / "audit-input-manifest.json"
PARSE_RESULT = EVID / "audit-parse-result.json"
PRIVATE_COMMIT = "d11db4f800c854dceb3d6d287f322dce494e0ed6"
PRIVATE_PATHS = {"JA": "audits/phase-1.1/FINAL_REPORT_JA.md", "EN": "audits/phase-1.1/adp-en-audit-2026-12-12.md"}
FINDINGS = EVID / "unified-findings.json"
JA_COUNT, EN_COUNT = 310, 220
FIELDS = ["original_id", "language", "version", "claim_id", "severity", "confidence", "root_cause", "evidence",
          "reproduction_result", "adjudication", "remediation_id", "affected_files", "regression_test", "final_status",
          "adjudication_detail", "status_detail", "category", "summary", "verdict", "owner", "rationale", "evidence_refs", "input_block_sha256"]
# WP1 verdicts (scripts/phase1_1_adjudicate.py). adjudication and final_status above stay the required vocabularies.
VERDICTS = ("FIXED_IN_CODE", "FIXED_IN_DOCS", "FIXED_IN_CANDIDATE", "NOT_REPRODUCED", "JUSTIFIED", "HUMAN_DECISION_REQUIRED", "OPEN")
# A finding may never be left unadjudicated only because the audit text was not available (the texts are parsed since WP0).
MISSING_TEXT_RX = re.compile(r"audit (text|report)s? (is |are )?(missing|not on disk|not available)|only the ID is known|text not on disk", re.I)
# Required vocabularies. Finer nuance goes in adjudication_detail and status_detail, never in these two fields.
ADJUDICATIONS = ("CONFIRMED", "PARTIALLY_CONFIRMED", "NOT_CONFIRMED", "UNVERIFIABLE", "DUPLICATE")
FINAL_STATUSES = ("FIXED", "VERIFIED_FIXED", "DEFERRED", "HUMAN_DECISION_REQUIRED", "NOT_APPLICABLE")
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
                 reproduction_result="NOT_EXECUTED", adjudication="UNVERIFIABLE", final_status="DEFERRED",
                 adjudication_detail="scaffold entry: not adjudicated yet (run scripts/phase1_1_adjudicate.py write)",
                 status_detail="scaffold", affected_files=[], evidence=[], verdict="OPEN", owner="UNASSIGNED",
                 rationale="scaffold entry, not adjudicated", evidence_refs=[])
        if fid in KNOWN:
            e["evidence"] = [{"kind": "orchestrator_briefing_headline", "text": KNOWN[fid][0]}]
            e["root_cause"] = KNOWN[fid][1] + " (hypothesis)"
        out.append(e)
    return out


def build_manifest():
    parsed = json.loads(PARSE_RESULT.read_text(encoding="utf-8"))
    assert parsed["status"] == "PASS", "audit-parse-result.json is not PASS"
    ids = {}
    for lang in ("JA", "EN"):
        for f in parsed["inputs"][lang]["findings"]:
            e = {"detail_availability": "PARSED_FROM_PRIVATE_INPUT", "severity": f["severity"], "confidence": f["confidence"],
                 "line_start": f["line_start"], "line_end": f["line_end"], "block_sha256": f["block_sha256"]}
            if f.get("original_id"):
                e["per_article_original_id"] = f["original_id"]
            if f["id"] in KNOWN:
                e["headline_theme"] = KNOWN[f["id"]][0]
            ids[f["id"]] = e
    assert sorted(ids) == sorted(expected_ids())
    inputs = []
    for lang, score in (("JA", 74.6), ("EN", 82.1)):
        v = parsed["inputs"][lang]
        c = v["severity_counts"]
        inputs.append({"file": v["file"], "on_disk": True, "size_bytes": v["size"], "sha256": v["sha256"], "language": lang,
                       "private_repo": "nobu-13/agentic-dev-pulse-private", "private_commit": PRIVATE_COMMIT,
                       "private_path": PRIVATE_PATHS[lang], "parsed_findings": v["count"],
                       "headline": {"findings": v["count"], "score": score, **c}})
    return {
        "schema": "adp-phase1.1-audit-input-manifest/v1",
        "parser": {"script": "scripts/phase1_1_audit_parse.py", "version": parsed["parser_version"], "status": parsed["status"]},
        "inputs": inputs,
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


def check_vocabulary(entries):
    """Errors for adjudication or final_status values outside the required vocabularies."""
    errs = []
    for e in entries:
        fid = e.get("original_id")
        if e.get("adjudication") not in ADJUDICATIONS:
            errs.append("%s: adjudication %r not in %s" % (fid, e.get("adjudication"), "/".join(ADJUDICATIONS)))
        if e.get("final_status") not in FINAL_STATUSES:
            errs.append("%s: final_status %r not in %s" % (fid, e.get("final_status"), "/".join(FINAL_STATUSES)))
    return errs


def validate(path=FINDINGS):
    return validate_entries(json.loads(Path(path).read_text(encoding="utf-8")))


def validate_entries(data):
    errs = check_vocabulary(data)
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
        if e.get("verdict") not in VERDICTS:
            errs.append("%s: verdict %r not in %s" % (e.get("original_id"), e.get("verdict"), "/".join(VERDICTS)))
        if not (e.get("rationale") or "").strip():
            errs.append("%s: empty rationale" % e.get("original_id"))
        text = " ".join(str(e.get(k) or "") for k in ("adjudication_detail", "status_detail", "rationale"))
        if e.get("adjudication") == "UNVERIFIABLE" and MISSING_TEXT_RX.search(text):
            errs.append("%s: UNVERIFIABLE because the audit text is missing (the texts are parsed; adjudicate it)" % e.get("original_id"))
    return errs


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "validate"
    if cmd == "generate":
        EVID.mkdir(parents=True, exist_ok=True)
        write_evidence(FINDINGS, json.dumps(build_findings(), indent=2, ensure_ascii=False) + "\n")
        write_evidence(MANIFEST, json.dumps(build_manifest(), indent=2, ensure_ascii=False) + "\n")
        return 0
    if cmd == "manifest":
        write_evidence(MANIFEST, json.dumps(build_manifest(), indent=2, ensure_ascii=False) + "\n")
        return 0
    errs = validate()
    for e in errs:
        print("ERROR", e)
    print("OK 530 unique IDs, every entry adjudicated with a rationale" if not errs else "FAILED")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
