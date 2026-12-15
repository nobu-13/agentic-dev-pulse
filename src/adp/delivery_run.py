"""`adp.cli deliver`: hand validated analysis records (analyze-ingest output) to the existing delivery code.

Dry run is the default. A real write needs all three: the explicit CLI flag `--execute`, the remote constructed with
enabled=True, and the environment variable ADP_ENABLE_REMOTE_WRITES=1. Tests use SimulatedRemote or a fake runner only.

The Pull Request carries the whole publication payload, so that merging the PR is what puts data on main:
  data/updates/<update_id>/<hash8>/data.json   canonical record (also the dedupe source for the next run)
  data/site-data/updates/<update_id>.json      detail rendered from the record (adp-site-data/v1)
  data/site-data/index.json                    index of main plus this item (other items are kept as they are)
The payload is a REVIEW_REQUIRED draft: preview_not_published, published false, no human_review marker. A human adds the
marker, the review digests and the PUBLISHED fields inside the PR. Nothing here writes human_review.
"""
import json
import os
import tempfile

from . import analysis as AN
from . import candidate_gate as CG
from . import delivery as D
from . import gate as G
from . import record as Rec
from . import sitedata as S
from .util import branch_name, iso, read_json

RESULT_SCHEMA = "adp-delivery-result/v1"
SITE_INDEX_PATH = "data/site-data/index.json"
# Result states of one record (delivery.deliver) plus the states this module adds before delivery starts.
EXTRA_STATES = ("REFUSED_RECORD", "FAILED_REMOTE", "NOT_ATTEMPTED")
RECORD_STATES = D.STATES + EXTRA_STATES
# Delivery states that mean "nothing was created, nothing to do": reported as PENDING, exit 0.
PENDING_STATES = ("STOPPED_ALREADY_PUBLISHED", "STOPPED_BRANCH_EXISTS", "STOPPED_PR_EXISTS", "STOPPED_BASE_MOVED")
OK_STATES = ("DRY_RUN_OK", "DELIVERED") + PENDING_STATES
# Overall result of the command.
OVERALL = ("DRY_RUN_OK", "DELIVERED", "PENDING", "NOTHING_TO_DELIVER", "FAILED_DELIVERY", "REFUSED")
EXIT_OK, EXIT_FAILED, EXIT_CANNOT_START = 0, 1, 2


def _bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def record_path(rec):
    return "data/updates/%s/%s/data.json" % (rec["update_id"], rec["content_sha256"][:8])


def build_files(rec, main_index, now):
    """The three files of the PR. main_index: parsed data/site-data/index.json of main, or None when main has none.
    Raises D.DeliveryError("MAIN_INDEX_UNREADABLE") when main's index is not an adp-site-data/v1 object."""
    uid = rec["update_id"]
    with tempfile.TemporaryDirectory() as td:
        idx = S.export_site_data([rec], td, now, states=(rec["review_status"],), preview=True)
        with open(os.path.join(td, "updates", uid + ".json"), "rb") as f:
            detail = f.read()
    if not idx["items"]:
        raise D.DeliveryError("NOT_EXPORTABLE")
    new_item = idx["items"][0]
    if main_index is None:
        merged = idx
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
    return {record_path(rec): _bytes(rec), "data/site-data/updates/%s.json" % uid: detail, SITE_INDEX_PATH: _bytes(merged)}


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
        "Human review inside this PR (nothing below was done automatically):",
        "1. Check the claims against the upstream source.",
        "2. To publish: set `review_status` PUBLISHED with `approval` and `publication` in the record and in the detail record, "
        "set `preview_not_published` false in the detail labels and the index, `published` true in the index.",
        "3. Add the `human_review` marker (decision, reviewed_by, reviewed_at, reviewed_content_sha256, reviewed_record_sha256) to the index item and the detail, "
        "digest computed after the last edit (docs/ops/publication-boundary.md).",
        "4. Run `PYTHONPATH=src python3 -m adp.cli publish-check` on the PR branch. Merging without these steps publishes nothing: publish-check fails closed.",
    ]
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
    if rec.get("review_status") != "REVIEW_REQUIRED":
        errs.append("NOT_REVIEW_REQUIRED")  # the agent never delivers an approved or published record
    if execute and rec.get("synthetic"):
        errs.append("SYNTHETIC_RECORD")
    if out_dir is not None:
        from . import dual as DU  # a dual-agent run directory delivers only fully verified dual artifacts
        errs += DU.delivery_problems(out_dir, uid, rec, expect_dual)
        from . import verification_receipt as VR  # a directory bound to a run decision delivers only receipt-covered, post-run bound artifacts
        errs += VR.delivery_problems(out_dir, uid)
    return errs


def run_delivery(reg, gate_cfg, out_dir, now, remote, published, open_prs, execute=False, base_tip=None, expect_dual=False, state_dir=None, package=None):
    """Returns the result dict (also the content of delivery-result.json). Never writes to a remote unless execute is True
    and the remote itself allows writes. remote: SimulatedRemote or GhApiRemote with read_main_file.
    state_dir (with package): committed run state root. The PR of an update then also carries its persisted state (adp.run_state.delivery_files);
    an update without a complete, consistent state is REFUSED_RECORD with a STATE_* reason code. Default None: unchanged behavior."""
    from . import run_state as RUNS  # lazy: run_state imports dual and input_manifest, which import agentic, which imports this module
    summ, loaded = load_accepted(out_dir)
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
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic
    try:
        GC.require_current_prompt_contract()
    except GC.ContractError as e:
        res["results"].append({"update_id": None, "state": "REFUSED_RECORD", "reason_code": e.code, "branch": None})
        return finish("REFUSED", EXIT_CANNOT_START)
    # Gate again over the stored run directory: it proves the records still equal what the validator accepted.
    delivering = {uid: r for uid, r in loaded if isinstance(r, dict)}
    pub = {u: v for u, v in (published or {}).items()
           if not (u in delivering and v.get("content_sha256") == delivering[u].get("content_sha256"))}
    own = {branch_name(u, r["content_sha256"]) for u, r in delivering.items() if "content_sha256" in r}
    # Candidate Gate: Quality Gate plus publication-contract/2; correction candidates are compared with their approved base on main.
    gate = CG.run_candidate_gate(os.path.join(out_dir, "run"), reg, gate_cfg, pub, set(open_prs or ()) - own, now,
                                 base_records=CG.base_records_from_main(remote, list(delivering.values())))
    res["gate_verdict"] = gate["verdict"]
    failed = False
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
        try:
            raw = remote.read_main_file(SITE_INDEX_PATH)
            main_index = json.loads(raw.decode("utf-8")) if raw is not None else None
            files = build_files(rec, main_index, now)
            if state_dir:
                files.update(RUNS.delivery_files(state_dir, package or summ.get("package"), uid, rec["content_sha256"]))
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
            failed = True
            continue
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
    if all(s in PENDING_STATES for s in states):
        return finish("PENDING", EXIT_OK)
    return finish("DELIVERED" if execute else "DRY_RUN_OK", EXIT_OK)
