#!/usr/bin/env python3
"""Phase 1.1 WP9: remediation CANDIDATES for the 34 approved records (new revisions, status REVIEW_REQUIRED, never registered or published).

Reads data/updates (read only) and writes only under docs/evidence/phase-1.1/content-quality-hardening/:
  candidates/<update_id>/record.candidate.json   the candidate record (approval and publication removed, review_status REVIEW_REQUIRED)
  candidates/<update_id>/diff.json               field level diff against the approved record
  article-revision-manifest.json                 one entry per article: old/new record hash, review digest, reason, finding IDs, evidence, diff
  human-review-package/                          per-article diff files and the approval-needed list

Remediation order (no unconditional re-analysis): renderer fix, shared common content, language field of the target, the specific claim,
evidence only after a source license check, re-analysis only where nothing else can fix it. This run changes only:
  * claim.basis_i18n.ja for every claim that has an English-only `basis` (language field fix; machine-drafted translation of the same basis,
    NOT human verified)
  * aws_impact_class on claims that a DIRECT_IMPACT declaration contradicts (claim fix; heuristic proposal, NOT a semantic review)
Nothing is approved here: no HUMAN_APPROVED, no approval marker, no registry entry. Usage: python3 scripts/phase1_1_wp9_candidates.py
"""
import copy
import glob
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _evidence_write import write_evidence  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "_wp9"))
from adp import aws_impact as AWS  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import record as REC  # noqa: E402
from adp.util import canonical_json, sha256_text  # noqa: E402
from ja_part1 import JA1  # noqa: E402
from ja_part2 import JA2  # noqa: E402
import round1 as R1  # noqa: E402

OUT = ROOT / "docs" / "evidence" / "phase-1.1" / "content-quality-hardening"
BASE = "e2aea21"
REVISION = "phase-1.1/WP9"
STATUS = "REVIEW_REQUIRED"

RENDERER_NOTE = ("Renderer and UI fixes (WP5 marked English fallback, WP6 reader view and approval wording, WP7 UI hardening) apply to every "
                 "article through the site code. They change no record. The rendered page text changes, so a reader must approve them as a template change.")
COMMON_NOTE = ("Shared content (glossary packages/aidlc/glossary.json, analysis note wording, package pages) is fixed once, not per article. "
               "The English-only analysis note is shown with a marked English fallback (WP5) until a Japanese note is approved.")


def load_records():
    out = {}
    for f in sorted(glob.glob(str(ROOT / "data" / "updates" / "*" / "*" / "data.json"))):
        p = Path(f)
        out[p.parent.parent.name] = (p, json.loads(p.read_text(encoding="utf-8")))
    return out


def basis_drafts(records):
    """{English basis: Japanese draft}. The order of first appearance (sorted by record path) fixes the pairing with JA1 + JA2."""
    order = []
    for _, (_, rec) in records.items():
        for c in rec.get("claims") or []:
            b = c.get("basis")
            if b and b not in order:
                order.append(b)
    ja = JA1 + JA2
    if len(order) != len(ja):
        raise SystemExit("basis count %d != drafts %d" % (len(order), len(ja)))
    return dict(zip(order, ja))


def flat(o, prefix=""):
    """Leaf paths of a JSON value, for the field level diff."""
    if isinstance(o, dict):
        for k in sorted(o):
            yield from flat(o[k], "%s/%s" % (prefix, k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flat(v, "%s/%d" % (prefix, i))
    else:
        yield prefix, o


def field_diff(old, new):
    a, b = dict(flat(old)), dict(flat(new))
    out = []
    for k in sorted(set(a) | set(b)):
        if k not in b:
            out.append({"path": k, "op": "remove", "old": a[k]})
        elif k not in a:
            out.append({"path": k, "op": "add", "new": b[k]})
        elif a[k] != b[k]:
            out.append({"path": k, "op": "change", "old": a[k], "new": b[k]})
    return out


def build_candidate(uid, rec, drafts):
    """Returns (candidate record, classifications, reasons, finding ids, evidence, counts)."""
    cand = copy.deepcopy(PC.approval_target(rec))
    classes, reasons, fids, evid = ["renderer_fix", "common_content"], [RENDERER_NOTE, COMMON_NOTE], ["RC-JA-ENGLISH", "RC-STATUS-LINE"], []
    n_ja, n_cls, n_txt = 0, 0, 0
    if rec.get("claims"):
        refs = {e["ref_id"]: e for e in rec.get("evidence_references") or [] if e.get("ref_id")}
        for c in cand["claims"]:
            b = c.get("basis")
            if b and not (c.get("basis_i18n") or {}).get("ja"):
                c["basis_i18n"] = {"en": b, "ja": drafts[b]}
                n_ja += 1
            problem = AWS.check_claim(c, refs)
            if problem:
                got, why = AWS.suggest_class(c, refs)
                evid.append({"claim_id": c["claim_id"], "finding": problem, "reason": why[0],
                             "cited_refs": list(c.get("evidence_refs") or [])})
                if (uid, c["claim_id"]) in R1.AWS_OVERRIDES:
                    got = R1.AWS_OVERRIDES[(uid, c["claim_id"])]
                if got is None:
                    evid[-1]["review_round_1"] = "proposal withdrawn: the approved classification stays (the claim text states a requirement on the reader's AWS account)"
                    continue
                c["aws_impact_class"] = got
                n_cls += 1
        if n_ja:
            classes.append("language_field_fix")
            reasons.append("%d claim(s) had an English-only `basis`; the candidate adds basis_i18n {en: same text, ja: machine-drafted translation of that text}." % n_ja)
        if n_cls:
            classes.append("claim_fix")
            fids.append("RC-AWS-BADGE")
            reasons.append("%d claim(s) declared DIRECT_IMPACT but the claim text does not support it (WP4 consistency rule: a service name alone is not DIRECT). "
                           "The candidate sets aws_impact_class to the heuristic suggestion. A reader must confirm it." % n_cls)
        n_title = 0
        if uid in R1.TITLES:
            en, ja = R1.TITLES[uid]
            cand["title"] = {"en": "AI-DLC %s: %s" % (rec["version"], en), "ja": "AI-DLC %s: %s" % (rec["version"], ja)}
            n_title = 1
        fixed = sorted(set(R1.apply_text_fixes(uid, cand) + (R1.apply_action_fixes(uid, cand) if rec.get('schema_version') == 'adp-update-record/v2' else []) + R1.apply_added_claims(uid, cand) + R1.apply_claim_refs(uid, cand) + R1.apply_claim_edits(uid, cand) + R1.apply_added_qs(uid, cand) + R1.apply_qs_ids(uid, cand)))
        fixed_r1 = [f for f in fixed if not f.startswith(('R2 ', 'R3 ', 'R4 ', 'R5 ', 'R6 ', 'F4 '))]
        fixed_r2 = [f for f in fixed if f.startswith('R2 ')]
        fixed_r3 = [f for f in fixed if f.startswith('R3 ')]
        fixed_r4 = [f for f in fixed if f.startswith('R4 ')]
        fixed_r5 = [f for f in fixed if f.startswith('R5 ')]
        fixed_r6 = [f for f in fixed if f.startswith('R6 ')]
        fixed_f4 = [f for f in fixed if f.startswith('F4 ')]
        if n_title:
            classes.append("title_fix")
            fids.append("R1-TITLE")
            reasons.append("Round 1 independent review (EN O-L1): the generic title 'Main technical changes' is replaced by the main change, restated from the first Quick Summary item or summary of this record. Machine drafted, not verified.")
        if fixed:
            classes.append("text_fix")
            fids.extend(("R1-" if not f.startswith(("R2 ", "R3 ", "R4 ", "R5 ", "R6 ", "F4 ")) else "") + f.replace(" ", "-") for f in fixed)
            if fixed_r1:
                reasons.append("Round 1 independent review text fixes (%s): literal sentence replacements that add nothing the record's own claims do not already state. Machine drafted, not verified." % ", ".join(fixed_r1))
            if fixed_r2:
                reasons.append("Round 2 independent review text fixes (%s): literal sentence replacements (and, for the v2.12.0 `intent delete` key point, a changed action label) that add nothing the record's own claims do not already state. Machine drafted, not verified." % ", ".join(fixed_r2))
            if fixed_f4:
                reasons.append("FEAT-004 pass 2 text fixes from the adjudication of the audit findings (%s): literal sentence replacements, one edited claim and added claims that restate the CHANGELOG text the record already cites or say what this analysis did not read (the 2.11.3 section of the same CHANGELOG for the v2.8.1 security note). Machine drafted, not verified." % ", ".join(fixed_f4))
            if fixed_r6:
                reasons.append("Round 6 independent review text fixes (%s): literal sentence replacements and one regex (casing of a product name after a prefix), advice of the analysis relabelled from FACT to INFERENCE with a basis (v2.11.5), added key points (v2.11.3 approval spoofing fix, v2.11.5 inferred advice) that add nothing the record's own claims do not already state. Machine drafted, not verified." % ", ".join(fixed_r6))
            if fixed_r5:
                reasons.append("Round 5 independent review text fixes (%s): literal sentence replacements, one regex (決定的 to 決定論的), one claim kind change (v1.0.1 FACT to INFERENCE), one changed action label (v2.6.18), added claims and one added key point (v2.11.0 Security, v2.7.0 UNKNOWN) that add nothing the record's own claims or the pinned CHANGELOG lines named in them do not already state. Machine drafted, not verified." % ", ".join(fixed_r5))
            if fixed_r4:
                reasons.append("Round 4 independent review text fixes (%s): literal sentence replacements, spelling and term fixes, three changed action labels (v2.8.0 two items, v2.2.0 one item) and one added evidence reference (v2.7.0 security-considerations-1 gains r5, an existing reference of the same record) that add nothing the record's own claims or cited CHANGELOG lines do not already state. Machine drafted, not verified." % ", ".join(fixed_r4))
            if fixed_r3:
                reasons.append("Round 3 independent review text fixes (%s): literal sentence replacements, wording and spelling fixes, one changed action label (v2.1.6 Kiro hook) and one added UNKNOWN claim (v2.11.1) that add nothing the record's own claims do not already state. Machine drafted, not verified." % ", ".join(fixed_r3))
        n_txt = len(fixed) + n_title
        cand.setdefault("source_metadata", {})["phase1_1_revision"] = {
            "revision": REVISION, "kind": "REMEDIATION_CANDIDATE", "review_status": STATUS, "human_approved": False,
            "is_new_analysis": False, "reanalysis_run": False, "base_record_review_digest": PC.review_digest(rec),
            "review_round": "independent-review-round-6", "round1_fixes": fixed_r1 + (["EN O-L1 title"] if n_title else []), "round2_fixes": fixed_r2, "round3_fixes": fixed_r3, "round4_fixes": fixed_r4, "round5_fixes": fixed_r5, "round6_fixes": fixed_r6, "feat004_fixes": fixed_f4,
            "machine_drafted_fields": (["claims[].basis_i18n.ja"] if n_ja else []) + (["title", "summary", "quick_summary", "claims[].text"] if n_txt else []),
            "heuristic_fields": ["claims[].aws_impact_class"] if n_cls else []}
    else:
        reasons.append("Metadata-only record: no claims, no English-only analysis text. The record body is unchanged; the candidate differs only in review status.")
    return cand, classes, reasons, fids, evid, (n_ja, n_cls, n_txt)


def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    write_evidence(p, json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def md_for(entry):
    L = ["# %s (%s)" % (entry["update_id"], entry["status"]), "",
         "Old record hash: `%s`" % entry["old_record_hash"], "New record hash: `%s`" % entry["new_record_hash"],
         "Old approved review digest: `%s`" % entry["old_approved_review_digest"], "New review digest: `%s`" % entry["new_review_digest"], "",
         "Classification: %s" % ", ".join(entry["classification"]), "", "## Change reason", ""]
    L += ["- " + r for r in entry["change_reason"]]
    L += ["", "Finding IDs: %s" % ", ".join(entry["finding_ids"]), "", "## Approval needed", ""]
    L += ["- " + a for a in entry["approval_needed"]]
    L += ["", "## Diff (%d field changes; full list in candidates/%s/diff.json)" % (len(entry["diff"]), entry["update_id"]), ""]
    for d in entry["diff"][:60]:
        if d["op"] == "change":
            L.append("- `%s`: change\n  - old: %s\n  - new: %s" % (d["path"], json.dumps(d["old"], ensure_ascii=False)[:300].rstrip(), json.dumps(d["new"], ensure_ascii=False)[:300].rstrip()))
        elif d["op"] == "add":
            L.append("- `%s`: add\n  - new: %s" % (d["path"], json.dumps(d["new"], ensure_ascii=False)[:300].rstrip()))
        else:
            L.append("- `%s`: remove (approval and publication management metadata)" % d["path"])
    if len(entry["diff"]) > 60:
        L.append("- ... %d more in diff.json" % (len(entry["diff"]) - 60))
    return "\n".join(L) + "\n"


def main():
    records = load_records()
    drafts = basis_drafts(records)
    entries, tot_ja, tot_cls = [], 0, 0
    for uid, (path, rec) in records.items():
        cand, classes, reasons, fids, evid, (n_ja, n_cls, n_txt) = build_candidate(uid, rec, drafts)
        if rec.get("schema_version") == "adp-update-record/v2":
            errs = REC.validate_record(cand)
            if errs:
                raise SystemExit("candidate %s invalid: %s" % (uid, errs[0]))
        tot_ja += n_ja
        tot_cls += n_cls
        diff = field_diff(rec, cand)
        needs = ["Template and renderer changes alter reader-visible content: human approval is required before they are released."]
        if n_ja:
            needs.append("Human review of %d machine-drafted Japanese basis translation(s) (not verified)." % n_ja)
        if n_txt:
            needs.append("Human review of the round 1, 2, 3, 4, 5 and 6 title and text fixes (machine drafted, EN and JA, not verified).")
        if n_cls:
            needs.append("Human semantic review of %d AWS impact class change(s) (heuristic, not verified)." % n_cls)
        needs.append("A new Approval Manifest entry and registry entry are needed before any publication. None is created here.")
        cand_path = "docs/evidence/phase-1.1/content-quality-hardening/candidates/%s/record.candidate.json" % uid
        write(OUT / "candidates" / uid / "record.candidate.json", cand)
        write(OUT / "candidates" / uid / "diff.json", diff)
        entries.append({
            "update_id": uid, "status": STATUS, "approved_record": str(path.relative_to(ROOT)), "candidate_record": cand_path,
            "old_record_hash": PC.review_digest(rec), "old_approved_review_digest": PC.approved_review_digest(rec),
            "new_record_hash": sha256_text(canonical_json(cand)), "new_review_digest": PC.review_digest(cand),
            "classification": classes, "change_reason": reasons, "finding_ids": fids, "evidence": evid,
            "record_changed": bool(n_ja or n_cls or n_txt), "round1_text_fixes": n_txt, "claims_ja_basis_added": n_ja, "claims_aws_class_changed": n_cls,
            "reanalysis": "NOT_NEEDED", "evidence_added": False, "approval_needed": needs, "human_approved": False,
            "registered": False, "diff": diff, "diff_file": "candidates/%s/diff.json" % uid})
        (OUT / "human-review-package").mkdir(parents=True, exist_ok=True)
        write_evidence((OUT / "human-review-package" / (uid + ".md")), md_for(entries[-1]))
    manifest = {
        "schema": "adp-phase1.1-article-revision-manifest/v1", "revision": REVISION, "base_commit": BASE, "status": STATUS,
        "article_count": len(entries), "human_approved": False, "registered": False,
        "counts": {"candidates": len(entries), "records_changed": sum(e["record_changed"] for e in entries),
                   "reanalyzed": 0, "reanalysis_avoided": len(entries), "evidence_added": 0, "ja_basis_drafts": tot_ja, "aws_class_changes": tot_cls},
        "rules": ["Approved records, approval markers, the Approval Manifest and past evidence are not modified.",
                  "Candidates are not registered and are not under data/site-data.",
                  "Machine-drafted Japanese is not verified. A human must review it.",
                  "Template and renderer changes that alter reader-visible content require human approval."],
        "articles": entries}
    write(OUT / "article-revision-manifest.json", manifest)
    write(OUT / "candidates" / "basis-ja-drafts.json", {"status": "MACHINE_DRAFTED_NOT_VERIFIED", "pairs": [{"en": k, "ja": v} for k, v in drafts.items()]})
    idx = ["# Human review package (WP9)", "",
           "All entries are REVIEW_REQUIRED candidates. Nothing here is approved, registered or published.", "",
           "**Template changes that alter reader-visible content need explicit human approval.** This covers the renderer, UI and shared-content",
           "fixes of WP5 to WP7 (marked English fallback, reader view, approval wording, UI hardening). They change the page text of all %d articles." % len(entries), "",
           "## Template-level wording that needs approval (not a record field)", "",
           "- **Metadata-only note (7 pages: aidlc-metadata-only-v0.1.0 to v0.1.6).** The analysis-method card of the detail page shows a template text chosen by the recorded reason code",
           "  (`site/src/lib/analysis.ts`, `METADATA_ONLY[...].detail`). It says the pipeline recorded that a later CHANGELOG has a section. It is not written into any record.",
           "  The approved stored summary and index summary are shown unchanged (review r7). Approve or reject this note as a template change.",
           "- **AWS impact badge wording.** \"none\" is replaced by \"not stated\" or \"undetermined\" on approved pages that had no direct and no contextual claim.",
           "- **AWS impact class proposals.** `aws_impact_class` values in candidates come from a keyword heuristic (`suggest_class`). They are proposals; a person must read each claim.",
           "- **Search term not in the address (analytics builds only).** With an analytics ID the updates search term is not written to the address bar (review r7). Back and Forward keep the term through in-memory history state (review r7 v2).",
           "- **Version sort option on the updates list.** `version` (newest first) and `version-asc` sort choices were added as an explicit version-order option, a WP7 requirement of the Phase 1.1 task (\"必要に応じて明示的なVersion順の選択肢を追加する\"). Approve or reject as a template change.", "",
           "## Counts", "", "- Candidates: %d" % len(entries), "- Records changed: %d" % manifest["counts"]["records_changed"],
           "- Re-analyzed: 0; re-analysis avoided: %d" % len(entries), "- Evidence added: 0 (none was needed, so no source license check was triggered)",
           "- Machine-drafted Japanese basis translations awaiting review: %d claims" % tot_ja,
           "- AWS impact class proposals awaiting semantic review: %d claims" % tot_cls, "", "## Articles", ""]
    for e in entries:
        idx.append("- [%s](%s.md): %s%s" % (e["update_id"], e["update_id"], ", ".join(e["classification"]), "" if e["record_changed"] else " (record unchanged)"))
    write_evidence((OUT / "human-review-package" / "README.md"), "\n".join(idx) + "\n")
    write(OUT / "human-review-package" / "approval-needed.json", {
        "status": STATUS, "template_changes_need_human_approval": True,
        "items": [{"update_id": e["update_id"], "approval_needed": e["approval_needed"]} for e in entries]})
    print("candidates %d, records changed %d, ja basis %d, aws class %d" % (len(entries), manifest["counts"]["records_changed"], tot_ja, tot_cls))


if __name__ == "__main__":
    main()
