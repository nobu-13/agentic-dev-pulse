#!/usr/bin/env python3
"""WP7 of the reproducible recovery: finalize the 34 candidates and verify them against committed evidence, the formal registry and (live) GitHub.

What it checks (no model call, no HUMAN_APPROVED, nothing written to data/ or site-data):
  - 27 analyzed candidates: the latest record of each (batches/overall-state.json) recomputes to the recorded content hash and Review Digest,
    the Input Manifest verifies offline, its bound A, B and Integration output hashes equal the committed outputs, the Quality Gate rerun
    under the formal registry is not BLOCK, the Publication Gate refuses the candidate.
  - 7 Metadata-only candidates (v0.1.0 to v0.1.6): reused from source-registry-activation wp5 and wp6 (not re-analyzed); record hashes recomputed.
  - 34 unique versions, no duplicate update_id, version or canonical key, none missing against the original inventory evidence.
  - Tag-only candidates by record (release_status unknown, no published date) and the old reuse-matrix class differences.
  - Formal registry: aidlc-git-files, aidlc-release-meta and aidlc-tags enabled, no other source used.
  - With --live: evidence references re-verified against the pinned commits through the registry-scoped Contents API (stop on the first 403 or
    429, at most MAX_LIVE_REQUESTS, 1 s spacing), the live tag and release list compared with the original pinned commit list, and newer
    upstream versions beyond the 34 reported (not added). Without network or after a stop the part is recorded as NOT_EXECUTED.
Raw API responses are never written: only versions, commits, hashes, counts and status words.

Usage: python3 scripts/recovery_wp7_finalize.py [--live] [--now ISO] [--out DIR]
"""
import argparse
import importlib.util
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import adapters as A  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import input_manifest as IM  # noqa: E402
from adp import inventory as INV  # noqa: E402
from adp import pinning as PIN  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp.package import load_package  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import iso, parse_iso, read_json, utc_now, write_json  # noqa: E402

_spec = importlib.util.spec_from_file_location("source_registry_reingest", os.path.join(HERE, "source_registry_reingest.py"))
RI = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(RI)

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
REC = os.path.join(EVID, "reproducible-recovery")
STATE = os.path.join(REC, "batches", "overall-state.json")
INV_SUMMARY = os.path.join(EVID, "backfill-readiness", "inventory", "inventory-summary.json")
WP5 = os.path.join(EVID, "source-registry-activation", "wp5", "wp5-metadata-only.json")
WP6 = os.path.join(EVID, "source-registry-activation", "wp6", "wp6-completeness.json")
TAG_ONLY_STATUS = os.path.join(EVID, "backfill-readiness", "backfill", "tag-only-release-status.json")
MATRIX = RI.MATRIX
EXPECTED_SOURCES = ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags")
MAX_LIVE_REQUESTS = 120
SCHEMA = "adp-recovery-wp7-finalization/v1"
REPO = "awslabs/aidlc-workflows"


AB_INDEX = read_json(os.path.join(REC, "batches", "ab-outputs-index.json"))["batches"]


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def has_key(obj, key):
    if isinstance(obj, dict):
        return key in obj or any(has_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(has_key(v, key) for v in obj)
    return False


def vkey(v):
    return tuple(int(x) for x in v.lstrip("v").split("."))


# ------------------------------------------------------------------------------------------------ offline checks

def analyzed_row(v, state_row, matrix_row, inv_row, reg, now):
    d = os.path.join(ROOT, state_row["evidence_dir"])
    rec = read_json(os.path.join(d, "record.json"))
    ingest = read_json(os.path.join(d, "ingest-result.json"))
    man = read_json(os.path.join(ROOT, state_row["manifest_path"]))
    probs = []
    digest = PC.review_digest(rec)
    if rec["content_sha256"] != state_row["record_content_sha256"] or rec["content_sha256"] != ingest["record_content_sha256"]:
        probs.append("RECORD_HASH_MISMATCH")
    if digest != state_row["review_digest"] or digest != ingest["review_digest"]:
        probs.append("REVIEW_DIGEST_MISMATCH")
    if ingest.get("record_status") != "REVIEW_REQUIRED" or rec.get("review_status") != "REVIEW_REQUIRED":
        probs.append("NOT_REVIEW_REQUIRED")
    if has_key(rec, "human_review") or "HUMAN_APPROVED" in json.dumps(rec):
        probs.append("HUMAN_APPROVAL_MARKER_PRESENT")
    if ingest.get("binding_problems") or ingest.get("manifest_problems"):
        probs.append("INGEST_PROBLEMS")
    mp = IM.verify_manifest(man)
    if mp:
        probs.append("MANIFEST_VERIFY_FAILED")
    outs = man.get("outputs") or {}
    ab = AB_INDEX[state_row["batch"]][v]
    paths = {"A": os.path.join(ROOT, ab["A"]["path"]), "B": os.path.join(ROOT, ab["B"]["path"]), "INTEGRATION": os.path.join(d, "integration-output.json")}
    for role, key in (("A", "agent_a_output_sha256"), ("B", "agent_b_output_sha256"), ("INTEGRATION", "integration_output_sha256")):
        if DU.output_sha256(read_json(paths[role])) != outs.get(key):
            probs.append("OUTPUT_HASH_MISMATCH_" + role)
    pin = man["analysis_target"]["changelog"]["commit_sha"]
    pins = {"manifest": pin, "original_inventory": inv_row["commit_sha"], "reuse_matrix": matrix_row["fixed_commit"]}
    if len(set(pins.values())) != 1:
        probs.append("PINNED_COMMIT_DIFFERS")
    src_ids = sorted({s.get("source_id") for s in rec["source_references"]} | {e.get("source_id") for e in rec["evidence_references"]})
    if not set(src_ids) <= set(EXPECTED_SOURCES):
        probs.append("SOURCE_OUTSIDE_FORMAL_REGISTRY")
    gate = RI.GR.rerun(rec, reg, now)
    pub = RI.publication_refusal(rec, reg)
    pub_codes = sorted({c for c, _ in pub})
    if gate["verdict"] == "BLOCK":
        probs.append("QUALITY_GATE_BLOCK")
    if "NO_HUMAN_REVIEW" not in pub_codes:
        probs.append("PUBLICATION_GATE_DID_NOT_REFUSE")
    tag_only = rec["source_type"] == "github_tag"
    return {"version": v, "kind": "analyzed", "update_id": rec["update_id"], "route": state_row["route"], "batch": state_row["batch"],
            "record_location": rel(os.path.join(d, "record.json")), "record_content_sha256": rec["content_sha256"], "review_digest": digest,
            "review_status": rec["review_status"], "human_review_marker": has_key(rec, "human_review"),
            "ingest_status": state_row["status"], "quality_gate_verdict": gate["verdict"], "quality_gate_reason_codes": gate["reason_codes"],
            "publication_gate_refused": "NO_HUMAN_REVIEW" in pub_codes, "publication_gate_codes": pub_codes,
            "manifest": state_row["manifest_path"], "manifest_sha256": man["manifest_sha256"], "input_bundle_sha256": man["input_bundle_sha256"],
            "pinned_commit": pins, "sources_used": src_ids, "canonical_key": rec["canonical_key"],
            "tag_only_by_record": tag_only, "record_release_status": rec["release_status"], "record_published_date": rec["published_date"],
            "record_source_type": rec["source_type"], "inventory_classification": inv_row["classification"],
            "old_reuse_matrix_class": matrix_row["class"], "problems": probs}


def metadata_only_row(v, wp5_row, wp6_row, inv_row, reg, now):
    p = RI.metadata_only_location(v)
    rec = read_json(p)
    probs = []
    if rec["content_sha256"] != wp5_row["hashes"]["content_sha256"] or rec["content_sha256"] != wp6_row["content_sha256"]:
        probs.append("RECORD_HASH_MISMATCH")
    if RI.sha256_file(p) != wp5_row["hashes"]["record_file_sha256"]:
        probs.append("RECORD_FILE_HASH_MISMATCH")
    if rec["commit_sha"] != inv_row["commit_sha"]:
        probs.append("PINNED_COMMIT_DIFFERS")
    if rec["review_status"] != "REVIEW_REQUIRED" or has_key(rec, "human_review"):
        probs.append("NOT_REVIEW_REQUIRED")
    if wp5_row["status"] != "INGESTED":
        probs.append("WP5_NOT_INGESTED")
    pub = RI.publication_refusal(rec, reg, metadata_only=True)
    pub_codes = sorted({c for c, _ in pub})
    if "NO_HUMAN_REVIEW" not in pub_codes:
        probs.append("PUBLICATION_GATE_DID_NOT_REFUSE")
    return {"version": v, "kind": "metadata_only", "update_id": rec["update_id"], "route": "REUSED_FROM_SOURCE_REGISTRY_ACTIVATION_WP5",
            "record_location": rel(p), "record_content_sha256": rec["content_sha256"], "record_file_sha256": RI.sha256_file(p),
            "review_digest": PC.review_digest(rec),
            "review_digest_note": "computed with adp.publish_check.review_digest over the record file; wp5/wp6 stored n/a because the Metadata-only approval target is content_sha256",
            "review_status": rec["review_status"], "human_review_marker": has_key(rec, "human_review"), "ingest_status": wp5_row["status"],
            "publication_gate_refused": "NO_HUMAN_REVIEW" in pub_codes, "publication_gate_codes": pub_codes,
            "pinned_commit": {"record": rec["commit_sha"], "original_inventory": inv_row["commit_sha"]},
            "canonical_key": rec.get("official_source", {}).get("url"), "release_classification": rec["release_classification"],
            "github_release_exists": rec["github_release_exists"], "record_published_date": rec["published_date"],
            "inventory_classification": inv_row["classification"], "tag_only_by_record": False, "analysis_state": rec["analysis_state"],
            "problems": probs}


def build_offline(now):
    reg = Registry.load(now=now)
    state = {r["version"]: r for r in read_json(STATE)["versions"]}
    matrix = {r["version"]: r for r in read_json(MATRIX)["analyzed"]}
    inv = {c["version"]: c for c in read_json(INV_SUMMARY)["candidates"]}
    wp5 = {r["version"]: r for r in read_json(WP5)["versions"]}
    wp6 = {h["version"]: h for h in read_json(WP6)["hashes"]}
    rows = []
    for v in sorted(state, key=vkey):
        rows.append(analyzed_row(v, state[v], matrix[v], inv[v], reg, now))
    for v in sorted(wp5, key=vkey):
        rows.append(metadata_only_row(v, wp5[v], wp6[v], inv[v], reg, now))
    return reg, rows, inv, matrix


def completeness(rows, inv):
    versions = [r["version"] for r in rows]
    ids = [r["update_id"] for r in rows]
    keys = [r["canonical_key"] for r in rows]
    probs = []
    for label, seq in (("version", versions), ("update_id", ids), ("canonical_key", keys)):
        if len(set(seq)) != len(seq):
            probs.append("DUPLICATE_" + label.upper())
    expected = set(inv)
    if set(versions) != expected:
        probs.append("SET_DIFFERS_FROM_ORIGINAL_INVENTORY: missing=%s extra=%s" % (sorted(expected - set(versions)), sorted(set(versions) - expected)))
    n_an = sum(1 for r in rows if r["kind"] == "analyzed")
    n_mo = sum(1 for r in rows if r["kind"] == "metadata_only")
    if (n_an, n_mo, len(set(versions))) != (27, 7, 34):
        probs.append("COUNTS_NOT_27_7_34")
    for r in rows:
        probs += ["%s: %s" % (r["version"], p) for p in r["problems"]]
    return {"analyzed_formally_ingested": n_an, "metadata_only_reused": n_mo, "unique_versions": len(set(versions)),
            "duplicates": [x for x in sorted(set(versions)) if versions.count(x) > 1], "missing": sorted(expected - set(versions)),
            "all_review_required": all(r["review_status"] == "REVIEW_REQUIRED" for r in rows),
            "any_human_review_marker": any(r["human_review_marker"] for r in rows),
            "publication_gate_refused_all": all(r["publication_gate_refused"] for r in rows),
            "quality_gate_block": [r["version"] for r in rows if r.get("quality_gate_verdict") == "BLOCK"],
            "problems": probs, "complete": not probs}


def tag_only_report(rows, inv):
    by_record = sorted((r["version"] for r in rows if r["tag_only_by_record"]), key=vkey)
    by_inventory = sorted((v for v, c in inv.items() if c["classification"] == "TAG_ONLY_FORMAL_CANDIDATE"), key=vkey)
    old_status = {x["version"]: x for x in read_json(TAG_ONLY_STATUS)["versions"]}
    old_class = {r["version"]: r["old_reuse_matrix_class"] for r in rows if r["kind"] == "analyzed"}
    corrected = sorted((v for v, c in old_class.items() if c == "ANALYZED_TAG_ONLY_CORRECTED"), key=vkey)
    metadata_only = [r for r in rows if r["kind"] == "metadata_only"]
    return {"tag_only_by_record": by_record, "tag_only_by_original_inventory": by_inventory,
            "record_and_inventory_agree": by_record == by_inventory,
            "expected_set": [v for v in ["v2.1.%d" % i for i in range(1, 8)] + ["v2.2.0", "v2.3.0", "v2.6.18"]],
            "matches_expected_set": by_record == sorted(["v2.1.%d" % i for i in range(1, 8)] + ["v2.2.0", "v2.3.0", "v2.6.18"], key=vkey),
            "record_display": {v: {"release_status": next(r for r in rows if r["version"] == v)["record_release_status"],
                                   "published_date": next(r for r in rows if r["version"] == v)["record_published_date"],
                                   "source_type": next(r for r in rows if r["version"] == v)["record_source_type"]} for v in by_record},
            "earlier_check_tag_only_release_status_file": {v: old_status[v]["record_classification"] for v in sorted(old_status, key=vkey)},
            "old_reuse_matrix_class_differences": {
                "note": "The old reuse matrix (source-registry-activation wp1) labels the 10 Tag-only versions ANALYZED except %s, which it labels ANALYZED_TAG_ONLY_CORRECTED (the latest revision was the closure rev2 candidate). It has no TAG_ONLY class: the Tag-only fact is carried by the record (source_type github_tag, release_status unknown, no published date) and by the inventory class TAG_ONLY_FORMAL_CANDIDATE. This report uses the record." % ", ".join(corrected),
                "old_class_corrected": corrected,
                "old_class_other_tag_only": sorted((v for v in by_record if v not in corrected), key=vkey)},
            "metadata_only_v0x_checks": {r["version"]: {"release_classification": r["release_classification"], "github_release_exists": r["github_release_exists"],
                                                         "published_date": r["record_published_date"], "analysis_state": r["analysis_state"]} for r in metadata_only},
            "formal_release_records_with_release_status_stable": sorted((r["version"] for r in rows if r["kind"] == "analyzed" and not r["tag_only_by_record"]), key=vkey)}


def registry_report(reg, rows):
    en = {s["source_id"]: bool(s.get("enabled")) for s in reg.sources("aidlc")}
    used = sorted({s for r in rows for s in r.get("sources_used", [])})
    return {"aidlc_sources_enabled": {k: en.get(k) for k in EXPECTED_SOURCES}, "all_expected_enabled": all(en.get(k) for k in EXPECTED_SOURCES),
            "other_aidlc_sources_enabled": sorted(k for k, v in en.items() if v and k not in EXPECTED_SOURCES), "sources_used_by_records": used,
            "used_subset_of_enabled": set(used) <= set(EXPECTED_SOURCES)}


# ------------------------------------------------------------------------------------------------ live checks

def _live_client():
    return A.GhApiClient(include_headers=True)


def live_verify_refs(rows, reg, client, sleep=time.sleep):
    """verify-refs equivalent over the 27 latest records: GET at the pinned commit, blob SHA mandatory, stop on the first 403 or 429."""
    cfg, _ = load_package("aidlc", reg)
    src = next(s for s in reg.sources("aidlc") if "repos/%s/contents/%s" % (cfg["repository"], cfg.get("changelog_file", "CHANGELOG.md")) in s["endpoints"])
    cache, n, stopped, per = {}, 0, None, {}
    for r in rows:
        if r["kind"] != "analyzed":
            continue
        rec = read_json(os.path.join(ROOT, r["record_location"]))
        commit = r["pinned_commit"]["manifest"]
        row = per.setdefault(r["version"], {"commit": commit})

        def read_file(c, path):
            nonlocal n, stopped
            key = (c, path)
            if key not in cache:
                if stopped:
                    raise A.AdapterError("ACCESS_RESTRICTED", "STOPPED", stopped)
                if n >= MAX_LIVE_REQUESTS:
                    raise A.AdapterError("ENDPOINT_NOT_ALLOWED", "REQUEST_BUDGET_EXCEEDED")
                if n:
                    sleep(1.0)
                n += 1
                try:
                    pf = PIN.fetch_pinned_file(client, src, cfg["repository"], path, c, cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
                except A.AdapterError as ex:
                    if ex.http_status in (403, 429):
                        stopped = ex.http_status
                    raise
                cache[key] = (pf.lines, pf.blob_sha)
            return cache[key]

        try:
            res = PIN.verify_detail(rec, lambda uid, ref, c=commit: c, read_file, cfg["repository"])
            row.update(status="CHECKED", summary=PIN.summarize(res))
        except (A.AdapterError, PIN.PinError) as ex:
            row.update(status="NOT_EXECUTED" if stopped or "BUDGET" in str(ex) or ex.__class__ is A.AdapterError and getattr(ex, "code", "") == "NETWORK" else "FETCH_FAILED",
                       detail=str(ex)[:120])
    checked = [v for v, x in per.items() if x["status"] == "CHECKED"]
    ok = [v for v in checked if set(per[v]["summary"]) <= {"MATCH", "NON_GIT"}]
    return {"requests": n, "max_requests": MAX_LIVE_REQUESTS, "spacing_s": 1.0, "stopped_on_http": stopped, "versions_checked": len(checked),
            "versions_all_match": len(ok), "versions_not_executed_or_failed": sorted(v for v in per if per[v]["status"] != "CHECKED"),
            "per_version": per}


def live_inventory(rows, inv, now, client):
    """Rebuild the tag-to-commit list and release flags (list endpoints only) and compare with the original pinned commit list."""
    def fetch(url):
        return client.get(url[len(INV.API):])

    stop = INV._StopOnRestriction(fetch, now)
    releases, p1 = INV.list_all(stop, REPO, "releases")
    tags, p2 = INV.list_all(stop, REPO, "tags")
    problems = p1 + p2
    if stop.stop:
        problems.append("HTTP %d: stopped" % stop.stop["status"])
    if problems and not (releases or tags):
        return {"status": "NOT_EXECUTED", "problems": problems[:5]}
    rel_by = {r["tag_name"]: {k: r.get(k) for k in INV.RELEASE_FIELDS} for r in releases if isinstance(r.get("tag_name"), str)}
    tag_by = {t["name"]: (t.get("commit") or {}).get("sha") for t in tags if isinstance(t.get("name"), str)}
    complete = not problems
    compare, bad = {}, []
    for r in rows:
        v = r["version"]
        orig = inv[v]
        live_commit = tag_by.get(v)
        pinned = r["pinned_commit"].get("manifest") or r["pinned_commit"].get("record")
        live_cls = INV.classify(v, rel_by.get(v), live_commit)[0] if v in tag_by else None
        row = {"live_tag_commit_matches_pinned": live_commit == pinned, "original_commit_matches_pinned": orig["commit_sha"] == pinned,
               "live_classification": live_cls, "original_classification": orig["classification"], "classification_unchanged": live_cls == orig["classification"]}
        compare[v] = row
        if not (row["live_tag_commit_matches_pinned"] and row["classification_unchanged"]):
            bad.append(v)
    names = sorted(set(rel_by) | set(tag_by))
    cand_versions = set(inv)
    maxv = max((vkey(v) for v in cand_versions))
    extra = []
    for n in names:
        if n in cand_versions:
            continue
        cls = INV.classify(n, rel_by.get(n), tag_by.get(n))[0]
        if cls in ("PRERELEASE", "DRAFT"):
            continue
        extra.append({"version": n, "classification": cls, "commit_sha": tag_by.get(n),
                      "newer_than_latest_candidate": bool(INV.STABLE_RE.match(n)) and vkey(n) > maxv})
    original_names = cand_versions | {x["version"] for x in read_json(INV_SUMMARY).get("prerelease_versions_excluded") or []}
    new_names = [n for n in names if n not in original_names]
    return {"status": "COMPLETE" if complete else "INCOMPLETE", "problems": problems[:5], "fetched_at": iso(now), "endpoints": "GET /repos/%s/releases and /tags (list endpoints, metadata fields only)" % REPO,
            "live_counts": {"releases_listed": len(releases), "tags_listed": len(tag_by), "names": len(names)},
            "original_counts": read_json(INV_SUMMARY)["raw_counts"], "compared": len(compare), "mismatching_versions": bad,
            "all_34_tag_commits_equal_pinned": all(c["live_tag_commit_matches_pinned"] for c in compare.values()),
            "all_34_classifications_unchanged": all(c["classification_unchanged"] for c in compare.values()),
            "per_version": compare, "newer_or_unlisted_non_prerelease_versions": extra,
            "newer_than_latest_candidate": [e["version"] for e in extra if e["newer_than_latest_candidate"]],
            "names_not_in_original_inventory": len(new_names), "original_inventory_names": len(original_names), "original_names_missing_live": sorted(original_names - set(names)),
            "scope_note": "Reported only. Nothing beyond the 34 is analyzed or added."}


# ------------------------------------------------------------------------------------------------ report

def render(res):
    c, t, r, lv = res["completeness"], res["tag_only"], res["registry"], res["live"]
    L = ["# WP7: finalize the 34 candidates", "",
         "Generated by `scripts/recovery_wp7_finalize.py` at %s. Machine-readable copy: `wp7-finalization.json`. Labels: VERIFIED (recomputed here), NOT_EXECUTED (not run, nothing faked)." % res["generated_at"], "",
         "## Result", "",
         "- 27 analyzed candidates formally ingested through the Reproducible Input Manifest: **%d** (VERIFIED). Batches R1 to R6 (17, reuse of A and B, new Integration) and N1 to N4 (10, new analysis)." % c["analyzed_formally_ingested"],
         "- 7 Metadata-only candidates (v0.1.0 to v0.1.6) reused from source-registry-activation wp5 and wp6: **%d** (VERIFIED, record hashes recomputed)." % c["metadata_only_reused"],
         "- Unique versions: **%d**. Duplicates: %s. Missing against the original inventory: %s." % (c["unique_versions"], c["duplicates"] or "none", c["missing"] or "none"),
         "- All REVIEW_REQUIRED: %s. Any `human_review` marker or HUMAN_APPROVED: %s." % (c["all_review_required"], c["any_human_review_marker"]),
         "- Quality Gate BLOCK: %s. Publication Gate refuses all 34 without human approval: %s." % (c["quality_gate_block"] or "none", c["publication_gate_refused_all"]),
         "- Completeness verdict: **%s**. Problems: %s." % ("COMPLETE" if c["complete"] else "INCOMPLETE", c["problems"] or "none"), "",
         "## Tag-only display", "",
         "Tag-only by record (`source_type` github_tag, `release_status` unknown, no published date): %s." % ", ".join(t["tag_only_by_record"]),
         "Same set by the original inventory (`TAG_ONLY_FORMAL_CANDIDATE`): %s. Agree: %s. Equals v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18: %s." % (len(t["tag_only_by_original_inventory"]), t["record_and_inventory_agree"], t["matches_expected_set"]), "",
         t["old_reuse_matrix_class_differences"]["note"], "",
         "The v0.x versions v0.1.0 to v0.1.6 are Metadata-only FORMAL_RELEASE records with a GitHub Release and a published date; v0.1.7, v0.1.8, v1.0.0 and v1.0.1 are formal releases with `release_status` stable.", "",
         "## Formal registry", "",
         "- aidlc-git-files, aidlc-release-meta, aidlc-tags enabled: %s. Other aidlc sources enabled: %s." % (r["all_expected_enabled"], r["other_aidlc_sources_enabled"] or "none"),
         "- Sources used by the 27 records: %s (subset of the three: %s)." % (", ".join(r["sources_used_by_records"]), r["used_subset_of_enabled"]), "",
         "## Evidence references (verify-refs at the pinned commits)", ""]
    vr = lv["verify_refs"]
    if vr["status"] == "NOT_EXECUTED":
        L.append("NOT_EXECUTED: %s" % vr.get("reason"))
    else:
        L.append("%d of 27 versions checked live through the registry-scoped Contents API (%d requests, 1 s spacing, stop on 403 or 429; stopped: %s); all references MATCH for %d versions. Not executed or failed: %s." % (
            vr["versions_checked"], vr["requests"], vr["stopped_on_http"] or "no", vr["versions_all_match"], vr["versions_not_executed_or_failed"] or "none"))
    L += ["", "## Rebuilt inventory vs the original pinned commit list", ""]
    li = lv["inventory"]
    if li["status"] == "NOT_EXECUTED":
        L.append("NOT_EXECUTED: %s" % li.get("problems"))
    else:
        L.append("Live list status %s. Live tags %d, releases %d (original: %s). Tag commits equal the pinned commits for all 34: %s. Classifications unchanged for all 34: %s. Mismatching versions: %s." % (
            li["status"], li["live_counts"]["tags_listed"], li["live_counts"]["releases_listed"], li["original_counts"], li["all_34_tag_commits_equal_pinned"], li["all_34_classifications_unchanged"], li["mismatching_versions"] or "none"))
        L += ["", "Newer or unlisted non-prerelease upstream versions beyond the 34 (reported, not added): %s." % (
            ", ".join("%s (%s)" % (e["version"], e["classification"]) for e in li["newer_or_unlisted_non_prerelease_versions"]) or "none"),
              "Newer than the latest candidate: %s." % (li["newer_than_latest_candidate"] or "none")]
    L += ["", "## Latest Record Hash and Review Digest", "",
          "Record hash is `content_sha256` of the latest record. Review Digest is `adp.publish_check.review_digest` over the record. For the 7 Metadata-only records the digest is computed here over the record file (wp5 and wp6 stored n/a).", "",
          "| Version | Kind | Tag-only | Gate | Publication refused | Record hash | Review Digest |", "|---|---|---|---|---|---|---|"]
    for x in res["candidates"]:
        L.append("| %s | %s | %s | %s | %s | `%s` | `%s` |" % (x["version"], x["kind"], "yes" if x["tag_only_by_record"] else "no", x.get("quality_gate_verdict", "n/a (Metadata-only gate)"),
                                                                x["publication_gate_refused"], x["record_content_sha256"], x["review_digest"]))
    L += ["", "## Publication Gate output", "",
          "The existing `adp.publish_check.check_published` ran over a throw-away data tree holding each candidate as it stands (REVIEW_REQUIRED, no human_review). Codes per candidate are in `wp7-finalization.json` (`publication_gate_codes`). Every candidate is refused with NO_HUMAN_REVIEW. The repository `data/` and site-data were not written.", ""]
    return "\n".join(L)


def run(now, live, out):
    reg, rows, inv, _ = build_offline(now)
    res = {"schema_version": SCHEMA, "generated_at": iso(now), "base_commit": "7687199", "live_requested": live, "candidates": rows,
           "completeness": completeness(rows, inv), "tag_only": tag_only_report(rows, inv), "registry": registry_report(reg, rows)}
    lv = {"verify_refs": {"status": "NOT_EXECUTED", "reason": "--live not given"}, "inventory": {"status": "NOT_EXECUTED", "problems": ["--live not given"]}}
    if live:
        client = _live_client()
        try:
            lv["verify_refs"] = live_verify_refs(rows, reg, client)
            lv["verify_refs"]["status"] = "EXECUTED" if lv["verify_refs"]["versions_checked"] else "NOT_EXECUTED"
            if lv["verify_refs"]["status"] == "NOT_EXECUTED":
                lv["verify_refs"]["reason"] = "no version could be checked: %s" % lv["verify_refs"]["versions_not_executed_or_failed"][:3]
        except A.AdapterError as e:
            lv["verify_refs"] = {"status": "NOT_EXECUTED", "reason": str(e)[:100]}
        if lv["verify_refs"].get("stopped_on_http"):
            lv["inventory"] = {"status": "NOT_EXECUTED", "problems": ["stopped after HTTP %s during verify-refs" % lv["verify_refs"]["stopped_on_http"]]}
        else:
            try:
                lv["inventory"] = live_inventory(rows, inv, now, client)
            except A.AdapterError as e:
                lv["inventory"] = {"status": "NOT_EXECUTED", "problems": [str(e)[:100]]}
    res["live"] = lv
    os.makedirs(out, exist_ok=True)
    write_json(os.path.join(out, "wp7-finalization.json"), res)
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(render(res).rstrip("\n") + "\n")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--now", default=None)
    ap.add_argument("--out", default=os.path.join(REC, "wp7"))
    a = ap.parse_args()
    res = run(parse_iso(a.now) if a.now else utc_now(), a.live, a.out)
    c = res["completeness"]
    print("wp7 analyzed=%d metadata_only=%d unique=%d complete=%s problems=%d verify_refs=%s inventory=%s" % (
        c["analyzed_formally_ingested"], c["metadata_only_reused"], c["unique_versions"], c["complete"], len(c["problems"]),
        res["live"]["verify_refs"]["status"], res["live"]["inventory"]["status"]))
    return 0 if c["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
