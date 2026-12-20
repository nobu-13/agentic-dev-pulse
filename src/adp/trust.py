"""Trust boundary of a Scheduled Task run (WP-OPS-05.3). Pure checks with injected runners, no network, no writes.

Trust model. A run reads from a clone whose origin must be GitHub. Where the origin is an internal gateway, the run may
still READ when a human approved a gateway isolation profile, but such a read is only PASS_UNATTESTED and the Write
Gate stays BLOCKED. Trust states:

  CANONICAL_GITHUB            configured URLs match github.com and the repository identity matches. A URL match does
                              not prove who the communication partner is.
  ATTESTED_GATEWAY            declared only. No attestation mechanism exists, so no code path returns or accepts it.
  UNATTESTED_GATEWAY_APPROVED a human approved the gateway profile. Read only (DRY_RUN). Never writes.
  UNKNOWN_GATEWAY             origin is not GitHub and no valid approved profile matches it (fail closed).
  IDENTITY_MISMATCH           the repository numeric ID does not match the pin, is missing, or the pin is unset.
  ENDPOINT_UNREADABLE         the origin or the repository ID could not be read.
  CODE_INTEGRITY_MISMATCH     the checked-out code is not the pinned commit, or the clone is not intact and clean.

Limits that are documented on purpose:
  * The repository numeric ID identifies a repository. It does not prove that the endpoint answering is GitHub.
  * A fixed commit SHA does not prove the trust of the git binary, Python, the runtime or the agent. Several SHAs
    obtained from the same gateway are not independent verification.
  * The profile host_sha256 is an aid to identify a configured host. It is not proof of authenticity.
  * The gh API real connection target cannot be confirmed from here, so api_endpoint is always NOT_VERIFIABLE in the
    real CLI and the Write Gate cannot reach WRITE_CONDITIONS_MET through it.

Problem texts never contain URLs or hosts.
"""
import hashlib
import json
import os
import posixpath
import re
import subprocess

from . import scheduled as SC
from .adapters import assert_read_only_args, read_only_runner  # noqa: F401 (READ_ONLY_POLICY guard, re-exported)

TRUST_STATES = ("CANONICAL_GITHUB", "ATTESTED_GATEWAY", "UNATTESTED_GATEWAY_APPROVED", "UNKNOWN_GATEWAY",
                "IDENTITY_MISMATCH", "ENDPOINT_UNREADABLE", "CODE_INTEGRITY_MISMATCH")
ID_STATES = ("ID_MATCH", "ID_MISMATCH", "ID_MISSING", "ID_FETCH_FAILED", "ID_PIN_UNSET")
READ_PASS = ("PASS_CANONICAL", "PASS_UNATTESTED")
WRITE_VERDICTS = ("BLOCKED", "NOT_VERIFIABLE", "WRITE_CONDITIONS_MET")
PROFILE_SCHEMA = "adp-gateway-profile/v1"
PROVENANCE_SCHEMA = "adp-trust-provenance/v1"
TRACKER_SLUG = "nobu-13/agentic-dev-pulse"
TRACKER_REPO_ID = 1486524687
WRITE_ENV = "ADP_ENABLE_REMOTE_WRITES"
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
TRUSTED_DIRS = ("data/", "docs/evidence/", "docs/approvals/", "evidence/")
AUTHENTICITY_NOTE = ("A manifest produced on an unattested path does not prove authenticity: it records what was "
                     "checked, not who the communication partner was.")
PROFILE_KEYS = {"schema", "profile_id", "state", "human_approved", "approval_ref", "scheme", "host_sha256", "port",
                "repo_path_prefix", "repository", "repo_numeric_id", "pinned_commit", "expected_node_id"}
PROFILE_REQUIRED = PROFILE_KEYS - {"expected_node_id"}
FAILURE_ISSUE_PHRASES = ("failure Issue", "gh issue", "/issues")
FAILURE_ISSUE_RE = re.compile(r"\b(?:open|opens|create|creates|file|files|post|posts|raise|raises)\s+(?:an?\s+)?(?:\w+\s+)?issue\b",
                              re.IGNORECASE)


HUMAN_ISSUE_RE = re.compile(r"\bhuman\s+(?:may|can|should)\s+(?:open|create|file)\s+an?\s+issue\b", re.IGNORECASE)


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def host_hash(host):
    """sha256 of the lowercase host name. An aid to identify a configured host, not proof of authenticity."""
    return sha256_hex(host.lower().encode("utf-8"))


def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("utf-8")


# ------------------------------------------------------------------ gateway profile
_URL_RE = re.compile(r"^(https)://([a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?)(?::([0-9]{1,5}))?(/[A-Za-z0-9._/-]*)$")
_PREFIX_RE = re.compile(r"^(?:/[A-Za-z0-9._-]+)*$")


def _git_work_tree_root(cwd):
    out = SC._git_urls(["rev-parse", "--show-toplevel"], cwd)
    return os.path.realpath(out[0]) if out and len(out) == 1 else None


def _is_inside(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def load_profile(path, clone_dir):
    """(profile dict or None, problem codes). Any problem means UNKNOWN_GATEWAY (fail closed)."""
    if not path:
        return None, ["PROFILE_MISSING"]
    root = _git_work_tree_root(clone_dir)
    if root is None:
        return None, ["CLONE_NOT_A_WORK_TREE"]
    if not os.path.isfile(path):
        return None, ["PROFILE_MISSING"]
    if _is_inside(path, root) or _is_inside(os.path.abspath(path), root):
        return None, ["PROFILE_INSIDE_CLONE"]
    try:
        with open(path, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, ValueError):
        return None, ["PROFILE_UNREADABLE"]
    return _check_profile(p)


def _check_profile(p):
    if not isinstance(p, dict):
        return None, ["PROFILE_NOT_OBJECT"]
    probs = []
    if set(p) - PROFILE_KEYS:
        probs.append("PROFILE_UNKNOWN_KEY")
    if PROFILE_REQUIRED - set(p):
        probs.append("PROFILE_MISSING_KEY")
    if probs:
        return None, probs
    if p["schema"] == "ATTESTED_GATEWAY" or p["state"] == "ATTESTED_GATEWAY":
        return None, ["ATTESTATION_NOT_AVAILABLE"]
    if p["schema"] != PROFILE_SCHEMA:
        probs.append("PROFILE_BAD_SCHEMA")
    if not isinstance(p["profile_id"], str) or not re.match(r"^[A-Za-z0-9._-]{1,80}$", p["profile_id"]):
        probs.append("PROFILE_BAD_ID")
    if p["state"] != "APPROVED":
        probs.append("PROFILE_NOT_APPROVED")
    if p["human_approved"] is not True:
        probs.append("PROFILE_NOT_HUMAN_APPROVED")
    if not isinstance(p["approval_ref"], str) or not p["approval_ref"].strip():
        probs.append("PROFILE_NO_APPROVAL_REF")
    if p["scheme"] != "https":
        probs.append("PROFILE_BAD_SCHEME")
    if not isinstance(p["host_sha256"], str) or not SHA256_RE.match(p["host_sha256"]):
        probs.append("PROFILE_BAD_HOST_HASH")
    if type(p["port"]) is not int or not 1 <= p["port"] <= 65535:
        probs.append("PROFILE_BAD_PORT")
    if not isinstance(p["repo_path_prefix"], str) or not _PREFIX_RE.match(p["repo_path_prefix"]) or ".." in p["repo_path_prefix"].split("/"):
        probs.append("PROFILE_BAD_PREFIX")
    if p["repository"] != TRACKER_SLUG:
        probs.append("PROFILE_BAD_REPOSITORY")
    if type(p["repo_numeric_id"]) is not int or p["repo_numeric_id"] != TRACKER_REPO_ID:
        probs.append("PROFILE_BAD_REPO_ID")
    if not isinstance(p["pinned_commit"], str) or not SHA_RE.match(p["pinned_commit"].lower()):
        probs.append("PROFILE_BAD_COMMIT")
    if "expected_node_id" in p and not isinstance(p["expected_node_id"], str):
        probs.append("PROFILE_BAD_NODE_ID")
    return (None, probs) if probs else (p, [])


def url_matches_profile(url, profile):
    """Strict match of one URL against the profile: exact scheme, host hash, port and path. No normalisation."""
    if not isinstance(url, str) or not _URL_RE.match(url):
        return False
    m = _URL_RE.match(url)
    host, port, path = m.group(2), m.group(3), m.group(4)
    if host.startswith("xn--") or ".xn--" in host or ".." in host:
        return False
    if host_hash(host) != profile["host_sha256"]:
        return False
    if (int(port) if port is not None else 443) != profile["port"]:
        return False
    base = profile["repo_path_prefix"] + "/" + TRACKER_SLUG
    return path in (base, base + ".git")


def gateway_urls_match(profile, cwd):
    """True only when exactly one fetch URL and every push URL of origin match the profile."""
    fetch = SC.actual_origin(cwd)
    pushes = SC.actual_push_urls(cwd)
    if fetch is None or pushes is None:
        return False
    return url_matches_profile(fetch, profile) and all(url_matches_profile(u, profile) for u in pushes)


# ------------------------------------------------------------------ repository identity
def repo_identity_state(fetch_id_fn, pinned_id):
    """ID_* state. fetch_id_fn() returns the numeric repository ID, None when absent, and raises on failure.
    The ID identifies a repository. It does not prove that the endpoint is GitHub."""
    if pinned_id is None or isinstance(pinned_id, bool) or not isinstance(pinned_id, int):
        return "ID_PIN_UNSET"
    try:
        got = fetch_id_fn()
    except Exception:  # any fetch failure is a failure, never a pass
        return "ID_FETCH_FAILED"
    if got is None or isinstance(got, bool) or not isinstance(got, int):
        return "ID_MISSING"
    return "ID_MATCH" if got == pinned_id else "ID_MISMATCH"


def default_fetch_id(slug, client=None):
    """Read only: GET repos/<slug> through the GET-only GhApiClient and return .id."""
    from . import adapters as A
    client = client or A.GhApiClient()

    def fetch():
        r = client.get("repos/%s" % slug)
        if r.status != 200:
            raise RuntimeError("status")
        return json.loads(r.body.decode("utf-8")).get("id")
    return fetch


# ------------------------------------------------------------------ code integrity
def default_run(args, cwd):
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.SubprocessError):
        return 127, ""
    return r.returncode, r.stdout


def check_code_integrity(cwd, pinned_commit, run=default_run):
    """Named PASS/FAIL checks: HEAD equals the pin, not shallow, git fsck --full --strict, clean tree (untracked files
    count, ignored files do not; no local exclude is whitelisted). Documented limit: a fixed SHA does not prove the
    git binary, Python, runtime or agent, and several SHAs from one gateway are not independent verification."""
    pin = pinned_commit.lower() if isinstance(pinned_commit, str) else ""
    code, out = run(["git", "rev-parse", "HEAD"], cwd)
    head = out.strip().lower() if code == 0 else None
    checks = {"HEAD_PINNED": "PASS" if SHA_RE.match(pin) and head == pin else "FAIL"}
    code, out = run(["git", "rev-parse", "--is-shallow-repository"], cwd)
    checks["NOT_SHALLOW"] = "PASS" if code == 0 and out.strip() == "false" else "FAIL"
    code, _ = run(["git", "fsck", "--full", "--strict"], cwd)
    checks["FSCK"] = "PASS" if code == 0 else "FAIL"
    code, out = run(["git", "status", "--porcelain", "--untracked-files=all"], cwd)
    checks["CLEAN_TREE"] = "PASS" if code == 0 and not out.strip() else "FAIL"
    return {"head": head, "checks": checks, "ok": all(v == "PASS" for v in checks.values())}


def head_unchanged(before, after):
    return bool(before) and before == after


def check_contract_documents(root):
    """Problems (list of codes) in the formal contract documents: run-prompt.md and the two package definitions
    (every *.json in the scheduled-tasks directory except daily.json, the unified list of packages) must exist, parse, name the same step ids, state DRY_RUN, state the
    READ_ONLY_POLICY with its limit (not a platform permission), and none may instruct a failure Issue."""
    base = os.path.join(root, "docs", "ops", "scheduled-tasks")
    probs, texts, steps = [], {}, {}
    try:
        defs = sorted(n for n in os.listdir(base) if n.endswith(".json") and n != "daily.json")
    except OSError:
        defs = []
    if len(defs) != 2:
        probs.append("CONTRACT_DEFINITIONS_NOT_TWO")
    for name in ["run-prompt.md"] + defs:
        try:
            with open(os.path.join(base, name), encoding="utf-8") as f:
                texts[name] = f.read()
        except OSError:
            probs.append("CONTRACT_MISSING:" + name)
    for name in defs:
        if name in texts:
            try:
                steps[name] = [s.get("id") for s in json.loads(texts[name])["steps"]]
            except (ValueError, KeyError, TypeError, AttributeError):
                probs.append("CONTRACT_INVALID:" + name)
    if len(steps) == 2 and len({tuple(v) for v in steps.values()}) != 1:
        probs.append("CONTRACT_STEPS_DIFFER")
    for name, text in texts.items():
        if "DRY_RUN" not in text:
            probs.append("CONTRACT_NO_DRY_RUN:" + name)
        scan = HUMAN_ISSUE_RE.sub("", text)  # a human opening an Issue by hand is allowed wording
        if any(ph in scan for ph in FAILURE_ISSUE_PHRASES) or FAILURE_ISSUE_RE.search(scan):
            probs.append("CONTRACT_FAILURE_ISSUE:" + name)
        if "READ_ONLY_POLICY" not in text or "not a platform permission" not in text:
            probs.append("CONTRACT_NO_READ_ONLY_POLICY:" + name)
    return probs


# ------------------------------------------------------------------ read gate
def _record(trust_state, verdict, **kw):
    r = {"trust_state": trust_state, "verdict": verdict, "write_gate": "BLOCKED", "reasons": []}
    r.update(kw)
    return r


def _fail(state, reasons, **kw):
    r = _record(state, "FAIL_" + state, **kw)
    r["reasons"] = list(reasons)
    return r


def _id_failure_state(id_state):
    return "ENDPOINT_UNREADABLE" if id_state == "ID_FETCH_FAILED" else "IDENTITY_MISMATCH"


def evaluate_read_gate(definition, repo, cwd, pinned_commit=None, repo_id_pin=None, profile_path=None,
                       delivery_mode="DRY_RUN", env=None, fetch_id_fn=None, run=default_run, profile_sha256=None):
    """Read Gate record. Verdicts: PASS_CANONICAL, PASS_UNATTESTED (never the plain word PASS), FAIL_<trust state>.
    A read pass never implies a write pass: write_gate is always BLOCKED here."""
    env = os.environ if env is None else env
    fetch_id_fn = fetch_id_fn or default_fetch_id(repo)
    mode = delivery_mode
    writes_env = env.get(WRITE_ENV) == "1"
    base = {"delivery_mode": mode, "remote_writes_env_set": writes_env, "id_state": None, "integrity": None,
            "profile_id": None, "human_approved_profile": False, "profile_sha256": None}
    problems = SC.verify_actual_origin(definition, repo, None, cwd)
    if not problems:
        id_state = repo_identity_state(fetch_id_fn, repo_id_pin)
        base["id_state"] = id_state
        if id_state != "ID_MATCH":
            return _fail(_id_failure_state(id_state), [id_state], **base)
        if pinned_commit is None:
            return _fail("CODE_INTEGRITY_MISMATCH", ["PIN_UNSET"], **base)  # no integrity check, no canonical pass
        integ = check_code_integrity(cwd, pinned_commit, run)
        base["integrity"] = integ
        if not integ["ok"]:
            return _fail("CODE_INTEGRITY_MISMATCH", [k for k, v in integ["checks"].items() if v != "PASS"], **base)
        r = _record("CANONICAL_GITHUB", "PASS_CANONICAL", **base)
        r["note"] = "configuration URL match does not prove the communication partner"
        return r
    if SC.actual_origin(cwd) is None or SC.actual_push_urls(cwd) is None:
        return _fail("ENDPOINT_UNREADABLE", ["ORIGIN_UNREADABLE"], **base)
    profile, pprobs = load_profile(profile_path, cwd)
    if profile is None:
        return _fail("UNKNOWN_GATEWAY", pprobs, **base)
    base["profile_id"], base["human_approved_profile"] = profile["profile_id"], True
    try:
        with open(profile_path, "rb") as f:
            base["profile_sha256"] = sha256_hex(f.read())
    except OSError:
        return _fail("UNKNOWN_GATEWAY", ["PROFILE_UNREADABLE"], **base)
    if profile_sha256 is not None and base["profile_sha256"] != str(profile_sha256).lower():
        return _fail("UNKNOWN_GATEWAY", ["PROFILE_SHA256_MISMATCH"], **base)
    if pinned_commit is not None and str(pinned_commit).lower() != profile["pinned_commit"].lower():
        return _fail("CODE_INTEGRITY_MISMATCH", ["PINNED_COMMIT_MISMATCH"], **base)
    if repo_id_pin is not None and repo_id_pin != profile["repo_numeric_id"]:
        return _fail("IDENTITY_MISMATCH", ["REPO_ID_PIN_MISMATCH"], **base)
    if not gateway_urls_match(profile, cwd):
        return _fail("UNKNOWN_GATEWAY", ["PROFILE_URL_MISMATCH"], **base)
    id_state = repo_identity_state(fetch_id_fn, profile["repo_numeric_id"])
    base["id_state"] = id_state
    if id_state != "ID_MATCH":
        return _fail(_id_failure_state(id_state), [id_state], **base)
    integ = check_code_integrity(cwd, profile["pinned_commit"], run)
    base["integrity"] = integ
    if not integ["ok"]:
        return _fail("CODE_INTEGRITY_MISMATCH", [k for k, v in integ["checks"].items() if v != "PASS"], **base)
    if mode != "DRY_RUN":
        return _fail("UNKNOWN_GATEWAY", ["DELIVERY_MODE_NOT_DRY_RUN"], **base)
    if writes_env:
        return _fail("UNKNOWN_GATEWAY", ["REMOTE_WRITES_ENV_SET"], **base)
    r = _record("UNATTESTED_GATEWAY_APPROVED", "PASS_UNATTESTED", **base)
    r["note"] = "read only; the gateway is unattested and never allowed to write"
    return r


# ------------------------------------------------------------------ write gate
WRITE_CONDITION_KEYS = ("trusted_human_environment", "canonical_fetch_url", "canonical_push_urls", "id_state",
                        "api_endpoint_verification", "human_approval_ref", "target_commit", "file_list",
                        "delivery_mode", "writes_env", "execute_flag", "quality_gate", "human_gate_approved")


def evaluate_write_gate(read_record, conditions):
    """BLOCKED unless trust_state is CANONICAL_GITHUB and every condition is explicitly satisfied. A condition that
    cannot be checked makes the result NOT_VERIFIABLE, which is treated as blocked and never converted to a pass."""
    if not isinstance(read_record, dict) or read_record.get("trust_state") != "CANONICAL_GITHUB" \
            or read_record.get("verdict") != "PASS_CANONICAL":
        return "BLOCKED"
    c = conditions if isinstance(conditions, dict) else {}
    hard = [
        c.get("trusted_human_environment") is True,
        c.get("canonical_fetch_url") is True,
        c.get("canonical_push_urls") is True,
        c.get("id_state") == "ID_MATCH",
        isinstance(c.get("human_approval_ref"), str) and bool(c.get("human_approval_ref").strip()),
        isinstance(c.get("target_commit"), str) and bool(SHA_RE.match(c["target_commit"].lower())),
        isinstance(c.get("file_list"), (list, tuple)) and len(c["file_list"]) > 0,
        c.get("delivery_mode") == "EXECUTE",
        c.get("writes_env") == "1",
        c.get("execute_flag") is True,
        c.get("quality_gate") in ("PASS", "REVIEW"),
        c.get("human_gate_approved") is True,
    ]
    if not all(hard):
        return "BLOCKED"
    api = c.get("api_endpoint_verification")
    if api == "VERIFIED":
        return "WRITE_CONDITIONS_MET"
    if api in (None, "NOT_VERIFIABLE"):
        return "NOT_VERIFIABLE"
    return "BLOCKED"


# ------------------------------------------------------------------ delivery gate (Draft PR only)
DELIVERY_PASS = "DELIVERY_GATE_PASSED"
DELIVERY_BLOCKED = "DELIVERY_GATE_BLOCKED"
RUNTIME_PASS = "RUNTIME_GATE_PASSED"
RUNTIME_BLOCKED = "RUNTIME_GATE_BLOCKED"
DELIVERY_NOTE = ("api_endpoint=NOT_VERIFIABLE. The gateway behind gh api is not proven authentic. The gate checks that the "
                 "clone, the REST repository identity and the REST main tip agree; it does not prove who answered.")


def default_api(path):
    """GET one REST path through the read-only GhApiClient (`gh api --method GET`). Parsed JSON, or None when it cannot be read."""
    from .adapters import AdapterError, GhApiClient  # lazy: keeps this module's import graph unchanged
    try:
        r = GhApiClient().get(path)
        return r.json() if r.status == 200 else None
    except (AdapterError, OSError, subprocess.SubprocessError):
        return None


def evaluate_runtime_gate(definition, repo, repo_dir, run=default_run, api=None):
    """Runtime Gate: is this clone exactly the current main of the tracker repository? No human-typed SHA, no profile and
    no origin URL host is used. Returns {"verdict", "reasons", "head", "checks"}. Never marks api_endpoint_verification VERIFIED."""
    api = api or default_api
    reasons = []
    tracker = ((definition.get("repository") if isinstance(definition, dict) else None) or {}).get("tracker")
    if not isinstance(tracker, str) or tracker.lower() != TRACKER_SLUG or str(repo).lower() != TRACKER_SLUG:
        reasons.append("REPO_NOT_TRACKER")
    cwd = repo_dir or os.getcwd()
    code, out = run(["git", "rev-parse", "HEAD"], cwd)
    head = out.strip().lower() if code == 0 else None
    info = api("repos/%s" % TRACKER_SLUG)
    rid = info.get("id") if isinstance(info, dict) else None
    if not isinstance(rid, int) or isinstance(rid, bool) or rid != TRACKER_REPO_ID or \
            str((info or {}).get("full_name", "")).lower() != TRACKER_SLUG:
        reasons.append("REPO_ID_MISMATCH")
    ref = api("repos/%s/git/ref/heads/main" % TRACKER_SLUG)
    tip = ((ref or {}).get("object") or {}).get("sha") if isinstance(ref, dict) else None
    tip = tip.lower() if isinstance(tip, str) else None
    if not head or not tip or not SHA_RE.match(tip) or head != tip:
        reasons.append("HEAD_NOT_REMOTE_MAIN_TIP")
    checks = check_code_integrity(cwd, head, run) if head else {"checks": {}, "ok": False}
    for name, v in checks["checks"].items():
        if v != "PASS" and name != "HEAD_PINNED":
            reasons.append(name + "_FAILED")
    return {"verdict": RUNTIME_BLOCKED if reasons else RUNTIME_PASS, "reasons": reasons, "head": head, "remote_main_tip": tip,
            "checks": checks["checks"], "api_endpoint_verification": real_api_endpoint_verification()}


def evaluate_delivery_gate(definition, repo, repo_dir, execute, writes_env, expect_dual, run=default_run, api=None):
    """Delivery Gate for a real `deliver --execute` (Draft PR creation only). The Runtime Gate must pass and --execute,
    ADP_ENABLE_REMOTE_WRITES=1 and --expect-dual must all be present. Returns a dict with "verdict"."""
    res = evaluate_runtime_gate(definition, repo, repo_dir, run=run, api=api)
    reasons = list(res["reasons"])
    if execute is not True:
        reasons.append("EXECUTE_FLAG_MISSING")
    if writes_env != "1":
        reasons.append("WRITES_ENV_NOT_SET")
    if expect_dual is not True:
        reasons.append("EXPECT_DUAL_MISSING")
    res.update(verdict=DELIVERY_BLOCKED if reasons else DELIVERY_PASS, reasons=reasons)
    return res


def real_api_endpoint_verification():
    """The real connection target of `gh api` cannot be confirmed, so this never returns VERIFIED."""
    return "NOT_VERIFIABLE"


# ------------------------------------------------------------------ provenance
MANIFEST_KEYS = ("schema", "run_id", "created_at", "trust_state", "read_verdict", "write_gate", "repository",
                 "repo_numeric_id", "id_state", "pinned_commit", "head_before", "head_after", "profile_id",
                 "profile_sha256", "delivery_mode", "artifacts", "authenticity_note", "manifest_sha256")


MANIFEST_WRITE_GATES = ("BLOCKED", "NOT_VERIFIABLE")  # the read gate never opens the write gate
EXPECTED_READ_VERDICT = {"CANONICAL_GITHUB": "PASS_CANONICAL", "UNATTESTED_GATEWAY_APPROVED": "PASS_UNATTESTED"}


def _in_trusted_dir(path):
    """True when path, after removing empty and '.' segments, resolving '..' and ignoring case and backslashes,
    lies in or equals a trusted directory."""
    p = posixpath.normpath(path.replace("\\", "/").lower()).lstrip("/")
    return any(p == t.rstrip("/") or p.startswith(t) for t in TRUSTED_DIRS)


def _manifest_hash(m):
    return sha256_hex(canonical_json({k: v for k, v in m.items() if k != "manifest_sha256"}))


def build_provenance_manifest(read_record, artifacts, run_id, created_at, repository, repo_numeric_id, pinned_commit,
                              head_before, head_after, profile_sha256=None, profile_id=None):
    """artifacts: {relative path: bytes (hashed here) or a 64 hex sha256 string}."""
    arts = []
    for path in sorted(artifacts):
        v = artifacts[path]
        arts.append({"path": path, "sha256": v if isinstance(v, str) else sha256_hex(v)})
    state = read_record["trust_state"]
    m = {"schema": PROVENANCE_SCHEMA, "run_id": run_id, "created_at": created_at, "trust_state": state,
         "read_verdict": read_record["verdict"],
         "write_gate": read_record.get("write_gate") if state == "CANONICAL_GITHUB"
         and read_record.get("write_gate") in MANIFEST_WRITE_GATES else "BLOCKED",
         "repository": repository, "repo_numeric_id": repo_numeric_id, "id_state": read_record.get("id_state"),
         "pinned_commit": pinned_commit, "head_before": head_before, "head_after": head_after,
         "profile_id": None if state == "CANONICAL_GITHUB" else profile_id, "profile_sha256": profile_sha256,
         "delivery_mode": read_record.get("delivery_mode"), "artifacts": arts, "authenticity_note": AUTHENTICITY_NOTE}
    m["manifest_sha256"] = _manifest_hash(m)
    return m


def verify_provenance_manifest(manifest, artifact_root, pinned_commit, repo_id_pin, profile_sha256=None):
    """Deterministic offline verification. Returns a sorted list of problem codes (empty: consistent).
    artifact_root is a directory, or a dict {relative path: bytes or sha256 hex}."""
    if not isinstance(manifest, dict):
        return ["BAD_SCHEMA"]
    probs = set()
    for k in MANIFEST_KEYS:
        if k not in manifest:
            probs.add("MISSING_FIELD")
    if set(manifest) - set(MANIFEST_KEYS):
        probs.add("UNKNOWN_FIELD")
    if manifest.get("schema") != PROVENANCE_SCHEMA:
        probs.add("BAD_SCHEMA")
    state = manifest.get("trust_state")
    if state == "ATTESTED_GATEWAY":
        probs.add("ATTESTED_NOT_AVAILABLE")
    elif state not in TRUST_STATES or state in ("UNKNOWN_GATEWAY", "IDENTITY_MISMATCH", "ENDPOINT_UNREADABLE",
                                                 "CODE_INTEGRITY_MISMATCH"):
        probs.add("BAD_TRUST_STATE")
    if manifest.get("id_state") != "ID_MATCH" or manifest.get("repo_numeric_id") != repo_id_pin:
        probs.add("ID_NOT_MATCH")
    if not SHA_RE.match(str(pinned_commit or "").lower()) or str(manifest.get("pinned_commit")).lower() != str(pinned_commit).lower():
        probs.add("COMMIT_MISMATCH")
    if not manifest.get("head_before") or manifest.get("head_before") != manifest.get("head_after") \
            or str(manifest.get("head_after")).lower() != str(pinned_commit or "").lower():
        probs.add("HEAD_CHANGED")
    if state != "CANONICAL_GITHUB" and manifest.get("write_gate") != "BLOCKED":
        probs.add("WRITE_GATE_NOT_BLOCKED")
    if state == "CANONICAL_GITHUB" and manifest.get("write_gate") not in MANIFEST_WRITE_GATES:
        probs.add("WRITE_GATE_NOT_BLOCKED")
    if state in EXPECTED_READ_VERDICT and manifest.get("read_verdict") != EXPECTED_READ_VERDICT[state]:
        probs.add("BAD_READ_VERDICT")
    mode = manifest.get("delivery_mode")
    if mode not in ("DRY_RUN", "EXECUTE") or (state == "UNATTESTED_GATEWAY_APPROVED" and mode != "DRY_RUN"):
        probs.add("BAD_DELIVERY_MODE")
    if profile_sha256 is not None and manifest.get("profile_sha256") != profile_sha256:
        probs.add("PROFILE_MISMATCH")
    if state == "UNATTESTED_GATEWAY_APPROVED" and not manifest.get("profile_sha256"):
        probs.add("PROFILE_MISMATCH")
    arts = manifest.get("artifacts")
    if not isinstance(arts, list):
        probs.add("MISSING_FIELD")
        arts = []
    for a in arts:
        if not isinstance(a, dict) or set(a) != {"path", "sha256"} or not isinstance(a["path"], str):
            probs.add("UNKNOWN_FIELD")
            continue
        path = a["path"]
        if state != "CANONICAL_GITHUB" and _in_trusted_dir(path):
            probs.add("UNATTESTED_IN_TRUSTED_PATH")
        got = _artifact_sha(artifact_root, path)
        if got is None:
            probs.add("ARTIFACT_MISSING")
        elif got != a["sha256"]:
            probs.add("ARTIFACT_HASH_MISMATCH")
    if "manifest_sha256" in manifest and manifest.get("manifest_sha256") != _manifest_hash(manifest):
        probs.add("MANIFEST_HASH_MISMATCH")
    return sorted(probs)


def _artifact_sha(root, rel):
    if isinstance(root, dict):
        v = root.get(rel)
        return None if v is None else (v if isinstance(v, str) else sha256_hex(v))
    if os.path.isabs(rel) or ".." in rel.split("/") or "\\" in rel:
        return None
    p = os.path.join(root, *rel.split("/"))
    if not os.path.isfile(p) or not _is_inside(p, root):
        return None
    try:
        with open(p, "rb") as f:
            return sha256_hex(f.read())
    except OSError:
        return None
