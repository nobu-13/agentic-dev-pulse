"""Verification receipt of a Scheduled Task run (adp-verification-receipt/v1). Local files only, no network, no model, no secret.

`run-targets-verify` issues a receipt on exit 0. Later stages of a bound run directory (dual-register-run, dual-integration-prepare,
dual-ingest, analyze-ingest, deliver) re-derive the receipt from trusted inputs and refuse when it is missing, invalid or mismatched.

Trust model (see docs/ops/phase-1.1-final-defect-closure/receipt-threat-model.md): the receipt and its receipt_sha256 are NOT a permit. A
sha256 that the writer computes itself proves nothing against a writer who also edits the file. The receipt is accepted only when every value
it binds equals a value derived now from independent inputs: the decision copy and plan hash of the run-binding marker that
analyze-prepare --run-decision wrote, the Input Bundles on disk, the committed run state, and the CURRENT prompt contract of this code.
There is no key and no secret. One actor who rewrites receipt, marker, bundles and state together is outside this check (documented limit).

The pre-generation receipt never carries an AI output hash. Output hashes are bound afterwards in an append-only post-run record that
references the receipt sha256 (verification-postrun.jsonl).
"""
import json
import os
import re

from .util import canonical_json, iso, read_json, sha256_text

SCHEMA = "adp-verification-receipt/v1"
MARKER_SCHEMA = "adp-run-binding/v1"
POSTRUN_SCHEMA = "adp-receipt-postrun/v1"
CONSUMPTION_SCHEMA = "adp-receipt-consumption/v1"
RECEIPT_FILE = "verification-receipt.json"
MARKER_FILE = "run-binding.json"
CONSUMPTION_FILE = "verification-receipt-consumption.jsonl"
POSTRUN_FILE = "verification-postrun.jsonl"
MANIFEST_FILE = "dual-run-manifest.json"
MANIFEST_BINDING_KEY = "run_binding_sha256"
SYSTEM_MAX_SESSION_CAP = 5  # packages/<id>/package.json max_updates_per_session; a binding above it is never valid
MODES = ("ANALYZE", "RESUME")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
# Keys that would bind an AI output artifact into the pre-generation receipt (refused anywhere in the receipt).
OUTPUT_KEYS = ("output", "outputs", "output_sha256", "output_hash", "output_hashes", "analysis_output", "final_output", "output_artifacts")
RECEIPT_KEYS = {"receipt_schema_version", "run_id", "package", "decision_sha256", "plan_sha256", "session_cap", "prompt_generation_id",
                "generator_contract", "result", "order", "issued_at", "targets", "receipt_sha256"}
TARGET_KEYS = {"update_id", "execution_mode", "source_id", "version", "source_commit", "expected_hash", "input_bundle_sha256", "run_state_sha256"}


class ReceiptError(ValueError):
    def __init__(self, code, detail=""):
        super().__init__("%s%s" % (code, ": " + detail if detail else ""))
        self.code = code


def _sha(obj):
    return sha256_text(canonical_json(obj))


def decision_sha256(decision):
    return _sha(decision)


def run_id_for(decision):
    """Deterministic run id: derived from the decision and the plan hash it names. Another decision or plan is another run."""
    return "run-" + _sha({"decision_sha256": decision_sha256(decision), "plan_sha256": decision.get("plan_sha256")})[:24]


def generator_contract_fingerprint(entry):
    from . import generator_contracts as GC  # lazy: generator_contracts imports agentic
    return _sha(GC.prompt_contract_stamp(entry))


def _with_hash(body, field):
    return dict(body, **{field: _sha(body)})


def _hash_ok(doc, field):
    if not isinstance(doc, dict) or not isinstance(doc.get(field), str):
        return False
    rest = {k: v for k, v in doc.items() if k != field}
    return _sha(rest) == doc[field]


def atomic_write_json(path, obj):
    """Temp file in the same directory, fsync, then rename: a reader sees the old file or the whole new one, never half of it."""
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, ".tmp-%d-%s" % (os.getpid(), os.path.basename(path)))
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def _append_line(path, obj):
    line = (canonical_json(obj) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line)
        os.fsync(fd)
    finally:
        os.close(fd)


def _read_lines(path):
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                out.append(json.loads(ln))
    return out


# ---------------------------------------------------------------------------------------------- run binding marker

def manifest_binding_sha256(out_dir):
    """The binding hash that dual-prepare recorded in dual-run-manifest.json, or None (no manifest, unreadable, or never bound)."""
    try:
        v = read_json(os.path.join(out_dir, MANIFEST_FILE)).get(MANIFEST_BINDING_KEY)
    except (OSError, ValueError, AttributeError):
        return None
    return v if isinstance(v, str) else None


def is_bound(out_dir):
    """True when run-binding.json exists OR the dual manifest names a binding. Deleting the marker of a directory that dual-prepare already
    bound therefore keeps the directory bound, and check() then refuses it (RECEIPT_BINDING_UNREADABLE)."""
    return os.path.isfile(os.path.join(out_dir, MARKER_FILE)) or manifest_binding_sha256(out_dir) is not None


def write_binding(out_dir, decision, session_cap, selected, now):
    """analyze-prepare --run-decision: bind this directory to the decision. From now on the later stages need a valid receipt.
    A new binding invalidates a receipt of an earlier run by removing it (the run id no longer matches anyway)."""
    body = {"schema_version": MARKER_SCHEMA, "run_id": run_id_for(decision), "package": decision.get("package"),
            "decision_sha256": decision_sha256(decision), "plan_sha256": decision.get("plan_sha256"), "session_cap": session_cap,
            "selected": sorted(selected), "decision": decision, "created_at": iso(now)}
    atomic_write_json(os.path.join(out_dir, MARKER_FILE), _with_hash(body, "binding_sha256"))
    rp = os.path.join(out_dir, RECEIPT_FILE)
    if os.path.isfile(rp):
        os.remove(rp)
    return body


def read_binding(out_dir):
    try:
        m = read_json(os.path.join(out_dir, MARKER_FILE))
    except (OSError, ValueError):
        raise ReceiptError("RECEIPT_BINDING_UNREADABLE", "run-binding.json")
    if not isinstance(m, dict) or m.get("schema_version") != MARKER_SCHEMA or not _hash_ok(m, "binding_sha256"):
        raise ReceiptError("RECEIPT_BINDING_INVALID", "run-binding.json")
    return m


# ---------------------------------------------------------------------------------------------- issue

def state_sha256(state_root, package, update_id, content_sha256):
    from . import run_state as RUNS  # lazy: run_state imports dual, which imports this module
    p = os.path.join(RUNS.item_dir(state_root, package, update_id, content_sha256), RUNS.STATE_FILE)
    with open(p, "rb") as f:
        import hashlib
        return hashlib.sha256(f.read()).hexdigest()


def _bundle_facts(path):
    from . import agentic as AG
    b = read_json(path)
    cand = b.get("candidate") or {}
    sids = cand.get("source_ids") or []
    return {"update_id": b.get("update_id"), "input_bundle_sha256": AG.input_sha256(b), "version": cand.get("version"),
            "source_id": sids[0] if sids else None, "source_commit": (b.get("provenance") or {}).get("tag_commit_sha"),
            "expected_hash": cand.get("content_sha256")}


def build_receipt(decision, targets, bundle_paths, plan_hash, session_cap, now, order=1, state_root=None):
    """targets: {"analyze": {uid: hash}, "resume": {uid: hash}} (validate_decision output). bundle_paths: {uid: path of the bundle}.
    The caller has already verified the bundles against the decision; this only records what was verified."""
    from . import generator_contracts as GC
    entry = GC.current_prompt_contract()
    rows = []
    for mode, key in (("ANALYZE", "analyze"), ("RESUME", "resume")):
        for uid, h in sorted(targets[key].items()):
            f = _bundle_facts(bundle_paths[uid])
            st = state_sha256(state_root, decision["package"], uid, h) if (mode == "RESUME" and state_root) else None
            rows.append({"update_id": uid, "execution_mode": mode, "source_id": f["source_id"], "version": f["version"],
                         "source_commit": f["source_commit"], "expected_hash": h, "input_bundle_sha256": f["input_bundle_sha256"],
                         "run_state_sha256": st})
    body = {"receipt_schema_version": SCHEMA, "run_id": run_id_for(decision), "package": decision["package"],
            "decision_sha256": decision_sha256(decision), "plan_sha256": plan_hash, "session_cap": session_cap,
            "prompt_generation_id": entry["generation"], "generator_contract": generator_contract_fingerprint(entry),
            "result": "PASS", "order": order, "issued_at": iso(now), "targets": rows}
    return _with_hash(body, "receipt_sha256")


def next_order(out_dir, run_id):
    try:
        prev = read_json(os.path.join(out_dir, RECEIPT_FILE))
        if isinstance(prev, dict) and prev.get("run_id") == run_id and isinstance(prev.get("order"), int):
            return prev["order"] + 1
    except (OSError, ValueError):
        pass
    return 1


def revoke(out_dir):
    """A failed or aborted verification leaves no receipt: an earlier one is removed (fail closed)."""
    p = os.path.join(out_dir, RECEIPT_FILE)
    if os.path.isfile(p):
        os.remove(p)


def write_receipt(out_dir, receipt):
    atomic_write_json(os.path.join(out_dir, RECEIPT_FILE), receipt)


# ---------------------------------------------------------------------------------------------- check

def check(out_dir, decision=None, plan_sha=None, state_root=None, expected_cap=None):
    """Re-derive and compare. Returns (receipt or None, [problem codes]). Never trusts a value only because the receipt says so.
    decision / plan_sha / state_root / expected_cap are optional extra trusted inputs (the Agent's run-receipt-check passes them)."""
    from . import generator_contracts as GC
    from . import run_state as RUNS
    probs = []
    try:
        marker = read_binding(out_dir)
    except ReceiptError as e:
        return None, [e.code]
    rp = os.path.join(out_dir, RECEIPT_FILE)
    if not os.path.isfile(rp):
        return None, ["RECEIPT_MISSING"]
    try:
        r = read_json(rp)
    except (OSError, ValueError):
        return None, ["RECEIPT_UNREADABLE"]
    if not isinstance(r, dict):
        return None, ["RECEIPT_UNREADABLE"]
    if _contains_output_key(r):
        return r, ["RECEIPT_ILLEGAL_OUTPUT_BINDING"]
    if set(r) != RECEIPT_KEYS or r.get("receipt_schema_version") != SCHEMA or not isinstance(r.get("targets"), list):
        return r, ["RECEIPT_SCHEMA"]
    if not _hash_ok(r, "receipt_sha256"):
        return r, ["RECEIPT_TAMPERED"]
    if r.get("result") != "PASS":
        probs.append("RECEIPT_RESULT_NOT_PASS")
    named = manifest_binding_sha256(out_dir)
    if named is not None and named != marker["binding_sha256"]:
        return r, ["RECEIPT_BINDING_CHANGED"]  # the marker is not the one dual-prepare recorded
    dec = marker["decision"]
    if decision_sha256(dec) != marker["decision_sha256"] or run_id_for(dec) != marker["run_id"] or dec.get("plan_sha256") != marker["plan_sha256"]:
        return r, ["RECEIPT_BINDING_INVALID"]
    if r["run_id"] != marker["run_id"]:
        probs.append("RECEIPT_OTHER_RUN")
    if r["decision_sha256"] != marker["decision_sha256"]:
        probs.append("RECEIPT_DECISION_MISMATCH")
    if r["plan_sha256"] != marker["plan_sha256"]:
        probs.append("RECEIPT_PLAN_MISMATCH")
    if decision is not None and (decision_sha256(decision) != r["decision_sha256"]):
        probs.append("RECEIPT_DECISION_CHANGED")
    if plan_sha is not None and plan_sha != r["plan_sha256"]:
        probs.append("RECEIPT_PLAN_MISMATCH")
    cap = marker["session_cap"]
    if not isinstance(cap, int) or isinstance(cap, bool) or not 1 <= cap <= SYSTEM_MAX_SESSION_CAP:
        return r, probs + ["RECEIPT_CAP_MISMATCH"]
    try:
        want = RUNS.validate_decision(dec, marker["package"], marker["session_cap"])
    except ValueError:
        return r, probs + ["RECEIPT_DECISION_INVALID"]
    if expected_cap is not None and expected_cap != cap:
        probs.append("RECEIPT_CAP_MISMATCH")
    if r["session_cap"] != cap or r["package"] != marker["package"]:
        probs.append("RECEIPT_CAP_MISMATCH" if r["session_cap"] != cap else "RECEIPT_OTHER_RUN")
    rows = r["targets"]
    if len(rows) > cap or len({x.get("update_id") for x in rows if isinstance(x, dict)}) > cap:
        probs.append("RECEIPT_CAP_EXCEEDED")
    try:
        entry = GC.current_prompt_contract()
    except GC.ContractError:
        return r, probs + ["RECEIPT_PROMPT_GENERATION_STALE"]
    if r["prompt_generation_id"] != entry["generation"] or r["generator_contract"] != generator_contract_fingerprint(entry):
        probs.append("RECEIPT_PROMPT_GENERATION_MISMATCH")
    if not isinstance(r.get("order"), int) or isinstance(r["order"], bool) or r["order"] < 1:
        probs.append("RECEIPT_ORDER")
    if not isinstance(r.get("issued_at"), str) or r["issued_at"] < marker["created_at"]:
        probs.append("RECEIPT_STALE")  # issued before the directory was bound to this decision
    by_id = {}
    for x in rows:
        if not isinstance(x, dict) or set(x) != TARGET_KEYS:
            return r, probs + ["RECEIPT_SCHEMA"]
        by_id[x["update_id"]] = x
    expect = {u: ("ANALYZE", h) for u, h in want["analyze"].items()}
    expect.update({u: ("RESUME", h) for u, h in want["resume"].items()})
    if set(by_id) != set(expect):
        probs.append("RECEIPT_TARGET_SET_MISMATCH")
    for uid, x in by_id.items():
        if uid in expect:
            mode, h = expect[uid]
            if x["execution_mode"] != mode:
                probs.append("RECEIPT_MODE_MISMATCH")
            if x["expected_hash"] != h:
                probs.append("RECEIPT_EXPECTED_HASH_MISMATCH")
        if x["run_state_sha256"] is not None:
            # Without a state root the run state is not compared. The committed state advances legitimately during the run
            # (role checkpoints), so only the pre-run run-receipt-check, which gets --state-root, compares it.
            if state_root is not None:
                try:
                    if state_sha256(state_root, r["package"], uid, x["expected_hash"]) != x["run_state_sha256"]:
                        probs.append("RECEIPT_RUN_STATE_CHANGED")
                except (OSError, ValueError, RUNS.RunStateError):
                    probs.append("RECEIPT_RUN_STATE_CHANGED")
    sel = set(marker["selected"])
    if not sel <= set(by_id):
        probs.append("RECEIPT_TARGET_SET_MISMATCH")
    in_dir = os.path.join(out_dir, "analysis-input")
    have = sorted(f[:-5] for f in os.listdir(in_dir) if f.endswith(".json")) if os.path.isdir(in_dir) else []
    for uid in have:
        if uid not in by_id:
            probs.append("RECEIPT_TARGET_NOT_APPROVED")
    for uid in sorted(sel & set(by_id)):
        p = os.path.join(in_dir, uid + ".json")
        try:
            f = _bundle_facts(p)
        except (OSError, ValueError, KeyError, AttributeError):
            probs.append("RECEIPT_INPUT_MISSING")
            continue
        x = by_id[uid]
        if f["input_bundle_sha256"] != x["input_bundle_sha256"]:
            probs.append("RECEIPT_INPUT_MISMATCH")
        if f["expected_hash"] != x["expected_hash"]:
            probs.append("RECEIPT_EXPECTED_HASH_MISMATCH")
        if f["version"] != x["version"]:
            probs.append("RECEIPT_VERSION_MISMATCH")
        if f["source_commit"] != x["source_commit"] or f["source_id"] != x["source_id"]:
            probs.append("RECEIPT_SOURCE_MISMATCH")
    return r, sorted(set(probs))


def _contains_output_key(o):
    if isinstance(o, dict):
        return any(k in OUTPUT_KEYS or _contains_output_key(v) for k, v in o.items())
    if isinstance(o, list):
        return any(_contains_output_key(v) for v in o)
    return False


def require(out_dir, **kw):
    """No-op for a directory that is not bound to a decision (manual flow). For a bound directory: the valid receipt, or ReceiptError."""
    if not is_bound(out_dir):
        return None
    r, probs = check(out_dir, **kw)
    if probs:
        raise ReceiptError(probs[0], "%d problem(s): %s" % (len(probs), ", ".join(probs[:6])))
    return r


# ---------------------------------------------------------------------------------------------- consumption and post-run record

def consumed(out_dir):
    return {(x.get("receipt_sha256"), x.get("key")) for x in _read_lines(os.path.join(out_dir, CONSUMPTION_FILE))}


def require_unused(out_dir, receipt, key):
    if (receipt["receipt_sha256"], key) in consumed(out_dir):
        raise ReceiptError("RECEIPT_REUSED", "%s was already used for %s" % (receipt["receipt_sha256"][:12], key))


def consume(out_dir, receipt, key, now):
    require_unused(out_dir, receipt, key)
    _append_line(os.path.join(out_dir, CONSUMPTION_FILE),
                 {"schema_version": CONSUMPTION_SCHEMA, "receipt_sha256": receipt["receipt_sha256"], "run_id": receipt["run_id"], "key": key,
                  "consumed_at": iso(now)})


def record_postrun(out_dir, receipt, role, status, outputs, now, key):
    """Append-only: the output hashes of a registered role, bound to the receipt by its sha256. This is where AI output hashes live."""
    _append_line(os.path.join(out_dir, POSTRUN_FILE),
                 {"schema_version": POSTRUN_SCHEMA, "receipt_sha256": receipt["receipt_sha256"], "run_id": receipt["run_id"], "role": role,
                  "status": status, "key": key, "outputs": dict(sorted(outputs.items())), "recorded_at": iso(now)})


def postrun_problems(out_dir, receipt, manifest):
    """The registered roles of the dual manifest must each have a post-run entry that names THIS receipt and equals the frozen hashes."""
    probs = []
    try:
        entries = _read_lines(os.path.join(out_dir, POSTRUN_FILE))
    except ValueError:
        return ["RECEIPT_POSTRUN_UNREADABLE"]
    ids = {x["update_id"] for x in receipt["targets"]}
    for role, run in sorted(manifest["runs"].items()):
        if run["status"] != "COMPLETED":
            continue
        mine = [e for e in entries if e.get("role") == role and e.get("status") == "COMPLETED"]
        if not mine:
            probs.append("RECEIPT_POSTRUN_MISSING")
            continue
        last = mine[-1]
        if last.get("receipt_sha256") != receipt["receipt_sha256"] or last.get("run_id") != receipt["run_id"]:
            probs.append("RECEIPT_POSTRUN_OTHER_RECEIPT")
        frozen = {u: o["output_sha256"] for u, o in (run.get("outputs") or {}).items()}
        if last.get("outputs") != dict(sorted(frozen.items())):
            probs.append("RECEIPT_POSTRUN_MISMATCH")
        if not set(frozen) <= ids:
            probs.append("RECEIPT_TARGET_NOT_APPROVED")
    return sorted(set(probs))


def ingest_check(out_dir, manifest):
    """dual-ingest and AG.ingest: bound directories need the valid receipt and the post-run binding of every completed role."""
    r = require(out_dir)
    if r is None:
        return None
    probs = postrun_problems(out_dir, r, manifest)
    if probs:
        raise ReceiptError(probs[0], ", ".join(probs))
    return r


def delivery_problems(out_dir, uid):
    """Reason codes (RECEIPT_*) that keep an artifact of a bound directory from delivery. Empty for a directory that is not bound."""
    if out_dir is None or not is_bound(out_dir):
        return []
    r, probs = check(out_dir)
    if probs:
        return [probs[0]]
    if uid not in {x["update_id"] for x in r["targets"]}:
        return ["RECEIPT_TARGET_NOT_APPROVED"]
    mp = os.path.join(out_dir, "dual-run-manifest.json")
    if not os.path.isfile(mp):
        return ["RECEIPT_POSTRUN_MISSING"]
    try:
        man = read_json(mp)
        probs = postrun_problems(out_dir, r, man)
    except (OSError, ValueError, KeyError, TypeError):
        return ["RECEIPT_POSTRUN_UNREADABLE"]
    return probs[:1]

