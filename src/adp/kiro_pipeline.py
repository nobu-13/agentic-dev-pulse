"""WP8-A3/A4: the explicit Kiro path from a plan.json to a Run State decision. Connected, but disabled.

Run it only on purpose: `python3 -m adp.kiro_pipeline --plan plan.json --state-root kiro-state/`. Nothing else in the production CLI,
the Scheduled Task or the AI-DLC run reaches this module; the Kiro sources stay enabled:false in sources.json, so mode EXECUTE is refused
until a human enables them (WP8-B). The default mode is DRY_RUN and writes nothing except the files named by --out.

What it adds to the current Run State (adp.run_state.decide, unchanged):
* Kiro identity: package kiro, update ids kiro-*, a state root named kiro-* with the production run state below it (runs/), so no AI-DLC
  state, source or candidate id is read or written.
* Limits: at most MAX_ANALYSES analyses and MAX_DELIVERIES delivery per run, no analysis and no delivery while ANY adp/ PR is open (carried over, as in the main contract),
  NO_UPDATES and incomplete collection give zero AI analysis and zero delivery.
* Prompt generation management: the generation recorded with an earlier analysis of a candidate is compared with the current generation
  (kiro_dryrun.PROMPT_GENERATION, which carries the main generator_contracts generation). A mismatch or a missing record is reported as
  ANALYSIS_PROMPT_GENERATION_STALE. The old analysis is never reused: the candidate is re-targeted to a new content hash bound to the new
  generation, so run-state-decide proposes a new analysis in a new directory. Old artifacts stay untouched and no approval carries over.
  Only candidates of this run's plan are re-targeted (never the published articles), and the cap applies as usual.
No network access, no AI call and no delivery happen here. Delivery is only planned (`delivery`), never executed.
"""
import argparse
import copy
import json
import os
import sys

from . import generator_contracts as GC
from . import kiro_dryrun as DR
from . import kiro_run_state as KRS
from . import limits as LIM
from . import registry as R
from . import run_state as RS
from .registry import Registry
from .util import canonical_json, iso, read_json, sha256_bytes, utc_now, write_json

MODE_DRY_RUN, MODE_EXECUTE = "DRY_RUN", "EXECUTE"
MAX_ANALYSES = 3
MAX_DELIVERIES = 1
PACKAGE = "kiro"
ID_PREFIX = "kiro-"
RUNS_SUBDIR = "runs"
STALE = "ANALYSIS_PROMPT_GENERATION_STALE"
INCOMPLETE_STATUSES = ("INTERRUPTED", "BLOCKED_ACCESS", "BLOCKED_GATE", "BUDGET_EXHAUSTED", "FAILED")


class PipelineError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def current_generation():
    """The prompt generation new analyses are made under. Read at call time so a test or a later generation bump is seen."""
    return DR.PROMPT_GENERATION


def target_hash(content_sha256, generation):
    """The content hash a re-analysis is bound to: the candidate hash and the generation it is analysed under."""
    return sha256_bytes(canonical_json(["kiro-reanalysis", content_sha256, generation]).encode("utf-8"))


def kiro_package_generation():
    """The main-line prompt contract generation inside PROMPT_GENERATION (for the report)."""
    return GC.current_prompt_contract()["generation"]


def _is_todo(c):
    dd = c.get("dedupe") or {}
    return c.get("decision") in ("NEW", "CONTENT_UPDATE") and not dd.get("published") and not dd.get("open_pr") \
        and not dd.get("orphan_branch") and c.get("reason_code") not in ("OPEN_PR_EXISTS", "ORPHAN_BRANCH")


def check_identity(plan):
    if not isinstance(plan, dict) or plan.get("package") != PACKAGE:
        raise PipelineError("PACKAGE_MISMATCH", "the plan is not a %s plan" % PACKAGE)
    cands = plan.get("candidates", [])
    if not isinstance(cands, list):
        raise PipelineError("PLAN_INVALID", "candidates")
    for c in cands:
        uid = c.get("update_id") if isinstance(c, dict) else None
        if not isinstance(uid, str) or not uid.startswith(ID_PREFIX):
            raise PipelineError("ID_NAMESPACE", "candidate id %r is not in the %s namespace" % (uid, ID_PREFIX))


def execute_refusal(registry, now, source_ids=None):
    """None when every Kiro source in scope may be collected, else the first reason. With the shipped sources.json this is SOURCE_DISABLED."""
    srcs = [s for s in registry.sources() if s["package_id"] == PACKAGE and (source_ids is None or s["source_id"] in source_ids)]
    if not srcs:
        return "NO_KIRO_SOURCE"
    for s in srcs:
        ok, code = R.check_stage(s, "collect", now)
        if not ok:
            return code
    return None


def _bind(c, origin, target):
    """Bind a candidate to its run-state target. kiro_origin_content_sha256 is the source-derived hash. When the target differs, content_sha256 is the target (the run-state
    key and the decision's hash) and record_content_sha256 is the hash the record, the branch and the data path keep (the generic name the common CLI reads)."""
    c["kiro_origin_content_sha256"] = origin
    if target != origin:
        c["content_sha256"], c["record_content_sha256"] = target, origin


def _retarget(plan, kstate, runs_root, generation, only=None):
    """(derived plan, stops). Candidates to analyse whose earlier analysis belongs to another generation are bound to a new hash.
    only (WP10, a manual backfill batch): candidates outside the batch are no target of this run, so they are not re-targeted and raise no stop; their stored
    analysis (for example the committed kiro-tag-v0.16.0) stays untouched."""
    gens = (kstate or {}).get("generations", {})
    derived, stops = copy.deepcopy(plan), []
    for c in derived.get("candidates", []):
        if not _is_todo(c) or (only is not None and c["update_id"] not in only):
            continue
        uid, h = c["update_id"], c["content_sha256"]
        rec = gens.get(uid)
        if isinstance(rec, dict) and rec.get("content_sha256") == h:
            recorded, target = rec.get("generation"), rec.get("target_sha256")
            if recorded == generation and isinstance(target, str):
                _bind(c, h, target)
                continue
        else:
            recorded, target = None, None
            try:
                st, probs = RS.read_state(RS.item_dir(runs_root, PACKAGE, uid, h))
            except RS.RunStateError:
                st, probs = None, []
            if st is None and not probs:
                c["kiro_origin_content_sha256"] = h  # nothing stored: a first analysis under the current generation
                continue
            recorded = DR.PROMPT_GENERATION_UNRECORDED  # a stored analysis without a generation record is never read as current
        new = target_hash(h, generation)
        stops.append({"code": STALE, "update_id": uid, "recorded_generation": recorded, "current_generation": generation,
                      "old_content_sha256": h, "proposed_target_sha256": new})
        _bind(c, h, new)
    return derived, stops


EXHAUSTIVE_SCOPES = ("COMPLETE_HISTORY", "INCREMENTAL_REACHED_KNOWN")  # = adp.adapters.EXHAUSTIVE_SCOPES (not imported: allow list; a test pins equality)


def evidence_based():
    """True when packages/kiro/package.json sets per_update_publishability EVIDENCE_BASED (the shipped Kiro setting). Unreadable config means False (the stricter rule)."""
    try:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        return read_json(os.path.join(base, "packages", PACKAGE, "package.json")).get("per_update_publishability") == "EVIDENCE_BASED"
    except (OSError, ValueError, AttributeError):
        return False


def _collection_complete(plan, evidence_based=False):
    """False when the plan itself says a required source or the package did not complete, whatever outcome it reports (no wrong analysis or publication).

    EVIDENCE_BASED (packages/kiro/package.json): a LIMITED scope of a source that was read OK does not stop the run either (INCOMPLETE and every failed or disabled
    required source still do); the update's own evidence is judged later (pinned CHANGELOG section, Quality Gate, Candidate Gate, Human Gate).
    Per division completion: package_state COLLECTION_PARTIAL is accepted only when every REQUIRED source of the plan is OK with an exhaustive scope
    (complete history or incremental up to the known baseline). collection.completeness gives COMPLETE for exactly that case, so the PARTIAL then comes
    only from adp.division downgrading the package for required divisions that have no source (NOT_COVERED). A failed, disabled, truncated or
    incompletely paginated required source still stops the run. This lets the collected division be analyzed; it does not make the package COMPLETE,
    and publication still needs the Quality Gate waiver of a valid scope declaration (adp.kiro_scope.run_gate_scoped)."""
    comp = plan.get("source_completeness")
    req = comp.get("required") if isinstance(comp, dict) else None
    if isinstance(req, list) and any(not isinstance(r, dict) or r.get("status") != "OK" for r in req):
        return False
    state = plan.get("package_state")
    if state in (None, "COMPLETE"):
        return True
    if state != "COLLECTION_PARTIAL" or not isinstance(req, list) or not req:
        return False
    ok_scopes = EXHAUSTIVE_SCOPES + ("LIMITED",) if evidence_based else EXHAUSTIVE_SCOPES  # EVIDENCE_BASED: a LIMITED (for example one tags page) source that was read OK is not a stop; its coverage stays reported as partial
    return all(r.get("scope") is None or r.get("scope") in ok_scopes for r in req)


def _limits(plan, max_analyses=None, only=None):
    """(cap, limits). max_analyses: the ceiling of the cap, MAX_ANALYSES unless a human started a backfill batch (WP10: backfill_kiro.BATCH_MAX at most, and only
    through `kiro-run --backfill-work-dir`). only: the batch ids, put first so that exactly they are this run's targets."""
    lim = plan.get("limits") if isinstance(plan.get("limits"), dict) else {}
    ceiling = max_analyses or MAX_ANALYSES
    cap = lim.get("effective_session_cap")
    cap = min(ceiling, cap) if isinstance(cap, int) and not isinstance(cap, bool) and cap >= 1 else ceiling
    todo = [c["update_id"] for c in plan.get("candidates", []) if c.get("decision") in ("NEW", "CONTENT_UPDATE")]
    first = [u for u in (only or []) if u in todo] if only is not None else [u for u in lim.get("this_run", []) if u in todo]
    if only is not None:
        cap = min(cap, len(first)) or cap
    ordered = first + [u for u in todo if u not in first]
    this_run, carried = LIM.plan_run_split(todo, ordered, cap)
    mx = lim.get("max_updates_per_session")
    return cap, {"effective_session_cap": cap, "effective_session_cap_source": LIM.SCHEDULED_SESSION_CAP,
                 "max_updates_per_session": mx if isinstance(mx, int) and mx >= cap else cap, "this_run": this_run, "carried_over": carried}


CARRY_OPEN_PR = "SHARED_INDEX_OPEN_PR"  # the main contract (run-prompt step 6, delivery_run.CARRY_OPEN_PR)


def _open_adp_branches(branches):
    """Every open PR branch under adp/, whatever package it belongs to: all of them rewrite the shared data/site-data/index.json."""
    return sorted(b for b in (branches or ()) if isinstance(b, str) and b.startswith("adp/"))


def prepare_run(plan, state_root, now, mode=MODE_DRY_RUN, open_pr_branches=(), registry=None, bundle_hashes=None, run_id="kiro-run-1", source_ids=None,
                max_analyses=None, only_ids=None):
    """The Kiro run decision for a plan. Returns a dict: decision (the run-state-decide result for the derived plan), plan (the derived plan the
    decision and run-targets-verify are bound to), stops, analyses, delivery, carried_over, outcome. In DRY_RUN nothing is written.
    source_ids: the Kiro sources in scope for the EXECUTE check (adp.kiro_cli passes the enabled ones, so the WP8-B pilot can enable the Crew sources alone: the
    package validator refuses to enable the official site sources). None keeps the original rule: every Kiro source must pass the collect stage."""
    if mode not in (MODE_DRY_RUN, MODE_EXECUTE):
        raise PipelineError("MODE_INVALID", str(mode))
    check_identity(plan)
    root = KRS.check_root(state_root)
    generation = current_generation()
    if mode == MODE_EXECUTE:
        why = execute_refusal(registry or Registry.load(), now, source_ids)
        if why:
            raise PipelineError("KIRO_EXECUTE_REFUSED", why)
    kstate = KRS.load(root)
    base = {"schema_version": "adp-kiro-pipeline/v1", "package": PACKAGE, "mode": mode, "prompt_generation": generation,
            "executed": {"analysis": False, "delivery": False}, "stops": [], "analyses": [], "delivery": [], "delivery_carried_over": [],
            "carried_over": [], "decision": None, "plan": None}
    findings = []
    if kstate and kstate.get("run_generation") not in (None, generation) and kstate.get("status") in ("IN_PROGRESS", "BATCH_DONE", "INTERRUPTED"):
        # Never only a note: the run either analyses nothing (the early returns below) or re-plans every affected candidate under the current generation.
        findings.append({"code": "RESUME_PROMPT_GENERATION_MISMATCH", "recorded_generation": kstate.get("run_generation"), "current_generation": generation,
                         "action": "NOTHING_ANALYSED_OR_DELIVERED", "replanned_ids": []})
    base["findings"] = findings
    ev = evidence_based()
    if plan.get("outcome") == "NO_UPDATES":
        return dict(base, outcome="NO_UPDATES", reason="NO_UPDATES")
    if (plan.get("outcome") == "COLLECTION_FAILED" and plan.get("package_state") == "COLLECTION_PARTIAL" and _collection_complete(plan, ev)
            and not any(c.get("decision") in ("NEW", "CONTENT_UPDATE") for c in plan.get("candidates", []) if isinstance(c, dict))
            and not (kstate and kstate.get("status") in INCOMPLETE_STATUSES)):
        # plan.derive_outcome never says NO_UPDATES for a package that is not COMPLETE. Here every required source was read in full and only divisions
        # without a source keep the package PARTIAL: nothing new in the collected divisions. The package stays COLLECTION_PARTIAL (not COMPLETE).
        return dict(base, outcome="NO_UPDATES", reason="NO_UPDATES_IN_COLLECTED_DIVISIONS")
    if plan.get("outcome") == "COLLECTION_FAILED" or not _collection_complete(plan, ev) or (kstate and kstate.get("status") in INCOMPLETE_STATUSES):
        return dict(base, outcome="STOPPED", reason="INCOMPLETE_COLLECTION")
    runs_root = os.path.join(root, RUNS_SUBDIR)
    derived, stops = _retarget(plan, kstate, runs_root, generation, set(only_ids) if only_ids is not None else None)
    for f in findings:  # the earlier run's analyses belong to another generation: they are re-targeted (new hash, new directory), never resumed or delivered
        f["action"] = "REPLANNED_UNDER_CURRENT_GENERATION" if stops else "NO_STORED_ANALYSIS_AFFECTED"
        f["replanned_ids"] = sorted(x["update_id"] for x in stops)
    cap, derived["limits"] = _limits(derived, max_analyses, only_ids)
    decision = RS.decide(derived, runs_root, bundle_hashes, open_pr_branches, cap)
    if decision["outcome"] == "AI_ANALYSIS_NEEDED":
        RS.validate_decision(decision, PACKAGE, cap)
    open_adp = _open_adp_branches(open_pr_branches)
    deliver = list(decision["deliver_only"])
    if open_adp:
        # main contract: while any adp/ PR is open nothing is analysed or delivered; every pending id is carried over to a later run.
        pending = sorted(set(decision["analyze_or_resume"]) | set(decision["deliver_only"]) | set(decision["carried_over"]))
        res = dict(base, outcome="NO_AI_ANALYSIS", decision=None, plan=derived, stops=stops, analyses=[], delivery=[],
                   delivery_carried_over=pending, carried_over=pending, open_adp_prs=open_adp, reason="OPEN_PR_CARRY_OVER",
                   carry_reason=CARRY_OPEN_PR)
        if mode == MODE_EXECUTE:
            _save_run(root, kstate, res, derived, plan, generation, now, run_id)
        return res
    send, held = deliver[:MAX_DELIVERIES], deliver[MAX_DELIVERIES:]
    outcome = "STOPPED" if decision["outcome"] == "STOPPED" else decision["outcome"]
    res = dict(base, outcome=outcome, decision=decision, plan=derived, stops=stops, analyses=list(decision["analyze_or_resume"]),
               delivery=send, delivery_carried_over=held, carried_over=decision["carried_over"], open_adp_prs=[], reason=None)
    if mode == MODE_EXECUTE:
        _save_run(root, kstate, res, derived, plan, generation, now, run_id)
    return res


def _save_run(root, kstate, res, derived, plan, generation, now, run_id):
    KRS.acquire_lock(root, run_id, now)
    try:
        st = KRS.load(root) or KRS.new_state(run_id, "kiro-pipeline", now)
        st["run_generation"] = generation
        st["sessions"] = st.get("sessions", 0) + 1
        st["status"] = "IN_PROGRESS" if res["analyses"] else "BATCH_DONE"
        gens = st.setdefault("generations", {})
        for c in derived["candidates"]:
            if c["update_id"] in res["analyses"] and c.get("kiro_origin_content_sha256"):
                gens[c["update_id"]] = {"content_sha256": c["kiro_origin_content_sha256"], "generation": generation,
                                        "target_sha256": c["content_sha256"], "recorded": iso(now)}
        KRS.save(root, st, now)
    finally:
        KRS.release_lock(root, run_id)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="adp.kiro_pipeline", description="Explicit Kiro path: plan.json -> Run State decision (connected, disabled; default DRY_RUN)")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--state-root", required=True, help="a directory named kiro-*; the run state is kept in its runs/ subdirectory")
    ap.add_argument("--mode", choices=(MODE_DRY_RUN, MODE_EXECUTE), default=MODE_DRY_RUN)
    ap.add_argument("--open-pr-branch", action="append", default=[])
    ap.add_argument("--out", help="directory for kiro-run-decision.json and kiro-plan.json (the plan the decision is bound to)")
    a = ap.parse_args(argv)
    try:
        res = prepare_run(read_json(a.plan), a.state_root, utc_now(), a.mode, a.open_pr_branch)
    except (PipelineError, KRS.KiroRunStateError, RS.RunStateError, ValueError, OSError) as e:
        print("kiro-pipeline refused: %s" % e, file=sys.stderr)
        return 2
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        if res["decision"] is not None:
            write_json(os.path.join(a.out, "kiro-run-decision.json"), res["decision"])
            write_json(os.path.join(a.out, "kiro-plan.json"), res["plan"])
        write_json(os.path.join(a.out, "kiro-pipeline.json"), {k: v for k, v in res.items() if k not in ("decision", "plan")})
    print("kiro-pipeline mode=%s outcome=%s analyses=%d delivery=%d stops=%s" % (
        res["mode"], res["outcome"], len(res["analyses"]), len(res["delivery"]), ",".join(sorted({s["code"] for s in res["stops"]})) or "NONE"))
    return 1 if res["stops"] or res["outcome"] == "STOPPED" else 0


if __name__ == "__main__":
    sys.exit(main())
