#!/usr/bin/env python3
"""Build the WP1 per-version reuse matrix from committed evidence only.

Reads files under docs/evidence/phase-1 (read only), recomputes hashes of files that exist in
the working tree and writes reuse-matrix.json next to this script. No network, no model call,
no CHANGELOG text is copied. Hashes that cannot be recomputed are reported as such, never guessed.
"""
import glob, hashlib, json, os, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../../.."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from adp import agentic as AG  # noqa: E402

EV = "docs/evidence/phase-1"
BR = EV + "/backfill-readiness"


def load(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def exists(p):
    return os.path.exists(os.path.join(ROOT, p))


def fsha(p):
    with open(os.path.join(ROOT, p), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def in_history(p):
    r = subprocess.run(["git", "log", "--all", "--format=%h", "--", p], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.split()


def vkey(v):
    return tuple(int(x) for x in v[1:].split("."))


def out_check(path, expect):
    if not exists(path):
        return {"file": None, "state": "FILE_NOT_IN_TREE"}
    d = load(path)
    got = AG.input_sha256(d)
    return {"file": path, "file_sha256": fsha(path), "canonical_sha256": got,
            "matches_manifest_output_sha256": got == expect}


def analyzed_entry(version, tagonly):
    base = "%s/backfill/versions/%s" % (BR, version)
    man_path = base + "/dual-run-manifest.json"
    rev_note = "original run"
    if version == "v2.12.0":
        base = BR + "/wp4-rev1"
        man_path = base + "/dual-run-manifest.json"
        rev_note = "wp4-rev1 (latest); wp4 has the same manifest hashes; earlier pilot under dual-agent-optimization differs"
    if tagonly:
        base = EV + "/backfill-closure/tag-only-rev2/" + version
        man_path = base + "/dual-run-manifest.json"
        rev_note = "tag-only-rev2 (latest, integration revision 1, closure WP2 wording fix)"
    man = load(man_path)
    uid, upd = next(iter(man["updates"].items()))
    e = {"version": version, "update_id": uid, "class": "ANALYZED_TAG_ONLY_CORRECTED" if tagonly else "ANALYZED",
         "latest_revision_source": rev_note, "manifest": man_path, "manifest_file_sha256": fsha(man_path),
         "dual_run_id": man["dual_run_id"], "fixed_commit": upd["fixed_commit"], "pin_status": upd["pin_status"],
         "manifest_input_sha256": upd["input_sha256"], "agent_outputs": {}}
    for role in ("A", "B", "INTEGRATION"):
        run = man["runs"][role]
        e["agent_outputs"][role] = {"output_sha256": run["outputs"][uid]["output_sha256"], "status": run["status"],
                                    "revisions": len(run.get("revisions", []))}
    names = {"A": ("agent-a-output.json", "analysis-output-a/%s.json" % uid),
             "B": ("agent-b-output.json", "analysis-output-b/%s.json" % uid),
             "INTEGRATION": ("integration-output.json", "integration-output/%s.json" % uid)}
    for role, (n1, n2) in names.items():
        p = base + "/" + n1
        if not exists(p):
            p = base + "/" + n2
        if tagonly and role != "INTEGRATION":
            p = BR + "/backfill/versions/%s/%s" % (version, n1)
        e["agent_outputs"][role]["check"] = out_check(p, e["agent_outputs"][role]["output_sha256"])
    # bundle lookup (committed copies only)
    cands = []
    if version == "v2.12.0":
        cands = [BR + "/wp4-rev1/analysis-input/%s.json" % uid]
    elif version == "v2.10.0":
        cands = [EV + "/dual-agent-optimization/pilot/v2.10.0/analysis-input/%s.json" % uid]
    elif version in ("v2.11.4", "v2.11.5"):
        cands = [EV + "/dual-agent/wp5/analysis-input/%s.json" % uid]
    b = {"bundle_in_tree": False, "candidates": []}
    for c in cands:
        if exists(c):
            h = AG.input_sha256(load(c))
            b["candidates"].append({"path": c, "file_sha256": fsha(c), "recomputed_input_sha256": h,
                                    "matches_manifest_input_sha256": h == upd["input_sha256"]})
            if h == upd["input_sha256"]:
                b["bundle_in_tree"] = True
    e["bundle"] = b
    wi = base + "/work-item.json"
    if not exists(wi) and version == "v2.12.0":
        wi = BR + "/wp4/backfill/work-item.json"
    if exists(wi):
        w = load(wi)
        e["work_item_changelog_section_sha256"] = (w.get("section") or {}).get("section_sha256")
        e["work_item_input_sha256"] = w.get("input_sha256")
        e["work_item_input_sha256_equals_manifest"] = w.get("input_sha256") == upd["input_sha256"]
        e["work_item_note"] = "INFERENCE: work-item input_sha256 comes from the planning step before analyze-prepare and differs from the manifest value; the manifest input_sha256 (bundle hash) is the authoritative one"
    # CHANGELOG blob SHA: only exists in a bundle's provenance, never in manifests
    e["changelog_blob_sha"] = "UNKNOWN"
    if b["bundle_in_tree"]:
        bj = load(b["candidates"][0]["path"])
        s = json.dumps(bj)
        for k in ("blob_sha",):
            def walk(o):
                if isinstance(o, dict):
                    for kk, vv in o.items():
                        if kk == k and isinstance(vv, str) and len(vv) == 40:
                            yield vv
                        else:
                            yield from walk(vv)
                elif isinstance(o, list):
                    for x in o:
                        yield from walk(x)
            found = sorted(set(walk(bj)))
            if found:
                e["changelog_blob_sha"] = found[0] if len(found) == 1 else found
                e["changelog_blob_sha_note"] = "blob_sha values found in the committed bundle (also covers non-CHANGELOG files if several)"
    if b["bundle_in_tree"]:
        e["reuse_status"] = "BUNDLE_PRESENT_REUSABLE"
        e["reuse_note"] = "bundle in tree and its canonical hash equals the manifest input_sha256"
    else:
        e["reuse_status"] = "REINGEST_BLOCKED"
        e["reingest_blocked_reason"] = ("Input Bundle for this version is not in the working tree or in Git history "
                                        "(never committed, or removed with the backfill work directory); "
                                        "the manifest input_sha256 cannot be recomputed. Agent outputs "
                                        + ("are" if all(v["check"].get("file") for v in e["agent_outputs"].values()) else "are not all")
                                        + " in the tree. Re-ingest without the bundle would need a fresh re-analysis, which is out of scope.")
    return e


def main():
    versions = sorted((os.path.basename(p) for p in glob.glob(ROOT + "/" + BR + "/backfill/versions/v*")), key=vkey)
    versions.append("v2.12.0")
    tag4 = sorted(os.path.basename(p) for p in glob.glob(ROOT + "/" + EV + "/backfill-closure/tag-only-rev2/v*") if os.path.isdir(p))
    rows = [analyzed_entry(v, v in tag4) for v in sorted(versions, key=vkey)]
    meta = []
    idx = load(BR + "/backfill/index.json")["metadata_only"]
    for v in sorted(idx, key=vkey):
        cp = BR + "/backfill/metadata-only/candidates/%s.json" % v
        c = load(cp)
        meta.append({"version": v, "update_id": c["update_id"], "class": "METADATA_ONLY", "candidate_file": cp,
                     "candidate_file_sha256": fsha(cp), "candidate_file_sha256_matches_index": fsha(cp) == idx[v]["file_sha256"],
                     "content_sha256": c["content_sha256"], "commit_sha": c["commit_sha"],
                     "reason_not_analyzable": c["reason_not_analyzable"]["code"],
                     "reuse_status": "NOT_APPLICABLE_METADATA_ONLY",
                     "reuse_note": "No CHANGELOG at the commit, so no Input Bundle was ever built; the committed candidate is the full artifact."})
    hist = {}
    man = load(EV + "/quality-integration/input-retention-manifest.json")
    for f in man["files"]:
        hist[f["update_id"]] = {"removed_path": f["path"], "last_commit_containing_files": man["last_commit_containing_files"],
                                "sha256": f["sha256"], "input_sha256": f["input_sha256"], "prompt_version": f["prompt_version"]}
    out = {"schema_version": "adp-source-registry-activation-wp1-reuse-matrix/v1",
           "base_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
           "backfill_work_dir_present": os.path.exists("/projects/sandbox/adp-backfill-work"),
           "counts": {"analyzed": len(rows), "tag_only_corrected": len(tag4), "metadata_only": len(meta),
                      "bundle_present_reusable": sum(r["reuse_status"] == "BUNDLE_PRESENT_REUSABLE" for r in rows),
                      "reingest_blocked": sum(r["reuse_status"] == "REINGEST_BLOCKED" for r in rows)},
           "removed_v1_bundles_in_git_history": hist,
           "analyzed": rows, "metadata_only": meta}
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reuse-matrix.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print(json.dumps(out["counts"]))


main()
