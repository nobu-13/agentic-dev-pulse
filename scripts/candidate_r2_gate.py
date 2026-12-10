"""Full Quality Gate run for candidate r2 through the existing analyze-prepare / analyze-ingest mechanism (WP4).

Why this is possible: `adp.gate.run_gate` needs a run directory (plan.json plus updates/*.json). `analyze-ingest` builds that directory from
analysis-input/<id>.json (written by `analyze-prepare`, which reads the pinned release through `gh api` GET) and analysis-output/<id>.json
(here: the r2 analysis output). Nothing is fabricated: the plan comes from a real collection, the records are built by the engine from
the r2 analysis output, and the Gate is the production `run_gate`.

Limits (recorded in twin-comparison.json): the engine builds its own record (new timestamps and input hash), so the Gate ran on a twin of the r2
candidate record, not on the candidate file itself. The twin has the same claims, evidence references and analysis digest. The two plans
(one per release, as in the earlier refinement run) are merged by hand into one plan.json, recomputing counts and outcome with the
engine's own functions; `verify_plan` accepts the merged plan.
Needs network (GitHub REST GET through `gh api`). `--local-enable` enables the package's ELIGIBLE sources in memory only; sources.json is not changed.
"""
import json
import os
import subprocess
import sys

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)

from adp import agentic as AG  # noqa: E402
from adp import plan as P  # noqa: E402

PREPARE = {
    "11.4": ["--select", "aidlc-release-v2.11.4", "--supplement", "core/scopes/aidlc-infra.md@release",
             "--supplement", "core/aidlc-common/stages/operation/environment-provisioning.md@release",
             "--supplement", "docs/guide/05-scopes-and-depth.md@release:69-230", "--supplement", "CHANGELOG.md@release:370-382"],
    "11.5": ["--select", "aidlc-release-v2.11.5", "--supplement", "docs/guide/harnesses/kiro.md@release:640-680",
             "--supplement", "docs/guide/12-cli-commands.md@release:958-975",
             "--supplement", "docs/guide/18-install-and-lifecycle.md@release:1120-1152", "--supplement", "core/tools/aidlc-doctor.ts@release:584-739"],
}


def _cli(args, root):
    env = dict(os.environ, PYTHONPATH=SRC)
    p = subprocess.run([sys.executable, "-m", "adp.cli"] + args, capture_output=True, text=True, env=env, cwd=root)
    return p.returncode, (p.stdout + p.stderr).strip().splitlines()[-3:]


def _jw(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def run(work, r2_detail, r2_out, out_ev):
    root = os.path.dirname(SRC)
    work = os.path.abspath(work)
    if os.path.realpath(work).startswith(os.path.realpath(root) + os.sep):
        raise SystemExit("--gate-run directory must be outside the repository")
    plans, bundles = {}, {}
    for v, extra in PREPARE.items():
        d = os.path.join(work, "prepare-" + v)
        code, tail = _cli(["analyze-prepare", "--package", "aidlc", "--out", d, "--local-enable", "--max-input-chars", "40000"] + extra, root)
        if code != 0:
            raise SystemExit("analyze-prepare %s failed: %s" % (v, tail))
        plans[v] = json.load(open(os.path.join(d, "plan.json"), encoding="utf-8"))
        bundles[v] = json.load(open(os.path.join(d, "analysis-input", "aidlc-release-v2.%s.json" % v), encoding="utf-8"))
    plan = json.loads(json.dumps(plans["11.4"]))
    by5 = {d["update_id"]: d for d in plans["11.5"]["candidates"]}
    plan["candidates"] = [by5[d["update_id"]] if d["update_id"] == "aidlc-release-v2.11.5" else d for d in plan["candidates"]]
    c = plan["counts"]
    for key, dec in (("new", "NEW"), ("content_update", "CONTENT_UPDATE"), ("unchanged", "UNCHANGED"), ("pending", "PENDING"), ("excluded", "EXCLUDED")):
        c[key] = sum(1 for d in plan["candidates"] if d["decision"] == dec)
    c["to_process"] = c["new"] + c["content_update"]
    req = plan["source_completeness"]["required"]
    plan["outcome"] = P.derive_outcome(plan["package_state"], [r["status"] for r in req], c, [r.get("scope") for r in req])
    if P.verify_plan(plan):
        raise SystemExit("merged plan does not verify: %s" % P.verify_plan(plan)[:3])
    run_dir = os.path.join(work, "ingest")
    _jw(os.path.join(run_dir, "plan.json"), plan)
    for v in PREPARE:
        uid = "aidlc-release-v2.%s" % v
        _jw(os.path.join(run_dir, "analysis-input", uid + ".json"), bundles[v])
        out = json.loads(json.dumps(r2_out[v]))
        out["input_sha256"] = AG.input_sha256(bundles[v])  # the output must name the bundle it is ingested against
        _jw(os.path.join(run_dir, "analysis-output", uid + ".json"), out)
    code, tail = _cli(["analyze-ingest", "--package", "aidlc", "--out", run_dir, "--local-enable"], root)
    summary = json.load(open(os.path.join(run_dir, "ingest-summary.json"), encoding="utf-8"))
    gate = json.load(open(os.path.join(run_dir, "gate-result.json"), encoding="utf-8"))
    twins = {}
    for v in PREPARE:
        uid = "aidlc-release-v2.%s" % v
        t = json.load(open(os.path.join(run_dir, "run", "updates", uid + ".json"), encoding="utf-8"))
        r = r2_detail[v]["record"]
        twins[uid] = {
            "claims_equal": t["claims"] == r["claims"], "evidence_references_equal": t["evidence_references"] == r["evidence_references"],
            "summary_title_equal": t["summary"] == r["summary"] and t["title"] == r["title"],
            "analysis_output_sha256_twin": t["source_metadata"]["analysis"].get("output_sha256"),
            "analysis_output_sha256_candidate": r["source_metadata"]["analysis"].get("output_sha256"),
            "top_level_keys_with_different_values": sorted(k for k in set(t) | set(r) if t.get(k) != r.get(k)),
            "source_metadata_keys_with_different_values": sorted(k for k in set(t["source_metadata"]) | set(r["source_metadata"])
                                                                  if t["source_metadata"].get(k) != r["source_metadata"].get(k))}
    gd = os.path.join(out_ev, "gate-run")
    _jw(os.path.join(gd, "gate-result.json"), gate)
    _jw(os.path.join(gd, "ingest-summary.json"), summary)
    _jw(os.path.join(gd, "twin-comparison.json"), {
        "schema_version": "adp-gate-twin/v1", "mechanism": "adp.cli analyze-prepare (gh api GET, per release) + analyze-ingest --local-enable",
        "cli_exit": code, "ingest_tail": tail[-1:], "gate_verdict": gate["verdict"], "gate_reason_codes": gate["reason_codes"],
        "merged_plan": {"counts": plan["counts"], "outcome": plan["outcome"], "package_state": plan["package_state"],
                        "verify_plan": "no errors", "note": "two per-release plans merged; counts and outcome recomputed with adp.plan"},
        "twins": twins, "remote_writes": summary.get("remote_writes"), "sources_json_changed": False,
        "limit": "The Gate ran on records the engine built from the r2 analysis output (twins), not on the candidate file. See twins for the differences."})
    print("gate run: exit=%s verdict=%s reason_codes=%s" % (code, gate["verdict"], gate["reason_codes"]))
