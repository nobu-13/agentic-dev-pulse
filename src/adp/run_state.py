"""Committed run state of a Scheduled Task run (adp-run-state/v1). Pure local file checks, no network, no model call.

A scheduled run starts from a fresh clone and never relies on a temp workspace of an earlier run. Everything that is needed to
skip, resume or deliver an update is therefore kept in files that are committed to the repository:

  <state_root>/<package>/<update_id>/<content8>/
    input-manifest.json     Reproducible Input Manifest (adp-input-manifest/v1), verified offline before it is stored
    agent-A-output.json     Agent A output
    agent-B-output.json     Agent B output
    integration-output.json Integration output
    record.json             the update record built by dual-ingest (REVIEW_REQUIRED, never approved)
    gate-result.json        Quality Gate result of THIS update (checks of the update and of the run, verdict recomputed from them)
    review-digest.json      record content hash and Review Digest (adp.publish_check.review_digest) of record.json
    state.json              stage, candidate content hash, input hashes and the sha256 of every file above

`content8` is the first 8 hex digits of the candidate content hash, so a changed source content opens a new directory and an old
state is never overwritten. A stored artifact is never replaced by different bytes (ARTIFACT_CONFLICT).

Writes are atomic per file (temp file, then rename) and state.json is written last. A crash in between leaves files that state.json does not list
(UNLISTED_FILE) or a replaced manifest with the old hash (ARTIFACT_HASH_MISMATCH:manifest). decide() then stops that candidate (fail closed); running
the same persist again completes the write, because a leftover is accepted only when it is byte-identical to the artifact being persisted.

decide() compares the plan (which already compares the candidates with the published data and with open PRs and orphan branches)
with this committed state and answers, per candidate, what the run does: skip, deliver without AI, resume at a role, or analyze.
A run in which no candidate needs a role has the outcome NO_AI_ANALYSIS: no Agent A, Agent B or Integration run is started.
It fails closed: a corrupt or stale state stops that candidate instead of re-analyzing it.
"""
import json
import os
import re

from . import dual as DU
from . import input_manifest as IM
from . import limits as LIM
from . import publish_check as PC
from .util import canonical_json, iso, read_json, sha256_bytes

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
TMP_PREFIX = ".tmp-"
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


def _unlisted(directory, listed):
    """Files in the item directory that state.json does not list (leftover temp files of an interrupted write are ignored)."""
    ok = {STATE_FILE} | {ARTIFACTS[n] for n in listed if n in ARTIFACTS}
    return sorted(n for n in os.listdir(directory) if n not in ok and not n.startswith(TMP_PREFIX))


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
    probs += ["UNLISTED_FILE:%s" % n for n in _unlisted(directory, present)]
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
        if "integration" in present:
            # an Integration output exists, so the manifest must be bound to all outputs and to the current Integration input definition
            if any(bound.get(k) is None for k in IM.OUTPUT_KEYS):
                probs.append("MANIFEST_OUTPUTS_NOT_BOUND")
            elif bound.get("integration_generator") != IM.integration_generator_info():
                probs.append("INTEGRATION_GENERATOR_MISMATCH")
        for name, key in (("agent_a", "agent_a_output_sha256"), ("agent_b", "agent_b_output_sha256"), ("integration", "integration_output_sha256")):
            if name in present and bound.get(key) is not None and DU.output_sha256(read_json(path(name))) != bound[key]:
                probs.append("OUTPUT_NOT_BOUND_TO_MANIFEST:%s" % name)
    if "record" in present:
        rec = read_json(path("record"))
        if rec.get("update_id") != st["update_id"] or rec.get("content_sha256") != (st.get("record_content_sha256") or st["candidate_content_sha256"]):
            probs.append("RECORD_IDENTITY_MISMATCH")
        if rec.get("review_status") != "REVIEW_REQUIRED" or "human_review" in rec:
            probs.append("RECORD_NOT_REVIEW_REQUIRED")
        if "gate_result" in present:
            probs += gate_problems(read_json(path("gate_result")), st["update_id"])
        if "review_digest" in present:
            dg = read_json(path("review_digest"))
            if dg.get("review_digest") != PC.review_digest(rec) or dg.get("record_content_sha256") != rec.get("content_sha256"):
                probs.append("REVIEW_DIGEST_MISMATCH")
    return probs


def update_gate_result(gate, update_id):
    """The Quality Gate result of one update from a run-level gate-result.json: the checks of this update and the run-level checks (no update_id),
    with the verdict recomputed from them. A result that is already per update is kept when it names this update."""
    if gate.get("update_id") is not None:
        if gate["update_id"] != update_id:
            raise RunStateError("GATE_RESULT_FOREIGN", "the gate result belongs to another update")
        return gate
    checks = [c for c in gate.get("checks") or [] if c.get("update_id") in (None, update_id)]
    failed = [c for c in checks if c.get("result") == "FAILED"]
    verdict = "BLOCK" if any(c.get("severity") == "BLOCK" for c in failed) else ("REVIEW" if failed else "PASS")
    return {"schema": gate.get("schema"), "gate_version": gate.get("gate_version"), "update_id": update_id, "scope": "UPDATE_AND_RUN_LEVEL_CHECKS",
            "run_verdict": gate.get("verdict"), "verdict": verdict, "checks": checks, "reason_codes": sorted({c["id"] for c in failed})}


def gate_problems(gate, update_id):
    """Problems of a stored gate result: it must belong to this update, its verdict must follow from its checks and must not be BLOCK."""
    if not isinstance(gate, dict) or gate.get("update_id") != update_id:
        return ["GATE_RESULT_NOT_FOR_UPDATE"]
    try:
        if update_gate_result({k: v for k, v in gate.items() if k != "update_id"}, update_id)["verdict"] != gate.get("verdict"):
            return ["GATE_VERDICT_MISMATCH"]
    except (KeyError, TypeError):
        return ["GATE_RESULT_MALFORMED"]
    return ["GATE_VERDICT_BLOCK"] if gate.get("verdict") == "BLOCK" else []


def _manifest_replaceable(old_bytes, new_bytes):
    """A manifest stored before the Integration run (outputs not bound) may be replaced by the same manifest with the outputs bound:
    the input part (input_manifest_sha256) must be identical and the stored one must not be bound yet."""
    old, new = json.loads(old_bytes), json.loads(new_bytes)
    unbound = any((old.get("outputs") or {}).get(k) is None for k in IM.OUTPUT_KEYS)
    return unbound and old.get("input_manifest_sha256") == new.get("input_manifest_sha256") and old.get("input_bundle_sha256") == new.get("input_bundle_sha256")


def _write_atomic(path, data):
    """Write to a temp file in the same directory and rename, so a reader never sees a half-written file."""
    tmp = os.path.join(os.path.dirname(path), TMP_PREFIX + os.path.basename(path))
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _leftover_of(problem, directory, contents):
    """True when `problem` is the trace of an interrupted persist that the artifact now being persisted completes."""
    kind, _, arg = problem.partition(":")
    if kind == "UNLISTED_FILE":
        names = [n for n, f in ARTIFACTS.items() if f == arg]
    elif kind == "ARTIFACT_HASH_MISMATCH":
        names = [arg]
    else:
        return False
    return bool(names) and names[0] in contents and _sha_file(os.path.join(directory, ARTIFACTS[names[0]])) == sha256_bytes(contents[names[0]])


def persist(state_root, package, update_id, candidate_content_sha256, files, now, dual_manifest=None, record_content_sha256=None):
    """Copy artifacts into the committed state directory and rewrite state.json. `files`: {artifact name: source path}; the review digest is
    computed here from the record, never taken from the caller. Existing artifacts must stay byte-identical (ARTIFACT_CONFLICT), except that an unbound
    manifest may be replaced by the same manifest with the outputs bound. dual_manifest (the dual-run-manifest of --out) supplies the dual run id and the
    session labels that a resume needs. record_content_sha256 (re-analysis under a newer prompt generation only): the content hash the RECORD carries when the state key is a different
    target hash; default None means the record carries the key itself (every AI-DLC call). Returns the state dict. Nothing outside the item directory is written."""
    for name in files:
        if name not in ARTIFACTS or name == "review_digest":
            raise RunStateError("UNKNOWN_ARTIFACT", name)
    d = item_dir(state_root, package, update_id, candidate_content_sha256)
    old, probs = read_state(d)
    contents = {}
    for name, src in files.items():
        with open(src, "rb") as f:
            contents[name] = f.read()
    if "gate_result" in contents:
        try:
            gate = update_gate_result(json.loads(contents["gate_result"]), update_id)
        except ValueError:
            raise RunStateError("GATE_RESULT_MALFORMED")
        if gate.get("verdict") == "BLOCK":
            raise RunStateError("GATE_VERDICT_BLOCK")
        contents["gate_result"] = (canonical_json(gate) + "\n").encode("utf-8")
    # A crash between the artifact writes and state.json leaves new files that state.json does not list yet (or a replaced manifest with the
    # old hash). Running the same persist again completes it: such a leftover is accepted only when it equals what is being persisted now.
    probs = [p for p in probs if not _leftover_of(p, d, contents)]
    if probs:
        raise RunStateError("STATE_CORRUPT", ",".join(probs[:3]))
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
        if rec.get("update_id") != update_id or rec.get("content_sha256") != (record_content_sha256 or (old or {}).get("record_content_sha256") or candidate_content_sha256):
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
            if not (stored == data or (name == "manifest" and _manifest_replaceable(stored, data))):
                raise RunStateError("ARTIFACT_CONFLICT", name)
        artifacts[name] = h
    os.makedirs(d, exist_ok=True)
    for name, data in contents.items():
        _write_atomic(os.path.join(d, ARTIFACTS[name]), data)
    st = {"schema_version": SCHEMA, "package": package, "update_id": update_id, "candidate_content_sha256": candidate_content_sha256,
          "input_bundle_sha256": manifest["input_bundle_sha256"] if manifest else (old or {}).get("input_bundle_sha256"),
          "input_manifest_sha256": manifest["input_manifest_sha256"] if manifest else (old or {}).get("input_manifest_sha256"),
          "stage": stage_of(set(artifacts)), "artifacts": dict(sorted(artifacts.items())), "updated_at": iso(now),
          "human_approved": False}
    if record_content_sha256 or (old or {}).get("record_content_sha256"):  # re-analysis only: the key is the target hash, the record keeps the origin hash
        st["record_content_sha256"] = record_content_sha256 or old["record_content_sha256"]
    if (old or {}).get("dual_run_id"):
        st["dual_run_id"], st["session_refs"] = old["dual_run_id"], dict(old.get("session_refs") or {})
    if dual_manifest:
        st["dual_run_id"] = dual_manifest["dual_run_id"]
        st["session_refs"] = {r: run.get("session_ref") for r, run in dual_manifest["runs"].items() if run.get("status") == "COMPLETED"}
    st["next_actions"] = next_actions(set(artifacts))
    _write_atomic(os.path.join(d, STATE_FILE), (json.dumps(st, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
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
    # Only the files that state.json records (all of ARTIFACTS at INGESTED) plus state.json itself are delivered. The bytes that go into the
    # PR are the bytes that were hashed here, so a file changed between verification and reading is refused. Temporary files (.tmp-) and
    # any other file in the item directory are never read.
    if set(st["artifacts"]) != set(ARTIFACTS):
        raise RunStateError("STATE_INCONSISTENT", "ARTIFACT_SET")
    out = {}
    for name in [STATE_FILE] + [ARTIFACTS[a] for a in ARTIFACTS]:
        fp = os.path.join(d, name)
        if os.path.islink(fp) or not os.path.isfile(fp):
            raise RunStateError("STATE_INCONSISTENT", "NOT_A_REGULAR_FILE:%s" % name)
        with open(fp, "rb") as f:
            data = f.read()
        if name != STATE_FILE:
            key = next(a for a in ARTIFACTS if ARTIFACTS[a] == name)
            if sha256_bytes(data) != st["artifacts"][key]:
                raise RunStateError("STATE_INCONSISTENT", "ARTIFACT_HASH_MISMATCH:%s" % key)
        out["evidence/runs/%s/%s/%s/%s" % (package, update_id, content_sha256[:8], name)] = data
    return out


def decide(plan, state_root, bundle_hashes=None, open_pr_branches=(), expected_cap=None):
    """Per candidate action for a Scheduled Task run. plan: plan.json (adp-plan/v1). bundle_hashes: {update_id: input_sha256 of the bundle that
    analyze-prepare just built} (optional, compared with the stored manifest). open_pr_branches: names of open PR branches (read only), so that
    a candidate whose update_id has any open PR, whatever its hash, is not analyzed again.

    Actions: SKIP_PUBLISHED, SKIP_OPEN_PR, SKIP_ORPHAN_BRANCH, SKIP_NOT_PLANNED (plan excluded or deferred it), DELIVER_ONLY (state complete, no AI),
    RESUME (roles listed in next_actions), ANALYZE (nothing stored), STOP_STATE_CORRUPT, STOP_STATE_STALE. needs_ai is true for RESUME of a role
    and for ANALYZE. Outcome: NO_AI_ANALYSIS, AI_ANALYSIS_NEEDED, or STOPPED (collection failed, or an item stopped and nothing else needs AI)."""
    package = plan.get("package")
    bundle_hashes = bundle_hashes or {}
    # OPS-003 D: the plan's own limits are re-checked here, independent of how the plan was built. expected_cap is the cap read
    # from the scheduled definition. A missing, altered or inconsistent limit stops the run before any AI role is chosen.
    limit_errs = LIM.check_plan_limits(plan, expected_cap)
    if limit_errs:
        raise RunStateError("PLAN_LIMITS_INVALID", "; ".join("%s %s" % e for e in limit_errs)[:300])
    lim = plan.get("limits") or {}
    this_run = set(lim["this_run"]) if "this_run" in lim else None
    cand_ids = [c.get("update_id") for c in plan.get("candidates", [])]
    if len(cand_ids) != len(set(cand_ids)):
        raise RunStateError("DUPLICATE_CANDIDATE", "the plan lists an update_id more than once")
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
        if this_run is not None and uid not in this_run:
            it.update(action="SKIP_NOT_PLANNED", detail="CARRIED_OVER_SESSION_CAP")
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
    cap = lim.get("effective_session_cap")
    if cap is not None and len(needs_ai) > cap:  # ANALYZE and RESUME items share the same per-run cap (cumulative)
        raise RunStateError("SESSION_CAP_EXCEEDED", "%d items need AI, effective cap %d" % (len(needs_ai), cap))
    if cap is not None and len(bundle_hashes) > cap:
        raise RunStateError("SESSION_CAP_EXCEEDED", "%d bundles built, effective cap %d" % (len(bundle_hashes), cap))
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
            "stopped": [i["update_id"] for i in stopped], "items": items,
            "effective_session_cap": cap, "carried_over": sorted(lim.get("carried_over") or []),
            "plan_sha256": plan_sha256(plan)}


def plan_sha256(plan):
    """sha256 of the canonical JSON of a plan. The decision records it, so a decision cannot be reused with another plan."""
    return sha256_bytes(canonical_json(plan).encode("utf-8"))


def validate_decision(decision, package, expected_cap=None):
    """Check a run-decision.json before any target is prepared from it. Raises RunStateError('DECISION_INVALID', ...).
    Returns {'analyze': {update_id: candidate content sha256}, 'resume': {...}} for the items that need an AI role."""
    def bad(why):
        raise RunStateError("DECISION_INVALID", why)
    if not isinstance(decision, dict):
        bad("decision is not an object")
    if decision.get("schema_version") != DECISION_SCHEMA:
        bad("schema_version")
    if decision.get("package") != package:
        bad("package %r is not %r" % (decision.get("package"), package))
    if decision.get("outcome") != "AI_ANALYSIS_NEEDED":
        bad("outcome %r" % (decision.get("outcome"),))
    items = decision.get("items")
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        bad("items")
    ids = [i.get("update_id") for i in items]
    if not all(isinstance(u, str) and ID_RE.match(u) for u in ids) or len(ids) != len(set(ids)):
        bad("items have a missing, malformed or duplicate update_id")
    aor = decision.get("analyze_or_resume")
    if not isinstance(aor, list) or len(aor) != len(set(aor)):
        bad("analyze_or_resume is not a list without duplicates")
    ai = [i for i in items if i.get("needs_ai") is True and i.get("action") in ("ANALYZE", "RESUME")]
    if sorted(aor) != sorted(i["update_id"] for i in ai):
        bad("analyze_or_resume differs from the items that need AI")
    for i in ai:
        if not isinstance(i.get("candidate_content_sha256"), str) or not SHA_RE.match(i["candidate_content_sha256"]):
            bad("candidate_content_sha256 of %s" % i["update_id"])
    cap = decision.get("effective_session_cap")
    if not isinstance(cap, int) or isinstance(cap, bool) or cap < 1:
        bad("effective_session_cap")
    if expected_cap is not None and cap != expected_cap:
        bad("effective_session_cap %r differs from the definition's %r" % (cap, expected_cap))
    if len(aor) > cap or not aor:
        bad("%d items need AI, cap %d" % (len(aor), cap))
    if not isinstance(decision.get("plan_sha256"), str) or not SHA_RE.match(decision["plan_sha256"]):
        bad("plan_sha256")
    return {"analyze": {i["update_id"]: i["candidate_content_sha256"] for i in ai if i["action"] == "ANALYZE"},
            "resume": {i["update_id"]: i["candidate_content_sha256"] for i in ai if i["action"] == "RESUME"}}
