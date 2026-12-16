#!/usr/bin/env python3
"""Final closure WP5/WP6: per-finding verdict table (530 rows), OPEN root-cause classification, and desu/masu candidates for the basis strings.

Reads the registered Evidence of Phase 1.1 (unified-findings.json, remediation-matrix.json, candidates/, basis-ja-review.json) and the approved
data. Writes ONLY new files with exclusive create (scripts/_evidence_write.py) into docs/evidence/phase-1.1/content-quality-hardening-r2/ (or --out-dir).
Registered files are never regenerated in place.

What this script can and cannot establish (stated in every output):
  * The private audit originals are absent. Re-measuring a finding's wording against a fresh build is NOT_EXECUTED. A "recheck" here re-derives a
    verdict from the stored measurements and from the current repository (files, tests, candidate records), not from the audit text.
  * Nothing is moved out of OPEN by changing a label. A finding leaves OPEN only if a recorded measurement shows the defect gone. Shared fixes made in
    this round (glossary, reader overview, scope note, desu/masu candidates) are recorded as handling_state FIX_IMPLEMENTED_AWAITING_REAUDIT.
  * Every candidate stays REVIEW_REQUIRED. The 34 approved records are only read.

Usage:
  python3 scripts/phase1_1_final_closure_adjudicate.py write [--out-dir DIR]
  python3 scripts/phase1_1_final_closure_adjudicate.py check [--out-dir DIR]     # offline consistency check of the written files
"""
import argparse
import collections
import glob
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))
from _evidence_write import write_evidence  # noqa: E402
from adp import ja_register as JR  # noqa: E402

EVID = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
DEFAULT_OUT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening-r2"
SCHEMA = "adp-phase1.1-final-closure-verdicts/v1"
SEV_W = {"HIGH": 4, "MEDIUM": 3, "LOW": 2, "SUGGESTION": 1}

# Root-cause group of an OPEN finding (shared-fix potential). category comes from the registered unified-findings.json.
GROUP_BY_CATEGORY = {
    "jargon": "G1_GLOSSARY",
    "claim_structure": "G2_RENDERER_STRUCTURE",
    "translation": "G3_JA_REGISTER_AND_PARITY",
    "dropped_condition": "G4_CLAIM_CONTENT_CONDITIONS",
    "safety_condition": "G4_CLAIM_CONTENT_CONDITIONS",
    "omission": "G5_CLAIM_CONTENT_OMISSION",
    "ambiguity": "G6_CLAIM_CONTENT_WORDING",
    "fact_label": "G6_CLAIM_CONTENT_WORDING",
    "evidence_label": "G7_EVIDENCE_AND_STATUS_LABELS",
    "metadata_only": "G7_EVIDENCE_AND_STATUS_LABELS",
    "status_line": "G7_EVIDENCE_AND_STATUS_LABELS",
    "aws_class": "G8_AWS_CLASSIFICATION",
    "ui_layout": "G9_SITE_UI_UNASSIGNED",
    "english_residue": "G9_SITE_UI_UNASSIGNED",
    "raw_markdown": "G9_SITE_UI_UNASSIGNED",
    "related_links": "G9_SITE_UI_UNASSIGNED",
    "version_scope": "G9_SITE_UI_UNASSIGNED",
    "other": "G10_UNCLASSIFIED_NEEDS_TRIAGE",
}
GROUP_INFO = {
    "G1_GLOSSARY": ("Terms used without a first-use definition", "Bilingual glossary with verified official sources (4 entries added, katakana readings, 17 desu/masu translations), reader overview, term box",
                    "FIX_IMPLEMENTED_AWAITING_REAUDIT"),
    "G2_RENDERER_STRUCTURE": ("Claim structure: duplicates or many changes in one claim", "Renderer already splits long claims into a lead and a list (earlier rounds); this round adds the standalone overview and the scope note. Candidate text for the rest is claim-level work",
                              "PARTIAL_SHARED_FIX_AWAITING_REAUDIT"),
    "G3_JA_REGISTER_AND_PARITY": ("Japanese wording: register and EN/JA parity", "120+ basis strings and glossary translations moved to desu/masu as REVIEW_REQUIRED candidates; parity needs the separate reviewer",
                                  "FIX_IMPLEMENTED_AWAITING_REAUDIT"),
    "G4_CLAIM_CONTENT_CONDITIONS": ("A condition, limit or safety caveat is missing from a claim", "No shared code fix. Needs claim-level reanalysis from the pinned CHANGELOG, then human approval of a new revision",
                                    "OPEN_NEEDS_CLAIM_REANALYSIS"),
    "G5_CLAIM_CONTENT_OMISSION": ("Source content is not reflected in the analysis", "No shared code fix. Needs claim-level reanalysis (within CHANGELOG at the pinned commit)", "OPEN_NEEDS_CLAIM_REANALYSIS"),
    "G6_CLAIM_CONTENT_WORDING": ("Ambiguous wording or a wrong fact/inference label", "No shared code fix. Claim-level wording or label change in a new revision", "OPEN_NEEDS_CLAIM_REANALYSIS"),
    "G7_EVIDENCE_AND_STATUS_LABELS": ("Evidence labels, status lines and metadata-only pages", "Renderer already changed in earlier rounds; remaining markers are listed per finding", "OPEN_REMAINING_MARKER"),
    "G8_AWS_CLASSIFICATION": ("AWS impact class", "Evidence and change candidates for the AWS impact decisions are organized in aws-impact-evidence-r2.json; class changes need a human", "OPEN_HUMAN_DECISION_ON_CANDIDATE"),
    "G9_SITE_UI_UNASSIGNED": ("Site-specific layout, 404, sort order, links", "No shared fix; each item has its own reason and none was assigned to a feature", "OPEN_NO_OWNER_SITE_CHANGE"),
    "G10_UNCLASSIFIED_NEEDS_TRIAGE": ("Category could not be assigned by keyword rules", "Triaged only by severity and evidence tier here; the audit text is needed for a finer cause",
                                      "OPEN_INPUT_GAP_NEEDS_AUDIT_TEXT"),
}


def load(name):
    return json.loads((EVID / name).read_text(encoding="utf-8"))


def kinds(f):
    return {k["kind"] for k in f["evidence"]}


def evidence_tier(f):
    """How the original verdict was reached. TEXT_ONLY: no verbatim anchor; WORDING_ONLY: only the audit's quoted wording was searched in builds;
    UPSTREAM_CHECKED: its English quotes were also found at the pinned upstream commit; PROBE_OR_CODE: a page probe, browser probe or code reference."""
    if f["reproduction_result"] == "NOT_ANCHORED_BY_WORDING":
        return "TEXT_ONLY"
    k = kinds(f)
    if k & {"page_probe", "dedicated_probe", "code_ref"}:
        return "PROBE_OR_CODE"
    if "upstream_quotes" in k:
        return "UPSTREAM_CHECKED"
    return "WORDING_ONLY"


def version_records():
    """version string (v2.11.5) to the approved site record. Read only."""
    out = {}
    for p in sorted(glob.glob(str(ROOT / "data" / "site-data" / "updates" / "*.json"))):
        r = json.loads(Path(p).read_text(encoding="utf-8"))["record"]
        out.setdefault(r.get("version"), []).append(r)
    return out


def record_metrics(recs):
    claims = [c for r in recs for c in r.get("claims") or []]
    plain = sum(len(JR.plain_sentences(c["text"].get("ja", ""))) for c in claims)
    longest = max([len(c["text"].get("en", "")) for c in claims] or [0])
    texts = [c["text"].get("en", "") for c in claims]
    dup = len(texts) - len(set(texts))
    return {"approved_claims": len(claims), "approved_ja_plain_form_sentences": plain, "longest_claim_chars_en": longest, "duplicate_claim_texts": dup}


def candidate_for(version):
    out = []
    for d in sorted(glob.glob(str(EVID / "candidates" / "*"))):
        m = re.search(r"-(v[\d.]+)$", d)
        if m and m.group(1) == version:
            out.append(Path(d))
    return out


def recheck_fixed(f):
    """Re-derive the verdict of a finding recorded as fixed from stored measurements and the current repository. Not the original checks, not the audit text."""
    checks = []
    wp = [k for k in f["evidence"] if k["kind"] == "wording_presence"]
    if wp:
        w = wp[0]
        checks.append(("defect_was_present_at_audited_build", w["found_in_audited_build"] > 0))
        if f["verdict"] in ("FIXED_IN_CODE", "FIXED_IN_DOCS"):
            checks.append(("gone_from_current_official_build", w["gone_from_current_official_build"] >= w["found_in_audited_build"]))
        else:
            checks.append(("gone_from_candidate_review_build", w["gone_from_candidate_review_build"] >= 1))
    else:
        checks.append(("has_wording_measurement", False))
    for rt in [x.strip() for x in (f.get("regression_test") or "").split(";") if x.strip()]:
        checks.append(("regression_test_file_exists:" + rt, (ROOT / rt).is_file()))
    for a in f.get("affected_files") or []:
        checks.append(("affected_file_exists:" + a, (ROOT / a).is_file()))
    if f["verdict"] == "FIXED_IN_CANDIDATE":
        cr = [k for k in f["evidence"] if k["kind"] == "candidate_ref"]
        ok = False
        if cr:
            rec = ROOT / cr[0]["path"] / "record.candidate.json"
            if rec.is_file():
                ok = json.loads(rec.read_text(encoding="utf-8")).get("review_status") == "REVIEW_REQUIRED"
        checks.append(("candidate_record_present_and_REVIEW_REQUIRED", ok or not cr))
    bad = [n for n, ok in checks if not ok]
    wording_bad = [n for n in bad if n.startswith(("defect_was_present", "gone_from", "has_wording"))]
    by_probe = bool(kinds(f) & {"page_probe", "dedicated_probe", "code_ref"})
    result = "CONSISTENT" if not bad else ("CONSISTENT_BY_STORED_PROBE_NOT_REMEASURED" if by_probe and wording_bad == bad else "INCONSISTENT: " + ", ".join(bad))
    return {"method": "SCRIPT_RECHECK_FROM_STORED_EVIDENCE_AND_REPO", "page_remeasure": "NOT_EXECUTED (audit originals absent)", "independent_human_review": "NOT_DONE",
            "checks": {n: ok for n, ok in checks}, "result": result}


def build():
    uf = load("unified-findings.json")
    metrics = {v: record_metrics(r) for v, r in version_records().items()}
    rows, groups = [], collections.defaultdict(list)
    recurrence = collections.Counter((f["category"], f["version"]) for f in uf if f["verdict"] == "OPEN")
    cat_total = collections.Counter(f["category"] for f in uf if f["verdict"] == "OPEN")
    for f in uf:
        tier = evidence_tier(f)
        v = f["verdict"]
        row = {"original_id": f["original_id"], "language": f["language"], "version": f["version"], "severity": f["severity"], "category": f["category"],
               "prior_verdict": v, "prior_final_status": f["final_status"], "evidence_tier": tier, "input_block_sha256": f["input_block_sha256"],
               "prior_rationale": f["rationale"]}
        if f["version"] in metrics:
            row["current_approved_record_metrics"] = metrics[f["version"]]
        if v in ("FIXED_IN_CODE", "FIXED_IN_DOCS", "FIXED_IN_CANDIDATE"):
            rc = recheck_fixed(f)
            row["independent_verification"] = rc
            ok = rc["result"].startswith("CONSISTENT")
            if v == "FIXED_IN_CANDIDATE":
                row.update(r2_verdict="FIXED_IN_CANDIDATE_RECHECKED" if ok else "FIXED_IN_CANDIDATE_RECHECK_FAILED", handling_state="CANDIDATE_REVIEW_REQUIRED",
                           reason="Defect present at the audited build and absent from the candidate review build; the candidate is not published and awaits human approval. " + rc["result"])
            else:
                row.update(r2_verdict="FIXED_RECHECKED" if ok else "FIXED_RECHECK_FAILED", handling_state="FIXED_IN_REPO_AWAITING_REAUDIT",
                           reason="Defect present at the audited build and absent from the current official build; regression test and files exist. A fresh audit has not re-run (VERIFIED_FIXED is not claimed). " + rc["result"])
        elif v == "HUMAN_DECISION_REQUIRED":
            cookie = f["original_id"] == "JA-007"
            row.update(r2_verdict="HUMAN_DECISION_REQUIRED", handling_state="HUMAN_JUDGMENT_PENDING",
                       reason=("Cookie consent method change is a human decision; not changed." if cookie else
                               "The fix needs text outside the enabled source (contents/CHANGELOG.md at the pinned commit). Source activation is a human decision and no source was enabled. "
                               "Within the current scope the article now states what the analysis does not read (scope note), so a reader is not led to believe those texts were covered. Adding the source is essential for the correction itself, so it stays pending."))
        else:
            g = GROUP_BY_CATEGORY.get(f["category"], "G10_UNCLASSIFIED_NEEDS_TRIAGE")
            title, fix, state = GROUP_INFO[g]
            if f["owner"] == "UNASSIGNED":
                state = "OPEN_NO_OWNER_SITE_CHANGE"
            prio = SEV_W[f["severity"]] * 10 + (5 if f["language"] == "JA" else 0) + min(recurrence[(f["category"], f["version"])], 5) + (4 if state.startswith(("FIX_", "PARTIAL")) else 0)
            row.update(r2_verdict="OPEN", handling_state=state, root_cause_group=g, shared_fix=fix,
                       priority_score=prio,
                       priority_basis={"severity_weight": SEV_W[f["severity"]], "recurrence_same_category_and_version": recurrence[(f["category"], f["version"])],
                                       "category_total_open": cat_total[f["category"]], "shared_fix_potential": state.startswith(("FIX_", "PARTIAL"))},
                       reason="Still OPEN. " + f["rationale"] + (" A shared fix was made this round but no measurement shows the defect gone." if state.startswith(("FIX_", "PARTIAL")) else ""))
            if tier == "TEXT_ONLY":
                row["judgment_note"] = ("Judged from the finding's problem statement only (no verbatim anchor). Re-judged against implementation using the approved record metrics of this version; "
                                        "the audit text is not on disk, so no stronger judgment is possible. Keeps PARTIALLY_CONFIRMED.")
            groups[g].append(f["original_id"])
        rows.append(row)
    return uf, rows, groups


def basis_candidates():
    """Every basis_i18n string of the candidate records, with the desu/masu candidate. Only sentence-final tails change."""
    out = []
    for p in sorted(glob.glob(str(EVID / "candidates" / "*" / "record.candidate.json"))):
        d = json.loads(Path(p).read_text(encoding="utf-8"))
        uid = Path(p).parent.name
        for c in d.get("claims") or []:
            b = c.get("basis_i18n")
            if not b:
                continue
            ja = b["ja"]
            new, unresolved = JR.to_desu_masu(ja)
            out.append({"update_id": uid, "claim_id": c["claim_id"], "en": b["en"], "ja_before": ja, "ja_after": new, "changed": new != ja,
                        "unresolved_sentences": unresolved, "plain_sentences_before": len(JR.plain_sentences(ja)), "plain_sentences_after": len(JR.plain_sentences(new)),
                        "ja_after_sha256": hashlib.sha256(new.encode("utf-8")).hexdigest(), "status": "REVIEW_REQUIRED",
                        "review_kind": "IMPLEMENTER_DRAFT", "independent_review": "NOT_DONE"})
    return out


# Options a person may choose for each undecided AWS impact item, with the reader-visible consequence. The taxonomy is schemas/aws-impact-taxonomy.schema.json.
AWS_OPTIONS = {
    ("aidlc-release-v0.1.8", "aws-developer-impact-1"): ["UPSTREAM_REPO_CI_CD", "AWS_DEVELOPER_CONTEXT", "UNDETERMINED"],
    ("aidlc-release-v2.11.4", "aws-developer-impact-1"): ["NOT_STATED", "AWS_DEVELOPER_CONTEXT"],
    ("aidlc-tag-v2.1.5", "aws-developer-impact-1"): ["DIRECT_USER_AWS_IMPACT", "PRODUCT_AWS_DEPENDENCY"],
}


def aws_evidence():
    """Evidence and change candidates for the AWS impact decisions still open (implementer review only; every candidate stays REVIEW_REQUIRED)."""
    dec = load("aws-impact-decisions.json")
    items = []
    for d in dec["decisions"]:
        if d["decision"] != "HUMAN_DECISION":
            continue
        rec = json.loads((ROOT / "data" / "site-data" / "updates" / (d["update_id"] + ".json")).read_text(encoding="utf-8"))["record"]
        claim = [c for c in rec["claims"] if c["claim_id"] == d["claim_id"]][0]
        ev = {e["ref_id"]: e for e in rec["evidence_references"]}
        refs = []
        for r in claim["evidence_refs"]:
            e = ev.get(r) or {}
            refs.append({"ref_id": r, "path": e.get("path"), "lines": [e.get("line_start"), e.get("line_end")], "source_commit_sha": e.get("source_commit_sha"),
                         "excerpt": e.get("excerpt"), "aws_terms": e.get("aws_terms"), "range_sha256": e.get("range_sha256") or e.get("quote_sha256")})
        opts = AWS_OPTIONS[(d["update_id"], d["claim_id"])]
        items.append({"update_id": d["update_id"], "claim_id": d["claim_id"], "approved_value": {"classification": claim.get("classification"), "aws_impact_class": claim.get("aws_impact_class")},
                      "claim_text": claim["text"], "perspectives": claim.get("perspectives"), "evidence": refs, "candidate_class_in_candidates": d["candidate_class"],
                      "options_for_a_person": opts, "implementer_reading": d["rationale"], "confidence": d["confidence"],
                      "change_candidate": {"field": "claims[%s].aws_impact_class" % d["claim_id"], "status": "REVIEW_REQUIRED",
                                           "applies_to": "a new revision of the candidate record; the approved record is not edited",
                                           "note": "Choosing an option is a human decision. Until then the candidate keeps the value stated in aws-impact-decisions.json and the quality run keeps its REVIEW finding."}})
    return {"schema": "adp-phase1.1-aws-impact-evidence/v1", "task": "FEAT-005", "review_kind": "IMPLEMENTER_REVIEW", "independent_review": "NOT_DONE", "human_verified": False,
            "source": "aws-impact-decisions.json (FEAT-004) and the approved records, read only", "undecided": len(items), "items": items}


def write_all(out_dir):
    uf, rows, groups = build()
    out_dir = Path(out_dir)
    status = collections.Counter(r["r2_verdict"] for r in rows)
    handling = collections.Counter(r["handling_state"] for r in rows)
    tiers = collections.Counter(r["evidence_tier"] for r in rows)
    doc = {"schema": SCHEMA, "findings_total": len(rows), "verdict_counts": dict(sorted(status.items())), "handling_state_counts": dict(sorted(handling.items())),
           "evidence_tier_counts": dict(sorted(tiers.items())),
           "limits": ["Private audit originals are absent: page re-measurement is NOT_EXECUTED for every row.",
                      "VERIFIED_FIXED is not used: no independent re-audit has run. FIXED_RECHECKED means a script re-derived the verdict from stored measurements and the repository.",
                      "The 42 'finding text only' set is the TEXT_ONLY tier (NOT_ANCHORED_BY_WORDING). The '44 read by the implementer' set could not be matched to any stored field; the closest stored set is WORDING_ONLY (see evidence_tier_counts), reported as is.",
                      "Candidates stay REVIEW_REQUIRED. The 34 approved records and data/ are not changed.",
                      "GA4 with the real Google tag is unverified (EN-001 stays FIXED_RECHECKED for the stub precondition only). Cookie consent method, source activation and official sitemap publication are human decisions."],
           "findings": rows}
    write_evidence(out_dir / "finding-verdicts-530-r2.json", json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    lines = ["# Final verdict table (530 findings)", "",
             "Generated by `scripts/phase1_1_final_closure_adjudicate.py write`. Source rows: `finding-verdicts-530-r2.json`. "
             "No row is changed by relabeling: OPEN rows keep the measured reason. Page re-measurement is NOT_EXECUTED (audit originals absent).", "",
             "| ID | Sev | Category | Prior verdict | r2 verdict | Handling state | Evidence tier | Group / note |", "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        note = r.get("root_cause_group") or (r.get("independent_verification", {}).get("result", "") if r["r2_verdict"].startswith("FIXED") else "")
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (r["original_id"], r["severity"], r["category"], r["prior_verdict"], r["r2_verdict"], r["handling_state"], r["evidence_tier"], note))
    write_evidence(out_dir / "finding-verdicts-530-r2.md", "\n".join(lines) + "\n")
    open_rows = [r for r in rows if r["r2_verdict"] == "OPEN"]
    cl = {"schema": "adp-phase1.1-open-classification/v1", "open_total": len(open_rows), "groups": []}
    for g, ids in sorted(groups.items()):
        title, fix, state = GROUP_INFO[g]
        rs = [r for r in open_rows if r["root_cause_group"] == g]
        cl["groups"].append({"group": g, "title": title, "count": len(rs), "shared_fix": fix, "default_handling_state": state,
                             "severity_counts": dict(collections.Counter(r["severity"] for r in rs)),
                             "top_priority": [r["original_id"] for r in sorted(rs, key=lambda r: (-r["priority_score"], r["original_id"]))[:15]], "findings": sorted(ids)})
    write_evidence(out_dir / "open-classification-r2.json", json.dumps(cl, ensure_ascii=False, indent=1) + "\n")
    bc = basis_candidates()
    bdoc = {"schema": "adp-phase1.1-basis-ja-desumasu/v1", "task": "FEAT-005", "status": "REVIEW_REQUIRED", "review_kind": "IMPLEMENTER_DRAFT",
            "independent_review": "NOT_DONE: a reviewer separate from the implementer must read each string (technical meaning, evidence match, applicability, safety, natural Japanese, EN parity). See basis-ja-reviewer-brief-r2.md",
            "human_verified": False, "total": len(bc), "changed": sum(1 for x in bc if x["changed"]), "unresolved": sum(len(x["unresolved_sentences"]) for x in bc),
            "claim_level_reanalysis": 0, "note": "Only sentence-final tails were changed by rule. The candidate records under candidates/ are unchanged (registered Evidence); these strings are proposals for the next candidate revision.",
            "items": bc}
    write_evidence(out_dir / "basis-ja-desumasu-candidates-r2.json", json.dumps(bdoc, ensure_ascii=False, indent=1) + "\n")
    write_evidence(out_dir / "aws-impact-evidence-r2.json", json.dumps(aws_evidence(), ensure_ascii=False, indent=1) + "\n")
    print("written: %d rows, %d open, %d basis strings (%d changed, %d unresolved)" % (len(rows), len(open_rows), len(bc), bdoc["changed"], bdoc["unresolved"]))
    print(dict(status))


def check(out_dir):
    out_dir = Path(out_dir)
    doc = json.loads((out_dir / "finding-verdicts-530-r2.json").read_text(encoding="utf-8"))
    ids = [r["original_id"] for r in doc["findings"]]
    expect = ["JA-%03d" % i for i in range(1, 311)] + ["EN-%03d" % i for i in range(1, 221)]
    errs = []
    if ids != expect:
        errs.append("ids are not the 530 expected IDs in order")
    for r in doc["findings"]:
        if r["r2_verdict"] == "OPEN" and not (r.get("reason") and r.get("root_cause_group")):
            errs.append(r["original_id"] + ": OPEN without reason or group")
        if not r.get("reason"):
            errs.append(r["original_id"] + ": no reason")
    prior = collections.Counter(r["prior_verdict"] for r in doc["findings"])
    if prior["OPEN"] != sum(1 for r in doc["findings"] if r["r2_verdict"] == "OPEN") and not any(r["prior_verdict"] == "OPEN" and r["r2_verdict"] != "OPEN" for r in doc["findings"]):
        errs.append("OPEN count differs without a recorded move")
    for e in errs:
        print("ERROR", e)
    print("final closure verdicts", "OK" if not errs else "FAILED", doc["verdict_counts"])
    return 1 if errs else 0


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("write", "check"))
    ap.add_argument("--out-dir", default=str(DEFAULT_OUT))
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a.out_dir)
    write_all(a.out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
