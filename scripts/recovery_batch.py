#!/usr/bin/env python3
"""Reproducible recovery of one analyzed version: reuse the committed Agent A and B outputs, build the Reproducible Input Manifest, run a NEW
Integration in a role-isolated workspace, ingest through the formal registry with the manifest required.

Stages (one sub-command each; VERSION is e.g. v2.12.0; every stage is repeatable and writes only below WORK or the evidence directory):
  manifest   VERSION  manifest-build from the bundle (--bundle, or the bundle committed in a backfill-readiness wp4 directory), manifest-rebuild
                      from the manifest alone (hash must equal), rebuild report. Writes WORK/manifests and WORK/rebuilt.
  diagnose   VERSION  field-level diff of the integration input built by the generator of --old-generator-src and by the current generator
                      (only hashes and the changed field names are recorded, no brute force). Writes WORK/diagnosis.json.
  prepare    VERSION  dual-prepare with the ORIGINAL dual run id, register the reused A and B outputs (input binding checked by the validator and
                      by input_sha256), dual-integration-prepare, build the integration workspace (WORK/workspaces/integration).
                      The Integration agent writes WORK/workspaces/integration/output/<update_id>.json and runs agent-check.
  finish     VERSION  collect (audit), register the Integration run, bind the manifest, dual-ingest with the manifest required, persist the evidence.
  verify     VERSION  offline: manifest-verify with bindings against WORK/run.
  prepare-new VERSION Route N (new independent Dual-Agent analysis for a version whose old A/B outputs cannot be bound to a manifest-verifiable
                      bundle): analyze-prepare at the pinned commit with the CURRENT generator and the formal registry (Contents API, blob SHA
                      mandatory), manifest-build and manifest-rebuild (hash must reproduce, no check relaxed), dual-prepare with a NEW dual run id,
                      and the role-isolated workspaces of Agent A and Agent B (WORK/workspaces/agent-A, agent-B). Writes no agent output and no
                      old analysis. The Integration workspace is built later (dual-integration-prepare, dual-workspace --stage integration);
                      `finish` and `verify` then work unchanged. Refuses an existing WORK/run.

WORK defaults to /projects/sandbox/adp-recovery-work/<VERSION> (outside the repository). Restored bundles hold CHANGELOG excerpts and stay in WORK.
No model is called. No raw CHANGELOG, API response or credential is written to the evidence directory. Nothing under data/ is written.
"""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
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
from adp.util import iso, read_json, utc_now, write_json  # noqa: E402

_spec = importlib.util.spec_from_file_location("backfill_gate_rerun", os.path.join(HERE, "backfill_gate_rerun.py"))
GR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(GR)

EVID = os.path.join(ROOT, "docs", "evidence", "phase-1")
MATRIX = os.path.join(EVID, "source-registry-activation", "wp1", "reuse-matrix.json")
OUT_ROOT = os.path.join(EVID, "reproducible-recovery")
WORK_ROOT = os.path.normpath(os.path.join(ROOT, "..", "adp-recovery-work"))
DEFAULT_MAX_INPUT_CHARS = 40000


def entry(version):
    for e in read_json(MATRIX)["analyzed"]:
        if e["version"] == version:
            return e
    raise SystemExit("unknown version %s" % version)


def work_dir(a):
    w = os.path.normpath(os.path.abspath(a.work or os.path.join(WORK_ROOT, a.version)))
    if w == ROOT or w.startswith(ROOT + os.sep):
        raise SystemExit("refused: the work directory must be outside the repository")
    return w


def evid_dir(a):
    """Evidence directory; --evidence-dir (a new revision directory, e.g. batches/batch-R1/<version>) keeps older evidence untouched."""
    if getattr(a, "evidence_dir", None):
        d = os.path.normpath(os.path.abspath(a.evidence_dir))
        if not d.startswith(OUT_ROOT + os.sep):
            raise SystemExit("refused: --evidence-dir must be below " + OUT_ROOT)
        return d
    return os.path.join(OUT_ROOT, a.version)


def committed_record(version):
    for v, rp, _ in GR.candidates():
        if v == version:
            return GR.load_record(rp)
    raise SystemExit("no committed record for %s" % version)


def default_bundle(e):
    for c in e["bundle"].get("candidates", []):
        if c.get("matches_manifest_input_sha256"):
            return os.path.join(ROOT, c["path"])
    return None


def cmd_manifest(a):
    e, w, now = entry(a.version), work_dir(a), utc_now()
    uid = e["update_id"]
    bundle_path = a.bundle or default_bundle(e)
    if not bundle_path:
        raise SystemExit("no bundle in the tree for %s: give --bundle (a restored bundle, see recovery_wp1_restore.py)" % a.version)
    reg = Registry.load(now=now)
    bundle = read_json(bundle_path)
    cfg, gate_cfg = load_package(bundle["package"], reg)
    sec = bundle["changelog_section"]
    from adp import pinning as PIN
    client = A.GhApiClient(include_headers=True)
    pf = PIN.fetch_pinned_file(client, reg.get(sec["source_id"]), sec["repo"], sec["path"], sec["commit_sha"],
                               cfg.get("supplement_path_prefixes", []), cfg.get("supplement_paths", []))
    m = IM.build_manifest(bundle, pf, reg, cfg, gate_cfg, a.max_input_chars)
    os.makedirs(os.path.join(w, "manifests"), exist_ok=True)
    mp = os.path.join(w, "manifests", uid + IM.MANIFEST_SUFFIX)
    write_json(mp, m)
    rb, rep = IM.rebuild_bundle(m, client, reg, cfg, gate_cfg, now)  # raises unless the manifest alone reproduces the hash
    os.makedirs(os.path.join(w, "rebuilt"), exist_ok=True)
    write_json(os.path.join(w, "rebuilt", uid + ".json"), rb)
    write_json(os.path.join(w, "rebuild-report.json"), rep)
    print(json.dumps({"update_id": uid, "manifest_input_bundle_sha256": m["input_bundle_sha256"],
                      "rebuilt_input_bundle_sha256": rep["rebuilt_input_bundle_sha256"], "match": rep["rebuilt_input_bundle_sha256"] == m["input_bundle_sha256"]}, indent=1))
    return 0


def agent_dir(e, w, src_dir):
    """Directory with the reused A and B outputs and the original run manifest (a copy of the committed layout)."""
    return {"manifest": os.path.join(ROOT, e["manifest"]), "A": os.path.join(ROOT, e["agent_outputs"]["A"]["check"]["file"]),
            "B": os.path.join(ROOT, e["agent_outputs"]["B"]["check"]["file"]), "INTEGRATION": os.path.join(ROOT, e["agent_outputs"]["INTEGRATION"]["check"]["file"])}


def build_integration_input_in(src, bundle_path, e, dest):
    """Subprocess helper: integration input of the generator at `src` for the restored bundle and the committed A and B outputs."""
    code = ("import sys,json,os,shutil,tempfile\nsys.path.insert(0,sys.argv[1])\nfrom adp import dual as DU\n"
            "bp,man,pa,pb,dest,uid=sys.argv[2:8]\nw=tempfile.mkdtemp()\nos.makedirs(w+'/analysis-input')\nshutil.copy(bp,w+'/analysis-input/'+uid+'.json')\n"
            "shutil.copy(man,w+'/dual-run-manifest.json')\nfor d,p in (('analysis-output-a',pa),('analysis-output-b',pb)):\n"
            "    os.makedirs(w+'/'+d); shutil.copy(p,w+'/'+d+'/'+uid+'.json')\nm=DU.load_manifest(w)\nb=json.load(open(bp))\n"
            "inp,errs=DU.build_integration_input(w,uid,b,m)\nif inp is None: raise SystemExit('refused: %s'%errs[:2])\n"
            "json.dump({'sha256':DU.integration_input_sha256(inp),'input':inp,'ab_errors':errs},open(dest,'w'),sort_keys=True)\nshutil.rmtree(w)\n")
    d = agent_dir(e, None, None)
    r = subprocess.run([sys.executable, "-c", code, src, bundle_path, d["manifest"], d["A"], d["B"], dest, e["update_id"]], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("integration input build failed: %s" % r.stderr[-300:])
    return read_json(dest)


def diff_paths(a, b, p=""):
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted(set(a) | set(b)) for x in (diff_paths(a[k], b[k], p + "/" + k) if k in a and k in b else [p + "/" + k])]
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        return [x for i, (u, v) in enumerate(zip(a, b)) for x in diff_paths(u, v, "%s[%d]" % (p, i))]
    return [] if a == b else [p]


def cmd_diagnose(a):
    e, w = entry(a.version), work_dir(a)
    uid = e["update_id"]
    bp = os.path.join(w, "rebuilt", uid + ".json")
    cur = build_integration_input_in(os.path.join(ROOT, "src"), bp, e, os.path.join(w, "int-current.json"))
    stored = read_json(os.path.join(ROOT, e["agent_outputs"]["INTEGRATION"]["check"]["file"])).get("integration_input_sha256")
    res = {"schema_version": "adp-recovery-integration-diagnosis/v1", "update_id": uid, "stored_integration_input_sha256": stored,
           "current_generator_integration_input_sha256": cur["sha256"], "current_matches_stored": cur["sha256"] == stored,
           "agent_a_b_errors": [x[:140] for x in cur["ab_errors"][:3]], "label": "VERIFIED (offline, rebuilt bundle, committed A and B outputs)"}
    if a.old_generator_src:
        old = build_integration_input_in(os.path.abspath(a.old_generator_src), bp, e, os.path.join(w, "int-old.json"))
        res.update(old_generator_src=os.path.basename(os.path.abspath(a.old_generator_src.rstrip("/").rsplit("/src", 1)[0])) if a.old_generator_src else None,
                   old_generator_integration_input_sha256=old["sha256"], old_matches_stored=old["sha256"] == stored,
                   changed_fields_old_vs_current=diff_paths(old["input"], cur["input"]))
        sc_old = {x["item_id"]: x["text"] for x in old["input"]["semantic_checklist"]}
        sc_new = {x["item_id"]: x["text"] for x in cur["input"]["semantic_checklist"]}
        res["changed_checklist_items"] = {k: {"old": sc_old.get(k), "current": sc_new.get(k)} for k in sorted(set(sc_old) | set(sc_new)) if sc_old.get(k) != sc_new.get(k)}
    write_json(os.path.join(w, "diagnosis.json"), res)
    print(json.dumps({k: res[k] for k in res if k != "changed_checklist_items"}, indent=1))
    return 0


def make_run_dir(w, bundle_path, rec):
    out = os.path.join(w, "run")
    os.makedirs(os.path.join(out, "analysis-input"))
    shutil.copy(bundle_path, os.path.join(out, "analysis-input", os.path.basename(bundle_path)))
    write_json(os.path.join(out, "plan.json"), GR.build_plan(rec))
    return out


def new_bundle_problems(bundle, e):
    """Problems that make a freshly built bundle unusable for Route N: not pinned at the registered fixed commit, no blob SHA, CHANGELOG
    section missing or cut by the input budget, wrong update id, a Release Notes body used, or supplements (not supported by the manifest)."""
    sec = bundle.get("changelog_section") or {}
    prov = bundle.get("provenance") or {}
    out = []
    if bundle.get("update_id") != e["update_id"]:
        out.append("update_id %s differs from %s" % (bundle.get("update_id"), e["update_id"]))
    if prov.get("pin_status") != "PINNED":
        out.append("bundle is not PINNED")
    if prov.get("tag_commit_sha") != e["fixed_commit"] or sec.get("commit_sha") != e["fixed_commit"]:
        out.append("pinned commit differs from the fixed commit %s" % e["fixed_commit"])
    if not sec.get("blob_sha"):
        out.append("no blob SHA")
    if not sec.get("found") or sec.get("truncated") or sec.get("unanalyzed_ranges"):
        out.append("CHANGELOG section missing or not analyzed whole")
    if bundle.get("release_notes_body_used") is not False:
        out.append("Release Notes body used")
    if bundle.get("supplements"):
        out.append("supplements are not supported")
    return out


def cmd_prepare_new(a):
    from adp import cli as CLI
    e, w, now = entry(a.version), work_dir(a), utc_now()
    uid = e["update_id"]
    run = os.path.join(w, "run")
    if os.path.exists(run):
        raise SystemExit("refused: %s exists; a Route N run is built once (use a new --work directory)" % run)
    rc = CLI.main(["analyze-prepare", "--package", "aidlc", "--out", run, "--select", uid, "--max-input-chars", str(a.max_input_chars)])
    if rc:
        raise SystemExit("analyze-prepare failed (exit %s)" % rc)
    bp = os.path.join(run, "analysis-input", uid + ".json")
    bundle = read_json(bp)
    problems = new_bundle_problems(bundle, e)
    if problems:
        raise SystemExit("refused: %s" % "; ".join(problems))
    os.makedirs(os.path.join(w, "bundles"), exist_ok=True)
    shutil.copy(bp, os.path.join(w, "bundles", uid + ".json"))
    a.bundle = bp
    cmd_manifest(a)  # manifest-build, then manifest-rebuild from the manifest alone; raises unless the hash reproduces
    mp = os.path.join(w, "manifests", uid + IM.MANIFEST_SUFFIX)
    m = read_json(mp)
    errs = IM.verify_manifest(m)
    if errs:
        raise SystemExit("manifest-verify FAILED %s" % errs)
    rb = read_json(os.path.join(w, "rebuilt", uid + ".json"))
    man = DU.dual_prepare(run, now)
    ws = WS.prepare_agent_workspaces(run, os.path.join(w, "workspaces"), now)
    res = {"update_id": uid, "version": a.version, "route": "NEW_ANALYSIS", "fixed_commit": e["fixed_commit"],
           "changelog_blob_sha": bundle["changelog_section"]["blob_sha"], "new_input_bundle_sha256": AG.input_sha256(bundle),
           "rebuilt_bundle_sha256": AG.input_sha256(rb), "old_manifest_input_sha256": e["manifest_input_sha256"],
           "differs_from_old_input_sha256": AG.input_sha256(bundle) != e["manifest_input_sha256"], "max_input_chars": a.max_input_chars,
           "release_classification": (bundle.get("release_classification") or {}).get("classification"),
           "dual_run_id": man["dual_run_id"], "manifest_verify": "PASSED",
           "agent_a_workspace": ws["roles"]["A"]["dir"], "agent_b_workspace": ws["roles"]["B"]["dir"]}
    write_json(os.path.join(w, "prepare-new.json"), res)
    print(json.dumps(res, indent=1))
    return 0


def cmd_prepare(a):
    e, w, now = entry(a.version), work_dir(a), utc_now()
    uid = e["update_id"]
    out = make_run_dir(w, os.path.join(w, "rebuilt", uid + ".json"), committed_record(a.version))
    om = read_json(os.path.join(ROOT, e["manifest"]))
    DU.dual_prepare(out, now, om["dual_run_id"])
    for role in ("A", "B"):
        shutil.copy(os.path.join(ROOT, e["agent_outputs"][role]["check"]["file"]), os.path.join(out, DU.ROLE_DIR[role], uid + ".json"))
        DU.register_run(out, role, "COMPLETED", now, om["runs"][role]["session_ref"])
    r = DU.dual_integration_prepare(out, now)
    print(json.dumps(r, indent=1, default=str)[:600])
    print(json.dumps(WS.prepare_integration_workspace(out, os.path.join(w, "workspaces"), now), indent=1))
    return 0


def cmd_finish(a):
    e, w, now = entry(a.version), work_dir(a), utc_now()
    uid = e["update_id"]
    out = os.path.join(w, "run")
    mdir = os.path.join(w, "manifests")
    reg = Registry.load(now=now)
    cfg, gate_cfg = load_package("aidlc", reg)
    print(WS.collect_output(out, os.path.join(w, "workspaces"), "INTEGRATION", []))
    DU.register_run(out, "INTEGRATION", "COMPLETED", now, a.session_ref)
    bm = IM.bind_outputs(read_json(os.path.join(mdir, uid + IM.MANIFEST_SUFFIX)), out)
    write_json(os.path.join(mdir, uid + IM.MANIFEST_SUFFIX), bm)
    problems = IM.require_manifests(mdir, out)
    summary = DU.dual_ingest(reg, cfg, gate_cfg, out, now, input_manifest_dir=mdir)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    gate = read_json(os.path.join(out, "gate-result.json"))
    ev = {"schema_version": "adp-recovery-ingest-result/v1", "version": a.version, "update_id": uid, "accepted": summary["accepted"],
          "gate_verdict": summary["gate_verdict"], "record_status": rec.get("review_status") or rec.get("status"),
          "dual": {k: summary["dual"][k] for k in ("dual_run_id", "refused", "verified", "input_manifest_required")},
          "manifest_problems": problems, "binding_problems": IM.verify_bindings(bm, out), "record_content_sha256": rec["content_sha256"],
          "review_digest": PC.review_digest(rec), "ingested_at": iso(now), "integration_session_ref": a.session_ref, "gate": gate}
    d = evid_dir(a)
    os.makedirs(os.path.join(d, "manifests"), exist_ok=True)
    write_json(os.path.join(d, "ingest-result.json"), ev)
    write_json(os.path.join(d, "manifests", uid + IM.MANIFEST_SUFFIX), bm)
    shutil.copy(os.path.join(out, "dual-run-manifest.json"), os.path.join(d, "dual-run-manifest.json"))
    shutil.copy(os.path.join(out, DU.ROLE_DIR["INTEGRATION"], uid + ".json"), os.path.join(d, "integration-output.json"))
    write_json(os.path.join(d, "record.json"), rec)
    for n in ("rebuild-report.json", "diagnosis.json"):
        if os.path.isfile(os.path.join(w, n)):
            shutil.copy(os.path.join(w, n), os.path.join(d, n))
    print(json.dumps({k: ev[k] for k in ("accepted", "gate_verdict", "record_status", "manifest_problems", "binding_problems", "record_content_sha256")}, indent=1))
    return 0 if summary["accepted"] and not problems and not ev["binding_problems"] and summary["gate_verdict"] != "BLOCK" else 1


def cmd_verify(a):
    e, w = entry(a.version), work_dir(a)
    m = read_json(os.path.join(evid_dir(a), "manifests", e["update_id"] + IM.MANIFEST_SUFFIX))
    errs = IM.verify_manifest(m) + (IM.verify_bindings(m, os.path.join(w, "run")) if os.path.isdir(os.path.join(w, "run")) else [])
    print("manifest-verify %s" % ("FAILED %s" % errs if errs else "PASSED"))
    return 1 if errs else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("manifest", "diagnose", "prepare", "prepare-new", "finish", "verify"):
        p = sub.add_parser(n)
        p.add_argument("version")
        p.add_argument("--work", default=None)
        if n in ("manifest", "prepare-new"):
            p.add_argument("--bundle", default=None)
            p.add_argument("--max-input-chars", type=int, default=DEFAULT_MAX_INPUT_CHARS)
        if n == "diagnose":
            p.add_argument("--old-generator-src", default=None, help="src directory of the generator of e125e2c^ (git archive, with scripts/poc-04d, sources.json, packages, schemas beside it)")
        if n in ("finish", "verify"):
            p.add_argument("--evidence-dir", default=None)
        if n == "finish":
            p.add_argument("--session-ref", required=True)
    a = ap.parse_args(argv)
    return {"manifest": cmd_manifest, "diagnose": cmd_diagnose, "prepare": cmd_prepare, "prepare-new": cmd_prepare_new, "finish": cmd_finish, "verify": cmd_verify}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
