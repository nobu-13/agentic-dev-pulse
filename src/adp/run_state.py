"""Committed run state of a Scheduled Task run (adp-run-state/v1). Pure local file checks, no network, no model call.

A scheduled run starts from a fresh clone and never relies on a temp workspace of an earlier run. Everything that is needed to
skip, resume or deliver an update is therefore kept in files that are committed to the repository:

  <state_root>/<package>/<update_id>/<content8>/
    input-manifest.json     Reproducible Input Manifest (adp-input-manifest/v1), verified offline before it is stored
    agent-A-output.json     Agent A output
    agent-B-output.json     Agent B output
    integration-output.json Integration output
    record.json             the update record built by dual-ingest (REVIEW_REQUIRED, never approved)
    gate-result.json        Quality Gate result
    review-digest.json      record content hash and Review Digest (adp.publish_check.review_digest) of record.json
    state.json              stage, candidate content hash, input hashes and the sha256 of every file above

`content8` is the first 8 hex digits of the candidate content hash, so a changed source content opens a new directory and an old
state is never overwritten. A stored artifact is never replaced by different bytes (ARTIFACT_CONFLICT).

decide() compares the plan (which already compares the candidates with the published data and with open PRs and orphan branches)
with this committed state and answers, per candidate, what the run does: skip, deliver without AI, resume at a role, or analyze.
A run in which no candidate needs a role has the outcome NO_AI_ANALYSIS: no Agent A, Agent B or Integration run is started.
It fails closed: a corrupt or stale state stops that candidate instead of re-analyzing it.
"""
import os
import re

from . import dual as DU
from . import input_manifest as IM
from . import publish_check as PC
from .util import canonical_json, iso, read_json, sha256_bytes, write_json

SCHEMA = "adp-run-state/v1"
DECISION_SCHEMA = "adp-run-decision/v1"
STATE_FILE = "state.json"
DEFAULT_STATE_ROOT = "evidence/runs"
ARTIFACTS = {"manifest": "input-manifest.json", "agent_a": "agent-A-output.json", "agent_b": "agent-B-output.json",
             "integration": "integration-output.json", "record": "record.json", "gate_result": "gate-result.json",
             "review_digest": "review-digest.json"}
REQUIRED_FOR = {"PREPARED": ("manifest",), "AGENTS_DONE": ("manifest", "agent_a", "agent_b"),
                "INTEGRATION_DONE": ("manifest", "agent_a", "agent_b", "integration"),
                "INGESTED": tuple(ARTIFACTS)}
STAGES = ("NONE", "PREPARED", "AGENTS_DONE", "INTEGRATION_DONE", "INGESTED")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,119}$")
PKG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")


class RunStateError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def item_dir(state_root, package, update_id, content_sha256):
    if not PKG_RE.match(package or "") or not ID_RE.match(update_id or "") or not SHA_RE.match(content_sha256 or ""):
        raise RunStateError("BAD_IDENTITY")
    return os.path.join(state_root, package, update_id, content_sha256[:8])


def _sha_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def stage_of(present):
    """Highest stage whose required artifacts are all present (a later artifact without an earlier one does not count)."""
    stage = "NONE"
    for s in STAGES[1:]:
        if all(a in present for a in REQUIRED_FOR[s]):
            stage = s
    return stage


def next_actions(present):
    """What a resumed run still has to do, from the artifacts present. Agent A and Agent B are independent of each other."""
    if "manifest" not in present:
        return ["PREPARE"]
    todo = [r for r, a in (("AGENT_A", "agent_a"), ("AGENT_B", "agent_b")) if a not in present]
    if todo:
        return todo
    if "integration" not in present:
        return ["INTEGRATION"]
    if not all(a in present for a in ("record", "gate_result", "review_digest")):
        return ["INGEST"]
    return []


def read_state(directory):
    """(state dict or None, problems). Recomputes the sha256 of every listed file; a missing, changed or unlisted file is a problem."""
    p = os.path.join(directory, STATE_FILE)
    if not os.path.isfile(p):
        return None, []
    try:
        st = read_json(p)
    except (OSError, ValueError):
        return None, ["STATE_UNREADABLE"]
    probs = []
    if not isinstance(st, dict) or st.get("schema_version") != SCHEMA or not isinstance(st.get("artifacts"), dict):
        return None, ["STATE_SCHEMA"]
    for name, h in st["artifacts"].items():
        if name not in ARTIFACTS or not SHA_RE.match(str(h)):
            probs.append("STATE_ARTIFACT_UNKNOWN:%s" % name)
            continue
        fp = os.path.join(directory, ARTIFACTS[name])
        if not os.path.isfile(fp):
            probs.append("ARTIFACT_MISSING:%s" % name)
        elif _sha_file(fp) != h:
            probs.append("ARTIFACT_HASH_MISMATCH:%s" % name)
    present = set(st["artifacts"])
    if st.get("stage") != stage_of(present):
        probs.append("STATE_STAGE_MISMATCH")
    return st, probs


def verify_item(directory):
    """Problems of one persisted item (empty: consistent). Beyond the file hashes it checks that the manifest verifies offline, that the
    manifest and the record belong to the identity of the state, that the outputs equal the hashes bound in the manifest, that the record
    is REVIEW_REQUIRED without a human_review marker and that review-digest.json equals the digest of record.json."""
    st, probs = read_state(directory)
    if st is None:
        return probs or ["STATE_MISSING"]
    if probs:
        return probs
    present = set(st["artifacts"])
    path = lambda n: os.path.join(directory, ARTIFACTS[n])  # noqa: E731
    if "manifest" in present:
        m = read_json(path("manifest"))
        if IM.verify_manifest(m):
            probs.append("MANIFEST_VERIFY_FAILED")
        if m["identity"]["update_id"] != st["update_id"] or m["input_bundle_sha256"] != st.get("input_bundle_sha256"):
            probs.append("MANIFEST_IDENTITY_MISMATCH")
        bound = m.get("outputs") or {}
        for name, key in (("agent_a", "agent_a_output_sha256"), ("agent_b", "agent_b_output_sha256"), ("integration", "integration_output_sha256")):
            if name in present and bound.get(key) is not None and DU.output_sha256(read_json(path(name))) != bound[key]:
                probs.append("OUTPUT_NOT_BOUND_TO_MANIFEST:%s" % name)
    if "record" in present:
        rec = read_json(path("record"))
        if rec.get("update_id") != st["update_id"] or rec.get("content_sha256") != st["candidate_content_sha256"]:
            probs.append("RECORD_IDENTITY_MISMATCH")
        if rec.get("review_status") != "REVIEW_REQUIRED" or "human_review" in rec:
            probs.append("RECORD_NOT_REVIEW_REQUIRED")
        if "review_digest" in present:
            dg = read_json(path("review_digest"))
            if dg.get("review_digest") != PC.review_digest(rec) or dg.get("record_content_sha256") != rec.get("content_sha256"):
                probs.append("REVIEW_DIGEST_MISMATCH")
    return probs


def _manifest_replaceable(old_bytes, new_bytes):
    """A manifest stored before the Integration run (outputs not bound) may be replaced by the same manifest with the outputs bound:
    the input part (input_manifest_sha256) must be identical and the stored one must not be bound yet."""
    import json
    old, new = json.loads(old_bytes), json.loads(new_bytes)
    unbound = any((old.get("outputs") or {}).get(k) is None for k in IM.OUTPUT_KEYS)
    return unbound and old.get("input_manifest_sha256") == new.get("input_manifest_sha256") and old.get("input_bundle_sha256") == new.get("input_bundle_sha256")


def persist(state_root, package, update_id, candidate_content_sha256, files, now, dual_manifest=None):
    """Copy artifacts into the committed state directory and rewrite state.json. `files`: {artifact name: source path}; the review digest is
    computed here from the record, never taken from the caller. Existing artifacts must stay byte-identical (ARTIFACT_CONFLICT), except that an unbound
    manifest may be replaced by the same manifest with the outputs bound. dual_manifest (the dual-run-manifest of --out) supplies the dual run id and the
    session labels that a resume needs. Returns the state dict. Nothing outside the item directory is written."""
    for name in files:
        if name not in ARTIFACTS or name == "review_digest":
            raise RunStateError("UNKNOWN_ARTIFACT", name)
    d = item_dir(state_root, package, update_id, candidate_content_sha256)
    old, probs = read_state(d)
    if probs:
        raise RunStateError("STATE_CORRUPT", ",".join(probs[:3]))
    contents = {}
    for name, src in files.items():
        with open(src, "rb") as f:
            contents[name] = f.read()
    manifest = None
    if "manifest" in contents or (old and "manifest" in old["artifacts"]):
        manifest = read_json(src_or(files, "manifest", d))
        errs = IM.verify_manifest(manifest)
        if errs:
            raise RunStateError("MANIFEST_VERIFY_FAILED", errs[0][0])
        if manifest["identity"]["update_id"] != update_id:
            raise RunStateError("MANIFEST_IDENTITY_MISMATCH")
    if "record" in contents:
        rec = read_json(files["record"])
        if rec.get("update_id") != update_id or rec.get("content_sha256") != candidate_content_sha256:
            raise RunStateError("RECORD_IDENTITY_MISMATCH")
        if rec.get("review_status") != "REVIEW_REQUIRED" or "human_review" in rec:
            raise RunStateError("RECORD_NOT_REVIEW_REQUIRED")
        contents["review_digest"] = (canonical_json({"schema_version": "adp-review-digest/v1", "update_id": update_id,
                                                      "record_content_sha256": rec["content_sha256"],
                                                      "review_digest": PC.review_digest(rec)}) + "\n").encode("utf-8")
        if "gate_result" not in contents and not (old and "gate_result" in old["artifacts"]):
            raise RunStateError("GATE_RESULT_REQUIRED")
    artifacts = dict(old["artifacts"]) if old else {}
    for name, data in contents.items():
        h = sha256_bytes(data)
        if name in artifacts and artifacts[name] != h:
            with open(os.path.join(d, ARTIFACTS[name]), "rb") as f:
                stored = f.read()
            if not (name == "manifest" and _manifest_replaceable(stored, data)):
                raise RunStateError("ARTIFACT_CONFLICT", name)
        artifacts[name] = h
    os.makedirs(d, exist_ok=True)
    for name, data in contents.items():
        with open(os.path.join(d, ARTIFACTS[name]), "wb") as f:
            f.write(data)
    st = {"schema_version": SCHEMA, "package": package, "update_id": update_id, "candidate_content_sha256": candidate_content_sha256,
          "input_bundle_sha256": manifest["input_bundle_sha256"] if manifest else (old or {}).get("input_bundle_sha256"),
          "input_manifest_sha256": manifest["input_manifest_sha256"] if manifest else (old or {}).get("input_manifest_sha256"),
          "stage": stage_of(set(artifacts)), "artifacts": dict(sorted(artifacts.items())), "updated_at": iso(now),
          "human_approved": False}
    if (old or {}).get("dual_run_id"):
        st["dual_run_id"], st["session_refs"] = old["dual_run_id"], dict(old.get("session_refs") or {})
    if dual_manifest:
        st["dual_run_id"] = dual_manifest["dual_run_id"]
        st["session_refs"] = {r: run.get("session_ref") for r, run in dual_manifest["runs"].items() if run.get("status") == "COMPLETED"}
    st["next_actions"] = next_actions(set(artifacts))
    write_json(os.path.join(d, STATE_FILE), st)
    return st


def restore(state_root, package, update_id, candidate_content_sha256, out_dir, now):
    """Rebuild a dual run directory from the committed state so that a run can continue after a partial failure. The caller first runs
    `analyze-prepare --select <update_id>` into its own out_dir (this writes plan.json) and replaces <out_dir>/analysis-input/<update_id>.json by
    the bundle of `manifest-rebuild` (its hash must equal the stored manifest, so the fresh bundle with a new fetch time is never used). This function then
    runs dual-prepare with the ORIGINAL dual run id (the stored outputs carry its run ids), copies the stored Agent A, Agent B and Integration
    outputs into their role directories and registers them as COMPLETED with their stored session labels. It never calls a model and never
    replaces a role output. Returns the list of next actions."""
    import shutil
    from . import agentic as AG
    d = item_dir(state_root, package, update_id, candidate_content_sha256)
    st, probs = read_state(d)
    probs = probs or verify_item(d)
    if st is None or probs:
        raise RunStateError("STATE_MISSING_OR_CORRUPT", ",".join(probs[:2]))
    if not st.get("dual_run_id") or "manifest" not in st["artifacts"]:
        raise RunStateError("STATE_NOT_RESTORABLE", "no dual run id or manifest stored")
    bp = os.path.join(out_dir, "analysis-input", update_id + ".json")
    if not os.path.isfile(bp):
        raise RunStateError("BUNDLE_MISSING", "run manifest-rebuild into analysis-input first")
    if AG.input_sha256(read_json(bp)) != st["input_bundle_sha256"]:
        raise RunStateError("BUNDLE_MISMATCH", "the rebuilt bundle differs from the stored manifest")
    DU.dual_prepare(out_dir, now, st["dual_run_id"])
    for role, name in (("A", "agent_a"), ("B", "agent_b"), ("INTEGRATION", "integration")):
        if name not in st["artifacts"]:
            continue
        if role == "INTEGRATION":
            DU.dual_integration_prepare(out_dir, now)
        dest = os.path.join(out_dir, DU.ROLE_DIR[role], update_id + ".json")
        shutil.copyfile(os.path.join(d, ARTIFACTS[name]), dest)
        DU.register_run(out_dir, role, "COMPLETED", now, (st.get("session_refs") or {}).get(role) or "restored-%s" % role.lower())
    return next_actions(set(st["artifacts"]))


def src_or(files, name, directory):
    return files[name] if name in files else os.path.join(directory, ARTIFACTS[name])


def files_from_dual_out(out_dir, manifest_dir, update_id):
    """Artifacts that exist in a dual-ingest or dual-run --out directory (and the manifest directory), by artifact name."""
    cand = {"manifest": IM.manifest_path(manifest_dir, update_id) if manifest_dir else None,
            "agent_a": os.path.join(out_dir, DU.ROLE_DIR["A"], update_id + ".json"),
            "agent_b": os.path.join(out_dir, DU.ROLE_DIR["B"], update_id + ".json"),
            "integration": os.path.join(out_dir, DU.ROLE_DIR["INTEGRATION"], update_id + ".json"),
            "record": os.path.join(out_dir, "run", "updates", update_id + ".json"),
            "gate_result": os.path.join(out_dir, "gate-result.json")}
    return {k: p for k, p in cand.items() if p and os.path.isfile(p)}


def delivery_files(state_root, package, update_id, content_sha256):
    """{repository path: bytes} of a complete (INGESTED) item for the delivery PR, or raises RunStateError. The PR carries the manifest, the three
    outputs, the record, the gate result, the review digest and state.json under evidence/runs/."""
    d = item_dir(state_root, package, update_id, content_sha256)
    st, probs = read_state(d)
    if st is None or probs:
        raise RunStateError("STATE_MISSING_OR_CORRUPT", ",".join(probs[:2]))
    if st["stage"] != "INGESTED":
        raise RunStateError("STATE_NOT_COMPLETE", st["stage"])
    probs = verify_item(d)
    if probs:
        raise RunStateError("STATE_INCONSISTENT", probs[0])
    out = {}
    for name in [STATE_FILE] + [ARTIFACTS[a] for a in ARTIFACTS]:
        with open(os.path.join(d, name), "rb") as f:
            out["evidence/runs/%s/%s/%s/%s" % (package, update_id, content_sha256[:8], name)] = f.read()
    return out


def decide(plan, state_root, bundle_hashes=None, open_pr_branches=()):
    """Per candidate action for a Scheduled Task run. plan: plan.json (adp-plan/v1). bundle_hashes: {update_id: input_sha256 of the bundle that
    analyze-prepare just built} (optional, compared with the stored manifest). open_pr_branches: names of open PR branches (read only), so that
    a candidate whose update_id has any open PR, whatever its hash, is not analyzed again.

    Actions: SKIP_PUBLISHED, SKIP_OPEN_PR, SKIP_ORPHAN_BRANCH, SKIP_NOT_PLANNED (plan excluded or deferred it), DELIVER_ONLY (state complete, no AI),
    RESUME (roles listed in next_actions), ANALYZE (nothing stored), STOP_STATE_CORRUPT, STOP_STATE_STALE. needs_ai is true for RESUME of a role
    and for ANALYZE. Outcome: NO_AI_ANALYSIS, AI_ANALYSIS_NEEDED, or STOPPED (collection failed, or an item stopped and nothing else needs AI)."""
    package = plan.get("package")
    bundle_hashes = bundle_hashes or {}
    open_ids = {b.split("/")[1] for b in open_pr_branches if isinstance(b, str) and b.startswith("adp/") and b.count("/") == 2}
    items = []
    for c in plan.get("candidates", []):
        uid, h = c["update_id"], c["content_sha256"]
        it = {"update_id": uid, "candidate_content_sha256": h, "plan_decision": c["decision"], "action": None, "needs_ai": False, "next_actions": [], "detail": None}
        items.append(it)
        dd = c.get("dedupe") or {}
        if c["decision"] == "UNCHANGED" or dd.get("published"):
            it.update(action="SKIP_PUBLISHED", detail="published record has the same content hash" if c["decision"] == "UNCHANGED" else "update_id is published")
            continue
        if c.get("reason_code") == "OPEN_PR_EXISTS" or dd.get("open_pr"):
            it.update(action="SKIP_OPEN_PR")
            continue
        if c.get("reason_code") == "ORPHAN_BRANCH" or dd.get("orphan_branch"):
            it.update(action="SKIP_ORPHAN_BRANCH", detail="a human decides what to do with the branch")
            continue
        if c["decision"] not in ("NEW", "CONTENT_UPDATE"):
            it.update(action="SKIP_NOT_PLANNED", detail=c.get("reason_code"))
            continue
        if uid in open_ids:
            it.update(action="SKIP_OPEN_PR", detail="an open PR exists for this update_id with another content hash")
            continue
        try:
            d = item_dir(state_root, package, uid, h)
        except RunStateError as e:
            it.update(action="STOP_STATE_CORRUPT", detail=e.code)
            continue
        st, probs = read_state(d)
        if st is None and not probs:
            it.update(action="ANALYZE", needs_ai=True, next_actions=["PREPARE"])
            continue
        probs = probs or verify_item(d)
        if probs:
            it.update(action="STOP_STATE_CORRUPT", detail=probs[0])
            continue
        if uid in bundle_hashes and st.get("input_bundle_sha256") and bundle_hashes[uid] != st["input_bundle_sha256"]:
            it.update(action="STOP_STATE_STALE", detail="the bundle built now differs from the stored manifest although the content hash is the same")
            continue
        na = next_actions(set(st["artifacts"]))
        if not na:
            it.update(action="DELIVER_ONLY", detail="analysis complete in committed state; no AI run needed")
        else:
            it.update(action="RESUME", needs_ai=any(x in ("AGENT_A", "AGENT_B", "INTEGRATION", "PREPARE") for x in na), next_actions=na)
    stopped = [i for i in items if i["action"].startswith("STOP")]
    needs_ai = [i for i in items if i["needs_ai"]]
    if plan.get("outcome") == "COLLECTION_FAILED":
        outcome = "STOPPED"
    elif needs_ai:
        outcome = "AI_ANALYSIS_NEEDED"
    elif stopped:
        outcome = "STOPPED"
    else:
        outcome = "NO_AI_ANALYSIS"
    counts = {}
    for i in items:
        counts[i["action"]] = counts.get(i["action"], 0) + 1
    return {"schema_version": DECISION_SCHEMA, "package": package, "plan_outcome": plan.get("outcome"), "outcome": outcome, "counts": counts,
            "analyze_or_resume": [i["update_id"] for i in needs_ai], "deliver_only": [i["update_id"] for i in items if i["action"] == "DELIVER_ONLY"],
            "stopped": [i["update_id"] for i in stopped], "items": items}
