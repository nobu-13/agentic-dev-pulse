#!/usr/bin/env python3
"""Writes the canonical candidate registry, the lineage correction, and the current-contract revalidation of the canonical line as NEW artifacts.

Reads (never writes): the candidate sets, data/ (approved records), src/adp/legacy_verification_registry.json, the earlier legacy revalidation
(docs/ops/phase-1.1-legacy-revalidation, kept as it is), docs/ops/phase-1.1-final-defect-closure/baseline.json.
Writes only into --out (default docs/ops/phase-1.1-final-defect-closure); it refuses to overwrite an existing output (append-only).
No candidate is rewritten or restamped, no article is regenerated, nothing is registered into official data.
Usage: python3 scripts/canonical_candidate_lineage.py [--out DIR]
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import candidate_lineage as CL  # noqa: E402
from adp import generator_contracts as GC  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import registry as R  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-final-defect-closure"
OLD_MATRIX = "docs/ops/phase-1.1-legacy-revalidation/candidate-migration-matrix.json"
OLD_SCRIPT = "scripts/legacy_candidate_revalidation.py"
OUTPUTS = ("canonical-candidate-registry.json", "canonical-candidate-registry.md", "candidate-lineage-correction.md", "candidate-revalidation-report.md",
           "revalidation/canonical-revalidation.json", "revalidation/publication-gate-probe.json")


def _sha(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def _dump(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def _table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(" --- " for _ in head) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


def crew_baseline(m):
    idx = m["crew_index"]
    fs = m["crew_findings"]
    sev = {}
    for f in fs:
        sev.setdefault(f["severity"], {}).setdefault(f["crew_status"], 0)
        sev[f["severity"]][f["crew_status"]] += 1
    regressed = sorted(f["finding_id"] for f in m["prior_findings"] if f["status"] == "CANDIDATE_FIXED"
                       and not any(c["finding_id"] == f["finding_id"] and c["crew_status"] in CL.FIXED_STATUSES for c in fs))
    ups = idx["updates"]
    return {"source": "docs/ops/phase-1.1-crew-candidates/index.json and finding-status.crew.json", "open_review_fails": idx.get("open_review_fails"),
            "review_fail_count_total": sum(u.get("review_fail_count", 0) for u in ups.values()),
            "independent_verification": {s: sum(1 for u in ups.values() if u.get("independent_verification") == s)
                                         for s in sorted({u.get("independent_verification") for u in ups.values()}, key=str)},
            "findings_by_severity_and_crew_status": sev, "prior_candidate_fixed_findings_not_fixed_in_crew": regressed}


def old_to_new(m, doc):
    old = json.loads((ROOT / OLD_MATRIX).read_text(encoding="utf-8"))
    new = {(c["set"], e["update_id"]): c["state"] for e in doc["updates"] for c in e["candidates"]}
    rows = []
    for r in old["rows"]:
        n = new.get((r["set"], r["update_id"]))
        rows.append({"update_id": r["update_id"], "set": r["set"], "old_class": r["class"], "old_reason": r["reason"], "new_state": n,
                     "old_judgment_wrong": (r["class"] == "SUPERSEDED" and n == CL.CANONICAL) or (r["class"] == "SUPERSEDED" and r["set"] == CL.CREW)
                     or (r["class"] == "REVALIDATION_REQUIRED" and n == CL.HISTORICAL)})
    return old, rows


def registry_md(doc, extra):
    L = ["# Canonical candidate registry (Phase 1.1 final defect closure, C3)", "",
         "Source of truth: `canonical-candidate-registry.json` (written by `scripts/canonical_candidate_lineage.py`, measured from the repository files; the",
         "directory name and the modification time decide nothing). Every candidate stays `REVIEW_REQUIRED` and `CANDIDATE_UNAPPROVED`. Nothing is registered into official data.", "",
         "## Rule", "", doc["rule"] + ".", "", "Human decision: " + doc["human_decision"] + ".", "",
         "## Lineage found in the repository", "",
         "The Crew candidate records name the earlier revision-candidates artifact as `content_revision.previous_candidate` (artifact SHA-256 and Revision Hash,",
         "both verified for 27 of 27). The closure candidates name the Crew candidate (or closure r1) as their base in their closure summary, and each declared",
         "delta equals the measured claim level difference. So the line is: approved parent, revision-candidates, Crew candidate, closure r1, closure r2.", "",
         "## Counts", ""] + _table(("State", "Candidates"), [(k, v) for k, v in doc["counts"].items()]) + ["",
         "Canonical candidate by set: " + ", ".join("%s %d" % (k, v) for k, v in sorted(extra["canonical_by_set"].items())) + ".", "",
         "## Per update", ""]
    rows = []
    for e in doc["updates"]:
        c = next((x for x in e["candidates"] if x["set"] == e["canonical_set"]), None)
        rows.append((e["update_id"], e["canonical_set"] or CL.CONFLICT, " > ".join(e.get("lineage") or [e["canonical_set"]]) if c else "-",
                     c["record_hash"][:12] if c else "-", (c["revision_hash"] or "-")[:12] if c else "-", c["generation_id"] if c else "-",
                     c["independent_verification"] if c else "-", e["conflict"] or ""))
    L += _table(("update_id", "canonical set", "lineage", "Record Hash", "Revision Hash", "stamped generation", "independent verification", "conflict"), rows)
    L += ["", "Full hashes (Record Hash, Review Digest, Content Hash, Evidence Hash, Revision Hash, parent hashes, source_commit) are in the JSON.", "",
          "## Crew baseline carried", ""]
    cb = extra["crew_baseline"]
    L += ["- open review FAILs in the Crew candidates: %s; review FAIL count total: %s." % (cb["open_review_fails"], cb["review_fail_count_total"]),
          "- Crew independent verification by update: %s." % json.dumps(cb["independent_verification"], sort_keys=True),
          "- findings that were CANDIDATE_FIXED before the Crew run and are not fixed in the Crew status: %s." % (cb["prior_candidate_fixed_findings_not_fixed_in_crew"] or "none"),
          "- closure candidates (10 canonical heads) are limited hand edits of Crew output. Their independent verification state is NONE; the changed claims need a new review.",
          "  Crew VERIFIED state is not copied onto them. VERIFIED on a Crew candidate means a crew-internal agent review (`independent_verification.by` names AGENT reviewers),",
          "  not a human review and not a separate party.", "",
          "## Phase 1 fix labels", "",
          "The Crew regeneration does not list the Phase 1 integrated finding ids (INT-*, TAG-ONLY-EVIDENCE, WP4-QUOTE-NOT-VERBATIM) that the approved record already carries in",
          "`content_revision.finding_ids`. This tool compares labels, not text. For %d updates the label list of the canonical candidate lacks the approved record's ids." % extra["unlabelled_updates"],
          "Whether the Phase 1 fixes survive in the Crew text was judged by the Crew review (open_review_fails empty). It is listed per update in the JSON (`phase1_fix_labels`) as a",
          "human review item. It is not claimed as verified here.", "",
          "## Metadata-only (7)", "",
          "Candidates use the existing schema `adp-closure-metadata-only-candidate/1`, kept apart from technical analysis (`analysis_state` NOT_ANALYZED, no claims, no stamp, no Review Digest).",
          "Each is bound to its approved Metadata-only record by `parent_content_sha256`; the approved records (schema `adp-metadata-only-record/v1`) are unchanged. Every candidate carries NA-013 and a",
          "pinned `follow_up_changelog`. NA-013 stays FIXED_IN_CANDIDATE, unverified (docs/ops/phase-1.1-ops-integration/hd-items-and-remaining-findings.md says \"five\" candidates;",
          "seven exist and all seven carry it; that older document is not edited). New revisions stay REVIEW_REQUIRED.", ""]
    return "\n".join(L)


def correction_md(doc, old, mapping, extra):
    wrong_crew = [r for r in mapping if r["set"] == CL.CREW and r["old_class"] == "SUPERSEDED"]
    wrong_rev = [r for r in mapping if r["set"] == CL.REV and r["old_class"] == "REVALIDATION_REQUIRED"]
    wrong_sup = [r for r in mapping if r["set"] == CL.REV and r["old_class"] == "SUPERSEDED"]
    ex = next(e for e in doc["updates"] if e["update_id"] == "aidlc-release-v1.0.0")
    cs = {c["set"]: c for c in ex["candidates"]}
    L = ["# Candidate lineage correction (C3)", "",
         "This note ADDS correction evidence. The earlier record `%s` (SHA-256 `%s`) and the script `%s` (SHA-256 `%s`) are not edited. They stay as written; this note and" %
         (OLD_MATRIX, _sha(OLD_MATRIX), OLD_SCRIPT, _sha(OLD_SCRIPT)),
         "`canonical-candidate-registry.json` supersede their judgment.", "",
         "## The wrong judgment", "",
         "The earlier legacy revalidation classified all %d Crew candidates as SUPERSEDED with the reason \"a later revision exists in revision-candidates\"." % len(wrong_crew),
         "It classified %d revision-candidates as REVALIDATION_REQUIRED (the line to carry forward) and kept %d revision-candidates as SUPERSEDED because a closure set exists." % (len(wrong_rev), len(wrong_sup)), "",
         "## Why it happened", "",
         "`%s` holds a constant `ORDER = [\"crew-candidates\", \"revision-candidates\", \"closure-r1\", \"closure-r2\"]` and treats a later position as a later revision. That" % OLD_SCRIPT,
         "position is an assumption. The repository says the opposite for the first two: every Crew candidate record names the revision-candidates artifact as",
         "`content_revision.previous_candidate`, so revision-candidates is the PARENT of the Crew candidate. The script never read that field. It also treated the closure sets as replacing the",
         "Crew candidates, although each closure summary declares the Crew candidate (or closure r1) as its base and a limited delta. A child that declares its base is a descendant, not a rival line.", "",
         "## Correct parent and child (one update as the example: aidlc-release-v1.0.0)", ""]
    L += _table(("candidate", "state", "Record Hash", "Revision Hash", "parent record hash", "generation", "independent verification"),
                [(s, cs[s]["state"], cs[s]["record_hash"], cs[s]["revision_hash"], cs[s]["parent_record_hash"], cs[s]["generation_id"], cs[s]["independent_verification"]) for s in ex["lineage"]])
    L += ["", "All candidates of an update name the same approved parent record (Parent Record Hash %s, Parent Review Digest %s). The chain between candidates is carried by" %
          (ex["approved_parent"]["record_hash"], ex["approved_parent"]["review_digest"]),
          "`previous_candidate` (revision-candidates to Crew) and by the closure summaries (Crew to r1 to r2). Every other update is in the JSON.", "",
          "## Corrected line", "",
          "- %d Crew candidates are the base of the lineage (human decision) and stay on it. 17 of them have no closure edit and are the canonical candidate; 10 are HISTORICAL_REVISION ancestors of a closure head."
          % len(wrong_crew),
          "- closure r1 canonical: %d (v2.11.4, tag-v2.1.4); r2 canonical: %d; closure r1 for v1.0.0 and v2.11.1 are HISTORICAL_REVISION ancestors of r2 (r2 declares them as base and keeps their edits)."
          % (extra["canonical_by_set"].get(CL.R1, 0), extra["canonical_by_set"].get(CL.R2, 0)),
          "- the %d revision-candidates are HISTORICAL_REVISION ancestors (the pre-Crew line). No candidate is SUPERSEDED: every candidate of an update is on one line." % len(extra["rev_set"]),
          "- the fixes of every ancestor are checked per claim (an ancestor change that the head lacks is a LOST_FIXED_FINDING); the registry has no such case at label and claim level. This is not a text-level proof that the Phase 1 fixes survive in the updates whose canonical candidate lacks the Phase 1 fix labels (see the section on Phase 1 fix labels).", "",
          "## Old to new correspondence", "",
          "Counts of the earlier class against the new state (one row per candidate is in `canonical-candidate-registry.json` under `correction.old_to_new`):", ""]
    cnt = {}
    for r in mapping:
        cnt[(r["set"], r["old_class"], r["new_state"])] = cnt.get((r["set"], r["old_class"], r["new_state"]), 0) + 1
    L += _table(("set", "old class", "new state", "candidates"), [(k[0], k[1], k[2], v) for k, v in sorted(cnt.items())])
    L += ["", "Old judgments that were wrong: %d Crew SUPERSEDED rows (all of them), and the %d revision-candidates REVALIDATION_REQUIRED rows (they pointed the revalidation at the older line)." %
          (len(wrong_crew), len(wrong_rev)),
          "The measurements in the old files (Record Hash, Revision Hash, stamp effect) are correct for the artifacts they name; only the selection was wrong.", "",
          "## Hash lines that matter", "",
          "No candidate file was changed, so no Record Hash, Review Digest, Content Hash or Revision Hash changed. The registry compares them with the legacy registry (`src/adp/legacy_verification_registry.json`)",
          "and the file hashes of `baseline.json`. Under a current stamp the Record Hash, Review Digest and Revision Hash would change and the Content Hash would not (see `candidate-revalidation-report.md`).", "",
          "## Recurrence prevention", "",
          "- `src/adp/candidate_lineage.py` decides the line from record bindings (`previous_candidate`, declared base, measured delta, Parent Record Hash), never from a list order.",
          "- `tests/adp/test_adp_candidate_lineage.py` rejects: a stale candidate chosen as latest, a parent hash mismatch, a Revision Hash mismatch, a lost fixed finding, duplicate canonical candidates, a",
          "  wrong SUPERSEDED (including the Crew case above), a forged generation, overwritten past evidence and a reused old approval.",
          "- the registry is checked against the repository by that test, so a later edit of a candidate or of the registry fails.", "",
          "No candidate is CONFLICT_UNRESOLVED: %d of %d updates have exactly one canonical candidate (the line is determined). Whether the Phase 1 fixes survive is not verified for the updates without the Phase 1 fix labels." % (sum(1 for e in doc["updates"] if not e["conflict"]), len(doc["updates"])), ""]
    return "\n".join(L)


def probe_publication_gate(m, doc):
    with tempfile.TemporaryDirectory(dir=str(ROOT.parent)) as td:
        site = Path(td) / "site-data"
        (site / "updates").mkdir(parents=True)
        items = []
        for e in doc["updates"]:
            if e["canonical_set"] in (None, CL.META):
                continue
            cand, _ = m["objects"][(e["canonical_set"], e["update_id"])]
            (site / "updates" / (e["update_id"] + ".json")).write_text(json.dumps({"record": cand, "labels": {"preview_not_published": True}}), encoding="utf-8")
            items.append({"update_id": e["update_id"], "review_status": "REVIEW_REQUIRED", "data_origin": "REAL"})
        (site / "index.json").write_text(json.dumps({"schema_version": "adp-site-data/v1", "published": False, "preview_not_published": True,
                                                     "data_origin": "REAL", "items": items}), encoding="utf-8")
        errs = PC.check_published(td, R.Registry.load(), allow_any_dir=True)
    codes = sorted({c for c, _ in errs})
    return {"schema": "adp-publication-gate-probe/1", "items": len(items), "refused": bool(errs), "error_codes": codes,
            "rule": "the canonical candidates, offered to the Publication Gate as a site tree, are refused: not published, review status REVIEW_REQUIRED, no human review"}


def revalidation_md(rows, probe):
    tech = [r for r in rows if r["set"] != CL.META]
    L = ["# Current contract revalidation of the canonical line (C4)", "",
         "New artifacts: `revalidation/canonical-revalidation.json`, `revalidation/publication-gate-probe.json`. The earlier output in `docs/ops/phase-1.1-legacy-revalidation` is unchanged.",
         "Current generation: `%s`. No stored candidate was restamped: the original generation stays `prompt-contract-v3-s` in each file." % tech[0]["current_generation"], "",
         "## What was measured", "",
         "- original generation: the stamp inside the stored candidate; verification generation: the generation the closed legacy registry binds the artifact to (verified against its pinned commit and Blob SHAs).",
         "- generation-time verification problems: %d of %d canonical technical candidates have a problem (0 expected)." % (sum(1 for r in tech if r["generation_time_problems"]), len(tech)),
         "- current Candidate Gate on the candidate as stored: %s. The only BLOCK cause is `candidate.prompt_contract` (the stored generation is not the current one); it is explained, never excepted." %
         ", ".join("%s %d" % (v, sum(1 for r in tech if r["current_gate_as_stored"]["verdict"] == v)) for v in sorted({r["current_gate_as_stored"]["verdict"] for r in tech})),
         "- current Candidate Gate on an in-memory copy with the current stamp (measurement only): %s." %
         ", ".join("%s %d" % (v, sum(1 for r in tech if r["current_gate_with_current_stamp_in_memory"]["verdict"] == v)) for v in sorted({r["current_gate_with_current_stamp_in_memory"]["verdict"] for r in tech})),
         "- hash effect of a migration to the current stamp: Record Hash, Review Digest and Revision Hash change for all %d; the Content Hash changes for %d. The stamp is the only change, so no other hash churn is introduced." %
         (len(tech), sum(1 for r in tech if "content_sha256" in r["stamp_effect"]["changed"])),
         "- independent verification state and approval state are copied from the stored artifacts: %s; approval state CANDIDATE_UNAPPROVED, review status REVIEW_REQUIRED for all." %
         json.dumps({s: sum(1 for r in tech if r["independent_verification"] == s) for s in sorted({str(r["independent_verification"]) for r in tech})}, sort_keys=True), "",
         "## Result", "",
         "All %d canonical technical candidates are `REVALIDATION_REQUIRED`: clean under the current contract once restamped, which needs a new current-generation artifact and a new human review. This task does not create it." % len(tech),
         "The 7 Metadata-only candidates carry no analysis stamp, so the prompt contract does not apply (`NOT_APPLICABLE`).", "",
         "## Publication Gate", "",
         "The %d canonical technical candidates were offered to the Publication Gate as a site tree. Refused: %s. Error codes: %s." % (probe["items"], probe["refused"], ", ".join(probe["error_codes"])), "",
         "## Per update", ""]
    L += _table(("update_id", "set", "original generation", "verification generation", "gate as stored", "gate with current stamp (memory)", "state", "independent verification"),
                [(r["update_id"], r["set"], r["original_generation"], r["verification_generation"],
                  r.get("current_gate_as_stored", {}).get("verdict", "-"), r.get("current_gate_with_current_stamp_in_memory", {}).get("verdict", "-"),
                  r["current_contract_state"], r["independent_verification"]) for r in rows])
    return "\n".join(L + [""])


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    out = Path(ap.parse_args(argv).out)
    existing = [o for o in OUTPUTS if (out / o).exists()]
    if existing:
        print("refusing: %s exist (append-only)" % ", ".join(existing), file=sys.stderr)
        return 2
    m = CL.measure()
    doc = CL.build(m)
    problems = CL.check(doc, m, CL.baseline_file_hashes(json.loads((out / "baseline.json").read_text(encoding="utf-8"))))
    if problems:
        print(json.dumps(problems, indent=1), file=sys.stderr)
        return 1
    rows = CL.revalidate(m, doc, R.Registry.load())
    by_uid = {r["update_id"]: r for r in rows}
    for e in doc["updates"]:
        e["current_contract_state"] = by_uid[e["update_id"]].get("current_contract_state")
    old, mapping = old_to_new(m, doc)
    extra = {"canonical_by_set": {}, "crew_baseline": crew_baseline(m), "rev_set": [e["update_id"] for e in doc["updates"] if CL.REV in {c["set"] for c in e["candidates"]}],
             "unlabelled_updates": sum(1 for e in doc["updates"] if e.get("phase1_fix_labels", {}).get("not_labelled_in_canonical"))}
    for e in doc["updates"]:
        extra["canonical_by_set"][e["canonical_set"]] = extra["canonical_by_set"].get(e["canonical_set"], 0) + 1
    doc["measured_from"] = {"baseline": "docs/ops/phase-1.1-final-defect-closure/baseline.json", "legacy_registry": "src/adp/legacy_verification_registry.json",
                            "legacy_registry_sha256": _sha("src/adp/legacy_verification_registry.json"), "approved_updates": len(m["approved"]),
                            "current_generation": GC.current_prompt_contract()["generation"]}
    doc["crew_baseline"] = extra["crew_baseline"]
    doc["correction"] = {"old_record": OLD_MATRIX, "old_record_sha256": _sha(OLD_MATRIX), "old_script": OLD_SCRIPT, "old_script_sha256": _sha(OLD_SCRIPT),
                         "note": "the old record is kept unchanged; see candidate-lineage-correction.md", "old_to_new": mapping}
    probe = probe_publication_gate(m, doc)
    reval = {"schema": "adp-canonical-revalidation/1", "current_generation": doc["measured_from"]["current_generation"],
             "rule": "measurement only: no stored candidate is restamped, the original generation is never rewritten, all candidates stay REVIEW_REQUIRED, nothing is registered",
             "rows": rows}
    _dump(out / "canonical-candidate-registry.json", doc)
    _dump(out / "revalidation" / "canonical-revalidation.json", reval)
    _dump(out / "revalidation" / "publication-gate-probe.json", probe)
    (out / "canonical-candidate-registry.md").write_text(registry_md(doc, extra), encoding="utf-8")
    (out / "candidate-lineage-correction.md").write_text(correction_md(doc, old, mapping, extra), encoding="utf-8")
    (out / "candidate-revalidation-report.md").write_text(revalidation_md(rows, probe), encoding="utf-8")
    print(json.dumps({"counts": doc["counts"], "canonical_by_set": extra["canonical_by_set"], "probe": probe["error_codes"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
