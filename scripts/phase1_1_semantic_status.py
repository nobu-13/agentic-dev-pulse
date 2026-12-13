#!/usr/bin/env python3
"""Writes docs/ops/phase-1.1-semantic/finding-status.json: the status of each Phase 1.1 final acceptance finding handled by FEAT-003.

Derived data only (finding ids, update ids, claim ids, severity as recorded, statuses and my own wording). No audit text is copied. The C-series
rows are derived from the structural fields of the parity audit when the audit input is present next to the workspace (path argument); the
claim id is looked up in the candidate record, so a row says which claim to look at and whether a semantic item already rewrote it.
The original severity is always kept: a status never lowers it.

Statuses:
  CANDIDATE_FIXED            a fix candidate exists: the revision candidate was rewritten from a semantic item whose official check is CONFIRMED.
                             It is NOT independently verified and NOT closed; every row carries independent_verification NONE until a
                             reviewer who did not write the fix records a verdict.
  STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED
                             the structural problem is gone (Candidate Gate: 0 BLOCK) but the semantic quality of the content has not been
                             verified by anyone other than the author. Used by D-001 only. It is not a closed state.
  HANDED_OFF_KIRO_CREW       the candidate wording was scoped to its source, but the full fix needs a human decision (enable a source)
  NEEDS_INDEPENDENT          a deterministic edit is not enough; a fresh Agent run over the pinned input has to produce the text
  DEFERRED                   belongs to a later feature (site rendering, bundle, human-gated source)
Usage: python3 scripts/phase1_1_semantic_status.py [--audit-input DIR] [--out FILE]
"""
import argparse
import glob
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import ja_register as JR  # noqa: E402

CAND = ROOT / "docs" / "ops" / "phase-1.1-revision-candidates"
OUT = ROOT / "docs" / "ops" / "phase-1.1-semantic" / "finding-status.json"
SEM = ROOT / "docs" / "ops" / "phase-1.1-semantic" / "claim-structures.json"
CF, KC, NI, DF = "CANDIDATE_FIXED", "HANDED_OFF_KIRO_CREW", "NEEDS_INDEPENDENT", "DEFERRED"
SR = "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED"
CORRECTIONS = ROOT / "docs" / "ops" / "phase-1.1-semantic" / "finding-status-corrections.jsonl"

# (finding id, original severity, update, claim or None, status, note). Severity is the one the audit recorded.
TABLE = [
    ("A-001", "HIGH", "aidlc-release-v2.11.1", "aws-developer-impact-1", CF, "CHANGELOG line 36 at 895a35d names the AWS identity and the AWS CLI; the false 'does not mention AWS' sentence is gone."),
    ("B-003", "MEDIUM", "aidlc-release-v2.11.1", "aws-developer-impact-1", CF, "Same claim as A-001; the templated sentence stays on aws-developer-impact-2 where it is true."),
    ("A-002", "HIGH", "aidlc-release-v2.11.2", "specific-changes-25", CF, "CHANGELOG line 30 at 10a9bc9: only the Approved autonomously findings stay open and are not Accepted risk; the sentence now follows that item."),
    ("A-003", "HIGH", "aidlc-release-v2.11.2", "specific-changes-5", CF, "Lines 71 and 73 at 10a9bc9: the refresh sentence belongs to a stage line the user wrote, not to the Kiro plugin agent; removed here."),
    ("A-004", "HIGH", "aidlc-release-v2.11.4", "how-to-use-11", CF, "Lines 140 and 141 at 61fdb12: facts stay FACT; the advice moved to the new INFERENCE claim how-to-use-18 without telling the reader to drop the call or the flag."),
    ("A-005", "HIGH", "aidlc-release-v2.7.0", "specific-changes-5", CF, "Line 11 at 96b11d3 does not say which gates autonomous mode skips; the unsupported sentence was removed and the scope note kept."),
    ("B-001", "HIGH", "aidlc-release-v2.8.0", "aws-developer-impact-1", KC, "The negative 'not AWS-specific' assertion was removed and an UNKNOWN claim (aws-developer-impact-2) says the GitHub Release page was not analyzed. The full fix needs the human decision to enable the release notes as a source."),
    ("B-002", "HIGH", "aidlc-release-v2.8.1", None, KC, "The summary is scoped to the CHANGELOG section and says it does not cover the Release page. The full fix needs the same source decision. The severity is not lowered."),
    ("D-001", "HIGH", None, None, SR, "Structural BLOCK resolved: 0 BLOCK for all 27 candidates (Candidate Gate). Semantic quality is unverified: the 27 candidates are hand_edited_unverified and no independent reviewer has checked the content. This is not a closed state."),
    ("JA-015", "HIGH", "aidlc-release-v0.1.7", "specific-changes-1", KC, "Title, quick summary, specific-changes-1 and applicability-1 now attribute the label name to the CHANGELOG. The pinned workflow file at 2556c50 uses the label `rules` for the PR build and `codebuild` as the environment name (read through the GitHub API for verification only, not usable as evidence). Stating the correct label needs a human decision to enable the workflow file as a source."),
    ("A-006", "HIGH", "aidlc-release-v0.1.7", "specific-changes-1", KC, "Same as JA-015. The audit's own re-rating to MEDIUM is not applied here; severity stays HIGH."),
    ("JA-026", "HIGH", "aidlc-release-v1.0.0", "aws-developer-impact-1", KC, "UNKNOWN now says 'cannot be determined from the CHANGELOG alone'. Moving to a direct class needs the README of the pinned commit as an enabled source (human decision)."),
    ("A-007", "HIGH", "aidlc-release-v1.0.0", "aws-developer-impact-1", KC, "Same as JA-026."),
    ("JA-034", "HIGH", "aidlc-release-v1.0.1", "aws-developer-impact-1", KC, "Same as JA-026 for the Code Reviewer README."),
    ("A-008", "HIGH", "aidlc-release-v1.0.1", "aws-developer-impact-1", KC, "Same as JA-034."),
    ("A-009", "MEDIUM", "aidlc-release-v2.11.0", "constraints-1", CF, "'Three points' removed; lines 9 and 24 at 6a378b5 list the lead-agent-only default, Guard Policy off, Plan Approval off for express and poc, and the bugfix change."),
    ("A-010", "MEDIUM", "aidlc-release-v2.11.5", "how-to-use-3", CF, "Line 97 at 30d674e names the remedy (update the computer or pin); the old 'no remedy' sentence was wrong. The advice is one non-contradictory INFERENCE."),
    ("A-011", "MEDIUM", "aidlc-release-v2.8.0", "specific-changes-3", CF, "The unsupported FACT 'does not weaken the human approval boundary' is now a scope note: the CHANGELOG has no such assessment."),
    ("A-012", "MEDIUM", "aidlc-tag-v2.3.0", "how-to-use-3", CF, "Line 11 at 29a31f7: doctor surfaces drop records; it is not stated to report a skip caused by a missing bun. The claim says so."),
    ("A-016", "MEDIUM", None, None, NI, "v2.7.0, v2.8.0 and v2.8.1 mix a declared CHANGELOG line range with text from other sections. Which statements to keep or move is a content decision per claim."),
    ("A-017", "MEDIUM", None, None, NI, "The missing safety-weakening statements (v2.11.5 approve as is, v2.11.0 relaxed to off, v1.0.0 semgrep exclusion) need new Evidence lines, which only a fresh Agent run over the pinned input can add."),
    ("B-004", "MEDIUM", None, None, KC, "README and release-notes caveats need the human source decision; the in-scope part (the v0.1.8 'No action needed' summary wording) is left for independent reanalysis."),
    ("A-013", "MEDIUM", None, None, NI, "Mixed plain and polite Japanese: counted below. Not bulk converted (forbidden); polite wording was written by hand in every item of this feature."),
    ("A-014", "MEDIUM", None, None, NI, "Broken sentences in tag-v2.1.7 and tag-v2.6.18 come from a bulk replace; each needs rewriting from the claim meaning."),
    ("A-015", "MEDIUM", None, None, NI, "Glossary entries quoted from main, not from the pinned commit (v2.1.2, v2.2.0, v2.11.3): needs per-commit definitions read from the pinned tree."),
    ("A-018", "MEDIUM", None, None, NI, "Headline and summary conditions (v2.11.4, tag-v2.1.1, v0.1.7): rewrite per record."),
    ("A-019", "LOW", None, None, DF, "Fixed wording of the metadata-only page belongs to the site rendering feature."),
    ("A-020", "MEDIUM", None, None, NI, "AWS impact labels against body text (v0.1.7, v0.1.8, v2.9.0, v2.11.5)."),
    ("A-021", "LOW", None, None, NI, "INFERENCE claims without a Japanese basis: counted below. A basis has to be written from the evidence, not generated."),
    ("B-005", "LOW", "aidlc-release-v2.11.2", None, NI, "Quick summary bullet wording."),
    ("B-006", "LOW", None, None, NI, "Scope sentence of v2.8.0 security-considerations-1 and v2.7.0 unknowns-3."),
    ("B-007", "LOW", None, None, NI, "Repeated attribution phrase (v2.11.3 and site)."),
    ("B-008", "LOW", "aidlc-release-v2.12.0", None, NI, "Advice labelled as FACT in other claims: the split mechanism exists (semantic_claim, how-to-use-18 is the first use); the remaining claims need a decision per claim."),
    ("B-009", "LOW", None, None, KC, "Glossary additions are a recorded human decision."),
]


# Append-only corrections. A prior status record is never overwritten; a correction is a new line that points at what it corrects.
# Each line carries the sha256 of the previous line (prev_line_sha256), so an edit of an earlier line breaks the chain.
CORRECTION_RECORDS = [
    {"correction_id": "COR-001", "finding_id": "D-001", "field": "status",
     "corrects": {"status": CF, "note_excerpt": "Closed in FEAT-002: 0 BLOCK for all 27 candidates", "recorded_in": "docs/ops/phase-1.1-semantic/finding-status.json at fd9aeae"},
     "new": {"status": SR, "structural_block": "RESOLVED", "semantic_quality": "UNVERIFIED", "independent_verification": "NONE"},
     "reason": "The wording said Closed. Zero BLOCK checks show the structural problem is gone. They do not show the content is right: all 27 candidates are hand_edited_unverified and no reviewer other than the author has checked them."},
    {"correction_id": "COR-002", "finding_id": "*", "field": "status meaning",
     "corrects": {"status": CF, "recorded_in": "scripts/phase1_1_semantic_status.py status table at fd9aeae ('waits for human review')"},
     "new": {"status": CF, "independent_verification": "NONE",
             "meaning": "a fix candidate exists; it is not independently verified and it is not closed"},
     "reason": "CANDIDATE_FIXED could be read as fixed. It means only that a candidate text exists. Every finding row now carries independent_verification NONE."},
]


def append_corrections(path=CORRECTIONS):
    """Appends the records of CORRECTION_RECORDS that are not in the file yet. Existing lines are never rewritten. Returns the ids appended."""
    import hashlib
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    have = {json.loads(x)["correction_id"] for x in lines}
    added = []
    for rec in CORRECTION_RECORDS:
        if rec["correction_id"] in have:
            continue
        prev = hashlib.sha256(lines[-1].encode("utf-8")).hexdigest() if lines else None
        line = json.dumps(dict(rec, seq=len(lines) + 1, prev_line_sha256=prev), ensure_ascii=False, sort_keys=True)
        lines.append(line)
        added.append(rec["correction_id"])
    if added:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return added


def candidates():
    out = {}
    for f in sorted(glob.glob(str(CAND / "*" / "record.candidate.json"))):
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        out[r["update_id"]] = r
    return out


def metrics(cands):
    plain, no_basis = {}, {}
    for uid, r in cands.items():
        n = sum(len(JR.plain_sentences((c["text"] or {}).get("ja", ""))) for c in r["claims"])
        plain[uid] = n
        nb = [c["claim_id"] for c in r["claims"] if c["kind"] == "INFERENCE" and not ((c.get("basis_i18n") or {}).get("ja") or "").strip()]
        if nb:
            no_basis[uid] = nb
    return {"plain_form_sentences_in_ja_claims": {"total": sum(plain.values()), "by_update": plain},
            "inference_claims_without_ja_basis": {"total": sum(len(v) for v in no_basis.values()), "by_update": no_basis}}


def c_rows(audit_dir, cands, sem_claims):
    f = Path(audit_dir) / "final-acceptance" / "session-c" / "session-c-findings.json"
    if not f.exists():
        return None
    rows = []
    for x in json.loads(f.read_text(encoding="utf-8")):
        uid, idx = x["update_id"], None
        try:
            idx = int(x["path"].split("claims[")[1].split("]")[0])
        except (IndexError, ValueError):
            pass
        claims = cands[uid]["claims"] if uid in cands else []
        cid = claims[idx]["claim_id"] if idx is not None and idx < len(claims) else None
        rows.append({"finding_id": x["fid"], "severity": x["severity"], "update_id": uid, "claim_id": cid, "parity_class": x["class"],
                     "fragment_still_in_candidate": bool(x.get("present_in_candidate_text")), "rewritten_by_semantic_item": (uid, cid) in sem_claims,
                     "status": NI, "independent_verification": "NONE",
                     "note": "JA/EN parity needs both languages checked against the official line; the audit's suggested Japanese is not applied (English is not the only correct premise)."})
    return sorted(rows, key=lambda r: r["finding_id"])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit-input", default=str(ROOT.parent / "audit-input"))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    cands = candidates()
    sem = json.loads(SEM.read_text(encoding="utf-8"))
    sem_claims = {(it["update_id"], cl["claim_id"]) for it in sem["items"] for cl in it["claims"]}
    rows = [{"finding_id": f, "severity": s, "update_id": u, "claim_id": c, "status": st, "independent_verification": "NONE", "note": n}
            for f, s, u, c, st, n in TABLE]
    for r in rows:
        if r["status"] == SR:
            r["structural_block"], r["semantic_quality"] = "RESOLVED", "UNVERIFIED"
    crows = c_rows(a.audit_input, cands, sem_claims)
    doc = {"schema": "adp-semantic-finding-status/1", "severity_rule": "the severity of the audit is kept; no status lowers it",
           "statuses": [CF, SR, KC, NI, DF], "findings": rows, "c_series": crows, "metrics": metrics(cands),
           "counts": dict(Counter(r["status"] for r in rows + (crows or [])))}
    Path(a.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(doc["counts"])
    if Path(a.out) == OUT:
        print("corrections appended:", append_corrections())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
