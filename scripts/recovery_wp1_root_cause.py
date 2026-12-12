#!/usr/bin/env python3
"""WP1 of the reproducible recovery: write root-cause.json and root-cause.md from the restore and integration-input check results.

Offline and read-only except for the two output files. Reads only committed evidence (the restore attempt and integration input check JSON written
by scripts/recovery_wp1_restore.py and scripts/recovery_wp1_integration_check.py, and the reuse matrix). Hashes, SHAs and line ranges only.

Usage: python3 scripts/recovery_wp1_root_cause.py
"""
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
EV = os.path.join(ROOT, "docs", "evidence", "phase-1")
D = os.path.join(EV, "reproducible-recovery", "wp1")
MATRIX = os.path.join(EV, "source-registry-activation", "wp1", "reuse-matrix.json")
GEN_BUNDLE = "bb8b9dd^"  # parent of the commit that changed the Tag-only status line (feat(wp2) of the backfill closure)
GEN_INTEGRATION = "e125e2c^"  # parent of the commit that made SC10 an answerable question and changed the agent workspace rules


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def main():
    cur = rj(os.path.join(D, "restore-attempt.json"))
    old = rj(os.path.join(D, "restore-attempt-pre-wp2-generator.json"))
    ic_cur = rj(os.path.join(D, "integration-input-check-current.json"))
    ic_old = rj(os.path.join(D, "integration-input-check-pre-e125e2c.json"))
    matrix = rj(MATRIX)
    old_by = {r["version"]: r for r in old["versions"]}
    icc = {r["version"]: r for r in ic_cur["versions"]}
    ico = {r["version"]: r for r in ic_old["versions"]}
    mx = {e["version"]: e for e in matrix["analyzed"]}
    rows = []
    for r in cur["versions"]:
        v = r["version"]
        o = old_by.get(v)
        final = o if (r["result"] != "MATCH" and o) else r
        rows.append({
            "version": v, "update_id": r["update_id"], "reuse_matrix_status": mx[v]["reuse_status"], "fixed_commit": r["fixed_commit"],
            "live_tag_commit_equals_fixed_commit": r["live_tag_commit_equals_fixed_commit"],
            "changelog_blob_sha": r["changelog_blob_sha"], "blob_sha_equals_used_files_audit": r["blob_sha_equals_used_files_audit"],
            "used_files_audit_blob_sha": r["used_files_audit_blob_sha"], "blob_sha_equals_record": r["blob_sha_equals_record"],
            "section_range": r["section_range"], "section_sha256": r["section_sha256"],
            "section_sha256_equals_reuse_matrix": r["section_sha256_equals_reuse_matrix"],
            "manifest_input_sha256": r["manifest_input_sha256"],
            "bundle_rebuild_current_generator": {"live": r["rebuilt_input_sha256_live"], "with_committed_runtime": r["rebuilt_input_sha256_with_committed_runtime"],
                                                 "result": r["result"]},
            "bundle_rebuild_pre_wp2_generator": ({"with_committed_runtime": o["rebuilt_input_sha256_with_committed_runtime"], "result": o["result"]} if o else None),
            "bundle_restored_by": ("current generator" if r["result"] == "MATCH" else ("generator of %s" % GEN_BUNDLE if final["result"] == "MATCH" else "NOT_RESTORED")),
            "bundle_restored_equals_manifest": final["result"] == "MATCH",
            "committed_integration_input_sha256": icc[v].get("committed_integration_input_sha256"),
            "integration_input_current_generator": {"sha256": icc[v].get("rebuilt_integration_input_sha256"), "result": icc[v]["result"]},
            "integration_input_pre_e125e2c_generator": {"sha256": ico[v].get("rebuilt_integration_input_sha256"), "result": ico[v]["result"]},
        })
    n = len(rows)
    summary = {
        "analyzed_versions": n,
        "tag_commit_equals_fixed_commit": sum(1 for x in rows if x["live_tag_commit_equals_fixed_commit"]),
        "blob_sha_equals_used_files_audit": sum(1 for x in rows if x["blob_sha_equals_used_files_audit"] is True),
        "blob_sha_equals_record": sum(1 for x in rows if x["blob_sha_equals_record"] is True),
        "section_sha256_equals_reuse_matrix_or_unknown": {"equal": sum(1 for x in rows if x["section_sha256_equals_reuse_matrix"] is True),
                                                          "unknown": sum(1 for x in rows if x["section_sha256_equals_reuse_matrix"] == "UNKNOWN")},
        "bundle_hash_equals_manifest_live_values": sum(1 for r in cur["versions"] if r["live_equals_manifest"]),
        "bundle_hash_equals_manifest_with_committed_runtime_current_generator": sum(1 for x in rows if x["bundle_rebuild_current_generator"]["result"] == "MATCH"),
        "bundle_hash_equals_manifest_restored": sum(1 for x in rows if x["bundle_restored_equals_manifest"]),
        "integration_input_equals_committed_current_generator": sum(1 for x in rows if x["integration_input_current_generator"]["result"] == "MATCH"),
        "integration_input_equals_committed_pre_e125e2c_generator": sum(1 for x in rows if x["integration_input_pre_e125e2c_generator"]["result"] == "MATCH"),
    }
    categories = {
        "lost_artifacts": {
            "label": "VERIFIED (reuse matrix, wp4 re-ingest, wp1 README of the source registry activation)",
            "items": ["analysis-input bundle of 26 versions (the only one committed for the latest revision is v2.12.0)",
                      "integration-input/ files (derived, never committed)", "plan.json of every backfill run", "inventory snapshot of the backfill work directory",
                      "the work directory /projects/sandbox/adp-backfill-work as a whole (VERIFIED absent)"],
            "reuse_matrix_missing_artifact_versions": sum(1 for v in mx.values() if v["reuse_status"] == "REINGEST_BLOCKED"),
            "cause": "INFERENCE: the work directory lived outside git and was removed with the sandbox; the bundles were never committed except for v2.12.0 (wp4, wp4-rev1)"},
        "stored_on_github": {
            "label": "VERIFIED (hashes of all 27 recomputed in the reuse matrix)",
            "items": ["dual-run manifests (input_sha256, output_sha256, session_ref, created_at)", "Agent A, Agent B and Integration outputs",
                      "candidate records with source_references (retrieved_at, raw_sha256, content_sha256, blob_sha, commit_sha)", "gate results, review packages, evidence reference results",
                      "the v2.12.0 Input Bundle (wp4-rev1)", "used-files and license audit (blob SHAs per commit, source-eligibility-final)"]},
        "restorable_from_pinned_commits": {
            "label": "VERIFIED (this run, GitHub Contents API through pinning.fetch_pinned_file, blob SHA checked)",
            "items": ["CHANGELOG.md at the pinned commit (blob SHA equal to the used-files audit and to the record for every version)",
                      "section range and section hash (equal to the reuse matrix where it records one)",
                      "the Input Bundle itself: rebuilt with the generator of its time and the runtime values stored in the committed record, its hash equals the manifest input_sha256 for every version",
                      "prepared_at (stored as retrieved_at in the record source_references)"],
            "restored_bundles_equal_manifest": summary["bundle_hash_equals_manifest_restored"],
            "generator_needed": {"current generator": summary["bundle_hash_equals_manifest_with_committed_runtime_current_generator"],
                                 "generator of %s (before the Tag-only status line change)" % GEN_BUNDLE: summary["bundle_hash_equals_manifest_restored"] - summary["bundle_hash_equals_manifest_with_committed_runtime_current_generator"]}},
        "non_restorable_runtime_metadata": {
            "label": "VERIFIED that live values differ, INFERENCE for the cause",
            "items": ["the release and tag list page raw_sha256 and http_status as fetched at the time (a live fetch gives today's page; only the copy stored in the committed record is usable, so it is read from the record, never searched for)",
                      "original fetch wall-clock times other than the recorded prepared_at and retrieved_at",
                      "agent session transcripts and model identity (model_name is UNKNOWN in the manifests; session_ref values are kept as recorded)",
                      "raw API response bodies (not committed by policy)"],
            "bundle_hash_equals_manifest_with_live_values_only": summary["bundle_hash_equals_manifest_live_values"],
            "cause": "raw_sha256 of the release and tag list pages changes whenever any other release or tag changes"},
        "bundle_generator_change_v2_12_0": {
            "label": "VERIFIED",
            "detail": "v2.12.0 has its Input Bundle in the tree and it recomputes to the manifest hash (restore diff against the committed bundle is empty). Its Integration output is bound to an integration input built by the generator before e125e2c; the current generator builds a different integration input.",
            "v2_12_0": next(x for x in rows if x["version"] == "v2.12.0")["integration_input_current_generator"],
            "v2_12_0_pre_e125e2c": next(x for x in rows if x["version"] == "v2.12.0")["integration_input_pre_e125e2c_generator"]},
        "integration_input_hash_mismatch": {
            "label": "VERIFIED (offline, restored bundles, committed A and B outputs)",
            "detail": "The mismatch is not specific to v2.12.0. With a restored bundle every one of the 27 versions has an Integration output bound to an integration input from before e125e2c. The current generator gives a different hash for all 27; the generator of %s gives the committed hash for all 27. Agent A and B outputs verify under the current validator for every version (agent_a_b_errors empty)." % GEN_INTEGRATION,
            "current_generator_matches": summary["integration_input_equals_committed_current_generator"],
            "pre_e125e2c_generator_matches": summary["integration_input_equals_committed_pre_e125e2c_generator"],
            "consequence": "Restoring the bundle (MISSING_ARTIFACT) is possible for all 27, but dual-ingest under the current code still refuses every version on integration_input_sha256 until a new Integration run is produced on the current integration input. The hash check is not relaxed."},
    }
    out = {"schema_version": "adp-recovery-root-cause/v1", "scope": "26 REINGEST_BLOCKED (MISSING_ARTIFACT) and v2.12.0 (BUNDLE_GENERATOR_CHANGE) of the source registry activation",
           "labels": "VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED",
           "method": "no hash search and no verification bypass: one deterministic rebuild per version and generator, MATCH or MISMATCH recorded",
           "generators": {"bundle_before_wp2_status_line": GEN_BUNDLE, "integration_before_sc10": GEN_INTEGRATION},
           "summary": summary, "categories": categories, "versions": rows, "no_raw_source_text": True}
    with open(os.path.join(D, "root-cause.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    md = ["# WP1 root cause: why the 27 analyzed versions could not be re-ingested", "",
          "Labels: VERIFIED (recomputed here), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. Data: `root-cause.json`, `restore-attempt.json`, "
          "`restore-attempt-pre-wp2-generator.json`, `integration-input-check-current.json`, `integration-input-check-pre-e125e2c.json`. "
          "Scripts: `scripts/recovery_wp1_restore.py`, `scripts/recovery_wp1_integration_check.py`, `scripts/recovery_wp1_root_cause.py`. "
          "No CHANGELOG text is stored here, only hashes, SHAs and line ranges. No hash search, no verification bypass.", "",
          "## Result", "",
          "- VERIFIED: the Input Bundle of all %d versions is restorable. Each rebuilt bundle hash equals the manifest `input_sha256` (%d current generator, %d with the generator of `%s`)." % (
              n, summary["bundle_hash_equals_manifest_with_committed_runtime_current_generator"],
              summary["bundle_hash_equals_manifest_restored"] - summary["bundle_hash_equals_manifest_with_committed_runtime_current_generator"], GEN_BUNDLE),
          "- VERIFIED: the 26 MISSING_ARTIFACT versions and v2.12.0 share a second cause. With a restored bundle, the integration input built by the current generator differs from the one the committed Integration output is bound to for %d of %d versions. The generator of `%s` reproduces it for %d of %d." % (
              n - summary["integration_input_equals_committed_current_generator"], n, GEN_INTEGRATION, summary["integration_input_equals_committed_pre_e125e2c_generator"], n),
          "- Consequence: restoring bundles removes MISSING_ARTIFACT, but `dual-ingest` still refuses every version on `integration_input_sha256` until a new Integration run exists on the current integration input (the hash check stays as it is).", "",
          "## Six categories", ""]
    for key, title in (("lost_artifacts", "1. Lost artifacts"), ("stored_on_github", "2. Artifacts stored on GitHub"),
                       ("restorable_from_pinned_commits", "3. Restorable from pinned commits"), ("non_restorable_runtime_metadata", "4. Non-restorable runtime metadata"),
                       ("bundle_generator_change_v2_12_0", "5. Bundle generator change (v2.12.0)"), ("integration_input_hash_mismatch", "6. Integration input hash mismatch")):
        c = categories[key]
        md += ["### " + title, "", "%s" % c["label"], ""]
        for it in c.get("items", []):
            md.append("- " + it)
        for k in ("cause", "detail", "consequence"):
            if c.get(k):
                md.append("- %s: %s" % (k, c[k]))
        md.append("")
    md += ["## Per version", "",
           "| Version | Matrix status | CHANGELOG blob SHA (= used-files audit) | Section lines | Bundle rebuild vs manifest | Restored by | Integration input, current generator | Integration input, pre-e125e2c |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for x in rows:
        sr = x["section_range"]
        md.append("| %s | %s | `%s` (%s) | %s | %s | %s | %s | %s |" % (
            x["version"], x["reuse_matrix_status"], x["changelog_blob_sha"], "equal" if x["blob_sha_equals_used_files_audit"] is True else str(x["blob_sha_equals_used_files_audit"]),
            "%s-%s" % (sr["first_line"], sr["last_line"]) if sr else "n/a",
            "MATCH" if x["bundle_restored_equals_manifest"] else "MISMATCH", x["bundle_restored_by"],
            x["integration_input_current_generator"]["result"], x["integration_input_pre_e125e2c_generator"]["result"]))
    md += ["", "Manifest and rebuilt hashes per version are in `root-cause.json`.", "",
           "## Labels", "",
           "- VERIFIED: blob SHA of CHANGELOG.md at the pinned commit equals the earlier used-files audit and the committed record for %d of %d versions; tag commit equals `fixed_commit` for %d of %d." % (
               summary["blob_sha_equals_used_files_audit"], n, summary["tag_commit_equals_fixed_commit"], n),
           "- VERIFIED: with live release and tag list page hashes only, %d of %d bundles equal the manifest hash. The page hashes are the only live difference (see category 4)." % (summary["bundle_hash_equals_manifest_live_values"], n),
           "- INFERENCE: `%s` and `%s` are the generator states of the original runs. They are chosen from commit history (the Tag-only status line change and the SC10 change), not searched; the match itself is VERIFIED." % (GEN_BUNDLE, GEN_INTEGRATION),
           "- UNKNOWN: model identity and session transcripts of the original agent runs.", ""]
    with open(os.path.join(D, "root-cause.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))


if __name__ == "__main__":
    main()
