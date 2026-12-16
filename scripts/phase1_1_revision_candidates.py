#!/usr/bin/env python3
"""Rebuilds the 27 analyzed r7 candidates through the revision contract (adp.revision_contract) and runs the Candidate Gate after each one.

Parent: the approved record of the same update (data/updates/<id>/<hash8>/data.json), read only. Edited input: the r1 -> r6 -> r7 overlay
(scripts/recovery_r7_review_build.load_overlaid), plus the four content fixes below (finding D-001). Nothing under data/ or
docs/evidence is written. Candidates that the gate BLOCKs are not written; they are listed in revision-summary.json.
Output (unpinned, derived only): docs/ops/phase-1.1-revision-candidates/<update_id>/{record.candidate.json,revision.json} and
revision-summary.json. Append-only: refuses a non-empty output directory.
Usage: python3 scripts/phase1_1_revision_candidates.py [--out DIR]
"""
import argparse
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import recovery_r7_review_build as RR  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import registry as R  # noqa: E402
from adp import revision_contract as RC  # noqa: E402
from adp import reanalysis_triage as TR  # noqa: E402
from adp import semantic_claim as SC  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-revision-candidates"
SEMANTIC = ROOT / "docs" / "ops" / "phase-1.1-semantic" / "claim-structures.json"
NOW = datetime(2026, 12, 14, tzinfo=timezone.utc)
REASON = "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES"

# D-001 content fixes: (update_id, claim_id) -> fields set on the claim. UNKNOWN gets unknown_reason and the sources that were checked.
# A FACT without supporting evidence is downgraded to UNKNOWN (never kept as FACT). No claim gets new evidence here.
FIXES = {
    ("aidlc-release-v1.0.0", "use-cases-1"): {
        "unknown_reason": REASON, "checked_sources": ["changelog"],
        "basis": "The CHANGELOG lines name the tools but do not describe how they are used.",
        "basis_i18n": {"en": "The CHANGELOG lines name the tools but do not describe how they are used.",
                       "ja": "CHANGELOG の行はツールの名前を挙げているが、使い方は説明していない。"}},
    ("aidlc-release-v1.0.0", "unknowns-3"): {"unknown_reason": REASON, "checked_sources": ["changelog"]},
    ("aidlc-release-v1.0.1", "applicability-2"): {"unknown_reason": REASON, "checked_sources": ["changelog"]},
    ("aidlc-release-v2.8.1", "use-cases-2"): {
        "kind": "UNKNOWN", "unknown_reason": REASON, "checked_sources": ["changelog", "release-metadata"],
        "text": {"en": "This CHANGELOG section lists only bug fixes and states no usage scenario beyond the restored hooks, so other usage scenarios cannot be determined from it.",
                 "ja": "この CHANGELOG 節は不具合修正のみを述べており、フックの復旧に加えた利用シナリオは記載されていないため、ほかの利用シナリオは CHANGELOG からは判断できません。"}},
}
FIX_RATIONALE = {
    ("aidlc-release-v1.0.0", "use-cases-1"): "UNKNOWN claim had no unknown_reason; the stale basis said the claim was inferred from tool names.",
    ("aidlc-release-v1.0.0", "unknowns-3"): "UNKNOWN claim had no unknown_reason.",
    ("aidlc-release-v1.0.1", "applicability-2"): "UNKNOWN claim had no unknown_reason.",
    ("aidlc-release-v2.8.1", "use-cases-2"): "FACT claim without evidence references is downgraded to UNKNOWN (an absence statement has no line to cite).",
}
BASE_RATIONALE = ("The r7 edits changed agent text without recomputing the digest of the agent output, so the Gate check analysis.agentic "
                  "reported a mismatch. The edited record is now declared as an edit (content_revision, is_new_analysis false), its digest is "
                  "recomputed, the current prompt contract generation is stamped, and the Candidate Gate runs on the result.")


def parent_of(uid):
    files = PC.registered_revision_paths(str(ROOT / "data"), uid)
    if len(files) != 1:
        raise SystemExit("%s: expected exactly one approved record, found %d" % (uid, len(files)))
    return json.loads(Path(files[0]).read_text(encoding="utf-8"))


def semantic_doc():
    return json.loads(SEMANTIC.read_text(encoding="utf-8")) if SEMANTIC.exists() else {"items": [], "record_edits": [], "quick_summary_edits": []}


def edited_of(rec, semantic=None):
    """FIXES (D-001) first; the semantic structure items (docs/ops/phase-1.1-semantic) are applied on top when `semantic` is given.
    An item that does not match the base text refuses (STALE_BASE) instead of being applied."""
    rec = copy.deepcopy(rec)
    uid = rec["update_id"]
    for c in rec["claims"]:
        fix = FIXES.get((uid, c["claim_id"]))
        if fix:
            c.update(copy.deepcopy(fix))
    if semantic is not None:
        SC.apply_all(rec, semantic)
    return rec


def semantic_findings(semantic, uid):
    """{finding_id: rationale} of the semantic items, record edits and quick summary edits of one update."""
    out = {}
    for it in semantic.get("items") or []:
        if it["update_id"] == uid:
            for f in it["findings"]:
                if f.startswith(("EN-", "JA-")):
                    continue
                out.setdefault(f, []).append("%s rewritten from its semantic structure (official check %s: %s lines %s)" % (
                    it["claim_id"], it["official_check"]["result"], it["official_check"]["commit"][:8], it["official_check"]["lines"]))
    for e in (semantic.get("record_edits") or []) + (semantic.get("quick_summary_edits") or []):
        if e["update_id"] == uid:
            for f in e["findings"]:
                if not f.startswith(("EN-", "JA-")):
                    out.setdefault(f, []).append("%s wording scoped to its source" % (e.get("field") or "quick summary"))
    return {k: "; ".join(v) + "." for k, v in out.items()}


def main(argv):
    """--generation prompt-contract-v3-s reproduces the stored candidates under the legacy generation they were written under (verified
    against its pinned commit, adp.generator_contracts.historical_verification). Default: the CURRENT generation, whose output is new work."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--generation", default=None, help="legacy prompt contract generation to reproduce (reproduction only)")
    args = ap.parse_args(argv)
    if args.generation is None:
        return _run(Path(args.out))
    from adp import generator_contracts as GC
    with GC.historical_verification(args.generation):
        return _run(Path(args.out))


def _run(out):
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    sem = semantic_doc()
    summary = {"schema": "adp-revision-summary/1", "generated_for": "D-001", "revisions": [], "blocked": []}
    for rec in RR.load_overlaid():
        if rec.get("schema_version") != "adp-update-record/v2":
            continue
        uid = rec["update_id"]
        rationale = {"D-001": BASE_RATIONALE + "".join(" %s: %s" % (k[1], v) for k, v in FIX_RATIONALE.items() if k[0] == uid)}
        rationale.update(semantic_findings(sem, uid))
        res = RC.generate_revision(parent_of(uid), edited_of(rec, sem), sorted(rationale), rationale, reg, NOW)
        v = res["revision"]["verification"]
        row = {"update_id": uid, "verdict": v["verdict"], "blocking_checks": v["blocking_checks"], "review_checks": v["review_checks"],
               "revision_hash": res["revision"]["revision_hash"], "artifact_sha256": res["revision"]["artifact_sha256"]}
        if res["proceed"]:
            RC.write_revision(str(out), res)
            summary["revisions"].append(row)
        else:
            summary["blocked"].append(row)
        print(uid, v["verdict"], v["blocking_checks"])
    # Independent re-verification of what was written: every revision is re-hashed against its parent, and the Candidate Gate runs once over
    # the whole written set (a different run than the per-candidate runs above).
    written = [json.loads((out / r["update_id"] / "record.candidate.json").read_text(encoding="utf-8")) for r in summary["revisions"]]
    problems, reanalysis, triage = {}, {}, {}
    checks = {}
    for it in sem.get("items") or []:
        for cl in it["claims"]:
            checks.setdefault(it["update_id"], {})[cl["claim_id"]] = it["official_check"]["result"]
    for r in written:
        uid = r["update_id"]
        doc = json.loads((out / uid / "revision.json").read_text(encoding="utf-8"))
        bad = RC.verify_revision(doc, parent_of(uid), r)
        if bad:
            problems[uid] = bad
        # Claims whose text, kind or evidence differ from the approved parent were written by hand, not by the Agent. They keep REVIEW_REQUIRED
        # and are listed for independent reanalysis (a fresh Agent run over the pinned input), never counted as verified Agent output.
        cl = sorted({c["claim_id"] for c in doc["changes"] if c["claim_id"] and c["after"] is not None})
        if cl:
            reanalysis[uid] = cl
        triage[uid] = TR.triage_revision(doc, checks.get(uid))
    whole = RC.run_gate_on(written, reg, NOW) if written else None
    summary["batch_gate"] = None if whole is None else {
        "verdict": whole["verdict"], "block_checks": sorted({(c["id"], c["update_id"]) for c in whole["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"}),
        "result_sha256": whole["binding"]["result_sha256"]}
    summary["verify_problems"] = problems
    summary["needs_independent_reanalysis"] = {"claims": sum(len(v) for v in reanalysis.values()), "by_update": reanalysis,
                                               "reason": "hand-edited (r6/r7 limited edits and D-001 fixes); not output of an Agent run"}
    summary["triage"] = {"rule": "adp.reanalysis_triage", "deterministic_sufficient": sum(len(t["deterministic"]) for t in triage.values()),
                         "needs_independent": sum(len(t["independent"]) for t in triage.values()), "by_update": triage}
    summary["counts"] = {"written": len(summary["revisions"]), "blocked": len(summary["blocked"]),
                         "blocking_check_instances": sum(len(r["blocking_checks"]) for r in summary["blocked"])}
    out.mkdir(parents=True, exist_ok=True)
    (out / "revision-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
