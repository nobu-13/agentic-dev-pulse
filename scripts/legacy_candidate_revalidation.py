#!/usr/bin/env python3
"""Revalidates the stored legacy candidates under the CURRENT contract and writes the result as NEW artifacts.

Reads (never writes): the candidate sets listed in adp.legacy_verification.SET_DIRS, the approved records under data/, the closed registry
src/adp/legacy_verification_registry.json. Writes only into --out (default docs/ops/phase-1.1-legacy-revalidation), which must be empty:

  legacy-verification.json      generation-time verification of every registered artifact (registry match, historical pin, revision re-verified
                                against the legacy generation). The verification generation is recorded next to the stamped generation.
  current-contract-gate.json    the Candidate Gate of today over every candidate as stored (BLOCK causes, none excepted) and over an in-memory
                                copy that carries the CURRENT stamp (measurement only), plus the effect of that stamp on Record Hash, Review
                                Digest, Content SHA-256 and Revision Hash.
  candidate-migration-matrix.json  classification of every candidate.

No candidate is rewritten or restamped and no article is regenerated.
Usage: python3 scripts/legacy_candidate_revalidation.py [--out DIR]
"""
import argparse
import copy
import glob
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
from adp import generator_contracts as GC  # noqa: E402
from adp import legacy_verification as LV  # noqa: E402
from adp import registry as R  # noqa: E402
from adp.util import canonical_json, sha256_text  # noqa: E402

DEFAULT_OUT = ROOT / "docs" / "ops" / "phase-1.1-legacy-revalidation"
CLASSES = ("APPROVED_RECORD", "IMMUTABLE_HISTORICAL_EVIDENCE", "LEGACY_CANDIDATE_REUSABLE", "REVALIDATION_REQUIRED", "MIGRATION_REQUIRED",
           "REGENERATION_REQUIRED", "SUPERSEDED")
# later set supersedes an earlier one for the same update_id
ORDER = ["crew-candidates", "revision-candidates", "closure-r1", "closure-r2"]


def parent_of(uid):
    files = glob.glob(str(ROOT / "data" / "updates" / uid / "*" / "data.json"))
    if len(files) != 1:
        raise SystemExit("%s: expected exactly one approved record, found %d" % (uid, len(files)))
    return json.loads(Path(files[0]).read_text(encoding="utf-8"))


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, text=True, check=True).stdout.strip()


def write(out, name, doc):
    (out / name).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    out = Path(ap.parse_args(argv).out)
    if out.exists() and any(out.iterdir()):
        print("refusing: %s is not empty (append-only)" % out, file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    reg = R.Registry.load()
    entries = LV.load_registry()
    cur = GC.current_prompt_contract()
    cur_stamp = GC.prompt_contract_stamp(cur)
    sets = {sid: LV.load_set(sid) for sid in LV.SETS}
    later = {}  # update_id -> sets that hold a later revision
    for sid in ORDER:
        for uid, _, _, _ in sets[sid]:
            later.setdefault(uid, []).append(sid)

    verification, gate_rows, matrix = [], [], []
    for sid in LV.SETS:
        for uid, path, cand, doc in sets[sid]:
            meta = sid == LV.METADATA_ONLY_SET
            binding = LV.binding_of(cand, doc, sid)
            row = {"set": sid, "update_id": uid, "path": path, "stamped_generation": binding["generation_id"], "binding": binding}
            try:
                entry = LV.lookup(binding, entries)
                row["registered"] = True
                if meta:
                    parent = parent_of(uid)
                    row["verification_generation"] = LV.NOT_APPLICABLE
                    row["problems"] = [] if cand.get("parent_content_sha256") == parent.get("content_sha256") and cand.get("analysis_state") == "NOT_ANALYZED" \
                        else ["METADATA_ONLY_PARENT_OR_STATE_MISMATCH"]
                else:
                    row["verification_generation"] = entry["generation_id"]
                    row["historical_pin"] = {k: v for k, v in GC.verify_historical_generation(entry["generation_id"]).items() if k != "files"}
                    row["problems"] = LV.verify_legacy_revision(cand, doc, parent_of(uid), sid, entries)
            except (LV.LegacyError, GC.ContractError) as e:
                row.update(registered=False, verification_generation=None, problems=[str(e)[:200]])
            verification.append(row)

            g = {"set": sid, "update_id": uid}
            if meta:
                g.update(applies=False, note="no analysis stamp and no AI analysis; the prompt contract does not apply (analysis_state NOT_ANALYZED)")
            else:
                as_stored = LV.current_gate_causes([(uid, cand)], reg)[uid]
                eff, moved = LV.stamp_migration_effect(cand, doc)
                restamped = LV.current_gate_causes([(uid, moved)], reg)[uid]
                g.update(applies=True, as_stored=as_stored, with_current_stamp_in_memory=restamped, stamp_effect=eff,
                         stored_stamp_generation=binding["generation_id"], current_generation=cur["generation"])
            gate_rows.append(g)

            # classification
            sup = [s for s in later.get(uid, []) if ORDER.index(s) > ORDER.index(sid)] if sid in ORDER else []
            if meta:
                cls, why = "LEGACY_CANDIDATE_REUSABLE", "Metadata-only: not analyzed, no stamp, unaffected by the prompt contract; verified against its approved parent"
            elif sup:
                cls, why = "SUPERSEDED", "a later revision exists in %s" % ", ".join(sup)
            else:
                other = [c for c in g["with_current_stamp_in_memory"]["block_checks"]]
                changed = g["stamp_effect"]["changed"]
                if other:
                    cls, why = "REGENERATION_REQUIRED", "BLOCK under the current contract even with the current stamp: %s" % ", ".join(c["id"] for c in other)
                elif "content_sha256" in changed:
                    cls, why = "MIGRATION_REQUIRED", "the stamp changes the Content SHA-256 (published identity)"
                else:
                    cls, why = "REVALIDATION_REQUIRED", ("clean under the current contract once restamped (Review Digest and Record Hash change, Content SHA-256 "
                                                         "does not); needs a new current-generation artifact and a new human review")
            matrix.append({"set": sid, "update_id": uid, "class": cls, "reason": why, "verified_registered": row["registered"] and not row["problems"],
                           "current_gate_verdict_as_stored": None if meta else g["as_stored"]["verdict"],
                           "current_gate_block_causes_as_stored": [] if meta else [c["id"] for c in g["as_stored"]["block_checks"]],
                           "evidence_dir_sha256": None if meta else LV.evidence_dir_hash(sid, uid)})

    approved = sorted(glob.glob(str(ROOT / "data" / "updates" / "*" / "*" / "data.json")))
    aggregate = [
        {"class": "APPROVED_RECORD", "count": len(approved), "scope": "data/updates/*/*/data.json", "tree": _git("rev-parse", "HEAD:data"),
         "note": "approved under publication-contract/1; not touched; not candidates"},
        {"class": "IMMUTABLE_HISTORICAL_EVIDENCE", "scope": "docs/evidence/phase-0, docs/evidence/phase-1, the evidence files kept next to the crew candidates",
         "trees": {p: _git("rev-parse", "HEAD:" + p) for p in ("docs/evidence/phase-0", "docs/evidence/phase-1")},
         "note": "Phase 0/1 evidence and registered evidence are frozen; the old stamps inside them name their generation and are never rewritten"},
    ]
    verified = sum(1 for r in verification if r["registered"] and not r["problems"])
    counts = {c: sum(1 for m in matrix if m["class"] == c) for c in CLASSES}
    write(out, "legacy-verification.json", {
        "schema": "adp-legacy-verification-result/1", "registry": "src/adp/legacy_verification_registry.json", "entries": len(entries),
        "verified": verified, "not_verified": len(verification) - verified,
        "isolation": "verification only; it creates no current-generation stamp and is not used by prepare, new generation, analyze-ingest, scheduled run, run-targets-verify or delivery",
        "rows": verification})
    write(out, "current-contract-gate.json", {
        "schema": "adp-legacy-current-contract-gate/1", "current_generation": cur["generation"], "current_stamp": cur_stamp,
        "rule": "BLOCKs are explained by cause and never excepted. with_current_stamp_in_memory is a measurement on a copy; nothing is restamped on disk.",
        "rows": gate_rows})
    write(out, "candidate-migration-matrix.json", {
        "schema": "adp-candidate-migration-matrix/1", "classes": list(CLASSES), "counts": counts, "total_candidates": len(matrix),
        "aggregate_rows": aggregate, "rows": matrix})
    print(json.dumps({"verified": verified, "total": len(verification), "counts": counts}, sort_keys=True))
    return 0 if verified == len(verification) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
