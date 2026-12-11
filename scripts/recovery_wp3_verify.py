#!/usr/bin/env python3
"""WP3 session-loss reproducibility gate (pilot version) for the Reproducible Input Manifest.

Stages (each one is a sub-command; the dedicated verification directory is the only directory this script ever deletes):
  setup     DIR  build the dual run directory of phase 1 from the restored bundle, the manifest and the committed Agent A and B outputs
                 (dual-prepare with the ORIGINAL dual run id, register A and B, build the Integration input, create the Integration workspace)
  finish    DIR  after the Integration agent wrote its output: collect, register, bind the manifest, dual-ingest with the manifest required,
                 persist the evidence of phase 1
  destroy   DIR  delete the dedicated verification directory (refuses any path that is not the dedicated directory)
  phase2    DIR  in a NEW directory: rebuild the bundle from the persisted manifest and the live official source only, compare the hash,
                 re-ingest reusing the persisted Agent outputs, Quality Gate and Review Digest
  negative  DIR  the seven abnormal cases against the real persisted manifest (a copy; nothing persisted is changed)

No model is called. No raw CHANGELOG, API response or credential is written to the evidence directory.
"""
import argparse
import copy
import importlib.util
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))

from adp import adapters as A  # noqa: E402
from adp import agentic as AG  # noqa: E402
from adp import dual as DU  # noqa: E402
from adp import input_manifest as IM  # noqa: E402
from adp import publish_check as PC  # noqa: E402
from adp import workspace as WS  # noqa: E402
from adp.package import load_package  # noqa: E402
from adp.registry import Registry  # noqa: E402
from adp.util import canonical_json, iso, read_json, sha256_text, utc_now, write_json  # noqa: E402

_spec = importlib.util.spec_from_file_location("backfill_gate_rerun", os.path.join(HERE, "backfill_gate_rerun.py"))
GR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(GR)

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
WP3 = os.path.join(EVID, "reproducible-recovery", "wp3")
PILOT = {"version": "v0.1.7", "update_id": "aidlc-release-v0.1.7"}
ORIG = os.path.join(EVID, "backfill-readiness", "backfill", "versions", "v0.1.7")
DEDICATED = os.path.normpath(os.path.join(ROOT, "..", "adp-repro-verify"))
MAX_INPUT_CHARS = 40000
UID = PILOT["update_id"]
MAN_DIR = os.path.join(WP3, "manifests")
RUN_EVID = os.path.join(WP3, "phase1")
INTEG_SESSION = "kiro-subagent-feat002-integration-v0.1.7"


def rj(p):
    return read_json(p)


def check_dir(d):
    d = os.path.normpath(os.path.abspath(d))
    if os.path.dirname(d) != DEDICATED:
        raise SystemExit("refused: %s is not a directory directly inside the dedicated directory %s" % (d, DEDICATED))
    return d


def committed_record():
    r = rj(os.path.join(ORIG, "record.json"))
    return r["record"] if "record" in r and "update_id" not in r else r


def make_run_dir(work, bundle_path, now):
    out = os.path.join(work, "run")
    os.makedirs(os.path.join(out, "analysis-input"))
    shutil.copy(bundle_path, os.path.join(out, "analysis-input", UID + ".json"))
    write_json(os.path.join(out, "plan.json"), GR.build_plan(committed_record()))
    return out


def reuse_agents(out, orig_manifest, agent_files, now):
    """dual-prepare with the ORIGINAL dual run id (the A and B outputs carry its run ids) and register the reused A and B runs."""
    DU.dual_prepare(out, now, orig_manifest["dual_run_id"])
    for role, src in agent_files.items():
        d = os.path.join(out, DU.ROLE_DIR[role])
        shutil.copy(src, os.path.join(d, UID + ".json"))
        DU.register_run(out, role, "COMPLETED", now, orig_manifest["runs"][role]["session_ref"])
    DU.dual_integration_prepare(out, now)


def cmd_setup(a):
    work = check_dir(a.dir)
    now = utc_now()
    os.makedirs(work, exist_ok=True)
    out = make_run_dir(work, a.bundle, now)
    om = rj(os.path.join(ORIG, "dual-run-manifest.json"))
    reuse_agents(out, om, {"A": os.path.join(ORIG, "agent-a-output.json"), "B": os.path.join(ORIG, "agent-b-output.json")}, now)
    print(json.dumps(WS.prepare_integration_workspace(out, os.path.join(work, "workspaces"), now), indent=1))
    return 0


def diff_paths(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted(set(a) | set(b)) for x in (diff_paths(a[k], b[k], p + "/" + k) if k in a and k in b else [p + "/" + k])]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (u, v) in enumerate(zip(a, b)) for x in diff_paths(u, v, "%s[%d]" % (p, i))]
    return [] if a == b else [p]


def evidence_of(out, summary, label):
    rec = rj(os.path.join(out, "run", "updates", UID + ".json"))
    gate = rj(os.path.join(out, "gate-result.json"))
    return {"label": label, "accepted": summary["accepted"], "gate_verdict": summary["gate_verdict"],
            "dual": {k: summary["dual"][k] for k in ("dual_run_id", "refused", "verified", "input_manifest_required")},
            "record_content_sha256": rec["content_sha256"], "record_status": rec.get("review_status") or rec.get("status"),
            "review_digest": PC.review_digest(rec), "gate": gate}, rec


def cmd_finish(a):
    work = check_dir(a.dir)
    now = utc_now()
    out = os.path.join(work, "run")
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    ws = os.path.join(work, "workspaces")
    print(WS.collect_output(out, ws, "INTEGRATION", []))
    DU.register_run(out, "INTEGRATION", "COMPLETED", now, INTEG_SESSION)
    m0 = rj(os.path.join(MAN_DIR, UID + IM.MANIFEST_SUFFIX))
    bm = IM.bind_outputs(m0, out)
    os.makedirs(MAN_DIR, exist_ok=True)
    write_json(os.path.join(MAN_DIR, UID + IM.MANIFEST_SUFFIX), bm)
    problems = IM.require_manifests(MAN_DIR, out)
    summary = DU.dual_ingest(reg, cfg, gate_cfg, out, now, input_manifest_dir=MAN_DIR)
    ev, rec = evidence_of(out, summary, "phase1")
    ev.update(manifest_problems=problems, ingested_at=iso(now), integration_session_ref=INTEG_SESSION)
    os.makedirs(RUN_EVID, exist_ok=True)
    write_json(os.path.join(RUN_EVID, "phase1-result.json"), ev)
    shutil.copy(os.path.join(out, "dual-run-manifest.json"), os.path.join(RUN_EVID, "dual-run-manifest.json"))
    shutil.copy(os.path.join(out, DU.ROLE_DIR["INTEGRATION"], UID + ".json"), os.path.join(RUN_EVID, "integration-output.json"))
    write_json(os.path.join(RUN_EVID, "record.json"), rec)
    print(json.dumps({k: ev[k] for k in ("accepted", "gate_verdict", "manifest_problems", "record_content_sha256")}, indent=1))
    return 0 if summary["accepted"] and not problems else 1


def cmd_destroy(a):
    work = check_dir(a.dir)
    if not os.path.isdir(work):
        raise SystemExit("nothing to delete: %s" % work)
    listing = sorted(os.listdir(work))
    shutil.rmtree(work)
    rec = {"deleted": work, "top_level_entries_before_deletion": listing, "deleted_at": iso(utc_now()), "dedicated_root": DEDICATED,
           "dedicated_root_still_exists": os.path.isdir(DEDICATED), "other_entries_in_dedicated_root": sorted(os.listdir(DEDICATED))}
    os.makedirs(WP3, exist_ok=True)
    write_json(os.path.join(WP3, "destroy-record-%s.json" % os.path.basename(work)), rec)
    print(json.dumps(rec, indent=1))
    return 0


def cmd_phase2(a):
    work = check_dir(a.dir)
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    os.makedirs(work)
    m = rj(os.path.join(MAN_DIR, UID + IM.MANIFEST_SUFFIX))
    client = A.GhApiClient(include_headers=True)
    bundle, rep = IM.rebuild_bundle(m, client, reg, cfg, gate_cfg, now)  # raises on any difference
    bpath = os.path.join(work, "rebuilt-bundle", UID + ".json")
    os.makedirs(os.path.dirname(bpath))
    os.makedirs(os.path.join(WP3, "phase2"), exist_ok=True)
    write_json(bpath, bundle)
    write_json(os.path.join(WP3, "phase2", "rebuild-report.json"), rep)
    out = make_run_dir(work, bpath, now)
    om = rj(os.path.join(RUN_EVID, "dual-run-manifest.json"))
    reuse_agents(out, om, {"A": os.path.join(ORIG, "agent-a-output.json"), "B": os.path.join(ORIG, "agent-b-output.json")}, now)
    # the persisted Integration output of phase 1 is reused only if it binds (its integration_input_sha256 must equal the rebuilt one)
    shutil.copy(os.path.join(RUN_EVID, "integration-output.json"), os.path.join(out, DU.ROLE_DIR["INTEGRATION"], UID + ".json"))
    DU.register_run(out, "INTEGRATION", "COMPLETED", now, om["runs"]["INTEGRATION"]["session_ref"])
    errs = IM.verify_bindings(m, out)
    summary = DU.dual_ingest(reg, cfg, gate_cfg, out, now, input_manifest_dir=MAN_DIR)
    ev, rec = evidence_of(out, summary, "phase2")
    p1 = rj(os.path.join(RUN_EVID, "phase1-result.json"))
    ev.update(rebuilt_input_bundle_sha256=rep["rebuilt_input_bundle_sha256"], manifest_input_bundle_sha256=m["input_bundle_sha256"],
              hash_equals_original=rep["rebuilt_input_bundle_sha256"] == m["input_bundle_sha256"], binding_problems=errs,
              record_content_sha256_equals_phase1=ev["record_content_sha256"] == p1["record_content_sha256"],
              review_digest_equals_phase1=ev["review_digest"] == p1["review_digest"],
              record_equals_phase1_record=canonical_json(rec) == canonical_json(rj(os.path.join(RUN_EVID, "record.json"))),
              record_differences_vs_phase1=diff_paths(rj(os.path.join(RUN_EVID, "record.json")), rec),
              review_digest_equals_phase1_ignoring_ingest_time=PC.review_digest({k: v for k, v in rec.items() if k != "retrieved_at"}) ==
              PC.review_digest({k: v for k, v in rj(os.path.join(RUN_EVID, "record.json")).items() if k != "retrieved_at"}),
              ingest_time_note="record.retrieved_at is the time of the ingest run (a runtime value of each run, never forged); it is the only field that differs, so the whole-record Review Digest differs by that field alone",
              reingested_at=iso(now), integration_reused_from_phase1=True)
    write_json(os.path.join(WP3, "phase2", "phase2-result.json"), ev)
    print(json.dumps({k: ev[k] for k in ("accepted", "gate_verdict", "hash_equals_original", "binding_problems", "record_content_sha256_equals_phase1",
                                         "review_digest_equals_phase1", "record_differences_vs_phase1", "review_digest_equals_phase1_ignoring_ingest_time")}, indent=1))
    return 0 if summary["accepted"] and ev["hash_equals_original"] and not errs and ev["review_digest_equals_phase1_ignoring_ingest_time"] else 1


def cmd_negative(a):
    """Seven abnormal cases against the real manifest. The rebuild fetch is replaced by a recorded-answer client for the cases that need
    another file at the same endpoint (it never leaves the machine and writes nothing); cases that need the real official answer use the live client."""
    work = check_dir(a.dir)
    now = utc_now()
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    base = rj(os.path.join(MAN_DIR, UID + IM.MANIFEST_SUFFIX))
    live = A.GhApiClient(include_headers=True)
    res = []

    def attempt(name, expect, m, client=None, resealed=True, note=""):
        mm = IM.seal(copy.deepcopy(m)) if resealed else m
        try:
            IM.rebuild_bundle(mm, client or live, reg, cfg, gate_cfg, now)
            got, detail = "NO_ERROR", ""
        except IM.ManifestError as e:
            got, detail = e.code, str(e)[:160]
        except (A.AdapterError, ValueError) as e:
            got, detail = "FETCH_REFUSED:%s" % getattr(e, "message_code", type(e).__name__), str(e)[:160]
        res.append({"case": name, "expected": expect, "result": got, "fails_closed": got != "NO_ERROR" and got in expect, "detail": detail,
                    "resealed_manifest": resealed, "note": note})

    ch = lambda m: m["analysis_target"]["changelog"]  # noqa: E731
    # 1 commit mismatch: the commit of the OTHER released version v0.1.8 (a real commit of the same repository), manifest resealed
    other = rj(os.path.join(EVID, "source-registry-activation", "wp1", "reuse-matrix.json"))
    other_commit = next(e["fixed_commit"] for e in other["analyzed"] if e["version"] == "v0.1.8")
    m = copy.deepcopy(base)
    ch(m)["commit_sha"] = other_commit
    attempt("1_commit_mismatch", ("BLOB_SHA_MISMATCH", "EXTRACTION_RANGE_MISMATCH", "SECTION_HASH_MISMATCH"), m,
            note="manifest commit replaced by the real tag commit of v0.1.8; the live Contents API read at that commit returns another file")
    m = copy.deepcopy(base)
    ch(m)["commit_sha"] = "0" * 39 + "1"
    attempt("1b_commit_unknown", ("FETCH_REFUSED:HTTP_ERROR", "FETCH_REFUSED:NOT_FOUND", "FETCH_REFUSED:HTTP_404", "FETCH_REFUSED:AdapterError"), m,
            note="a commit SHA that does not exist at the official repository")
    # 2 blob SHA mismatch
    m = copy.deepcopy(base)
    ch(m)["blob_sha"] = "f" * 40
    attempt("2_blob_sha_mismatch", ("BLOB_SHA_MISMATCH",), m)
    # 3 extraction range change
    m = copy.deepcopy(base)
    ch(m)["extraction"]["section_range"]["last_line"] += 1
    attempt("3_extraction_range_change", ("EXTRACTION_RANGE_MISMATCH",), m)
    m = copy.deepcopy(base)
    ch(m)["extraction"]["section_sha256"] = "1" * 64
    attempt("3b_section_hash_change", ("SECTION_HASH_MISMATCH",), m)
    # 4 generator version mismatch
    m = copy.deepcopy(base)
    m["generator"]["fingerprint_sha256"] = "2" * 64
    attempt("4_generator_fingerprint_mismatch", ("GENERATOR_VERSION_MISMATCH",), m)
    m = copy.deepcopy(base)
    m["generator"]["version"] = "adp-bundle-generator/0"
    attempt("4b_generator_version_label_mismatch", ("GENERATOR_VERSION_MISMATCH",), m)
    # 5 manifest tampering (edited without resealing, and edited then resealed)
    m = copy.deepcopy(base)
    m["input_bundle_sha256"] = "3" * 64
    attempt("5_manifest_tampering_not_resealed", ("MANIFEST_TAMPERED",), m, resealed=False)
    m = copy.deepcopy(base)
    m["original_fetch"]["fetched_at"] = "2030-01-01T00:00:00Z"
    attempt("5b_manifest_tampering_resealed_fetch_time", ("INPUT_BUNDLE_HASH_MISMATCH",), m)
    # 6 and 7 need a dual run directory: a copy of the phase 1 evidence in the (new) dedicated directory
    out = os.path.join(work, "run")
    os.makedirs(os.path.join(out, "analysis-input"))
    rb = IM.rebuild_bundle(base, live, reg, cfg, gate_cfg, now)[0]
    write_json(os.path.join(out, "analysis-input", UID + ".json"), rb)
    write_json(os.path.join(out, "plan.json"), GR.build_plan(committed_record()))
    om = rj(os.path.join(RUN_EVID, "dual-run-manifest.json"))
    reuse_agents(out, om, {"A": os.path.join(ORIG, "agent-a-output.json"), "B": os.path.join(ORIG, "agent-b-output.json")}, now)
    shutil.copy(os.path.join(RUN_EVID, "integration-output.json"), os.path.join(out, DU.ROLE_DIR["INTEGRATION"], UID + ".json"))
    DU.register_run(out, "INTEGRATION", "COMPLETED", now, om["runs"]["INTEGRATION"]["session_ref"])

    def binding(name, expect, m, note=""):
        codes = sorted({c for c, _ in IM.verify_bindings(IM.seal(copy.deepcopy(m)), out)})
        res.append({"case": name, "expected": list(expect), "result": codes, "fails_closed": bool(codes) and set(expect) <= set(codes), "note": note})

    binding("0_control_untouched_run_binds", (), base, "no error expected: the unchanged run must bind")
    res[-1]["fails_closed"] = res[-1]["result"] == []
    pa, pb = (os.path.join(out, DU.ROLE_DIR[r], UID + ".json") for r in ("A", "B"))
    fa, fb = rj(pa), rj(pb)
    write_json(pa, fb)
    write_json(pb, fa)
    binding("6_swapped_agent_outputs", ("OUTPUT_HASH_MISMATCH",), base, "A and B output files exchanged in the run directory")
    write_json(pa, fa)
    write_json(pb, fb)
    m = copy.deepcopy(base)
    m["outputs"]["integration_input_sha256"] = "6" * 64
    binding("7_integration_input_hash_mismatch", ("INTEGRATION_INPUT_HASH_MISMATCH",), m, "manifest integration_input_sha256 replaced (resealed)")
    m = copy.deepcopy(base)
    m["outputs"]["agent_a_output_sha256"], m["outputs"]["agent_b_output_sha256"] = m["outputs"]["agent_b_output_sha256"], m["outputs"]["agent_a_output_sha256"]
    binding("6b_swapped_hashes_in_manifest", ("OUTPUT_HASH_MISMATCH",), m, "A and B output hashes exchanged in the manifest (resealed)")
    out_doc = {"schema_version": "adp-input-manifest-negative-cases/v1", "pilot": PILOT, "run_at": iso(now),
               "manifest_sha256": base["manifest_sha256"], "all_fail_closed": all(r["fails_closed"] for r in res), "cases": res}
    write_json(os.path.join(WP3, "negative-cases.json"), out_doc)
    for r in res:
        print("%-45s %-6s %s" % (r["case"], "OK" if r["fails_closed"] else "FAIL", r["result"] if isinstance(r["result"], str) else ",".join(r["result"])))
    return 0 if out_doc["all_fail_closed"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("setup", "finish", "destroy", "phase2", "negative"):
        p = sub.add_parser(n)
        p.add_argument("dir")
        if n == "setup":
            p.add_argument("--bundle", required=True)
    a = ap.parse_args(argv)
    return {"setup": cmd_setup, "finish": cmd_finish, "destroy": cmd_destroy, "phase2": cmd_phase2, "negative": cmd_negative}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
