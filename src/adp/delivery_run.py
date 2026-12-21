"""`adp.cli deliver`: hand validated analysis records (analyze-ingest output) to the existing delivery code.

Dry run is the default. A real write needs all three: the explicit CLI flag `--execute`, the remote constructed with
enabled=True, and the environment variable ADP_ENABLE_REMOTE_WRITES=1. Tests use SimulatedRemote or a fake runner only.

The Pull Request carries the whole publication payload, so that merging the PR is what puts data on main:
  data/updates/<update_id>/<hash8>/data.json   canonical record (also the dedupe source for the next run)
  data/site-data/updates/<update_id>.json      detail rendered from the record (adp-site-data/v1)
  data/site-data/index.json                    index of main plus this item (other items are kept as they are)
The payload is merge-gated (Option B): the deterministic code in build_files (never the AI) writes the approval_mode PR_MERGE marker,
the approval block (github-pr-merge) and the digests. The marker is a claim; publish-check accepts it only with --merge-context main, so
the PR branch stays PENDING_MERGE and the human merge into main is the approval. The AI input must never carry approval,
publication or human_review (record_problems refuses it).
"""
import json
import os
import re
import shutil
import tempfile

from . import analysis as AN
from . import candidate_gate as CG
from . import delivery as D
from . import gate as G
from . import publish_check as PC
from . import record as Rec
from . import sitedata as S
from .util import branch_name, iso, read_json, write_json

RESULT_SCHEMA = "adp-delivery-result/v1"
SITE_INDEX_PATH = "data/site-data/index.json"
# Result states of one record (delivery.deliver) plus the states this module adds before delivery starts.
EXTRA_STATES = ("REFUSED_RECORD", "FAILED_REMOTE", "NOT_ATTEMPTED", "CARRIED_OVER")
RECORD_STATES = D.STATES + EXTRA_STATES
# Delivery states that mean "nothing was created, nothing to do": reported as PENDING, exit 0.
PENDING_STATES = ("STOPPED_ALREADY_PUBLISHED", "STOPPED_BRANCH_EXISTS", "STOPPED_PR_EXISTS", "STOPPED_BASE_MOVED")
OK_STATES = ("DRY_RUN_OK", "DELIVERED", "CARRIED_OVER") + PENDING_STATES
# Overall result of the command.
OVERALL = ("DRY_RUN_OK", "DELIVERED", "PENDING", "NOTHING_TO_DELIVER", "FAILED_DELIVERY", "REFUSED")
EXIT_OK, EXIT_FAILED, EXIT_CANNOT_START = 0, 1, 2
# Every update PR rewrites the shared data/site-data/index.json from main. Two open PRs would conflict on that file once the
# first one is merged, and a human must not have to reconcile the index by hand. So one run delivers ONE update and an
# update is carried over to the next run (state CARRIED_OVER, exit 0, nothing written) while another adp/ PR is open.
CARRY_ONE_PER_RUN = "SHARED_INDEX_ONE_PER_RUN"
CARRY_OPEN_PR = "SHARED_INDEX_OPEN_PR"


def _bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def record_path(rec):
    return "data/updates/%s/%s/data.json" % (rec["update_id"], rec["content_sha256"][:8])


def build_files(rec, main_index, now):
    """The three files of the PR. main_index: parsed data/site-data/index.json of main, or None when main has none.
    Raises D.DeliveryError("MAIN_INDEX_UNREADABLE") when main's index is not an adp-site-data/v1 object."""
    uid = rec["update_id"]
    rec = merge_gated_record(rec, now)
    with tempfile.TemporaryDirectory() as td:
        idx = S.export_site_data([rec], td, now, states=("APPROVED",), preview=False)
        with open(os.path.join(td, "updates", uid + ".json"), "rb") as f:
            detail_doc = json.loads(f.read().decode("utf-8"))
    if not idx["items"]:
        raise D.DeliveryError("NOT_EXPORTABLE")
    marker = merge_marker(rec)
    detail_doc["human_review"] = dict(marker)
    detail = _bytes(detail_doc)
    new_item = dict(idx["items"][0], human_review=dict(marker))
    if main_index is None:
        merged = idx
        merged["items"] = [new_item]
    else:
        if not isinstance(main_index, dict) or main_index.get("schema_version") != S.SCHEMA or not isinstance(main_index.get("items"), list):
            raise D.DeliveryError("MAIN_INDEX_UNREADABLE")
        items = [i for i in main_index["items"] if not (isinstance(i, dict) and i.get("update_id") == uid)] + [new_item]
        items.sort(key=lambda i: i.get("update_id", ""))
        origins = sorted({i.get("data_origin") for i in items})
        merged = dict(main_index)
        # A withdrawal index (reviewed, zero items) ends once a new item is added; the reviewer's marker is for the old state.
        merged.pop("withdrawn_all", None)
        merged.pop("withdrawal", None)
        merged.update(items=items, generated_at=idx["generated_at"],
                      data_origin=origins[0] if len(origins) == 1 else "MIXED")
    merged.update(published=True, preview_not_published=False)
    return {record_path(rec): _bytes(rec), "data/site-data/updates/%s.json" % uid: detail, SITE_INDEX_PATH: _bytes(merged)}


def merge_gated_record(rec, now):
    """The record as the merge would publish it: APPROVED by github-pr-merge (approval block only; content_sha256 and every content field unchanged)."""
    out = json.loads(json.dumps(rec))
    out.pop("publication", None)
    out["review_status"] = "APPROVED"
    out["approval"] = {"approved_by": PC.MERGE_ACTOR, "approved_at": iso(now), "approval_ref": PC.MERGE_REF}
    return out


def merge_marker(approved_rec):
    """The PR_MERGE human_review marker with the digests publish-check recomputes. Deterministic code only."""
    ap = approved_rec["approval"]
    return {"decision": "APPROVED", "reviewed_by": ap["approved_by"], "reviewed_at": ap["approved_at"], "approval_ref": ap["approval_ref"],
            "approval_mode": PC.MERGE_MODE, "reviewed_content_sha256": approved_rec["content_sha256"],
            "reviewed_record_sha256": PC.review_digest(approved_rec), "approved_review_digest": PC.approved_review_digest(approved_rec)}


def pr_title(rec):
    return "Add %s (AI draft, human review required)" % rec["update_id"]


def pr_body(rec, gate_result, files):
    """No source text, no approval claim. Lists what a human must do inside the PR before merge."""
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    lines = [
        "Update: `%s` (version %s)" % (rec["update_id"], rec.get("version")),
        "Analysis origin: %s, model name: %s, fact accuracy: %s" % (a.get("origin"), (a.get("model") or {}).get("name"), a.get("fact_accuracy")),
        "Quality Gate: %s (%s)" % (gate_result.get("verdict"), ", ".join(gate_result.get("reason_codes") or []) or "no reason codes"),
        "content_sha256: `%s`" % rec["content_sha256"],
        "",
        "This is an unreviewed AI draft. The agent that wrote it also cross-checked it; that is not an independent or human check.",
        "Files: " + ", ".join("`%s`" % p for p in sorted(files)),
        "",
        "Review and approval: this PR is the review. The files carry the PR_MERGE marker written by the delivery code (approval by `github-pr-merge`).",
        "Until the merge, `publish-check --merge-context pr` reports PENDING_MERGE. Merging into main is the human approval; do not merge if a claim is wrong.",
        "Correct a claim by changing the record in the PR and re-running `adp.cli publish-check --merge-context pr`; the digests must be recomputed (rerun delivery).",
    ]
    return "\n".join(lines)


_CATEGORY_LABELS = {"ide": "IDE", "cli": "CLI", "web": "Web", "crew": "Crew", "blog": "Blog", "models": "Models", "general": "General",
                    "mobile": "Mobile", "extensions": "Extensions"}
_CATEGORY_RE = re.compile(r"^kiro-(?:changelog-([a-z]+)-|(blog)-|(tag)-)")


def _category(update_id):
    m = _CATEGORY_RE.match(update_id or "")
    if not m:
        return None
    return "crew" if m.group(3) else (m.group(1) or m.group(2))  # git tags of a batch are the Kiro Crew repository tags


def _package_display_name(package):
    try:
        from .package import PACKAGES_DIR
        return read_json(os.path.join(str(PACKAGES_DIR), package, "package.json")).get("display_name") or package
    except Exception:
        return package or "Kiro"


def batch_title(recs, package="kiro"):
    """Short, bounded title: count, package display name and the category when all records share one. It never contains update ids (they are in the body)."""
    cats = {_category(r.get("update_id")) for r in recs}
    label = _CATEGORY_LABELS.get(next(iter(cats))) if len(cats) == 1 else None
    name = _package_display_name(package)[:40]
    return "Add %d %s updates (AI draft, human review required)" % (len(recs), " ".join(x for x in (name, label) if x))


def batch_body(recs, gate_result, files):
    """One PR for several records (Historical Backfill). Each record keeps its own section; the review rules are those of pr_body."""
    lines = ["Batched delivery: %d records in ONE Draft PR. Each record passed the per-record Quality Gate and Candidate Gate checks below." % len(recs), ""]
    for r in recs:
        lines += ["- `%s` (version %s), content_sha256 `%s`" % (r["update_id"], r.get("version"), r["content_sha256"])]
    lines += ["", "Quality Gate (whole run directory): %s (%s)" % (gate_result.get("verdict"), ", ".join(gate_result.get("reason_codes") or []) or "no reason codes"),
              "",
              "These are unreviewed AI drafts. The agent that wrote them also cross-checked them; that is not an independent or human check.",
              "Files: " + ", ".join("`%s`" % p for p in sorted(files)),
              "",
              "Review and approval: this PR is the review. Every record carries the PR_MERGE marker written by the delivery code (approval by `github-pr-merge`).",
              "Until the merge, `publish-check --merge-context pr` reports PENDING_MERGE. Merging into main is the human approval of ALL records in this PR; do not merge if a claim is wrong.",
              "To drop one record, remove its three files and its entry from `data/site-data/index.json`, or close the PR and deliver the records again."]
    return "\n".join(lines)


def load_accepted(out_dir):
    """Records accepted by analyze-ingest: [(record, problems)] in update_id order, and the ingest summary."""
    summ = read_json(os.path.join(out_dir, "ingest-summary.json"))
    out = []
    for uid in sorted(summ.get("accepted") or []):
        p = os.path.join(out_dir, "run", "updates", uid + ".json")
        out.append((uid, read_json(p) if os.path.isfile(p) else None))
    return summ, out


def record_problems(rec, uid, execute, out_dir=None, expect_dual=False):
    if not isinstance(rec, dict):
        return ["RECORD_MISSING"]
    errs = list(Rec.validate_record(rec))[:3]
    a = (rec.get("source_metadata") or {}).get("analysis") or {}
    if rec.get("update_id") != uid:
        errs.append("ID_MISMATCH")
    if a.get("origin") != "AGENT_INFERENCE" or a.get("validated") is not True:
        errs.append("NOT_VALIDATED_AGENT_ANALYSIS")  # a template record is never delivered
    if a.get("output_sha256") != AN.analysis_digest(rec):
        errs.append("ANALYSIS_DIGEST_MISMATCH")
    from . import candidate_gate as CGX
    if CGX.prompt_contract_problem(rec, strict=True):
        errs.append("PROMPT_CONTRACT_STAMP")  # unknown, forged, altered, older or missing generation stamp
    if any(k in rec for k in ("approval", "publication", "human_review")):
        errs.append("APPROVAL_IN_AI_OUTPUT")  # only the delivery code writes the PR_MERGE marker and approval block
    if rec.get("review_status") != "REVIEW_REQUIRED":
        errs.append("NOT_REVIEW_REQUIRED")  # the agent never delivers an approved or published record
    if execute and rec.get("synthetic"):
        errs.append("SYNTHETIC_RECORD")
    if out_dir is not None:
        from . import dual as DU  # a dual-agent run directory delivers only fully verified dual artifacts
        errs += DU.delivery_problems(out_dir, uid, rec, expect_dual)
    return errs


def run_delivery(reg, gate_cfg, out_dir, now, remote, published, open_prs, execute=False, base_tip=None, expect_dual=False, state_dir=None, package=None, state_keys=None,
                 quality_gate=None, batch=False, only_ids=None, extra_dirs=None):
    """Returns the result dict (also the content of delivery-result.json). Never writes to a remote unless execute is True
    and the remote itself allows writes. remote: SimulatedRemote or GhApiRemote with read_main_file.
    state_dir (with package): committed run state root. The PR of an update then also carries its persisted state (adp.run_state.delivery_files);
    an update without a complete, consistent state is REFUSED_RECORD with a STATE_* reason code. Default None: unchanged behavior.
    state_keys (re-analysis under a newer prompt generation only): {update_id: run-state key} for an update whose state lives under a target hash while its record, branch and data
    path keep the content hash of the record; an id that is not listed uses the record's own hash (every AI-DLC call).
    quality_gate: passed to adp.candidate_gate.run_candidate_gate (None: adp.gate.run_gate; a package entry point may pass its scoped gate).
    batch (default False: unchanged, one update per run): the selected records (only_ids, default every accepted record; at least two) go into ONE branch and ONE Draft PR
    (adp.delivery.batch_branch_name). Every record still passes record_problems, the run-wide Candidate Gate, the Gate binding and the already-on-main re-check; the
    main-tip check, the open-PR carry-over, the read-back and the post-check are those of a single update. All or nothing: one refused record delivers nothing.
    extra_dirs (batch only): further run directories (restored archives of one category). Their accepted records join the batch; each record is checked against its own
    directory (record_problems, dual evidence), the Candidate Gate runs once over the union of the selected stored records (plan.json of out_dir). An id accepted in several
    directories is delivered from the last one (list a revision archive after the original); the ids are reported as superseded_ids."""
    from . import run_state as RUNS  # lazy: run_state imports dual and input_manifest, which import agentic, which imports this module
    summ, loaded = load_accepted(out_dir)
    owner, superseded = {}, []
    if extra_dirs:
        if not batch:
            return {"schema_version": RESULT_SCHEMA, "package": summ.get("package"), "generated_at": iso(now), "mode": "EXECUTE" if execute else "DRY_RUN", "overall": "REFUSED",
                    "exit_code": EXIT_CANNOT_START, "gate_verdict": None, "local_dry_run": False,
                    "results": [{"update_id": None, "state": "REFUSED_RECORD", "reason_code": "EXTRA_OUT_NEEDS_BATCH", "branch": None}]}
        owner = {u: out_dir for u, _ in loaded}
        recs_by = dict(loaded)
        for d in extra_dirs:
            s2, l2 = load_accepted(d)
            summ["local_dry_run"] = bool(summ.get("local_dry_run") or s2.get("local_dry_run"))
            for u, r in l2:
                if u in owner:
                    superseded.append(u)  # an id accepted in several directories is delivered from the LAST one (a revision archive after the original)
                owner[u], recs_by[u] = d, r
        loaded = sorted(recs_by.items())
    res = {"schema_version": RESULT_SCHEMA, "package": summ.get("package"), "generated_at": iso(now),
           "mode": "EXECUTE" if execute else "DRY_RUN", "overall": None, "exit_code": None, "gate_verdict": None,
           "results": [], "local_dry_run": bool(summ.get("local_dry_run"))}

    def finish(overall, code):
        res["overall"], res["exit_code"] = overall, code
        return res

    if execute and summ.get("local_dry_run"):
        res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": "LOCAL_DRY_RUN_DATA", "branch": None})
        return finish("REFUSED", EXIT_CANNOT_START)
    if not loaded:
        return finish("NOTHING_TO_DELIVER", EXIT_FAILED)
    if only_ids is not None and not batch:
        res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": "UPDATE_ID_NEEDS_BATCH", "branch": None})
        return finish("REFUSED", EXIT_CANNOT_START)
    if batch:
        if only_ids is not None:
            wanted = list(only_ids)
            have = {u for u, _ in loaded}
            missing = sorted(set(wanted) - have)
            if missing or len(set(wanted)) != len(wanted):
                res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": "UPDATE_ID_NOT_ACCEPTED" if missing else "UPDATE_ID_REPEATED",
                                       "branch": None})
                return finish("REFUSED", EXIT_CANNOT_START)
            loaded = [(u, r) for u, r in loaded if u in set(wanted)]
        if len(loaded) < 2:
            res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": "BATCH_NEEDS_TWO_RECORDS", "branch": None})
            return finish("REFUSED", EXIT_CANNOT_START)
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic
    try:
        GC.require_current_prompt_contract()
    except GC.ContractError as e:
        res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": e.code, "branch": None})
        return finish("REFUSED", EXIT_CANNOT_START)
    # Gate again over the stored run directory: it proves the records still equal what the validator accepted.
    if extra_dirs:
        res["superseded_ids"] = sorted(set(superseded))
    delivering = {uid: r for uid, r in loaded if isinstance(r, dict)}
    pub = {u: v for u, v in (published or {}).items()
           if not (u in delivering and v.get("content_sha256") == delivering[u].get("content_sha256"))}
    own = {branch_name(u, r["content_sha256"]) for u, r in delivering.items() if "content_sha256" in r}
    # Candidate Gate: Quality Gate plus publication-contract/2; correction candidates are compared with their approved base on main.
    gate_args = (reg, gate_cfg, pub, set(open_prs or ()) - own, now)
    gate_kw = dict(base_records=CG.base_records_from_main(remote, list(delivering.values())), **({"quality_gate": quality_gate} if quality_gate is not None else {}))
    if extra_dirs:
        with tempfile.TemporaryDirectory() as td:  # <td>/prepare-summary.json and <td>/run/{plan.json,updates}: the layout of a run directory, holding the selected records only
            os.makedirs(os.path.join(td, "run", "updates"))
            shutil.copyfile(os.path.join(out_dir, "prepare-summary.json"), os.path.join(td, "prepare-summary.json"))
            for u, _ in loaded:  # an unselected record may be on main already and would only add a dedupe finding
                shutil.copyfile(os.path.join(owner[u], "run", "updates", u + ".json"), os.path.join(td, "run", "updates", u + ".json"))
            write_json(os.path.join(td, "run", "plan.json"), _union_plan(out_dir, owner, [u for u, _ in loaded]))
            gate = CG.run_candidate_gate(os.path.join(td, "run"), *gate_args, **gate_kw)
    else:
        gate = CG.run_candidate_gate(os.path.join(out_dir, "run"), *gate_args, **gate_kw)
    res["gate_verdict"] = gate["verdict"]
    if batch:
        return _run_batch(res, finish, loaded, gate, remote, open_prs, execute, base_tip, expect_dual, out_dir, now, state_dir, package or summ.get("package"),
                          state_keys, RUNS, owner)
    failed = False
    taken = False
    for uid, rec in loaded:
        item = {"update_id": uid, "state": None, "reason_code": None, "branch": None, "files": [], "pr_url": None}
        res["results"].append(item)
        if failed:
            item.update(state="NOT_ATTEMPTED", reason_code="EARLIER_FAILURE")
            continue
        probs = record_problems(rec, uid, execute, out_dir, expect_dual)
        if probs:
            item.update(state="REFUSED_RECORD", reason_code=probs[0])
            failed = True
            continue
        mine = branch_name(uid, rec["content_sha256"])
        others_open = bool(set(open_prs or ()) - {mine})
        if others_open or taken:
            item.update(state="CARRIED_OVER", reason_code=CARRY_OPEN_PR if others_open else CARRY_ONE_PER_RUN, branch=mine)
            continue
        try:
            raw = remote.read_main_file(SITE_INDEX_PATH)
            main_index = json.loads(raw.decode("utf-8")) if raw is not None else None
            files = build_files(rec, main_index, now)
            if state_dir:
                files.update(RUNS.delivery_files(state_dir, package or summ.get("package"), uid, (state_keys or {}).get(uid, rec["content_sha256"])))
            out = D.deliver(remote, uid, rec["content_sha256"], files, gate, pr_title(rec), pr_body(rec, gate, files),
                            dry_run=not execute, enabled=execute, base_tip=base_tip)
        except RUNS.RunStateError as e:
            item.update(state="REFUSED_RECORD", reason_code="STATE_" + e.code)
            failed = True
            continue
        except (D.DeliveryError, ValueError) as e:
            code = getattr(e, "code", "BAD_INPUT")
            item.update(state="FAILED_REMOTE", reason_code=code, branch=branch_name(uid, rec["content_sha256"]),
                        branch_may_exist=execute)
            if getattr(e, "detail", None):
                item["detail"] = e.detail
            failed = True
            continue
        taken = out["state"] in ("DELIVERED", "DRY_RUN_OK")
        item.update(state=out["state"], reason_code=out["reason_code"], branch=out["branch"], files=sorted(files))
        if out.get("pr"):
            item["pr_url"] = out["pr"].get("html_url") if isinstance(out["pr"], dict) else None
        if out["state"] not in OK_STATES:
            failed = True
            if execute and out["state"] in ("FAILED_READBACK", "FAILED_UNEXPECTED_PATHS", "DUPLICATE_PR_DETECTED"):
                item["branch_may_exist"] = True  # a branch was written; a human decides what to do with it
    states = [r["state"] for r in res["results"]]
    if failed:
        refused = all(s in ("REFUSED_GATE", "REFUSED_INPUT", "REFUSED_RECORD", "NOT_ATTEMPTED") for s in states)
        return finish("REFUSED" if refused else "FAILED_DELIVERY", EXIT_FAILED)
    if all(s in PENDING_STATES + ("CARRIED_OVER",) for s in states):
        return finish("PENDING", EXIT_OK)
    return finish("DELIVERED" if execute else "DRY_RUN_OK", EXIT_OK)


def _union_plan(out_dir, owner, ids):
    """plan.json for the Candidate Gate over several run directories: the plan of out_dir, with the candidate of each selected id taken from the plan of the directory
    that holds its record (decision NEW there) and every other NEW or CONTENT_UPDATE candidate set back to PENDING. The counts follow the decisions."""
    plan = read_json(os.path.join(out_dir, "run", "plan.json"))
    own = {}
    for u in ids:
        if owner[u] not in own:
            own[owner[u]] = {c["update_id"]: c for c in read_json(os.path.join(owner[u], "run", "plan.json"))["candidates"]}
    want = set(ids)
    cands = []
    for c in plan["candidates"]:
        if c["update_id"] in want:
            c = own[owner[c["update_id"]]][c["update_id"]]
        elif c["decision"] in ("NEW", "CONTENT_UPDATE"):
            c = dict(c, decision="PENDING", reason_code="NOT_SELECTED_FOR_AGENTIC_ANALYSIS")
        cands.append(c)
    n = lambda d: sum(1 for c in cands if c["decision"] == d)
    counts = dict(plan["counts"], new=n("NEW"), content_update=n("CONTENT_UPDATE"), pending=n("PENDING"))
    counts["to_process"] = counts["new"] + counts["content_update"]
    lim = dict(plan.get("limits") or {})
    if "this_run" in lim:  # each directory held its own analysis session (own cap); the union is a delivery, so the cap only has to cover its size
        lim.update(this_run=sorted(want), carried_over=sorted(c["update_id"] for c in cands if c["decision"] in ("NEW", "CONTENT_UPDATE") and c["update_id"] not in want))
        if isinstance(lim.get("effective_session_cap"), int):
            lim["effective_session_cap"] = max(lim["effective_session_cap"], len(want))
    return dict(plan, candidates=cands, counts=counts, **({"limits": lim} if lim else {}))


def _run_batch(res, finish, loaded, gate, remote, open_prs, execute, base_tip, expect_dual, out_dir, now, state_dir, package, state_keys, RUNS, owner=None):
    """The batched delivery of run_delivery: ONE branch, ONE Draft PR for all `loaded` records. All or nothing."""
    items = []
    for uid, rec in loaded:
        item = {"update_id": uid, "state": None, "reason_code": None, "branch": None, "files": [], "pr_url": None}
        items.append(item)
        res["results"].append(item)
    bad = False
    for item, (uid, rec) in zip(items, loaded):
        probs = record_problems(rec, uid, execute, (owner or {}).get(uid, out_dir), expect_dual)
        if probs:
            item.update(state="REFUSED_RECORD", reason_code=probs[0])
            bad = True
    if bad:
        for item in items:
            if item["state"] is None:
                item.update(state="NOT_ATTEMPTED", reason_code="BATCH_MEMBER_REFUSED")
        return finish("REFUSED", EXIT_FAILED)
    members = [(uid, rec["content_sha256"]) for uid, rec in loaded]
    mine = D.batch_branch_name(members)
    if set(open_prs or ()) - {mine}:
        for item in items:
            item.update(state="CARRIED_OVER", reason_code=CARRY_OPEN_PR, branch=mine)
        return finish("PENDING", EXIT_OK)
    recs = [rec for _, rec in loaded]
    try:
        raw = remote.read_main_file(SITE_INDEX_PATH)
        index = json.loads(raw.decode("utf-8")) if raw is not None else None
        files, per = {}, {}
        for uid, rec in loaded:  # the index of each record is built on the index of the previous one, so the last one holds every item
            f = build_files(rec, index, now)
            index = json.loads(f[SITE_INDEX_PATH].decode("utf-8"))
            if state_dir:
                f.update(RUNS.delivery_files(state_dir, package, uid, (state_keys or {}).get(uid, rec["content_sha256"])))
            per[uid] = sorted(p for p in f if p != SITE_INDEX_PATH)
            files.update(f)
        out = D.deliver(remote, members[0][0], members[0][1], files, gate, batch_title(recs, package), batch_body(recs, gate, files),
                        dry_run=not execute, enabled=execute, base_tip=base_tip, members=members)
    except RUNS.RunStateError as e:
        for item in items:
            item.update(state="REFUSED_RECORD", reason_code="STATE_" + e.code)
        return finish("REFUSED", EXIT_FAILED)
    except (D.DeliveryError, ValueError) as e:
        for item in items:
            item.update(state="FAILED_REMOTE", reason_code=getattr(e, "code", "BAD_INPUT"), branch=mine, branch_may_exist=execute)
            if getattr(e, "detail", None):
                item["detail"] = e.detail
        return finish("FAILED_DELIVERY", EXIT_FAILED)
    url = out["pr"].get("html_url") if isinstance(out.get("pr"), dict) else None
    for item in items:
        item.update(state=out["state"], reason_code=out["reason_code"], branch=out["branch"], files=per[item["update_id"]] + [SITE_INDEX_PATH], pr_url=url)
        if execute and out["state"] in ("FAILED_READBACK", "FAILED_UNEXPECTED_PATHS", "DUPLICATE_PR_DETECTED"):
            item["branch_may_exist"] = True
    res["batch"] = {"branch": out["branch"], "members": [u for u, _ in members]}
    if out["state"] not in OK_STATES:
        refused = out["state"] in ("REFUSED_GATE", "REFUSED_INPUT")
        return finish("REFUSED" if refused else "FAILED_DELIVERY", EXIT_FAILED)
    if out["state"] in PENDING_STATES:
        return finish("PENDING", EXIT_OK)
    return finish("DELIVERED" if execute else "DRY_RUN_OK", EXIT_OK)
