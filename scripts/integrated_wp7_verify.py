#!/usr/bin/env python3
"""Integrated content improvement WP7: reproducibility and provenance of the 34 revised candidates.

The revised candidates (docs/evidence/phase-1/integrated-content-improvement/candidates/<version>/) are limited edits of the latest
formally ingested records (docs/evidence/phase-1/reproducible-recovery, read only). This script checks, per candidate, that the edit did not
break the chain that ties the record to its official input, and that the edit is visible as an edit:

  Reproducible Input Manifest   adp.input_manifest.verify_manifest (self hashes, bundle generator id, version, fingerprint, serialization)
  bundle generator version      manifest generator == the current adp.input_manifest.generator_info()
  fixed commit                  manifest commit == every GIT_FILE evidence reference and the CHANGELOG source reference of the revised record
  CHANGELOG blob SHA            manifest blob SHA == the record's CHANGELOG source reference and evidence references
  Input Bundle Hash             manifest input_bundle_sha256 == record analysis.input_sha256 (base and revised) == dual run manifest
  Agent output provenance       committed A, B and Integration outputs recompute to the hashes bound in the manifest and in the record
  Integration input hash        manifest integration_input_sha256 == the Integration output's own integration_input_sha256
  edited revision               content_revision.is_new_analysis false, base output hash == base record, revised output hash recomputed,
                                every difference between base and revised record is named in change-log.json
  Record Hash, Review Digest    recomputed from the files, equal to the change log, Review Digest not found in any earlier evidence
  formal registry ingestion     base record = the ingested record (ingest-result.json), sources used are the enabled formal sources
  Quality Gate                  full adp.gate.run_gate (content review on) under the formal sources.json; BLOCK must be 0
  Publication Gate              adp.publish_check.check_published refuses every candidate without a human approval

With --live the Input Bundle of each analyzed candidate is rebuilt from the manifest alone (adp.input_manifest.rebuild_bundle: registry-scoped
Contents API at the pinned commit, blob SHA verified, bundle hash must match) and the Integration input is rebuilt from that bundle and the
committed A and B outputs, once with the current code and once with the code of BASE_COMMIT. Rebuilt bundles stay in a temporary directory and
are deleted; only hashes and status words are written. No hash check is relaxed. No model, no HUMAN_APPROVED, nothing written to data/.

Usage: python3 scripts/integrated_wp7_verify.py [--live] [--check]
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import analysis as AN  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import gate as G  # noqa: E402
from adp import input_manifest as IM  # noqa: E402
from adp import metadata_only as MO  # noqa: E402
from adp.publish_check import review_digest  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import parse_iso  # noqa: E402


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


RI = _load("source_registry_reingest", "source_registry_reingest.py")
GR = RI.GR

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
REC = os.path.join(EVID, "reproducible-recovery")
ICI = os.path.join(EVID, "integrated-content-improvement")
CAND = os.path.join(ICI, "candidates")
OUT = os.path.join(ICI, "wp7")
OFFLINE = os.path.join(OUT, "offline-verification.json")
LIVE = os.path.join(OUT, "live-rebuild.json")
STATE = os.path.join(REC, "batches", "overall-state.json")
AB_INDEX = os.path.join(REC, "batches", "ab-outputs-index.json")
WP5 = os.path.join(EVID, "source-registry-activation", "wp5", "wp5-metadata-only.json")
INV_SUMMARY = os.path.join(EVID, "backfill-readiness", "inventory", "inventory-summary.json")
EXPECTED_SOURCES = ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags")
# Fixed evaluation time of the offline Gate run, so that the result does not depend on the clock (the formal sources are due for re-evaluation
# on 2027-03-11; a later NOW would refuse them with REEVAL_OVERDUE, which is the intended fail-closed behaviour, not a content result).
NOW = "2026-12-11T12:00:00Z"
# Code that produced the Integration inputs bound in the 27 manifests (the base of this task). FEAT-004 changed adp.dual.REQUIREMENTS after it.
BASE_COMMIT = "4fbc8ef"
SCHEMA = "adp-integrated-wp7-verification/v1"
HEX64 = re.compile(r"\b[0-9a-f]{64}\b")
ALLOWED_UNLOGGED = {("source_metadata", "analysis", "output_sha256"), ("source_metadata", "analysis", "note"), ("source_metadata", "content_revision")}


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def rel(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")


def vkey(v):
    return tuple(int(x) for x in v.lstrip("v").split("."))


def has_key(o, key):
    if isinstance(o, dict):
        return key in o or any(has_key(v, key) for v in o.values())
    if isinstance(o, list):
        return any(has_key(v, key) for v in o)
    return False


# ------------------------------------------------------------------------------------------------ earlier digests

def earlier_hashes():
    """Every 64-hex token in committed evidence other than this task's directory: old Review Digests, Record Hashes, manifest hashes."""
    seen = set()
    # Later task evidence repeats the revised digests; it is not "earlier".
    later = tuple(os.path.abspath(os.path.join(EVID, d)) for d in ("final-publication-readiness", "approved-content-registration"))
    for base, dirs, files in os.walk(EVID):
        if os.path.abspath(base).startswith((os.path.abspath(ICI),) + later):
            dirs[:] = []
            continue
        for fn in files:
            if fn.endswith((".json", ".md", ".txt")):
                with open(os.path.join(base, fn), encoding="utf-8", errors="replace") as f:
                    seen.update(HEX64.findall(f.read()))
    return seen


# ------------------------------------------------------------------------------------------------ record diff against the change log

def _norm(rec):
    r = copy.deepcopy(rec)
    if isinstance(r.get("claims"), list):
        r["claims"] = {c["claim_id"]: c for c in r["claims"]}
    if isinstance(r.get("evidence_references"), list):
        r["evidence_references"] = {e["ref_id"]: e for e in r["evidence_references"]}
    return r


def _leaves(a, b, p=()):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            out += _leaves(a[k], b[k], p + (k,)) if k in a and k in b else [p + (k,)]
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (u, v) in enumerate(zip(a, b)) for x in _leaves(u, v, p + (i,))]
    return [] if a == b else [p]


def unlogged_changes(base, rev, log):
    """Differences between the base and the revised record that no change-log entry names. Empty means the edit is fully logged."""
    targets = [c["target"] for c in log["changes"]]
    claims = {t.split(".")[1].split(" ")[0] for t in targets if t.startswith("claims.")}
    refs = {t.split(".")[1].split(" ")[0] for t in targets if t.startswith("evidence_references.")}
    out = []
    for p in _leaves(_norm(base), _norm(rev)):
        if any(p[:len(a)] == a for a in ALLOWED_UNLOGGED):
            continue
        top = p[0]
        if top == "claims" and len(p) > 1 and p[1] in claims:
            continue
        if top == "evidence_references" and len(p) > 1 and p[1] in refs:
            continue
        if top in ("title", "summary") and any(t.startswith(top) for t in targets):
            continue
        if p[:3] == ("source_metadata", "analysis", "quick_summary") and any(t.startswith("quick_summary") for t in targets):
            continue
        if p[:3] == ("source_metadata", "analysis", "sections") and any(t.endswith("(added)") and t.startswith("claims.") for t in targets):
            continue
        if top == "source_metadata" and len(p) > 1 and any(t == "source_metadata.%s" % p[1] for t in targets):
            continue
        if top == "reason_not_analyzable" and any(t.startswith("reason_not_analyzable") for t in targets):
            continue
        if top == "content_sha256" and log["kind"] == "METADATA_ONLY":
            continue  # the Metadata-only content hash covers the edited reason text and is recomputed (adp.metadata_only.content_hash)
        out.append("/".join(str(x) for x in p))
    return out


# ------------------------------------------------------------------------------------------------ gates

def full_gate(rec, reg, now):
    with tempfile.TemporaryDirectory(prefix="adp-ici-gate-") as d:
        os.makedirs(os.path.join(d, "updates"))
        with open(os.path.join(d, "plan.json"), "w", encoding="utf-8") as f:
            json.dump(GR.build_plan(rec), f)
        with open(os.path.join(d, "updates", rec["update_id"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(rec, f)
        return G.run_gate(d, reg, now=now)  # default config: content review on, nothing relaxed


def check(probs, ok, code):
    if not ok:
        probs.append(code)
    return bool(ok)


def analyzed_row(v, s, ab, inv, reg, now, old):
    d = os.path.join(ROOT, s["evidence_dir"])
    base_p, rev_p, log_p = os.path.join(d, "record.json"), os.path.join(CAND, v, "record.json"), os.path.join(CAND, v, "change-log.json")
    base, rev, log = rj(base_p), rj(rev_p), rj(log_p)
    man, ingest, dman, integ = rj(os.path.join(ROOT, s["manifest_path"])), rj(os.path.join(d, "ingest-result.json")), rj(os.path.join(d, "dual-run-manifest.json")), rj(os.path.join(d, "integration-output.json"))
    uid = rev["update_id"]
    P = []
    ch = man["analysis_target"]["changelog"]
    gen, cur = man["generator"], IM.generator_info()
    git_refs = [e for e in rev["evidence_references"] if e.get("source_kind") == "GIT_FILE"]
    src_git = [x for x in rev["source_references"] if x.get("source_id") == "aidlc-git-files"]
    outs = man["outputs"]
    files = {"A": os.path.join(ROOT, ab["A"]["path"]), "B": os.path.join(ROOT, ab["B"]["path"]), "INTEGRATION": os.path.join(d, "integration-output.json")}
    out_hash = {k: DU.output_sha256(rj(p)) for k, p in files.items()}
    agents = rev["source_metadata"]["dual_analysis"]["agents"]
    cr = rev["source_metadata"]["content_revision"]
    a_rev, a_base = rev["source_metadata"]["analysis"], base["source_metadata"]["analysis"]
    digest, base_digest = review_digest(rev), review_digest(base)
    c = {
        "manifest_verifies": check(P, IM.verify_manifest(man) == [], "MANIFEST_VERIFY_FAILED"),
        "bundle_generator_current": check(P, all(gen.get(k) == cur[k] for k in ("id", "version", "fingerprint_sha256", "input_schema", "prompt_version", "limits")), "BUNDLE_GENERATOR_CHANGED"),
        "fixed_commit_consistent": check(P, bool(git_refs) and all(e["source_commit_sha"] == ch["commit_sha"] for e in git_refs)
                                         and all(x.get("commit_sha") == ch["commit_sha"] for x in src_git) and inv["commit_sha"] == ch["commit_sha"], "FIXED_COMMIT_DIFFERS"),
        "changelog_blob_consistent": check(P, all(e.get("blob_sha") == ch["blob_sha"] for e in git_refs) and all(x.get("blob_sha") == ch["blob_sha"] for x in src_git), "BLOB_SHA_DIFFERS"),
        "input_bundle_hash_chain": check(P, man["input_bundle_sha256"] == a_rev["input_sha256"] == a_base["input_sha256"] == dman["updates"][uid]["input_sha256"], "INPUT_BUNDLE_HASH_MISMATCH"),
        "agent_outputs_bound": check(P, out_hash["A"] == outs["agent_a_output_sha256"] == agents["A"]["output_sha256"]
                                     and out_hash["B"] == outs["agent_b_output_sha256"] == agents["B"]["output_sha256"]
                                     and out_hash["INTEGRATION"] == outs["integration_output_sha256"] == agents["INTEGRATION"]["output_sha256"], "OUTPUT_HASH_MISMATCH"),
        "integration_input_bound": check(P, outs["integration_input_sha256"] == integ.get("integration_input_sha256"), "INTEGRATION_INPUT_HASH_MISMATCH"),
        "base_is_formally_ingested_record": check(P, ingest["record_status"] == "REVIEW_REQUIRED" and not ingest["binding_problems"] and not ingest["manifest_problems"]
                                                  and ingest["record_content_sha256"] == base["content_sha256"] == s["record_content_sha256"]
                                                  and ingest["review_digest"] == base_digest == s["review_digest"] == log["base"]["review_digest"] == cr["base_review_digest"]
                                                  and sha_file(base_p) == log["base"]["record_file_sha256"] == cr["base_record_file_sha256"], "BASE_NOT_THE_INGESTED_RECORD"),
        "edited_not_new_analysis": check(P, cr["is_new_analysis"] is False and cr["reanalysis_run"] is False and cr["kind"] == "LIMITED_EDIT_OF_AGENT_OUTPUT"
                                         and log["is_new_analysis"] is False and log["reanalysis_run"] is False, "EDIT_PRESENTED_AS_NEW_ANALYSIS"),
        "base_output_hash_kept": check(P, cr["base_output_sha256"] == a_base["output_sha256"] == log["base"]["output_sha256"] == AN.analysis_digest(base), "BASE_OUTPUT_HASH_MISMATCH"),
        "revised_output_hash_recomputed": check(P, AN.analysis_digest(rev) == a_rev["output_sha256"] == cr["revised_output_sha256"] == log["revised"]["output_sha256"], "REVISED_OUTPUT_HASH_MISMATCH"),
        "dual_provenance_unchanged": check(P, rev["source_metadata"]["dual_analysis"] == base["source_metadata"]["dual_analysis"], "DUAL_PROVENANCE_CHANGED"),
        "all_changes_logged": check(P, unlogged_changes(base, rev, log) == [], "UNLOGGED_CHANGE"),
        "record_file_matches_log": check(P, sha_file(rev_p) == log["revised"]["record_file_sha256"] and digest == log["revised"]["review_digest"]
                                         and rev["content_sha256"] == log["revised"]["content_sha256"], "RECORD_FILE_DIFFERS_FROM_LOG"),
        "review_required_no_approval": check(P, rev["review_status"] == "REVIEW_REQUIRED" and not has_key(rev, "human_review") and "HUMAN_APPROVED" not in json.dumps(rev), "APPROVAL_MARKER_PRESENT"),
        "review_digest_new": check(P, digest != base_digest and digest not in old, "REVIEW_DIGEST_REUSED"),
    }
    src_ids = sorted({x["source_id"] for x in rev["source_references"]} | {e["source_id"] for e in rev["evidence_references"]})
    c["sources_formal_and_enabled"] = check(P, set(src_ids) <= set(EXPECTED_SOURCES) and all(reg.get(x)["enabled"] for x in src_ids), "SOURCE_OUTSIDE_FORMAL_REGISTRY")
    g = full_gate(rev, reg, now)
    block = sorted(k["id"] for k in g["checks"] if k["result"] != "PASSED" and k["severity"] == "BLOCK")
    c["quality_gate_no_block"] = check(P, g["verdict"] != "BLOCK" and not block, "QUALITY_GATE_BLOCK")
    pub = sorted({code for code, _ in RI.publication_refusal(rev, reg)})
    c["publication_gate_refuses"] = check(P, "NO_HUMAN_REVIEW" in pub, "PUBLICATION_GATE_DID_NOT_REFUSE")
    ig_cur = IM.integration_generator_info()
    return {
        "version": v, "kind": "ANALYZED", "update_id": uid, "route": s["route"], "batch": s["batch"],
        "tag_only": rev["source_type"] == "github_tag",
        "manifest": {"path": s["manifest_path"], "file_sha256": sha_file(os.path.join(ROOT, s["manifest_path"])), "manifest_sha256": man["manifest_sha256"],
                     "input_manifest_sha256": man["input_manifest_sha256"], "schema_version": man["schema_version"]},
        "bundle_generator": {"id": gen["id"], "version": gen["version"], "fingerprint_sha256": gen["fingerprint_sha256"], "prompt_version": gen["prompt_version"],
                             "current_fingerprint_sha256": cur["fingerprint_sha256"]},
        "fixed_commit": ch["commit_sha"], "changelog": {"repo": ch["repo"], "path": ch["path"], "blob_sha": ch["blob_sha"], "content_sha256": ch["content_sha256"],
                                                       "raw_file_sha256": ch["raw_file_sha256"], "section_range": ch["extraction"]["section_range"]},
        "input_bundle_sha256": man["input_bundle_sha256"],
        "agent_outputs": {"dual_run_id": outs["dual_run_id"], "A": {"path": ab["A"]["path"], "output_sha256": out_hash["A"], "run_id": agents["A"]["run_id"]},
                          "B": {"path": ab["B"]["path"], "output_sha256": out_hash["B"], "run_id": agents["B"]["run_id"]},
                          "INTEGRATION": {"path": rel(files["INTEGRATION"]), "output_sha256": out_hash["INTEGRATION"], "run_id": agents["INTEGRATION"]["run_id"]},
                          "integration_session_ref": s["integration_session_ref"]},
        "integration_input": {"sha256": outs["integration_input_sha256"], "bound_generator_fingerprint_sha256": outs["integration_generator"]["fingerprint_sha256"],
                              "current_generator_fingerprint_sha256": ig_cur["fingerprint_sha256"],
                              "current_generator_equals_bound": outs["integration_generator"] == ig_cur},
        "base": {"record": rel(base_p), "record_file_sha256": sha_file(base_p), "record_content_sha256": base["content_sha256"], "review_digest": base_digest,
                 "output_sha256": a_base["output_sha256"], "ingest_result": rel(os.path.join(d, "ingest-result.json")), "ingest_gate_verdict": ingest["gate_verdict"]},
        "revised": {"record": rel(rev_p), "record_file_sha256": sha_file(rev_p), "record_content_sha256": rev["content_sha256"], "review_digest": digest,
                    "output_sha256": a_rev["output_sha256"], "change_log": rel(log_p), "edits": len(log["changes"]), "finding_ids": log["finding_ids"],
                    "is_new_analysis": cr["is_new_analysis"], "revision": cr["revision"]},
        "sources_used": src_ids,
        "quality_gate": {"verdict": g["verdict"], "block": block, "failed": sorted(k["id"] for k in g["checks"] if k["result"] != "PASSED"),
                         "failed_detail": [{"id": k["id"], "severity": k["severity"], "detail": k["detail"][:300]} for k in g["checks"] if k["result"] != "PASSED"]},
        "publication_gate": {"refused": "NO_HUMAN_REVIEW" in pub, "codes": pub},
        "checks": c, "problems": P}


def metadata_only_row(v, wp5, inv, reg, old):
    rev_p, log_p = os.path.join(CAND, v, "record.json"), os.path.join(CAND, v, "change-log.json")
    rev, log = rj(rev_p), rj(log_p)
    base_p = os.path.join(ROOT, log["base"]["record_file"])
    base = rj(base_p)
    P = []
    digest = review_digest(rev)
    pub = sorted({code for code, _ in MO.publication_check(rev, None, reg)})
    gate = MO.gate_check(rev, reg)
    c = {
        "base_is_formally_ingested_record": check(P, wp5["status"] == "INGESTED" and wp5["hashes"]["location"] == log["base"]["record_file"]
                                                  and sha_file(base_p) == wp5["hashes"]["record_file_sha256"] == log["base"]["record_file_sha256"]
                                                  and base["content_sha256"] == wp5["hashes"]["content_sha256"] == log["base"]["content_sha256"], "BASE_NOT_THE_INGESTED_RECORD"),
        "contract_valid": check(P, MO.validate_record(rev) == [], "METADATA_ONLY_CONTRACT"),
        "metadata_only_gate_clean": check(P, gate == [], "METADATA_ONLY_GATE_ERRORS"),
        "content_hash_recomputed": check(P, MO.content_hash(rev) == rev["content_sha256"] == log["revised"]["content_sha256"], "RECORD_HASH_MISMATCH"),
        "record_file_matches_log": check(P, sha_file(rev_p) == log["revised"]["record_file_sha256"], "RECORD_FILE_DIFFERS_FROM_LOG"),
        "fixed_commit_consistent": check(P, rev["commit_sha"] == base["commit_sha"] == inv["commit_sha"], "FIXED_COMMIT_DIFFERS"),
        "edited_not_new_analysis": check(P, log["is_new_analysis"] is False and log["reanalysis_run"] is False and rev["analysis_state"] == "NOT_ANALYZED", "EDIT_PRESENTED_AS_NEW_ANALYSIS"),
        "all_changes_logged": check(P, unlogged_changes(base, rev, log) == [], "UNLOGGED_CHANGE"),
        "review_required_no_approval": check(P, rev["review_status"] == "REVIEW_REQUIRED" and not has_key(rev, "human_review") and "HUMAN_APPROVED" not in json.dumps(rev), "APPROVAL_MARKER_PRESENT"),
        "review_digest_new": check(P, digest != review_digest(base) and digest not in old and rev["content_sha256"] not in old, "REVIEW_DIGEST_REUSED"),
        "sources_formal_and_enabled": check(P, rev["official_source"]["source_id"] in EXPECTED_SOURCES and reg.get(rev["official_source"]["source_id"])["enabled"], "SOURCE_OUTSIDE_FORMAL_REGISTRY"),
        "publication_gate_refuses": check(P, "NO_HUMAN_REVIEW" in pub, "PUBLICATION_GATE_DID_NOT_REFUSE"),
    }
    return {"version": v, "kind": "METADATA_ONLY", "update_id": rev["update_id"], "route": "METADATA_ONLY", "tag_only": False,
            "manifest": None, "bundle_generator": None, "input_bundle_sha256": None, "agent_outputs": None, "integration_input": None,
            "not_applicable_note": "Metadata-only: no analysis input, no agent output and no Integration exist for this record, so there is no Input Manifest, bundle or Integration input hash.",
            "fixed_commit": rev["commit_sha"], "release_classification": rev["release_classification"], "github_release_exists": rev["github_release_exists"],
            "base": {"record": rel(base_p), "record_file_sha256": sha_file(base_p), "record_content_sha256": base["content_sha256"], "review_digest": review_digest(base)},
            "revised": {"record": rel(rev_p), "record_file_sha256": sha_file(rev_p), "record_content_sha256": rev["content_sha256"], "review_digest": digest,
                        "change_log": rel(log_p), "edits": len(log["changes"]), "finding_ids": log["finding_ids"], "is_new_analysis": False},
            "sources_used": [rev["official_source"]["source_id"]],
            "quality_gate": {"verdict": "METADATA_ONLY_GATE_CLEAN" if not gate else "METADATA_ONLY_GATE_ERRORS", "block": [list(e) for e in gate], "failed": [], "failed_detail": []},
            "publication_gate": {"refused": "NO_HUMAN_REVIEW" in pub, "codes": pub},
            "checks": c, "problems": P}


def build_offline():
    now = parse_iso(NOW)
    reg = Registry.load(now=now)
    old = earlier_hashes()
    state = {r["version"]: r for r in rj(STATE)["versions"]}
    abi = rj(AB_INDEX)["batches"]
    inv = {c["version"]: c for c in rj(INV_SUMMARY)["candidates"]}
    wp5 = {r["version"]: r for r in rj(WP5)["versions"]}
    rows = []
    for v in sorted(os.listdir(CAND), key=vkey):
        if v in state:
            rows.append(analyzed_row(v, state[v], abi[state[v]["batch"]][v], inv[v], reg, now, old))
        else:
            rows.append(metadata_only_row(v, wp5[v], inv[v], reg, old))
    ids = [r["update_id"] for r in rows]
    digests = [r["revised"]["review_digest"] for r in rows]
    # The registry state at evaluated_at (NOW): a source enabled later (aidlc-pinned-files, 2026-12-14) is not part of this record.
    en = {s["source_id"]: bool(s["enabled"]) and str(s.get("enabled_at") or "") <= NOW[:10] for s in reg.sources("aidlc")}
    summary = {
        "candidates": len(rows), "analyzed": sum(r["kind"] == "ANALYZED" for r in rows), "metadata_only": sum(r["kind"] == "METADATA_ONLY" for r in rows),
        "tag_only": sum(r["tag_only"] for r in rows), "unique_update_ids": len(set(ids)) == len(ids), "unique_review_digests": len(set(digests)) == len(digests),
        "quality_gate_block": [r["version"] for r in rows if r["quality_gate"]["block"]],
        "publication_gate_refused_all": all(r["publication_gate"]["refused"] for r in rows),
        "review_digests_found_in_earlier_evidence": [r["version"] for r in rows if not r["checks"]["review_digest_new"]],
        "integration_generator_changed_since_runs": sorted((r["version"] for r in rows if r["kind"] == "ANALYZED" and not r["integration_input"]["current_generator_equals_bound"]), key=vkey),
        "registry": {"enabled_expected": {k: en.get(k) for k in EXPECTED_SOURCES}, "other_enabled": sorted(k for k, x in en.items() if x and k not in EXPECTED_SOURCES)},
        "problems": ["%s: %s" % (r["version"], p) for r in rows for p in r["problems"]],
        "earlier_hash_tokens_scanned": len(old),
    }
    summary["complete"] = not summary["problems"] and summary["candidates"] == 34 and summary["unique_update_ids"] and summary["unique_review_digests"]
    return {"schema": SCHEMA, "evaluated_at": NOW, "base_generator_commit": BASE_COMMIT,
            "current_generators": {"bundle": IM.generator_info(), "integration": IM.integration_generator_info()},
            "summary": summary, "rows": rows,
            "note": "Offline and deterministic (fixed evaluation time). VERIFIED values are recomputed from committed files. Nothing is approved; HUMAN_APPROVED is never written."}


# ------------------------------------------------------------------------------------------------ live rebuild

_INT_CODE = ("import sys,json,os,shutil,tempfile\nsys.path.insert(0,sys.argv[1])\nfrom adp import dual as DU\nfrom adp import input_manifest as IM\n"
             "bp,man,pa,pb,uid=sys.argv[2:7]\nw=tempfile.mkdtemp()\nos.makedirs(w+'/analysis-input')\nshutil.copy(bp,w+'/analysis-input/'+uid+'.json')\n"
             "shutil.copy(man,w+'/dual-run-manifest.json')\nfor d,p in (('analysis-output-a',pa),('analysis-output-b',pb)):\n"
             "    os.makedirs(w+'/'+d); shutil.copy(p,w+'/'+d+'/'+uid+'.json')\nm=DU.load_manifest(w)\nb=json.load(open(bp))\n"
             "inp,errs=DU.build_integration_input(w,uid,b,m)\nshutil.rmtree(w)\n"
             "print(json.dumps({'sha256':DU.integration_input_sha256(inp) if inp else None,'errors':[str(x)[:120] for x in errs][:3],"
             "'generator':IM.integration_generator_info()}))\n")


def integration_input_with(src, bundle_path, dman_path, a_path, b_path, uid):
    r = subprocess.run([sys.executable, "-c", _INT_CODE, src, bundle_path, dman_path, a_path, b_path, uid], capture_output=True, text=True)
    if r.returncode:
        return {"sha256": None, "errors": [r.stderr.strip().splitlines()[-1][:160] if r.stderr.strip() else "failed"], "generator": None}
    return json.loads(r.stdout)


def build_live(offline):
    from adp import adapters as A
    from adp.package import load_package
    from adp.util import iso, utc_now
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    client = A.GhApiClient(include_headers=True)
    tmp = tempfile.mkdtemp(prefix="adp-ici-live-")
    rows, stopped = [], None
    try:
        old_src = os.path.join(tmp, "base-src")
        os.makedirs(old_src)
        arch = subprocess.run(["git", "-C", ROOT, "archive", BASE_COMMIT, "src", "scripts", "schemas", "packages", "sources.json"],
                              capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", old_src], input=arch, check=True)
        old_src = os.path.join(old_src, "src")
        for r in offline["rows"]:
            if r["kind"] != "ANALYZED":
                continue
            row = {"version": r["version"], "update_id": r["update_id"]}
            if stopped:
                row.update(result="NOT_EXECUTED", reason=stopped)
                rows.append(row)
                continue
            man = rj(os.path.join(ROOT, r["manifest"]["path"]))
            try:
                bundle, rep = IM.rebuild_bundle(man, client, reg, cfg, gate_cfg, now)
            except IM.ManifestError as e:
                row.update(result="REFUSED", code=e.code)
                rows.append(row)
                continue
            except A.AdapterError as e:
                stopped = "stopped after an API error (%s)" % str(e)[:80]
                row.update(result="NOT_EXECUTED", reason=stopped)
                rows.append(row)
                continue
            bp = os.path.join(tmp, r["update_id"] + ".json")
            with open(bp, "w", encoding="utf-8") as f:
                json.dump(bundle, f, ensure_ascii=False)
            d = os.path.dirname(os.path.join(ROOT, r["base"]["record"]))
            args = (bp, os.path.join(d, "dual-run-manifest.json"), os.path.join(ROOT, r["agent_outputs"]["A"]["path"]), os.path.join(ROOT, r["agent_outputs"]["B"]["path"]), r["update_id"])
            at_base = integration_input_with(old_src, *args)
            at_head = integration_input_with(os.path.join(ROOT, "src"), *args)
            os.remove(bp)
            bound = r["integration_input"]["sha256"]
            row.update(result=rep["result"], rebuilt_input_bundle_sha256=rep["rebuilt_input_bundle_sha256"], blob_sha_verified=rep["rebuild"]["blob_sha_verified"],
                       rebuild_fetch_http_status=rep["rebuild"]["rebuild_fetch_http_status"],
                       integration_input={"bound": bound,
                                          "base_commit_generator": {"sha256": at_base["sha256"], "matches_bound": at_base["sha256"] == bound, "errors": at_base["errors"],
                                                                    "fingerprint_sha256": (at_base["generator"] or {}).get("fingerprint_sha256")},
                                          "current_generator": {"sha256": at_head["sha256"], "matches_bound": at_head["sha256"] == bound, "errors": at_head["errors"],
                                                                "fingerprint_sha256": (at_head["generator"] or {}).get("fingerprint_sha256")}})
            rows.append(row)
            time.sleep(1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    done = [x for x in rows if x["result"] == "MATCH"]
    return {"schema": SCHEMA + "#live", "executed_at": iso(now), "base_generator_commit": BASE_COMMIT,
            "method": "adp.input_manifest.rebuild_bundle (registry-scoped Contents API at the pinned commit, blob SHA verified, bundle hash must equal the manifest); "
                      "Integration input rebuilt from the rebuilt bundle and the committed A and B outputs with adp.dual.build_integration_input of the base commit and of the current code",
            "summary": {"analyzed": len(rows), "bundle_match": len(done), "not_executed": sum(x["result"] == "NOT_EXECUTED" for x in rows),
                        "refused": sum(x["result"] == "REFUSED" for x in rows),
                        "integration_input_matches_at_base_commit": sum(x["integration_input"]["base_commit_generator"]["matches_bound"] for x in done),
                        "integration_input_matches_with_current_code": sum(x["integration_input"]["current_generator"]["matches_bound"] for x in done)},
            "rows": rows, "note": "Rebuilt bundles were kept in a temporary directory and deleted. No CHANGELOG text or API response is stored."}


def dump(o):
    return json.dumps(o, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--check", action="store_true", help="fail if the committed offline result differs from a fresh run")
    a = ap.parse_args()
    off = build_offline()
    text = dump(off)
    if a.check:
        same = os.path.exists(OFFLINE) and open(OFFLINE, encoding="utf-8").read() == text
        print("offline result %s; problems: %s" % ("unchanged" if same else "STALE", off["summary"]["problems"] or "none"))
        return 0 if same and off["summary"]["complete"] else 1
    os.makedirs(OUT, exist_ok=True)
    with open(OFFLINE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(json.dumps({k: v for k, v in off["summary"].items() if k != "registry"}, indent=1))
    if a.live:
        live = build_live(off)
        with open(LIVE, "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(live))
        print(json.dumps(live["summary"], indent=1))
    return 0 if off["summary"]["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
