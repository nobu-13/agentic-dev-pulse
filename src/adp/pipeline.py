"""One package run: collect, plan, build records, Quality Gate, delivery dry run, ops log, metrics, site data.

Never writes to a remote. Delivery is always dry_run=True here. Private text lives in a temp dir outside the repo.
"""
import copy
import json
import os

from . import adapters as A
from . import aggregation as AGGR
from . import analysis as AN
from . import candidate_gate as CG
from . import collection as C
from . import delivery as D
from . import division as DV
from . import gate as G
from . import identity as ID
from . import limits as LIM
from . import metrics as M
from . import oplog as O
from . import plan as P
from . import sitedata as S
from .registry import Registry
from .remote_state import select_heads
from .util import branch_name, iso, write_json


def local_enable(reg_doc, package_id, now, who="adp-local-dry-run"):
    """In-memory only: enable ELIGIBLE GitHub API sources of a package for a local run. Never written to sources.json.
    The result is marked as an override by the caller in the run summary."""
    doc = copy.deepcopy(reg_doc)
    enabled = []
    for s in doc["sources"]:
        if s["package_id"] == package_id and s["eligibility_status"] == "ELIGIBLE" and s["method"] == "GITHUB_API":
            s.update(enabled=True, enabled_by=who, enabled_at=iso(now)[:10], verified_by=who, verified_at=iso(now)[:10])
            enabled.append(s["source_id"])
    return Registry(doc, now), enabled


def github_adapters(reg, package_id, client, mode="initial", max_pages=10, known_ids=None, per_page=100, tag_pages=None):
    """mode initial reads all pages up to max_pages; incremental stops at the first page with a known published item
    (releases only). tag_pages caps the tags source (the first Pilot of a package passes 1: latest page only). Costs: initial is about pages x sources requests, incremental is usually 1 page per source."""
    return {s["source_id"]: A.GitHubAdapter(client, mode, max_pages, known_ids, per_page, tag_pages)
            for s in reg.sources(package_id) if s["method"] == "GITHUB_API"}


def _changelog(col, cfg):
    for m in col.candidates:
        c = m.candidate
        if c.kind == "file" and c.title == cfg.get("changelog_file", "CHANGELOG.md"):
            return c
    return None


def load_published(data_dir):
    """Reads published records (data/updates/<update_id>/<hash8>/data.json) into {update_id: {content_sha256, canonical_key}}.
    With several versions per update_id the current one is the head of the supersedes chain: the version whose
    content_sha256 no other version supersedes. An ambiguous or broken chain raises ValueError (fail closed)."""
    root = os.path.join(data_dir, "updates")
    if not os.path.isdir(root):
        return {}
    versions = {}
    for uid in sorted(os.listdir(root)):
        for h in sorted(os.listdir(os.path.join(root, uid))):
            f = os.path.join(root, uid, h, "data.json")
            if os.path.isfile(f) and not os.path.islink(f):
                with open(f, encoding="utf-8") as fh:
                    versions.setdefault(uid, []).append(json.load(fh))
    heads = select_heads(versions)
    return {uid: ID.published_entry(h) for uid, h in heads.items()}


def remote_branch_state(remote, candidates):
    """Read-only lookup of open PR branches and orphan branches for the candidates' branch names."""
    open_prs, orphans = set(), set()
    for m in candidates:
        c = m.candidate
        br = branch_name(c.update_id, c.content_sha256)
        if remote.pr_exists(br):
            open_prs.add(br)
        elif remote.branch_exists(br):
            orphans.add(br)
    return open_prs, orphans


def plan_only(reg, cfg, adapters, now, out_dir, published=None, open_prs=None, orphan_branches=None, session_id=None,
              synthetic=False, overrides=None, published_origin="LOCAL_DATA_DIR", session_cap=None):
    """Collect and plan only (Scheduled Task steps 5 and 6). Builds no update record, so the DETERMINISTIC_TEMPLATE path
    is not reachable from here, and nothing is delivered. Writes plan.json and plan-summary.json to out_dir."""
    pid = cfg["id"]
    store = C.PrivateStore()
    try:
        col = C.collect_package(reg, pid, adapters, now, store, role_overrides=cfg.get("source_role_overrides"),
                                source_order=cfg.get("source_order"))
        divisions = DV.apply(cfg, col, reg)
        sid = session_id or "%s-plan-%s" % (pid, iso(now).replace(":", "").replace("-", "").lower())
        plan = P.build_plan(col, sid, now, published=published, open_prs=open_prs, orphan_branches=orphan_branches,
                            max_updates=10 ** 6, synthetic=synthetic, prerelease_policy=cfg["prerelease_policy"],
                            rules=cfg.get("candidate_rules"))
    finally:
        store.cleanup()
    cap_fields = LIM.summary_fields(cfg["max_updates_per_session"], session_cap)
    plan["limits"]["effective_session_cap"] = cap_fields["effective_session_cap"]
    plan["limits"]["effective_session_cap_source"] = cap_fields["effective_session_cap_source"]
    to_process = [d["update_id"] for d in plan["candidates"] if d["decision"] in ("NEW", "CONTENT_UPDATE")]
    this_run, carried_over = None, []
    if session_cap is not None:
        # OPS-003: the plan lists every candidate (to_process) but only this_run is the work of this run. Newest stable
        # release first, as analyze-prepare chooses. carried_over stays NEW/CONTENT_UPDATE and is picked up by a later run.
        by_id = {m.update_id: m.candidate for m in col.candidates}
        stable = sorted((u for u in to_process if by_id[u].kind == "release" and by_id[u].release_status == "stable"),
                        key=lambda u: (by_id[u].published or "", u), reverse=True)
        if (cfg.get("candidate_rules") or {}).get("order") == "PRIORITY":
            stable = P.order_ids(to_process, by_id)  # one deterministic order over every candidate, not update_id order
        this_run, carried_over = LIM.plan_run_split(to_process, stable, cap_fields["effective_session_cap"])
        plan["limits"]["this_run"], plan["limits"]["carried_over"] = this_run, carried_over
    os.makedirs(out_dir, exist_ok=True)
    write_json(os.path.join(out_dir, "plan.json"), plan)
    summary = {"schema_version": "adp-plan-summary/v1", "package": pid, "session_id": sid, "generated_at": iso(now),
               "data_origin": "SYNTHETIC" if synthetic else "REAL", "package_state": plan["package_state"],
               "outcome": plan["outcome"], "counts": plan["counts"], "to_process": to_process,
               "session_cap": cfg["max_updates_per_session"], "disabled_sources": col.disabled(),
               "required_failures": col.failures("REQUIRED"), "registry_overrides": overrides or [],
               "published_origin": published_origin, "template_records_written": 0, "remote_writes": 0}
    summary.update(cap_fields)  # OPS-003 (session_cap above = legacy alias)
    summary["to_process_over_effective_cap"] = max(0, len(to_process) - cap_fields["effective_session_cap"])
    if this_run is not None:
        summary["this_run"], summary["carried_over"] = this_run, carried_over
    summary.update(AGGR.summary_fields(col, plan))  # OPS-005
    if divisions is not None:
        summary["divisions"] = divisions
        summary["update_review"] = DV.update_review(divisions, plan, cfg)
    write_json(os.path.join(out_dir, "plan-summary.json"), summary)
    return summary


def run_package(reg, cfg, gate_cfg, adapters, now, out_dir, remote=None, session_id=None, synthetic=False,
                published=None, manual=None, overrides=None, delivery_target="NONE",
                open_prs=None, orphan_branches=None, refresh_mode="initial", max_pages=None,
                published_origin="LOCAL_DATA_DIR"):
    """Returns the run summary (also written to out_dir/run-summary.json)."""
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic, which imports this module
    GC.require_current_prompt_contract()
    pid = cfg["id"]
    store = C.PrivateStore()
    try:
        col = C.collect_package(reg, pid, adapters, now, store, manual, role_overrides=cfg.get("source_role_overrides"),
                                source_order=cfg.get("source_order"))
        divisions = DV.apply(cfg, col, reg)
        sid = session_id or "%s-%s" % (pid, iso(now).replace(":", "").replace("-", "").lower())
        if remote is not None and open_prs is None and orphan_branches is None:
            open_prs, orphan_branches = remote_branch_state(
                remote, [m for m in col.candidates if m.candidate.kind != "file"])
        plan = P.build_plan(col, sid, now, published=published, open_prs=open_prs, orphan_branches=orphan_branches,
                            max_updates=cfg["max_updates_per_session"],
                            synthetic=synthetic, prerelease_policy=cfg["prerelease_policy"],
                            rules=cfg.get("candidate_rules"))
        cl = _changelog(col, cfg)
        run_dir = os.path.join(out_dir, "run")
        os.makedirs(os.path.join(run_dir, "updates"), exist_ok=True)
        records = []
        by_id = {m.update_id: m for m in col.candidates}
        for d in plan["candidates"]:
            if d["decision"] not in ("NEW", "CONTENT_UPDATE"):
                continue
            m = by_id[d["update_id"]]
            changelog = {"cand": cl, "facts": AN.changelog_facts(cl.text, m.candidate.version)} if cl is not None else None
            rec = AN.build_record(m, d, reg, col, now, cfg, changelog, synthetic)
            records.append(rec)
            write_json(os.path.join(run_dir, "updates", rec["update_id"] + ".json"), rec)
        write_json(os.path.join(run_dir, "plan.json"), plan)
    finally:
        store.cleanup()
    gate_res = CG.run_candidate_gate(run_dir, reg, gate_cfg, published, open_prs, now)
    write_json(os.path.join(out_dir, "gate-result.json"), gate_res)
    deliveries = []
    if records and gate_res["verdict"] in ("PASS", "REVIEW") and remote is not None:
        for r in records:
            files = {"data/updates/%s/%s/data.json" % (r["update_id"], r["content_sha256"][:8]):
                     (json.dumps(r, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")}
            res = D.deliver(remote, r["update_id"], r["content_sha256"], files, gate_res, "Add %s" % r["update_id"],
                            "Dry run only. See run-summary.json.", dry_run=True)
            deliveries.append({"update_id": r["update_id"], "state": res["state"], "reason_code": res["reason_code"],
                               "branch": res["branch"], "steps": res["steps"], "dry_run": res["dry_run"]})
    write_json(os.path.join(out_dir, "delivery-dry-run.json"), {"target": delivery_target, "results": deliveries})
    dstate = "NOT_RUN" if not deliveries else ("DRY_RUN_OK" if all(x["state"] == "DRY_RUN_OK" for x in deliveries) else "DRY_RUN_STOPPED")
    log_in = {"package": pid, "session_id": sid, "package_state": plan["package_state"], "outcome": plan["outcome"],
              "counts": plan["counts"], "failures": col.failures("REQUIRED"), "auxiliary_failures": col.failures("AUXILIARY"),
              "disabled_sources": col.disabled(), "gate_verdict": gate_res["verdict"], "gate_reason_codes": gate_res["reason_codes"],
              "delivery_state": dstate, "synthetic": synthetic}
    with open(os.path.join(out_dir, "run-log.md"), "w", encoding="utf-8") as f:
        f.write(O.render_run_log(log_in))
    period = iso(now)[:7]
    mrec = M.default_record(pid, period, synthetic, no_independent_inventory=True)
    # evidence_rate stays NOT_MEASURED: the template builder always attaches e1 to c1, so the structural ratio
    # cannot fail and says nothing about evidence quality. It needs a human or independent review sample.
    errs = M.validate_metrics(mrec)
    if errs:
        raise ValueError("metrics invalid: %s" % errs[0])
    write_json(os.path.join(out_dir, "metrics.json"), mrec)
    index = S.export_site_data(records, os.path.join(out_dir, "site-data"), now,
                               states=("REVIEW_REQUIRED", "APPROVED", "PUBLISHED"), preview=True)
    summary = {"schema_version": "adp-run-summary/v1", "package": pid, "session_id": sid, "generated_at": iso(now),
               "data_origin": "SYNTHETIC" if synthetic else "REAL", "package_state": plan["package_state"],
               "outcome": plan["outcome"], "counts": plan["counts"], "gate_verdict": gate_res["verdict"],
               "gate_reason_codes": gate_res["reason_codes"], "delivery": dstate, "delivery_target": delivery_target,
               "remote_writes": 0, "records": [r["update_id"] for r in records],
               "exported_items": len(index["items"]), "disabled_sources": col.disabled(),
               "excluded": sorted((d["update_id"], d["reason_code"]) for d in plan["candidates"] if d["decision"] == "EXCLUDED"),
               "analysis": AN.TEMPLATE_ANALYSIS, "registry_overrides": overrides or [],
               "inventory_counts": {o.source_id: o.inventory_count for o in col.outcomes},
               "published_origin": published_origin,
               "inventory_scope": {"mode": refresh_mode, "max_pages": max_pages, "sources": col.scope_summary(),
                                   "exhaustive": all(o.scope in A.EXHAUSTIVE_SCOPES for o in col.outcomes if o.status == "OK")
                                   and all(o.status == "OK" for o in col.outcomes if o.role == "REQUIRED")}}
    if divisions is not None:
        summary["divisions"] = divisions
        write_json(os.path.join(out_dir, "division-report.json"), divisions)
    write_json(os.path.join(out_dir, "run-summary.json"), summary)
    return summary
