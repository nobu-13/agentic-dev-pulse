#!/usr/bin/env python3
"""Crew readiness WP2/WP3: reclassifies the 194 deterministic fixes and refreshes the Crew handoff counts.

Reads (never writes) the approved records under data/updates, the revision candidates and revision.json files under
docs/ops/phase-1.1-revision-candidates and docs/ops/phase-1.1-semantic. Logic lives in adp.crew_classification so a later generator can
import it. Writes under docs/handoff/phase-1.1-crew:
  deterministic-classification.json   every deterministic fix with its class, technical categories and reason; the seeded 20 percent sample
  japanese-register-targets.json      the plain-form Japanese sentences that are real correction targets, with the exclusion counts
  claim-work-packages/*.json          fix packages promoted from the deterministic set are added (scope EVIDENCE_RECHECK, all-item check)
  claim-work-packages/index.json      counts, candidate digests, items still sampled
  claim-work-packages/open-findings.json   carried items: A-015, A-019, the 57 open findings, the 8 unsupported INFERENCE claims
  semantic-regeneration-targets.json  totals and per-update counts
Idempotent: promoted packages are dropped and rebuilt on every run. Approved data and registered evidence are not touched.
Usage: python3 scripts/phase1_1_crew_reclassify.py [--check]
"""
import argparse
import glob
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import crew_classification as CC  # noqa: E402
from adp import reanalysis_triage as TR  # noqa: E402

CAND = ROOT / "docs" / "ops" / "phase-1.1-revision-candidates"
SEM = ROOT / "docs" / "ops" / "phase-1.1-semantic"
HAND = ROOT / "docs" / "handoff" / "phase-1.1-crew"
PKG = HAND / "claim-work-packages"
REF_KEYS = ("blob_sha", "line_end", "line_start", "locator", "path", "quote_sha256", "ref_id", "source_commit_sha", "source_kind")
PROMOTED = "PROMOTED_FROM_DETERMINISTIC"
CATEGORY_TEXT = {
    CC.TECHNICAL_MEANING: "The statement may assert something different from the approved record (removal, rewritten English, or changed Japanese wording).",
    CC.KIND_STATE: "The FACT / INFERENCE / UNKNOWN basis or unknown reason was written by hand.",
    CC.EVIDENCE_REF: "The evidence references changed.",
    CC.APPLICABILITY: "An applicability, compatibility, scope or constraint statement changed.",
    CC.SAFETY: "The claim touches safety, approval, security or risk wording.",
    CC.HAND_WRITTEN: "A hand-written technical claim or basis; it counted as deterministic before and has no independent check.",
}


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dump(p, doc, sort=True):
    """sort=False keeps the key order of the file being updated (index, targets, open findings) so the diff shows the real change."""
    Path(p).write_text(json.dumps(doc, indent=1, sort_keys=sort, ensure_ascii=False) + "\n", encoding="utf-8")


def approved_record(uid):
    files = glob.glob(str(ROOT / "data" / "updates" / uid / "*" / "data.json"))
    if len(files) != 1:
        raise SystemExit("%s: expected one approved record" % uid)
    return load(files[0]), files[0]


def semantic_checks():
    out = {}
    for it in load(SEM / "claim-structures.json")["items"]:
        for cl in it["claims"]:
            out.setdefault(it["update_id"], {})[cl["claim_id"]] = it["official_check"]["result"]
    return out


def classify_all():
    """Returns (rows, candidates, revisions). rows: one classification per deterministic claim, sorted."""
    checks = semantic_checks()
    rows, cands, revs = [], {}, {}
    for f in sorted(glob.glob(str(CAND / "*" / "revision.json"))):
        rev = load(f)
        uid = rev["update_id"]
        cand = load(Path(f).parent / "record.candidate.json")
        cands[uid], revs[uid] = cand, rev
        kinds = {c["claim_id"]: c["kind"] for c in cand["claims"]}
        approved = {c["claim_id"]: c["kind"] for c in approved_record(uid)[0]["claims"]}
        tri = TR.triage_revision(rev, checks.get(uid))
        for cid, reasons in sorted(tri["deterministic"].items()):
            ch = [c for c in rev["changes"] if c["where"] == "claim" and c["claim_id"] == cid]
            rows.append(CC.classify_deterministic(uid, cid, ch, kinds.get(cid) or approved.get(cid), reasons))
    return rows, cands, revs


def finding_rows():
    st = load(SEM / "finding-status.json")
    return st, list(st["findings"]) + list(st["c_series"] or [])


def build_package(uid, cid, row, cand, template, findings):
    """A work package for a deterministic fix promoted to the all-item evidence check. Same shape as the generated packages."""
    claim = next((c for c in cand["claims"] if c["claim_id"] == cid), None)
    refs_by_id = {r["ref_id"]: r for r in cand["evidence_references"]}
    problem = [{"code": PROMOTED, "description": "Counted deterministic before. It is a technical change and every statement is checked against the pinned lines (no sampling)."}]
    problem += [{"code": c, "description": CATEGORY_TEXT[c]} for c in row["technical_categories"]]
    pkg = {"claim_id": cid, "update_id": uid, "version": template["version"], "finding_ids": sorted(f["finding_id"] for f in findings if f["update_id"] == uid and f["claim_id"] == cid),
           "problem": problem, "triage_reasons": row["triage_reasons"], "reanalysis_scope": "EVIDENCE_RECHECK",
           "reanalysis_scope_description": "Every statement of the claim and every evidence reference is checked against the pinned lines. No sampling.",
           "acceptance_conditions": template["acceptance_conditions"], "prohibitions": template["prohibitions"],
           "usable_sources": template["usable_sources"], "source_commit": template["source_commit"]}
    if claim is not None:
        pkg["evidence_refs"] = [{k: refs_by_id[r][k] for k in REF_KEYS if k in refs_by_id[r]} for r in claim["evidence_refs"] if r in refs_by_id]
        pkg["current_candidate"] = {"claim_sha256": hashlib.sha256(json.dumps(claim, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest(),
                                    "kind": claim["kind"], "path": "docs/ops/phase-1.1-revision-candidates/%s/record.candidate.json" % uid,
                                    "status": "UNDER_REVIEW_NOT_TRUTH", "text": claim["text"]}
    else:
        approved = next(c for c in approved_record(uid)[0]["claims"] if c["claim_id"] == cid)
        pkg["evidence_refs"] = []
        pkg["current_candidate"] = None
        pkg["removed_claim"] = {"kind": approved["kind"], "text": approved["text"], "evidence_ref_ids": approved.get("evidence_refs", []),
                                "note": "The candidate dropped this claim. Check that the removal does not drop a statement the source supports."}
    return pkg


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="print the counts only, write nothing")
    args = ap.parse_args(argv)
    rows, cands, revs = classify_all()
    sample = CC.draw_sample(rows)
    status_doc, frows = finding_rows()
    index = load(PKG / "index.json")
    by_update = {r["update_id"]: [] for r in rows}
    for r in rows:
        by_update[r["update_id"]].append(r)

    # 1. packages: drop earlier promoted packages, add the current ones, refresh candidate digests
    scope = Counter()
    per_update = {}
    for entry in index["files"]:
        uid = entry["update_id"]
        doc = load(PKG / ("%s.json" % uid))
        pk = [p for p in doc["packages"] if not any(q["code"] == PROMOTED for q in p["problem"])]
        template = pk[0]
        for r in by_update.get(uid, []):
            if r["class"] == CC.EVIDENCE_CHECK_ALL:
                pk.append(build_package(uid, r["claim_id"], r, cands[uid], template, frows))
        pk.sort(key=lambda p: p["claim_id"])
        doc["packages"] = pk
        entry["packages"] = len(pk)
        entry["candidate_sha256"] = hashlib.sha256((CAND / uid / "record.candidate.json").read_bytes()).hexdigest()
        per_update[uid] = Counter(p["reanalysis_scope"] for p in pk)
        scope.update(per_update[uid])
        if not args.check:
            dump(PKG / ("%s.json" % uid), doc)
    independent = {"FULL_REANALYSIS": 64, "FOCUSED_RECHECK": 325, "EVIDENCE_RECHECK": 3}
    counts = CC.final_counts(independent, rows, sample)
    promoted = Counter(r["class"] for r in rows)
    cat_counts = Counter(c for r in rows for c in r["technical_categories"])
    style_classes = Counter(r["style_class"] for r in rows if r["class"] == CC.STYLE_SAMPLE)
    reason_counts = Counter(tuple(r["triage_reasons"]) for r in rows)
    to_package = [r for r in rows if r["class"] == CC.EVIDENCE_CHECK_ALL]
    counts["total_packages"] = sum(scope.values())
    counts["scope_counts"] = {k: scope.get(k, 0) for k in ("FULL_REANALYSIS", "FOCUSED_RECHECK", "EVIDENCE_RECHECK")}
    counts["by_triage_reason"] = {"+".join(k): v for k, v in sorted(reason_counts.items())}
    counts["technical_category_counts"] = dict(sorted(cat_counts.items()))
    counts["style_class_counts"] = dict(sorted(style_classes.items()))
    print(json.dumps(counts, indent=1, ensure_ascii=False))
    if args.check:
        return 0

    # 2. deterministic classification file
    dump(HAND / "deterministic-classification.json", {
        "schema": "adp-crew-deterministic-classification/1", "rule": "adp.crew_classification",
        "rule_summary": {"EVIDENCE_CHECK_ALL": "any technical meaning, FACT/INFERENCE/UNKNOWN, evidence reference, applicability, safety or hand-written technical claim change: every item gets an evidence check",
                         "STYLE_SAMPLE_20PCT": "pure style, notation or display change only: a seeded 20 percent sample per update is checked; a technical defect in the sample switches the whole style class to every item"},
        "sample": {"rate": CC.SAMPLE_RATE, "seed": CC.SAMPLE_SEED, "stratified_by": "update_id", "size": len(sample),
                   "state": "NOT_VERIFIED", "defects_found": [], "escalation": "adp.crew_classification.escalate"},
        "counts": counts,
        "items": [dict(r, sampled=(r["update_id"], r["claim_id"]) in sample) for r in rows]})

    # 3. Japanese register targets
    states = {}
    for uid, rev in revs.items():
        tri = TR.triage_revision(rev, semantic_checks().get(uid))
        for cid in tri["independent"]:
            states[(uid, cid)] = "INDEPENDENT_PACKAGE"
        for cid in tri["deterministic"]:
            states[(uid, cid)] = "DETERMINISTIC_CLAIM"
    summary, targets = CC.japanese_register_targets(cands)
    for t in targets:
        t["claim_state"] = states.get((t["update_id"], t["claim_id"]), "UNCHANGED_FROM_APPROVED")
    summary["by_claim_state"] = dict(sorted(Counter(t["claim_state"] for t in targets).items()))
    summary["by_kind"] = dict(sorted(Counter(t["kind"] for t in targets).items()))
    dump(HAND / "japanese-register-targets.json", {
        "schema": "adp-crew-japanese-register-targets/1",
        "rule": "Sentences reported by adp.ja_register.plain_sentences over the candidate Japanese claim text (the 1615 of finding-status metrics). "
                "Excluded: sentence ends inside a quote, code-only sentences, headings, noun endings (counter forms), sentences with no Japanese. "
                "Not bulk converted: each target is rewritten by hand in desu/masu.",
        "summary": summary, "targets": targets})

    # 4. index
    index["total_claim_packages"] = counts["total_packages"]
    index["scope_counts"] = counts["scope_counts"]
    index["independent_claim_packages"] = {"total": 392, "scope_counts": independent}
    index["promoted_from_deterministic"] = {"total": len(to_package), "scope": "EVIDENCE_RECHECK", "problem_code": PROMOTED,
                                            "by_category": dict(sorted(cat_counts.items()))}
    index["changed_claims"] = {"total": counts["changed_claims"], "full_reanalysis": 64, "focused_recheck": 328, "deterministic": len(rows)}
    index["deterministic_not_packaged"] = {
        "count": promoted[CC.STYLE_SAMPLE],
        "reason": "Pure style, notation or display change (Japanese register or notation only; English, kind, evidence and basis equal). Checked by a seeded 20 percent sample per update; see deterministic-classification.json. A technical defect in the sample switches the style class to every item.",
        "sample_size": len(sample), "classification_file": "deterministic-classification.json",
        "items": [{"update_id": r["update_id"], "claim_id": r["claim_id"], "reasons": r["triage_reasons"], "style_class": r["style_class"],
                   "sampled": (r["update_id"], r["claim_id"]) in sample} for r in rows if r["class"] == CC.STYLE_SAMPLE]}
    index["narrowing_rule"] = ("No claim of the 392 independent claims was dropped. Scope tiers only limit how much of a claim is reanalyzed. FULL_REANALYSIS: NEW_CLAIM, KIND_CHANGED, SCOPE_CHANGED, "
                               "OFFICIAL_SOURCE_NOT_CONFIRMABLE or any open finding. EVIDENCE_RECHECK: only evidence refs changed, or promoted from the deterministic set. FOCUSED_RECHECK: only English text edited or appended.")
    dump(PKG / "index.json", index, sort=False)

    # 5. open findings: carried items
    of = load(PKG / "open-findings.json")
    open_rows = [f for f in of["findings"]]
    ids = {f["finding_id"] for f in open_rows}
    metrics = status_doc["metrics"]["inference_claims_without_ja_basis"]
    pkg_ids = {(e["update_id"], p["claim_id"]) for e in index["files"] for p in load(PKG / ("%s.json" % e["update_id"]))["packages"]}
    inf = [{"update_id": u, "claim_id": c, "in_claim_package": (u, c) in pkg_ids} for u, cs in sorted(metrics["by_update"].items()) for c in cs]
    of["carried"] = {
        "open_findings": {"count": len(open_rows), "ids": sorted(ids), "by_status": dict(sorted(Counter(f["status"] for f in open_rows).items()))},
        "A-015": {"state": "NOT_DONE", "status": next(f["status"] for f in open_rows if f["finding_id"] == "A-015"),
                  "scope": "Glossary definitions for v2.1.2, v2.2.0, v2.11.3 from the pinned tree; no candidate exists."},
        "A-019": {"state": "DEFERRED", "status": next(f["status"] for f in open_rows if f["finding_id"] == "A-019"),
                  "scope": "Fixed wording of the metadata-only page; belongs to the site rendering work."},
        "unsupported_inference": {"count": len(inf), "claims": inf, "finding": "A-021", "need": "A Japanese basis written from the evidence (not generated)."}}
    of["awaiting_independent_verification"] = {
        "meaning": "A fix candidate exists. It is not independently verified and not closed.",
        "ids": sorted(f["finding_id"] for f in status_doc["findings"] if f["status"] in ("CANDIDATE_FIXED", "STRUCTURAL_RESOLVED_SEMANTIC_UNVERIFIED")),
        "D-001": "Structural BLOCK resolved (0 BLOCK for 27 candidates); semantic quality unverified."}
    dump(PKG / "open-findings.json", of, sort=False)

    # 6. semantic-regeneration-targets
    tg = load(HAND / "semantic-regeneration-targets.json")
    tg["totals"].update({"changed_claims": counts["changed_claims"], "claims_deterministic": len(rows),
                         "deterministic_evidence_check_all": len(to_package), "deterministic_style": promoted[CC.STYLE_SAMPLE],
                         "style_sample": len(sample), "crew_claim_packages": counts["total_packages"], "scope": counts["scope_counts"],
                         "independent_scope": independent})
    for t in tg["targets"]:
        uid = t["update_id"]
        t["deterministic_claims"] = len(by_update.get(uid, []))
        t["deterministic_evidence_check_all"] = sum(r["class"] == CC.EVIDENCE_CHECK_ALL for r in by_update.get(uid, []))
        t["deterministic_style"] = t["deterministic_claims"] - t["deterministic_evidence_check_all"]
        t["by_scope"] = dict(per_update[uid])
    dump(HAND / "semantic-regeneration-targets.json", tg, sort=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
