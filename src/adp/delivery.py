"""GitHub Delivery: branch, write, read-back, PR, duplicate re-checks. Dry-run by default.

The Remote interface has the method set of the 07C SimulatedRemote (main_tip, run_on_main, branch_exists,
pr_exists, write_branch, read_branch, changed_paths, create_pr) plus count_prs for the post-creation duplicate check.
Real GitHub access exists only as GhApiRemote (REST through `gh api`, never GraphQL). It does nothing unless it is
constructed with enabled=True, and writes also need ADP_ENABLE_REMOTE_WRITES=1. Phase 1 tests run only the simulated one.
"""
import base64
import json
import os
import re

from .util import branch_name, canonical_json, content8, sha256_bytes, sha256_text

PROTECTED = {"main", "master", "HEAD"}
ALLOWED_PREFIXES = ("data/", "evidence/")
BRANCH_RE = re.compile(r"^adp/[a-z0-9][a-z0-9._-]{2,119}/[0-9a-f]{8}$")
PATH_RE = re.compile(r"^[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*$")
WRITE_ENV = "ADP_ENABLE_REMOTE_WRITES"
# Result states of deliver(). The Scheduled Task prompt and the `deliver` command name exactly these (a test pins it).
STATES = ("DRY_RUN_OK", "DELIVERED", "REFUSED_GATE", "REFUSED_INPUT", "STOPPED_ALREADY_PUBLISHED", "STOPPED_BRANCH_EXISTS",
          "STOPPED_PR_EXISTS", "STOPPED_BASE_MOVED", "FAILED_READBACK", "FAILED_UNEXPECTED_PATHS", "DUPLICATE_PR_DETECTED")


class DeliveryError(Exception):
    def __init__(self, code, detail=None):
        super().__init__(code)
        self.code = code
        self.detail = detail  # optional sanitized diagnostic (step, HTTP status, short message); never headers, tokens or bodies


def guard_branch(name):
    if name in PROTECTED or not BRANCH_RE.match(name or ""):
        raise DeliveryError("BRANCH_NOT_ALLOWED")


_HTTP_RE = re.compile(r"\(HTTP (\d{3})\)")


def _step_name(method, path):
    seg = path.split("?")[0].split("/")
    if method != "GET" and seg[0] == "pulls":
        return "create_pr"
    if method != "GET" and seg[:2] == ["git", "refs"]:
        return "create_branch"
    if method != "GET" and seg[0] == "contents":
        return "write_file"
    return "%s %s" % (method, seg[0])


def _failure_detail(method, path, err):
    """`<step> HTTP <status> <short message>` from the first line of gh's stderr, redacted and cut to 200 characters."""
    from .net_transport import _diag_text
    from .oplog import redact
    text = (err or b"").decode("utf-8", "replace")
    m = _HTTP_RE.search(text)
    first = text.strip().splitlines()[0] if text.strip() else ""
    msg = _HTTP_RE.sub("", first).replace("gh:", "", 1).strip()
    head = "%s%s" % (_step_name(method, path), " HTTP " + m.group(1) if m else "")
    return _diag_text(redact("%s %s" % (head, msg)), 200)


class SimulatedRemote:
    """In-memory GitHub. Same methods as 07C's SimulatedRemote, plus count_prs and hooks for failure injection."""

    def __init__(self, main_tip="0" * 40, main_runs=(), branches=(), prs=(), main_files=None):
        self._tip, self._runs = main_tip, set(main_runs)
        self.main_files = dict(main_files or {})
        self._pre_branches = set(branches)
        self._prs = {p: 1 for p in prs}
        self.branches, self.log, self.main_writes = {}, [], 0
        self.corrupt_readback = False
        self.extra_paths = ()
        self.duplicate_pr_on_create = False
        self.fail_write_after = None  # int: raise DeliveryError("REMOTE_WRITE_FAILED") after this many files of a write_branch

    def main_tip(self):
        return self._tip

    def run_on_main(self, run_id):
        return run_id in self._runs

    def read_main_file(self, path):
        return self.main_files.get(path)

    def branch_exists(self, name):
        return name in self.branches or name in self._pre_branches

    def pr_exists(self, name):
        return self._prs.get(name, 0) > 0

    def count_prs(self, name):
        return self._prs.get(name, 0)

    def branch_resumable(self, name, files):
        """An unfinished branch written by this simulation (no PR, only files of this delivery) can be resumed."""
        return name in self.branches and self._prs.get(name, 0) == 0 and set(self.changed_paths(name)) <= set(files)

    def write_branch(self, name, files, resume=False):
        guard_branch(name)
        self.log.append("resume_branch" if resume else "write_branch")
        if self.fail_write_after is not None:
            keep = dict(sorted(files.items())[:self.fail_write_after])
            self.branches.setdefault(name, {}).update(keep)
            self.fail_write_after = None
            raise DeliveryError("REMOTE_WRITE_FAILED")
        stored = dict(files)
        for p in self.extra_paths:
            stored[p] = b"x"
        self.branches[name] = stored

    def read_branch(self, name):
        data = dict(self.branches[name])
        if self.corrupt_readback and data:
            k = sorted(data)[0]
            data[k] = data[k] + b" "
        return data

    def read_branch_files(self, name, paths):
        """Content of `paths` on the branch: written files, otherwise main (the branch is main plus its writes)."""
        out = {}
        for p in paths:
            data = self.branches[name].get(p, self.main_files.get(p))
            if data is not None:
                out[p] = data
        return out

    def changed_paths(self, name):
        """Like GitHub compare: a path whose content equals main is not part of the diff."""
        return sorted(p for p, d in self.branches[name].items() if self.main_files.get(p) != d)

    def create_pr(self, name, title, body):
        self.log.append("create_pr")
        self._prs[name] = self._prs.get(name, 0) + (2 if self.duplicate_pr_on_create else 1)
        return {"simulated": True, "head": name, "title": title, "body": body, "draft": True}


class GhApiRemote:
    """Real remote through `gh api` REST. Disabled unless explicitly enabled. NOT executed in Phase 1 tests
    against GitHub; tests use a fake runner to check the requests it would send."""

    def __init__(self, repo, runner, enabled=False, env=None, write_authorization=None):
        if not re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", repo or ""):
            raise DeliveryError("BAD_REPO")
        self.repo, self.runner, self.enabled = repo, runner, enabled
        self.api_calls = 0  # `gh api` calls this remote really sent to the runner (the measured delivery request count)
        self.env = os.environ if env is None else env
        # Write Gate result (adp.trust.evaluate_write_gate: a verdict string or a dict with "verdict"). Writes need
        # WRITE_CONDITIONS_MET; BLOCKED and NOT_VERIFIABLE never write.
        self.write_authorization = write_authorization

    def _write_allowed(self):
        a = self.write_authorization
        verdict = a.get("verdict") if isinstance(a, dict) else a
        return verdict == "WRITE_CONDITIONS_MET"

    def _call(self, method, path, fields=None, write=False):
        if not self.enabled:
            raise DeliveryError("REMOTE_NOT_ENABLED")
        if write and self.env.get(WRITE_ENV) != "1":
            raise DeliveryError("REMOTE_WRITES_NOT_ENABLED")
        if write and not self._write_allowed():
            raise DeliveryError("WRITE_GATE_NOT_PASSED")
        if "graphql" in path.lower():
            raise DeliveryError("GRAPHQL_REFUSED")
        args = ["gh", "api", "--method", method, "repos/%s/%s" % (self.repo, path)]
        body = None
        if fields:
            # The JSON body goes to the child's stdin (`--input -`), never into argv: one argument is limited to
            # 131,072 bytes on Linux (E2BIG) and base64 file content exceeds that. Types are as before: booleans are
            # JSON booleans, every other value is sent as a string.
            args += ["--input", "-"]
            body = json.dumps({k: (v if isinstance(v, bool) else str(v)) for k, v in fields.items()}).encode("utf-8")
        self.api_calls += 1
        try:
            code, out, err = self.runner(args, input=body) if body is not None else self.runner(args)
        except OSError:
            raise DeliveryError("REMOTE_READ_FAILED" if method == "GET" else "REMOTE_WRITE_FAILED")
        if code != 0:
            # Only a 404 means "does not exist". Any other failure must not look like absence (it would let the
            # pre-publication re-check pass although the remote could not be read).
            if not write and (b"HTTP 404" in (err or b"") or b"Not Found" in (err or b"")):
                return None
            raise DeliveryError("REMOTE_READ_FAILED" if method == "GET" else "REMOTE_WRITE_FAILED", _failure_detail(method, path, err))
        return json.loads(out.decode("utf-8")) if out.strip() else {}

    def main_tip(self):
        d = self._call("GET", "git/ref/heads/main")
        if not d:
            raise DeliveryError("MAIN_TIP_UNAVAILABLE")
        return d["object"]["sha"]

    def run_on_main(self, key):
        return self._call("GET", "contents/data/updates/%s/data.json?ref=main" % key) is not None

    def read_main_file(self, path):
        """Bytes of a file on main, or None when it does not exist (404). Any other failure raises."""
        _check_files({path: b""})
        d = self._call("GET", "contents/%s?ref=main" % path)
        if not d:
            return None
        return base64.b64decode(d["content"])

    def branch_exists(self, name):
        guard_branch(name)
        return self._call("GET", "git/ref/heads/%s" % name) is not None

    def pr_exists(self, name):
        return self.count_prs(name) > 0

    def count_prs(self, name):
        guard_branch(name)
        # GitHub ignores a `head` filter that lacks the `owner:` prefix and returns every open PR (found in the AI-DLC
        # dry run), so the owner is always sent and the result is filtered on head.ref again.
        d = self._call("GET", "pulls?state=open&head=%s:%s" % (self.repo.split("/")[0], name))
        return len([p for p in (d or []) if not isinstance(p, dict) or p.get("head", {}).get("ref", name) == name])

    def branch_resumable(self, name, files):
        """True when an earlier run created `name` but did not finish it, so writing the missing files is safe: no pull
        request of any state uses the branch, main has not moved since the branch was created (the branch is not behind
        main), and every path already changed on the branch is one of the files about to be written."""
        guard_branch(name)
        _check_files(files)
        owner = self.repo.split("/")[0]
        if self._call("GET", "pulls?state=all&head=%s:%s" % (owner, name)):
            return False
        cmp_ = self._call("GET", "compare/main...%s" % name)
        if not isinstance(cmp_, dict) or cmp_.get("behind_by") != 0:
            return False
        return set(f["filename"] for f in cmp_.get("files", [])) <= set(files)

    def write_branch(self, name, files, resume=False):
        guard_branch(name)
        _check_files(files)
        if not resume:
            tip = self.main_tip()
            self._call("POST", "git/refs", {"ref": "refs/heads/%s" % name, "sha": tip}, write=True)
        for path, data in sorted(files.items()):
            fields = {"message": "chore: add %s" % path, "content": base64.b64encode(data).decode("ascii"), "branch": name}
            # A file that already exists (data/site-data/index.json, from main) must be updated with the blob sha,
            # otherwise the contents API answers 422.
            existing = self._call("GET", "contents/%s?ref=%s" % (path, name))
            if resume and isinstance(existing, dict) and existing.get("content") is not None and \
                    base64.b64decode(existing["content"]) == data:
                continue  # already written by the interrupted run
            if isinstance(existing, dict) and existing.get("sha"):
                fields["sha"] = existing["sha"]
                fields["message"] = "chore: update %s" % path
            self._call("PUT", "contents/%s" % path, fields, write=True)

    def read_branch(self, name):
        guard_branch(name)
        out = {}
        for path in self.changed_paths(name):
            d = self._call("GET", "contents/%s?ref=%s" % (path, name))
            out[path] = base64.b64decode(d["content"])
        return out

    def read_branch_files(self, name, paths):
        """Content of `paths` on the branch ref (files the diff does not list equal main). Missing paths are omitted."""
        guard_branch(name)
        out = {}
        for path in paths:
            d = self._call("GET", "contents/%s?ref=%s" % (path, name))
            if isinstance(d, dict) and d.get("content") is not None:
                out[path] = base64.b64decode(d["content"])
        return out

    def changed_paths(self, name):
        guard_branch(name)
        d = self._call("GET", "compare/main...%s" % name)
        return sorted(f["filename"] for f in (d or {}).get("files", []))

    def create_pr(self, name, title, body):
        guard_branch(name)
        # Always a Draft PR. There is no non-draft path here; a human marks it ready for review.
        return self._call("POST", "pulls", {"title": title, "head": name, "base": "main", "body": body, "draft": True}, write=True)


def _check_files(files):
    if not files:
        raise DeliveryError("NO_FILES")
    for p in files:
        if not isinstance(p, str) or ".." in p.split("/") or not PATH_RE.match(p) or not p.startswith(ALLOWED_PREFIXES):
            raise DeliveryError("PATH_NOT_ALLOWED")
    if not all(isinstance(v, (bytes, bytearray)) for v in files.values()):
        raise DeliveryError("FILE_CONTENT_NOT_BYTES")


# --- Gate result binding ---------------------------------------------------------------------------------------------------------
# deliver() does not trust a caller-supplied verdict. A gate result is accepted only when it carries a binding written by
# `bind_gate_result` (adp.candidate_gate.run_candidate_gate does this): the sha256 of every record artifact the gate looked at, and a
# result digest over verdict, checks and artifacts. deliver() recomputes the verdict from the checks, recomputes the digest, and compares
# the bound artifact of the update with the content hash and the record file it is about to write. A bare {"verdict": "PASS"}, an edited
# verdict, edited checks, a result of another update or of another content revision is refused (REFUSED_GATE).
# Limit (stated): the digest is not a signature. A caller who can run code can seal any result. It stops a wrong or stale result from
# being passed by mistake and a PASS from being typed in; the Gate run itself stays the authority.
BINDING_SCHEMA = "adp-gate-binding/1"


def record_artifact_sha256(rec):
    """Hash of a record as an artifact: sha256 over its canonical JSON (the same form as the review digest)."""
    return sha256_text(canonical_json(rec))


def _verdict_from_checks(checks):
    failed = [c for c in checks if c.get("result") == "FAILED" and c.get("severity") != "WARNING"]
    if any(c.get("severity") == "BLOCK" for c in failed):
        return "BLOCK"
    return "REVIEW" if failed else "PASS"


def _result_digest(res):
    body = {"verdict": res.get("verdict"), "checks": res.get("checks"), "gate_version": res.get("gate_version"),
            "artifacts": (res.get("binding") or {}).get("artifacts")}
    return sha256_text(canonical_json(body))


def bind_gate_result(res, records):
    """Returns res with `binding` = {schema, artifacts: {update_id: {content_sha256, record_sha256}}, result_sha256}."""
    res = dict(res)
    arts = {r["update_id"]: {"content_sha256": r.get("content_sha256"), "record_sha256": record_artifact_sha256(r)}
            for r in records if isinstance(r, dict) and r.get("update_id")}
    res["binding"] = {"schema": BINDING_SCHEMA, "artifacts": arts}
    res["binding"]["result_sha256"] = _result_digest(res)
    return res


def gate_binding_problem(gate_result, update_id, content_sha256, files):
    """Reason code when the gate result is not a bound result for exactly this artifact, else None."""
    b = gate_result.get("binding") if isinstance(gate_result, dict) else None
    checks = gate_result.get("checks") if isinstance(gate_result, dict) else None
    if not isinstance(b, dict) or b.get("schema") != BINDING_SCHEMA or not isinstance(b.get("artifacts"), dict):
        return "GATE_NOT_BOUND"
    if not isinstance(checks, list) or not checks or not all(isinstance(c, dict) for c in checks):
        return "GATE_CHECKS_MISSING"
    if _verdict_from_checks(checks) != gate_result.get("verdict"):
        return "GATE_VERDICT_NOT_FROM_CHECKS"
    if b.get("result_sha256") != _result_digest(gate_result):
        return "GATE_RESULT_TAMPERED"
    art = b["artifacts"].get(update_id)
    if not isinstance(art, dict) or art.get("content_sha256") != content_sha256:
        return "GATE_ARTIFACT_MISMATCH"
    if not any(c.get("update_id") == update_id for c in checks):
        return "GATE_DID_NOT_JUDGE_UPDATE"
    path = "data/updates/%s/%s/data.json" % (update_id, content8(content_sha256))
    raw = files.get(path) if isinstance(files, dict) else None
    if raw is None:
        return "GATE_ARTIFACT_NOT_IN_FILES"
    try:
        rec = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, AttributeError):
        return "GATE_ARTIFACT_MISMATCH"
    if not isinstance(rec, dict):
        return "GATE_ARTIFACT_MISMATCH"
    # The gate judged the REVIEW_REQUIRED record; delivery then adds the merge-gated approval block. Only that is undone here.
    from .publish_check import approval_target  # lazy: publish_check imports far more than delivery needs
    if record_artifact_sha256(rec) != art.get("record_sha256") and record_artifact_sha256(approval_target(rec)) != art.get("record_sha256"):
        return "GATE_ARTIFACT_MISMATCH"
    return None


def batch_branch_name(members):
    """Branch of a batched delivery (several records, ONE Draft PR): adp/batch-<n>/<hash8>, a pure function of the sorted (update_id, content8) members.
    It matches BRANCH_RE like a single-update branch, so every branch guard applies unchanged."""
    keys = sorted("%s/%s" % (u, content8(c)) for u, c in members)
    return "adp/batch-%d/%s" % (len(keys), sha256_text("\n".join(keys))[:8])


def deliver(remote, update_id, content_sha256, files, gate_result, title, body, dry_run=True, enabled=False,
            base_tip=None, members=None):
    """Returns {"state", "branch", "reason_code", "steps", "dry_run"}. Never raises for expected refusals.

    members (batched delivery only, default None = one update, behavior unchanged): [(update_id, content_sha256), ...] with at least two entries. The branch is
    batch_branch_name(members); the Gate binding and the already-on-main re-check are applied to EVERY member; branch, PR, main-tip and read-back checks are the same.

    States: DRY_RUN_OK, DELIVERED, REFUSED_GATE, REFUSED_INPUT, STOPPED_ALREADY_PUBLISHED, STOPPED_BRANCH_EXISTS,
    STOPPED_PR_EXISTS, STOPPED_BASE_MOVED, FAILED_READBACK, FAILED_UNEXPECTED_PATHS, DUPLICATE_PR_DETECTED.
    """
    steps = []
    out = {"state": None, "branch": None, "reason_code": None, "steps": steps, "dry_run": dry_run}

    def stop(state, code=None):
        out["state"], out["reason_code"] = state, code
        return out

    if gate_result.get("verdict") not in ("PASS", "REVIEW"):
        return stop("REFUSED_GATE", "GATE_" + str(gate_result.get("verdict")))
    try:
        if members is not None:
            members = [(u, c) for u, c in members]
            if len(members) < 2 or len({u for u, _ in members}) != len(members):
                raise DeliveryError("BAD_BATCH_MEMBERS")
            name = batch_branch_name(members)
        else:
            members = [(update_id, content_sha256)]
            name = branch_name(update_id, content_sha256)
        guard_branch(name)
        _check_files(files)
    except (DeliveryError, ValueError) as e:
        return stop("REFUSED_INPUT", getattr(e, "code", "BAD_INPUT"))
    for uid, sha in members:
        why = gate_binding_problem(gate_result, uid, sha, files)
        if why:
            return stop("REFUSED_GATE", why)
    out["branch"] = name
    # pre-publication re-check
    steps.append("recheck")
    for uid, sha in members:
        if remote.run_on_main("%s/%s" % (uid, content8(sha))):
            return stop("STOPPED_ALREADY_PUBLISHED", "ALREADY_ON_MAIN")
    # Files byte-identical to main are not written (GitHub's diff would not list them either). A file is skipped only
    # when its main content was read successfully and equals the planned bytes; any read problem means "not identical".
    to_write, skipped = dict(files), {}
    if hasattr(remote, "read_main_file") and hasattr(remote, "read_branch_files"):
        for path in sorted(files):
            try:
                cur = remote.read_main_file(path)
            except DeliveryError:
                return stop("REFUSED_INPUT", "MAIN_READ_FAILED")
            if cur is not None and sha256_bytes(cur) == sha256_bytes(files[path]):
                skipped[path] = to_write.pop(path)
        if not to_write:
            return stop("STOPPED_ALREADY_PUBLISHED", "ALL_FILES_IDENTICAL_TO_MAIN")
    resume = False
    if remote.branch_exists(name):
        # An earlier run may have stopped after creating the branch and before opening the PR. That unfinished branch is
        # completed instead of being left behind (a duplicate PR or a half-written candidate is never created).
        resume = hasattr(remote, "branch_resumable") and remote.branch_resumable(name, to_write)
        if not resume:
            return stop("STOPPED_BRANCH_EXISTS", "BRANCH_EXISTS")
        steps.append("resume")
    if remote.pr_exists(name):
        return stop("STOPPED_PR_EXISTS", "PR_EXISTS")
    if base_tip is not None and remote.main_tip() != base_tip:
        return stop("STOPPED_BASE_MOVED", "MAIN_TIP_CHANGED")
    if dry_run:
        steps.append("dry_run")
        return stop("DRY_RUN_OK")
    if not enabled:
        return stop("REFUSED_INPUT", "DELIVERY_NOT_ENABLED")
    steps.append("resume_branch" if resume else "write_branch")
    if resume:
        remote.write_branch(name, to_write, resume=True)
    else:
        remote.write_branch(name, to_write)
    steps.append("read_back")
    back = remote.read_branch(name)
    if set(back) != set(to_write) or any(sha256_bytes(back[p]) != sha256_bytes(to_write[p]) for p in to_write):
        return stop("FAILED_READBACK", "READBACK_MISMATCH")
    if skipped:
        # The final branch content of every skipped file must still equal the planned bytes.
        kept = remote.read_branch_files(name, sorted(skipped))
        if set(kept) != set(skipped) or any(sha256_bytes(kept[p]) != sha256_bytes(skipped[p]) for p in skipped):
            return stop("FAILED_READBACK", "READBACK_MISMATCH")
    if sorted(remote.changed_paths(name)) != sorted(to_write):
        return stop("FAILED_UNEXPECTED_PATHS", "CHANGED_PATHS_MISMATCH")
    steps.append("create_pr")
    pr = remote.create_pr(name, title, body)
    steps.append("post_check")
    if remote.count_prs(name) != 1:
        out["pr"] = pr
        return stop("DUPLICATE_PR_DETECTED", "PR_COUNT_NOT_ONE")
    out["pr"] = pr
    return stop("DELIVERED")
