"""WP8-A final, Track B: the explicit Kiro entry of the common CLI (`python3 -m adp.cli kiro-run`). Connected, but disabled.

adp.cli imports this module lazily, only inside the kiro-run branch (and the package=kiro branch of run-targets-verify). No default AI-DLC
command imports a kiro_* module (tests/adp/test_adp_kiro_cli_isolation.py proves it in a clean subprocess).

kiro-run chains the shared steps for package kiro, offline and from files: plan.json -> Decision (adp.kiro_pipeline.prepare_run, which uses
run_state.decide) -> Permission Gate -> analysis input per target -> run-targets-verify (the shared cli check plus `extra_target_checks`)
-> delivery plan (Draft PR, dry run only). No model is called and nothing is written to a remote. Default mode DRY_RUN; EXECUTE is refused
while a Kiro source is disabled (the shipped state). Seams for the Agent/Delivery flow: `write_analysis_inputs` (bundle builder) and `write_delivery_plan`.
Exit codes: 0 ok (including NO_UPDATES and a carry-over), 1 stopped (stop code, permission refusal, targets mismatch), 2 invalid input or refused EXECUTE.
"""
import argparse
import json
import os
import sys

from . import kiro_pipeline as KP
from . import kiro_run_state as KRS
from . import limits as LIM
from . import permission_gate as PG
from . import run_state as RS
from .registry import Registry
from .util import read_json, utc_now, write_json

PERMISSION_REFUSED = "PERMISSION_REFUSED"


def scope_source_ids(plan, registry):
    """Kiro sources in scope: the plan's own source_ids (all must be Kiro sources) or every Kiro source of the registry."""
    kiro = sorted(s["source_id"] for s in registry.sources() if s["package_id"] == KP.PACKAGE)
    named = plan.get("source_ids")
    if isinstance(named, list) and named:
        if not all(isinstance(i, str) and i in kiro for i in named):
            raise KP.PipelineError("SOURCE_NOT_KIRO", "plan.source_ids names a source that is not a Kiro source")
        return sorted(set(named))
    return kiro


def permission_refusals(source_ids, stage, registry, now):
    """[{source_id, stage, code}] for each source the Permission Gate does not PERMIT for the stage. Empty scope is a refusal."""
    if not source_ids:
        return [{"source_id": None, "stage": stage, "code": "NO_KIRO_SOURCE"}]
    out = []
    for sid in source_ids:
        d = PG.permit(sid, stage, registry, now)
        if not d:
            out.append({"source_id": sid, "stage": stage, "code": d.code})
    return out


def extra_target_checks(decision, plan, targets):
    """Kiro-only problems for run-targets-verify: id namespace, at most MAX_ANALYSES targets, and the origin hash kept apart from the target hash.
    The target hash of a re-analysis must equal target_hash(origin, current generation); a candidate without an origin is its own target."""
    problems = []
    ids = sorted(set(targets["analyze"]) | set(targets["resume"]))
    for uid in ids:
        if not uid.startswith(KP.ID_PREFIX):
            problems.append("%s is not in the %s namespace" % (uid, KP.ID_PREFIX))
    if len(ids) > KP.MAX_ANALYSES:
        problems.append("%d targets exceed the Kiro maximum %d" % (len(ids), KP.MAX_ANALYSES))
    by_id = {c.get("update_id"): c for c in plan.get("candidates") or [] if isinstance(c, dict)}
    for uid in ids:
        c = by_id.get(uid) or {}
        origin = c.get("kiro_origin_content_sha256")
        if origin is not None and origin != c.get("content_sha256") and c.get("content_sha256") != KP.target_hash(origin, KP.current_generation()):
            problems.append("%s: the target hash is not bound to its origin hash and the current prompt generation" % uid)
    return problems


def _bundle(c, generation):
    return {"schema_version": "adp-kiro-analysis-input-prepare/v1", "package": KP.PACKAGE, "update_id": c["update_id"],
            "prompt_generation": generation, "origin_content_sha256": c.get("kiro_origin_content_sha256", c["content_sha256"]),
            "candidate": c}


def write_analysis_inputs(derived, decision, out_dir, generation):
    """analysis-input/<id>.json for ANALYZE items under out/analyze and for RESUME items under out/resume/<id>/analysis-input. Seam: the real bundle
    builder replaces _bundle. Returns {"analyze": [...], "resume": [...]}."""
    by_id = {c["update_id"]: c for c in derived["candidates"]}
    done = {"analyze": [], "resume": []}
    for it in decision["items"]:
        if not it["needs_ai"]:
            continue
        kind = "analyze" if it["action"] == "ANALYZE" else "resume"
        uid = it["update_id"]
        d = os.path.join(out_dir, "analyze", "analysis-input") if kind == "analyze" else os.path.join(out_dir, "resume", uid, "analysis-input")
        os.makedirs(d, exist_ok=True)
        write_json(os.path.join(d, uid + ".json"), _bundle(by_id[uid], generation))
        done[kind].append(uid)
    return done


def write_delivery_plan(ids, out_dir):
    """Dry-run delivery plan: at most MAX_DELIVERIES Draft PR, never executed here. Seam for the Delivery flow."""
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "kiro-delivery-plan.json"), {
        "schema_version": "adp-kiro-delivery-plan/v1", "package": KP.PACKAGE, "mode": "DRY_RUN", "draft_pr": True,
        "requires_permission": PG.STAGE_PUBLISH, "update_ids": ids})


def run(a, verify_targets, registry=None, now=None):
    """verify_targets: the cli run-targets-verify function (Namespace -> exit code). registry/now: injected by tests."""
    now = now or utc_now()
    try:
        registry = registry or Registry.load(now=now)
        plan = read_json(a.plan)
        cap = LIM.cap_from_definition(read_json(a.scheduled_definition), KP.PACKAGE, KP.MAX_ANALYSES)
        KP.check_identity(plan)
        lim = plan.get("limits")
        if isinstance(lim, dict) and lim.get("effective_session_cap") not in (None, cap):
            raise KP.PipelineError("CAP_MISMATCH", "plan cap %r, definition %r" % (lim.get("effective_session_cap"), cap))
        plan = dict(plan, limits=dict(lim if isinstance(lim, dict) else {}, effective_session_cap=cap))
        scope = scope_source_ids(plan, registry)
        res = KP.prepare_run(plan, a.state_root, now, a.mode, a.open_pr_branch, registry)
    except (KP.PipelineError, KRS.KiroRunStateError, RS.RunStateError, ValueError, OSError) as e:
        print("kiro-run refused: %s" % e, file=sys.stderr)
        return 2
    stops = list(res["stops"])
    refusals = []
    if res["analyses"]:
        refusals += permission_refusals(scope, PG.STAGE_PROCESS, registry, now)
    if res["delivery"]:
        refusals += permission_refusals(scope, PG.STAGE_PUBLISH, registry, now)  # a Draft PR is a publication step
    stop_codes = {s["code"] for s in stops}
    if refusals:
        stop_codes.add(PERMISSION_REFUSED)
        denied = {r["stage"] for r in refusals}
        if PG.STAGE_PROCESS in denied:
            res["analyses"] = []
        if PG.STAGE_PUBLISH in denied:
            res["delivery_carried_over"] = res["delivery_carried_over"] + res["delivery"]
            res["delivery"] = []
    os.makedirs(a.out, exist_ok=True)
    rc = 1 if stop_codes or res["outcome"] == "STOPPED" else 0
    if res["decision"] is not None:
        write_json(os.path.join(a.out, "kiro-run-decision.json"), res["decision"])
        write_json(os.path.join(a.out, "kiro-plan.json"), res["plan"])
    elif res["plan"] is not None:
        write_json(os.path.join(a.out, "kiro-plan.json"), res["plan"])
    prepared = {"analyze": [], "resume": []}
    if res["decision"] is not None and res["analyses"]:
        prepared = write_analysis_inputs(res["plan"], res["decision"], a.out, res["prompt_generation"])
        ns = argparse.Namespace(decision=os.path.join(a.out, "kiro-run-decision.json"), plan=os.path.join(a.out, "kiro-plan.json"),
                                scheduled_definition=a.scheduled_definition, analyze_dir=os.path.join(a.out, "analyze"),
                                resume_root=os.path.join(a.out, "resume") if prepared["resume"] else None)
        if verify_targets(ns) != 0:
            stop_codes.add("TARGETS_VERIFY_FAILED")
            rc = 1
    if res["delivery"]:
        write_delivery_plan(res["delivery"], a.out)
    report = {k: v for k, v in res.items() if k not in ("decision", "plan")}
    report.update(analyses=res["analyses"], delivery=res["delivery"], permission_refusals=refusals, stop_codes=sorted(stop_codes),
                  prepared=prepared, scope_source_ids=scope)
    write_json(os.path.join(a.out, "kiro-run.json"), report)
    print("kiro-run mode=%s outcome=%s analyses=%d delivery=%d stops=%s" % (
        res["mode"], res["outcome"], len(res["analyses"]), len(res["delivery"]), ",".join(sorted(stop_codes)) or "NONE"))
    return rc
