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
import glob
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import recovery_r7_review_build as RR  # noqa: E402
from adp import registry as R  # noqa: E402
from adp import revision_contract as RC  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-revision-candidates"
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
    files = glob.glob(str(ROOT / "data" / "updates" / uid / "*" / "data.json"))
    if len(files) != 1:
        raise SystemExit("%s: expected exactly one approved record, found %d" % (uid, len(files)))
    return json.loads(Path(files[0]).read_text(encoding="utf-8"))


def edited_of(rec):
    rec = copy.deepcopy(rec)
    uid = rec["update_id"]
    for c in rec["claims"]:
        fix = FIXES.get((uid, c["claim_id"]))
        if fix:
            c.update(copy.deepcopy(fix))
    return rec


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    out = Path(ap.parse_args(argv).out)
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    reg = R.Registry.load()
    summary = {"schema": "adp-revision-summary/1", "generated_for": "D-001", "revisions": [], "blocked": []}
    for rec in RR.load_overlaid():
        if rec.get("schema_version") != "adp-update-record/v2":
            continue
        uid = rec["update_id"]
        rationale = {"D-001": BASE_RATIONALE + "".join(" %s: %s" % (k[1], v) for k, v in FIX_RATIONALE.items() if k[0] == uid)}
        res = RC.generate_revision(parent_of(uid), edited_of(rec), ["D-001"], rationale, reg, NOW)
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
    problems, reanalysis = {}, {}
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
    whole = RC.run_gate_on(written, reg, NOW) if written else None
    summary["batch_gate"] = None if whole is None else {
        "verdict": whole["verdict"], "block_checks": sorted({(c["id"], c["update_id"]) for c in whole["checks"] if c["result"] == "FAILED" and c["severity"] == "BLOCK"}),
        "result_sha256": whole["binding"]["result_sha256"]}
    summary["verify_problems"] = problems
    summary["needs_independent_reanalysis"] = {"claims": sum(len(v) for v in reanalysis.values()), "by_update": reanalysis,
                                               "reason": "hand-edited (r6/r7 limited edits and D-001 fixes); not output of an Agent run"}
    summary["counts"] = {"written": len(summary["revisions"]), "blocked": len(summary["blocked"]),
                         "blocking_check_instances": sum(len(r["blocking_checks"]) for r in summary["blocked"])}
    out.mkdir(parents=True, exist_ok=True)
    (out / "revision-summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
