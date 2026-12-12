#!/usr/bin/env python3
"""Final publication readiness WP1 and WP2: version-aware integration verification and reproducibility of the 34 revised candidates.

Builds on scripts/integrated_wp7_verify.py (the 10 provenance checks per candidate) and adds, per analyzed candidate:
  generation-time contract   the generator generation the manifest names is registered in adp.generator_contracts, pinned to a git commit and
                             reproducible from this code (bound Integration generator fingerprint -> registry entry, status LEGACY or CURRENT)
  persisted artifacts        every file that a rebuild needs exists and is tracked by git (manifest, Agent A and B outputs, Integration output,
                             dual run manifest, base record, ingest result, revised record, change log)
  latest publication quality the full Quality Gate (latest rule set, content review on) has BLOCK 0 and the Publication Gate refuses the candidate
and, per Metadata-only candidate, the unanalyzed reason, Version, Tag, Commit, release class, Source Registry, Record Hash and Review Digest.

--live (needs the network, no model): in a NEW empty work directory created by this run (nothing from an earlier session is assumed) the Input
Bundle of every analyzed candidate is rebuilt from its persisted manifest and the official source at the pinned commit, the dual run directory is
assembled from the persisted outputs, and adp.input_manifest.verify_bindings is run twice: strict (latest contract, as for a new analysis; a
legacy generation must be refused) and with the generation-time contract (must pass). For one candidate the Integration input is also rebuilt under
the CURRENT contract to show that the latest generator is deterministic. The work directory is deleted and only hashes and status words are written.

Usage: python3 scripts/final_publication_verify.py [--live] [--check]
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import dual as DU  # noqa: E402
from adp import generator_contracts as GC  # noqa: E402
from adp import input_manifest as IM  # noqa: E402

_spec = importlib.util.spec_from_file_location("integrated_wp7_verify", os.path.join(HERE, "integrated_wp7_verify.py"))
W7 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(W7)

FPR = os.path.join(W7.EVID, "final-publication-readiness")
OUT = os.path.join(W7.EVID, "final-publication-readiness", "wp1-wp2")
OFFLINE = os.path.join(OUT, "offline-verification.json")
LIVE = os.path.join(OUT, "live-reproducibility.json")
SCHEMA = "adp-final-publication-wp1-wp2/v1"
LABELS = {"VERIFIED": "recomputed or executed in this run", "REPORTED": "stated by an earlier artifact, not recomputed here",
          "INFERENCE": "derived from verified facts, not measured", "UNKNOWN": "cannot be determined from the persisted evidence",
          "NOT_EXECUTED": "deliberately not run", "NOT_MEASURED": "no measurement exists"}


def tracked():
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "docs/evidence"], capture_output=True, text=True, check=True).stdout.split("\n")
    return set(out)


def persisted(row, T):
    d = os.path.dirname(row["base"]["record"])
    files = {"manifest": row["manifest"]["path"], "agent_a_output": row["agent_outputs"]["A"]["path"], "agent_b_output": row["agent_outputs"]["B"]["path"],
             "integration_output": row["agent_outputs"]["INTEGRATION"]["path"], "dual_run_manifest": d + "/dual-run-manifest.json",
             "base_record": row["base"]["record"], "ingest_result": row["base"]["ingest_result"], "revised_record": row["revised"]["record"],
             "change_log": row["revised"]["change_log"]}
    missing = sorted(k for k, p in files.items() if not os.path.isfile(os.path.join(ROOT, p)) or p not in T)
    return {"files": files, "missing_or_untracked": missing, "all_persisted": not missing}


def contract_of(row):
    fp = row["integration_input"]["bound_generator_fingerprint_sha256"]
    e = GC.lookup_integration(fp)
    man = W7.rj(os.path.join(ROOT, row["manifest"]["path"]))
    bg = GC.bundle_generation(man["generator"])
    try:
        if e:
            GC.contract_params(e)
        reproducible = e is not None
    except GC.ContractError:
        reproducible = False
    return {"integration_generation": e["generation"] if e else None, "integration_status": e["status"] if e else None,
            "generating_commit": e["commit"] if e else None, "bound_fingerprint_sha256": fp, "contract_reproducible_from_code": reproducible,
            "bundle_generation": bg["generation"] if bg else None, "bundle_generator_commit": bg["commit"] if bg else None,
            "prompt_version": man["generator"]["prompt_version"], "input_schema": man["generator"]["input_schema"]}


def negative_cases():
    """Executed refusals (VERIFIED): the registry rejects each case; nothing is relaxed."""
    res = {}

    def refused(name, fn, code):
        try:
            fn()
            res[name] = {"refused": False, "expected_code": code}
        except GC.ContractError as e:
            res[name] = {"refused": e.code == code, "code": e.code, "expected_code": code}
    refused("unknown_generator", lambda: GC.resolve_integration("e" * 64, True), "UNKNOWN_GENERATOR")
    refused("legacy_on_the_new_analysis_path", lambda: GC.resolve_integration(GC.GENERATIONS[0]["integration_fingerprint_sha256"], False), "LEGACY_GENERATOR_NOT_ALLOWED")
    refused("older_gate_version", lambda: GC.require_latest_quality_gate(gate_version="adp-gate/1"), "QUALITY_GATE_DOWNGRADE")
    refused("content_review_off", lambda: GC.require_latest_quality_gate(content_review=False), "QUALITY_GATE_DOWNGRADE")
    refused("older_gate_ruleset", lambda: GC.require_latest_quality_gate(ruleset_sha256="f" * 64), "QUALITY_GATE_DOWNGRADE")
    return res


def build_offline():
    base = W7.build_offline()
    T = tracked()
    rows = []
    for r in base["rows"]:
        x = {"version": r["version"], "kind": r["kind"], "update_id": r["update_id"], "wp7_checks": r["checks"], "wp7_problems": r["problems"],
             "fixed_commit": r["fixed_commit"], "quality_gate": {"verdict": r["quality_gate"]["verdict"], "block": r["quality_gate"]["block"]},
             "publication_gate": r["publication_gate"], "base_record_content_sha256": r["base"]["record_content_sha256"],
             "revised_record_content_sha256": r["revised"]["record_content_sha256"], "revised_review_digest": r["revised"]["review_digest"],
             "is_new_analysis": r["revised"]["is_new_analysis"], "edits": r["revised"]["edits"], "sources_used": r["sources_used"]}
        if r["kind"] == "ANALYZED":
            x.update(changelog_blob_sha=r["changelog"]["blob_sha"], input_bundle_sha256=r["input_bundle_sha256"], manifest_sha256=r["manifest"]["manifest_sha256"],
                     agent_a_output_sha256=r["agent_outputs"]["A"]["output_sha256"], agent_b_output_sha256=r["agent_outputs"]["B"]["output_sha256"],
                     integration_output_sha256=r["agent_outputs"]["INTEGRATION"]["output_sha256"], integration_input_sha256=r["integration_input"]["sha256"],
                     generation_time_contract=contract_of(r), persisted_artifacts=persisted(r, T), tag_only=r["tag_only"])
        else:
            rec = W7.rj(os.path.join(ROOT, r["revised"]["record"]))
            x.update(unanalyzed_reason=rec.get("reason_not_analyzable"), analysis_state=rec["analysis_state"], version_field=rec.get("version"),
                     official_source_url=rec["official_source"]["url"], tag_in_url_equals_version=rec["official_source"]["url"].endswith("/tag/" + rec["version"]), commit_sha=rec["commit_sha"], release_classification=rec["release_classification"],
                     github_release_exists=rec["github_release_exists"], source_id=rec["official_source"]["source_id"])
        rows.append(x)
    an = [x for x in rows if x["kind"] == "ANALYZED"]
    mo = [x for x in rows if x["kind"] == "METADATA_ONLY"]
    neg = negative_cases()
    summary = {
        "candidates": len(rows), "analyzed": len(an), "metadata_only": len(mo),
        "wp7_problems": sorted("%s: %s" % (x["version"], p) for x in rows for p in x["wp7_problems"]),
        "quality_gate_block_candidates": [x["version"] for x in rows if x["quality_gate"]["block"]],
        "publication_gate_refuses_all": all(x["publication_gate"]["refused"] for x in rows),
        "generation_time_contract_registered": sum(1 for x in an if x["generation_time_contract"]["contract_reproducible_from_code"]),
        "integration_generations": sorted({x["generation_time_contract"]["integration_generation"] for x in an}),
        "persisted_artifacts_complete": sum(1 for x in an if x["persisted_artifacts"]["all_persisted"]),
        "none_is_new_analysis": all(x["is_new_analysis"] is False for x in rows),
        "current_integration_generation": GC.current_integration()["generation"],
        "latest_quality_gate": GC.require_latest_quality_gate(),
        "negative_cases": neg, "negative_cases_all_refused": all(v["refused"] for v in neg.values()),
    }
    summary["complete"] = (not summary["wp7_problems"] and not summary["quality_gate_block_candidates"] and summary["publication_gate_refuses_all"]
                           and summary["candidates"] == 34 and summary["analyzed"] == 27 and summary["metadata_only"] == 7
                           and summary["generation_time_contract_registered"] == 27 and summary["persisted_artifacts_complete"] == 27
                           and summary["none_is_new_analysis"] and summary["negative_cases_all_refused"])
    return {"schema": SCHEMA, "evaluated_at": W7.NOW, "labels": LABELS, "summary": summary, "rows": rows,
            "note": "Offline and deterministic. HUMAN_APPROVED is never written; nothing is registered in data/site-data; no model is called."}


def assemble_run(work, row, man, bundle):
    """Dual run directory from persisted files only (in an empty directory): rebuilt bundle, committed A, B and Integration outputs, dual manifest."""
    uid = row["update_id"]
    out = os.path.join(work, "run")
    for d in ("analysis-input", DU.ROLE_DIR["A"], DU.ROLE_DIR["B"], DU.ROLE_DIR["INTEGRATION"]):
        os.makedirs(os.path.join(out, d))
    with open(os.path.join(out, "analysis-input", uid + ".json"), "w", encoding="utf-8") as f:
        json.dump(bundle, f, ensure_ascii=False)
    p = row["persisted_artifacts"]["files"]
    shutil.copy(os.path.join(ROOT, p["dual_run_manifest"]), os.path.join(out, "dual-run-manifest.json"))
    for role, key in (("A", "agent_a_output"), ("B", "agent_b_output"), ("INTEGRATION", "integration_output")):
        shutil.copy(os.path.join(ROOT, p[key]), os.path.join(out, DU.ROLE_DIR[role], uid + ".json"))
    return out


def build_live(off):
    from adp import adapters as A
    from adp.package import load_package
    from adp.registry import Registry
    from adp.util import iso, utc_now
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    client = A.GhApiClient(include_headers=True)
    work = tempfile.mkdtemp(prefix="adp-final-repro-")
    start_entries = sorted(os.listdir(work))
    rows, stopped, cur_demo = [], None, None
    try:
        for r in [x for x in off["rows"] if x["kind"] == "ANALYZED"]:
            v, uid = r["version"], r["update_id"]
            row = {"version": v, "update_id": uid, "integration_generation": r["generation_time_contract"]["integration_generation"]}
            if stopped:
                row.update(result="NOT_EXECUTED", reason=stopped)
                rows.append(row)
                continue
            man = W7.rj(os.path.join(ROOT, r["persisted_artifacts"]["files"]["manifest"]))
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
            sub = os.path.join(work, v)
            os.makedirs(sub)
            out = assemble_run(sub, r, man, bundle)
            strict = sorted({c for c, _ in IM.verify_bindings(man, out)})
            gen_time = IM.verify_bindings(man, out, allow_legacy=True)
            row.update(result="MATCH", rebuilt_input_bundle_sha256=rep["rebuilt_input_bundle_sha256"], blob_sha_verified=rep["rebuild"]["blob_sha_verified"],
                       rebuild_fetch_http_status=rep["rebuild"]["rebuild_fetch_http_status"],
                       strict_latest_contract_codes=strict, generation_time_contract_problems=[list(e) for e in gen_time],
                       generation_time_contract_verified=not gen_time)
            if cur_demo is None:
                man_run = DU.load_manifest(out)
                a, b = DU.verify_agents(out, uid, bundle, man_run)[:2]
                i1, e1 = DU.build_integration_input(out, uid, bundle, man_run)
                i2, e2 = DU.build_integration_input(out, uid, bundle, man_run)
                cur_demo = {"version": v, "generation": GC.current_integration()["generation"], "integration_input_sha256": DU.integration_input_sha256(i1) if i1 else None,
                            "repeat_equal": bool(i1 and i2 and DU.integration_input_sha256(i1) == DU.integration_input_sha256(i2)), "errors": [str(x)[:100] for x in e1],
                            "bound_generation_1_sha256": man["outputs"]["integration_input_sha256"],
                            "differs_from_generation_1": bool(i1 and DU.integration_input_sha256(i1) != man["outputs"]["integration_input_sha256"]),
                            "integration_output_for_it": "NOT_EXECUTED (needs a new Integration agent run, which is out of scope)"}
            shutil.rmtree(sub)
            rows.append(row)
            time.sleep(1)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    done = [x for x in rows if x["result"] == "MATCH"]
    return {"schema": SCHEMA + "#live", "executed_at": iso(now), "work_dir_empty_at_start": start_entries == [], "work_dir_deleted": not os.path.exists(work),
            "method": "empty mktemp work directory; Input Bundle rebuilt from the persisted manifest and the official source at the pinned commit "
                      "(adp.input_manifest.rebuild_bundle); dual run assembled from persisted outputs; verify_bindings strict and with the generation-time contract",
            "summary": {"analyzed": len(rows), "bundle_match": len(done), "refused": sum(x["result"] == "REFUSED" for x in rows),
                        "not_executed": sum(x["result"] == "NOT_EXECUTED" for x in rows),
                        "generation_time_contract_verified": sum(x.get("generation_time_contract_verified", False) for x in done),
                        "strict_latest_contract_refuses_legacy": sum("INTEGRATION_GENERATOR_MISMATCH" in x["strict_latest_contract_codes"] for x in done)},
            "current_generation_demo": cur_demo, "rows": rows,
            "note": "Rebuilt bundles were kept only in the temporary directory and deleted. No CHANGELOG text or API response is stored."}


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
        print("offline result %s; complete: %s" % ("unchanged" if same else "STALE", off["summary"]["complete"]))
        return 0 if same and off["summary"]["complete"] else 1
    os.makedirs(OUT, exist_ok=True)
    with open(OFFLINE, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print(json.dumps({k: v for k, v in off["summary"].items() if k != "negative_cases"}, indent=1))
    if a.live:
        live = build_live(off)
        with open(LIVE, "w", encoding="utf-8", newline="\n") as f:
            f.write(dump(live))
        print(json.dumps(live["summary"], indent=1))
        print(json.dumps(live["current_generation_demo"], indent=1))
    return 0 if off["summary"]["complete"] else 1


if __name__ == "__main__":
    sys.exit(main())
